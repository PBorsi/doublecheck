import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  adicionarAoChecklist,
  atualizarDeploy,
  listarUsuarios,
  obterDeploy,
  removerDoChecklist,
  ROTULO_RESULTADO,
  ROTULO_STATUS,
} from '../api/deploys'
import type { Deploy, ItemDemanda, Usuario } from '../api/deploys'
import { listarItens, obterProduto, ROTULO_AMBIENTE } from '../api/produtos'
import type { Ambiente, ItemNomeado, Produto } from '../api/produtos'
import { listarTestes, ROTULO_CRITICIDADE } from '../api/testes'
import type { TesteResumo } from '../api/testes'
import { ROTULO_ESTADO } from '../api/execucoes'
import ItensDemanda from '../components/ItensDemanda'

const DECIDIDOS = ['aprovado', 'aprovado_com_ressalvas', 'reprovado']

export default function DeployDetalhe() {
  const deployId = Number(useParams().id)
  const [deploy, setDeploy] = useState<Deploy | null>(null)
  const [produto, setProduto] = useState<Produto | null>(null)
  const [ambientes, setAmbientes] = useState<Ambiente[]>([])
  const [modulos, setModulos] = useState<ItemNomeado[]>([])
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [disponiveis, setDisponiveis] = useState<TesteResumo[]>([])
  const [testeEscolhido, setTesteEscolhido] = useState('')
  const [editando, setEditando] = useState(false)
  const [rascunho, setRascunho] = useState({ version_label: '', deployed_at: '', environment_id: '', responsible_id: '', description: '' })
  const [itens, setItens] = useState<ItemDemanda[]>([])
  const [erro, setErro] = useState('')

  const carregar = useCallback(async () => {
    try {
      const d = await obterDeploy(deployId)
      setDeploy(d)
      const [p, a, m, u, t] = await Promise.all([
        obterProduto(d.product_id),
        listarItens<Ambiente>(d.product_id, 'environments'),
        listarItens<ItemNomeado>(d.product_id, 'modules'),
        listarUsuarios(),
        listarTestes(d.product_id, { tipo: 'todos' }),
      ])
      setProduto(p)
      setAmbientes(a)
      setModulos(m)
      setUsuarios(u)
      setDisponiveis(t)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao carregar.')
    }
  }, [deployId])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void carregar()
  }, [carregar])

  if (!deploy) {
    return erro ? (
      <p role="alert" className="erro">
        {erro}
      </p>
    ) : (
      <p>Carregando…</p>
    )
  }

  const travado = DECIDIDOS.includes(deploy.status)
  const noChecklist = new Set(deploy.checklist.map((i) => i.test_case_id))
  const opcoes = disponiveis.filter((t) => !noChecklist.has(t.id))
  const nomeUsuario = (id: number | null) => usuarios.find((u) => u.id === id)?.name ?? '—'
  const ambiente = ambientes.find((a) => a.id === deploy.environment_id)

  function iniciarEdicao(d: Deploy) {
    setRascunho({
      version_label: d.version_label,
      deployed_at: d.deployed_at.slice(0, 16),
      environment_id: String(d.environment_id),
      responsible_id: String(d.responsible_id),
      description: d.description,
    })
    setItens(d.items)
    setEditando(true)
  }

  async function executar(acao: () => Promise<Deploy>) {
    setErro('')
    try {
      setDeploy(await acao())
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha na operação.')
    }
  }

  async function salvarEdicao(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    try {
      setDeploy(
        await atualizarDeploy(deployId, {
          version_label: rascunho.version_label,
          deployed_at: rascunho.deployed_at,
          environment_id: Number(rascunho.environment_id),
          responsible_id: Number(rascunho.responsible_id),
          description: rascunho.description,
          items: itens,
        }),
      )
      setEditando(false)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao salvar.')
    }
  }

  const rotuloModulo = (id: number | null) => modulos.find((m) => m.id === id)?.name ?? '—'

  return (
    <section>
      <p>
        <Link to="/deploys">← Deploys</Link>
      </p>
      <h1>
        {produto?.name} · {deploy.version_label}
      </h1>
      <p>
        <span className={`status status-${deploy.status}`}>{ROTULO_STATUS[deploy.status]}</span>
      </p>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {editando ? (
        <form onSubmit={salvarEdicao} className="bloco formulario largo">
          <h2>Editar deploy</h2>
          <label htmlFor="e-ver">Versão</label>
          <input id="e-ver" required value={rascunho.version_label} onChange={(e) => setRascunho({ ...rascunho, version_label: e.target.value })} />
          <label htmlFor="e-amb">Ambiente</label>
          <select id="e-amb" value={rascunho.environment_id} onChange={(e) => setRascunho({ ...rascunho, environment_id: e.target.value })}>
            {ambientes.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <label htmlFor="e-data">Data da publicação</label>
          <input id="e-data" type="datetime-local" required value={rascunho.deployed_at} onChange={(e) => setRascunho({ ...rascunho, deployed_at: e.target.value })} />
          <label htmlFor="e-resp">Responsável</label>
          <select id="e-resp" value={rascunho.responsible_id} onChange={(e) => setRascunho({ ...rascunho, responsible_id: e.target.value })}>
            {usuarios.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name}
              </option>
            ))}
          </select>
          <label htmlFor="e-desc">Descrição</label>
          <textarea id="e-desc" rows={3} value={rascunho.description} onChange={(e) => setRascunho({ ...rascunho, description: e.target.value })} />
          <ItensDemanda itens={itens} onChange={setItens} />
          <div className="linha">
            <button type="submit">Salvar</button>
            <button type="button" className="secundario" onClick={() => setEditando(false)}>
              Cancelar
            </button>
          </div>
        </form>
      ) : (
        <div className="bloco">
          <dl>
            <dt>Ambiente</dt>
            <dd>{ambiente ? `${ambiente.name} (${ROTULO_AMBIENTE[ambiente.type]})` : '—'}</dd>
            <dt>Data da publicação</dt>
            <dd>{new Date(deploy.deployed_at).toLocaleString('pt-BR')}</dd>
            <dt>Responsável</dt>
            <dd>{nomeUsuario(deploy.responsible_id)}</dd>
            {deploy.description && (
              <>
                <dt>Descrição das alterações</dt>
                <dd className="textoLivre">{deploy.description}</dd>
              </>
            )}
          </dl>
          {deploy.items.length > 0 && (
            <>
              <h3>Demandas relacionadas</h3>
              <ul>
                {deploy.items.map((i, idx) => (
                  <li key={idx}>
                    <strong>{i.key}</strong> {i.title}
                  </li>
                ))}
              </ul>
            </>
          )}
          {travado ? (
            <p className="muted">Deploy com decisão final registrada. Não pode mais ser alterado.</p>
          ) : (
            <button type="button" className="secundario" onClick={() => iniciarEdicao(deploy)}>
              Editar dados
            </button>
          )}
        </div>
      )}

      <section className="bloco">
        <h2>Checklist de validação</h2>
        {deploy.checklist.length > 0 && (
          <p className="muted">
            {deploy.checklist.filter((i) => i.estado === 'concluido').length} de {deploy.checklist.length} concluídos
          </p>
        )}
        {deploy.checklist.length === 0 ? (
          <p className="muted">Nenhum teste no checklist.</p>
        ) : (
          <table className="tabela">
            <thead>
              <tr>
                <th>Teste</th>
                <th>Tipo</th>
                <th>Módulo</th>
                <th>Criticidade</th>
                <th>Versão</th>
                <th>Resultado</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {deploy.checklist.map((i) => (
                <tr key={i.execution_id}>
                  <td>
                    <Link to={`/execucoes/${i.execution_id}`}>{i.name}</Link>
                  </td>
                  <td>{i.scope === 'padrao' ? 'Regressão' : 'Específico'}</td>
                  <td>{rotuloModulo(i.module_id)}</td>
                  <td>{ROTULO_CRITICIDADE[i.criticality]}</td>
                  <td>v{i.version_no}</td>
                  <td>
                    {i.estado === 'concluido' ? ROTULO_RESULTADO[i.result] : ROTULO_ESTADO[i.estado]}
                  </td>
                  <td>
                    {!travado && i.result === 'nao_executado' && (
                      <button
                        type="button"
                        className="secundario"
                        onClick={() => {
                          if (window.confirm(`Remover "${i.name}" do checklist?`))
                            void executar(() => removerDoChecklist(deployId, i.execution_id))
                        }}
                      >
                        Remover
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {!travado && (
          <div className="linha" style={{ marginTop: 16 }}>
            <label htmlFor="add-teste">Adicionar teste</label>
            <select id="add-teste" value={testeEscolhido} onChange={(e) => setTesteEscolhido(e.target.value)}>
              <option value="">Selecione</option>
              {opcoes.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name} ({t.kind === 'padrao' ? 'regressão' : 'específico'})
                </option>
              ))}
            </select>
            <button
              type="button"
              disabled={!testeEscolhido}
              onClick={() => {
                const id = Number(testeEscolhido)
                setTesteEscolhido('')
                void executar(() => adicionarAoChecklist(deployId, id))
              }}
            >
              Adicionar
            </button>
            <Link to={`/produtos/${deploy.product_id}/testes/novo?tipo=especifico&deploy=${deploy.id}`}>
              Criar teste específico
            </Link>
          </div>
        )}
      </section>
    </section>
  )
}
