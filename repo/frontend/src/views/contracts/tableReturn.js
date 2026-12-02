let returningTable = null

// Restore only the same history entry on a direct trip from the table to a detail and back.
export function openTableDetail(router, id, snapshot) {
  const source = router.currentRoute.value.fullPath
  const position = window.history.state?.position
  const detail = router.resolve({ name: 'ContractDetail', params: { id } }).fullPath
  const unregister = router.afterEach((to, from, failure) => {
    if (!failure && from.fullPath === source && to.fullPath === detail) return
    unregister()
    if (!failure && from.fullPath === detail && to.fullPath === source && window.history.state?.position === position) {
      returningTable = snapshot
    }
  })
  return router.push(detail)
}

export function takeReturningTable() {
  const snapshot = returningTable
  returningTable = null
  return snapshot
}
