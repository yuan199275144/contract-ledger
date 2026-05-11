<template>
  <div class="logs">
    <el-card>
      <template #header>
        <span>合同流水台账</span>
      </template>
      
      <el-form :inline="true" :model="searchForm" style="margin-bottom: 20px">
        <el-form-item label="操作类型">
          <el-select v-model="searchForm.operation_type" placeholder="请选择" clearable>
            <el-option label="新增" value="新增" />
            <el-option label="修改" value="修改" />
            <el-option label="删除" value="删除" />
            <el-option label="续签" value="续签" />
            <el-option label="终止" value="终止" />
            <el-option label="归档" value="归档" />
            <el-option label="借阅审批" value="借阅审批" />
            <el-option label="归还" value="归还" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="tableData" v-loading="loading" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="contract_name" label="合同名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="operation_type" label="操作类型" width="100">
          <template #default="{ row }">
            <el-tag>{{ row.operation_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="operation_desc" label="操作描述" show-overflow-tooltip />
        <el-table-column prop="operator_name" label="操作人" width="100" />
        <el-table-column prop="created_at" label="操作时间" width="180" />
      </el-table>
      
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchData"
        @current-change="fetchData"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getContractLogs } from '@/api/statistics'

const loading = ref(false)
const tableData = ref([])

const searchForm = reactive({ operation_type: '' })
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getContractLogs({ ...searchForm, ...pagination })
    if (res.code === 200) {
      tableData.value = res.data
      pagination.total = res.total
    }
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  fetchData()
}

const handleReset = () => {
  searchForm.operation_type = ''
  handleSearch()
}

onMounted(() => {
  fetchData()
})
</script>
