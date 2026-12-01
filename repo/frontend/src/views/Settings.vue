<template>
  <div class="settings">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>系统设置</span>
          </template>
          <el-form :model="settingsForm" label-width="120px">
            <el-form-item label="公司名称">
              <el-input v-model="settingsForm.company_name" />
            </el-form-item>
            <el-form-item label="到期预警天数">
              <el-input-number v-model="settingsForm.warning_days" :min="1" :max="365" />
            </el-form-item>
            <el-form-item label="最大借阅天数">
              <el-input-number v-model="settingsForm.max_borrow_days" :min="1" :max="365" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSaveSettings" :loading="saveLoading">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>数据备份</span>
          </template>
          <el-button type="primary" @click="handleBackup" :loading="backupLoading">立即备份</el-button>
          <p v-if="backupPath" style="margin-top: 10px; overflow-wrap: anywhere">备份已保存至 {{ backupPath }}</p>
        </el-card>
        
        <el-card style="margin-top: 20px">
          <template #header>
            <span>系统信息</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="系统版本">{{ systemInfo.version }}</el-descriptions-item>
            <el-descriptions-item label="用户总数">{{ systemInfo.user_count }}</el-descriptions-item>
            <el-descriptions-item label="合同总数">{{ systemInfo.contract_count }}</el-descriptions-item>
            <el-descriptions-item label="合作方总数">{{ systemInfo.partner_count }}</el-descriptions-item>
            <el-descriptions-item label="分类总数">{{ systemInfo.category_count }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <span>操作日志</span>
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
  warning_days: 30,
  max_borrow_days: 30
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
