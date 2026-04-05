<template>
  <div class="date-input-container">
    <n-space align="center">
      <!-- 年份输入 -->
      <n-input-number
        v-model:value="year"
        placeholder="年份"
        :min="-9999"
        :max="9999"
        :show-button="false"
        style="width: 120px"
        @update:value="handleYearChange"
      />
      <n-text>年</n-text>
      
      <!-- 月份选择（可选） -->
      <n-select
        v-if="showMonth"
        v-model:value="month"
        :options="monthOptions"
        placeholder="月"
        style="width: 100px"
        clearable
        @update:value="handleMonthChange"
      />
      
      <!-- 日期选择（可选） -->
      <n-select
        v-if="showDay && month"
        v-model:value="day"
        :options="dayOptions"
        placeholder="日"
        style="width: 100px"
        clearable
        @update:value="handleDayChange"
      />
      
      <!-- 日历图标按钮 -->
      <n-popover
        v-model:show="showCalendar"
        trigger="click"
        placement="bottom-start"
      >
        <template #trigger>
          <n-button
            quaternary
            circle
            size="small"
            title="打开日历选择器"
          >
            <template #icon>
              <n-icon>
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" style="width: 18px; height: 18px;">
                  <path d="M19 4h-1V2h-2v2H8V2H6v2H5c-1.11 0-1.99.9-1.99 2L3 20c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 16H5V9h14v11zM5 7V6h14v1H5z"/>
                </svg>
              </n-icon>
            </template>
          </n-button>
        </template>
        <n-date-picker
          v-model:value="calendarValue"
          type="date"
          :is-date-disabled="isDateDisabled"
          @update:value="handleCalendarChange"
        />
      </n-popover>
    </n-space>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  modelValue: {
    type: Number,
    default: null
  },
  showMonth: {
    type: Boolean,
    default: true
  },
  showDay: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue'])

// 年份
const year = ref(null)
// 月份 (1-12)
const month = ref(null)
// 日期 (1-31)
const day = ref(null)
// 日历选择器的值（Unix 时间戳，毫秒）
const calendarValue = ref(null)
// 控制日历选择器显示
const showCalendar = ref(false)

// 月份选项
const monthOptions = Array.from({ length: 12 }, (_, i) => ({
  label: `${i + 1}月`,
  value: i + 1
}))

// 日期选项（根据月份和年份计算）
const dayOptions = computed(() => {
  if (!month.value || !year.value) return []
  
  const daysInMonth = new Date(year.value, month.value, 0).getDate()
  return Array.from({ length: daysInMonth }, (_, i) => ({
    label: `${i + 1}日`,
    value: i + 1
  }))
})

// 将时间戳转换为年月日
function timestampToDate(timestamp) {
  if (!timestamp && timestamp !== 0) {
    year.value = null
    month.value = null
    day.value = null
    calendarValue.value = null
    return
  }
  
  // 时间戳是秒，需要转换为年月日
  // 假设时间戳是相对于 1970-01-01 的秒数
  const secondsPerYear = 365.25 * 24 * 3600
  const yearsSince1970 = timestamp / secondsPerYear
  const actualYear = Math.round(1970 + yearsSince1970)
  
  year.value = actualYear
  
  // 尝试从时间戳中提取月份和日期
  // 如果时间戳在 Unix 时间戳范围内，可以直接转换
  try {
    if (timestamp > -2208988800 && timestamp < 4102444800) {
      const date = new Date(timestamp * 1000) // 转换为毫秒
      year.value = date.getFullYear()
      month.value = date.getMonth() + 1
      day.value = date.getDate()
      calendarValue.value = timestamp * 1000
    } else {
      // 对于历史日期，只设置年份
      month.value = null
      day.value = null
      calendarValue.value = null
    }
  } catch (e) {
    // 如果转换失败，只设置年份
    month.value = null
    day.value = null
    calendarValue.value = null
  }
}

// 将年月日转换为时间戳
function dateToTimestamp() {
  if (!year.value) {
    emit('update:modelValue', null)
    return
  }
  
  let timestamp = null
  
  // 如果年月日都齐全，使用 Date 对象计算精确时间戳
  if (year.value && month.value && day.value) {
    try {
      const date = new Date(year.value, month.value - 1, day.value)
      timestamp = Math.floor(date.getTime() / 1000) // 转换为秒
    } catch (e) {
      // 如果日期无效，回退到年份计算
      const secondsPerYear = 365.25 * 24 * 3600
      timestamp = Math.round((year.value - 1970) * secondsPerYear)
    }
  } else if (year.value && month.value) {
    // 只有年月，使用月份中间值
    try {
      const date = new Date(year.value, month.value - 1, 15) // 使用月中
      timestamp = Math.floor(date.getTime() / 1000)
    } catch (e) {
      const secondsPerYear = 365.25 * 24 * 3600
      timestamp = Math.round((year.value - 1970) * secondsPerYear)
    }
  } else {
    // 只有年份，使用年份中间值
    const secondsPerYear = 365.25 * 24 * 3600
    timestamp = Math.round((year.value - 1970) * secondsPerYear)
  }
  
  emit('update:modelValue', timestamp)
}

function handleYearChange() {
  dateToTimestamp()
}

function handleMonthChange() {
  dateToTimestamp()
}

function handleDayChange() {
  dateToTimestamp()
}

function handleCalendarChange(value) {
  if (!value) {
    year.value = null
    month.value = null
    day.value = null
    emit('update:modelValue', null)
    showCalendar.value = false
    return
  }
  
  // 日历返回的是毫秒时间戳
  const date = new Date(value)
  year.value = date.getFullYear()
  month.value = date.getMonth() + 1
  day.value = date.getDate()
  
  // 转换为秒时间戳
  const timestamp = Math.floor(value / 1000)
  emit('update:modelValue', timestamp)
  // 选择日期后自动关闭弹窗
  setTimeout(() => {
    showCalendar.value = false
  }, 100)
}

// 禁用未来日期（如果需要的话，可以根据需求调整）
function isDateDisabled(timestamp) {
  // 可以根据需求添加日期禁用逻辑
  return false
}

// 监听外部值变化
watch(() => props.modelValue, (newValue) => {
  if (newValue !== null && newValue !== undefined) {
    timestampToDate(newValue)
  }
}, { immediate: true })
</script>

<style scoped>
.date-input-container {
  width: 100%;
}
</style>
