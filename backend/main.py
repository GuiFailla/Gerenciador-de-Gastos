from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GastoEntrada(BaseModel):
    descricao: str
    valor: float
    data: date
    categoria: str


class Gasto(GastoEntrada):
    id: int


gastos: list[Gasto] = []
proximo_id = 1


@app.get("/")
def raiz():
    return {"mensagem": "API do gerenciador de gastos funcionando!"}


@app.post("/gastos", response_model=Gasto)
def criar_gasto(gasto: GastoEntrada):
    global proximo_id
    novo = Gasto(id=proximo_id, **gasto.model_dump())
    gastos.append(novo)
    proximo_id += 1
    return novo


@app.get("/gastos", response_model=list[Gasto])
def listar_gastos():
    return gastos


@app.put("/gastos/{gasto_id}", response_model=Gasto)
def editar_gasto(gasto_id: int, dados: GastoEntrada):
    for i, gasto in enumerate(gastos):
        if gasto.id == gasto_id:
            atualizado = Gasto(id=gasto_id, **dados.model_dump())
            gastos[i] = atualizado
            return atualizado
    raise HTTPException(status_code=404, detail="Gasto não encontrado")


@app.delete("/gastos/{gasto_id}")
def apagar_gasto(gasto_id: int):
    for i, gasto in enumerate(gastos):
        if gasto.id == gasto_id:
            gastos.pop(i)
            return {"mensagem": "Gasto apagado"}
    raise HTTPException(status_code=404, detail="Gasto não encontrado")



@app.get("/resumo")
def resumo_do_mes(mes: str):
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

    for gasto in gastos:
        if gasto.data.year == ano and gasto.data.month == numero_mes:
            total += gasto.valor
            atual = por_categoria.get(gasto.categoria, 0)
            por_categoria[gasto.categoria] = round(atual + gasto.valor, 2)

    return {"mes": mes, "total": round(total, 2), "por_categoria": por_categoria}