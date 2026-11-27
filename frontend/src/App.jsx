import { useEffect, useState } from 'react'

const API = 'http://127.0.0.1:8000'
const hoje = new Date()
const MES = `${hoje.getFullYear()}-${String(hoje.getMonth() + 1).padStart(2, '0')}`

function App() {
  const [descricao, setDescricao] = useState('')
  const [valor, setValor] = useState('')
  const [data, setData] = useState('')
  const [categoria, setCategoria] = useState('alimentação')
  const [gastos, setGastos] = useState([])
  const [erro, setErro] = useState('')
  const [resumo, setResumo] = useState(null)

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

  async function adicionar(evento) {
    evento.preventDefault()
    try {
      const resposta = await fetch(`${API}/gastos`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          descricao,
          valor: Number(valor),
          data,
          categoria,
        }),
      })
      if (!resposta.ok) throw new Error('Falha ao salvar')
      setDescricao('')
      setValor('')
      setData('')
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
      carregar()
    } catch {
      setErro('Não consegui apagar o gasto.')
    }
  }

  return (
    <div>
      <h1>Gerenciador de Gastos</h1>

      {erro && <p style={{ color: 'red' }}>{erro}</p>}
      
      {resumo && (
        <div>
          <h2>Resumo de {MES}</h2>
          <p>Total: R$ {resumo.total.toFixed(2)}</p>
          <ul>
            {Object.entries(resumo.por_categoria).map(([nome, total]) => (
              <li key={nome}>
                {nome}: R$ {total.toFixed(2)}
              </li>
            ))}
          </ul>
        </div>
      )}

      <form onSubmit={adicionar}>
        <input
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
          value={categoria}
          onChange={(e) => setCategoria(e.target.value)}
        >
          <option value="alimentação">Alimentação</option>
          <option value="transporte">Transporte</option>
          <option value="lazer">Lazer</option>
          <option value="outros">Outros</option>
        </select>
        <button type="submit">Adicionar</button>
      </form>

      <ul>
        {gastos.map((gasto) => (
          <li key={gasto.id}>
            {gasto.data} - {gasto.descricao} ({gasto.categoria}): R${' '}
            {gasto.valor.toFixed(2)}{' '}
            <button onClick={() => apagar(gasto.id)}>Apagar</button>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default App