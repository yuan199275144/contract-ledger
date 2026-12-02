<template>
  <div class="contract-list contract-ledger-page">
    <el-card class="contract-ledger-panel">
      <template #header>
        <div class="card-header contract-ledger-header">
          <div class="contract-ledger-heading">
            <h1 class="contract-ledger-title">合同档案</h1>
            <span v-if="listState === 'ready'" class="contract-ledger-count">公司合同台账 · 共 {{ pagination.total }} 份</span>
          </div>
          <form class="contract-search-pill" role="search" @submit.prevent="handleSearch">
            <button type="submit" aria-label="搜索合同"><el-icon><Search /></el-icon></button>
            <input ref="searchInput" v-model="searchForm.name" type="search" aria-label="合同名称" placeholder="请输入合同名称" />
            <kbd aria-hidden="true">Ctrl K</kbd>
          </form>
          <div class="contract-ledger-actions">
            <el-button class="contract-ledger-filter-toggle" aria-label="筛选" title="筛选" :aria-expanded="filtersOpen" aria-controls="contract-advanced-filters" @click="filtersOpen = !filtersOpen"><el-icon><Filter /></el-icon></el-button>
            <el-button v-if="canExport" class="contract-ledger-export" title="导出当前筛选范围内的全部合同（Excel）" @click="handleExport">
              <el-icon><Download /></el-icon>{{ filtered ? '导出筛选结果' : '导出全部' }}
            </el-button>
            <el-button class="contract-ledger-add" type="primary" @click="handleAdd" v-if="canWrite">
              <el-icon><Plus /></el-icon>新增合同
            </el-button>
          </div>
        </div>
      </template>
      <ContractOverviewStrip v-if="hasPermission('statistics:view')" ref="overviewStrip" />
      
      <!-- 搜索表单 -->
      <el-form v-if="filtersOpen" id="contract-advanced-filters" :inline="true" :model="searchForm" class="contract-ledger-filters" @submit.prevent="handleSearch">
          <el-form-item label="合同分类" class="contract-ledger-filter-category">
            <el-select v-model="searchForm.category_id" placeholder="请选择分类" clearable @change="handleSearch">
              <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="合作方" class="contract-ledger-filter-partner">
            <el-select v-model="searchForm.partner_id" placeholder="请选择合作方" clearable filterable @change="handleSearch">
              <el-option v-for="item in partners" :key="item.id" :label="item.name" :value="item.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="状态" class="contract-ledger-filter-status">
            <el-select v-model="searchForm.status" placeholder="请选择状态" clearable @change="handleSearch">
              <el-option label="生效中" value="active" />
              <el-option label="已到期" value="expired" />
              <el-option label="已终止" value="terminated" />
              <el-option label="已归档" value="archived" />
            </el-select>
          </el-form-item>
          <el-form-item class="contract-ledger-filter-reset">
            <el-button class="contract-ledger-reset" @click="handleReset">重置</el-button>
          </el-form-item>
      </el-form>
      
      <section v-if="listState === 'error'" class="contract-ledger-error" role="alert" aria-label="合同列表读取失败">
        <span>合同列表读取失败，请重试。</span>
        <el-button native-type="button" @click="fetchData">重新读取合同</el-button>
      </section>
      <ContractGallery
        v-else
        :rows="tableData"
        :loading="listState === 'loading'"
        :filtered="filtered"
        :can-write="canWrite"
        :can-delete="canDelete"
        :start-in-table="!!returningTable"
        @view="handleView"
        @edit="handleEdit"
        @delete="handleCommand('delete', $event)"
        @renew="handleCommand('renew', $event)"
        @terminate="handleCommand('terminate', $event)"
        @archive="handleCommand('archive', $event)"
      >
        <template #table>
          <div v-if="canExport" class="table-export-bar">
            <span role="status">已选 <b>{{ selectedIds.size }}</b> 份</span>
            <el-button link :disabled="!selectedIds.size" @click="clearSelection">清空选择</el-button>
            <el-button type="primary" size="small" :disabled="!selectedIds.size" :loading="exportingSelection" @click="handleSelectedExport('xlsx')">
              <el-icon><Download /></el-icon>导出所选 Excel（含原件）
            </el-button>
            <el-dropdown trigger="click" :disabled="!selectedIds.size || exportingSelection" @command="handleSelectedExport">
              <el-button size="small" :disabled="!selectedIds.size || exportingSelection">更多导出方式<el-icon><ArrowDown /></el-icon></el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="zip">分享包 ZIP（台账和原件）</el-dropdown-item>
                  <el-dropdown-item command="ledger">仅台账 Excel</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <p v-if="selectionError" class="table-export-error" role="alert">{{ selectionError }}</p>
          <el-table :data="tableData" v-loading="listState === 'loading'" row-key="id" class="contract-ledger-table" style="width: 100%">
            <el-table-column v-if="canExport" width="76" align="center">
              <template #header>
                <label class="table-check" title="全选或取消选择当前页的合同">
                  <input type="checkbox" aria-label="全选当前页" :checked="allPageSelected"
                    :indeterminate="pageSelectedCount > 0 && !allPageSelected" @change="togglePage($event.target.checked)" />本页
                </label>
              </template>
              <template #default="{ row }">
                <input class="table-row-check" type="checkbox" :aria-label="'选择合同 ' + row.contract_no"
                  :checked="selectedIds.has(row.id)" @click.stop @change="selectRow(row.id, $event.target.checked)" />
              </template>
            </el-table-column>
            <el-table-column prop="contract_no" label="合同编号" width="150" />
            <el-table-column prop="name" label="合同名称" min-width="200" show-overflow-tooltip />
            <el-table-column prop="category_name" label="分类" width="100" />
            <el-table-column prop="partner_name" label="合作方" width="180" show-overflow-tooltip />
            <el-table-column prop="amount" label="签约金额" width="120">
              <template #default="{ row }">
                {{ formatMoney(row.amount) }}
              </template>
            </el-table-column>
            <el-table-column prop="sign_date" label="签约日期" width="120" />
            <el-table-column prop="expire_date" label="到期日期" width="120" />
            <el-table-column label="合同原件" width="155">
              <template #default="{ row }">
                <ContractOriginal :key="row.id" :contract="row" compact />
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link @click="viewTableDetail(row.id)">查看</el-button>
                <el-button type="primary" link @click="handleEdit(row)" v-if="canWrite">编辑</el-button>
                <el-dropdown @command="(cmd) => handleCommand(cmd, row)" v-if="canWrite || canDelete">
                  <el-button type="primary" link>更多<el-icon><ArrowDown /></el-icon></el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item v-if="canWrite" command="renew">续签</el-dropdown-item>
                      <el-dropdown-item v-if="canWrite" command="terminate">终止</el-dropdown-item>
                      <el-dropdown-item v-if="canWrite" command="archive">归档</el-dropdown-item>
                      <el-dropdown-item v-if="canDelete" command="delete" :divided="canWrite">删除</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </template>
            </el-table-column>
          </el-table>
        </template>
      </ContractGallery>
      
      <!-- 分页 -->
      <el-pagination
        v-if="listState === 'ready' && pagination.total > 10"
        class="contract-ledger-pagination"
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="fetchData"
        @current-change="fetchData"
      />
    </el-card>
    
    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px" class="contract-entry-dialog"
      align-center destroy-on-close :before-close="closeForm">
      <el-form ref="formRef" :model="form" :rules="rules" :disabled="submitLoading" label-width="100px">
        <el-form-item label="合同编号" prop="contract_no">
          <el-input v-model="form.contract_no" placeholder="请输入合同编号" :disabled="!!currentId" />
        </el-form-item>
        <el-form-item label="合同名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入合同名称" />
        </el-form-item>
        <el-form-item label="合同分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类" style="width: 100%">
            <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="合作方">
          <el-select v-model="form.partner_id" placeholder="请选择合作方" filterable style="width: 100%">
            <el-option v-for="item in partners" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="签约金额">
          <el-input-number v-model="form.amount" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="签约日期">
          <el-date-picker v-model="form.sign_date" type="date" placeholder="请选择签约日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="到期日期">
          <el-date-picker v-model="form.expire_date" type="date" placeholder="请选择到期日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <ContractOriginalFields v-if="dialogVisible" :key="currentId ?? 'new'" ref="originalFields"
          :original-files="editingOriginals" :disabled="submitLoading" />
        <el-form-item label="备注">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <p v-if="saveError" class="contract-save-error" role="alert">{{ saveError }}</p>
        <el-button @click="dialogVisible = false" :disabled="submitLoading">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 续签对话框 -->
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
        <el-button type="primary" @click="handleRenew" :loading="renewLoading">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 终止对话框 -->
    <el-dialog v-model="terminateDialogVisible" title="合同终止" width="400px">
      <el-form :model="terminateForm" label-width="100px">
        <el-form-item label="终止日期">
          <el-date-picker v-model="terminateForm.termination_date" type="date" placeholder="请选择终止日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="终止原因">
          <el-input v-model="terminateForm.reason" type="textarea" :rows="2" placeholder="请输入终止原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="terminateDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleTerminate" :loading="terminateLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, reactive, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus/es/components/index'
import { useUserStore } from '@/stores/user'
import ContractGallery from '@/components/ContractGallery.vue'
import ContractOverviewStrip from '@/components/ContractOverviewStrip.vue'
import { getContracts, getContract, createContract, updateContract, deleteContract, renewContract, terminateContract, archiveContract, exportContracts, exportSelectedContracts, selectionFormats } from '@/api/contract'
import { saveDownload } from '@/api/download'
import ContractOriginal from '@/components/ContractOriginal.vue'
import ContractOriginalFields from '@/components/ContractOriginalFields.vue'
import { getCategories } from '@/api/category'
import { getAllPartners } from '@/api/category'
import { openTableDetail, takeReturningTable } from './tableReturn'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const overviewStrip = ref(null)
const searchInput = ref(null)
const returningTable = takeReturningTable()

const listState = ref('loading')
const submitLoading = ref(false)
const renewLoading = ref(false)
const terminateLoading = ref(false)
const tableData = ref([])
const categories = ref([])
const partners = ref([])

const pagination = reactive({
  page: returningTable?.page ?? 1,
  pageSize: returningTable?.pageSize ?? 10,
  total: 0
})

const searchForm = reactive({
  name: '',
  category_id: null,
  partner_id: null,
  status: '',
  ...returningTable?.filters
})
const filtersOpen = ref(returningTable?.filtersOpen ?? false)
const appliedFilters = ref(returningTable?.filters ?? {})
const filtered = computed(() => Object.keys(appliedFilters.value).length > 0)
const selectedIds = reactive(new Set(returningTable?.ids))
const pageSelectedCount = computed(() => tableData.value.filter(row => selectedIds.has(row.id)).length)
const allPageSelected = computed(() => tableData.value.length > 0 && pageSelectedCount.value === tableData.value.length)
const exportingSelection = ref(false)
const selectionError = ref('')

const dialogVisible = ref(false)
const dialogTitle = ref('新增合同')
const formRef = ref()
const currentId = ref(null)

const newForm = () => ({
  contract_no: '',
  name: '',
  category_id: null,
  partner_id: null,
  amount: 0,
  sign_date: '',
  expire_date: '',
  description: ''
})
const form = reactive(newForm())
const originalFields = ref(null)
const editingOriginals = ref(null)
const saveError = ref('')

const rules = {
  contract_no: [{ required: true, message: '请输入合同编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入合同名称', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择合同分类', trigger: 'change' }]
}

const renewDialogVisible = ref(false)
const renewForm = reactive({
  contract_id: null,
  new_expire_date: '',
  remarks: ''
})

const terminateDialogVisible = ref(false)
const terminateForm = reactive({
  contract_id: null,
  termination_date: '',
  reason: ''
})

const closeForm = (done) => {
  if (!submitLoading.value) done()
}

const hasPermission = (permission) => userStore.hasPermission(permission)
const canWrite = computed(() => hasPermission('contract:write'))
const canDelete = computed(() => hasPermission('contract:delete'))
const canExport = computed(() => hasPermission('statistics:view'))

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

let latestListRequest = 0
const fetchData = async () => {
  const requestId = ++latestListRequest
  listState.value = 'loading'
  try {
    const res = await getContracts({ ...appliedFilters.value, page: pagination.page, page_size: pagination.pageSize })
    if (requestId !== latestListRequest) return
    if (res?.code !== 200 || !Array.isArray(res.data) || !Number.isSafeInteger(res.total) || res.total < 0) {
      throw new Error('合同列表响应无效')
    }
    pagination.total = res.total
    const lastPage = Math.max(1, Math.ceil(res.total / pagination.pageSize))
    if (pagination.page > lastPage) {
      pagination.page = lastPage
      if (res.total > 0) return fetchData()
    }
    tableData.value = res.data
    listState.value = 'ready'
  } catch {
    if (requestId === latestListRequest) listState.value = 'error'
  }
}

const fetchCategories = async () => {
  const res = await getCategories({ status: 1 })
  if (res.code === 200) categories.value = res.data
}

const fetchPartners = async () => {
  const res = await getAllPartners()
  if (res.code === 200) partners.value = res.data
}

let searchTimer
const handleSearch = () => {
  window.clearTimeout(searchTimer)
  const values = { ...searchForm, name: searchForm.name.trim() }
  const next = Object.fromEntries(Object.entries(values).filter(([, value]) => value != null && value !== ''))
  if (Object.keys(searchForm).some(key => next[key] !== appliedFilters.value[key])) clearSelection()
  appliedFilters.value = next
  pagination.page = 1
  fetchData()
}
watch(() => searchForm.name, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(handleSearch, 180)
}, { flush: 'sync' })

function focusSearch(event) {
  if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== 'k' || event.isComposing) return
  if (Array.from(document.querySelectorAll('[aria-modal="true"]')).some(dialog => dialog.getClientRects().length)) return
  event.preventDefault()
  searchInput.value?.focus()
}

const handleReset = () => {
  Object.assign(searchForm, { name: '', category_id: null, partner_id: null, status: '' })
  handleSearch()
}

const handleAdd = () => {
  if (submitLoading.value) return
  currentId.value = null
  dialogTitle.value = '新增合同'
  Object.assign(form, newForm())
  editingOriginals.value = null
  saveError.value = ''
  dialogVisible.value = true
}

const handleEdit = (row) => {
  if (submitLoading.value) return
  currentId.value = row.id
  dialogTitle.value = '编辑合同'
  const defaults = newForm()
  for (const key of Object.keys(defaults)) form[key] = row[key] ?? defaults[key]
  editingOriginals.value = row.original_files
  saveError.value = ''
  dialogVisible.value = true
}

const handleView = (id) => {
  router.push(`/contracts/${id}`)
}

function viewTableDetail(id) {
  return openTableDetail(router, id, {
    page: pagination.page, pageSize: pagination.pageSize, filters: { ...appliedFilters.value },
    filtersOpen: filtersOpen.value, ids: [...selectedIds]
  })
}

function selectRow(id, checked) {
  selectionError.value = ''
  if (checked) selectedIds.add(id)
  else selectedIds.delete(id)
}

function togglePage(checked) {
  for (const { id } of tableData.value) selectRow(id, checked)
}

function clearSelection() {
  selectedIds.clear()
  selectionError.value = ''
}

async function handleSelectedExport(format) {
  if (exportingSelection.value || !selectedIds.size) return
  const ids = [...selectedIds]
  const spec = selectionFormats[format]
  exportingSelection.value = true
  selectionError.value = ''
  try {
    let handle
    if (window.isSecureContext && typeof window.showSaveFilePicker === 'function') {
      const now = new Date()
      const date = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(value => String(value).padStart(2, '0')).join('-')
      try {
        handle = await window.showSaveFilePicker({
          suggestedName: spec.name + '_' + date + spec.extension,
          types: [{ description: spec.description, accept: { [spec.type]: [spec.extension] } }]
        })
      } catch (error) {
        if (error.name === 'AbortError') return
        if (error.name !== 'SecurityError' && error.name !== 'NotSupportedError') throw error
      }
    }
    const { stream, filename } = await exportSelectedContracts(ids, format)
    if (handle) {
      let writable
      try {
        writable = await handle.createWritable()
      } catch (error) {
        await stream.cancel()
        throw error
      }
      await stream.pipeTo(writable)
      ElMessage.success('已保存 ' + handle.name)
    } else {
      const blob = await new Response(stream, { headers: { 'Content-Type': spec.type } }).blob()
      saveDownload(blob, filename)
    }
  } catch (error) {
    selectionError.value = error.isAxiosError || error instanceof DOMException ? '所选合同导出失败，请重试。' : error.message
  } finally {
    exportingSelection.value = false
  }
}

const refreshAfterContractChange = () => {
  fetchData()
  overviewStrip.value?.refresh()
}

const handleSubmit = async () => {
  if (submitLoading.value) return
  submitLoading.value = true
  saveError.value = ''
  try {
    const fields = originalFields.value
    const contractId = currentId.value
    if (!await formRef.value.validate().catch(() => false)) return
    if (fields !== originalFields.value || !fields) return
    const changes = await fields.uploadChanges()
    if (!changes || fields !== originalFields.value) return
    const payload = { ...form, ...changes }
    const res = contractId ? await updateContract(contractId, payload) : await createContract(payload)
    if (res?.code !== 200) throw new Error('合同未保存')
    ElMessage.success(currentId.value ? '更新成功' : '创建成功')
    dialogVisible.value = false
    refreshAfterContractChange()
  } catch (error) {
    const detail = error.response?.data?.detail
    saveError.value = '合同保存失败。' + (typeof detail === 'string' ? detail + '。' : '') + '请重试。'
  } finally {
    submitLoading.value = false
  }
}

const handleCommand = async (command, row) => {
  if (command === 'delete') {
    ElMessageBox.confirm('确定要删除该合同吗？', '提示', { type: 'warning' }).then(async () => {
      await deleteContract(row.id)
      selectRow(row.id, false)
      ElMessage.success('删除成功')
      refreshAfterContractChange()
    })
  } else if (command === 'renew') {
    renewForm.contract_id = row.id
    renewForm.new_expire_date = ''
    renewForm.remarks = ''
    renewDialogVisible.value = true
  } else if (command === 'terminate') {
    terminateForm.contract_id = row.id
    terminateForm.termination_date = ''
    terminateForm.reason = ''
    terminateDialogVisible.value = true
  } else if (command === 'archive') {
    ElMessageBox.confirm('确定要归档该合同吗？', '提示', { type: 'warning' }).then(async () => {
      await archiveContract(row.id)
      ElMessage.success('归档成功')
      refreshAfterContractChange()
    })
  }
}

const handleRenew = async () => {
  if (!renewForm.new_expire_date) {
    ElMessage.warning('请选择新到期日期')
    return
  }
  renewLoading.value = true
  try {
    await renewContract(renewForm)
    ElMessage.success('续签成功')
    renewDialogVisible.value = false
    refreshAfterContractChange()
  } finally {
    renewLoading.value = false
  }
}

const handleTerminate = async () => {
  if (!terminateForm.termination_date) {
    ElMessage.warning('请选择终止日期')
    return
  }
  terminateLoading.value = true
  try {
    await terminateContract(terminateForm)
    ElMessage.success('终止成功')
    terminateDialogVisible.value = false
    refreshAfterContractChange()
  } finally {
    terminateLoading.value = false
  }
}

const handleExport = async () => {
  const blob = await exportContracts(appliedFilters.value)
  saveDownload(blob, `合同台账_${new Date().toISOString().slice(0, 10)}.xlsx`)
}

onMounted(async () => {
  window.addEventListener('keydown', focusSearch)
  fetchData()
  fetchCategories()
  fetchPartners()
  if (route.query.id && hasPermission('contract:write')) {
    const res = await getContract(route.query.id)
    handleEdit(res.data)
    router.replace({ path: '/contracts' })
  } else if (route.query.action === 'new' && canWrite.value) {
    handleAdd()
    const query = { ...route.query }
    delete query.action
    router.replace({ path: route.path, query })
  }
})
onBeforeUnmount(() => {
  window.clearTimeout(searchTimer)
  window.removeEventListener('keydown', focusSearch)
})
</script>

<style scoped>
.contract-ledger-export .el-icon, .table-export-bar .el-icon { margin-right:4px; }
.table-export-bar { display:flex; align-items:center; flex-wrap:wrap; gap:8px 12px; padding:10px 13px; font-size:13px; }
.table-export-bar span { margin-right:auto; color:var(--el-text-color-secondary); }
.table-export-bar b { font-variant-numeric:tabular-nums; color:var(--el-text-color-primary); }
.table-export-bar .el-button { margin:0; }
.table-check { display:inline-flex; align-items:center; gap:4px; cursor:pointer; }
.table-check input, .table-row-check { width:16px; height:16px; margin:0; vertical-align:middle; accent-color:#8ce8bb; cursor:pointer; }
.table-export-error { padding:0 13px 8px; margin:0; color:var(--el-color-danger); font-size:13px; }
:global(.contract-entry-dialog) { display:flex; flex-direction:column; max-height:calc(100dvh - 24px); }
:global(.contract-entry-dialog > .el-dialog__body) { min-height:0; overflow-y:auto; }
:global(.contract-entry-dialog > .el-dialog__header), :global(.contract-entry-dialog > .el-dialog__footer) { flex:none; }
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-form {
  margin-bottom: 20px;
}

.contract-save-error {
  margin: 0 0 10px;
  text-align: left;
  color: var(--el-color-danger);
  font-size: 12px;
}

.contract-ledger-error {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 14px;
  min-height: 130px;
  color: var(--el-text-color-primary);
}
</style>
