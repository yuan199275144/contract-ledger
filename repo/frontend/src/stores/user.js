import { defineStore } from 'pinia'
import { login, logout, getCurrentUser } from '@/api/auth'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),

  getters: {
    isLoggedIn: (state) => !!state.token && !!state.user,
    username: (state) => state.user?.username || '',
    realName: (state) => state.user?.real_name || '',
    roleCode: (state) => state.user?.role_code || '',
    roleName: (state) => state.user?.role_name || '',
    permissions: (state) => state.user?.permissions || ''
  },

  actions: {
    async login(loginData) {
      const res = await login(loginData)
      if (res.code === 200) {
        this.token = res.data.token
        this.user = res.data.user
        localStorage.setItem('token', res.data.token)
        localStorage.setItem('user', JSON.stringify(res.data.user))
      }
      return res
    },

    async logout() {
      try {
        await logout()
      } catch (e) {
        // ignore
      }
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },

    async fetchUserInfo() {
      try {
        const res = await getCurrentUser()
        if (res.code === 200) {
          this.user = res.data
          localStorage.setItem('user', JSON.stringify(res.data))
        }
      } catch (e) {
        this.logout()
      }
    },

    hasPermission(permission) {
      if (this.roleCode === 'super_admin') return true
      if (this.permissions === 'all') return true
      return this.permissions.split(',').includes(permission)
    }
  }
})
