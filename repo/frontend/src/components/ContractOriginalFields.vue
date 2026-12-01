<template>
  <el-form-item v-for="field in fields" :key="field.kind" :label="field.label" :for="'original-' + field.kind">
    <div class="original-field" :data-kind="field.kind" :aria-busy="slots[field.kind].uploading">
      <div class="original-line">
        <label class="file-picker" :class="{ disabled }">
          <el-icon aria-hidden="true"><Paperclip /></el-icon>
          {{ slots[field.kind].file || originals?.[field.kind] ? '更换文件' : '选择文件' }}
          <input :id="'original-' + field.kind" type="file" :accept="field.accept" :disabled="disabled"
            :aria-label="'选择' + field.label" :aria-describedby="'original-hint-' + field.kind" @change="pick(field, $event)" />
        </label>
        <small :id="'original-hint-' + field.kind">{{ field.format }}</small>
        <button v-if="slots[field.kind].file" type="button" class="undo-file" :disabled="disabled"
          :aria-label="'撤销' + field.label + '选择'" @click="undo(field.kind)">撤销选择</button>
      </div>
      <p v-if="slots[field.kind].file || originals?.[field.kind]" class="original-filename" aria-live="polite">
        <span>{{ status(field.kind) }}</span>{{ slots[field.kind].file?.name || originals[field.kind].filename }}
      </p>
      <p v-if="slots[field.kind].error" class="original-error" role="alert">{{ slots[field.kind].error }}</p>
    </div>
  </el-form-item>
  <el-form-item v-if="originals?.legacy" label="历史附件">
    <span class="legacy-filename"><el-icon aria-hidden="true"><Paperclip /></el-icon>{{ originals.legacy.filename }}</span>
  </el-form-item>
</template>

<script setup>
import { reactive } from 'vue'
import { uploadAttachment } from '@/api/contract'

defineProps({ originals: Object, disabled: Boolean })
const fields = [
  { kind: 'electronic', label: '电子档', format: 'Word（.doc / .docx）', accept: '.doc,.docx' },
  { kind: 'scan', label: '扫描件', format: 'PDF（.pdf）', accept: '.pdf' }
]
const slots = reactive(Object.fromEntries(fields.map(({ kind }) => [kind, { file: null, path: '', uploading: false, error: '' }])))

function status(kind) {
  const slot = slots[kind]
  if (slot.uploading) return '正在上传'
  if (slot.path) return '待保存'
  return slot.file ? '已选择' : '已保存'
}

function accepts(field, file) {
  return field.accept.split(',').some(ext => file.name.toLowerCase().endsWith(ext))
}

function undo(kind) {
  Object.assign(slots[kind], { file: null, path: '', error: '' })
}

function pick(field, event) {
  const file = event.target.files[0]
  if (!file) return
  event.target.value = ''
  const slot = slots[field.kind]
  slot.file = file
  slot.path = ''
  slot.error = accepts(field, file) ? '' : '请选择 ' + field.format + ' 文件。'
}

async function uploadChanges() {
  const changes = {}
  if (fields.some(field => slots[field.kind].file && !accepts(field, slots[field.kind].file))) return null
  for (const field of fields) {
    const slot = slots[field.kind]
    if (!slot.file) continue
    if (!slot.path) {
      slot.uploading = true
      slot.error = ''
      try {
        const res = await uploadAttachment(slot.file, field.kind)
        if (res?.code !== 200 || !res.data?.path) throw new Error('未收到附件保存位置')
        slot.path = res.data.path
      } catch (error) {
        const detail = error.response?.data?.detail
        slot.error = field.label + '上传失败。' + (typeof detail === 'string' ? detail + '。' : '') + '可重新选择文件或点击确定重试。'
        return null
      } finally {
        slot.uploading = false
      }
    }
    changes[field.kind + '_attachment_path'] = slot.path
  }
  return changes
}

defineExpose({ uploadChanges })
</script>

<style scoped>
.original-field { min-width: 0; width: 100%; }
.original-line, .file-picker, .legacy-filename { display: flex; align-items: center; gap: 8px; }
.original-line { flex-wrap: wrap; }
.original-line small { color: var(--el-text-color-secondary); font-size: 12px; }
.undo-file { padding: 2px; border: 0; background: transparent; color: var(--el-text-color-regular); font-size: 12px; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
.undo-file:disabled { color: var(--el-text-color-disabled); cursor: default; }
.file-picker {
  position: relative; display: inline-flex; line-height: 1.2; min-height: 31px; padding: 0 11px;
  border: 1px solid #53695f; border-radius: 7px; color: #d9e9df;
  background: linear-gradient(145deg,#283b33,#1a2725); cursor: pointer;
}
.file-picker:hover { border-color: #82ae95; }
.file-picker:focus-within { outline: 2px solid var(--ledger-focus); outline-offset: 2px; }
.file-picker.disabled { opacity: .6; }
.file-picker input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; }
.original-filename, .original-error { margin: 4px 0 0; line-height: 1.5; font-size: 12px; overflow-wrap: anywhere; }
.original-filename { color: var(--el-text-color-regular); }
.original-filename span { margin-right: 6px; color: var(--el-text-color-secondary); }
.original-error { color: var(--el-color-danger); }
.legacy-filename { min-width: 0; line-height: 1.5; overflow-wrap: anywhere; }
</style>
