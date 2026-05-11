import request from './request'

// 获取借阅申请列表
export function getBorrowRequests(params) {
  return request.get('/borrow/requests', { params })
}

// 提交借阅申请
export function createBorrowRequest(data) {
  return request.post('/borrow/apply', data)
}

// 审批借阅申请
export function approveBorrowRequest(data) {
  return request.post('/borrow/approve', data)
}

// 获取借阅记录列表
export function getBorrowRecords(params) {
  return request.get('/borrow/records', { params })
}

// 归还合同
export function returnContract(recordId) {
  return request.post(`/borrow/return/${recordId}`)
}
