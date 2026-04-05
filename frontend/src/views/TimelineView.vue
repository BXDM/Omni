<template>
  <div class="timeline-container">
    <n-card>
      <template #header>
        <n-space justify="space-between" align="center">
          <h2 style="margin: 0">全局时间轴</h2>
          <n-space>
            <n-input-number
              v-model:value="timeRange.start"
              placeholder="开始时间"
              style="width: 200px"
            />
            <n-input-number
              v-model:value="timeRange.end"
              placeholder="结束时间"
              style="width: 200px"
            />
            <n-select
              v-model:value="minImportance"
              :options="importanceOptions"
              placeholder="最小重要性"
              style="width: 150px"
            />
            <n-button @click="loadEvents">刷新</n-button>
          </n-space>
        </n-space>
      </template>
      
      <div ref="timelineChart" style="width: 100%; height: 600px"></div>
      
      <n-spin :show="loading">
        <n-empty v-if="!loading && events.length === 0" description="暂无数据" />
        <n-list v-else>
          <n-list-item v-for="event in events" :key="event.id">
            <n-card hoverable @click="showEventDetail(event)">
              <n-space justify="space-between">
                <div>
                  <n-text strong>{{ event.title }}</n-text>
                  <n-text depth="3" style="margin-left: 12px">
                    {{ formatTimestamp(event.timestamp) }}
                  </n-text>
                  <n-tag v-if="event.location" size="small" style="margin-left: 12px">
                    {{ event.location }}
                  </n-tag>
                  <n-tag v-if="event.source_url" type="info" size="small" style="margin-left: 12px">
                    <a :href="event.source_url" target="_blank">来源链接</a>
                  </n-tag>
                </div>
                <n-rate :value="event.importance" :count="10" readonly size="small" />
              </n-space>
              <div v-if="event.description" style="margin-top: 8px; color: #666">
                {{ event.description }}
              </div>
            </n-card>
          </n-list-item>
        </n-list>
      </n-spin>
    </n-card>
    
    <n-drawer v-model:show="showDetail" :width="400" placement="right">
      <n-drawer-content v-if="selectedEvent" :title="selectedEvent.title">
        <n-descriptions :column="1" bordered>
          <n-descriptions-item label="时间">
            {{ formatTimestamp(selectedEvent.timestamp) }}
          </n-descriptions-item>
          <n-descriptions-item label="地点">
            {{ selectedEvent.location || '未知' }}
          </n-descriptions-item>
          <n-descriptions-item label="重要性">
            <n-rate :value="selectedEvent.importance" :count="10" readonly />
          </n-descriptions-item>
          <n-descriptions-item label="描述">
            {{ selectedEvent.description || '无' }}
          </n-descriptions-item>
          <n-descriptions-item label="来源" v-if="selectedEvent.source_url">
            <a :href="selectedEvent.source_url" target="_blank">{{ selectedEvent.source_url }}</a>
          </n-descriptions-item>
        </n-descriptions>
      </n-drawer-content>
    </n-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { eventApi } from '../api'
import * as echarts from 'echarts'

const events = ref([])
const loading = ref(false)
const showDetail = ref(false)
const selectedEvent = ref(null)
const timelineChart = ref(null)
const chartInstance = ref(null)

const timeRange = ref({
  start: null,
  end: null
})

const minImportance = ref(null)
const importanceOptions = [
  { label: '全部', value: null },
  { label: '5+', value: 5 },
  { label: '7+', value: 7 },
  { label: '9+', value: 9 }
]

const formatTimestamp = (timestamp) => {
  if (!timestamp) return '未知'
  // 时间戳计算：1970年 = 0，每年前进 31536000 秒
  const year = Math.floor(timestamp / 31536000) + 1970
  return year < 0 ? `${Math.abs(year)} BC` : `${year} AD`
}

const loadEvents = async () => {
  loading.value = true
  try {
    const params = {
      start_time: timeRange.value.start,
      end_time: timeRange.value.end,
      min_importance: minImportance.value
    }
    const response = await eventApi.getEvents(params)
    events.value = response.data
    updateChart()
  } catch (error) {
    console.error('加载事件失败:', error)
  } finally {
    loading.value = false
  }
}

const updateChart = () => {
  if (!chartInstance.value || events.value.length === 0) return
  
  const data = events.value.map(event => ({
    value: [event.timestamp, event.importance, event.title],
    name: event.title
  }))
  
  chartInstance.value.setOption({
    xAxis: {
      type: 'value',
      name: '时间'
    },
    yAxis: {
      type: 'value',
      name: '重要性'
    },
    series: [{
      type: 'scatter',
      data: data,
      symbolSize: (data) => data[1] * 3,
      label: {
        show: true,
        formatter: (params) => params.data.name
      }
    }]
  })
}

const showEventDetail = (event) => {
  selectedEvent.value = event
  showDetail.value = true
}

onMounted(async () => {
  // 初始化图表
  if (timelineChart.value) {
    chartInstance.value = echarts.init(timelineChart.value)
    window.addEventListener('resize', () => {
      chartInstance.value?.resize()
    })
  }
  
  await loadEvents()
})
</script>

<style scoped>
.timeline-container {
  width: 100%;
}
</style>
