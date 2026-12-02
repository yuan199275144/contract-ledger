import request from './request'

// 获取合同列表
export function getContracts(params) {
  return request.get('/contracts', { params })
}

// 获取合同详情
export function getContract(id) {
  return request.get(`/contracts/${id}`)
}

// 创建合同
export function createContract(data) {
  return request.post('/contracts', data)
}

// 更新合同
export function updateContract(id, data) {
  return request.put(`/contracts/${id}`, data)
}

// 删除合同
export function deleteContract(id) {
  return request.delete(`/contracts/${id}`)
}

// 上传附件
export function uploadAttachment(file, kind) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post('/contracts/upload', formData, { params: { kind }, timeout: 0 })
}

export function downloadAttachment(id, kind, key) {
  return request.get(`/contracts/${id}/attachment`, {
    params: { raw: true, kind, key },
    responseType: 'blob',
    timeout: 0,
    validateStatus: status => status === 200,
    transformResponse: [(blob, headers, status) => {
      if (status !== 200) return blob
      const encoded = headers['x-original-filename']
      const name = encoded ? decodeURIComponent(encoded) : undefined
      return { blob, name }
    }]
  })
}

// 合同续签
export function renewContract(data) {
  return request.post('/contracts/renew', data)
}

// 合同终止
export function terminateContract(data) {
  return request.post('/contracts/terminate', data)
}

// 合同归档
export function archiveContract(id) {
  return request.post(`/contracts/${id}/archive`)
}

// 获取到期预警
export function getWarnings() {
  return request.get('/contracts/warnings')
}

// 导出合同
export function exportContracts(params) {
  return request.get('/contracts/export/excel', { params, responseType: 'blob' })
}

export async function exportSelectedContracts(ids) {
  const mime = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  try {
    return await request.post('/contracts/export/selected', { ids }, {
      responseType: 'blob',
      timeout: 0,
      validateStatus: status => status === 200,
      transformResponse: [(blob, headers, status) => {
        if (status !== 200) return blob
        if (!(blob instanceof Blob) || !blob.size || blob.type.split(';')[0] !== mime) {
          throw new Error('未收到有效的 Excel 文件，请重试。')
        }
        const encoded = headers['x-export-filename']
        return { blob, filename: encoded ? decodeURIComponent(encoded) : '选中合同.xlsx' }
      }]
    })
  } catch (error) {
    const body = error.response?.data
    if (body instanceof Blob && body.type.split(';')[0] === 'application/json') {
      const problem = await new Response(body).json().catch(() => null)
      if (typeof problem?.detail === 'string') throw new Error(problem.detail)
    }
    throw error
  }
}
