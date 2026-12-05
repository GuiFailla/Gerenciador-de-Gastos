import os
from datetime import date, datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    Date,
    Float,
    ForeignKey,
    String,
    UniqueConstraint,
    create_engine,
    select,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    sessionmaker,
)

# --- Banco de dados ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///gastos.db")

# o Neon entrega o endereço como "postgresql://"; aqui indicamos o driver
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

argumentos = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=argumentos, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class UsuarioDB(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String)


class GastoDB(Base):
    __tablename__ = "gastos"

    id: Mapped[int] = mapped_column(primary_key=True)
    descricao: Mapped[str] = mapped_column(String)
    valor: Mapped[float] = mapped_column(Float)
    data: Mapped[date] = mapped_column(Date)
    categoria: Mapped[str] = mapped_column(String)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)

class MetaDB(Base):
    __tablename__ = "metas"
    # cada usuário tem no máximo uma meta por categoria
    __table_args__ = (UniqueConstraint("usuario_id", "categoria"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    categoria: Mapped[str] = mapped_column(String)
    limite: Mapped[float] = mapped_column(Float)    


Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Segurança ---
SECRET_KEY = os.getenv("SECRET_KEY")
if SECRET_KEY is None:
    if os.getenv("DATABASE_URL"):
        # em produção, a chave é obrigatória
        raise RuntimeError("Defina a variável de ambiente SECRET_KEY")
    SECRET_KEY = "chave-so-para-desenvolvimento-local"

ALGORITMO = "HS256"
MINUTOS_DE_VALIDADE = 60 * 24 * 7  # 7 dias

senhas = PasswordHash.recommended()
seguranca = HTTPBearer()


def criar_token(usuario_id: int) -> str:
    expira = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_DE_VALIDADE)
    return jwt.encode(
        {"sub": str(usuario_id), "exp": expira}, SECRET_KEY, algorithm=ALGORITMO
    )


def usuario_atual(
    credenciais: HTTPAuthorizationCredentials = Depends(seguranca),
    db: Session = Depends(get_db),
) -> UsuarioDB:
    erro = HTTPException(status_code=401, detail="Sessão inválida. Entre de novo.")
    try:
        dados = jwt.decode(
            credenciais.credentials, SECRET_KEY, algorithms=[ALGORITMO]
        )
        usuario_id = int(dados["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise erro
    usuario = db.get(UsuarioDB, usuario_id)
    if usuario is None:
        raise erro
    return usuario


# --- Modelos da API ---
class Credenciais(BaseModel):
    email: str
    senha: str = Field(min_length=6, max_length=128)


class TokenResposta(BaseModel):
    token: str
    email: str


class GastoEntrada(BaseModel):
    descricao: str
    valor: float
    data: date
    categoria: str


class Gasto(GastoEntrada):
    model_config = ConfigDict(from_attributes=True)
    id: int

class MetaEntrada(BaseModel):
    limite: float = Field(gt=0)


class Meta(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    categoria: str
    limite: float

# --- Aplicação ---
app = FastAPI()

ORIGENS = os.getenv("FRONTEND_URL", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def raiz():
    return {"mensagem": "API do gerenciador de gastos funcionando!"}


# --- Contas ---
@app.post("/registrar", response_model=TokenResposta)
def registrar(dados: Credenciais, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="E-mail inválido")
    existente = db.scalar(select(UsuarioDB).where(UsuarioDB.email == email))
    if existente is not None:
        raise HTTPException(status_code=400, detail="Este e-mail já está cadastrado")
    usuario = UsuarioDB(email=email, senha_hash=senhas.hash(dados.senha))
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return {"token": criar_token(usuario.id), "email": usuario.email}


@app.post("/entrar", response_model=TokenResposta)
def entrar(dados: Credenciais, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    usuario = db.scalar(select(UsuarioDB).where(UsuarioDB.email == email))
    if usuario is None or not senhas.verify(dados.senha, usuario.senha_hash):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos")
    return {"token": criar_token(usuario.id), "email": usuario.email}


# --- Gastos (só do usuário logado) ---
def buscar_gasto(db: Session, gasto_id: int, usuario: UsuarioDB) -> GastoDB:
    gasto = db.get(GastoDB, gasto_id)
    if gasto is None or gasto.usuario_id != usuario.id:
        raise HTTPException(status_code=404, detail="Gasto não encontrado")
    return gasto


@app.post("/gastos", response_model=Gasto)
def criar_gasto(
    gasto: GastoEntrada,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    novo = GastoDB(**gasto.model_dump(), usuario_id=usuario.id)
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return novo


@app.get("/gastos", response_model=list[Gasto])
def listar_gastos(
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    consulta = (
        select(GastoDB)
        .where(GastoDB.usuario_id == usuario.id)
        .order_by(GastoDB.id)
    )
    return db.scalars(consulta).all()


@app.put("/gastos/{gasto_id}", response_model=Gasto)
def editar_gasto(
    gasto_id: int,
    dados: GastoEntrada,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    gasto = buscar_gasto(db, gasto_id, usuario)
    for campo, valor in dados.model_dump().items():
        setattr(gasto, campo, valor)
    db.commit()
    db.refresh(gasto)
    return gasto


@app.delete("/gastos/{gasto_id}")
def apagar_gasto(
    gasto_id: int,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    gasto = buscar_gasto(db, gasto_id, usuario)
    db.delete(gasto)
    db.commit()
    return {"mensagem": "Gasto apagado"}


@app.get("/resumo")
def resumo_do_mes(
    mes: str,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    # o mês vem no formato AAAA-MM, por exemplo 2026-12
    try:
        ano, numero_mes = map(int, mes.split("-"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Use o formato AAAA-MM, por exemplo 2026-12",
        )

    total = 0.0
    por_categoria = {}

    consulta = select(GastoDB).where(GastoDB.usuario_id == usuario.id)
    for gasto in db.scalars(consulta).all():
        if gasto.data.year == ano and gasto.data.month == numero_mes:
            total += gasto.valor
            atual = por_categoria.get(gasto.categoria, 0)
            por_categoria[gasto.categoria] = round(atual + gasto.valor, 2)

    return {"mes": mes, "total": round(total, 2), "por_categoria": por_categoria}


# --- Metas de gasto (por categoria, valor mensal) ---

    # --- Metas de gasto (por categoria, valor mensal) ---
def buscar_meta(db: Session, categoria: str, usuario: UsuarioDB):
    consulta = select(MetaDB).where(
        MetaDB.usuario_id == usuario.id, MetaDB.categoria == categoria
    )
    return db.scalar(consulta)


@app.get("/metas", response_model=list[Meta])
def listar_metas(
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    consulta = (
        select(MetaDB)
        .where(MetaDB.usuario_id == usuario.id)
        .order_by(MetaDB.categoria)
    )
    return db.scalars(consulta).all()


@app.put("/metas/{categoria}", response_model=Meta)
def definir_meta(
    categoria: str,
    dados: MetaEntrada,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    categoria = categoria.strip().lower()
    meta = buscar_meta(db, categoria, usuario)
    if meta is None:
        meta = MetaDB(usuario_id=usuario.id, categoria=categoria, limite=dados.limite)
        db.add(meta)
    else:
        meta.limite = dados.limite
    db.commit()
    db.refresh(meta)
    return meta


@app.delete("/metas/{categoria}")
def apagar_meta(
    categoria: str,
    db: Session = Depends(get_db),
    usuario: UsuarioDB = Depends(usuario_atual),
):
    meta = buscar_meta(db, categoria.strip().lower(), usuario)
    if meta is None:
        raise HTTPException(status_code=404, detail="Meta não encontrada")
    db.delete(meta)
    db.commit()
    return {"mensagem": "Meta apagada"}    

    total = 0.0
    por_categoria = {}

    consulta = select(GastoDB).where(GastoDB.usuario_id == usuario.id)
    for gasto in db.scalars(consulta).all():
        if gasto.data.year == ano and gasto.data.month == numero_mes:
            total += gasto.valor
            atual = por_categoria.get(gasto.categoria, 0)
            por_categoria[gasto.categoria] = round(atual + gasto.valor, 2)

    return {"mes": mes, "total": round(total, 2), "por_categoria": por_categoria}