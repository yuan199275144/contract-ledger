import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { makeInstaller } from 'element-plus/es/make-installer'
import {
  ElButton, ElCard, ElCol, ElConfigProvider, ElDatePicker,
  ElDescriptions, ElDialog, ElDropdown, ElForm, ElIcon, ElInput, ElInputNumber,
  ElLoading, ElMessage, ElMessageBox, ElPagination, ElRow, ElSelect,
  ElSwitch, ElTable, ElTag
} from 'element-plus/es/components/index'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import './styles/workspace.css'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import * as icons from './icons'

import App from './App.vue'

document.documentElement.classList.add('dark')
const app = createApp(App)

for (const [key, component] of Object.entries(icons)) {
  app.component(key, component)
}

app.use(createPinia())
// Form, table, select and dropdown install their respective child components.
const controls = makeInstaller([
  ElButton, ElCard, ElCol, ElConfigProvider, ElDatePicker, ElDescriptions,
  ElDialog, ElDropdown, ElForm, ElIcon, ElInput, ElInputNumber, ElLoading,
  ElMessage, ElMessageBox, ElPagination, ElRow, ElSelect, ElSwitch, ElTable, ElTag
])
app.use(controls, { locale: zhCn })

async function start() {
  const token = new URLSearchParams(location.hash.slice(1)).get('desktop_token')
  if (token !== null) {
    history.replaceState(history.state, '', location.pathname + location.search)
  }
  try {
    const [{ default: router }, { useUserStore }] = await Promise.all([
      import('./router'),
      import('./stores/user')
    ])
    await useUserStore().restoreSession(token)
    app.use(router)
    app.mount('#app')
  } catch {
    document.getElementById('app').textContent = token !== null || sessionStorage.getItem('desktop')
      ? '桌面会话连接失败，请关闭此窗口并重新打开合同台账。'
      : '无法连接合同台账服务，请稍后刷新重试。'
  }
}

start()
