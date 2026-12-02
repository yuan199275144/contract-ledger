<template>
  <div class="warning-desk">
    <header class="warning-title"><h1>到期预警</h1><span v-if="warningDays !== null" class="range-tag"><el-icon><Clock /></el-icon>未来 {{ warningDays }} 天</span></header>
    <p v-if="failed" class="warning-failure" role="alert">到期预警读取失败 <button type="button" @click="fetchData">重新读取</button></p>
    <p v-else-if="loading && warningDays == null" class="warning-failure" role="status">正在读取到期预警…</p>
    <template v-else>
      <section class="warning-summary" aria-label="到期预警概览">
        <div class="signal-mark" aria-hidden="true"><i></i><i></i><i></i><b></b><el-icon><Bell /></el-icon></div>
        <div class="warning-value"><span>即将到期合同</span><strong>{{ tableData.length }}<small>份</small></strong></div>
        <div class="warning-value warning-amount"><span>涉及签约金额</span><strong>{{ formatMoney(totalAmount) }}</strong></div>
        <div class="window-track"><span>到期分布</span>
          <div class="window-line" aria-hidden="true"><i v-for="[days, count] in dayCounts" :key="days"
            :class="{ urgent: days <= 7 }" :style="{ left: (days / Math.max(1,warningDays) * 100) + '%', height: Math.min(27,10 + count * 2) + 'px' }"></i></div>
          <div class="window-labels"><small>今天</small><small>{{ warningDays }} 天</small></div>
        </div>
      </section>
      <section class="warning-list" aria-label="预警合同明细" :aria-busy="loading">
        <header class="warning-list-head"><h2><el-icon><Memo /></el-icon>预警合同明细</h2>
          <div v-if="tableData.length" class="warning-filter" aria-label="按剩余天数筛选">
            <button type="button" v-for="option in filters" :key="option.key" :aria-pressed="filter === option.key" @click="filter = option.key">{{ option.label }}</button>
          </div>
        </header>
        <table v-if="visibleRows.length" class="warning-table">
          <thead><tr><th>合同名称 / 编号</th><th>分类 / 合作方</th><th>签约金额</th><th>到期日期 / 剩余天数</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="row in visibleRows" :key="row.id">
              <td class="contract-id"><b>{{ row.name }}</b><small>{{ row.contract_no }}</small></td>
              <td class="contract-party"><b>{{ row.category_name || '—' }}</b><small>{{ row.partner_name || '—' }}</small></td>
              <td class="contract-money"><span class="mobile-field">签约金额</span>{{ formatMoney(row.amount) }}</td>
              <td class="contract-date"><time :datetime="row.expire_date">{{ row.expire_date }}</time>
                <small class="due-pill" :class="band(row.expire_date)">{{ daysLeft(row.expire_date) === 0 ? '今天到期' : daysLeft(row.expire_date) + ' 天后' }}</small>
              </td>
              <td class="contract-actions"><button type="button" @click="$router.push('/contracts/' + row.id)">查看</button>
                <button v-if="hasPermission('contract:write')" type="button" @click="handleRenew(row)">续签</button></td>
            </tr>
          </tbody>
        </table>
        <div v-else class="warning-empty">
          <span aria-hidden="true"><el-icon><component :is="tableData.length ? 'Filter' : 'CircleCheck'" /></el-icon></span>
          <strong>{{ tableData.length ? '当前期限内没有合同到期' : '近期没有合同到期' }}</strong>
          <p v-if="!tableData.length">未来 {{ warningDays }} 天内到期的生效合同会显示在这里。</p>
          <button v-else type="button" @click="filter = 'all'">查看全部期限</button>
        </div>
      </section>
    </template>

    <el-dialog v-model="renewDialogVisible" title="合同续签" width="min(400px, 94vw)">
      <el-form :model="renewForm" label-width="100px">
        <el-form-item label="新到期日期">
          <el-date-picker v-model="renewForm.new_expire_date" type="date" placeholder="请选择新到期日期" value-format="YYYY-MM-DD" style="width:100%" />
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="renewForm.remarks" type="textarea" :rows="2" placeholder="请输入备注" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renewDialogVisible = false" :disabled="renewLoading">取消</el-button>
        <el-button type="primary" @click="handleRenewSubmit" :loading="renewLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus/es/components/index'
import { useUserStore } from '@/stores/user'
import { getWarnings, renewContract } from '@/api/contract'

const userStore = useUserStore()
const loading = ref(true)
const failed = ref(false)
const tableData = ref([])
const warningDays = ref(null)
const filter = ref('all')
const filters = [
  { key: 'all', label: '全部' }, { key: 'urgent', label: '7 天内' },
  { key: 'near', label: '8–15 天' }, { key: 'later', label: '16 天及以后' }
]
const renewDialogVisible = ref(false)
const renewLoading = ref(false)
const renewForm = reactive({ contract_id: null, new_expire_date: '', remarks: '' })
const hasPermission = permission => userStore.hasPermission(permission)
const formatMoney = value => '¥' + Number(value || 0).toLocaleString('zh-CN', {maximumFractionDigits:2})
const totalAmount = computed(() => tableData.value.reduce((sum, row) => sum + Number(row.amount || 0), 0))
function daysLeft(expireDate) {
  const now = new Date()
  return Math.max(0, Math.round((Date.parse(expireDate) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000))
}
function band(expireDate) {
  const days = daysLeft(expireDate)
  return days <= 7 ? 'urgent' : days <= 15 ? 'near' : 'later'
}
const visibleRows = computed(() => filter.value === 'all' ? tableData.value : tableData.value.filter(row => band(row.expire_date) === filter.value))
const dayCounts = computed(() => {
  const counts = new Map()
  for (const row of tableData.value) {
    const day = daysLeft(row.expire_date)
    counts.set(day, (counts.get(day) || 0) + 1)
  }
  return counts
})
async function fetchData() {
  loading.value = true
  failed.value = false
  try {
    const res = await getWarnings()
    if (res?.code !== 200 || !Array.isArray(res.data)) throw new Error('到期预警数据格式异常')
    tableData.value = res.data
    warningDays.value = res.warning_days ?? 30
  } catch { failed.value = true }
  finally { loading.value = false }
}
function handleRenew(row) {
  Object.assign(renewForm, { contract_id: row.id, new_expire_date: '', remarks: '' })
  renewDialogVisible.value = true
}
async function handleRenewSubmit() {
  if (!renewForm.new_expire_date) {
    ElMessage.warning('请选择新到期日期')
    return
  }
  renewLoading.value = true
  try {
    const res = await renewContract(renewForm)
    if (res?.code !== 200) { ElMessage.error('合同续签失败'); return }
    ElMessage.success('续签成功')
    renewDialogVisible.value = false
    await fetchData()
  } catch { /* Request errors are shown by the shared API client. */ }
  finally { renewLoading.value = false }
}
onMounted(fetchData)
</script>

<style scoped src="./warnings.css"></style>
