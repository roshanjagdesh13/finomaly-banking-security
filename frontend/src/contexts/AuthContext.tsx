import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { authAPI } from '@/services/api'

interface User {
  id: number
  email: string
  first_name: string
  last_name: string
  roles: { id: number; name: string }[]
}

interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshToken: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const navigate = useNavigate()

  // Check for existing token on mount
  useEffect(() => {
    checkAuth()
  }, [])

  // Set up token refresh interval
  useEffect(() => {
    if (user) {
      const interval = setInterval(() => {
        refreshToken()
      }, 25 * 60 * 1000) // Refresh every 25 minutes

      return () => clearInterval(interval)
    }
  }, [user])

  const checkAuth = async () => {
    const token = localStorage.getItem('access_token')
    
    if (!token) {
      setIsLoading(false)
      return
    }

    try {
      const userData = await authAPI.getCurrentUser()
      setUser(userData)
    } catch (error) {
      console.error('Auth check failed:', error)
      localStorage.removeItem('access_token')
    } finally {
      setIsLoading(false)
    }
  }

  const login = async (email: string, password: string) => {
    try {
      const response = await authAPI.login(email, password)
      
      // Store token
      localStorage.setItem('access_token', response.access_token)
      
      // Login returns tokens; load the authenticated analyst profile separately.
      setUser(await authAPI.getCurrentUser())
      
      // Navigate to dashboard
      navigate('/dashboard')
    } catch (error: any) {
      localStorage.removeItem('access_token')
      setUser(null)
      console.error('Login failed:', error)
      throw new Error(error.response?.data?.detail || 'Login failed')
    }
  }

  const logout = async () => {
    try {
      await authAPI.logout()
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      // Clear local storage and state
      localStorage.removeItem('access_token')
      setUser(null)
      navigate('/login')
    }
  }

  const refreshToken = async () => {
    // For now, just check if token exists
    const token = localStorage.getItem('access_token')
    if (!token) {
      logout()
    }
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        refreshToken,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
