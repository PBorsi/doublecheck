import { useEffect, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { adicionarAoChecklist } from '../api/deploys'
import { baixarArquivo, enviarArquivo } from '../api/client'
import { listarItens } from '../api/produtos'
import type { ItemNomeado } from '../api/produtos'
import {
  atualizarTeste,
  criarTeste,
  listarVersoes,
  obterTeste,
  obterVersao,
  ROTULO_CRITICIDADE,
  ROTULO_EXECUCAO,
  ROTULO_PAPEL,
} from '../api/testes'
import type {
  ArquivoTeste,
  Criticidade,
  PapelArquivo,
  Teste,
  TesteEntrada,
  TipoExecucao,
  TipoTeste,
  Versao,
  VersaoResumo,
} from '../api/testes'
import VersaoLeitura from '../components/VersaoLeitura'

const VAZIO: TesteEntrada = {
  module_id: null,
  category_id: null,
  execution_type: 'manual',
  kind: 'padrao',
  active: true,
  name: '',
  description: '',
  objective: '',
  preconditions: '',
  steps: [],
  expected_result: '',
  expected_evidence: '',
  criticality: 'media',
  est_minutes: null,
  files: [],
  change_note: '',
}

function paraEntrada(t: Teste): { form: TesteEntrada; arquivos: ArquivoTeste[] } {
  const v = t.version
  return {
    arquivos: v.files,
    form: {
      module_id: t.module_id,
      category_id: t.category_id,
      execution_type: t.execution_type,
      kind: t.kind,
      active: t.active,
      name: v.name,
      description: v.description,
      objective: v.objective,
      preconditions: v.preconditions,
      steps: v.steps,
      expected_result: v.expected_result,
      expected_evidence: v.expected_evidence,
      criticality: v.criticality,
      est_minutes: v.est_minutes,
      files: v.files.map((a) => ({ file_id: a.file_id, role: a.role })),
      change_note: '',
    },
  }
}

export default function TesteForm() {
  const params = useParams()
  const produtoId = Number(params.id)
  const testeId = params.tid ? Number(params.tid) : null
  const navegar = useNavigate()
  const [busca] = useSearchParams()
  const deployOrigem = busca.get('deploy') ? Number(busca.get('deploy')) : null

  const [form, setForm] = useState<TesteEntrada>(() => ({
    ...VAZIO,
    kind: busca.get('tipo') === 'especifico' ? 'especifico' : 'padrao',
  }))
  const [arquivos, setArquivos] = useState<ArquivoTeste[]>([])
  const [modulos, setModulos] = useState<ItemNomeado[]>([])
  const [categorias, setCategorias] = useState<ItemNomeado[]>([])
  const [versoes, setVersoes] = useState<VersaoResumo[]>([])
  const [versaoAberta, setVersaoAberta] = useState<Versao | null>(null)
  const [papelNovo, setPapelNovo] = useState<PapelArquivo>('referencia')
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [carregando, setCarregando] = useState(testeId !== null)

  useEffect(() => {
    Promise.all([
      listarItens<ItemNomeado>(produtoId, 'modules'),
      listarItens<ItemNomeado>(produtoId, 'categories'),
    ])
      .then(([m, c]) => {
        setModulos(m)
        setCategorias(c)
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
  }, [produtoId])

  useEffect(() => {
    if (testeId === null) return
    Promise.all([obterTeste(produtoId, testeId), listarVersoes(produtoId, testeId)])
      .then(([t, v]) => {
        const { form: f, arquivos: a } = paraEntrada(t)
        setForm(f)
        setArquivos(a)
        setVersoes(v)
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
      .finally(() => setCarregando(false))
  }, [produtoId, testeId])

  const alterar = <K extends keyof TesteEntrada>(campo: K, valor: TesteEntrada[K]) =>
    setForm((f) => ({ ...f, [campo]: valor }))

  function alterarPasso(i: number, campo: 'action' | 'data' | 'expected', valor: string) {
    alterar(
      'steps',
      form.steps.map((p, idx) => (idx === i ? { ...p, [campo]: valor } : p)),
    )
  }

  function moverPasso(i: number, delta: -1 | 1) {
    const j = i + delta
    if (j < 0 || j >= form.steps.length) return
    const passos = [...form.steps]
    ;[passos[i], passos[j]] = [passos[j], passos[i]]
    alterar('steps', passos)
  }

  async function anexar(evento: ChangeEvent<HTMLInputElement>) {
    const arquivo = evento.target.files?.[0]
    evento.target.value = ''
    if (!arquivo) return
    setErro('')
    setEnviando(true)
    try {
      const enviado = await enviarArquivo(arquivo)
      setArquivos((a) => [
        ...a,
        { file_id: enviado.id, filename: enviado.filename, size: enviado.size, role: papelNovo },
      ])
      setForm((f) => ({ ...f, files: [...f.files, { file_id: enviado.id, role: papelNovo }] }))
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao enviar o arquivo.')
    } finally {
      setEnviando(false)
    }
  }

  function desanexar(id: number) {
    setArquivos((a) => a.filter((x) => x.file_id !== id))
    setForm((f) => ({ ...f, files: f.files.filter((x) => x.file_id !== id) }))
  }

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setAviso('')
    try {
      if (testeId === null) {
        const criado = await criarTeste(produtoId, form)
        if (deployOrigem !== null) {
          await adicionarAoChecklist(deployOrigem, criado.id)
          navegar(`/deploys/${deployOrigem}`, { replace: true })
          return
        }
        navegar(`/produtos/${produtoId}/testes/${criado.id}`, { replace: true })
        return
      }
      const antes = versoes[0]?.version_no
      const t = await atualizarTeste(produtoId, testeId, form)
      const { form: f, arquivos: a } = paraEntrada(t)
      setForm(f)
      setArquivos(a)
      setVersoes(await listarVersoes(produtoId, testeId))
      setVersaoAberta(null)
      setAviso(
        t.version.version_no !== antes
          ? `Salvo como versão ${t.version.version_no}.`
          : 'Salvo. Nenhuma alteração de conteúdo, a versão continua a mesma.',
      )
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao salvar.')
    }
  }

  async function verVersao(numero: number) {
    if (testeId === null) return
    try {
      setVersaoAberta((await obterVersao(produtoId, testeId, numero)).version)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao carregar a versão.')
    }
  }

  if (carregando) return <p>Carregando…</p>

  return (
    <section>
      <p>
        <Link to={`/produtos/${produtoId}/testes`}>← Biblioteca de testes</Link>
      </p>
      <h1>{testeId === null ? 'Novo teste' : form.name || 'Teste'}</h1>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {aviso && <p role="status">{aviso}</p>}

      <form onSubmit={salvar} className="formulario largo">
        <label htmlFor="t-nome">Nome</label>
        <input id="t-nome" required value={form.name} onChange={(e) => alterar('name', e.target.value)} />

        <div className="grade">
          <div>
            <label htmlFor="t-mod">Módulo</label>
            <select
              id="t-mod"
              value={form.module_id ?? ''}
              onChange={(e) => alterar('module_id', e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">Sem módulo</option>
              {modulos.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="t-cat">Categoria</label>
            <select
              id="t-cat"
              value={form.category_id ?? ''}
              onChange={(e) => alterar('category_id', e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">Sem categoria</option>
              {categorias.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="t-crit">Criticidade</label>
            <select
              id="t-crit"
              value={form.criticality}
              onChange={(e) => alterar('criticality', e.target.value as Criticidade)}
            >
              {Object.entries(ROTULO_CRITICIDADE).map(([v, r]) => (
                <option key={v} value={v}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="t-exec">Tipo de execução</label>
            <select
              id="t-exec"
              value={form.execution_type}
              onChange={(e) => alterar('execution_type', e.target.value as TipoExecucao)}
            >
              {Object.entries(ROTULO_EXECUCAO).map(([v, r]) => (
                <option key={v} value={v}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="t-kind">Tipo do teste</label>
            <select
              id="t-kind"
              value={form.kind}
              onChange={(e) => alterar('kind', e.target.value as TipoTeste)}
            >
              <option value="padrao">Padrão (regressão)</option>
              <option value="especifico">Específico de deploy</option>
            </select>
          </div>
          <div>
            <label htmlFor="t-tempo">Tempo estimado (min)</label>
            <input
              id="t-tempo"
              type="number"
              min={0}
              max={10000}
              value={form.est_minutes ?? ''}
              onChange={(e) => alterar('est_minutes', e.target.value === '' ? null : Number(e.target.value))}
            />
          </div>
        </div>

        <label htmlFor="t-desc">Descrição</label>
        <textarea id="t-desc" rows={3} value={form.description} onChange={(e) => alterar('description', e.target.value)} />
        <label htmlFor="t-obj">Objetivo</label>
        <textarea id="t-obj" rows={2} value={form.objective} onChange={(e) => alterar('objective', e.target.value)} />
        <label htmlFor="t-pre">Pré-requisitos</label>
        <textarea id="t-pre" rows={2} value={form.preconditions} onChange={(e) => alterar('preconditions', e.target.value)} />

        <fieldset>
          <legend>Passo a passo</legend>
          {form.steps.length === 0 && <p className="muted">Nenhum passo.</p>}
          {form.steps.map((p, i) => (
            <div key={i} className="passo">
              <strong>Passo {i + 1}</strong>
              <label htmlFor={`p-a-${i}`}>Ação</label>
              <input id={`p-a-${i}`} required value={p.action} onChange={(e) => alterarPasso(i, 'action', e.target.value)} />
              <label htmlFor={`p-d-${i}`}>Dados de entrada</label>
              <input id={`p-d-${i}`} value={p.data} onChange={(e) => alterarPasso(i, 'data', e.target.value)} />
              <label htmlFor={`p-e-${i}`}>Resultado esperado do passo</label>
              <input id={`p-e-${i}`} value={p.expected} onChange={(e) => alterarPasso(i, 'expected', e.target.value)} />
              <div className="linha">
                <button type="button" className="secundario" onClick={() => moverPasso(i, -1)} disabled={i === 0}>
                  Subir
                </button>
                <button
                  type="button"
                  className="secundario"
                  onClick={() => moverPasso(i, 1)}
                  disabled={i === form.steps.length - 1}
                >
                  Descer
                </button>
                <button
                  type="button"
                  className="secundario"
                  onClick={() => alterar('steps', form.steps.filter((_, idx) => idx !== i))}
                >
                  Remover
                </button>
              </div>
            </div>
          ))}
          <button
            type="button"
            className="secundario"
            onClick={() => alterar('steps', [...form.steps, { action: '', data: '', expected: '' }])}
          >
            Adicionar passo
          </button>
        </fieldset>

        <label htmlFor="t-res">Resultado esperado</label>
        <textarea id="t-res" rows={2} value={form.expected_result} onChange={(e) => alterar('expected_result', e.target.value)} />
        <label htmlFor="t-evid">Evidências esperadas</label>
        <textarea id="t-evid" rows={2} value={form.expected_evidence} onChange={(e) => alterar('expected_evidence', e.target.value)} />

        <fieldset>
          <legend>Arquivos do teste</legend>
          {arquivos.length === 0 && <p className="muted">Nenhum arquivo.</p>}
          <ul className="lista">
            {arquivos.map((a) => (
              <li key={a.file_id} className="linha">
                <span>
                  {a.filename} <span className="muted">({ROTULO_PAPEL[a.role]})</span>
                </span>
                <button type="button" className="secundario" onClick={() => void baixarArquivo(a.file_id, a.filename)}>
                  Baixar
                </button>
                <button type="button" className="secundario" onClick={() => desanexar(a.file_id)}>
                  Remover
                </button>
              </li>
            ))}
          </ul>
          <div className="linha">
            <label htmlFor="t-papel">Papel do novo arquivo</label>
            <select id="t-papel" value={papelNovo} onChange={(e) => setPapelNovo(e.target.value as PapelArquivo)}>
              {Object.entries(ROTULO_PAPEL).map(([v, r]) => (
                <option key={v} value={v}>
                  {r}
                </option>
              ))}
            </select>
            <label htmlFor="t-arquivo">Arquivo</label>
            <input id="t-arquivo" type="file" onChange={(e) => void anexar(e)} disabled={enviando} />
            {enviando && <span role="status">Enviando…</span>}
          </div>
        </fieldset>

        {testeId !== null && (
          <>
            <label htmlFor="t-nota">O que mudou nesta versão (opcional)</label>
            <input id="t-nota" value={form.change_note} onChange={(e) => alterar('change_note', e.target.value)} />
            <label className="linha">
              <input type="checkbox" checked={!form.active} onChange={(e) => alterar('active', !e.target.checked)} />
              Teste arquivado (não aparece nos novos deploys)
            </label>
          </>
        )}

        <div className="linha">
          <button type="submit" disabled={enviando}>
            {testeId === null ? 'Criar teste' : 'Salvar'}
          </button>
        </div>
      </form>

      {testeId !== null && (
        <section className="bloco">
          <h2>Histórico de versões</h2>
          <ul className="lista">
            {versoes.map((v) => (
              <li key={v.version_no} className="linha">
                <span>
                  <strong>v{v.version_no}</strong> · {new Date(v.created_at).toLocaleString('pt-BR')}
                  {v.change_note && <span className="muted"> · {v.change_note}</span>}
                </span>
                <button type="button" className="secundario" onClick={() => void verVersao(v.version_no)}>
                  Ver
                </button>
              </li>
            ))}
          </ul>
          {versaoAberta && <VersaoLeitura versao={versaoAberta} />}
        </section>
      )}
    </section>
  )
}
