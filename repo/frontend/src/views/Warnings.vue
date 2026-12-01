<template>
  <div class="warnings">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>到期预警合同 ({{ warningDays }}天内到期)</span>
        </div>
      </template>
      
      <el-table :data="tableData" v-loading="loading" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="name" label="合同名称" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category_name" label="分类" width="100" />
        <el-table-column prop="partner_name" label="合作方" width="180" show-overflow-tooltip />
        <el-table-column prop="amount" label="签约金额" width="120">
          <template #default="{ row }">
            {{ formatMoney(row.amount) }}
          </template>
        </el-table-column>
        <el-table-column prop="expire_date" label="到期日期" width="120">
          <template #default="{ row }">
            <span :class="{ 'text-danger': isNearExpire(row.expire_date) }">{{ row.expire_date }}</span>
          </template>
        </el-table-column>
        <el-table-column label="剩余天数" width="100">
          <template #default="{ row }">
            <el-tag :type="getDaysTagType(row.expire_date)">{{ getDaysLeft(row.expire_date) }}天</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button type="primary" link @click="$router.push(`/contracts/${row.id}`)">查看</el-button>
            <el-button type="primary" link @click="handleRenew(row)" v-if="hasPermission('contract:write')">续签</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <el-dialog v-model="renewDialogVisible" title="合同续签" width="400px">
      <el-form :model="renewForm" label-width="100px">
        <el-form-item label="新到期日期">
          <el-date-picker v-model="renewForm.new_expire_date" type="date" placeholder="请选择新到期日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="renewForm.remarks" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renewDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleRenewSubmit" :loading="renewLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { getWarnings, renewContract } from '@/api/contract'

const userStore = useUserStore()
const loading = ref(false)
const tableData = ref([])
const warningDays = ref(30)

const renewDialogVisible = ref(false)
const renewLoading = ref(false)
const renewForm = reactive({ contract_id: null, new_expire_date: '', remarks: '' })

const hasPermission = (permission) => userStore.hasPermission(permission)

const formatMoney = (value) => {
  if (!value) return '¥0'
  return '¥' + Number(value).toLocaleString()
}

const getDaysLeft = (expireDate) => {
  const today = new Date()
  const todayUTC = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())
  return Math.max(0, (Date.parse(expireDate) - todayUTC) / 86400000)
}

const isNearExpire = (expireDate) => {
  return getDaysLeft(expireDate) <= 7
}

const getDaysTagType = (expireDate) => {
  const days = getDaysLeft(expireDate)
  if (days <= 7) return 'danger'
  if (days <= 15) return 'warning'
  return ''
}

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getWarnings()
    if (res.code === 200) {
      tableData.value = res.data
      warningDays.value = res.warning_days || 30
    }
  } finally {
    loading.value = false
  }
}

const handleRenew = (row) => {
  renewForm.contract_id = row.id
  renewForm.new_expire_date = ''
  renewForm.remarks = ''
  renewDialogVisible.value = true
}

const handleRenewSubmit = async () => {
  if (!renewForm.new_expire_date) {
    ElMessage.warning('请选择新到期日期')
    return
  }
  renewLoading.value = true
  try {
    await renewContract(renewForm)
    ElMessage.success('续签成功')
    renewDialogVisible.value = false
    fetchData()
  } finally {
    renewLoading.value = false
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.text-danger {
  color: #f56c6c;
  font-weight: bold;
}
</style>
