<template>
  <div v-if="contract.attachment_path" class="contract-original" :class="{ compact }">
    <span v-if="!compact" class="original-name" :title="filename"><el-icon aria-hidden="true"><Paperclip /></el-icon>{{ filename }}</span>
    <el-button type="primary" link :loading="busy" :title="'导出 ' + filename" @click="exportOriginal">
      <el-icon v-if="!busy" aria-hidden="true"><Download /></el-icon>导出原件
    </el-button>
    <small v-if="errorText" role="alert">{{ errorText }}</small>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { downloadAttachment } from '@/api/contract'
import { saveDownload } from '@/api/download'

const props = defineProps({ contract: { type: Object, required: true }, compact: Boolean })
const busy = ref(false)
const errorText = ref('')
// Older ledgers kept the filename directly in the attachment path.
const filename = computed(() => props.contract.attachment_filename || props.contract.attachment_path?.split(/[\\/]/).pop())

async function exportOriginal() {
  if (busy.value) return
  const record = props.contract
  const originalName = filename.value
  busy.value = true
  errorText.value = ''
  try {
    const { blob, name } = await downloadAttachment(record.id)
    saveDownload(blob, name || originalName)
  } catch (error) {
    errorText.value = error.response?.status === 404 ? '找不到这份原件，请检查附件是否仍在台账数据目录。' : '原件导出失败，可以重试。'
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.contract-original { display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;min-width:0; }
.original-name { display:inline-flex;align-items:baseline;gap:5px;min-width:0;color:inherit;overflow-wrap:anywhere; }
.original-name .el-icon { flex:none;align-self:center; }
.contract-original .el-button { margin:0;min-height:26px;gap:4px; }
.contract-original small { flex-basis:100%;color:var(--el-color-danger-light-3); }
.compact { display:inline-flex; }
</style>
