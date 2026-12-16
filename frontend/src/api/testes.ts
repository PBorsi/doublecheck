import { chamarApi } from './client'

export type Criticidade = 'critica' | 'alta' | 'media' | 'baixa'
export type TipoExecucao = 'manual' | 'automatizado' | 'parcial'
export type TipoTeste = 'padrao' | 'especifico'
export type PapelArquivo = 'entrada' | 'referencia' | 'apoio'

export const ROTULO_CRITICIDADE: Record<Criticidade, string> = {
  critica: 'Crítica',
  alta: 'Alta',
  media: 'Média',
  baixa: 'Baixa',
}
export const ROTULO_EXECUCAO: Record<TipoExecucao, string> = {
  manual: 'Manual',
  automatizado: 'Automatizado',
  parcial: 'Parcialmente automatizado',
}
export const ROTULO_PAPEL: Record<PapelArquivo, string> = {
  entrada: 'Entrada',
  referencia: 'Referência',
  apoio: 'Apoio',
}

export interface Passo {
  action: string
  data: string
  expected: string
}

export interface ArquivoTeste {
  file_id: number
  filename: string
  size: number
  role: PapelArquivo
}

export interface TesteEntrada {
  module_id: number | null
  category_id: number | null
  execution_type: TipoExecucao
  kind: TipoTeste
  active: boolean
  name: string
  description: string
  objective: string
  preconditions: string
  steps: Passo[]
  expected_result: string
  expected_evidence: string
  criticality: Criticidade
  est_minutes: number | null
  files: { file_id: number; role: PapelArquivo }[]
  change_note: string
}

export interface Versao {
  version_no: number
  name: string
  description: string
  objective: string
  preconditions: string
  steps: Passo[]
  expected_result: string
  expected_evidence: string
  criticality: Criticidade
  est_minutes: number | null
  change_note: string
  created_by: number
  created_at: string
  files: ArquivoTeste[]
}

export interface Teste {
  id: number
  product_id: number
  module_id: number | null
  category_id: number | null
  execution_type: TipoExecucao
  kind: TipoTeste
  active: boolean
  version: Versao
}

export interface TesteResumo {
  id: number
  name: string
  module_id: number | null
  category_id: number | null
  execution_type: TipoExecucao
  kind: TipoTeste
  criticality: Criticidade
  est_minutes: number | null
  version_no: number
  active: boolean
}

export interface VersaoResumo {
  version_no: number
  name: string
  change_note: string
  created_by: number
  created_at: string
}

export interface Filtros {
  module_id?: string
  category_id?: string
  criticality?: string
  q?: string
  tipo?: 'padrao' | 'especifico' | 'todos'
  incluir_inativos?: boolean
}

export const listarTestes = (produtoId: number, f: Filtros) => {
  const params = new URLSearchParams()
  if (f.module_id) params.set('module_id', f.module_id)
  if (f.category_id) params.set('category_id', f.category_id)
  if (f.criticality) params.set('criticality', f.criticality)
  if (f.q) params.set('q', f.q)
  if (f.tipo) params.set('tipo', f.tipo)
  if (f.incluir_inativos) params.set('incluir_inativos', 'true')
  return chamarApi<TesteResumo[]>('GET', `/products/${produtoId}/tests?${params}`)
}

export const obterTeste = (produtoId: number, id: number) =>
  chamarApi<Teste>('GET', `/products/${produtoId}/tests/${id}`)

export const criarTeste = (produtoId: number, dados: TesteEntrada) =>
  chamarApi<Teste>('POST', `/products/${produtoId}/tests`, dados as unknown as Record<string, unknown>)

export const atualizarTeste = (produtoId: number, id: number, dados: TesteEntrada) =>
  chamarApi<Teste>('PUT', `/products/${produtoId}/tests/${id}`, dados as unknown as Record<string, unknown>)

export const listarVersoes = (produtoId: number, id: number) =>
  chamarApi<VersaoResumo[]>('GET', `/products/${produtoId}/tests/${id}/versions`)

export const obterVersao = (produtoId: number, id: number, numero: number) =>
  chamarApi<Teste>('GET', `/products/${produtoId}/tests/${id}/versions/${numero}`)
