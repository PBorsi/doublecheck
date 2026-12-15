import { useAuth } from '../auth/AuthContext'

export default function Inicio() {
  const { usuario } = useAuth()
  return (
    <section>
      <h1>Olá, {usuario?.name}</h1>
      <p>O ambiente está funcionando. As telas de produtos, testes e deploys chegam nas próximas etapas.</p>
    </section>
  )
}
