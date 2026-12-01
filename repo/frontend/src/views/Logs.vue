<template>
  <div class="logs">
    <ListPageHeader title="合同流水台账" :total="tableData ? pagination.total : null" unit="条记录">
      <template #filters>
        <el-form :inline="true" :model="searchForm" @submit.prevent="handleSearch">
          <el-form-item label="操作类型">
            <el-select v-model="searchForm.operation_type" placeholder="请选择" clearable>
              <el-option label="新增" value="新增" />
              <el-option label="修改" value="修改" />
              <el-option label="删除" value="删除" />
              <el-option label="续签" value="续签" />
              <el-option label="终止" value="终止" />
              <el-option label="归档" value="归档" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" native-type="submit">搜索</el-button>
            <el-button @click="handleReset">重置</el-button>
          </el-form-item>
        </el-form>
      </template>
    </ListPageHeader>
    <el-card>
      <el-table :data="tableData ?? []" v-loading="loading" style="width: 100%">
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
import ListPageHeader from '@/components/ListPageHeader.vue'

const loading = ref(false)
const tableData = ref(null)

const searchForm = reactive({ operation_type: '' })
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })

let latestRequest = 0
const fetchData = async () => {
  const request = ++latestRequest
  loading.value = true
  try {
    const res = await getContractLogs({ ...searchForm, page: pagination.page, page_size: pagination.pageSize })
    if (request === latestRequest && res.code === 200) {
      tableData.value = res.data
      pagination.total = res.total
    }
  } finally {
    if (request === latestRequest) loading.value = false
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
