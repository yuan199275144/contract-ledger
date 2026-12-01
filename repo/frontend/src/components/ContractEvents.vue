<template>
  <div class="contract-events">
    <div v-if="failed" class="events-error" role="alert">
      合同流水加载失败。<el-button link type="primary" @click="load">重试</el-button>
    </div>
    <el-table v-else v-loading="loading" :data="rows"
              :empty-text="loading ? '正在读取流水…' : operationType ? '没有此类型的流水' : '暂无合同流水'">
      <el-table-column label="操作时间" width="170">
        <template #default="{ row }"><time :datetime="row.created_at">{{ displayTime(row.created_at) }}</time></template>
      </el-table-column>
      <el-table-column label="操作类型" width="92">
        <template #default="{ row }"><el-tag :type="tagTypes[row.operation_type] || 'info'">{{ row.operation_type }}</el-tag></template>
      </el-table-column>
      <el-table-column label="发生时的合同" min-width="175">
        <template #default="{ row }">
          <div class="event-name">{{ row.contract_name || '名称未记录' }}</div>
          <small class="event-number">{{ row.contract_no || '编号未记录' }}</small>
        </template>
      </el-table-column>
      <el-table-column label="操作说明" min-width="185">
        <template #default="{ row }">{{ row.operation_desc || '未记录说明' }}</template>
      </el-table-column>
      <el-table-column label="操作人" min-width="85">
        <template #default="{ row }">{{ row.operator_name || '未记录' }}</template>
      </el-table-column>
      <el-table-column v-if="showLinks" label="合同档案" min-width="128">
        <template #default="{ row }">
          <router-link v-if="row.contract_exists && row.contract_id && userStore.hasPermission('contract:read')"
                       :to="{ name: 'ContractDetail', params: { id: row.contract_id } }">查看合同详情</router-link>
          <template v-else-if="!row.contract_exists">
            <span class="event-unavailable">合同已删除</span>
            <router-link v-if="row.contract_id && !contractId"
                         :to="{ name: 'Logs', query: { contract_id: row.contract_id } }">查看该合同流水</router-link>
          </template>
          <span v-else class="event-unavailable">—</span>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-if="!failed && (total > pageSize || pageSize !== initialPageSize || (showLinks && total > 0))"
                   v-model:current-page="page" v-model:page-size="pageSize" :total="total"
                   :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { getContractLogs } from '@/api/statistics'
import { useUserStore } from '@/stores/user'

const props = defineProps({
  contractId: { type: Number, default: null },
  operationType: { type: String, default: '' },
  showLinks: Boolean,
  initialPageSize: { type: Number, default: 20 }
})
const emit = defineEmits(['total'])
const userStore = useUserStore()
const tagTypes = { 新增: 'success', 修改: 'primary', 续签: 'success', 终止: 'warning', 归档: 'info', 删除: 'danger' }
const rows = ref([])
const page = ref(1)
const pageSize = ref(props.initialPageSize)
const total = ref(0)
const loading = ref(false)
const failed = ref(false)
let requestNumber = 0

function displayTime(value) {
  return value ? value.replace('T', ' ').replace(/(\d{2}:\d{2}:\d{2})\.\d+$/, '$1') : '未记录'
}

async function load() {
  const number = ++requestNumber
  failed.value = false
  loading.value = true
  rows.value = []
  emit('total', null)
  try {
    const result = await getContractLogs({
      contract_id: props.contractId || undefined, operation_type: props.operationType || undefined,
      page: page.value, page_size: pageSize.value
    })
    if (number !== requestNumber) return
    if (result.code !== 200) throw new Error('读取合同流水失败')
    rows.value = result.data
    total.value = result.total
    emit('total', result.total)
  } catch {
    if (number === requestNumber) failed.value = true
  } finally {
    if (number === requestNumber) loading.value = false
  }
}

const filters = [() => props.contractId, () => props.operationType, pageSize]
watch(filters, () => { page.value = 1 })
watch([...filters, page], load, { immediate: true })

function refreshFromFirstPage() {
  if (page.value === 1) load()
  else page.value = 1
}
defineExpose({ refreshFromFirstPage })
</script>

<style scoped>
.contract-events time, .event-number { font-variant-numeric:tabular-nums; }
.event-name { color:var(--el-text-color-primary); font-weight:550; }
.event-number, .event-unavailable { display:block; color:var(--el-text-color-secondary); }
.contract-events a { color:var(--el-color-primary); text-underline-offset:3px; }
.contract-events :deep(.el-table .cell) { overflow-wrap:anywhere; }
.contract-events :deep(.el-pagination) { margin-top:16px; justify-content:flex-end; flex-wrap:wrap; }
.events-error { padding:16px; text-align:center; color:var(--el-text-color-regular); }
</style>
