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

export async function exportBackup() {
  const { body, filename, size, type } = await request.post('/system/backup/export', null, {
    adapter: 'fetch',
    responseType: 'stream',
    timeout: 0,
    validateStatus: status => status === 200,
    transformResponse: [(body, headers) => ({
      body,
      filename: headers['x-backup-filename'] || '',
      size: Number(headers['content-length']),
      type: headers['content-type']?.split(';')[0].trim().toLowerCase()
    })]
  }).catch(async error => {
    const data = error.response?.data
    if (data?.body && data.type === 'application/json') {
      const problem = await new Response(data.body).json().catch(() => null)
      if (typeof problem?.detail === 'string') error.response.data = problem
    } else if (data?.body) {
      await data.body.cancel().catch(() => {})
    }
    throw error
  })
  if (!body || type !== 'application/zip' || !Number.isSafeInteger(size) || size < 1 ||
      !/^[\w.-]+\.zip$/i.test(filename)) {
    await body?.cancel()
    throw new Error('备份服务返回的文件信息无效')
  }

  let received = 0
  const checked = body.pipeThrough(new TransformStream({
    transform(chunk, controller) {
      received += chunk.byteLength
      if (received > size) throw new Error('备份文件长度不符')
      controller.enqueue(chunk)
    },
    flush() {
      if (received !== size) throw new Error('备份文件未接收完整')
    }
  }))
  return { stream: checked, filename }
}

// 获取系统信息
export function getSystemInfo() {
  return request.get('/system/info')
}
