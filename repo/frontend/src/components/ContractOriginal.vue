<template>
  <div v-if="files.length || compact || emptyText" class="contract-original" :class="{ compact }">
    <div v-for="file in files" :key="file.kind" class="original-row" :data-kind="file.kind">
      <div v-if="!compact" class="original-info">
        <span class="original-type"><el-icon aria-hidden="true"><Document /></el-icon>{{ file.label }}</span>
        <span class="original-name" :title="file.filename">{{ file.filename }}</span>
      </div>
      <el-button type="primary" link :loading="pending[file.kind]" :aria-label="'导出' + file.label"
        :title="'导出 ' + file.filename" @click="exportOriginal(file)">
        <el-icon v-if="!pending[file.kind]" aria-hidden="true"><Download /></el-icon>{{ compact ? '导出' + file.label : '导出' }}
      </el-button>
      <small v-if="errors[file.kind]" role="alert">{{ errors[file.kind] }}</small>
    </div>
    <span v-if="!files.length" class="original-empty">{{ emptyText || '—' }}</span>
  </div>
</template>

<script setup>
import { computed, reactive } from 'vue'
import { downloadAttachment } from '@/api/contract'
import { saveDownload } from '@/api/download'

const props = defineProps({ contract: { type: Object, required: true }, compact: Boolean, emptyText: String })
const labels = { electronic: '电子档', scan: '扫描件', legacy: '原有附件' }
const files = computed(() => Object.entries(labels)
  .filter(([kind]) => props.contract.originals?.[kind])
  .map(([kind, label]) => ({ kind, label, filename: props.contract.originals[kind].filename })))
const pending = reactive({})
const errors = reactive({})

async function exportOriginal(file) {
  if (pending[file.kind]) return
  pending[file.kind] = true
  errors[file.kind] = ''
  try {
    const { blob, name } = await downloadAttachment(props.contract.id, file.kind)
    saveDownload(blob, name || file.filename)
  } catch (error) {
    errors[file.kind] = error.response?.status === 404 ? '找不到这份原件，请检查附件是否仍在台账数据目录。' : '原件导出失败，可以重试。'
  } finally {
    pending[file.kind] = false
  }
}
</script>

<style scoped>
.contract-original { display:grid;min-width:0;gap:6px; }
.original-row { display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:2px 8px; }
.original-row + .original-row { border-top:1px solid #a5d1c726;padding-top:6px; }
.original-info { display:grid;min-width:0;gap:3px; }
.original-type { display:inline-flex;align-items:center;gap:5px;color:#bdced1;font-size:12px;font-weight:600; }
.original-row[data-kind=electronic] .original-type { color:#a8d5ef; }
.original-row[data-kind=scan] .original-type { color:#eeae9c; }
.original-name { overflow-wrap:anywhere;line-height:1.4;font-size:12px; }
.contract-original .el-button { margin:0;min-height:27px;gap:4px;justify-self:start; }
.contract-original small { grid-column:1/-1;color:var(--el-color-danger-light-3); }
.compact { gap:0; }
.compact .original-row { display:block;border:0;padding:0; }
.compact small { display:block; }
</style>
