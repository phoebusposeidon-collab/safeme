import { defineStore } from 'pinia'
import api from '@/api/client.js'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || null,
    user: JSON.parse(localStorage.getItem('user') || 'null'),
  }),
  getters: {
    isAuthenticated: (s) => !!s.token && !!s.user,
    role: (s) => s.user?.role || null,
    barangay: (s) => s.user?.barangay || null,
    barangayName: (s) => s.user?.barangay_name || null,
  },
  actions: {
    async login(username, password) {
      const { data } = await api.post('/auth/login/', { username, password })
      this.token = data.token
      this.user = data.user
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(data.user))
      return data
    },
    async fetchMe() {
      try {
        const { data } = await api.get('/auth/me/')
        this.user = data
        localStorage.setItem('user', JSON.stringify(data))
        return data
      } catch (e) {
        this.logout()
        throw e
      }
    },
    logout() {
      api.post('/auth/logout/').catch(()=>{})
      this.token = null
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
    hasRole(...roles) {
      if (!this.user) return false
      return roles.includes(this.user.role)
    },
    isAdminLike() {
      return this.hasRole('Barangay Secretary','BDRRMC Chairperson')
    }
  }
})
