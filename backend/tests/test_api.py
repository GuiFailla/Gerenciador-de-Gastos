GASTO = {
    "descricao": "Almoço",
    "valor": 25.5,
    "data": "2026-12-10",
    "categoria": "alimentação",
}


def test_raiz(client):
    resposta = client.get("/")
    assert resposta.status_code == 200


# --- contas ---
def test_registrar_devolve_token(client):
    resposta = client.post(
        "/registrar", json={"email": "a@exemplo.com", "senha": "123456"}
    )
    assert resposta.status_code == 200
    assert resposta.json()["email"] == "a@exemplo.com"
    assert resposta.json()["token"]


def test_registrar_email_repetido(client):
    dados = {"email": "a@exemplo.com", "senha": "123456"}
    client.post("/registrar", json=dados)
    resposta = client.post("/registrar", json=dados)
    assert resposta.status_code == 400


def test_registrar_senha_curta(client):
    resposta = client.post(
        "/registrar", json={"email": "a@exemplo.com", "senha": "123"}
    )
    assert resposta.status_code == 422


def test_entrar_com_senha_correta(client):
    dados = {"email": "a@exemplo.com", "senha": "123456"}
    client.post("/registrar", json=dados)
    resposta = client.post("/entrar", json=dados)
    assert resposta.status_code == 200
    assert resposta.json()["token"]


def test_entrar_com_senha_errada(client):
    client.post("/registrar", json={"email": "a@exemplo.com", "senha": "123456"})
    resposta = client.post(
        "/entrar", json={"email": "a@exemplo.com", "senha": "errada123"}
    )
    assert resposta.status_code == 401


# --- proteção das rotas ---
def test_gastos_exigem_login(client):
    resposta = client.get("/gastos")
    assert resposta.status_code in (401, 403)


def test_token_invalido_e_recusado(client):
    resposta = client.get(
        "/gastos", headers={"Authorization": "Bearer token-invalido"}
    )
    assert resposta.status_code == 401


# --- gastos ---
def test_criar_e_listar_gasto(client, auth):
    cabecalho = auth()
    criado = client.post("/gastos", json=GASTO, headers=cabecalho)
    assert criado.status_code == 200
    assert criado.json()["id"]

    lista = client.get("/gastos", headers=cabecalho).json()
    assert len(lista) == 1
    assert lista[0]["descricao"] == "Almoço"


def test_editar_gasto(client, auth):
    cabecalho = auth()
    criado = client.post("/gastos", json=GASTO, headers=cabecalho).json()

    novo = {**GASTO, "valor": 30}
    resposta = client.put(f"/gastos/{criado['id']}", json=novo, headers=cabecalho)
    assert resposta.status_code == 200
    assert resposta.json()["valor"] == 30


def test_apagar_gasto(client, auth):
    cabecalho = auth()
    criado = client.post("/gastos", json=GASTO, headers=cabecalho).json()

    resposta = client.delete(f"/gastos/{criado['id']}", headers=cabecalho)
    assert resposta.status_code == 200
    assert client.get("/gastos", headers=cabecalho).json() == []

    # apagar de novo: o gasto não existe mais
    outra = client.delete(f"/gastos/{criado['id']}", headers=cabecalho)
    assert outra.status_code == 404


def test_usuario_nao_acessa_gasto_de_outro(client, auth):
    primeiro = auth("um@exemplo.com")
    segundo = auth("dois@exemplo.com")
    criado = client.post("/gastos", json=GASTO, headers=primeiro).json()

    assert client.get("/gastos", headers=segundo).json() == []

    editar = client.put(f"/gastos/{criado['id']}", json=GASTO, headers=segundo)
    assert editar.status_code == 404

    apagar = client.delete(f"/gastos/{criado['id']}", headers=segundo)
    assert apagar.status_code == 404


# --- resumo ---
def test_resumo_do_mes(client, auth):
    cabecalho = auth()
    gastos = [
        {**GASTO, "valor": 25.5, "data": "2026-12-10"},
        {**GASTO, "valor": 40, "data": "2026-12-15"},
        {**GASTO, "valor": 12, "data": "2026-12-12", "categoria": "transporte"},
        # de novembro: não deve entrar no resumo de dezembro
        {**GASTO, "valor": 30, "data": "2026-11-20", "categoria": "lazer"},
    ]
    for gasto in gastos:
        client.post("/gastos", json=gasto, headers=cabecalho)

    resumo = client.get("/resumo?mes=2026-12", headers=cabecalho).json()
    assert resumo["total"] == 77.5
    assert resumo["por_categoria"] == {"alimentação": 65.5, "transporte": 12}


def test_resumo_com_mes_invalido(client, auth):
    cabecalho = auth()
    resposta = client.get("/resumo?mes=dezembro", headers=cabecalho)
    assert resposta.status_code == 400