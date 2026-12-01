<template>
  <div class="contract-detail">
    <el-card v-loading="loading" class="record-sheet">
      <template #header>
        <div class="card-header">
          <div class="record-identity">
            <span class="record-seal" aria-hidden="true"><el-icon><Document /></el-icon></span>
            <div><small>{{ contract.contract_no || '合同档案' }}</small><h1>{{ contract.name || '合同详情' }}</h1></div>
          </div>
          <div class="record-actions">
            <el-button @click="$router.back()"><el-icon><ArrowLeft /></el-icon>返回</el-button>
            <el-button v-if="hasPermission('contract:write')" type="primary" @click="handleEdit"><el-icon><EditPen /></el-icon>编辑</el-button>
          </div>
        </div>
      </template>
      
      <el-descriptions :column="2" border>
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
            <el-icon><Download /></el-icon>{{ contract.attachment_filename || '下载附件' }}
          </el-button>
          <span v-else>无附件</span>
        </el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ contract.description || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <h2 class="record-log-title"><el-icon><Clock /></el-icon>操作记录</h2>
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
  gap: 16px;
}
.record-sheet :deep(.el-card__header) { background: radial-gradient(ellipse at 2% 0%,#67dba128,transparent 64%),linear-gradient(100deg,#112a234d,#111d2330); }
.record-identity,.record-actions,.record-log-title { display:flex; align-items:center; gap:10px; }
.record-identity { min-width:0; }.record-identity>div { min-width:0; }
.record-seal { flex:none; display:grid; place-items:center; width:48px; height:52px; border-radius:12px; background:linear-gradient(135deg,#9de4c942,#164337ac); border:1px solid #8ef5c74d; box-shadow:inset 0 1px #c3ffe570,0 8px 25px #04161050; color:#b7ffdb; font-size:25px; }
.record-identity small { display:block; margin-bottom:4px; color:#a5c9bb; font:12px/1.3 Consolas,monospace; overflow-wrap:anywhere; }
.record-identity h1 { font-size:clamp(19px,2vw,28px); font-weight:600; line-height:1.35; overflow-wrap:anywhere; }
.record-actions { flex:none; gap:4px; }.record-actions .el-icon { margin-right:3px; }
.record-log-title { font-size:15px; font-weight:600; }.record-log-title .el-icon { color:#a6d9c4; }
.contract-detail :deep(.el-descriptions__content) { overflow-wrap:anywhere; }
@media(max-width:750px) { .card-header { align-items:flex-start; flex-wrap:wrap; }.record-seal { width:36px; height:42px; }.contract-detail :deep(.el-descriptions__cell) { padding:6px !important; } }
</style>
