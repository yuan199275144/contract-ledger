<template>
  <section class="contract-timeline" aria-label="本页合同期限时间线">
    <header class="timeline-head">
      <div><i></i><h2>合同期限</h2><el-icon><Calendar /></el-icon><span>{{ yearRange }}</span></div>
      <div class="timeline-tools">
        <button type="button" title="前十二个月" aria-label="前十二个月" @click="offset--">‹</button>
        <button type="button" @click="offset = 0">今天</button>
        <button type="button" title="后十二个月" aria-label="后十二个月" @click="offset++">›</button>
      </div>
    </header>
    <div class="timeline-scale"><span></span><div><span v-for="month in months" :key="month">{{ month }}月</span></div></div>
    <div class="timeline-tracks">
      <div v-if="todayMark !== null" class="timeline-markers" aria-hidden="true">
        <i class="timeline-today" :style="{ left: todayMark + '%' }"></i>
      </div>
      <div v-for="item in visible" :key="item.row.id" class="timeline-row">
        <span :title="item.row.name">{{ item.row.name }}</span>
        <div><button type="button" class="timeline-bar" :title="item.hint" :aria-label="item.hint" :aria-pressed="selectedId === item.row.id" :style="{ left: item.left + '%', width: item.width + '%' }" @click="$emit('select', item.row.id)">{{ item.row.expire_date }}</button></div>
      </div>
      <p v-if="!visible.length" class="timeline-none">本页合同在这段时间内没有期限记录</p>
    </div>
  </section>
</template>
<script setup>
import { computed, ref } from 'vue'
const props = defineProps({ records: { type: Array, required: true }, selectedId: [Number, String] })
defineEmits(['select'])
const offset = ref(0)
const now = new Date()
const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
const day = 86400000
// Display three preceding months so that today is visible even on January 1.
const monthStart = i => new Date(Date.UTC(now.getFullYear() + offset.value, now.getMonth() - 3 + i, 1))
const months = computed(() => Array.from({ length: 12 }, (_, i) => monthStart(i).getUTCMonth() + 1))
const yearRange = computed(() => {
  const start = monthStart(0), end = monthStart(11)
  return start.getUTCFullYear() + '.' + (start.getUTCMonth() + 1) + ' – ' + end.getUTCFullYear() + '.' + (end.getUTCMonth() + 1)
})
// Each month gets one equal-size column. Interpolate days within its actual month.
function position(date) {
  const d = new Date(date), start = monthStart(0)
  const index = 12 * (d.getUTCFullYear() - start.getUTCFullYear()) + d.getUTCMonth() - start.getUTCMonth()
  const days = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate()
  return (index + (d.getUTCDate() - 1) / days) / 12 * 100
}
const todayMark = computed(() => {
  const value = position(today)
  return value >= 0 && value < 100 ? value : null
})
const visible = computed(() => {
  const lanes = []
  for (const row of props.records) {
    const end = Date.parse(row.expire_date)
    const start = row.sign_date ? Date.parse(row.sign_date) : end
    if (!Number.isFinite(start) || !Number.isFinite(end) || end < start || end < +monthStart(0) || start >= +monthStart(12)) continue
    const left = Math.min(99.4, Math.max(0, position(start)))
    lanes.push({ row, end, left, width: Math.min(100-left, Math.max(.6, position(end + day) - left)),
      hint: row.name + ' · ' + (row.sign_date ? row.sign_date + ' 至 ' : '到期 ') + row.expire_date })
  }
  lanes.sort((a, b) => a.end - b.end)
  const shown = lanes.slice(0, 4)
  const current = lanes.find(item => item.row.id === props.selectedId)
  if (current && !shown.includes(current)) shown[shown.length - 1] = current
  return shown
})
</script>
