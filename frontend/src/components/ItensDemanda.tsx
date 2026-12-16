import type { ItemDemanda } from '../api/deploys'

interface Props {
  itens: ItemDemanda[]
  onChange: (itens: ItemDemanda[]) => void
}

export default function ItensDemanda({ itens, onChange }: Props) {
  const alterar = (i: number, campo: keyof ItemDemanda, valor: string) =>
    onChange(itens.map((it, idx) => (idx === i ? { ...it, [campo]: valor } : it)))

  return (
    <fieldset>
      <legend>Demandas relacionadas</legend>
      {itens.length === 0 && <p className="muted">Nenhuma demanda informada.</p>}
      {itens.map((item, i) => (
        <div key={i} className="linha">
          <input
            aria-label={`Chave da demanda ${i + 1}`}
            placeholder="Chave (ex.: PROJ-123)"
            required
            value={item.key}
            onChange={(e) => alterar(i, 'key', e.target.value)}
          />
          <input
            aria-label={`Título da demanda ${i + 1}`}
            placeholder="Título"
            value={item.title}
            onChange={(e) => alterar(i, 'title', e.target.value)}
          />
          <button type="button" className="secundario" onClick={() => onChange(itens.filter((_, idx) => idx !== i))}>
            Remover
          </button>
        </div>
      ))}
      <button type="button" className="secundario" onClick={() => onChange([...itens, { key: '', title: '' }])}>
        Adicionar demanda
      </button>
    </fieldset>
  )
}
