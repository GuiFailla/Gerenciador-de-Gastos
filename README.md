# Gerenciador de Gastos

![Testes](https://github.com/GuiFailla/Gerenciador-de-Gastos/actions/workflows/testes.yml/badge.svg)

Aplicação web para controle de gastos pessoais. É possível cadastrar gastos com categoria e data, apagá-los e ver o resumo do mês, com o total geral e o total por categoria.

Projeto feito para praticar o desenvolvimento web completo: front-end, API e banco de dados.

![Tela do Gerenciador de Gastos](docs/tela.png)

**Acesse online:** https://gerenciador-de-gastos-two.vercel.app

> O back-end roda em um plano gratuito e "dorme" quando fica sem uso. O primeiro acesso pode levar cerca de um minuto para carregar.

## Funcionalidades

- Cadastro e login de usuários (cada pessoa vê apenas os próprios gastos)
- Cadastrar, editar e apagar gastos (descrição, valor, data e categoria)
- Resumo do mês com total e total por categoria
- Gráfico de gastos por categoria
- Dados guardados em banco de dados (PostgreSQL em produção e SQLite no desenvolvimento local)
- Navegação entre meses, com resumo, gráfico e lista de gastos de cada mês
- Metas mensais de gasto por categoria, com barra de progresso e alerta quando o limite é ultrapassado

## Tecnologias

**Front-end**
- React
- Vite
- JavaScript
- Recharts

**Back-end**
- Python
- FastAPI
- SQLAlchemy
- Autenticação com JWT (PyJWT)
- Hash de senhas com Argon2 (pwdlib)
- PostgreSQL em produção e SQLite no desenvolvimento local

**Hospedagem**
- Vercel (front-end)
- Render (back-end)
- Neon (banco de dados)

## Segurança

- As senhas não ficam guardadas em texto: só o hash Argon2 delas
- O login devolve um token JWT com validade de 7 dias
- Cada rota de gastos exige o token e só devolve dados do próprio usuário

## Como rodar o projeto

Você vai precisar de [Python](https://www.python.org/) (3.10 ou mais novo), [Node.js](https://nodejs.org/) (versão LTS) e [Git](https://git-scm.com/).

### 1. Baixar o projeto

```
git clone https://github.com/GuiFailla/gerenciador-de-gastos.git
cd gerenciador-de-gastos
```

### 2. Rodar o back-end

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

No Mac ou Linux, troque `venv\Scripts\activate` por `source venv/bin/activate`.

A API fica em `http://127.0.0.1:8000`, e a documentação interativa em `http://127.0.0.1:8000/docs`. Localmente não é preciso configurar nada: ele usa um banco SQLite (`gastos.db`) e uma chave de testes.

### 3. Rodar o front-end

Em outro terminal, na pasta do projeto:

```
cd frontend
npm install
npm run dev
```

Abra `http://localhost:5173` no navegador.

## Testes

Eles cobrem cadastro e login, rotas protegidas, o CRUD de gastos, o resumo do mês, as metas de gasto e o isolamento entre usuários (uma pessoa não acessa os dados de outra).

Para rodar no seu computador, com o ambiente virtual ativo:

```
cd backend
pip install -r requirements-dev.txt
pytest -v
```

Os testes usam um banco SQLite separado (`teste.db`) e não encostam em nenhum banco de verdade.

## Variáveis de ambiente (produção)

| Onde | Variável | Para que serve |
| ---- | -------- | -------------- |
| Back-end | `DATABASE_URL` | Endereço do banco PostgreSQL |
| Back-end | `SECRET_KEY` | Chave que assina os tokens (obrigatória em produção) |
| Back-end | `FRONTEND_URL` | Endereço do site, liberado no CORS |
| Front-end | `VITE_API_URL` | Endereço da API |

## Rotas da API

| Método | Rota | O que faz |
| ------ | ---- | --------- |
| POST | `/registrar` | Cria uma conta e devolve o token |
| POST | `/entrar` | Faz login e devolve o token |
| POST | `/gastos` | Cadastra um gasto |
| GET | `/gastos` | Lista os gastos do usuário |
| PUT | `/gastos/{id}` | Edita um gasto |
| DELETE | `/gastos/{id}` | Apaga um gasto |
| GET | `/resumo?mes=AAAA-MM` | Total do mês e por categoria |
| GET | `/metas` | Lista as metas do usuário |
| PUT | `/metas/{categoria}` | Cria ou atualiza a meta mensal de uma categoria |
| DELETE | `/metas/{categoria}` | Remove a meta de uma categoria |

As rotas de gastos, de resumo e de metas exigem o cabeçalho `Authorization: Bearer <token>`.

## Próximos passos

- [x] Melhorar o visual da interface
- [x] Editar gastos pela tela
- [x] Login e contas de usuário
- [x] Gráficos por categoria
- [x] Publicar a aplicação online
- [x] Testes automatizados e integração contínua (GitHub Actions)
- [x] Metas de gasto por categoria
- [x] Navegação entre meses
- [ ] Exportar os gastos em CSV