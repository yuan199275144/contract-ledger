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
          <el-button type="primary" @click="handleBackup" :loading="backupLoading">立即备份</el-button>
          <p v-if="backupPath" style="margin-top: 10px; overflow-wrap: anywhere">备份已保存至 {{ backupPath }}</p>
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
import { ElMessage } from 'element-plus'
import { getSystemSettings, updateSystemSetting, backupDatabase, getSystemInfo, getOperationLogs } from '@/api/system'

const saveLoading = ref(false)
const backupLoading = ref(false)
const backupPath = ref('')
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
  backupLoading.value = true
  try {
    const res = await backupDatabase()
    backupPath.value = res.data.backup_file
    ElMessage.success(res.message)
  } finally {
    backupLoading.value = false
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
@media(max-width:880px) { .settings-grid { display:flex; flex-direction:column; }.settings-grid :deep(.el-card) { align-self:stretch; } }
</style>
