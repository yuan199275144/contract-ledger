<template>
  <div v-if="total || compact || emptyText" class="contract-original" :class="{ compact }">
    <template v-if="compact && groups.some(group => group.files.length > 1)">
      <el-button type="primary" link @click="choosing = true">
        <el-icon aria-hidden="true"><Download /></el-icon>导出原件（{{ total }}）
      </el-button>
      <el-dialog v-model="choosing" title="导出合同原件" width="min(520px, 90vw)" append-to-body destroy-on-close>
        <ContractOriginal :contract="contract" />
      </el-dialog>
    </template>
    <template v-else-if="total">
      <section v-for="group in groups" :key="group.kind" class="original-group" :data-kind="group.kind">
        <div v-if="!compact" class="original-type">
          <el-icon aria-hidden="true"><Document /></el-icon>{{ group.label }}
          <span v-if="group.files.length > 1" class="original-count">{{ group.files.length }} 份</span>
        </div>
        <div v-for="(file, index) in group.files" :key="file.path" class="original-row" :data-kind="group.kind">
          <span v-if="!compact" class="original-name" :title="file.filename">
            <span v-if="group.files.length > 1" class="original-index">{{ index + 1 }}.</span>
            {{ file.filename }}
          </span>
          <el-button type="primary" link :loading="pending.has(file.path)"
            :aria-label="group.files.length > 1 ? '导出' + group.label + '第' + (index + 1) + '份 ' + file.filename : '导出' + group.label"
            :title="'导出 ' + file.filename" @click="exportOriginal(group.kind, file)">
            <el-icon v-if="!pending.has(file.path)" aria-hidden="true"><Download /></el-icon>{{ compact ? '导出' + group.label : '导出' }}
          </el-button>
          <small v-if="errors.has(file.path)" role="alert">{{ errors.get(file.path) }}</small>
        </div>
      </section>
    </template>
    <span v-else class="original-empty">{{ emptyText || '—' }}</span>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { downloadAttachment } from '@/api/contract'
import { saveDownload } from '@/api/download'

const props = defineProps({ contract: { type: Object, required: true }, compact: Boolean, emptyText: String })
const labels = { electronic: '电子档', scan: '扫描件', legacy: '原有附件' }
const groups = computed(() => Object.entries(labels).map(([kind, label]) => {
  const single = props.contract.originals?.[kind]
  const files = props.contract.original_files?.[kind] ?? (single ? [single] : [])
  return { kind, label, files }
}).filter(group => group.files.length))
const total = computed(() => groups.value.reduce((sum, group) => sum + group.files.length, 0))
const choosing = ref(false)
const pending = reactive(new Set())
const errors = reactive(new Map())

async function exportOriginal(kind, file) {
  if (pending.has(file.path)) return
  pending.add(file.path)
  errors.delete(file.path)
  try {
    const { blob, name } = await downloadAttachment(props.contract.id, kind, file.path)
    saveDownload(blob, name || file.filename)
  } catch (error) {
    errors.set(file.path, error.response?.status === 404 ? '找不到这份原件，请检查附件是否仍在台账数据目录。' : '原件导出失败，可以重试。')
  } finally {
    pending.delete(file.path)
  }
}
</script>

<style scoped>
.contract-original { display:grid;min-width:0;gap:6px; }
.contract-original.summary-original { max-height:clamp(180px,32vh,300px);overflow-y:auto;flex-shrink:0; }
.original-group { min-width:0; }
.original-group + .original-group { border-top:1px solid #a5d1c726;padding-top:6px; }
.original-row { display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:2px 8px; }
.original-row + .original-row { margin-top:4px; }
.original-type { display:inline-flex;align-items:center;gap:5px;color:#bdced1;font-size:12px;font-weight:600; }
.original-group[data-kind=electronic] .original-type { color:#a8d5ef; }
.original-group[data-kind=scan] .original-type { color:#eeae9c; }
.original-count,.original-index { color:var(--el-text-color-secondary);font-size:12px;font-weight:400;font-variant-numeric:tabular-nums; }
.original-name { overflow-wrap:anywhere;line-height:1.4;font-size:12px; }
.contract-original .el-button { margin:0;min-height:27px;gap:4px;justify-self:start; }
.contract-original small { grid-column:1/-1;color:var(--el-color-danger-light-3); }
.compact { gap:0; }
.compact .original-group { border:0;padding:0; }
.compact .original-row { display:block; }
.compact small { display:block; }
</style>
