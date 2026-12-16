import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import Layout from './components/Layout'
import Inicio from './pages/Inicio'
import Login from './pages/Login'
import ProdutoDetalhe from './pages/ProdutoDetalhe'
import Produtos from './pages/Produtos'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route index element={<Inicio />} />
            <Route path="produtos" element={<Produtos />} />
            <Route path="produtos/:id" element={<ProdutoDetalhe />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
