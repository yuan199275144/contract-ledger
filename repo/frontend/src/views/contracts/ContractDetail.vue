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
        <el-descriptions-item label="合同原件" :span="2">
          <ContractOriginal v-if="contract.id" :key="contract.id" :contract="contract" empty-text="未上传原件" />
        </el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ contract.description || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
    
    <el-card v-if="contract.id && hasPermission('statistics:view')" style="margin-top: 20px">
      <template #header>
        <h2 class="record-log-title"><el-icon><Clock /></el-icon>合同流水</h2>
      </template>
      <ContractEvents :key="contract.id" :contract-id="contract.id" :initial-page-size="50" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { getContract } from '@/api/contract'
import ContractOriginal from '@/components/ContractOriginal.vue'
import ContractEvents from '@/components/ContractEvents.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const contract = ref({})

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

watch(() => route.params.id, async id => {
  if (!id) return
  contract.value = {}
  loading.value = true
  try {
    const res = await getContract(id)
    if (id === route.params.id && res.code === 200) contract.value = res.data
  } finally {
    if (id === route.params.id) loading.value = false
  }
}, { immediate: true })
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
