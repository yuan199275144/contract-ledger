<template>
  <header class="list-header">
    <div class="list-heading">
      <h1>{{ title }}</h1>
      <span class="list-count" aria-live="polite" aria-atomic="true">
        <strong>{{ total == null ? '—' : total.toLocaleString('zh-CN') }}</strong>{{ unit }}
      </span>
      <div v-if="$slots.actions" class="list-actions"><slot name="actions" /></div>
    </div>
    <div v-if="$slots.filters" class="list-filters"><slot name="filters" /></div>
  </header>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  total: { type: Number, default: null },
  unit: { type: String, required: true }
})
</script>

<style scoped>
.list-header {
  position: relative;
  margin-bottom: 12px;
  padding: 18px 20px;
  border: 1px solid transparent;
  border-radius: 15px;
  background: var(--ledger-face) padding-box, var(--ledger-edge) border-box;
  box-shadow: inset 0 1px 0 #ffffff0c;
  transition: border-color .2s, box-shadow .2s;
}
.list-header:hover, .list-header:focus-within {
  border-color: #486055;
  box-shadow: inset 0 1px 0 #ffffff19;
}
.list-heading { display: flex; align-items: center; flex-wrap: wrap; gap: 10px 14px; min-height: 34px; }
.list-heading h1 { color: var(--omp-text); font-size: clamp(20px, 2.25vw, 27px); line-height: 1.22; letter-spacing: -.025em; }
.list-count {
  display: inline-flex; align-items: baseline; gap: 5px; padding-left: 13px;
  border-left: 1px solid var(--omp-stroke-strong); color: var(--omp-muted); font-size: 12px;
}
.list-count strong { font-size: 19px; font-weight: 650; color: #9bf3b6; font-variant-numeric: tabular-nums; }
.list-actions { margin-left: auto; }
.list-filters { border-top: 1px solid var(--ledger-hairline); margin-top: 14px; padding-top: 13px; }
.list-filters :deep(.el-form) { display: flex; align-items: center; flex-wrap: wrap; gap: 9px 18px; }
.list-filters :deep(.el-form-item) { margin: 0; }
.list-filters :deep(.el-select) { width: 126px; }
.list-filters :deep(.el-input) { width: clamp(150px, 18vw, 230px); }
@media (max-width: 760px) {
  .list-header { padding: 14px; }
  .list-filters :deep(.el-form) { gap: 8px 12px; }
}
@media (prefers-reduced-motion: reduce) {
  .list-header { transition: none; }
}
</style>
