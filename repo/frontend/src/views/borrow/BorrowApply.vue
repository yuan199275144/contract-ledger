<template>
  <div class="borrow-apply">
    <el-card>
      <template #header>
        <span>提交借阅申请</span>
      </template>
      
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" style="max-width: 600px">
        <el-form-item label="选择合同" prop="contract_id">
          <el-select v-model="form.contract_id" placeholder="请选择合同" filterable style="width: 100%">
            <el-option v-for="item in contracts" :key="item.id" :label="`${item.contract_no} - ${item.name}`" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="借阅用途" prop="purpose">
          <el-input v-model="form.purpose" type="textarea" :rows="3" placeholder="请输入借阅用途" />
        </el-form-item>
        <el-form-item label="归还期限" prop="return_date">
          <el-date-picker v-model="form.return_date" type="date" placeholder="请选择归还期限" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="loading">提交申请</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <span>我的借阅申请</span>
      </template>
      <el-table :data="myRequests" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="contract_name" label="合同名称" />
        <el-table-column prop="purpose" label="借阅用途" show-overflow-tooltip />
        <el-table-column prop="return_date" label="归还期限" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reject_reason" label="驳回原因" width="150" show-overflow-tooltip />
        <el-table-column prop="created_at" label="申请时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getContracts } from '@/api/contract'
import { createBorrowRequest, getBorrowRequests } from '@/api/borrow'

const loading = ref(false)
const formRef = ref()
const contracts = ref([])
const myRequests = ref([])

const form = reactive({
  contract_id: null,
  purpose: '',
  return_date: ''
})

const rules = {
  contract_id: [{ required: true, message: '请选择合同', trigger: 'change' }],
  purpose: [{ required: true, message: '请输入借阅用途', trigger: 'blur' }],
  return_date: [{ required: true, message: '请选择归还期限', trigger: 'change' }]
}

const getStatusType = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger', borrowed: 'primary', returned: 'info' }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = { pending: '待审批', approved: '已批准', rejected: '已驳回', borrowed: '借阅中', returned: '已归还' }
  return map[status] || status
}

const fetchContracts = async () => {
  const res = await getContracts({ status: 'active', page_size: 1000 })
  if (res.code === 200) contracts.value = res.data
}

const fetchMyRequests = async () => {
  const res = await getBorrowRequests({ page_size: 50 })
  if (res.code === 200) myRequests.value = res.data
}

const handleSubmit = async () => {
  await formRef.value.validate()
  loading.value = true
  try {
    await createBorrowRequest(form)
    ElMessage.success('申请提交成功')
    formRef.value.resetFields()
    fetchMyRequests()
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchContracts()
  fetchMyRequests()
})
</script>
