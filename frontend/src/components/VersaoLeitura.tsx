import { baixarArquivo } from '../api/client'
import { ROTULO_CRITICIDADE, ROTULO_PAPEL } from '../api/testes'
import type { Versao } from '../api/testes'

function Campo({ titulo, valor }: { titulo: string; valor: string }) {
  if (!valor) return null
  return (
    <>
      <dt>{titulo}</dt>
      <dd className="textoLivre">{valor}</dd>
    </>
  )
}

export default function VersaoLeitura({ versao }: { versao: Versao }) {
  return (
    <div className="bloco">
      <h3>
        Versão {versao.version_no}: {versao.name}
      </h3>
      <p className="muted">
        {new Date(versao.created_at).toLocaleString('pt-BR')}
        {versao.change_note && ` · ${versao.change_note}`}
      </p>
      <dl>
        <Campo titulo="Criticidade" valor={ROTULO_CRITICIDADE[versao.criticality]} />
        <Campo titulo="Tempo estimado" valor={versao.est_minutes != null ? `${versao.est_minutes} min` : ''} />
        <Campo titulo="Descrição" valor={versao.description} />
        <Campo titulo="Objetivo" valor={versao.objective} />
        <Campo titulo="Pré-requisitos" valor={versao.preconditions} />
        <Campo titulo="Resultado esperado" valor={versao.expected_result} />
        <Campo titulo="Evidências esperadas" valor={versao.expected_evidence} />
      </dl>
      {versao.steps.length > 0 && (
        <>
          <h4>Passo a passo</h4>
          <ol>
            {versao.steps.map((p, i) => (
              <li key={i}>
                {p.action}
                {p.data && <div className="muted">Dados: {p.data}</div>}
                {p.expected && <div className="muted">Esperado: {p.expected}</div>}
              </li>
            ))}
          </ol>
        </>
      )}
      {versao.files.length > 0 && (
        <>
          <h4>Arquivos</h4>
          <ul className="lista">
            {versao.files.map((a) => (
              <li key={a.file_id} className="linha">
                <span>
                  {a.filename} <span className="muted">({ROTULO_PAPEL[a.role]})</span>
                </span>
                <button type="button" className="secundario" onClick={() => void baixarArquivo(a.file_id, a.filename)}>
                  Baixar
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
