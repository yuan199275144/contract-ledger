import request from './request'

// 获取统计概览
export function getStatisticsOverview() {
  return request.get('/statistics/overview')
}

// 按分类统计
export function getStatisticsByCategory(params) {
  return request.get('/statistics/by-category', { params })
}

// 按合作方统计
export function getStatisticsByPartner(params) {
  return request.get('/statistics/by-partner', { params })
}

// 按状态统计
export function getStatisticsByStatus() {
  return request.get('/statistics/by-status')
}

// 按月份统计
export function getStatisticsByMonth(params) {
  return request.get('/statistics/by-month', { params })
}

// 到期占比排行
export function getExpiryRanking(params) {
  return request.get('/statistics/expiry-ranking', { params })
}

// 获取合同流水台账
export function getContractLogs(params) {
  return request.get('/statistics/logs', { params })
}

// 导出统计报表
export function exportStatistics(params) {
  return request.get('/statistics/export', { params, responseType: 'blob' })
}
