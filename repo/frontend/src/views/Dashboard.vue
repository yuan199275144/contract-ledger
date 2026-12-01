<template>
  <div class="dashboard">
    <header class="dash-header">
      <div>
        <p class="dash-date"><el-icon><Calendar /></el-icon>{{ todayLabel }}</p>
        <h1>合同工作台</h1>
      </div>
      <button v-if="canCreate" type="button" class="dash-add" @click="router.push({ name: 'Contracts', query: { action: 'new' } })">
        <el-icon><Plus /></el-icon>新增合同
      </button>
    </header>

    <div v-if="failed" class="dash-alert" role="alert">
      <span>部分工作台数据读取失败</span><button type="button" @click="load">重新读取</button>
    </div>
    <div v-if="loading" class="dash-loading" role="status">正在读取工作台…</div>
    <template v-else>
      <div class="dash-top" :class="{ 'single-panel': !canSeeStats || !canRead }">
        <section v-if="canSeeStats" class="dash-balance" aria-label="合同概览" @pointermove="lightPortfolio" @pointerleave="resetPortfolio">
          <div class="portfolio-surface" aria-hidden="true">
            <div class="portfolio-orbit orbit-a"></div><div class="portfolio-orbit orbit-b"></div>
            <div class="portfolio-orbit orbit-c"></div>
            <div class="portfolio-grid"></div>
          </div>
          <component :is="canRead ? 'router-link' : 'span'" :to="canRead ? '/contracts' : undefined" class="portfolio-object" :aria-label="canRead ? '打开合同档案' : undefined" :aria-hidden="!canRead">
            <span class="portfolio-folder" aria-hidden="true">
              <span class="folder-back"></span>
              <span class="folder-paper paper-back"><i></i></span>
              <span class="folder-paper paper-front"><i></i><b></b></span>
              <span class="folder-glass"><i></i><b></b></span>
            </span>
          </component>
          <div class="balance-caption"><el-icon><Wallet /></el-icon><h2>合同总金额</h2></div>
          <p class="balance-value" :class="{ 'long-amount': amount.length > 12 }"><small v-if="overview">¥</small>{{ amount }}</p>
          <router-link v-if="canRead" class="balance-link" to="/contracts">浏览合同档案 <el-icon><Right /></el-icon></router-link>
          <dl class="balance-totals">
            <div v-for="stat in totals" :key="stat.key"><dt>{{ stat.label }}</dt><dd>{{ overview?.[stat.key] ?? '—' }}<small v-if="overview">份</small></dd></div>
          </dl>
        </section>

        <section v-if="canRead" class="dash-reminders" aria-label="到期提醒">
          <header class="reminder-heading">
            <h2><span class="reminder-icon"><el-icon><AlarmClock /></el-icon></span>到期提醒</h2>
            <router-link to="/warnings" aria-label="查看全部预警">查看全部 <el-icon><Right /></el-icon></router-link>
          </header>
          <div class="reminder-counts">
            <div><span class="count-dot pending-dot"></span><span>即将到期</span><strong>{{ warnings?.length ?? '—' }}</strong></div>
            <div v-if="canSeeStats"><span class="count-dot expired-dot"></span><span>已到期</span><strong>{{ overview?.expired_contracts ?? '—' }}</strong></div>
            <button v-if="selectedDate" type="button" class="reminder-reset" aria-label="清除日期筛选" @click="selectedDate = null">{{ selectedLabel }} <el-icon><Close /></el-icon></button>
          </div>
          <ul v-if="visibleWarnings.length" class="reminder-list">
            <li v-for="item in (selectedDate ? visibleWarnings : visibleWarnings.slice(0, 5))" :key="item.id">
              <router-link :to="{ name: 'ContractDetail', params: { id: item.id } }">
                <time :datetime="item.expire_date">{{ item.expire_date.slice(5).replace('-', '/') }}</time>
                <span class="reminder-name"><b>{{ item.name }}</b><small>{{ item.partner_name || item.contract_no }}</small></span>
                <span class="reminder-due" :class="{ urgent: daysTo(item.expire_date) <= 7 }">{{ dueLabel(item.expire_date) }}</span>
              </router-link>
            </li>
          </ul>
          <div v-else class="reminder-empty">
            <span class="reminder-symbol" aria-hidden="true"><el-icon><component :is="warnings ? 'Calendar' : 'Warning'" /></el-icon></span>
            <div><strong>{{ selectedDate ? selectedLabel + '没有合同到期' : warnings ? '近期没有合同到期' : '暂时无法读取到期提醒' }}</strong>
              <p v-if="warnings && !selectedDate">{{ overview?.total_contracts === 0 ? '录入合同并填写到期日后，就能在这里查看提醒。' : '到期提醒范围内暂无待跟进的合同。' }}</p>
            </div>
          </div>
          <footer v-if="warningDays !== null" class="reminder-window"><el-icon><Clock /></el-icon>提醒范围：未来 {{ warningDays }} 天</footer>
        </section>
      </div>
      <DashboardExpiryCalendar v-if="canRead && warnings && warningDays !== null" :today="today" :window-days="warningDays" :warnings="warnings" :selected="selectedDate" @select="selectedDate = $event" />
      <DashboardBreakdown v-if="canSeeStats" :categories="categories" :statuses="statuses" :total="overview?.total_contracts ?? null" />
      <p v-if="!canSeeStats && !canRead" class="dash-loading">当前账号没有合同或统计查看权限。</p>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import DashboardBreakdown from '@/components/DashboardBreakdown.vue'
import DashboardExpiryCalendar from '@/components/DashboardExpiryCalendar.vue'
import { getStatisticsOverview, getStatisticsByCategory, getStatisticsByStatus } from '@/api/statistics'
import { getWarnings } from '@/api/contract'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const user = useUserStore()
const canSeeStats = computed(() => user.hasPermission('statistics:view'))
const canRead = computed(() => user.hasPermission('contract:read'))
const canCreate = computed(() => canRead.value && user.hasPermission('contract:write'))
const overview = ref(null)
const categories = ref(null)
const statuses = ref(null)
const warnings = ref(null)
const warningDays = ref(null)
const selectedDate = ref(null)
const selectedLabel = computed(() => selectedDate.value && Number(selectedDate.value.slice(5, 7)) + '月' + Number(selectedDate.value.slice(8)) + '日')
const visibleWarnings = computed(() => (warnings.value || []).filter(row => !selectedDate.value || row.expire_date === selectedDate.value))
const loading = ref(true)
const failed = ref(false)
const today = ref(new Date())
const todayLabel = computed(() => new Intl.DateTimeFormat('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'long' }).format(today.value))
const currency = new Intl.NumberFormat('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const amount = computed(() => overview.value ? currency.format(overview.value.total_amount) : '—')
const totals = [
  { key: 'total_contracts', label: '合同总数' },
  { key: 'active_contracts', label: '生效合同' },
  { key: 'month_new_contracts', label: '本月新增' }
]

function daysTo(date) {
  const now = today.value
  return Math.round((Date.parse(date) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000)
}

function dueLabel(date) {
  const days = daysTo(date)
  return days === 0 ? '今天到期' : days + ' 天后'
}

function lightPortfolio(event) {
  if (event.pointerType !== 'mouse' || !window.matchMedia('(prefers-reduced-motion: no-preference)').matches) return
  const card = event.currentTarget
  const box = card.getBoundingClientRect()
  const x = (event.clientX - box.left) / box.width
  const y = (event.clientY - box.top) / box.height
  card.style.setProperty('--light-x', (x * 100).toFixed(1) + '%')
  card.style.setProperty('--light-y', (y * 100).toFixed(1) + '%')
  card.style.setProperty('--object-x', ((x - .5) * 18).toFixed(1) + 'deg')
  card.style.setProperty('--object-y', ((.5 - y) * 12).toFixed(1) + 'deg')
}
function resetPortfolio(event) {
  for (const key of ['--light-x','--light-y','--object-x','--object-y']) event.currentTarget.style.removeProperty(key)
}

async function load() {
  loading.value = true
  failed.value = false
  today.value = new Date()
  selectedDate.value = null
  // Individual requests may fail independently. Keep the other panels usable.
  async function read(request, state, validate) {
    try {
      const response = await request()
      if (response?.code !== 200 || !validate(response.data)) throw new Error('工作台数据格式无效')
      state.value = response.data
      return response
    } catch {
      state.value = null
      failed.value = true
      return null
    }
  }
  const requests = []
  if (canSeeStats.value) requests.push(
    read(getStatisticsOverview, overview, data => data != null && totals.every(s => Number.isFinite(data[s.key])) && Number.isFinite(data.total_amount) && Number.isFinite(data.expired_contracts)),
    read(getStatisticsByCategory, categories, Array.isArray),
    read(getStatisticsByStatus, statuses, Array.isArray)
  )
  if (canRead.value) requests.push(read(getWarnings, warnings, Array.isArray).then(response => {
    warningDays.value = response?.warning_days ?? null
  }))
  await Promise.all(requests)
  loading.value = false
}
onMounted(load)
</script>

<style scoped src="./dashboard.css"></style>
