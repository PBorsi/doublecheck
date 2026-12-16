import { useCallback, useEffect, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { baixarArquivo, enviarArquivo } from '../api/client'
import { listarUsuarios, ROTULO_RESULTADO, ROTULO_STATUS } from '../api/deploys'
import type { ResultadoExecucao, Usuario } from '../api/deploys'
import { anexarArquivo, obterExecucao, registrarResultado, removerAnexo, ROTULO_ANEXO, ROTULO_ESTADO } from '../api/execucoes'
import type { Execucao, TipoAnexo } from '../api/execucoes'
import VersaoLeitura from '../components/VersaoLeitura'

const OPCOES: ResultadoExecucao[] = ['aprovado', 'aprovado_com_ressalvas', 'reprovado', 'bloqueado', 'nao_executado']
const EXIGEM_OBSERVACAO: ResultadoExecucao[] = ['reprovado', 'bloqueado']

export default function ExecucaoDetalhe() {
  const execucaoId = Number(useParams().id)
  const [execucao, setExecucao] = useState<Execucao | null>(null)
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [resultado, setResultado] = useState<ResultadoExecucao>('nao_executado')
  const [observacao, setObservacao] = useState('')
  const [tipoAnexo, setTipoAnexo] = useState<TipoAnexo>('evidencia')
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')
  const [enviando, setEnviando] = useState(false)

  const aplicar = useCallback((e: Execucao) => {
    setExecucao(e)
    setResultado(e.result)
    setObservacao(e.notes)
  }, [])

  useEffect(() => {
    Promise.all([obterExecucao(execucaoId), listarUsuarios()])
      .then(([e, u]) => {
        aplicar(e)
        setUsuarios(u)
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
  }, [execucaoId, aplicar])

  if (!execucao) {
    return erro ? (
      <p role="alert" className="erro">
        {erro}
      </p>
    ) : (
      <p>Carregando…</p>
    )
  }

  const travado = execucao.deploy.locked
  const nome = (id: number | null) => usuarios.find((u) => u.id === id)?.name ?? '—'
  const precisaObservacao = EXIGEM_OBSERVACAO.includes(resultado) && !observacao.trim()

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setAviso('')
    try {
      aplicar(await registrarResultado(execucaoId, resultado, observacao))
      setAviso('Resultado registrado.')
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao salvar.')
    }
  }

  async function anexar(evento: ChangeEvent<HTMLInputElement>) {
    const arquivo = evento.target.files?.[0]
    evento.target.value = ''
    if (!arquivo) return
    setErro('')
    setAviso('')
    setEnviando(true)
    try {
      const enviado = await enviarArquivo(arquivo)
      const atualizada = await anexarArquivo(execucaoId, enviado.id, tipoAnexo)
      // Anexar não altera o que foi digitado e ainda não salvo no formulário.
      setExecucao(atualizada)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao anexar o arquivo.')
    } finally {
      setEnviando(false)
    }
  }

  async function desanexar(id: number, nomeArquivo: string) {
    if (!window.confirm(`Remover "${nomeArquivo}" desta execução?`)) return
    setErro('')
    try {
      setExecucao(await removerAnexo(execucaoId, id))
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao remover o anexo.')
    }
  }

  return (
    <section>
      <p>
        <Link to={`/deploys/${execucao.deploy.id}`}>← Deploy {execucao.deploy.version_label}</Link>
      </p>
      <h1>{execucao.test.name}</h1>
      <p>
        <span className={`status status-${execucao.deploy.status}`}>{ROTULO_STATUS[execucao.deploy.status]}</span>{' '}
        <span className="muted">
          {execucao.scope === 'padrao' ? 'Regressão' : 'Específico'} · {ROTULO_ESTADO[execucao.estado]}
          {execucao.executed_by !== null && ` · por ${nome(execucao.executed_by)}`}
        </span>
      </p>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {travado && (
        <p role="status" className="muted">
          O deploy já tem decisão final. Esta execução está somente para consulta.
        </p>
      )}

      <h2>Instruções</h2>
      <VersaoLeitura versao={execucao.test} />

      <form onSubmit={salvar} className="bloco formulario largo">
        <h2>Resultado</h2>
        <fieldset disabled={travado}>
          <legend>Resultado da execução</legend>
          {OPCOES.map((op) => (
            <label key={op} className="linha">
              <input type="radio" name="resultado" value={op} checked={resultado === op} onChange={() => setResultado(op)} />
              {ROTULO_RESULTADO[op]}
            </label>
          ))}
        </fieldset>
        <label htmlFor="x-obs">
          Observações{EXIGEM_OBSERVACAO.includes(resultado) && ' (obrigatórias para este resultado)'}
        </label>
        <textarea
          id="x-obs"
          rows={4}
          disabled={travado}
          required={EXIGEM_OBSERVACAO.includes(resultado)}
          value={observacao}
          onChange={(e) => setObservacao(e.target.value)}
        />
        {aviso && <p role="status">{aviso}</p>}
        {!travado && (
          <div className="linha">
            <button type="submit" disabled={precisaObservacao}>
              Salvar resultado
            </button>
          </div>
        )}
      </form>

      <section className="bloco">
        <h2>Arquivos e evidências</h2>
        <p className="muted">Anexos são salvos na hora, sem depender do botão "Salvar resultado".</p>
        {execucao.attachments.length === 0 && <p className="muted">Nenhum anexo.</p>}
        <ul className="lista">
          {execucao.attachments.map((a) => (
            <li key={a.id} className="linha">
              <span>
                {a.filename} <span className="muted">({ROTULO_ANEXO[a.kind]} · {nome(a.created_by)})</span>
              </span>
              <button type="button" className="secundario" onClick={() => void baixarArquivo(a.file_id, a.filename)}>
                Baixar
              </button>
              {!travado && (
                <button type="button" className="secundario" onClick={() => void desanexar(a.id, a.filename)}>
                  Remover
                </button>
              )}
            </li>
          ))}
        </ul>
        {!travado && (
          <div className="linha">
            <label htmlFor="x-tipo">Tipo do anexo</label>
            <select id="x-tipo" value={tipoAnexo} onChange={(e) => setTipoAnexo(e.target.value as TipoAnexo)}>
              <option value="evidencia">Evidência (captura de tela, documento)</option>
              <option value="resultado">Arquivo resultante do processo</option>
            </select>
            <label htmlFor="x-arquivo">Arquivo</label>
            <input id="x-arquivo" type="file" disabled={enviando} onChange={(e) => void anexar(e)} />
            {enviando && <span role="status">Enviando…</span>}
          </div>
        )}
      </section>

      <section className="bloco">
        <h2>Histórico da execução</h2>
        {execucao.events.length === 0 ? (
          <p className="muted">Nenhum resultado registrado ainda.</p>
        ) : (
          <ul className="lista">
            {execucao.events.map((ev, i) => (
              <li key={i}>
                <strong>{new Date(ev.at).toLocaleString('pt-BR')}</strong> · {nome(ev.actor_id)}:{' '}
                {ROTULO_RESULTADO[ev.from_result]} → {ROTULO_RESULTADO[ev.to_result]}
                {ev.note && <div className="muted textoLivre">{ev.note}</div>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </section>
  )
}
