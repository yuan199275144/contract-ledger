import request from './request'

// 登录
export function login(data) {
  return request.post('/auth/login', data)
}

// 登出
export function logout() {
  return request.post('/auth/logout')
}

// 获取当前用户信息
export function getCurrentUser() {
  return request.get('/auth/me', { sessionBootstrap: true })
}

export function startDesktopSession(token) {
  return request.post('/desktop/session', { token }, { sessionBootstrap: true })
}

// 修改密码
export function changePassword(data) {
  return request.post('/auth/change-password', data)
}
