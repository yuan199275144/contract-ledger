<template>
  <div class="partners">
    <ListPageHeader title="合作方管理" :total="tableData ? pagination.total : null" unit="家合作方">
      <template #actions>
        <el-button type="primary" @click="handleAdd"><el-icon><Plus /></el-icon>新增合作方</el-button>
      </template>
      <template #filters>
        <el-form :inline="true" :model="searchForm" @submit.prevent="handleSearch">
          <el-form-item label="名称">
            <el-input v-model="searchForm.name" placeholder="请输入合作方名称" clearable />
          </el-form-item>
          <el-form-item label="状态">
            <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
              <el-option label="启用" :value="1" />
              <el-option label="禁用" :value="0" />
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
        <el-table-column prop="name" label="合作方名称" min-width="180" />
        <el-table-column prop="contact_person" label="联系人" width="100" />
        <el-table-column prop="contact_phone" label="联系电话" width="130" />
        <el-table-column prop="contact_email" label="邮箱" width="180" show-overflow-tooltip />
        <el-table-column prop="industry" label="所属行业" width="100" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'">
              {{ row.status === 1 ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchData"
        @current-change="fetchData"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
    
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入合作方名称" />
        </el-form-item>
        <el-form-item label="联系人">
          <el-input v-model="form.contact_person" placeholder="请输入联系人" />
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.contact_phone" placeholder="请输入联系电话" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.contact_email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="所属行业">
          <el-input v-model="form.industry" placeholder="请输入所属行业" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" type="textarea" :rows="2" placeholder="请输入地址" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import ListPageHeader from '@/components/ListPageHeader.vue'
import { ElMessage, ElMessageBox } from 'element-plus/es/components/index'
import { getPartners, createPartner, updatePartner, deletePartner } from '@/api/category'

const loading = ref(false)
const submitLoading = ref(false)
const tableData = ref(null)
const dialogVisible = ref(false)
const dialogTitle = ref('新增合作方')
const formRef = ref()
const currentId = ref(null)

const searchForm = reactive({ name: '', status: null })
const pagination = reactive({ page: 1, pageSize: 10, total: 0 })

const form = reactive({
  name: '',
  contact_person: '',
  contact_phone: '',
  contact_email: '',
  industry: '',
  address: '',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入合作方名称', trigger: 'blur' }]
}

let latestRequest = 0
const fetchData = async () => {
  const request = ++latestRequest
  loading.value = true
  try {
    const res = await getPartners({ ...searchForm, page: pagination.page, page_size: pagination.pageSize })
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
  Object.assign(searchForm, { name: '', status: null })
  handleSearch()
}

const handleAdd = () => {
  currentId.value = null
  dialogTitle.value = '新增合作方'
  Object.assign(form, { name: '', contact_person: '', contact_phone: '', contact_email: '', industry: '', address: '', status: 1 })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  currentId.value = row.id
  dialogTitle.value = '编辑合作方'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (currentId.value) {
      await updatePartner(currentId.value, form)
      ElMessage.success('更新成功')
    } else {
      await createPartner(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm('确定要删除该合作方吗？', '提示', { type: 'warning' }).then(async () => {
    await deletePartner(row.id)
    ElMessage.success('删除成功')
    fetchData()
  })
}

onMounted(() => {
  fetchData()
})
</script>
