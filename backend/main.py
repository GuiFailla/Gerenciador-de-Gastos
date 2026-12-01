import os
from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Date, Float, String, create_engine, select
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


class GastoDB(Base):
    __tablename__ = "gastos"

    id: Mapped[int] = mapped_column(primary_key=True)
    descricao: Mapped[str] = mapped_column(String)
    valor: Mapped[float] = mapped_column(Float)
    data: Mapped[date] = mapped_column(Date)
    categoria: Mapped[str] = mapped_column(String)


Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Modelos da API ---
class GastoEntrada(BaseModel):
    descricao: str
    valor: float
    data: date
    categoria: str


class Gasto(GastoEntrada):
    model_config = ConfigDict(from_attributes=True)
    id: int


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


@app.post("/gastos", response_model=Gasto)
def criar_gasto(gasto: GastoEntrada, db: Session = Depends(get_db)):
    novo = GastoDB(**gasto.model_dump())
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return novo


@app.get("/gastos", response_model=list[Gasto])
def listar_gastos(db: Session = Depends(get_db)):
    return db.scalars(select(GastoDB).order_by(GastoDB.id)).all()


@app.put("/gastos/{gasto_id}", response_model=Gasto)
def editar_gasto(
    gasto_id: int, dados: GastoEntrada, db: Session = Depends(get_db)
):
    gasto = db.get(GastoDB, gasto_id)
    if gasto is None:
        raise HTTPException(status_code=404, detail="Gasto não encontrado")
    for campo, valor in dados.model_dump().items():
        setattr(gasto, campo, valor)
    db.commit()
    db.refresh(gasto)
    return gasto


@app.delete("/gastos/{gasto_id}")
def apagar_gasto(gasto_id: int, db: Session = Depends(get_db)):
    gasto = db.get(GastoDB, gasto_id)
    if gasto is None:
        raise HTTPException(status_code=404, detail="Gasto não encontrado")
    db.delete(gasto)
    db.commit()
    return {"mensagem": "Gasto apagado"}


@app.get("/resumo")
def resumo_do_mes(mes: str, db: Session = Depends(get_db)):
    # o mês vem no formato AAAA-MM, por exemplo 2026-11
    try:
        ano, numero_mes = map(int, mes.split("-"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Use o formato AAAA-MM, por exemplo 2026-11",
        )

    total = 0.0
    por_categoria = {}

    for gasto in db.scalars(select(GastoDB)).all():
        if gasto.data.year == ano and gasto.data.month == numero_mes:
            total += gasto.valor
            atual = por_categoria.get(gasto.categoria, 0)
            por_categoria[gasto.categoria] = round(atual + gasto.valor, 2)

    return {"mes": mes, "total": round(total, 2), "por_categoria": por_categoria}