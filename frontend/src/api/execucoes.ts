import { chamarApi } from './client'
import type { ResultadoExecucao, StatusDeploy } from './deploys'
import type { Versao } from './testes'

export type EstadoExecucao = 'pendente' | 'em_andamento' | 'concluido'

export const ROTULO_ESTADO: Record<EstadoExecucao, string> = {
  pendente: 'Pendente',
  em_andamento: 'Em andamento',
  concluido: 'Concluído',
}

export type TipoAnexo = 'evidencia' | 'resultado'

export const ROTULO_ANEXO: Record<TipoAnexo, string> = {
  evidencia: 'Evidência',
  resultado: 'Arquivo resultante',
}

export interface Anexo {
  id: number
  kind: TipoAnexo
  file_id: number
  filename: string
  size: number
  created_by: number
  created_at: string
}

export interface EventoExecucao {
  actor_id: number
  from_result: ResultadoExecucao
  to_result: ResultadoExecucao
  note: string
  at: string
}

export interface Execucao {
  id: number
  scope: 'padrao' | 'especifico'
  result: ResultadoExecucao
  estado: EstadoExecucao
  executed_by: number | null
  started_at: string | null
  finished_at: string | null
  notes: string
  deploy: {
    id: number
    product_id: number
    environment_id: number
    version_label: string
    status: StatusDeploy
    locked: boolean
  }
  test_case_id: number
  test_kind: string
  test: Versao
  attachments: Anexo[]
  events: EventoExecucao[]
}

export const obterExecucao = (id: number) => chamarApi<Execucao>('GET', `/executions/${id}`)

export const registrarResultado = (id: number, result: ResultadoExecucao, notes: string) =>
  chamarApi<Execucao>('POST', `/executions/${id}/result`, { result, notes })

export const anexarArquivo = (id: number, fileId: number, kind: TipoAnexo) =>
  chamarApi<Execucao>('POST', `/executions/${id}/attachments`, { file_id: fileId, kind })

export const removerAnexo = (id: number, anexoId: number) =>
  chamarApi<Execucao>('DELETE', `/executions/${id}/attachments/${anexoId}`)
