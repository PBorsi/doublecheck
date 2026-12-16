import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { listarItens, obterProduto } from '../api/produtos'
import type { ItemNomeado, Produto } from '../api/produtos'
import { listarTestes, ROTULO_CRITICIDADE, ROTULO_EXECUCAO } from '../api/testes'
import type { Filtros, TesteResumo } from '../api/testes'

export default function Testes() {
  const produtoId = Number(useParams().id)
  const [produto, setProduto] = useState<Produto | null>(null)
  const [modulos, setModulos] = useState<ItemNomeado[]>([])
  const [categorias, setCategorias] = useState<ItemNomeado[]>([])
  const [testes, setTestes] = useState<TesteResumo[]>([])
  const [filtros, setFiltros] = useState<Filtros>({})
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    Promise.all([
      obterProduto(produtoId),
      listarItens<ItemNomeado>(produtoId, 'modules'),
      listarItens<ItemNomeado>(produtoId, 'categories'),
    ])
      .then(([p, m, c]) => {
        setProduto(p)
        setModulos(m)
        setCategorias(c)
      })
      .catch((e) => setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
  }, [produtoId])

  useEffect(() => {
    let atual = true
    listarTestes(produtoId, filtros)
      .then((dados) => {
        if (!atual) return
        setTestes(dados)
        setErro('')
      })
      .catch((e) => atual && setErro(e instanceof Error ? e.message : 'Falha ao carregar.'))
      .finally(() => atual && setCarregando(false))
    return () => {
      atual = false
    }
  }, [produtoId, filtros])

  const nomeDe = (lista: ItemNomeado[], id: number | null) =>
    lista.find((i) => i.id === id)?.name ?? '—'

  return (
    <section>
      <p>
        <Link to={`/produtos/${produtoId}`}>← {produto?.name ?? 'Produto'}</Link>
      </p>
      <h1>Biblioteca de testes</h1>

      <div className="linha filtros" role="search">
        <input
          aria-label="Buscar por nome"
          placeholder="Buscar por nome"
          value={filtros.q ?? ''}
          onChange={(e) => setFiltros({ ...filtros, q: e.target.value })}
        />
        <select
          aria-label="Módulo"
          value={filtros.module_id ?? ''}
          onChange={(e) => setFiltros({ ...filtros, module_id: e.target.value })}
        >
          <option value="">Todos os módulos</option>
          {modulos.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Categoria"
          value={filtros.category_id ?? ''}
          onChange={(e) => setFiltros({ ...filtros, category_id: e.target.value })}
        >
          <option value="">Todas as categorias</option>
          {categorias.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Criticidade"
          value={filtros.criticality ?? ''}
          onChange={(e) => setFiltros({ ...filtros, criticality: e.target.value })}
        >
          <option value="">Qualquer criticidade</option>
          {Object.entries(ROTULO_CRITICIDADE).map(([valor, rotulo]) => (
            <option key={valor} value={valor}>
              {rotulo}
            </option>
          ))}
        </select>
        <select
          aria-label="Tipo"
          value={filtros.tipo ?? 'padrao'}
          onChange={(e) => setFiltros({ ...filtros, tipo: e.target.value as Filtros['tipo'] })}
        >
          <option value="padrao">Testes padrão</option>
          <option value="especifico">Testes específicos</option>
          <option value="todos">Todos</option>
        </select>
        <label className="linha">
          <input
            type="checkbox"
            checked={filtros.incluir_inativos ?? false}
            onChange={(e) => setFiltros({ ...filtros, incluir_inativos: e.target.checked })}
          />
          Incluir arquivados
        </label>
        <span className="espaco" />
        <Link to={`/produtos/${produtoId}/testes/novo`} className="botao">
          Novo teste
        </Link>
      </div>

      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {carregando ? (
        <p>Carregando…</p>
      ) : testes.length === 0 ? (
        <p>Nenhum teste encontrado.</p>
      ) : (
        <table className="tabela">
          <thead>
            <tr>
              <th>Nome</th>
              <th>Módulo</th>
              <th>Categoria</th>
              <th>Criticidade</th>
              <th>Execução</th>
              <th>Tempo</th>
              <th>Versão</th>
            </tr>
          </thead>
          <tbody>
            {testes.map((t) => (
              <tr key={t.id}>
                <td>
                  <Link to={`/produtos/${produtoId}/testes/${t.id}`}>{t.name}</Link>
                  {!t.active && <span className="muted"> (arquivado)</span>}
                </td>
                <td>{nomeDe(modulos, t.module_id)}</td>
                <td>{nomeDe(categorias, t.category_id)}</td>
                <td>{ROTULO_CRITICIDADE[t.criticality]}</td>
                <td>{ROTULO_EXECUCAO[t.execution_type]}</td>
                <td>{t.est_minutes != null ? `${t.est_minutes} min` : '—'}</td>
                <td>v{t.version_no}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
