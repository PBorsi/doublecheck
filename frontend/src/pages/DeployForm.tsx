import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { criarDeploy, listarUsuarios } from '../api/deploys'
import type { ItemDemanda, Usuario } from '../api/deploys'
import { listarItens, listarProdutos, ROTULO_AMBIENTE } from '../api/produtos'
import type { Ambiente, Produto } from '../api/produtos'
import { listarTestes, ROTULO_CRITICIDADE } from '../api/testes'
import type { TesteResumo } from '../api/testes'
import { useAuth } from '../auth/AuthContext'
import ItensDemanda from '../components/ItensDemanda'

const agoraLocal = () => {
  const d = new Date()
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset())
  return d.toISOString().slice(0, 16)
}

export default function DeployForm() {
  const { usuario } = useAuth()
  const navegar = useNavigate()
  const [produtos, setProdutos] = useState<Produto[]>([])
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [ambientes, setAmbientes] = useState<Ambiente[]>([])
  const [testes, setTestes] = useState<TesteResumo[]>([])
  const [produtoId, setProdutoId] = useState('')
  const [ambienteId, setAmbienteId] = useState('')
  const [versao, setVersao] = useState('')
  const [data, setData] = useState(agoraLocal)
  const [responsavelId, setResponsavelId] = useState(() => String(usuario?.id ?? ''))
  const [descricao, setDescricao] = useState('')
  const [itens, setItens] = useState<ItemDemanda[]>([])
  const [selecionados, setSelecionados] = useState<Set<number>>(new Set())
  const [erro, setErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    Promise.all([listarProdutos(), listarUsuarios()])
      .then(([p, u]) => {
        setProdutos(p)
        setUsuarios(u)
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
  }, [])

  function escolherProduto(valor: string) {
    setProdutoId(valor)
    setAmbienteId('')
    setAmbientes([])
    setTestes([])
    setSelecionados(new Set())
    if (!valor) return
    const id = Number(valor)
    Promise.all([listarItens<Ambiente>(id, 'environments'), listarTestes(id, {})])
      .then(([a, t]) => {
        setAmbientes(a)
        setTestes(t)
        setSelecionados(new Set(t.map((x) => x.id))) // por padrão, todos os testes padrão
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar o produto.'))
  }

  const alternar = (id: number) =>
    setSelecionados((atual) => {
      const novo = new Set(atual)
      if (!novo.delete(id)) novo.add(id)
      return novo
    })

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setEnviando(true)
    try {
      const criado = await criarDeploy({
        product_id: Number(produtoId),
        environment_id: Number(ambienteId),
        version_label: versao,
        deployed_at: data,
        responsible_id: responsavelId ? Number(responsavelId) : null,
        description: descricao,
        items: itens,
        test_ids: testes.filter((t) => selecionados.has(t.id)).map((t) => t.id),
      })
      navegar(`/deploys/${criado.id}`)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao criar o deploy.')
      setEnviando(false)
    }
  }

  return (
    <section>
      <p>
        <Link to="/deploys">← Deploys</Link>
      </p>
      <h1>Novo deploy</h1>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      <form onSubmit={salvar} className="formulario largo">
        <div className="grade">
          <div>
            <label htmlFor="d-prod">Produto</label>
            <select id="d-prod" required value={produtoId} onChange={(e) => escolherProduto(e.target.value)}>
              <option value="">Selecione</option>
              {produtos.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="d-amb">Ambiente de destino</label>
            <select id="d-amb" required value={ambienteId} onChange={(e) => setAmbienteId(e.target.value)}>
              <option value="">Selecione</option>
              {ambientes.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} ({ROTULO_AMBIENTE[a.type]})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="d-ver">Versão ou identificação</label>
            <input id="d-ver" required maxLength={80} value={versao} onChange={(e) => setVersao(e.target.value)} />
          </div>
          <div>
            <label htmlFor="d-data">Data da publicação</label>
            <input id="d-data" type="datetime-local" required value={data} onChange={(e) => setData(e.target.value)} />
          </div>
          <div>
            <label htmlFor="d-resp">Responsável pelo deploy</label>
            <select id="d-resp" value={responsavelId} onChange={(e) => setResponsavelId(e.target.value)}>
              {usuarios.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <label htmlFor="d-desc">Descrição das alterações</label>
        <textarea id="d-desc" rows={3} value={descricao} onChange={(e) => setDescricao(e.target.value)} />

        <ItensDemanda itens={itens} onChange={setItens} />

        <fieldset>
          <legend>Testes padrão de regressão</legend>
          {!produtoId ? (
            <p className="muted">Escolha um produto para ver os testes.</p>
          ) : testes.length === 0 ? (
            <p className="muted">Este produto ainda não tem testes padrão.</p>
          ) : (
            <>
              <div className="linha">
                <button type="button" className="secundario" onClick={() => setSelecionados(new Set(testes.map((t) => t.id)))}>
                  Todos
                </button>
                <button
                  type="button"
                  className="secundario"
                  onClick={() =>
                    setSelecionados(new Set(testes.filter((t) => ['critica', 'alta'].includes(t.criticality)).map((t) => t.id)))
                  }
                >
                  Só Crítica e Alta
                </button>
                <button type="button" className="secundario" onClick={() => setSelecionados(new Set())}>
                  Nenhum
                </button>
                <span className="muted">
                  {selecionados.size} de {testes.length} selecionados
                </span>
              </div>
              <ul className="lista">
                {testes.map((t) => (
                  <li key={t.id}>
                    <label className="linha">
                      <input type="checkbox" checked={selecionados.has(t.id)} onChange={() => alternar(t.id)} />
                      {t.name} <span className="muted">({ROTULO_CRITICIDADE[t.criticality]})</span>
                    </label>
                  </li>
                ))}
              </ul>
            </>
          )}
          <p className="muted">Testes específicos da entrega são adicionados na página do deploy.</p>
        </fieldset>

        <div className="linha">
          <button type="submit" disabled={enviando}>
            {enviando ? 'Criando…' : 'Criar deploy'}
          </button>
        </div>
      </form>
    </section>
  )
}
