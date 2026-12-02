<template>
  <section class="gallery" aria-label="合同档案浏览">
    <div v-if="active && !loading" class="gallery-directory" :class="{ 'directory-compact': mode === 'table' }">
      <div class="panel-label"><h2>合同目录</h2></div>
      <div class="view-switch" aria-label="浏览方式">
        <button type="button" :aria-pressed="mode === 'cards'" @click="mode = 'cards'"><el-icon><CopyDocument /></el-icon>卡片</button>
        <button type="button" :aria-pressed="mode === 'table'" @click="mode = 'table'"><el-icon><Grid /></el-icon>表格</button>
      </div>
      <div v-if="mode === 'cards'" ref="directory" class="gallery-rows" aria-label="按合同分类浏览">
        <section v-for="(group, index) in groups" :key="group.name" class="catalog-group">
          <button type="button" class="group-head" :aria-expanded="!collapsed.has(group.name)" @click="toggleGroup(group.name)">
            <i :style="{ backgroundColor: groupColors[index % groupColors.length] }"></i><strong>{{ group.name }}</strong><small>{{ group.records.length }}</small><el-icon><component :is="collapsed.has(group.name) ? 'ArrowRight' : 'ArrowDown'" /></el-icon>
          </button>
          <div v-show="!collapsed.has(group.name)">
            <button v-for="item in group.records" :key="item.id" type="button" class="catalog-row" :title="item.name + ' · ' + (item.contract_no || '')" :aria-pressed="active.id === item.id" @click="choose(item.id)">
              <span>{{ item.name }}</span><small>{{ item.expire_date?.slice(5) || '—' }}</small>
            </button>
          </div>
        </section>
      </div>
    </div>
    <div v-if="loading" class="gallery-plain" role="status">正在读取合同…</div>
    <div v-else-if="!active" class="gallery-plain" role="status"><el-icon aria-hidden="true"><FolderOpened /></el-icon><p>{{ filtered ? '没有符合条件的合同' : '暂无合同' }}</p></div>
    <div v-else-if="mode === 'table'" class="gallery-table"><slot name="table" /></div>
    <div v-else class="gallery-panels">
      <section class="gallery-stage-panel" aria-label="合同陈列">
        <ContractDeck :records="covers" :selected-id="active.id" @select="choose" @overview="mode = 'table'" />
      </section>
      <aside class="gallery-detail" aria-label="所选合同摘要">
        <div class="panel-label"><h2><el-icon><Tickets /></el-icon> 合同详情</h2></div>
        <p class="summary-number">{{ active.contract_no || '未填编号' }}</p>
        <div class="summary-heading"><h3>{{ active.name }}</h3><span class="status-chip" :data-status="active.status">{{ statusLabel(active.status) }}</span></div>
        <dl class="summary-facts">
          <dt>合同分类</dt><dd><el-icon><FolderOpened /></el-icon>{{ active.category_name || '未分类' }}</dd>
          <dt>合作方</dt><dd>{{ active.partner_name || '未填写' }}</dd>
          <dt>签约金额</dt><dd>{{ money(active.amount) }}</dd>
          <dt>签约日期</dt><dd><el-icon><Calendar /></el-icon>{{ active.sign_date || '未填写' }}</dd>
          <dt>到期日期</dt><dd><el-icon><Calendar /></el-icon>{{ active.expire_date || '未填写' }}</dd>
          <template v-if="daysLabel"><dt>合同期限</dt><dd class="deadline">{{ daysLabel }}</dd></template>
        </dl>
        <ContractOriginal :key="active.id" :contract="active" class="summary-original" />
        <section class="summary-notes"><h4>合同备注</h4><p>{{ active.description || '暂无备注' }}</p></section>
        <div class="summary-actions">
          <button v-if="canWrite" type="button" class="summary-edit" @click="$emit('edit', active)"><el-icon><EditPen /></el-icon>编辑</button>
          <button type="button" class="summary-open" @click="$emit('view', active.id)">查看合同详情 <el-icon><Right /></el-icon></button>
          <el-dropdown v-if="canWrite || canDelete" trigger="click" @command="command => $emit(command, active)">
            <button type="button" class="summary-more" aria-label="更多合同操作"><el-icon><MoreFilled /></el-icon></button>
            <template #dropdown><el-dropdown-menu>
              <el-dropdown-item v-if="canWrite" command="edit">编辑</el-dropdown-item>
              <el-dropdown-item v-if="canWrite" command="renew">续签</el-dropdown-item>
              <el-dropdown-item v-if="canWrite" command="terminate">终止</el-dropdown-item>
              <el-dropdown-item v-if="canWrite" command="archive">归档</el-dropdown-item>
              <el-dropdown-item v-if="canDelete" command="delete" :divided="canWrite">删除</el-dropdown-item>
            </el-dropdown-menu></template>
          </el-dropdown>
        </div>
      </aside>
      <ContractTimeline :records="rows" :selected-id="active.id" @select="choose" />
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import ContractDeck from './ContractDeck.vue'
import ContractOriginal from './ContractOriginal.vue'
import ContractTimeline from './ContractTimeline.vue'
import './contract-gallery.css'

const props = defineProps({
  rows: { type: Array, required: true }, loading: Boolean, filtered: Boolean, canWrite: Boolean, canDelete: Boolean,
  startInTable: Boolean
})
defineEmits(['view','edit','delete','renew','terminate','archive'])
const mode = ref(props.startInTable ? 'table' : 'cards')
const choice = ref(null)
const directory = ref(null)
const currencyFormat = new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY', minimumFractionDigits: 2 })
const money = value => value == null || value === '' ? '未填写' : currencyFormat.format(Number(value))
const statusLabel = s => ({active:'生效中',expired:'已到期',terminated:'已终止',archived:'已归档'})[s] || s
const groupColors = ['#3dff8a', '#6aa8ff', '#ab93ff', '#edc568', '#74d4ce']
const collapsed = ref(new Set())
const groups = computed(() => {
  const byCategory = new Map()
  for (const item of props.rows) {
    const name = item.category_name || '未分类'
    if (!byCategory.has(name)) byCategory.set(name, { name, records: [] })
    byCategory.get(name).records.push(item)
  }
  return Array.from(byCategory.values())
})
function toggleGroup(name) {
  if (collapsed.value.has(name)) collapsed.value.delete(name)
  else collapsed.value.add(name)
}
const active = computed(() => props.rows.find(r => r.id === choice.value) || props.rows[0])
const covers = computed(() => props.rows.map(r => ({
  id:r.id, title:r.name, number:r.contract_no, party:r.partner_name, category:r.category_name, status:statusLabel(r.status), amount:money(r.amount), due:r.expire_date || '', updated:r.updated_at || ''
})))
async function choose(id) {
  const record = props.rows.find(row => row.id === id)
  if (!record) return
  choice.value = id
  collapsed.value.delete(record.category_name || '未分类')
  await nextTick()
  const list = directory.value
  const row = list?.querySelector('.catalog-row[aria-pressed="true"]')
  if (!row) return
  // Keep selection visible without scrolling the whole window or stealing keyboard focus.
  const bounds = list.getBoundingClientRect()
  const selected = row.getBoundingClientRect()
  if (selected.top < bounds.top) list.scrollTop += selected.top - bounds.top
  else if (selected.bottom > bounds.bottom) list.scrollTop += selected.bottom - bounds.bottom
}
watch(() => props.rows, rows => {
  if (!rows.some(r => r.id === choice.value)) choice.value = rows[0]?.id ?? null
})
const daysLeft = computed(() => {
  const due = active.value?.expire_date
  if (!due) return null
  const now = new Date()
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  return Math.round((Date.parse(due + 'T00:00:00Z') - today) / 86400000)
})
const daysLabel = computed(() => {
  const days = daysLeft.value
  if (!['active','expired'].includes(active.value?.status) || days === null || !Number.isFinite(days)) return ''
  return days === 0 ? '今天到期' : days > 0 ? '距到期 ' + days + ' 天' : '已到期 ' + -days + ' 天'
})
</script>
