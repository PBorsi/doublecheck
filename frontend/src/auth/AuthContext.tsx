import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { chamarApi, limparToken, salvarToken, tokenArmazenado } from '../api/client'

export interface Usuario {
  id: number
  name: string
  email: string
}

interface AuthState {
  usuario: Usuario | null
  carregando: boolean
  entrar: (email: string, senha: string) => Promise<void>
  sair: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(() => tokenArmazenado() !== null)

  const sair = useCallback(() => {
    limparToken()
    setUsuario(null)
  }, [])

  useEffect(() => {
    if (!tokenArmazenado()) return
    chamarApi<Usuario>('GET', '/auth/me')
      .then(setUsuario)
      .catch(() => limparToken())
      .finally(() => setCarregando(false))
  }, [])

  const entrar = useCallback(async (email: string, senha: string) => {
    const { access_token } = await chamarApi<{ access_token: string }>(
      'POST',
      '/auth/login',
      { email, password: senha },
    )
    salvarToken(access_token)
    setUsuario(await chamarApi<Usuario>('GET', '/auth/me'))
  }, [])

  return (
    <AuthContext.Provider value={{ usuario, carregando, entrar, sair }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const contexto = useContext(AuthContext)
  if (!contexto) throw new Error('useAuth precisa estar dentro de AuthProvider')
  return contexto
}
