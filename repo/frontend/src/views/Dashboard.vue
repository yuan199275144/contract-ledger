<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #409EFF">
            <el-icon size="28"><Document /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.total_contracts }}</div>
            <div class="stat-label">合同总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #67C23A">
            <el-icon size="28"><CircleCheck /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.active_contracts }}</div>
            <div class="stat-label">生效合同</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #E6A23C">
            <el-icon size="28"><Warning /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.warning_contracts }}</div>
            <div class="stat-label">即将到期</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #F56C6C">
            <el-icon size="28"><CircleClose /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.expired_contracts }}</div>
            <div class="stat-label">已到期</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #909399">
            <el-icon size="28"><Money /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ formatMoney(overview.total_amount) }}</div>
            <div class="stat-label">合同总金额</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #9b59b6">
            <el-icon size="28"><Plus /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.month_new_contracts }}</div>
            <div class="stat-label">本月新增</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #3498db">
            <el-icon size="28"><Clock /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.pending_borrows }}</div>
            <div class="stat-label">待审批借阅</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon" style="background: #1abc9c">
            <el-icon size="28"><Reading /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ overview.borrowing_count }}</div>
            <div class="stat-label">借阅中</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>按分类统计</span>
            </div>
          </template>
          <el-table :data="categoryStats" style="width: 100%">
            <el-table-column prop="name" label="分类名称" />
            <el-table-column prop="count" label="合同数量" width="100" />
            <el-table-column prop="total_amount" label="总金额" width="150">
              <template #default="{ row }">
                {{ formatMoney(row.total_amount) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>按状态统计</span>
            </div>
          </template>
          <el-table :data="statusStats" style="width: 100%">
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="count" label="合同数量" width="100" />
            <el-table-column prop="total_amount" label="总金额" width="150">
              <template #default="{ row }">
                {{ formatMoney(row.total_amount) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px" v-if="warnings.length > 0">
      <template #header>
        <div class="card-header">
          <span>即将到期合同 ({{ warnings.length }})</span>
          <el-button type="primary" link @click="$router.push('/warnings')">查看全部</el-button>
        </div>
      </template>
      <el-table :data="warnings.slice(0, 5)" style="width: 100%">
        <el-table-column prop="contract_no" label="合同编号" width="150" />
        <el-table-column prop="name" label="合同名称" />
        <el-table-column prop="partner_name" label="合作方" width="180" />
        <el-table-column prop="expire_date" label="到期日期" width="120" />
        <el-table-column prop="category_name" label="分类" width="100" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getStatisticsOverview, getStatisticsByCategory, getStatisticsByStatus } from '@/api/statistics'
import { getWarnings } from '@/api/contract'

const overview = ref({})
const categoryStats = ref([])
const statusStats = ref([])
const warnings = ref([])

const formatMoney = (value) => {
  if (!value) return '¥0'
  return '¥' + Number(value).toLocaleString()
}

const getStatusType = (status) => {
  const map = {
    active: 'success',
    expired: 'danger',
    terminated: 'info',
    archived: 'warning',
    pending: ''
  }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = {
    active: '生效中',
    expired: '已到期',
    terminated: '已终止',
    archived: '已归档',
    pending: '待审核'
  }
  return map[status] || status
}

const fetchData = async () => {
  try {
    const [overviewRes, categoryRes, statusRes, warningsRes] = await Promise.all([
      getStatisticsOverview(),
      getStatisticsByCategory(),
      getStatisticsByStatus(),
      getWarnings()
    ])
    
    if (overviewRes.code === 200) overview.value = overviewRes.data
    if (categoryRes.code === 200) categoryStats.value = categoryRes.data
    if (statusRes.code === 200) statusStats.value = statusRes.data
    if (warningsRes.code === 200) warnings.value = warningsRes.data
  } catch (e) {
    console.error(e)
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.stat-card {
  display: flex;
  align-items: center;
}

.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  width: 100%;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.stat-info {
  flex: 1;
  margin-left: 15px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #333;
}

.stat-label {
  font-size: 14px;
  color: #999;
  margin-top: 5px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
