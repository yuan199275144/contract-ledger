<template>
  <div class="workspace-shell" :class="{ 'nav-folded': isCollapse, 'workspace-home': route.name === 'Contracts' }">
    <div class="workspace-ambient" aria-hidden="true"></div>
    <aside class="workspace-sidebar">
      <router-link class="workspace-brand" :to="hasPermission('contract:read') ? '/contracts' : '/dashboard'" aria-label="合同台账首页">
        <span class="workspace-mark" aria-hidden="true"><el-icon><DocumentCopy /></el-icon></span>
        <span v-if="!isCollapse">合同台账</span>
      </router-link>
      <nav id="workspace-navigation" class="workspace-nav" aria-label="主导航">
        <router-link
          v-for="item in visibleNav" :key="item.path" :to="item.path"
          class="workspace-nav-link" :class="{ active: activeMenu === item.path, 'nav-utility': item.utility }"
          :aria-current="activeMenu === item.path ? 'page' : undefined"
          :aria-label="item.label" :title="isCollapse ? item.label : undefined"
        >
          <span class="workspace-nav-icon" aria-hidden="true"><el-icon><component :is="item.icon" /></el-icon></span>
          <span v-if="!isCollapse">{{ item.label }}</span>
          <el-icon v-if="!isCollapse && activeMenu === item.path" class="workspace-active-arrow" aria-hidden="true"><ArrowRight /></el-icon>
        </router-link>
      </nav>
      <footer class="workspace-footer">
        <div v-if="userStore.user?.desktop" class="workspace-local" aria-label="本机工作区，本机模式" title="本机模式">
          <span class="workspace-avatar" aria-hidden="true"><el-icon><Monitor /></el-icon><i></i></span>
          <span v-if="!isCollapse" class="workspace-identity"><strong>本机工作区</strong><small>本机模式</small></span>
        </div>
        <el-dropdown v-else trigger="click" @command="handleCommand">
          <button type="button" class="workspace-account user-info" :aria-label="`账号菜单，${userStore.realName}`">
            <span class="workspace-avatar" aria-hidden="true"><el-icon><User /></el-icon></span>
            <span v-if="!isCollapse" class="workspace-identity"><strong>{{ userStore.realName }}</strong><small>{{ userStore.roleName }}</small></span>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">个人中心</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <button class="workspace-nav-toggle" type="button" :aria-label="isCollapse ? '展开侧栏' : '收起侧栏'"
          :title="isCollapse ? '展开侧栏' : '收起侧栏'" aria-controls="workspace-navigation" :aria-expanded="!isCollapse" @click="isCollapse = !isCollapse">
          <el-icon aria-hidden="true"><component :is="isCollapse ? 'Expand' : 'Fold'" /></el-icon>
        </button>
      </footer>
    </aside>

    <div class="workspace-body">
      <header v-if="route.name !== 'Contracts'" class="workspace-header">
        <div class="workspace-path" aria-label="当前位置">
          <el-icon aria-hidden="true"><Grid /></el-icon>
          <router-link :to="hasPermission('contract:read') ? '/contracts' : '/dashboard'">工作区</router-link>
          <i aria-hidden="true">/</i><strong>{{ pageName }}</strong>
        </div>
      </header>
      <main class="workspace-main"><router-view /></main>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus/es/components/index'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const compact = window.matchMedia('(max-width: 780px)')
const isCollapse = ref(compact.matches)
const followWidth = event => { isCollapse.value = event.matches }
onMounted(() => compact.addEventListener('change', followWidth))
onBeforeUnmount(() => compact.removeEventListener('change', followWidth))

const items = [
  { path: '/contracts', label: '合同档案', icon: 'Collection', permission: 'contract:read' },
  { path: '/dashboard', label: '工作台', icon: 'Odometer' },
  { path: '/warnings', label: '到期预警', icon: 'Bell', permission: 'contract:read' },
  { path: '/categories', label: '合同分类', icon: 'Folder', permission: 'category:manage' },
  { path: '/partners', label: '合作方', icon: 'OfficeBuilding', permission: 'partner:manage' },
  { path: '/statistics', label: '数据统计', icon: 'DataAnalysis', permission: 'statistics:view' },
  { path: '/logs', label: '流水台账', icon: 'Tickets', permission: 'statistics:view' },
  { path: '/settings', label: '系统设置', icon: 'Setting', permission: 'settings:manage', utility: true },
  { path: '/users', label: '用户管理', icon: 'User', permission: 'settings:manage', webOnly: true }
]
const hasPermission = permission => userStore.hasPermission(permission)
const visibleNav = computed(() => items.filter(item =>
  (!item.webOnly || !userStore.user?.desktop) && (!item.permission || hasPermission(item.permission))
))
const activeMenu = computed(() => route.name === 'ContractDetail' ? '/contracts' : route.path)
const pageName = computed(() => items.find(item => item.path === route.path)?.label || route.meta.title)

async function handleCommand(command) {
  if (command === 'profile') {
    await router.push('/profile')
  } else if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
      })
    } catch (action) {
      if (action === 'cancel' || action === 'close') return
      throw action
    }
    await userStore.logout()
    await router.replace('/login')
  }
}
</script>
