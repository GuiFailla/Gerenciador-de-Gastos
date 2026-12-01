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
const MES = `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`
const NOME_MES = hoje.toLocaleDateString('pt-BR', {
  month: 'long',
  year: 'numeric',
})

function formatarReais(valor) {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatarData(data) {
  const [ano, mes, dia] = data.split('-')
  return `${dia}/${mes}/${ano}`
}

const CORES = ['#8b5cf6', '#38bdf8', '#34d399', '#f59e0b', '#f472b6']

function App() {
  const [descricao, setDescricao] = useState('')
  const [valor, setValor] = useState('')
  const [data, setData] = useState('')
  const [categoria, setCategoria] = useState('alimentação')
  const [editandoId, setEditandoId] = useState(null)
  const [gastos, setGastos] = useState([])
  const [resumo, setResumo] = useState(null)
  const [erro, setErro] = useState('')

  async function carregar() {
    try {
      const [respGastos, respResumo] = await Promise.all([
        fetch(`${API}/gastos`),
        fetch(`${API}/resumo?mes=${MES}`),
      ])
      setGastos(await respGastos.json())
      setResumo(await respResumo.json())
      setErro('')
    } catch {
      setErro('Não consegui falar com a API. O back-end está ligado?')
    }
  }

  useEffect(() => {
    carregar()
  }, [])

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
      const resposta = await fetch(
        editando ? `${API}/gastos/${editandoId}` : `${API}/gastos`,
        {
          method: editando ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            descricao,
            valor: Number(valor),
            data,
            categoria,
          }),
        },
      )
      if (!resposta.ok) throw new Error('Falha ao salvar')
      limparFormulario()
      carregar()
    } catch {
      setErro('Não consegui salvar o gasto.')
    }
  }

  async function apagar(id) {
    try {
      const resposta = await fetch(`${API}/gastos/${id}`, {
        method: 'DELETE',
      })
      if (!resposta.ok) throw new Error('Falha ao apagar')
      if (id === editandoId) limparFormulario()
      carregar()
    } catch {
      setErro('Não consegui apagar o gasto.')
    }
  }

    const dadosGrafico = resumo
    ? Object.entries(resumo.por_categoria).map(([nome, total]) => ({
        nome,
        total,
      }))
    : []

  return (
    <div className="app">
      <h1 className="titulo">Gerenciador de Gastos</h1>

      {erro && <div className="erro">{erro}</div>}

      {resumo && (
        <section className="secao">
          <h2>Resumo de {NOME_MES}</h2>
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
        <h2>Seus gastos</h2>
        {gastos.length === 0 ? (
          <p className="vazio">Nenhum gasto cadastrado ainda.</p>
        ) : (
          <ul className="lista">
            {gastos.map((gasto) => (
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

export default App