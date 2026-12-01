<template>
  <section class="expiry-calendar" aria-label="到期日历">
    <header class="cal-heading">
      <h2><el-icon><Calendar /></el-icon>到期日历</h2>
      <div class="cal-controls">
        <span v-if="warnings.length" class="cal-legend">有合同到期</span>
        <span class="cal-range">{{ rangeLabel }}</span>
        <button v-if="canPage" type="button" aria-label="上一段日期" :disabled="page === 0" @click="move(-1)"><el-icon><ArrowLeft /></el-icon></button>
        <button v-if="canPage" type="button" aria-label="下一段日期" :disabled="start + pageSize >= totalDays" @click="move(1)"><el-icon><ArrowRight /></el-icon></button>
      </div>
    </header>
    <div class="cal-grid">
      <button v-for="day in days" :key="day.iso" type="button" class="cal-day"
        :class="{ 'is-today': day.isToday, 'has-records': day.count > 0 }"
        :aria-label="day.label" :aria-pressed="selected === day.iso" :title="day.label"
        @click="$emit('select', selected === day.iso ? null : day.iso)">
        <small>{{ day.isToday ? '今天' : day.weekday }}</small>
        <strong>{{ day.number }}</strong>
        <i aria-hidden="true"></i>
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
const props = defineProps({
  today: { type: Date, required: true },
  windowDays: { type: Number, required: true },
  warnings: { type: Array, required: true },
  selected: { type: String, default: null }
})
const emit = defineEmits(['select'])
const page = ref(0)
const pageSize = 14
// The API includes both today and the last day of the reminder window.
const totalDays = computed(() => Math.max(1, props.windowDays + 1))
const canPage = computed(() => totalDays.value > pageSize)
const start = computed(() => page.value * pageSize)
const dueCounts = computed(() => {
  const counts = new Map()
  for (const record of props.warnings) counts.set(record.expire_date, (counts.get(record.expire_date) || 0) + 1)
  return counts
})
const days = computed(() => {
  const result = []
  const formatter = new Intl.DateTimeFormat('zh-CN', { weekday: 'short' })
  for (let i = start.value; i < Math.min(start.value + pageSize, totalDays.value); i++) {
    const d = new Date(props.today.getFullYear(), props.today.getMonth(), props.today.getDate() + i)
    const month = d.getMonth() + 1, number = d.getDate()
    const iso = [d.getFullYear(), String(month).padStart(2,'0'), String(number).padStart(2,'0')].join('-')
    const count = dueCounts.value.get(iso) || 0
    result.push({ iso, month, number, count, isToday: i === 0, weekday: formatter.format(d),
      label: month + '月' + number + '日，' + (count ? count + ' 份合同到期' : '无合同到期') })
  }
  return result
})
const rangeLabel = computed(() => {
  const first = days.value[0], last = days.value.at(-1)
  return first && last ? first.month + '月' + first.number + '日 — ' + last.month + '月' + last.number + '日' : ''
})
function move(by) {
  const next = page.value + by
  if (next < 0 || next * pageSize >= totalDays.value) return
  page.value = next
  emit('select', null)
}
</script>

<style scoped>
.expiry-calendar { min-width:0; padding:16px 18px 15px; margin-bottom:14px; border:1px solid var(--omp-stroke); border-radius:16px; background:linear-gradient(125deg,#191d20,#101316 78%); box-shadow:inset 0 1px #ffffff08; }
.cal-heading,.cal-heading h2,.cal-controls { display:flex; align-items:center; }
.cal-heading { justify-content:space-between; gap:10px; margin-bottom:13px; }
.cal-heading h2 { gap:8px; font-size:15px; font-weight:630; }
.cal-heading h2 .el-icon { color:#aed0ba; font-size:16px; }
.cal-controls { gap:4px; color:#abb4b7; }
.cal-range { margin-inline-end:4px; font-size:12px; font-variant-numeric:tabular-nums; }
.cal-legend { display:inline-flex; align-items:center; gap:5px; margin-right:9px; font-size:11px; color:#afa899; }
.cal-legend::before { content:''; width:5px; height:5px; border-radius:50%; background:#edc58a; }
.cal-controls button { color:#bec9c6; display:grid; place-items:center; width:24px; height:23px; background:#ffffff08; border:1px solid #ffffff16; border-radius:6px; cursor:pointer; }
.cal-controls button:disabled { color:#65716c; cursor:default; }
.cal-grid { display:grid; grid-template-columns:repeat(14,minmax(0,1fr)); gap:5px; }
.cal-day { min-width:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; height:60px; margin:0; padding:5px 1px; color:#dae3e0; background:#ffffff04; border:1px solid #ffffff0b; border-radius:8px; font:inherit; cursor:pointer; }
.cal-day small { color:#929fa2; font-size:10px; line-height:1.2; }
.cal-day strong { font:550 17px/1.15 "Segoe UI",sans-serif; font-variant-numeric:tabular-nums; }
.cal-day i { width:4px; height:4px; border-radius:50%; }
.cal-day.has-records i { background:#edc58a; box-shadow:0 0 5px #edc58a55; }
.cal-day.is-today { background:#293d33; border-color:#4f6d59; color:#c4f3d4; }.cal-day.is-today small { color:#b0d7be; }
.cal-day:hover { border-color:#52605a; background:#222b28; }.cal-day[aria-pressed=true] { border-color:#81ce9e; box-shadow:inset 0 -2px #81ce9e; }
.cal-day:focus-visible,.cal-controls button:focus-visible { outline:2px solid #92eab2; outline-offset:1px; }
@media(max-width:900px) { .cal-grid { grid-template-columns:repeat(7,minmax(0,1fr)); }.cal-day { height:49px; }.expiry-calendar { padding:13px; } }
@media(max-width:520px) { .cal-legend { display:none; }.cal-range { font-size:10px; }.cal-heading { gap:5px; }.cal-heading h2 { font-size:14px; }.cal-grid { gap:3px; } }
</style>
