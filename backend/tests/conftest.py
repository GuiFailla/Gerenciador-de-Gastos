import os

# configuração de teste: precisa vir ANTES de importar o main,
# assim os testes nunca encostam no seu banco de verdade
os.environ["DATABASE_URL"] = "sqlite:///./teste.db"
os.environ["SECRET_KEY"] = "chave-usada-apenas-nos-testes"

import pytest
from fastapi.testclient import TestClient

from main import Base, app, engine


@pytest.fixture(autouse=True)
def banco_limpo():
    """Antes de cada teste, apaga e recria as tabelas."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth(client):
    """Cria uma conta e devolve o cabeçalho com o token."""

    def criar(email="teste@exemplo.com", senha="123456"):
        resposta = client.post("/registrar", json={"email": email, "senha": senha})
        return {"Authorization": f"Bearer {resposta.json()['token']}"}

    return criar