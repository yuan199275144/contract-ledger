<template>
  <div class="borrow-records">
    <el-card>
      <template #header>
        <span>借阅记录</span>
      </template>
      
      <el-table :data="tableData" v-loading="loading" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="contract_name" label="合同名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="user_name" label="借阅人" width="100" />
        <el-table-column prop="borrow_date" label="借阅时间" width="180" />
        <el-table-column prop="return_date" label="应还时间" width="180" />
        <el-table-column prop="actual_return_date" label="实际归还" width="180" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'borrowed' ? 'primary' : 'success'">
              {{ row.status === 'borrowed' ? '借阅中' : '已归还' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button v-if="row.status === 'borrowed'" type="primary" link @click="handleReturn(row)">归还</el-button>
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { getBorrowRecords, returnContract } from '@/api/borrow'

const userStore = useUserStore()
const loading = ref(false)
const tableData = ref([])

const pagination = reactive({ page: 1, pageSize: 10, total: 0 })

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getBorrowRecords(pagination)
    if (res.code === 200) {
      tableData.value = res.data
      pagination.total = res.total
    }
  } finally {
    loading.value = false
  }
}

const handleReturn = async (row) => {
  await returnContract(row.id)
  ElMessage.success('归还成功')
  fetchData()
}

onMounted(() => {
  fetchData()
})
</script>
