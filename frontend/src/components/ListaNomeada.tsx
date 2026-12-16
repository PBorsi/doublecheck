import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { atualizarItem, criarItem, listarItens, removerItem } from '../api/produtos'
import type { ColecaoProduto, ItemNomeado } from '../api/produtos'

interface Props {
  produtoId: number
  colecao: Extract<ColecaoProduto, 'modules' | 'categories'>
  titulo: string
  rotuloSingular: string
}

export default function ListaNomeada({ produtoId, colecao, titulo, rotuloSingular }: Props) {
  const [itens, setItens] = useState<ItemNomeado[]>([])
  const [novo, setNovo] = useState('')
  const [editando, setEditando] = useState<{ id: number; nome: string } | null>(null)
  const [erro, setErro] = useState('')

  const carregar = useCallback(async () => {
    try {
      setItens(await listarItens<ItemNomeado>(produtoId, colecao))
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao carregar.')
    }
  }, [produtoId, colecao])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void carregar()
  }, [carregar])

  async function executar(acao: () => Promise<unknown>) {
    setErro('')
    try {
      await acao()
      await carregar()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha na operação.')
    }
  }

  function adicionar(evento: FormEvent) {
    evento.preventDefault()
    void executar(async () => {
      await criarItem(produtoId, colecao, { name: novo })
      setNovo('')
    })
  }

  function salvarEdicao(evento: FormEvent) {
    evento.preventDefault()
    if (!editando) return
    void executar(async () => {
      await atualizarItem(produtoId, colecao, editando.id, { name: editando.nome })
      setEditando(null)
    })
  }

  return (
    <section className="bloco">
      <h2>{titulo}</h2>
      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {itens.length === 0 && <p className="muted">Nenhum item.</p>}
      <ul className="lista">
        {itens.map((item) => (
          <li key={item.id}>
            {editando?.id === item.id ? (
              <form onSubmit={salvarEdicao} className="linha">
                <input
                  aria-label={`Nome do ${rotuloSingular}`}
                  required
                  value={editando.nome}
                  onChange={(e) => setEditando({ id: item.id, nome: e.target.value })}
                />
                <button type="submit">Salvar</button>
                <button type="button" className="secundario" onClick={() => setEditando(null)}>
                  Cancelar
                </button>
              </form>
            ) : (
              <span className="linha">
                <span>{item.name}</span>
                <button
                  type="button"
                  className="secundario"
                  onClick={() => setEditando({ id: item.id, nome: item.name })}
                >
                  Editar
                </button>
                <button
                  type="button"
                  className="secundario"
                  onClick={() => {
                    if (window.confirm(`Remover "${item.name}"?`))
                      void executar(() => removerItem(produtoId, colecao, item.id))
                  }}
                >
                  Remover
                </button>
              </span>
            )}
          </li>
        ))}
      </ul>
      <form onSubmit={adicionar} className="linha">
        <input
          aria-label={`Novo ${rotuloSingular}`}
          placeholder={`Novo ${rotuloSingular}`}
          required
          value={novo}
          onChange={(e) => setNovo(e.target.value)}
        />
        <button type="submit">Adicionar</button>
      </form>
    </section>
  )
}
