import { chamarApi } from './client'

export interface Produto {
  id: number
  name: string
  description: string
  settings: Record<string, unknown>
  active: boolean
}

export type TipoAmbiente = 'desenvolvimento' | 'homologacao' | 'producao'

export const ROTULO_AMBIENTE: Record<TipoAmbiente, string> = {
  desenvolvimento: 'Desenvolvimento',
  homologacao: 'Homologação',
  producao: 'Produção',
}

export interface Ambiente {
  id: number
  product_id: number
  name: string
  type: TipoAmbiente
  url: string
}

export interface ItemNomeado {
  id: number
  product_id: number
  name: string
}

export const listarProdutos = (incluirInativos = false) =>
  chamarApi<Produto[]>('GET', `/products?incluir_inativos=${incluirInativos}`)

export const obterProduto = (id: number) => chamarApi<Produto>('GET', `/products/${id}`)

export const criarProduto = (dados: { name: string; description: string }) =>
  chamarApi<Produto>('POST', '/products', dados)

export const atualizarProduto = (id: number, dados: Partial<Produto>) =>
  chamarApi<Produto>('PUT', `/products/${id}`, dados)

export type ColecaoProduto = 'environments' | 'modules' | 'categories'

export const listarItens = <T>(produtoId: number, colecao: ColecaoProduto) =>
  chamarApi<T[]>('GET', `/products/${produtoId}/${colecao}`)

export const criarItem = <T>(produtoId: number, colecao: ColecaoProduto, dados: Record<string, unknown>) =>
  chamarApi<T>('POST', `/products/${produtoId}/${colecao}`, dados)

export const atualizarItem = <T>(
  produtoId: number,
  colecao: ColecaoProduto,
  itemId: number,
  dados: Record<string, unknown>,
) => chamarApi<T>('PUT', `/products/${produtoId}/${colecao}/${itemId}`, dados)

export const removerItem = (produtoId: number, colecao: ColecaoProduto, itemId: number) =>
  chamarApi<void>('DELETE', `/products/${produtoId}/${colecao}/${itemId}`)
