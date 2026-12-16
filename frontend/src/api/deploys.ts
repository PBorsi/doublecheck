import { chamarApi } from './client'

export type StatusDeploy =
  | 'aguardando_validacao'
  | 'em_validacao'
  | 'aprovado_com_ressalvas'
  | 'aprovado'
  | 'reprovado'

export const ROTULO_STATUS: Record<StatusDeploy, string> = {
  aguardando_validacao: 'Aguardando validação',
  em_validacao: 'Em validação',
  aprovado_com_ressalvas: 'Aprovado com ressalvas',
  aprovado: 'Aprovado',
  reprovado: 'Reprovado',
}

export type ResultadoExecucao =
  | 'nao_executado'
  | 'aprovado'
  | 'aprovado_com_ressalvas'
  | 'reprovado'
  | 'bloqueado'

export const ROTULO_RESULTADO: Record<ResultadoExecucao, string> = {
  nao_executado: 'Não executado',
  aprovado: 'Aprovado',
  aprovado_com_ressalvas: 'Aprovado com ressalvas',
  reprovado: 'Reprovado',
  bloqueado: 'Bloqueado',
}

export interface ItemDemanda {
  key: string
  title: string
}

export interface ItemChecklist {
  execution_id: number
  test_case_id: number
  name: string
  kind: 'padrao' | 'especifico'
  scope: 'padrao' | 'especifico'
  criticality: 'critica' | 'alta' | 'media' | 'baixa'
  version_no: number
  module_id: number | null
  category_id: number | null
  result: ResultadoExecucao
  estado: 'pendente' | 'em_andamento' | 'concluido'
  executed_by: number | null
  started_at: string | null
  finished_at: string | null
}

export interface DeployResumo {
  id: number
  product_id: number
  environment_id: number
  version_label: string
  deployed_at: string
  responsible_id: number
  status: StatusDeploy
  total: number
  executados: number
}

export interface Deploy {
  id: number
  product_id: number
  environment_id: number
  version_label: string
  deployed_at: string
  responsible_id: number
  description: string
  status: StatusDeploy
  decided_by: number | null
  decided_at: string | null
  decision_note: string
  created_at: string
  items: ItemDemanda[]
  checklist: ItemChecklist[]
}

export interface DeployEntrada {
  product_id: number
  environment_id: number
  version_label: string
  deployed_at: string
  responsible_id: number | null
  description: string
  items: ItemDemanda[]
  test_ids: number[]
}

export interface Usuario {
  id: number
  name: string
  email: string
}

export interface FiltrosDeploy {
  product_id?: string
  environment_id?: string
  status_deploy?: string
  q?: string
}

export const listarDeploys = (f: FiltrosDeploy) => {
  const params = new URLSearchParams()
  Object.entries(f).forEach(([k, v]) => v && params.set(k, v))
  return chamarApi<DeployResumo[]>('GET', `/deploys?${params}`)
}

export const obterDeploy = (id: number) => chamarApi<Deploy>('GET', `/deploys/${id}`)

export const criarDeploy = (dados: DeployEntrada) =>
  chamarApi<Deploy>('POST', '/deploys', dados as unknown as Record<string, unknown>)

export const atualizarDeploy = (id: number, dados: Record<string, unknown>) =>
  chamarApi<Deploy>('PUT', `/deploys/${id}`, dados)

export const adicionarAoChecklist = (id: number, testId: number) =>
  chamarApi<Deploy>('POST', `/deploys/${id}/checklist`, { test_id: testId })

export const removerDoChecklist = (id: number, executionId: number) =>
  chamarApi<Deploy>('DELETE', `/deploys/${id}/checklist/${executionId}`)

export const listarUsuarios = () => chamarApi<Usuario[]>('GET', '/users')
