# Gerenciador de Gastos

Aplicação web para controle de gastos pessoais. É possível cadastrar gastos com categoria e data, apagá-los e ver o resumo do mês, com o total geral e o total por categoria.

Projeto feito para praticar o desenvolvimento web completo: front-end, API e banco de dados.

![Tela do Gerenciador de Gastos](docs/tela.png)

**Acesse online:** https://gerenciador-de-gastos-two.vercel.app

> O back-end roda em um plano gratuito e "dorme" quando fica sem uso. O primeiro acesso pode levar cerca de um minuto para carregar.

## Funcionalidades

- Cadastrar gastos (descrição, valor, data e categoria)
- Listar e apagar gastos
- Resumo do mês com total e total por categoria
- Dados guardados em banco de dados (SQLite)

## Tecnologias

**Front-end**
- React
- Vite
- JavaScript

**Back-end**
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL em produção e SQLite no desenvolvimento local

**Hospedagem**
- Vercel (front-end)
- Render (back-end)
- Neon (banco de dados)

## Como rodar o projeto

Você vai precisar de [Python](https://www.python.org/) (3.10 ou mais novo), [Node.js](https://nodejs.org/) (versão LTS) e [Git](https://git-scm.com/).

### 1. Baixar o projeto

```
git clone https://github.com/seu-usuario/gerenciador-de-gastos.git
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

A API fica em `http://127.0.0.1:8000`, e a documentação interativa em `http://127.0.0.1:8000/docs`.

### 3. Rodar o front-end

Em outro terminal, na pasta do projeto:

```
cd frontend
npm install
npm run dev
```

Abra `http://localhost:5173` no navegador.

## Rotas da API

| Método | Rota | O que faz |
| ------ | ---- | --------- |
| POST | `/gastos` | Cadastra um gasto |
| GET | `/gastos` | Lista os gastos |
| PUT | `/gastos/{id}` | Edita um gasto |
| DELETE | `/gastos/{id}` | Apaga um gasto |
| GET | `/resumo?mes=AAAA-MM` | Total do mês e por categoria |

## Próximos passos

- [ ] Melhorar o visual da interface
- [ ] Editar gastos pela tela
- [ ] Login e contas de usuário
- [ ] Gráficos por categoria
- [x] Publicar a aplicação online