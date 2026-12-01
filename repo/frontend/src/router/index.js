import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '工作台', icon: 'HomeFilled' }
      },
      {
        path: 'contracts',
        name: 'Contracts',
        component: () => import('@/views/contracts/ContractList.vue'),
        meta: { title: '合同管理', icon: 'Document', permission: 'contract:read' }
      },
      {
        path: 'contracts/:id',
        name: 'ContractDetail',
        component: () => import('@/views/contracts/ContractDetail.vue'),
        meta: { title: '合同详情', hidden: true }
      },
      {
        path: 'categories',
        name: 'Categories',
        component: () => import('@/views/Categories.vue'),
        meta: { title: '合同分类', icon: 'Folder', permission: 'category:manage' }
      },
      {
        path: 'partners',
        name: 'Partners',
        component: () => import('@/views/Partners.vue'),
        meta: { title: '合作方管理', icon: 'OfficeBuilding', permission: 'partner:manage' }
      },
      {
        path: 'borrow/apply',
        name: 'BorrowApply',
        component: () => import('@/views/borrow/BorrowApply.vue'),
        meta: { title: '借阅申请', icon: 'Reading' }
      },
      {
        path: 'borrow/approval',
        name: 'BorrowApproval',
        component: () => import('@/views/borrow/BorrowApproval.vue'),
        meta: { title: '借阅审批', icon: 'Stamp', permission: 'borrow:approve' }
      },
      {
        path: 'borrow/records',
        name: 'BorrowRecords',
        component: () => import('@/views/borrow/BorrowRecords.vue'),
        meta: { title: '借阅记录', icon: 'List' }
      },
      {
        path: 'warnings',
        name: 'Warnings',
        component: () => import('@/views/Warnings.vue'),
        meta: { title: '到期预警', icon: 'Bell', permission: 'contract:read' }
      },
      {
        path: 'logs',
        name: 'Logs',
        component: () => import('@/views/Logs.vue'),
        meta: { title: '流水台账', icon: 'Tickets', permission: 'statistics:view' }
      },
      {
        path: 'statistics',
        name: 'Statistics',
        component: () => import('@/views/Statistics.vue'),
        meta: { title: '数据统计', icon: 'DataAnalysis', permission: 'statistics:view' }
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/views/Users.vue'),
        meta: { title: '用户管理', icon: 'User', permission: 'settings:manage' }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/Settings.vue'),
        meta: { title: '系统设置', icon: 'Setting', permission: 'settings:manage' }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人中心', hidden: true }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  
  // 设置页面标题
  document.title = to.meta.title ? `${to.meta.title} - 企业合同档案管理系统` : '企业合同档案管理系统'
  
  if (to.path === '/login') {
    if (userStore.isLoggedIn) {
      next('/dashboard')
    } else {
      next()
    }
  } else {
    if (!userStore.isLoggedIn) {
      next('/login')
    } else {
      // 检查权限
      const permission = to.meta.permission
      if (userStore.user?.desktop && ['Users', 'Profile'].includes(to.name)) {
        next('/dashboard')
      } else if (permission && !userStore.hasPermission(permission)) {
        next('/dashboard')
      } else {
        next()
      }
    }
  }
})

export default router
