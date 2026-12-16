import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listarDeploys, listarUsuarios, ROTULO_STATUS } from '../api/deploys'
import type { DeployResumo, FiltrosDeploy, StatusDeploy, Usuario } from '../api/deploys'
import { listarItens, listarProdutos } from '../api/produtos'
import type { Ambiente, Produto } from '../api/produtos'

export default function Deploys() {
  const [deploys, setDeploys] = useState<DeployResumo[]>([])
  const [produtos, setProdutos] = useState<Produto[]>([])
  const [ambientes, setAmbientes] = useState<Ambiente[]>([])
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [filtros, setFiltros] = useState<FiltrosDeploy>({})
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    Promise.all([listarProdutos(true), listarUsuarios()])
      .then(async ([p, u]) => {
        setProdutos(p)
        setUsuarios(u)
        const porProduto = await Promise.all(p.map((x) => listarItens<Ambiente>(x.id, 'environments')))
        setAmbientes(porProduto.flat())
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
  }, [])

  useEffect(() => {
    let atual = true
    listarDeploys(filtros)
      .then((d) => {
        if (!atual) return
        setDeploys(d)
        setErro('')
      })
      .catch((e) => atual && setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
      .finally(() => atual && setCarregando(false))
    return () => {
      atual = false
    }
  }, [filtros])

  const ambientesDoFiltro = filtros.product_id
    ? ambientes.filter((a) => a.product_id === Number(filtros.product_id))
    : ambientes

  return (
    <section>
      <h1>Deploys</h1>

      <div className="linha filtros" role="search">
        <input
          aria-label="Buscar por versão"
          placeholder="Buscar por versão"
          value={filtros.q ?? ''}
          onChange={(e) => setFiltros({ ...filtros, q: e.target.value })}
        />
        <select
          aria-label="Produto"
          value={filtros.product_id ?? ''}
          onChange={(e) => setFiltros({ ...filtros, product_id: e.target.value, environment_id: '' })}
        >
          <option value="">Todos os produtos</option>
          {produtos.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Ambiente"
          value={filtros.environment_id ?? ''}
          onChange={(e) => setFiltros({ ...filtros, environment_id: e.target.value })}
        >
          <option value="">Todos os ambientes</option>
          {ambientesDoFiltro.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Status"
          value={filtros.status_deploy ?? ''}
          onChange={(e) => setFiltros({ ...filtros, status_deploy: e.target.value })}
        >
          <option value="">Todos os status</option>
          {Object.entries(ROTULO_STATUS).map(([v, r]) => (
            <option key={v} value={v}>
              {r}
            </option>
          ))}
        </select>
        <span className="espaco" />
        <Link to="/deploys/novo" className="botao">
          Novo deploy
        </Link>
      </div>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {carregando ? (
        <p>Carregando…</p>
      ) : deploys.length === 0 ? (
        <p>Nenhum deploy encontrado.</p>
      ) : (
        <table className="tabela">
          <thead>
            <tr>
              <th>Versão</th>
              <th>Produto</th>
              <th>Ambiente</th>
              <th>Data</th>
              <th>Responsável</th>
              <th>Status</th>
              <th>Progresso</th>
            </tr>
          </thead>
          <tbody>
            {deploys.map((d) => (
              <tr key={d.id}>
                <td>
                  <Link to={`/deploys/${d.id}`}>{d.version_label}</Link>
                </td>
                <td>{produtos.find((p) => p.id === d.product_id)?.name ?? '—'}</td>
                <td>{ambientes.find((a) => a.id === d.environment_id)?.name ?? '—'}</td>
                <td>{new Date(d.deployed_at).toLocaleString('pt-BR')}</td>
                <td>{usuarios.find((u) => u.id === d.responsible_id)?.name ?? '—'}</td>
                <td>
                  <span className={`status status-${d.status}`}>{ROTULO_STATUS[d.status as StatusDeploy]}</span>
                </td>
                <td>
                  {d.executados}/{d.total}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
