<template>
  <div class="dashboard-breakdown">
    <section class="breakdown-panel" aria-labelledby="breakdown-category-title">
      <header class="breakdown-heading">
        <h2 id="breakdown-category-title"><el-icon aria-hidden="true"><FolderOpened /></el-icon>合同分类分布</h2>
        <span v-if="usedCategories.length">按份数占比</span>
        <span v-else-if="categories?.length">已建 {{ categories.length }} 类</span>
      </header>
      <p v-if="categories === null" class="breakdown-note">分类统计暂不可用</p>
      <ul v-else-if="usedCategories.length" class="breakdown-rows">
        <li v-for="row in usedCategories" :key="row.id" class="category-row">
          <div class="breakdown-line">
            <span class="breakdown-name" :title="row.name">{{ row.name }}</span>
            <span class="breakdown-count">{{ row.count }} 份</span>
            <span class="breakdown-money">{{ formatAmount(row.total_amount) }}</span>
          </div>
          <div class="category-track" aria-hidden="true">
            <i :style="{ width: percent(row.count, categoryCount) }"></i>
          </div>
        </li>
      </ul>
      <div v-else-if="categories.length" class="category-presets">
        <span v-for="row in categories.slice(0, 6)" :key="row.id">{{ row.name }}</span>
        <small v-if="categories.length > 6">另 {{ categories.length - 6 }} 类</small>
      </div>
      <p v-else class="breakdown-note">尚未建立合同分类</p>
    </section>

    <section class="breakdown-panel" aria-labelledby="breakdown-status-title">
      <header class="breakdown-heading">
        <h2 id="breakdown-status-title"><el-icon aria-hidden="true"><PieChart /></el-icon>履约状态</h2>
        <span v-if="usedStatuses.length">按份数占比</span>
      </header>
      <p v-if="statuses === null" class="breakdown-note">履约状态统计暂不可用</p>
      <template v-else>
        <div class="status-distribution">
          <div class="status-dial" :style="{ '--slices': ringGradient }" aria-hidden="true">
            <div class="dial-center">
              <strong>{{ selectedRow ? Math.round(selectedRow.count / statusCount * 100) + '%' : statusCount || '—' }}</strong>
              <span>{{ selectedRow ? statusNames[selectedRow.status] || selectedRow.status : '份合同' }}</span>
            </div>
          </div>
          <ul v-if="usedStatuses.length" class="breakdown-rows">
            <li v-for="row in usedStatuses" :key="row.status" class="status-row">
              <button type="button" class="breakdown-line" :aria-pressed="selectedRow?.status === row.status"
                :aria-label="(statusNames[row.status] || row.status) + '，' + row.count + ' 份，查看占比'"
                @click="selected = selected === row.status ? null : row.status">
                <span class="breakdown-name"><i :style="{ background: color(row.status) }" aria-hidden="true"></i>{{ statusNames[row.status] || row.status }}</span>
                <span class="breakdown-count">{{ row.count }} 份</span>
                <span class="breakdown-money">{{ formatAmount(row.total_amount) }}</span>
              </button>
            </li>
          </ul>
          <p v-else class="breakdown-note">{{ total === 0 ? '尚无合同可统计' : '暂无履约状态记录' }}</p>
        </div>
      </template>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  categories: { type: Array, default: null },
  statuses: { type: Array, default: null },
  total: { type: Number, default: null }
})

const statusNames = { active: '生效中', expired: '已到期', terminated: '已终止', archived: '已归档', pending: '待审核' }
const colors = { active: '#82e8b3', expired: '#f3a095', archived: '#dfc192', pending: '#95bff2', terminated: '#b9a9d7' }
const color = status => colors[status] || '#98b1bb'
const selected = ref(null)
const currency = new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY', minimumFractionDigits: 0, maximumFractionDigits: 2 })
function formatAmount(value) {
  return Number.isFinite(value) ? currency.format(value) : '—'
}
const usedCategories = computed(() => (props.categories || []).filter(row => row.count > 0))
const usedStatuses = computed(() => (props.statuses || []).filter(row => row.count > 0))
const categoryCount = computed(() => usedCategories.value.reduce((sum, row) => sum + row.count, 0))
const statusCount = computed(() => usedStatuses.value.reduce((sum, row) => sum + row.count, 0))
const selectedRow = computed(() => usedStatuses.value.find(row => row.status === selected.value))
const ringGradient = computed(() => {
  if (!statusCount.value) return 'repeating-conic-gradient(from -90deg, #55746955 0deg 23deg, #233832 23deg 30deg)'
  let end = 0
  const slices = usedStatuses.value.map(row => {
    const start = end
    end += row.count / statusCount.value * 360
    const tint = selectedRow.value && selectedRow.value !== row ? color(row.status) + '52' : color(row.status)
    return tint + ' ' + start + 'deg ' + end + 'deg'
  })
  return 'conic-gradient(from -90deg,' + slices.join(',') + ')'
})
const percent = (count, sum) => (count / sum * 100) + '%'
</script>

<style scoped>
.dashboard-breakdown {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.breakdown-panel {
  min-width: 0;
  padding: 15px 17px;
  border: 1px solid var(--omp-stroke);
  border-radius: 16px;
  background: radial-gradient(ellipse at 90% 0%,#62bca712,transparent 56%),linear-gradient(125deg,#1c2929c9,#12191ddc 64%);
  box-shadow: inset 0 1px 0 #dbfff013,0 9px 22px #0002;
}
.breakdown-heading, .breakdown-heading h2, .category-presets, .status-row .breakdown-name { display: flex; align-items: center; }
.breakdown-heading { justify-content: space-between; gap: 10px; margin-bottom: 13px; }
.breakdown-heading h2 { margin: 0; gap: 8px; color: var(--omp-text); font-size: 15px; font-weight: 630; }
.breakdown-heading .el-icon { color: #a9d9c3; font-size: 16px; }
.breakdown-heading > span, .category-presets small { color: var(--omp-muted); font-size: 11px; }
.breakdown-rows { list-style: none; padding: 0; margin: 0; max-height: 215px; overflow-y: auto; }
.category-row + .category-row { margin-top: 10px; }
.breakdown-line { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; align-items: baseline; gap: 12px; font-size: 12px; }
.breakdown-name { color: var(--omp-text); overflow-wrap: anywhere; }
.breakdown-count, .breakdown-money { font-variant-numeric: tabular-nums; }
.breakdown-count { color: var(--omp-muted); white-space: nowrap; }
.breakdown-money { color: #d3dfdb; text-align: right; overflow-wrap: anywhere; }
.category-track { overflow: hidden; border-radius: 99px; background: #2a3738; }
.category-track { height: 4px; margin-top: 6px; }
.category-row { --bar:#86d9b2; }
.category-row:nth-child(3n + 2) { --bar:#82c9d4; }
.category-row:nth-child(3n) { --bar:#a6b6e4; }
.category-track i { display: block; height: 100%; border-radius: inherit; transform-origin:left; background:linear-gradient(90deg,#40625c,var(--bar)); }
.category-presets { flex-wrap: wrap; gap: 5px; }
.category-presets > span {
  padding: 3px 7px; border: 1px solid #323d38; border-radius: 6px;
  background: #19221f; color: #b5cabc; font-size: 11px; overflow-wrap: anywhere;
}
.status-distribution { display:grid;grid-template-columns:82px minmax(0,1fr);align-items:center;gap:16px; }
.status-dial { width:82px;aspect-ratio:1;display:grid;place-items:center;position:relative;border-radius:50%;background:var(--slices);box-shadow:0 0 21px #48de9914,inset 0 0 0 1px #e1fff62b; }
.dial-center { position:absolute;inset:8px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;border:1px solid #c0f9db1f;border-radius:50%;background:radial-gradient(ellipse at top,#233834,#141e23 75%); }
.dial-center strong { font:580 20px/1.1 'Segoe UI',sans-serif;color:#ecfff6;font-variant-numeric:tabular-nums; }
.dial-center span { color:#b6c6be;font-size:10px; }
.status-row button { padding:6px 5px;width:100%;border:1px solid transparent;border-radius:7px;background:transparent;text-align:left;font:inherit;font-size:12px;cursor:pointer; }
.status-row button:is(:hover,[aria-pressed=true]) { border-color:#9ff8cf30;background:#86dbc011; }
.status-row button:focus-visible { outline:2px solid #9ce2bd;outline-offset:-2px; }
.status-row .breakdown-name { gap:6px; }
.status-row i { flex: none; width: 7px; height: 7px; border-radius: 50%; }
.breakdown-note { margin: 0; font-size: 12px; color: var(--omp-muted); }
@keyframes enter-bar { from { transform:scaleX(0); } to { transform:scaleX(1); } }
@media (prefers-reduced-motion:no-preference) { .category-track i { animation:enter-bar .58s cubic-bezier(.2,.8,.2,1) both; } }
@media (max-width:1150px) { .status-distribution { grid-template-columns:65px minmax(0,1fr);gap:9px; } .status-dial { width:65px; } .status-row .breakdown-line { gap:5px; } }
@media (max-width: 900px) {
  .dashboard-breakdown { grid-template-columns: minmax(0, 1fr); gap: 9px; }
  .breakdown-panel { padding: 13px; }
}
</style>
