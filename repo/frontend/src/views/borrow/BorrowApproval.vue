<template>
  <div class="borrow-approval">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>借阅审批</span>
        </div>
      </template>
      
      <el-table :data="tableData" v-loading="loading" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="contract_name" label="合同名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="user_name" label="申请人" width="100" />
        <el-table-column prop="purpose" label="借阅用途" show-overflow-tooltip />
        <el-table-column prop="return_date" label="归还期限" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="申请时间" width="180" />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button type="primary" link @click="handleApprove(row, true)">同意</el-button>
              <el-button type="danger" link @click="handleApprove(row, false)">驳回</el-button>
            </template>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
      
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="fetchData"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
    
    <el-dialog v-model="rejectDialogVisible" title="驳回原因" width="400px">
      <el-input v-model="rejectReason" type="textarea" :rows="3" placeholder="请输入驳回原因" />
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmReject" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getBorrowRequests, approveBorrowRequest } from '@/api/borrow'

const loading = ref(false)
const submitLoading = ref(false)
const tableData = ref([])
const rejectDialogVisible = ref(false)
const rejectReason = ref('')
const currentRequest = ref(null)

const pagination = reactive({ page: 1, pageSize: 10, total: 0 })

const getStatusType = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger', borrowed: 'primary', returned: 'info' }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = { pending: '待审批', approved: '已批准', rejected: '已驳回', borrowed: '借阅中', returned: '已归还' }
  return map[status] || status
}

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getBorrowRequests(pagination)
    if (res.code === 200) {
      tableData.value = res.data
      pagination.total = res.total
    }
  } finally {
    loading.value = false
  }
}

const handleApprove = async (row, approved) => {
  if (approved) {
    await approveBorrowRequest({ request_id: row.id, approved: true })
    ElMessage.success('审批通过')
    fetchData()
  } else {
    currentRequest.value = row
    rejectReason.value = ''
    rejectDialogVisible.value = true
  }
}

const confirmReject = async () => {
  if (!rejectReason.value) {
    ElMessage.warning('请输入驳回原因')
    return
  }
  submitLoading.value = true
  try {
    await approveBorrowRequest({ request_id: currentRequest.value.id, approved: false, reject_reason: rejectReason.value })
    ElMessage.success('已驳回')
    rejectDialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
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
</style>
