<template>
  <n-config-provider :theme="theme">
    <n-message-provider>
      <n-dialog-provider>
        <n-layout style="height: 100vh">
          <n-layout-header bordered style="height: 64px; padding: 0 24px; display: flex; align-items: center">
            <h1 style="margin: 0; font-size: 20px; font-weight: 600">Omni - 历史事件对比分析系统</h1>
            <n-space style="margin-left: auto">
              <n-button quaternary @click="$router.push('/')">时间轴</n-button>
              <n-button quaternary @click="$router.push('/comparison')">对比视图</n-button>
              <n-button quaternary @click="$router.push('/admin')">数据录入</n-button>
            </n-space>
          </n-layout-header>
          <n-layout-content style="padding: 24px">
            <router-view />
          </n-layout-content>
        </n-layout>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { ref } from 'vue'
import { darkTheme } from 'naive-ui'

const theme = ref(null) // 可以切换为 darkTheme
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}
</style>
