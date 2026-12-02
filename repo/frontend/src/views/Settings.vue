<template>
  <div class="settings">
    <header class="settings-title"><h1>系统设置</h1></header>
    <div class="settings-grid">
        <el-card>
          <template #header>
            <h2 class="settings-heading"><el-icon><Setting /></el-icon>台账设置</h2>
          </template>
          <el-form :model="settingsForm" label-width="120px">
            <el-form-item label="公司名称">
              <el-input v-model="settingsForm.company_name" />
            </el-form-item>
            <el-form-item label="到期预警天数">
              <el-input-number v-model="settingsForm.warning_days" :min="1" :max="365" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSaveSettings" :loading="saveLoading">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        <el-card>
          <template #header>
            <h2 class="settings-heading"><el-icon><Files /></el-icon>数据备份</h2>
          </template>
          <div class="backup-option">
            <div><h3>备份到本机</h3><p>保存在台账的备份目录。</p></div>
            <el-button @click="handleBackup" :loading="backupLoading">立即备份</el-button>
          </div>
          <p v-if="backupPath" class="backup-status" role="status">备份已保存至 {{ backupPath }}</p>
          <p v-if="backupError" class="backup-error" role="alert">{{ backupError }}</p>
          <div class="backup-option backup-export">
            <div><h3>导出完整备份</h3><p>包含台账数据库及所有合同原件。</p></div>
            <el-button type="primary" :loading="exporting" @click="handleExportBackup"><el-icon><Download /></el-icon>导出备份 ZIP</el-button>
          </div>
          <p v-if="exportStatus" class="backup-status" role="status">{{ exportStatus }}</p>
          <p v-if="exportError" class="backup-error" role="alert">{{ exportError }}</p>
        </el-card>
        
        <el-card class="settings-info">
          <template #header>
            <h2 class="settings-heading"><el-icon><Monitor /></el-icon>系统信息</h2>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="系统版本">{{ systemInfo.version }}</el-descriptions-item>
            <el-descriptions-item label="用户总数">{{ systemInfo.user_count }}</el-descriptions-item>
            <el-descriptions-item label="合同总数">{{ systemInfo.contract_count }}</el-descriptions-item>
            <el-descriptions-item label="合作方总数">{{ systemInfo.partner_count }}</el-descriptions-item>
            <el-descriptions-item label="分类总数">{{ systemInfo.category_count }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
    </div>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <h2 class="settings-heading"><el-icon><Clock /></el-icon>操作日志</h2>
      </template>
      <el-table :data="logs" style="width: 100%">
        <el-table-column prop="username" label="用户" width="100" />
        <el-table-column prop="module" label="模块" width="100" />
        <el-table-column prop="action" label="操作" width="100" />
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP地址" width="130" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
      
      <el-pagination
        v-model:current-page="logPagination.page"
        v-model:page-size="logPagination.pageSize"
        :total="logPagination.total"
        layout="total, prev, pager, next"
        @current-change="fetchLogs"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus/es/components/index'
import { getSystemSettings, updateSystemSetting, backupDatabase, exportBackup, getSystemInfo, getOperationLogs } from '@/api/system'
import { saveDownload } from '@/api/download'

const saveLoading = ref(false)
const backupLoading = ref(false)
const backupPath = ref('')
const backupError = ref('')
const exporting = ref(false)
const exportStatus = ref('')
const exportError = ref('')
const settingsForm = reactive({
  company_name: '',
  warning_days: 30
})
const systemInfo = ref({})
const logs = ref([])
const logPagination = reactive({ page: 1, pageSize: 10, total: 0 })

const fetchSettings = async () => {
  const res = await getSystemSettings()
  if (res.code === 200) {
    Object.keys(settingsForm).forEach(key => {
      if (res.data[key] !== undefined) {
        settingsForm[key] = key === 'company_name' ? res.data[key] : Number(res.data[key])
      }
    })
  }
}

const fetchSystemInfo = async () => {
  const res = await getSystemInfo()
  if (res.code === 200) systemInfo.value = res.data
}

const fetchLogs = async () => {
  const res = await getOperationLogs(logPagination)
  if (res.code === 200) {
    logs.value = res.data
    logPagination.total = res.total
  }
}

const handleSaveSettings = async () => {
  saveLoading.value = true
  try {
    for (const [key, value] of Object.entries(settingsForm)) {
      await updateSystemSetting({ setting_key: key, setting_value: String(value) })
    }
    ElMessage.success('保存成功')
  } finally {
    saveLoading.value = false
  }
}

const handleBackup = async () => {
  if (backupLoading.value) return
  backupLoading.value = true
  backupPath.value = ''
  backupError.value = ''
  try {
    const res = await backupDatabase()
    if (res?.code !== 200 || !res.data?.backup_file) throw new Error('未返回备份位置')
    backupPath.value = res.data.backup_file
    ElMessage.success(res.message)
  } catch {
    backupError.value = '本机备份失败，请重试。'
  } finally {
    backupLoading.value = false
  }
}

async function handleExportBackup() {
  if (exporting.value) return
  exporting.value = true
  exportStatus.value = ''
  exportError.value = ''
  try {
    let handle
    if (window.isSecureContext && typeof window.showSaveFilePicker === 'function') {
      const now = new Date()
      const date = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-')
      try {
        handle = await window.showSaveFilePicker({
          suggestedName: '合同台账备份_' + date + '.zip',
          types: [{ description: 'ZIP 备份文件', accept: { 'application/zip': ['.zip'] } }]
        })
      } catch (error) {
        if (error.name === 'AbortError') {
          exportStatus.value = '已取消导出。'
          return
        }
        if (error.name !== 'SecurityError' && error.name !== 'NotSupportedError') throw error
      }
    }
    exportStatus.value = '正在准备完整备份…'
    const { stream, filename } = await exportBackup()
    if (handle) {
      let writable
      try {
        writable = await handle.createWritable()
      } catch (error) {
        await stream.cancel()
        throw error
      }
      // pipeTo commits the chosen file on completion and aborts it on a stream error.
      await stream.pipeTo(writable)
      exportStatus.value = '已将 ' + handle.name + ' 保存到所选位置。'
    } else {
      const blob = await new Response(stream, { headers: { 'Content-Type': 'application/zip' } }).blob()
      saveDownload(blob, filename)
      exportStatus.value = '已发起下载 ' + filename + '，保存位置由下载设置决定。'
    }
  } catch (error) {
    exportStatus.value = ''
    const detail = error.response?.data?.detail
    exportError.value = typeof detail === 'string' && detail
      ? '备份 ZIP 导出失败。' + detail + ' 请重试。'
      : '备份 ZIP 导出失败，请重试。'
  } finally {
    exporting.value = false
  }
}

onMounted(() => {
  fetchSettings()
  fetchSystemInfo()
  fetchLogs()
})
</script>

<style scoped>
.settings { min-width:0; }
.settings-title { margin:2px 0 15px; }.settings-title h1 { margin:0; font-size:clamp(24px,2.3vw,33px); line-height:1.3; font-weight:640; }
.settings-grid { display:grid; grid-template-columns:minmax(0,1.28fr) minmax(0,1fr); grid-template-rows:auto auto; align-items:start; gap:12px; }
.settings-grid :deep(.el-card) { min-width:0; }
.settings-grid :deep(.el-card:first-child) { grid-column:1; grid-row:1; }
.settings-grid :deep(.el-card:nth-child(2)) { grid-column:1; grid-row:2; }
.settings-info { grid-column:2; grid-row:1 / 3; }
.settings-heading { margin:0; display:flex; gap:8px; align-items:center; font-size:15px; font-weight:620; }
.settings-heading .el-icon { color:#9de5cb; }
.backup-option { display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px 14px; }
.backup-option h3 { margin:0;font-size:14px;color:var(--el-text-color-primary);font-weight:600; }
.backup-option p, .backup-status, .backup-error { margin:4px 0 0;font-size:12px;line-height:1.6;color:var(--el-text-color-secondary);overflow-wrap:anywhere; }
.backup-export { padding-top:13px;margin-top:13px;border-top:1px solid var(--ledger-hairline); }
.backup-export .el-icon { margin-right:5px; }
.backup-status { margin-top:8px;color:var(--el-text-color-regular); }
.backup-error { margin-top:8px;color:var(--el-color-danger); }
@media(max-width:880px) { .settings-grid { display:flex; flex-direction:column; }.settings-grid :deep(.el-card) { align-self:stretch; } }
</style>
