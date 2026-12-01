<template>
  <div class="contract-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>合同列表</span>
          <div>
            <el-button type="primary" @click="handleAdd" v-if="hasPermission('contract:write')">
              <el-icon><Plus /></el-icon>新增合同
            </el-button>
            <el-button @click="handleExport">
              <el-icon><Download /></el-icon>导出
            </el-button>
          </div>
        </div>
      </template>
      
      <!-- 搜索表单 -->
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="合同名称">
          <el-input v-model="searchForm.name" placeholder="请输入合同名称" clearable @keyup.enter="handleSearch" />
        </el-form-item>
        <el-form-item label="合同分类">
          <el-select v-model="searchForm.category_id" placeholder="请选择分类" clearable>
            <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="合作方">
          <el-select v-model="searchForm.partner_id" placeholder="请选择合作方" clearable filterable>
            <el-option v-for="item in partners" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
            <el-option label="生效中" value="active" />
            <el-option label="已到期" value="expired" />
            <el-option label="已终止" value="terminated" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
      
      <!-- 数据表格 -->
      <el-table :data="tableData" v-loading="loading" style="width: 100%">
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
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleView(row)">查看</el-button>
            <el-button type="primary" link @click="handleEdit(row)" v-if="hasPermission('contract:write')">编辑</el-button>
            <el-dropdown @command="(cmd) => handleCommand(cmd, row)" v-if="hasPermission('contract:write')">
              <el-button type="primary" link>更多<el-icon><ArrowDown /></el-icon></el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="renew">续签</el-dropdown-item>
                  <el-dropdown-item command="terminate">终止</el-dropdown-item>
                  <el-dropdown-item command="archive">归档</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="fetchData"
        @current-change="fetchData"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
    
    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px" destroy-on-close :before-close="closeForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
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
        <el-form-item label="附件">
          <el-upload
            :auto-upload="false"
            :on-change="selectAttachment"
            :disabled="submitLoading"
            :show-file-list="false"
          >
            <el-button type="primary">上传附件</el-button>
          </el-upload>
          <div v-if="attachmentName" class="attachment-info">
            {{ attachmentName }}
          </div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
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
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { getContracts, getContract, createContract, updateContract, deleteContract, renewContract, terminateContract, archiveContract, exportContracts, uploadAttachment } from '@/api/contract'
import { saveDownload } from '@/api/download'
import { getCategories } from '@/api/category'
import { getAllPartners } from '@/api/category'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const loading = ref(false)
const submitLoading = ref(false)
const renewLoading = ref(false)
const terminateLoading = ref(false)
const tableData = ref([])
const categories = ref([])
const partners = ref([])

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const searchForm = reactive({
  name: '',
  category_id: null,
  partner_id: null,
  status: ''
})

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
  description: '',
  attachment_path: ''
})
const form = reactive(newForm())
const selectedAttachment = ref(null)
const attachmentName = ref('')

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

const selectAttachment = (file) => {
  selectedAttachment.value = file.raw
  attachmentName.value = file.name
}

const hasPermission = (permission) => userStore.hasPermission(permission)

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

const fetchData = async () => {
  loading.value = true
  try {
    const res = await getContracts({ ...searchForm, page: pagination.page, page_size: pagination.pageSize })
    if (res.code === 200) {
      tableData.value = res.data
      pagination.total = res.total
    }
  } finally {
    loading.value = false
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

const handleSearch = () => {
  pagination.page = 1
  fetchData()
}

const handleReset = () => {
  Object.assign(searchForm, { name: '', category_id: null, partner_id: null, status: '' })
  handleSearch()
}

const handleAdd = () => {
  currentId.value = null
  dialogTitle.value = '新增合同'
  Object.assign(form, newForm())
  selectedAttachment.value = null
  attachmentName.value = ''
  dialogVisible.value = true
}

const handleEdit = (row) => {
  currentId.value = row.id
  dialogTitle.value = '编辑合同'
  const defaults = newForm()
  for (const key of Object.keys(defaults)) form[key] = row[key] ?? defaults[key]
  selectedAttachment.value = null
  attachmentName.value = row.attachment_filename || ''
  dialogVisible.value = true
}

const handleView = (row) => {
  router.push(`/contracts/${row.id}`)
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (selectedAttachment.value) {
      const res = await uploadAttachment(selectedAttachment.value)
      form.attachment_path = res.data.path
      attachmentName.value = res.data.filename
      selectedAttachment.value = null
    }
    if (currentId.value) {
      await updateContract(currentId.value, form)
      ElMessage.success('更新成功')
    } else {
      await createContract(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleCommand = async (command, row) => {
  if (command === 'delete') {
    ElMessageBox.confirm('确定要删除该合同吗？', '提示', { type: 'warning' }).then(async () => {
      await deleteContract(row.id)
      ElMessage.success('删除成功')
      fetchData()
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
      fetchData()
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
    fetchData()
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
    fetchData()
  } finally {
    terminateLoading.value = false
  }
}

const handleExport = async () => {
  const blob = await exportContracts(searchForm)
  saveDownload(blob, `合同台账_${new Date().toISOString().slice(0, 10)}.xlsx`)
}

onMounted(async () => {
  fetchData()
  fetchCategories()
  fetchPartners()
  if (route.query.id && hasPermission('contract:write')) {
    const res = await getContract(route.query.id)
    handleEdit(res.data)
    router.replace({ path: '/contracts' })
  }
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-form {
  margin-bottom: 20px;
}

.attachment-info {
  margin-top: 10px;
  color: #67C23A;
  font-size: 12px;
}
</style>
