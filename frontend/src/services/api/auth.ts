import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

interface RefreshResponse {
  access_token: string
  token_type: string
}

interface User {
  user_id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_active: boolean
  is_verified: boolean
  roles: Array<{
    role_id: number
    name: string
  }>
  permissions: string[]
}

export const authApi = {
  /**
   * Login with email and password
   */
  async login(email: string, password: string): Promise<LoginResponse> {
    const formData = new FormData()
    formData.append('username', email) // OAuth2 uses 'username' field
    formData.append('password', password)

    const response = await axios.post(`${API_URL}/auth/login`, formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    })

    return response.data
  },

  /**
   * Logout current user
   */
  async logout(): Promise<void> {
    const token = localStorage.getItem('access_token')
    
    if (token) {
      await axios.post(
        `${API_URL}/auth/logout`,
        {},
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )
    }
  },

  /**
   * Refresh access token
   */
  async refreshToken(refreshToken: string): Promise<RefreshResponse> {
    const response = await axios.post(`${API_URL}/auth/refresh`, {
      refresh_token: refreshToken,
    })

    return response.data
  },

  /**
   * Get current user data
   */
  async getCurrentUser(): Promise<User> {
    const token = localStorage.getItem('access_token')

    const response = await axios.get(`${API_URL}/auth/me`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })

    return response.data
  },
}
