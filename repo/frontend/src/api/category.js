import request from './request'

// 获取分类列表
export function getCategories(params) {
  return request.get('/categories', { params })
}

// 创建分类
export function createCategory(data) {
  return request.post('/categories', data)
}

// 更新分类
export function updateCategory(id, data) {
  return request.put(`/categories/${id}`, data)
}

// 删除分类
export function deleteCategory(id) {
  return request.delete(`/categories/${id}`)
}

// 获取合作方列表
export function getPartners(params) {
  return request.get('/partners', { params })
}

// 获取所有合作方
export function getAllPartners() {
  return request.get('/partners/all')
}

// 创建合作方
export function createPartner(data) {
  return request.post('/partners', data)
}

// 更新合作方
export function updatePartner(id, data) {
  return request.put(`/partners/${id}`, data)
}

// 删除合作方
export function deletePartner(id) {
  return request.delete(`/partners/${id}`)
}
