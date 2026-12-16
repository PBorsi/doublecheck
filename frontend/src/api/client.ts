const CHAVE_TOKEN = 'doublecheck.token'

export const tokenArmazenado = () => localStorage.getItem(CHAVE_TOKEN)
export const salvarToken = (token: string) => localStorage.setItem(CHAVE_TOKEN, token)
export const limparToken = () => localStorage.removeItem(CHAVE_TOKEN)

export class ErroApi extends Error {
  status: number
  constructor(status: number, mensagem: string) {
    super(mensagem)
    this.status = status
  }
}

type Corpo = Record<string, unknown> | undefined

export async function chamarApi<T>(
  metodo: 'GET' | 'POST' | 'PUT' | 'DELETE',
  caminho: string,
  corpo?: Corpo,
): Promise<T> {
  const headers: Record<string, string> = {}
  const token = tokenArmazenado()
  if (token) headers.Authorization = `Bearer ${token}`
  if (corpo) headers['Content-Type'] = 'application/json'

  const resposta = await fetch(`/api${caminho}`, {
    method: metodo,
    headers,
    body: corpo ? JSON.stringify(corpo) : undefined,
  })

  if (!resposta.ok) {
    let mensagem = 'Não foi possível concluir a operação.'
    try {
      const dados = await resposta.json()
      if (typeof dados.detail === 'string') mensagem = dados.detail
    } catch {
      // resposta sem corpo JSON: mantém a mensagem padrão
    }
    throw new ErroApi(resposta.status, mensagem)
  }
  if (resposta.status === 204) return undefined as T
  return resposta.json() as Promise<T>
}
