<template>
  <div class="stat-desk">
    <header class="stat-title"><h1>数据统计</h1>
      <el-button :loading="exporting" @click="exportCategories"><el-icon><Download /></el-icon>导出分类统计</el-button>
    </header>
    <p v-if="exportError" class="stat-message" role="alert">{{ exportError }}</p>

    <section class="stat-panel annual" aria-labelledby="annual-title">
      <header class="stat-section-head"><h2 id="annual-title"><el-icon><TrendCharts /></el-icon>按月份统计</h2>
        <el-date-picker v-model="selectedYear" type="year" value-format="YYYY" placeholder="选择年份" aria-label="选择统计年份" :clearable="false" @change="loadMonths" />
      </header>
      <p v-if="monthError" role="alert" class="stat-message">月度统计读取失败 <button @click="loadMonths">重新读取</button></p>
      <p v-else-if="monthRows === null" class="stat-message" role="status">正在读取月度统计…</p>
      <template v-else>
        <div class="annual-content">
          <div class="annual-figure" aria-live="polite">
            <span>{{ selectedMonth == null ? selectedYear + ' 年签约金额' : selectedYear + ' 年 ' + (selectedMonth + 1) + ' 月签约金额' }}</span>
            <strong>{{ money(figure.total_amount) }}</strong>
            <small>签约合同 <b>{{ figure.count }}</b> 份</small>
            <button v-if="selectedMonth != null" type="button" @click="selectedMonth = null">查看全年</button>
          </div>
          <div class="monthly-chart" aria-label="各月签约金额">
            <button v-for="(row, i) in months" :key="i" type="button" :aria-pressed="selectedMonth === i"
              :aria-label="(i + 1) + '月，' + row.count + '份，' + money(row.total_amount)" @click="selectedMonth = selectedMonth === i ? null : i">
              <span class="bar-area"><i :class="{ populated: row.total_amount > 0 }" :style="{ height: percentage(row.total_amount, monthlyMax) }"></i></span>
              <small>{{ i + 1 }}月</small>
            </button>
          </div>
        </div>
        <details v-if="monthRows.length" class="stat-month-details"><summary>月度签约明细</summary>
          <table><thead><tr><th>月份</th><th>合同数量</th><th>总金额</th></tr></thead>
            <tbody><tr v-for="r in monthRows" :key="r.month"><td>{{ r.month }}</td><td>{{ r.count }} 份</td><td>{{ money(r.total_amount) }}</td></tr></tbody>
          </table>
        </details>
        <p v-else class="year-empty">该年没有签约记录</p>
      </template>
    </section>

    <div class="stat-grid">
      <div v-for="(column, index) in reportColumns" :key="index" class="stat-stack">
      <section v-for="report in column" :key="report.key" class="stat-panel report-panel" :class="report.key" :aria-label="report.title">
        <header class="stat-section-head"><h2><el-icon><component :is="report.icon" /></el-icon>{{ report.title }}</h2></header>
        <p v-if="errors[report.key]" class="stat-message" role="alert">数据读取失败 <button @click="loadReport(report)">重新读取</button></p>
        <p v-else-if="rows[report.key] == null" class="stat-message" role="status">正在读取…</p>
        <p v-else-if="!rows[report.key].length" class="report-empty"><el-icon><DataLine /></el-icon>{{ report.empty }}</p>
        <table v-else>
          <thead><tr><th>{{ report.label }}</th><th v-if="report.key === 'expiry'">总数</th><th>{{ report.key === 'expiry' ? '到期数' : '合同数量' }}</th><th>{{ report.key === 'expiry' ? '到期率' : '总金额' }}</th></tr></thead>
          <tbody><tr v-for="r in rows[report.key]" :key="r.id ?? r.status ?? r.name">
            <td class="row-name"><span v-if="r.status" class="status-dot" :data-status="r.status"></span>{{ r.name ?? (statusLabels[r.status] || r.status) }}</td>
            <td v-if="report.key === 'expiry'">{{ r.total }} 份</td>
            <td>{{ report.key === 'expiry' ? r.expired_count : r.count }} 份</td>
            <td class="row-value">
              <b>{{ report.key === 'expiry' ? r.expired_rate + '%' : money(r.total_amount) }}</b>
              <i aria-hidden="true" class="value-track"><i :style="{ width: percentage(report.key === 'expiry' ? r.expired_rate : r.total_amount, report.key === 'expiry' ? 100 : maxima[report.key]) }"></i></i>
            </td>
          </tr></tbody>
        </table>
      </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { saveDownload } from '@/api/download'
import { getStatisticsByCategory, getStatisticsByStatus, getStatisticsByPartner, getStatisticsByMonth, getExpiryRanking, exportStatistics } from '@/api/statistics'

const reports = [
  { key: 'category', title: '按分类统计', label: '分类名称', icon: 'FolderOpened', load: getStatisticsByCategory, empty: '尚无合同分类' },
  { key: 'status', title: '按状态统计', label: '状态', icon: 'PieChart', load: getStatisticsByStatus, empty: '尚无合同可统计' },
  { key: 'partner', title: '按合作方统计（TOP 10）', label: '合作方名称', icon: 'Connection', load: () => getStatisticsByPartner({ limit: 10 }), empty: '尚无合作方统计' },
  { key: 'expiry', title: '到期占比排行', label: '分类名称', icon: 'Histogram', load: () => getExpiryRanking({ limit: 10 }), empty: '尚无合同可计算到期占比' }
]
const reportColumns = [[reports[0], reports[2]], [reports[1], reports[3]]]
const statusLabels = { active: '生效中', expired: '已到期', terminated: '已终止', archived: '已归档', pending: '待审核' }
const rows = reactive({})
const errors = reactive({})
const currency = new Intl.NumberFormat('zh-CN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })
const money = value => '¥' + currency.format(value)
const percentage = (value, max) => (max ? Math.min(100, value / max * 100) : 0) + '%'
const maxima = computed(() => Object.fromEntries(reports.map(r => [r.key, (rows[r.key] || []).reduce((max, row) => Math.max(max, row.total_amount || 0), 0)])))
const selectedYear = ref(String(new Date().getFullYear()))
const selectedMonth = ref(null)
const monthRows = ref(null)
const monthError = ref(false)
const emptyMonth = { count: 0, total_amount: 0 }
const months = computed(() => Array.from({ length: 12 }, (_, i) => (monthRows.value || []).find(r => Number(r.month?.slice(5)) === i + 1) || emptyMonth))
const monthlyMax = computed(() => Math.max(...months.value.map(row => row.total_amount)))
const figure = computed(() => selectedMonth.value == null
  ? months.value.reduce((sum, row) => ({ count: sum.count + row.count, total_amount: sum.total_amount + row.total_amount }), emptyMonth)
  : months.value[selectedMonth.value])
let monthRequest = 0
const exporting = ref(false)
const exportError = ref('')

function readRows(res) {
  if (res?.code !== 200 || !Array.isArray(res.data)) throw new Error('统计数据格式异常')
  return res.data
}
async function loadReport(report) {
  errors[report.key] = false
  try { rows[report.key] = readRows(await report.load()) }
  catch { errors[report.key] = true }
}
async function loadMonths() {
  const request = ++monthRequest
  monthRows.value = null
  monthError.value = false
  selectedMonth.value = null
  try {
    const result = readRows(await getStatisticsByMonth({ year: selectedYear.value }))
    if (request === monthRequest) monthRows.value = result
  } catch {
    if (request === monthRequest) monthError.value = true
  }
}
async function exportCategories() {
  exporting.value = true
  exportError.value = ''
  try {
    const blob = await exportStatistics({ report_type: 'by_category' })
    saveDownload(blob, `合同分类统计_${new Date().toISOString().slice(0, 10)}.xlsx`)
  } catch {
    exportError.value = '分类统计导出失败，请重新导出。'
  } finally { exporting.value = false }
}
onMounted(() => { loadMonths(); reports.forEach(loadReport) })
</script>

<style scoped src="./statistics.css"></style>
