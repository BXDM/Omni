<template>
  <div class="comparison-container">
    <n-card>
      <template #header>
        <n-space justify="space-between" align="center">
          <h2 style="margin: 0">多轨对比视图</h2>
          <n-space>
            <n-select
              v-model:value="selectedEntities"
              multiple
              filterable
              :options="entityOptions"
              placeholder="选择要对比的实体"
              style="width: 400px"
              @update:value="loadComparisonData"
            />
            <n-button @click="loadEntities">刷新实体列表</n-button>
          </n-space>
        </n-space>
      </template>
      
      <n-spin :show="loading">
        <div v-if="comparisonData.length === 0" style="text-align: center; padding: 40px">
          <n-empty description="请选择至少一个实体进行对比" />
        </div>
        <div v-else>
          <div
            v-for="(entityData, index) in comparisonData"
            :key="entityData.entity.id"
            class="timeline-track"
          >
            <n-card>
              <n-space justify="space-between" align="center" style="margin-bottom: 16px">
                <div>
                  <n-text strong style="font-size: 18px">{{ entityData.entity.name }}</n-text>
                  <n-tag size="small" style="margin-left: 12px">{{ entityData.entity.type }}</n-tag>
                  <n-text depth="3" style="margin-left: 12px">
                    {{ formatLifespan(entityData.entity) }}
                  </n-text>
                </div>
                <n-text depth="3">{{ entityData.events.length }} 个事件</n-text>
              </n-space>
              
              <div ref="chartRefs" :data-index="index" class="timeline-chart"></div>
              
              <n-divider />
              
              <n-list>
                <n-list-item v-for="event in entityData.events" :key="event.id">
                  <n-card hoverable size="small">
                    <n-space justify="space-between">
                      <div>
                        <n-text strong>{{ event.title }}</n-text>
                        <n-text depth="3" style="margin-left: 12px">
                          {{ formatTimestamp(event.timestamp) }}
                        </n-text>
                        <n-tag v-if="event.role" size="small" style="margin-left: 12px">
                          {{ event.role }}
                        </n-tag>
                      </div>
                      <n-rate :value="event.importance" :count="10" readonly size="small" />
                    </n-space>
                  </n-card>
                </n-list-item>
              </n-list>
            </n-card>
          </div>
        </div>
      </n-spin>
    </n-card>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { entityApi } from '../api'
import * as echarts from 'echarts'

const entities = ref([])
const selectedEntities = ref([])
const comparisonData = ref([])
const loading = ref(false)
const chartRefs = ref([])
const chartInstances = ref([])

const entityOptions = ref([])

const formatTimestamp = (timestamp) => {
  if (!timestamp) return '未知'
  // 时间戳计算：1970年 = 0，每年前进 31536000 秒
  const year = Math.floor(timestamp / 31536000) + 1970
  return year < 0 ? `${Math.abs(year)} BC` : `${year} AD`
}

const formatLifespan = (entity) => {
  const birth = entity.birth_date ? formatTimestamp(entity.birth_date) : '?'
  const death = entity.death_date ? formatTimestamp(entity.death_date) : '?'
  return `${birth} - ${death}`
}

const loadEntities = async () => {
  try {
    const response = await entityApi.getEntities()
    entities.value = response.data
    entityOptions.value = entities.value.map(e => ({
      label: `${e.name} (${e.type})`,
      value: e.id
    }))
  } catch (error) {
    console.error('加载实体失败:', error)
  }
}

const loadComparisonData = async () => {
  if (selectedEntities.value.length === 0) {
    comparisonData.value = []
    return
  }
  
  loading.value = true
  try {
    const promises = selectedEntities.value.map(async (entityId) => {
      const [entityResponse, eventsResponse] = await Promise.all([
        entityApi.getEntity(entityId),
        entityApi.getEntityEvents(entityId)
      ])
      return {
        entity: entityResponse.data,
        events: eventsResponse.data
      }
    })
    
    comparisonData.value = await Promise.all(promises)
    
    await nextTick()
    updateCharts()
  } catch (error) {
    console.error('加载对比数据失败:', error)
  } finally {
    loading.value = false
  }
}

const updateCharts = () => {
  comparisonData.value.forEach((data, index) => {
    if (!chartInstances.value[index] && chartRefs.value[index]) {
      chartInstances.value[index] = echarts.init(chartRefs.value[index])
    }
    
    const chart = chartInstances.value[index]
    if (!chart || data.events.length === 0) return
    
    const timelineData = data.events.map(event => ({
      value: [event.timestamp, event.importance],
      name: event.title
    }))
    
    chart.setOption({
      grid: { left: '10%', right: '10%', top: '10%', bottom: '10%' },
      xAxis: {
        type: 'value',
        name: '时间'
      },
      yAxis: {
        type: 'value',
        name: '重要性',
        max: 10
      },
      series: [{
        type: 'scatter',
        data: timelineData,
        symbolSize: (data) => data[1] * 4,
        label: {
          show: true,
          formatter: (params) => params.data.name.substring(0, 10)
        }
      }]
    })
  })
}

onMounted(async () => {
  await loadEntities()
})
</script>

<style scoped>
.comparison-container {
  width: 100%;
}

.timeline-track {
  margin-bottom: 24px;
}

.timeline-chart {
  width: 100%;
  height: 200px;
  margin-bottom: 16px;
}
</style>
