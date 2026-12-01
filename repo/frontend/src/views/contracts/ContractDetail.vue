<template>
  <div class="contract-detail">
    <el-card v-loading="loading">
      <template #header>
        <div class="card-header">
          <el-button @click="$router.back()">
            <el-icon><ArrowLeft /></el-icon>返回
          </el-button>
          <div>
            <el-button type="primary" @click="handleEdit" v-if="hasPermission('contract:write')">编辑</el-button>
          </div>
        </div>
      </template>
      
      <el-descriptions :column="2" border>
        <el-descriptions-item label="合同编号">{{ contract.contract_no }}</el-descriptions-item>
        <el-descriptions-item label="合同名称">{{ contract.name }}</el-descriptions-item>
        <el-descriptions-item label="合同分类">{{ contract.category_name }}</el-descriptions-item>
        <el-descriptions-item label="合作方">{{ contract.partner_name }}</el-descriptions-item>
        <el-descriptions-item label="签约金额">{{ formatMoney(contract.amount) }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(contract.status)">{{ getStatusText(contract.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="签约日期">{{ contract.sign_date }}</el-descriptions-item>
        <el-descriptions-item label="到期日期">{{ contract.expire_date }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ contract.created_at }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ contract.updated_at }}</el-descriptions-item>
        <el-descriptions-item label="附件" :span="2">
          <el-button v-if="contract.attachment_path" type="primary" link :loading="downloading" @click="handleDownload">
            {{ contract.attachment_filename || '下载附件' }}
          </el-button>
          <span v-else>无附件</span>
        </el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ contract.description || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <span>操作记录</span>
      </template>
      <el-table :data="logs" style="width: 100%">
        <el-table-column prop="operation_type" label="操作类型" width="120" />
        <el-table-column prop="operation_desc" label="操作描述" />
        <el-table-column prop="operator_name" label="操作人" width="120" />
        <el-table-column prop="created_at" label="操作时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { getContract, downloadAttachment } from '@/api/contract'
import { saveDownload } from '@/api/download'
import { getContractLogs } from '@/api/statistics'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const downloading = ref(false)
const contract = ref({})
const logs = ref([])

const hasPermission = (permission) => userStore.hasPermission(permission)

const formatMoney = (value) => {
  if (!value) return '¥0'
  return '¥' + Number(value).toLocaleString()
}

const getStatusType = (status) => {
  const map = { active: 'success', expired: 'danger', terminated: 'info', archived: 'warning' }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = { active: '生效中', expired: '已到期', terminated: '已终止', archived: '已归档' }
  return map[status] || status
}

const handleEdit = () => {
  router.push(`/contracts?id=${route.params.id}`)
}

const handleDownload = async () => {
  downloading.value = true
  try {
    const blob = await downloadAttachment(contract.value.id)
    saveDownload(blob, contract.value.attachment_filename || '合同附件')
  } finally {
    downloading.value = false
  }
}

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getContract(route.params.id)
    if (res.code === 200) contract.value = res.data
  } finally {
    loading.value = false
  }
}

const fetchLogs = async () => {
  const res = await getContractLogs({ contract_id: route.params.id, page_size: 50 })
  if (res.code === 200) logs.value = res.data
}

onMounted(() => {
  fetchData()
  fetchLogs()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
