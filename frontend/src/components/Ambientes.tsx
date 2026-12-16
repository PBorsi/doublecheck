import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { atualizarItem, criarItem, listarItens, removerItem, ROTULO_AMBIENTE } from '../api/produtos'
import type { Ambiente, TipoAmbiente } from '../api/produtos'

const TIPOS = Object.keys(ROTULO_AMBIENTE) as TipoAmbiente[]
const VAZIO = { name: '', type: 'homologacao' as TipoAmbiente, url: '' }

export default function Ambientes({ produtoId }: { produtoId: number }) {
  const [ambientes, setAmbientes] = useState<Ambiente[]>([])
  const [form, setForm] = useState(VAZIO)
  const [editandoId, setEditandoId] = useState<number | null>(null)
  const [erro, setErro] = useState('')

  const carregar = useCallback(async () => {
    try {
      setAmbientes(await listarItens<Ambiente>(produtoId, 'environments'))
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
    try {
      if (editandoId === null) await criarItem(produtoId, 'environments', form)
      else await atualizarItem(produtoId, 'environments', editandoId, form)
      setForm(VAZIO)
      setEditandoId(null)
      await carregar()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao salvar.')
    }
  }

  async function remover(a: Ambiente) {
    if (!window.confirm(`Remover o ambiente "${a.name}"?`)) return
    setErro('')
    try {
      await removerItem(produtoId, 'environments', a.id)
      await carregar()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao remover.')
    }
  }

  return (
    <section className="bloco">
      <h2>Ambientes</h2>
      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {ambientes.length === 0 && <p className="muted">Nenhum ambiente.</p>}
      <ul className="lista">
        {ambientes.map((a) => (
          <li key={a.id} className="linha">
            <span>
              <strong>{a.name}</strong> ({ROTULO_AMBIENTE[a.type]})
              {a.url && <span className="muted"> {a.url}</span>}
            </span>
            <button
              type="button"
              className="secundario"
              onClick={() => {
                setEditandoId(a.id)
                setForm({ name: a.name, type: a.type, url: a.url })
              }}
            >
              Editar
            </button>
            <button type="button" className="secundario" onClick={() => void remover(a)}>
              Remover
            </button>
          </li>
        ))}
      </ul>

      <form onSubmit={salvar} className="formulario">
        <h3>{editandoId === null ? 'Novo ambiente' : 'Editar ambiente'}</h3>
        <label htmlFor="amb-nome">Nome</label>
        <input
          id="amb-nome"
          required
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <label htmlFor="amb-tipo">Tipo</label>
        <select
          id="amb-tipo"
          value={form.type}
          onChange={(e) => setForm({ ...form, type: e.target.value as TipoAmbiente })}
        >
          {TIPOS.map((t) => (
            <option key={t} value={t}>
              {ROTULO_AMBIENTE[t]}
            </option>
          ))}
        </select>
        <label htmlFor="amb-url">Endereço (URL)</label>
        <input
          id="amb-url"
          type="url"
          placeholder="https://"
          value={form.url}
          onChange={(e) => setForm({ ...form, url: e.target.value })}
        />
        <div className="linha">
          <button type="submit">{editandoId === null ? 'Adicionar' : 'Salvar'}</button>
          {editandoId !== null && (
            <button
              type="button"
              className="secundario"
              onClick={() => {
                setEditandoId(null)
                setForm(VAZIO)
              }}
            >
              Cancelar
            </button>
          )}
        </div>
      </form>
    </section>
  )
}
