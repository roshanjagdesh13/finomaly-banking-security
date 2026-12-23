import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && error.config?.url !== '/api/v1/auth/login') {
      // Token expired or invalid
      localStorage.removeItem('access_token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Auth API
export const authAPI = {
  login: async (email: string, password: string) => {
    const response = await api.post('/api/v1/auth/login', { email, password })
    return response.data
  },
  
  logout: async () => {
    try {
      await api.post('/api/v1/auth/logout')
    } catch (error) {
      console.error('Logout error:', error)
    }
  },
  
  getCurrentUser: async () => {
    const response = await api.get('/api/v1/auth/me')
    return response.data
  },
}

// Transactions API
export const transactionsAPI = {
  getTransactions: async (params?: any) => {
    const response = await api.get('/api/v1/transactions', { params })
    return response.data
  },
  
  getTransactionById: async (id: string) => {
    const response = await api.get(`/api/v1/transactions/${id}`)
    return response.data
  },
}

// Alerts API
export const alertsAPI = {
  getAlerts: async (params?: any) => {
    const response = await api.get('/api/v1/alerts', { params })
    return response.data
  },
  
  getAlertById: async (id: string) => {
    const response = await api.get(`/api/v1/alerts/${id}`)
    return response.data
  },
}

// Investigations API
export const investigationsAPI = {
  getInvestigations: async (params?: any) => {
    const response = await api.get('/api/v1/investigations', { params })
    return response.data
  },
  
  getInvestigationById: async (id: string) => {
    const response = await api.get(`/api/v1/investigations/${id}`)
    return response.data
  },
}

export interface MonitoringDashboard {
  timeframe_hours: number
  generated_at: string
  transactions: number
  flagged: number
  confirmed_fraud: number
  assessed: number
  open_alerts: number
  risk_distribution: Record<string, number>
  recent_alerts: Array<{
    id: string
    transaction_reference: string
    title: string
    amount: string
    currency: string
    risk_score: number
    severity: string
    status: string
    timestamp: string
  }>
}

// Analytics API
export const analyticsAPI = {
  getDashboardStats: async () => {
    const response = await api.get<MonitoringDashboard>('/api/v1/analytics/dashboard')
    return response.data
  },
}
