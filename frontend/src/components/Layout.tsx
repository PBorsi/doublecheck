import { Link, Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function Layout() {
  const { usuario, carregando, sair } = useAuth()

  if (carregando) return <p className="carregando">Carregando…</p>
  if (!usuario) return <Navigate to="/login" replace />

  return (
    <div className="app">
      <header className="topo">
        <strong>DoubleCheck</strong>
        <nav aria-label="Principal" className="menu">
          <Link to="/">Início</Link>
          <Link to="/deploys">Deploys</Link>
          <Link to="/produtos">Produtos</Link>
        </nav>
        <span className="espaco" />
        <span>{usuario.name}</span>
        <button type="button" className="secundario" onClick={sair}>
          Sair
        </button>
      </header>
      <main className="conteudo">
        <Outlet />
      </main>
    </div>
  )
}
