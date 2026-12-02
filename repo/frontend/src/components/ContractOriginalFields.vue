<template>
  <el-form-item v-for="field in visibleFields" :key="field.kind" :label="field.label"
    :for="field.accept ? 'original-' + field.kind : undefined">
    <div class="original-field" :data-kind="field.kind">
      <div v-if="field.accept" class="original-line">
        <label class="file-picker" :class="{ disabled }">
          <el-icon aria-hidden="true"><Paperclip /></el-icon>添加文件
          <input :id="'original-' + field.kind" type="file" multiple :accept="field.accept" :disabled="disabled"
            :aria-label="'添加' + field.label" :aria-describedby="'original-hint-' + field.kind" @change="pick(field, $event)" />
        </label>
        <small :id="'original-hint-' + field.kind">{{ field.format }} · 可多选</small>
      </div>
      <ol v-if="files[field.kind].length" class="original-list" :aria-label="field.label + '文件列表'">
        <li v-for="(item, index) in files[field.kind]" :key="item.key" :class="{ removed: item.removed }">
          <span class="original-index" aria-hidden="true">{{ index + 1 }}.</span>
          <div class="original-info">
            <span class="original-filename">{{ item.filename }}</span>
            <small v-if="!item.error" class="original-status" aria-live="polite">{{ status(item) }}</small>
            <span v-else class="original-error" role="alert">{{ item.error }}</span>
          </div>
          <button type="button" class="file-action" :disabled="disabled"
            :aria-label="(item.removed ? '撤销移除' : '移除') + '第' + (index + 1) + '份' + field.label + ' ' + item.filename"
            @click="removeOrRestore(field.kind, index)">{{ item.removed ? '撤销移除' : '移除' }}</button>
        </li>
      </ol>
    </div>
  </el-form-item>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive } from 'vue'
import { uploadAttachment } from '@/api/contract'

const props = defineProps({ originalFiles: Object, disabled: Boolean })
const fields = [
  { kind: 'electronic', label: '电子档', format: 'Word（.doc / .docx）', accept: '.doc,.docx' },
  { kind: 'scan', label: '扫描件', format: 'PDF（.pdf）', accept: '.pdf' },
  { kind: 'legacy', label: '历史附件' }
]
const files = reactive(Object.fromEntries(fields.map(({ kind }) => [
  kind, (props.originalFiles?.[kind] || []).map(({ path, filename }) => ({ key: path, path, filename, saved: true, removed: false }))
])))
const visibleFields = computed(() => fields.filter(field => field.accept || files[field.kind].length))
let sequence = 0
let active = true
onBeforeUnmount(() => { active = false })

function status(item) {
  if (item.removed) return '保存后移除'
  if (item.saved) return '已保存'
  if (item.uploading) return '正在上传…'
  return item.path ? '已上传，待保存' : '已选择'
}

function removeOrRestore(kind, index) {
  const item = files[kind][index]
  if (item.saved) item.removed = !item.removed
  else files[kind].splice(index, 1)
}

function pick(field, event) {
  for (const file of event.target.files) {
    const valid = field.accept.split(',').some(ext => file.name.toLowerCase().endsWith(ext))
    files[field.kind].push({
      key: ++sequence, file, filename: file.name, valid, path: '', uploading: false,
      error: valid ? '' : '格式不符合要求，请移除此项并添加 ' + field.format + ' 文件。'
    })
  }
  event.target.value = ''
}

async function uploadChanges() {
  const additions = {}
  const removals = []
  let complete = true
  for (const { kind } of fields) {
    const added = []
    for (const item of files[kind]) {
      if (!active) return null
      if (item.saved) {
        if (item.removed) removals.push(item.path)
        continue
      }
      if (!item.valid) {
        complete = false
        continue
      }
      if (!item.path) {
        item.uploading = true
        item.error = ''
        try {
          const res = await uploadAttachment(item.file, kind)
          if (res?.code !== 200 || !res.data?.path) throw new Error('未收到文件保存位置')
          item.path = res.data.path
        } catch (error) {
          const detail = error.response?.data?.detail
          item.error = (typeof detail === 'string' ? detail + '。' : '上传失败。') + '点击确定重试，或移除此文件。'
          complete = false
        } finally {
          item.uploading = false
        }
      }
      if (item.path) added.push(item.path)
    }
    if (added.length) additions[kind] = added
  }
  if (!active || !complete) return null
  const changes = {}
  if (Object.keys(additions).length) changes.original_additions = additions
  if (removals.length) changes.original_removals = removals
  return changes
}

defineExpose({ uploadChanges })
</script>

<style scoped>
.original-field { min-width:0; width:100%; }
.original-line { display:flex; align-items:center; flex-wrap:wrap; gap:8px; }
.original-line small, .original-status, .original-index { color:var(--el-text-color-secondary); font-size:12px; }
.file-picker {
  position:relative; display:inline-flex; align-items:center; gap:8px; line-height:1.2; min-height:31px; padding:0 11px;
  border:1px solid #53695f; border-radius:7px; color:#d9e9df; background:linear-gradient(145deg,#283b33,#1a2725); cursor:pointer;
}
.file-picker:hover { border-color:#82ae95; }
.file-picker:focus-within { outline:2px solid var(--ledger-focus); outline-offset:2px; }
.file-picker.disabled { opacity:.6; }
.file-picker input { position:absolute; inset:0; width:100%; height:100%; opacity:0; cursor:pointer; }
.original-list { list-style:none; padding:0; margin:4px 0 0; max-height:145px; overflow-y:auto; }
.original-list li { display:flex; align-items:baseline; gap:7px; padding:3px 1px; line-height:1.45; font-size:12px; }
.original-info { flex:1; min-width:0; overflow-wrap:anywhere; }
.original-status { margin-left:6px; }
.removed .original-filename { text-decoration:line-through; color:var(--el-text-color-secondary); }
.original-error { display:block; color:var(--el-color-danger); }
.file-action { flex:none; padding:2px; border:0; background:transparent; color:var(--el-text-color-regular); text-decoration:underline; text-underline-offset:3px; font:inherit; cursor:pointer; }
.file-action:disabled { color:var(--el-text-color-disabled); cursor:default; }
</style>
