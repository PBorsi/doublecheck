import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { atualizarProduto, obterProduto } from '../api/produtos'
import type { Produto } from '../api/produtos'
import Ambientes from '../components/Ambientes'
import ListaNomeada from '../components/ListaNomeada'

export default function ProdutoDetalhe() {
  const { id } = useParams()
  const produtoId = Number(id)
  const [produto, setProduto] = useState<Produto | null>(null)
  const [nome, setNome] = useState('')
  const [descricao, setDescricao] = useState('')
  const [erro, setErro] = useState('')
  const [salvo, setSalvo] = useState(false)

  const carregar = useCallback(async () => {
    try {
      const p = await obterProduto(produtoId)
      setProduto(p)
      setNome(p.name)
      setDescricao(p.description)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao carregar.')
    }
  }, [produtoId])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void carregar()
  }, [carregar])

  async function salvar(evento: FormEvent) {
    evento.preventDefault()
    setErro('')
    setSalvo(false)
    try {
      setProduto(await atualizarProduto(produtoId, { name: nome, description: descricao }))
      setSalvo(true)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao salvar.')
    }
  }

  async function alternarAtivo() {
    if (!produto) return
    const acao = produto.active ? 'arquivar' : 'reativar'
    if (!window.confirm(`Deseja ${acao} este produto?`)) return
    setErro('')
    try {
      setProduto(await atualizarProduto(produtoId, { active: !produto.active }))
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha na operação.')
    }
  }

  if (!produto) {
    return erro ? (
      <p role="alert" className="erro">
        {erro}
      </p>
    ) : (
      <p>Carregando…</p>
    )
  }

  return (
    <section>
      <p>
        <Link to="/produtos">← Produtos</Link>
      </p>
      <h1>
        {produto.name} {!produto.active && <span className="muted">(arquivado)</span>}
      </h1>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      <form onSubmit={salvar} className="bloco formulario">
        <h2>Dados do produto</h2>
        <label htmlFor="p-nome">Nome</label>
        <input id="p-nome" required value={nome} onChange={(e) => setNome(e.target.value)} />
        <label htmlFor="p-desc">Descrição</label>
        <input id="p-desc" value={descricao} onChange={(e) => setDescricao(e.target.value)} />
        <div className="linha">
          <button type="submit">Salvar</button>
          <button type="button" className="secundario" onClick={() => void alternarAtivo()}>
            {produto.active ? 'Arquivar' : 'Reativar'}
          </button>
          {salvo && <span role="status">Salvo.</span>}
        </div>
      </form>

      <p>
        <Link to={`/produtos/${produtoId}/testes`}>Abrir biblioteca de testes</Link>
      </p>
      <Ambientes produtoId={produtoId} />
      <ListaNomeada produtoId={produtoId} colecao="modules" titulo="Módulos" rotuloSingular="módulo" />
      <ListaNomeada
        produtoId={produtoId}
        colecao="categories"
        titulo="Categorias de teste"
        rotuloSingular="categoria"
      />
    </section>
  )
}
