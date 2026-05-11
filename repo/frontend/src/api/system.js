import request from './request'

// 获取用户列表
export function getUsers(params) {
  return request.get('/users', { params })
}

// 创建用户
export function createUser(data) {
  return request.post('/users', data)
}

// 更新用户
export function updateUser(id, data) {
  return request.put(`/users/${id}`, data)
}

// 删除用户
export function deleteUser(id) {
  return request.delete(`/users/${id}`)
}

// 重置密码
export function resetPassword(id) {
  return request.post(`/users/${id}/reset-password`)
}

// 获取所有角色
export function getAllRoles() {
  return request.get('/users/roles/all')
}

// 获取系统设置
export function getSystemSettings() {
  return request.get('/system/settings')
}

// 更新系统设置
export function updateSystemSetting(data) {
  return request.put('/system/settings', data)
}

// 获取操作日志
export function getOperationLogs(params) {
  return request.get('/system/logs', { params })
}

// 备份数据库
export function backupDatabase() {
  return request.post('/system/backup')
}

// 获取系统信息
export function getSystemInfo() {
  return request.get('/system/info')
}
