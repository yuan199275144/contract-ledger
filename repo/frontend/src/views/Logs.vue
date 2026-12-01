<template>
  <div class="logs">
    <ListPageHeader title="合同流水台账" :total="total" unit="条记录">
      <template #filters>
        <div v-if="contractId" class="history-scope">
          <span>该合同的历史流水 · 档案 ID {{ contractId }}</span>
          <router-link :to="{ name: 'Logs' }">返回全部流水</router-link>
        </div>
        <el-form inline @submit.prevent="applySearch">
          <el-form-item label="操作类型">
            <el-select v-model="draftType" placeholder="全部类型" clearable aria-label="操作类型">
              <el-option v-for="type in operationTypes" :key="type" :label="type" :value="type" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" native-type="submit">搜索</el-button>
            <el-button @click="resetType">重置</el-button>
          </el-form-item>
        </el-form>
      </template>
    </ListPageHeader>
    <el-card>
      <ContractEvents ref="events" :contract-id="contractId" :operation-type="operationType" show-links @total="total = $event" />
    </el-card>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ListPageHeader from '@/components/ListPageHeader.vue'
import ContractEvents from '@/components/ContractEvents.vue'

const operationTypes = ['新增', '修改', '续签', '终止', '归档', '删除']
const route = useRoute()
const router = useRouter()
const total = ref(null)
const events = ref(null)
const draftType = ref('')
const contractId = computed(() => {
  const id = Number(route.query.contract_id)
  return Number.isSafeInteger(id) && id > 0 ? id : null
})
const operationType = computed(() => operationTypes.includes(route.query.operation_type) ? route.query.operation_type : '')
watch([contractId, operationType], () => { draftType.value = operationType.value }, { immediate: true })

function applySearch() {
  if ((draftType.value || '') === operationType.value) {
    events.value?.refreshFromFirstPage()
    return
  }
  const query = {}
  if (contractId.value) query.contract_id = contractId.value
  if (draftType.value) query.operation_type = draftType.value
  router.push({ name: 'Logs', query })
}

function resetType() {
  draftType.value = ''
  applySearch()
}
</script>

<style scoped>
.history-scope { display:flex; flex-wrap:wrap; gap:8px 18px; align-items:center; margin-bottom:12px; }
.history-scope span { color:var(--el-text-color-secondary); }
.history-scope a { color:var(--el-color-primary); text-underline-offset:3px; }
</style>
