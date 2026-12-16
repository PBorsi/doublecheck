import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { criarProduto, listarProdutos } from '../api/produtos'
import type { Produto } from '../api/produtos'

export default function Produtos() {
  const [produtos, setProdutos] = useState<Produto[]>([])
  const [nome, setNome] = useState('')
  const [descricao, setDescricao] = useState('')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(true)

  const carregar = useCallback(async () => {
    try {
      setProdutos(await listarProdutos())
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao carregar.')
    } finally {
      setCarregando(false)
    }
  }, [])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void carregar()
  }, [carregar])

  async function criar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    try {
      await criarProduto({ name: nome, description: descricao })
      setNome('')
      setDescricao('')
      await carregar()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao criar.')
    }
  }

  return (
    <section>
      <h1>Produtos</h1>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {carregando ? (
        <p>Carregando…</p>
      ) : produtos.length === 0 ? (
        <p>Nenhum produto cadastrado.</p>
      ) : (
        <ul className="lista">
          {produtos.map((p) => (
            <li key={p.id}>
              <Link to={`/produtos/${p.id}`}>{p.name}</Link>
              {p.description && <span className="muted"> {p.description}</span>}
            </li>
          ))}
        </ul>
      )}

      <form onSubmit={criar} className="cartao formulario">
        <h2>Novo produto</h2>
        <label htmlFor="nome-produto">Nome</label>
        <input id="nome-produto" required value={nome} onChange={(e) => setNome(e.target.value)} />
        <label htmlFor="desc-produto">Descrição</label>
        <input id="desc-produto" value={descricao} onChange={(e) => setDescricao(e.target.value)} />
        <button type="submit">Criar produto</button>
      </form>
    </section>
  )
}
