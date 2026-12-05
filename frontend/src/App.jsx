import { useEffect, useState } from 'react'
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const hoje = new Date()
const MES_ATUAL = `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`

const CORES = ['#8b5cf6', '#38bdf8', '#34d399', '#f59e0b', '#f472b6']

function formatarReais(valor) {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatarData(data) {
  const [ano, mes, dia] = data.split('-')
  return `${dia}/${mes}/${ano}`
}

// '2026-12' vira 'dezembro de 2026'
function nomeDoMes(mes) {
  const [ano, numero] = mes.split('-').map(Number)
  return new Date(ano, numero - 1, 1).toLocaleDateString('pt-BR', {
    month: 'long',
    year: 'numeric',
  })
}

// soma (ou subtrai) meses: somarMeses('2026-12', 1) devolve '2027-01'
function somarMeses(mes, quantidade) {
  const [ano, numero] = mes.split('-').map(Number)
  const data = new Date(ano, numero - 1 + quantidade, 1)
  return `${data.getFullYear()}-${String(data.getMonth() + 1).padStart(2, '0')}`
}

function Login({ aoEntrar, aviso }) {
  const [modo, setModo] = useState('entrar')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(false)

  async function enviar(evento) {
    evento.preventDefault()
    setCarregando(true)
    setErro('')
    try {
      const caminho = modo === 'entrar' ? '/entrar' : '/registrar'
      const resposta = await fetch(`${API}${caminho}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, senha }),
      })
      const dados = await resposta.json()
      if (!resposta.ok) {
        setErro(
          typeof dados.detail === 'string'
            ? dados.detail
            : 'Confira o e-mail e a senha (mínimo de 6 caracteres).',
        )
        return
      }
      aoEntrar(dados.token, dados.email)
    } catch {
      setErro('Não consegui falar com a API. O back-end está ligado?')
    } finally {
      setCarregando(false)
    }
  }

  function trocarModo() {
    setModo(modo === 'entrar' ? 'registrar' : 'entrar')
    setErro('')
  }

  return (
    <div className="app">
      <h1 className="titulo">Gerenciador de Gastos</h1>

      {(erro || aviso) && <div className="erro">{erro || aviso}</div>}

      <section className="secao">
        <h2>{modo === 'entrar' ? 'Entrar' : 'Criar conta'}</h2>
        <form className="formulario" onSubmit={enviar}>
          <input
            className="largo"
            type="email"
            placeholder="E-mail"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            className="largo"
            type="password"
            placeholder="Senha (mínimo de 6 caracteres)"
            autoComplete={
              modo === 'entrar' ? 'current-password' : 'new-password'
            }
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            minLength={6}
            required
          />
          <button className="botao largo" type="submit" disabled={carregando}>
            {carregando
              ? 'Aguarde...'
              : modo === 'entrar'
                ? 'Entrar'
                : 'Criar conta'}
          </button>
        </form>
        {carregando && (
          <p className="dica">
            Na primeira vez do dia, o servidor pode levar cerca de um minuto
            para acordar.
          </p>
        )}
        <p className="troca">
          {modo === 'entrar' ? 'Ainda não tem conta? ' : 'Já tem conta? '}
          <button type="button" onClick={trocarModo}>
            {modo === 'entrar' ? 'Criar conta' : 'Entrar'}
          </button>
        </p>
      </section>
    </div>
  )
}

function Painel({ token, email, aoSair }) {
  const [descricao, setDescricao] = useState('')
  const [valor, setValor] = useState('')
  const [data, setData] = useState('')
  const [categoria, setCategoria] = useState('alimentação')
  const [editandoId, setEditandoId] = useState(null)
  const [mesSelecionado, setMesSelecionado] = useState(MES_ATUAL)
  const [gastos, setGastos] = useState([])
  const [resumo, setResumo] = useState(null)
  const [erro, setErro] = useState('')

  // faz o pedido já com o token; se a sessão venceu, volta para o login
  async function pedir(caminho, opcoes = {}) {
    const resposta = await fetch(`${API}${caminho}`, {
      ...opcoes,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
    })
    if (resposta.status === 401 || resposta.status === 403) {
      aoSair('Sua sessão expirou. Entre de novo.')
      throw new Error('sessao')
    }
    return resposta
  }

  async function carregar() {
    try {
      const [respGastos, respResumo] = await Promise.all([
        pedir('/gastos'),
        pedir(`/resumo?mes=${mesSelecionado}`),
      ])
      setGastos(await respGastos.json())
      setResumo(await respResumo.json())
      setErro('')
    } catch {
      setErro('Não consegui falar com a API. O back-end está ligado?')
    }
  }

  // recarrega sempre que o mês escolhido muda
  useEffect(() => {
    carregar()
  }, [mesSelecionado])

  function limparFormulario() {
    setDescricao('')
    setValor('')
    setData('')
    setCategoria('alimentação')
    setEditandoId(null)
  }

  function comecarEdicao(gasto) {
    setEditandoId(gasto.id)
    setDescricao(gasto.descricao)
    setValor(String(gasto.valor))
    setData(gasto.data)
    setCategoria(gasto.categoria)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function salvar(evento) {
    evento.preventDefault()
    const editando = editandoId !== null
    try {
      const resposta = await pedir(
        editando ? `/gastos/${editandoId}` : '/gastos',
        {
          method: editando ? 'PUT' : 'POST',
          body: JSON.stringify({
            descricao,
            valor: Number(valor),
            data,
            categoria,
          }),
        },
      )
      if (!resposta.ok) throw new Error('Falha ao salvar')

      const mesDoGasto = data.slice(0, 7)
      limparFormulario()
      if (mesDoGasto !== mesSelecionado) {
        // pula para o mês do gasto; o useEffect recarrega os dados
        setMesSelecionado(mesDoGasto)
      } else {
        carregar()
      }
    } catch {
      setErro('Não consegui salvar o gasto.')
    }
  }

  async function apagar(id) {
    try {
      const resposta = await pedir(`/gastos/${id}`, { method: 'DELETE' })
      if (!resposta.ok) throw new Error('Falha ao apagar')
      if (id === editandoId) limparFormulario()
      carregar()
    } catch {
      setErro('Não consegui apagar o gasto.')
    }
  }

  const gastosDoMes = gastos.filter((gasto) =>
    gasto.data.startsWith(mesSelecionado),
  )

  const dadosGrafico = resumo
    ? Object.entries(resumo.por_categoria).map(([nome, total]) => ({
        nome,
        total,
      }))
    : []

  return (
    <div className="app">
      <div className="cabecalho">
        <h1 className="titulo">Gerenciador de Gastos</h1>
        <div className="usuario">
          <span>{email}</span>
          <button className="sair" onClick={() => aoSair()}>
            Sair
          </button>
        </div>
      </div>

      {erro && <div className="erro">{erro}</div>}

      {resumo && (
        <section className="secao">
          <div className="titulo-mes">
            <button
              className="seta"
              aria-label="Mês anterior"
              onClick={() => setMesSelecionado(somarMeses(mesSelecionado, -1))}
            >
              ‹
            </button>
            <h2>Resumo de {nomeDoMes(mesSelecionado)}</h2>
            <button
              className="seta"
              aria-label="Próximo mês"
              onClick={() => setMesSelecionado(somarMeses(mesSelecionado, 1))}
            >
              ›
            </button>
          </div>
          {mesSelecionado !== MES_ATUAL && (
            <button
              className="mes-atual"
              onClick={() => setMesSelecionado(MES_ATUAL)}
            >
              Voltar para o mês atual
            </button>
          )}

          <div className="cartoes">
            <div className="cartao total">
              <span>Total</span>
              <strong>{formatarReais(resumo.total)}</strong>
            </div>
            {Object.entries(resumo.por_categoria).map(([nome, total]) => (
              <div className="cartao" key={nome}>
                <span>{nome}</span>
                <strong>{formatarReais(total)}</strong>
              </div>
            ))}
          </div>

          {dadosGrafico.length > 0 && (
            <div className="grafico">
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie
                    data={dadosGrafico}
                    dataKey="total"
                    nameKey="nome"
                    innerRadius={60}
                    outerRadius={95}
                    paddingAngle={3}
                    stroke="none"
                  >
                    {dadosGrafico.map((item, i) => (
                      <Cell key={item.nome} fill={CORES[i % CORES.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(valor) => formatarReais(valor)}
                    contentStyle={{
                      background: '#0f1626',
                      border: '1px solid #1f2a44',
                      borderRadius: 10,
                    }}
                    itemStyle={{ color: '#e5e7eb' }}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      )}

      <section className="secao">
        <h2>{editandoId !== null ? 'Editar gasto' : 'Novo gasto'}</h2>
        <form className="formulario" onSubmit={salvar}>
          <input
            className="largo"
            placeholder="Descrição"
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            required
          />
          <input
            type="number"
            step="0.01"
            placeholder="Valor"
            value={valor}
            onChange={(e) => setValor(e.target.value)}
            required
          />
          <input
            type="date"
            value={data}
            onChange={(e) => setData(e.target.value)}
            required
          />
          <select
            className="largo"
            value={categoria}
            onChange={(e) => setCategoria(e.target.value)}
          >
            <option value="alimentação">Alimentação</option>
            <option value="transporte">Transporte</option>
            <option value="lazer">Lazer</option>
            <option value="outros">Outros</option>
          </select>
          <button className="botao largo" type="submit">
            {editandoId !== null ? 'Salvar alterações' : 'Adicionar'}
          </button>
          {editandoId !== null && (
            <button
              className="botao-secundario largo"
              type="button"
              onClick={limparFormulario}
            >
              Cancelar
            </button>
          )}
        </form>
      </section>

      <section className="secao">
        <h2>Gastos de {nomeDoMes(mesSelecionado)}</h2>
        {gastosDoMes.length === 0 ? (
          <p className="vazio">Nenhum gasto neste mês.</p>
        ) : (
          <ul className="lista">
            {gastosDoMes.map((gasto) => (
              <li className="gasto" key={gasto.id}>
                <div>
                  <div className="nome">{gasto.descricao}</div>
                  <div className="detalhes">
                    {formatarData(gasto.data)} · {gasto.categoria}
                  </div>
                </div>
                <div className="direita">
                  <span className="preco">{formatarReais(gasto.valor)}</span>
                  <button className="editar" onClick={() => comecarEdicao(gasto)}>
                    Editar
                  </button>
                  <button className="apagar" onClick={() => apagar(gasto.id)}>
                    Apagar
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function App() {
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [email, setEmail] = useState(() => localStorage.getItem('email'))
  const [aviso, setAviso] = useState('')

  function entrar(novoToken, novoEmail) {
    localStorage.setItem('token', novoToken)
    localStorage.setItem('email', novoEmail)
    setToken(novoToken)
    setEmail(novoEmail)
    setAviso('')
  }

  function sair(mensagem = '') {
    localStorage.removeItem('token')
    localStorage.removeItem('email')
    setToken(null)
    setEmail(null)
    setAviso(mensagem)
  }

  if (!token) {
    return <Login aoEntrar={entrar} aviso={aviso} />
  }

  return <Painel token={token} email={email} aoSair={sair} />
}

export default App