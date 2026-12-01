<template>
  <section class="overview-strip" aria-label="全部合同统计" :aria-busy="loading">
    <div class="overview-item">
      <div class="overview-face">
        <div class="overview-top"><span>合同总数</span><el-icon class="overview-icon"><Files /></el-icon></div>
        <div class="overview-value"><b>{{ overview?.total_contracts ?? '—' }}</b><small>份合同</small></div>
      </div>
    </div>
    <RouterLink to="/statistics" class="overview-item" title="查看数据统计">
      <div class="overview-face">
        <div class="overview-top"><span>总签约金额</span><el-icon class="overview-icon"><Wallet /></el-icon></div>
        <div class="overview-value overview-amount"><b :title="amount">{{ amount }}</b></div>
      </div>
    </RouterLink>
    <div class="overview-item">
      <div class="overview-face">
        <div class="overview-top"><span>生效合同</span><el-icon class="overview-icon"><DocumentChecked /></el-icon></div>
        <div class="overview-value"><b>{{ overview?.active_contracts ?? '—' }}</b><small>份合同</small></div>
      </div>
    </div>
    <RouterLink to="/warnings" class="overview-item overview-warning" title="查看到期预警">
      <div class="overview-face">
        <div class="overview-top"><span>临近到期<span v-if="warningDays"> · {{ warningDays }} 天内</span></span><el-icon class="overview-icon"><Bell /></el-icon></div>
        <div class="overview-value"><b>{{ overview?.warning_contracts ?? '—' }}</b><small>份合同</small></div>
      </div>
    </RouterLink>
    <div v-if="failed" class="overview-error" role="status">
      暂时无法读取合同统计。<button type="button" @click="refresh">重试</button>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getStatisticsOverview } from '@/api/statistics'
import { getSystemSettings } from '@/api/system'

const overview = ref(null)
const warningDays = ref(null)
const loading = ref(false)
const failed = ref(false)
let requestNumber = 0

const currency = new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY' })
const amount = computed(() => overview.value?.total_amount == null ? '—' : currency.format(overview.value.total_amount))

async function refresh() {
  const current = ++requestNumber
  loading.value = true
  failed.value = false
  // 统计接口本身按服务器配置计算临期数量，设置接口仅补充时间范围标签。
  const [summary, settings] = await Promise.allSettled([getStatisticsOverview(), getSystemSettings()])
  if (current !== requestNumber) return
  const counts = summary.status === 'fulfilled' && summary.value.code === 200 ? summary.value.data : null
  overview.value = counts
  failed.value = !counts
  const days = settings.status === 'fulfilled' && settings.value.code === 200 ? Number(settings.value.data?.warning_days) : null
  warningDays.value = Number.isInteger(days) && days > 0 ? days : null
  loading.value = false
}

onMounted(refresh)
defineExpose({ refresh })
</script>

<style scoped>
.overview-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}
.overview-item {
  min-width: 0;
  border-radius: 20px;
  color: var(--omp-text);
  text-decoration: none;
}
.overview-face {
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 100%;
  min-height: 98px;
  padding: 12px 15px 13px;
  border-radius: inherit;
  background:
    linear-gradient(117deg, transparent 18%, rgba(255,255,255,.036) 43%, transparent 68%),
    linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.015)),
    rgba(12,14,20,.55);
  border: 1px solid var(--omp-stroke);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06);
  backdrop-filter: blur(20px);
}
.overview-item:nth-child(2) .overview-face { background-position: 16px 0, 0 0; }
.overview-item:nth-child(3) .overview-face { background-position: -18px 0, 0 0; }
a.overview-item:hover .overview-face { border-color: rgba(255,255,255,.19); }
a.overview-item:focus-visible { outline: 2px solid var(--omp-green); outline-offset: 2px; }
.overview-error button:focus-visible {
  outline: 2px solid var(--omp-green); outline-offset: -3px;
}
@keyframes overview-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-3px); }
}
@media (prefers-reduced-motion: no-preference) {
  .overview-face { animation: overview-float 5.6s ease-in-out infinite; }
  .overview-item:nth-child(2) .overview-face { animation-delay: .7s; }
  .overview-item:nth-child(3) .overview-face { animation-delay: 1.3s; }
  .overview-item:nth-child(4) .overview-face { animation-delay: 1.9s; }
}
.overview-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 3px; min-width: 0; color: var(--omp-muted); font-size: 12.5px; }
.overview-top > span { padding-top: 1px; line-height: 1.45; }
.overview-icon {
  display: grid; flex: none; place-items: center; width: 30px; height: 30px;
  border-radius: 9px; font-size: 16px; color: #d5dbe6; background: rgba(255,255,255,.045);
}
.overview-warning .overview-icon { color: #ff5d73; background: rgba(255,93,115,.085); }
.overview-warning .overview-value b { color: #ffd0d6; }
.overview-value { min-width: 0; display: flex; align-items: baseline; gap: 7px; margin-top: 5px; }
.overview-value b {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--omp-text);
  font: 680 clamp(25px, 2.25vw, 34px)/1.05 "Segoe UI", "Microsoft YaHei UI", sans-serif;
  font-variant-numeric: tabular-nums;
}
.overview-value small { flex: none; font-size: 12px; color: var(--omp-muted); }
.overview-amount b { font-size: clamp(19px, 1.65vw, 27px); letter-spacing: -.035em; }
.overview-error { grid-column: 1 / -1; padding: 0 4px; color: #ffc4cb; font-size: 12px; }
.overview-error button { padding: 0; border: 0; background: none; color: inherit; cursor: pointer; text-decoration: underline; }
@media (max-width: 1440px) {
  .overview-strip { gap: 8px; margin-bottom: 10px; }
  .overview-item { border-radius: 17px; }
  .overview-face { min-height: 83px; padding: 9px 12px 11px; }
  .overview-icon { width: 25px; height: 25px; font-size: 14px; }
}
@media (max-width: 850px) {
  .overview-strip { grid-template-columns: repeat(2, minmax(0,1fr)); }
  .overview-face { min-height: 72px; padding: 7px 11px 9px; }
  .overview-value { margin-top: 3px; }
}
@media (max-width: 450px) {
  .overview-strip { gap: 5px; }
  .overview-item { border-radius: 12px; }
  .overview-face { padding-inline: 8px; }
  .overview-top { font-size: 11px; align-items: center; }
  .overview-icon { width: 20px; height: 20px; }
  .overview-value small { font-size: 10px; }
}

</style>
