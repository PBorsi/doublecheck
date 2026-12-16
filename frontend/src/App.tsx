import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import Layout from './components/Layout'
import DeployDetalhe from './pages/DeployDetalhe'
import DeployForm from './pages/DeployForm'
import Deploys from './pages/Deploys'
import ExecucaoDetalhe from './pages/ExecucaoDetalhe'
import Inicio from './pages/Inicio'
import Login from './pages/Login'
import ProdutoDetalhe from './pages/ProdutoDetalhe'
import Produtos from './pages/Produtos'
import TesteForm from './pages/TesteForm'
import Testes from './pages/Testes'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route index element={<Inicio />} />
            <Route path="execucoes/:id" element={<ExecucaoDetalhe />} />
            <Route path="deploys" element={<Deploys />} />
            <Route path="deploys/novo" element={<DeployForm />} />
            <Route path="deploys/:id" element={<DeployDetalhe />} />
            <Route path="produtos" element={<Produtos />} />
            <Route path="produtos/:id" element={<ProdutoDetalhe />} />
            <Route path="produtos/:id/testes" element={<Testes />} />
            <Route path="produtos/:id/testes/novo" element={<TesteForm />} />
            <Route path="produtos/:id/testes/:tid" element={<TesteForm />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
