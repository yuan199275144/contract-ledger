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

const workbookType = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
export const selectionFormats = {
  xlsx: { type: workbookType, extension: '.xlsx', name: '选中合同及原件', description: '含原件的 Excel 工作簿' },
  zip: { type: 'application/zip', extension: '.zip', name: '合同分享包', description: '台账与原件 ZIP' },
  ledger: { type: workbookType, extension: '.xlsx', name: '选中合同台账', description: 'Excel 台账' }
}

export async function exportSelectedContracts(ids, format) {
  const spec = selectionFormats[format]
  try {
    const { stream, headers } = await request.post('/contracts/export/selected', { ids }, {
      params: { format },
      adapter: 'fetch',
      responseType: 'stream',
      timeout: 0,
      validateStatus: status => status === 200,
      transformResponse: [(stream, headers) => ({ stream, headers })]
    })
    if (!stream || headers['content-type']?.split(';')[0] !== spec.type || !(Number(headers['content-length']) > 0)) {
      await stream?.cancel()
      throw new Error('未收到有效的导出文件，请重试。')
    }
    const encoded = headers['x-export-filename']
    return { stream, filename: encoded ? decodeURIComponent(encoded) : spec.name + spec.extension }
  } catch (error) {
    const data = error.response?.data
    if (data?.headers?.['content-type']?.split(';')[0] === 'application/json') {
      const problem = await new Response(data.stream).json().catch(() => null)
      if (typeof problem?.detail === 'string') throw new Error(problem.detail)
    } else if (data?.stream) {
      await data.stream.cancel().catch(() => {})
    }
    throw error
  }
}
