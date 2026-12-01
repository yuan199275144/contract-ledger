<template>
  <section class="gallery" aria-label="合同档案浏览">
    <div class="gallery-directory" :class="{ 'directory-compact': !active || mode === 'table' || loading }">
      <div class="panel-label"><h2>合同目录</h2><small v-if="demo" class="sample-flag">示例预览</small></div>
      <div class="view-switch" aria-label="浏览方式">
        <button type="button" :aria-pressed="mode === 'cards'" @click="mode = 'cards'"><el-icon><CopyDocument /></el-icon>卡片</button>
        <button type="button" :aria-pressed="mode === 'table'" @click="mode = 'table'"><el-icon><Grid /></el-icon>表格</button>
      </div>
      <div v-if="mode === 'cards' && !loading && active" ref="directory" class="gallery-rows" aria-label="按合同分类浏览">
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
    <div v-if="mode === 'table'" class="gallery-table"><slot name="table" /></div>
    <div v-else-if="loading" class="gallery-plain" role="status">正在读取合同…</div>
    <div v-else-if="!active" class="gallery-plain"><el-icon><FolderOpened /></el-icon><p>{{ filtered ? '没有符合条件的合同' : '还没有合同' }}</p><el-button v-if="!filtered && canWrite" type="primary" @click="$emit('add')">新增合同</el-button></div>
    <div v-else class="gallery-panels">
      <section class="gallery-stage-panel" aria-label="合同陈列">
        <ContractDeck :records="covers" :selected-id="active.id" :sample="demo" @select="choose" @overview="mode = 'table'" />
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
        <ContractOriginal v-if="!demo && active.attachment_path" :key="active.id" :contract="active" class="summary-original" />
        <section class="summary-notes"><h4>合同备注</h4><p>{{ active.description || '暂无备注' }}</p>
          <p v-if="demo" class="sample-note">当前展示示例档案。新增第一份合同后，这里会显示你的合同。</p>
        </section>
        <div class="summary-actions">
          <button v-if="!demo && canWrite" type="button" class="summary-edit" @click="$emit('edit', active)"><el-icon><EditPen /></el-icon>编辑</button>
          <button type="button" class="summary-open" @click="demo ? demoDetail = true : $emit('view', active.id)">{{ demo ? '查看示例详情' : '查看合同详情' }} <el-icon><Right /></el-icon></button>
          <el-dropdown v-if="!demo && (canWrite || canDelete)" trigger="click" @command="command => $emit(command, active)">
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
      <ContractTimeline :records="collection" :selected-id="active.id" @select="choose" />
    </div>
    <el-dialog v-model="demoDetail" title="示例合同详情" width="min(460px, 90vw)" destroy-on-close>
      <template v-if="demo && active">
        <h3 class="sample-title">{{ active.name }}</h3>
        <dl class="summary-facts sample-facts"><dt>合同编号</dt><dd>{{ active.contract_no }}</dd><dt>合同分类</dt><dd>{{ active.category_name }}</dd><dt>合作方</dt><dd>{{ active.partner_name }}</dd><dt>签约金额</dt><dd>{{ money(active.amount) }}</dd><dt>到期日期</dt><dd>{{ active.expire_date }}</dd></dl>
        <p class="sample-note">此示例仅供浏览，不计入你的台账和报表。</p>
      </template>
    </el-dialog>
  </section>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import ContractDeck from './ContractDeck.vue'
import ContractOriginal from './ContractOriginal.vue'
import ContractTimeline from './ContractTimeline.vue'
import './contract-gallery.css'

const props = defineProps({
  rows: { type: Array, required: true }, loading: Boolean, total: Number, filtered: Boolean, canWrite: Boolean, canDelete: Boolean
})
defineEmits(['view','edit','delete','renew','terminate','archive','add'])
const mode = ref('cards')
const choice = ref(null)
const directory = ref(null)
const demoDetail = ref(false)
const dateAt = offset => {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-')
}
// Sample covers are view-only and never sent to the ledger or its statistics.
const examples = [
  ['FW-2026-025','年度运维服务协议','服务协议','云川技术服务有限公司',168000,28],
  ['CG-2026-028','办公设备采购合同','采购合同','启辰办公设备有限公司',82600,96],
  ['ZL-2026-026','园区机房租赁合同','租赁合同','青屿园区运营有限公司',240000,180],
  ['BM-2026-025','项目保密协议','保密协议','远桥科技有限公司',0,18],
  ['XS-2026-026','软件产品销售合同','销售合同','明川信息有限公司',96000,72],
  ['FW-2026-032','园区网络维护协议','服务协议','青屿园区运营有限公司',48000,54],
  ['CG-2026-035','网络设备供货合同','采购合同','云川技术服务有限公司',65200,152],
  ['FW-2026-041','财务咨询服务协议','服务协议','远桥科技有限公司',36000,116],
  ['ZL-2026-047','办公场地租赁合同','租赁合同','启辰办公设备有限公司',128000,204]
].map(([contract_no,name,category_name,partner_name,amount,offset], index) => ({
  id: -index - 1, contract_no, name, category_name, partner_name, amount, status: 'active', sign_date: dateAt(offset - 365), expire_date: dateAt(offset)
}))
const currencyFormat = new Intl.NumberFormat('zh-CN', { style: 'currency', currency: 'CNY', minimumFractionDigits: 2 })
const money = value => value == null || value === '' ? '未填写' : currencyFormat.format(Number(value))
const statusLabel = s => ({active:'生效中',expired:'已到期',terminated:'已终止',archived:'已归档'})[s] || s
const demo = computed(() => mode.value === 'cards' && !props.filtered && !props.loading && !props.rows.length && props.total === 0)
const collection = computed(() => demo.value ? examples : props.rows)
const groupColors = ['#3dff8a', '#6aa8ff', '#ab93ff', '#edc568', '#74d4ce']
const collapsed = ref(new Set())
const groups = computed(() => {
  const byCategory = new Map()
  for (const item of collection.value) {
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
const active = computed(() => collection.value.find(r => r.id === choice.value) || collection.value[0])
const covers = computed(() => collection.value.map(r => ({
  id:r.id, title:r.name, number:r.contract_no, party:r.partner_name, category:r.category_name, status:statusLabel(r.status), amount:money(r.amount), due:r.expire_date || '', updated:r.updated_at || ''
})))
async function choose(id) {
  const record = collection.value.find(row => row.id === id)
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
watch(collection, rows => {
  if (!rows.some(r => r.id === choice.value)) choice.value = rows[0]?.id ?? null
})
const daysLeft = computed(() => {
  const due = active.value?.expire_date
  if (!due) return null
  const today = dateAt(0)
  return Math.round((Date.parse(due + 'T00:00:00Z') - Date.parse(today + 'T00:00:00Z')) / 86400000)
})
const daysLabel = computed(() => {
  const days = daysLeft.value
  if (!['active','expired'].includes(active.value?.status) || days === null || !Number.isFinite(days)) return ''
  return days === 0 ? '今天到期' : days > 0 ? '距到期 ' + days + ' 天' : '已到期 ' + -days + ' 天'
})
</script>
