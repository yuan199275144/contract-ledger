import { defineStore } from 'pinia'
import { login, logout, getCurrentUser, startDesktopSession } from '@/api/auth'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: null
  }),

  getters: {
    isLoggedIn: (state) => !!state.user,
    username: (state) => state.user?.username || '',
    realName: (state) => state.user?.real_name || '',
    roleCode: (state) => state.user?.role_code || '',
    roleName: (state) => state.user?.role_name || '',
    permissions: (state) => state.user?.permissions || ''
  },

  actions: {
    async restoreSession(desktopToken) {
      if (desktopToken !== null) {
        this.clearSession()
        sessionStorage.setItem('desktop', '1')
        await startDesktopSession(desktopToken)
      }
      try {
        this.user = (await getCurrentUser()).data
      } catch (error) {
        if (![401, 403].includes(error.response?.status) || sessionStorage.getItem('desktop')) {
          throw error
        }
        this.clearSession()
      }
    },

    async login(loginData) {
      const res = await login(loginData)
      if (res.code === 200) {
        this.user = res.data.user
        localStorage.setItem('token', res.data.token)
      }
      return res
    },

    async logout() {
      await logout()
      this.clearSession()
    },

    clearSession() {
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },

    hasPermission(permission) {
      if (this.roleCode === 'super_admin') return true
      if (this.permissions === 'all') return true
      return this.permissions.split(',').includes(permission)
    }
  }
})
