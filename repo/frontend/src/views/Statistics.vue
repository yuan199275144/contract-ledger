<template>
  <div class="statistics">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>按分类统计</span>
              <el-button type="primary" link @click="handleExport('by_category')">导出</el-button>
            </div>
          </template>
          <el-table :data="categoryStats" style="width: 100%">
            <el-table-column prop="name" label="分类名称" />
            <el-table-column prop="count" label="合同数量" width="100" />
            <el-table-column prop="total_amount" label="总金额" width="150">
              <template #default="{ row }">{{ formatMoney(row.total_amount) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>按状态统计</span>
          </template>
          <el-table :data="statusStats" style="width: 100%">
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="count" label="合同数量" width="100" />
            <el-table-column prop="total_amount" label="总金额" width="150">
              <template #default="{ row }">{{ formatMoney(row.total_amount) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>按合作方统计（TOP 10）</span>
          </template>
          <el-table :data="partnerStats" style="width: 100%">
            <el-table-column prop="name" label="合作方名称" show-overflow-tooltip />
            <el-table-column prop="count" label="合同数量" width="100" />
            <el-table-column prop="total_amount" label="总金额" width="150">
              <template #default="{ row }">{{ formatMoney(row.total_amount) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>到期占比排行</span>
          </template>
          <el-table :data="expiryRanking" style="width: 100%">
            <el-table-column prop="name" label="分类名称" />
            <el-table-column prop="total" label="总数" width="80" />
            <el-table-column prop="expired_count" label="到期数" width="80" />
            <el-table-column prop="expired_rate" label="到期率" width="100">
              <template #default="{ row }">{{ row.expired_rate }}%</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>按月份统计</span>
          <el-date-picker v-model="selectedYear" type="year" placeholder="选择年份" value-format="YYYY" @change="fetchMonthStats" />
        </div>
      </template>
      <el-table :data="monthStats" style="width: 100%">
        <el-table-column prop="month" label="月份" width="100" />
        <el-table-column prop="count" label="合同数量" width="100" />
        <el-table-column prop="total_amount" label="总金额">
          <template #default="{ row }">{{ formatMoney(row.total_amount) }}</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getStatisticsByCategory, getStatisticsByStatus, getStatisticsByPartner, getStatisticsByMonth, getExpiryRanking, exportStatistics } from '@/api/statistics'

const categoryStats = ref([])
const statusStats = ref([])
const partnerStats = ref([])
const monthStats = ref([])
const expiryRanking = ref([])
const selectedYear = ref(new Date().getFullYear().toString())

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

const fetchCategoryStats = async () => {
  const res = await getStatisticsByCategory()
  if (res.code === 200) categoryStats.value = res.data
}

const fetchStatusStats = async () => {
  const res = await getStatisticsByStatus()
  if (res.code === 200) statusStats.value = res.data
}

const fetchPartnerStats = async () => {
  const res = await getStatisticsByPartner({ limit: 10 })
  if (res.code === 200) partnerStats.value = res.data
}

const fetchMonthStats = async () => {
  const res = await getStatisticsByMonth({ year: selectedYear.value })
  if (res.code === 200) monthStats.value = res.data
}

const fetchExpiryRanking = async () => {
  const res = await getExpiryRanking({ limit: 10 })
  if (res.code === 200) expiryRanking.value = res.data
}

const handleExport = async (reportType) => {
  const res = await exportStatistics({ report_type: reportType })
  const blob = new Blob([res], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `statistics_${new Date().toISOString().slice(0, 10)}.xlsx`
  a.click()
  window.URL.revokeObjectURL(url)
}

onMounted(() => {
  fetchCategoryStats()
  fetchStatusStats()
  fetchPartnerStats()
  fetchMonthStats()
  fetchExpiryRanking()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
