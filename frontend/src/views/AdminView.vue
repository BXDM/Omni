<template>
  <div class="admin-container">
    <n-card>
      <template #header>
        <h2 style="margin: 0">数据录入</h2>
      </template>
      
      <n-tabs v-model:value="activeTab" type="line">
        <n-tab-pane name="entity" tab="实体管理">
          <n-space vertical>
            <n-card title="实体列表" size="small">
              <n-data-table
                :columns="entityColumns"
                :data="entitiesList"
                :loading="loadingEntities"
                :pagination="false"
                size="small"
              />
            </n-card>
            <n-card title="创建/编辑实体" size="small">
          <n-form ref="entityFormRef" :model="entityForm" :rules="entityRules" label-placement="left" label-width="100">
            <n-form-item label="名称" path="name">
              <n-input v-model:value="entityForm.name" placeholder="如：司马懿" />
            </n-form-item>
            <n-form-item label="类型" path="type">
              <n-select v-model:value="entityForm.type" :options="entityTypeOptions" placeholder="选择类型" />
            </n-form-item>
            <n-form-item label="出生/成立时间" path="birth_date">
              <DateInput v-model="entityForm.birth_date" :show-month="true" :show-day="true" />
            </n-form-item>
            <n-form-item label="逝世/灭亡时间" path="death_date">
              <DateInput v-model="entityForm.death_date" :show-month="true" :show-day="true" />
            </n-form-item>
            <n-form-item label="简介" path="bio">
              <n-input v-model:value="entityForm.bio" type="textarea" :rows="3" placeholder="实体简介" />
            </n-form-item>
            <n-form-item>
              <n-button type="primary" @click="submitEntity">{{ editingEntityId ? '更新' : '创建' }}</n-button>
              <n-button style="margin-left: 12px" @click="resetEntityForm">重置</n-button>
              <n-button v-if="editingEntityId" style="margin-left: 12px" @click="cancelEditEntity">取消编辑</n-button>
            </n-form-item>
          </n-form>
            </n-card>
          </n-space>
        </n-tab-pane>
        
        <n-tab-pane name="event" tab="事件管理">
          <n-space vertical>
            <n-card title="事件列表" size="small">
              <n-data-table
                :columns="eventColumns"
                :data="eventsList"
                :loading="loadingEvents"
                :pagination="false"
                size="small"
              />
            </n-card>
            <n-card title="创建/编辑事件" size="small">
              <n-form ref="eventFormRef" :model="eventForm" :rules="eventRules" label-placement="left" label-width="100">
            <n-form-item label="标题" path="title">
              <n-input v-model:value="eventForm.title" placeholder="如：高平陵之变" />
            </n-form-item>
            <n-form-item label="发生时间" path="timestamp">
              <DateInput v-model="eventForm.timestamp" :show-month="true" :show-day="true" />
              <n-text depth="3" style="display: block; margin-top: 8px; font-size: 12px">
                提示：必须填写年份，月份和日期可选。也可以使用日历选择器。
              </n-text>
            </n-form-item>
            <n-form-item label="地点" path="location">
              <n-input v-model:value="eventForm.location" placeholder="如：洛阳" />
            </n-form-item>
            <n-form-item label="重要性" path="importance">
              <n-slider v-model:value="eventForm.importance" :min="0" :max="10" :step="1" />
              <n-text depth="3" style="margin-left: 12px">{{ eventForm.importance }}/10</n-text>
            </n-form-item>
            <n-form-item label="来源链接" path="source_url">
              <n-input v-model:value="eventForm.source_url" placeholder="https://..." />
            </n-form-item>
            <n-form-item label="描述" path="description">
              <n-input v-model:value="eventForm.description" type="textarea" :rows="3" placeholder="事件描述" />
            </n-form-item>
            <n-form-item>
              <n-button type="primary" @click="submitEvent">{{ editingEventId ? '更新' : '创建' }}</n-button>
              <n-button style="margin-left: 12px" @click="resetEventForm">重置</n-button>
              <n-button v-if="editingEventId" style="margin-left: 12px" @click="cancelEdit">取消编辑</n-button>
            </n-form-item>
          </n-form>
            </n-card>
          </n-space>
        </n-tab-pane>
        
        <n-tab-pane name="relation" tab="创建关联">
          <n-form ref="relationFormRef" :model="relationForm" :rules="relationRules" label-placement="left" label-width="100">
            <n-form-item label="事件" path="event_id">
              <n-select
                v-model:value="relationForm.event_id"
                filterable
                :options="eventOptions"
                placeholder="选择事件"
                @focus="loadEvents"
              />
            </n-form-item>
            <n-form-item label="实体" path="entity_id">
              <n-select
                v-model:value="relationForm.entity_id"
                filterable
                :options="entityOptions"
                placeholder="选择实体"
                @focus="loadEntities"
              />
            </n-form-item>
            <n-form-item label="角色" path="role">
              <n-input v-model:value="relationForm.role" placeholder="如：发起者、参与者" />
            </n-form-item>
            <n-form-item>
              <n-button type="primary" @click="submitRelation">提交</n-button>
              <n-button style="margin-left: 12px" @click="resetRelationForm">重置</n-button>
            </n-form-item>
          </n-form>
        </n-tab-pane>
      </n-tabs>
    </n-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h } from 'vue'
import { useMessage, useDialog } from 'naive-ui'
import { entityApi, eventApi, relationApi } from '../api'
import DateInput from '../components/DateInput.vue'

const dialog = useDialog()

const message = useMessage()

// 实体表单
const entityFormRef = ref(null)
const editingEntityId = ref(null)
const entityForm = reactive({
  name: '',
  type: 'person',
  birth_date: null,
  death_date: null,
  bio: ''
})

const entityTypeOptions = [
  { label: '人物', value: 'person' },
  { label: '国家', value: 'country' },
  { label: '组织', value: 'organization' }
]

const entityRules = {
  name: { required: true, message: '请输入名称', trigger: 'blur' },
  type: { required: true, message: '请选择类型', trigger: 'change' }
}

const submitEntity = async () => {
  try {
    await entityFormRef.value?.validate()
    
    // birth_date 和 death_date 已经是时间戳（秒），直接使用
    const data = {
      name: entityForm.name,
      type: entityForm.type,
      birth_date: entityForm.birth_date,
      death_date: entityForm.death_date,
      bio: entityForm.bio || null
    }
    
    if (editingEntityId.value) {
      // 更新现有实体
      await entityApi.updateEntity(editingEntityId.value, data)
      message.success('实体更新成功！')
      editingEntityId.value = null
    } else {
      // 创建新实体
      await entityApi.createEntity(data)
      message.success('实体创建成功！')
    }
    resetEntityForm()
    loadEntitiesList()
  } catch (error) {
    console.error('创建实体失败:', error)
    console.error('错误详情:', error.response?.data)
    
    let errorMsg = '创建失败，请检查输入'
    if (error.response?.data) {
      const data = error.response.data
      if (data.detail) {
        if (Array.isArray(data.detail)) {
          // FastAPI 验证错误格式
          errorMsg = data.detail.map(err => {
            if (typeof err === 'string') return err
            return `${err.loc?.join('.') || '字段'}: ${err.msg || err.message || '验证失败'}`
          }).join('; ')
        } else if (typeof data.detail === 'string') {
          errorMsg = data.detail
        } else {
          errorMsg = JSON.stringify(data.detail)
        }
      } else if (data.message) {
        errorMsg = data.message
      }
    } else if (error.message) {
      errorMsg = error.message
    }
    
    message.error(errorMsg)
  }
}

const resetEntityForm = () => {
  editingEntityId.value = null
  Object.assign(entityForm, {
    name: '',
    type: 'person',
    birth_date: null,
    death_date: null,
    bio: ''
  })
}

const cancelEditEntity = () => {
  resetEntityForm()
}

// 事件表单
const eventFormRef = ref(null)
const editingEventId = ref(null)
const eventForm = reactive({
  title: '',
  timestamp: null,
  location: '',
  importance: 5,
  source_url: '',
  description: ''
})

// 事件列表
const eventsList = ref([])
const loadingEvents = ref(false)

// 加载事件列表
const loadEventsList = async () => {
  loadingEvents.value = true
  try {
    const response = await eventApi.getEvents({ limit: 1000 })
    eventsList.value = response.data
  } catch (error) {
    console.error('加载事件列表失败:', error)
    message.error('加载事件列表失败')
  } finally {
    loadingEvents.value = false
  }
}

// 编辑事件
const editEvent = async (event) => {
  editingEventId.value = event.id
  Object.assign(eventForm, {
    title: event.title,
    timestamp: event.timestamp,
    location: event.location || '',
    importance: event.importance || 5,
    source_url: event.source_url || '',
    description: event.description || ''
  })
  // 切换到事件标签页
  activeTab.value = 'event'
}

// 删除事件
const deleteEvent = async (eventId) => {
  try {
    await eventApi.deleteEvent(eventId)
    message.success('事件删除成功！')
    loadEventsList()
  } catch (error) {
    console.error('删除事件失败:', error)
    message.error('删除事件失败')
  }
}

// 格式化时间戳为年份
const formatTimestamp = (timestamp) => {
  if (!timestamp) return '-'
  const secondsPerYear = 365.25 * 24 * 3600
  const year = Math.round(1970 + timestamp / secondsPerYear)
  return `${year}年`
}

const activeTab = ref('entity')

const eventRules = {
  title: { required: true, message: '请输入标题', trigger: 'blur' },
  timestamp: { 
    required: true, 
    message: '请输入时间（必须包含年份）', 
    trigger: ['blur', 'change'],
    validator: (rule, value) => {
      if (value === null || value === undefined) {
        return new Error('请输入时间（必须包含年份）')
      }
      if (typeof value !== 'number' || isNaN(value)) {
        return new Error('时间必须是有效数字')
      }
      return true
    }
  }
}

const submitEvent = async () => {
  try {
    // 表单验证
    try {
      await eventFormRef.value?.validate()
    } catch (validationError) {
      // naive-ui 表单验证失败，显示验证错误
      console.log('表单验证失败:', validationError)
      console.log('验证错误详情:', JSON.stringify(validationError, null, 2))
      
      let errorMessages = []
      
      if (Array.isArray(validationError)) {
        // 处理数组格式的错误
        validationError.forEach(err => {
          if (Array.isArray(err)) {
            err.forEach(e => {
              if (typeof e === 'string') {
                errorMessages.push(e)
              } else if (e && typeof e === 'object') {
                if (e.message) errorMessages.push(e.message)
                else if (e.msg) errorMessages.push(e.msg)
                else errorMessages.push(JSON.stringify(e))
              }
            })
          } else if (typeof err === 'string') {
            errorMessages.push(err)
          } else if (err && typeof err === 'object') {
            if (err.message) errorMessages.push(err.message)
            else if (err.msg) errorMessages.push(err.msg)
            else errorMessages.push(JSON.stringify(err))
          }
        })
      } else if (validationError && typeof validationError === 'object') {
        if (validationError.message) {
          errorMessages.push(validationError.message)
        } else {
          errorMessages.push(JSON.stringify(validationError))
        }
      } else {
        errorMessages.push(String(validationError))
      }
      
      if (errorMessages.length > 0) {
        message.error(errorMessages.join('; '))
      } else {
        message.error('请检查表单输入')
      }
      return
    }
    
    // timestamp 已经是时间戳（秒），直接使用
    const data = {
      title: eventForm.title,
      timestamp: eventForm.timestamp,
      location: eventForm.location || null,
      importance: eventForm.importance || 5,
      source_url: eventForm.source_url || null,
      description: eventForm.description || null
    }
    
    console.log('发送的数据:', data)
    
    if (editingEventId.value) {
      // 更新现有事件
      await eventApi.updateEvent(editingEventId.value, data)
      message.success('事件更新成功！')
      editingEventId.value = null
    } else {
      // 创建新事件
      await eventApi.createEvent(data)
      message.success('事件创建成功！')
    }
    resetEventForm()
    loadEventsList()
  } catch (error) {
    console.error('创建事件失败 - 完整错误对象:', error)
    console.error('错误类型:', typeof error)
    console.error('是否为数组:', Array.isArray(error))
    console.error('错误响应:', error.response)
    console.error('错误响应数据:', error.response?.data)
    console.error('错误响应状态:', error.response?.status)
    console.error('错误消息:', error.message)
    
    let errorMsg = '创建失败，请检查输入'
    
    // 处理不同类型的错误
    if (Array.isArray(error)) {
      // 如果是数组，可能是验证错误
      errorMsg = error.map(err => {
        if (typeof err === 'string') return err
        if (Array.isArray(err)) return err.join(', ')
        if (err && typeof err === 'object') {
          return err.message || err.msg || JSON.stringify(err)
        }
        return String(err)
      }).join('; ')
    } else if (error.response) {
      // Axios 错误响应
      const responseData = error.response.data
      console.log('响应数据类型:', typeof responseData)
      console.log('响应数据内容:', responseData)
      
      if (responseData) {
        if (responseData.detail) {
          if (Array.isArray(responseData.detail)) {
            // FastAPI 验证错误格式
            errorMsg = responseData.detail.map(err => {
              if (typeof err === 'string') return err
              const loc = err.loc ? err.loc.join('.') : '字段'
              const msg = err.msg || err.message || '验证失败'
              return `${loc}: ${msg}`
            }).join('; ')
          } else if (typeof responseData.detail === 'string') {
            errorMsg = responseData.detail
          } else {
            errorMsg = JSON.stringify(responseData.detail)
          }
        } else if (responseData.message) {
          errorMsg = responseData.message
        } else {
          errorMsg = JSON.stringify(responseData)
        }
      } else {
        errorMsg = `HTTP ${error.response.status}: ${error.response.statusText || '请求失败'}`
      }
    } else if (error.message) {
      errorMsg = error.message
    } else if (typeof error === 'string') {
      errorMsg = error
    } else {
      // 尝试转换为字符串
      try {
        errorMsg = JSON.stringify(error)
      } catch {
        errorMsg = String(error)
      }
    }
    
    message.error(errorMsg)
  }
}

const resetEventForm = () => {
  editingEventId.value = null
  Object.assign(eventForm, {
    title: '',
    timestamp: null,
    location: '',
    importance: 5,
    source_url: '',
    description: ''
  })
}

const cancelEdit = () => {
  resetEventForm()
}

// 事件列表表格列
const eventColumns = [
  {
    title: '标题',
    key: 'title'
  },
  {
    title: '时间',
    key: 'timestamp',
    render: (row) => formatTimestamp(row.timestamp)
  },
  {
    title: '地点',
    key: 'location'
  },
  {
    title: '重要性',
    key: 'importance'
  },
  {
    title: '操作',
    key: 'actions',
    render: (row) => {
      return [
        h('n-button', {
          size: 'small',
          type: 'primary',
          onClick: () => editEvent(row)
        }, { default: () => '编辑' }),
        h('n-button', {
          size: 'small',
          type: 'error',
          style: { marginLeft: '8px' },
          onClick: () => {
            dialog.warning({
              title: '确认删除',
              content: `确定要删除事件"${row.title}"吗？`,
              positiveText: '确定',
              negativeText: '取消',
              onPositiveClick: () => deleteEvent(row.id)
            })
          }
        }, { default: () => '删除' })
      ]
    }
  }
]

// 实体列表
const entitiesList = ref([])
const loadingEntities = ref(false)

// 加载实体列表
const loadEntitiesList = async () => {
  loadingEntities.value = true
  try {
    const response = await entityApi.getEntities({ limit: 1000 })
    entitiesList.value = response.data
  } catch (error) {
    console.error('加载实体列表失败:', error)
    message.error('加载实体列表失败')
  } finally {
    loadingEntities.value = false
  }
}

// 实体列表表格列
const entityColumns = [
  {
    title: '名称',
    key: 'name'
  },
  {
    title: '类型',
    key: 'type'
  },
  {
    title: '操作',
    key: 'actions',
    render: (row) => {
      return [
        h('n-button', {
          size: 'small',
          type: 'primary',
          onClick: () => editEntity(row)
        }, { default: () => '编辑' }),
        h('n-button', {
          size: 'small',
          type: 'error',
          style: { marginLeft: '8px' },
          onClick: () => {
            dialog.warning({
              title: '确认删除',
              content: `确定要删除实体"${row.name}"吗？`,
              positiveText: '确定',
              negativeText: '取消',
              onPositiveClick: () => deleteEntity(row.id)
            })
          }
        }, { default: () => '删除' })
      ]
    }
  }
]

// 删除实体
const deleteEntity = async (entityId) => {
  try {
    await entityApi.deleteEntity(entityId)
    message.success('实体删除成功！')
    loadEntitiesList()
  } catch (error) {
    console.error('删除实体失败:', error)
    message.error('删除实体失败')
  }
}

// 编辑实体
const editEntity = async (entity) => {
  editingEntityId.value = entity.id
  Object.assign(entityForm, {
    name: entity.name,
    type: entity.type,
    birth_date: entity.birth_date,
    death_date: entity.death_date,
    bio: entity.bio || ''
  })
  // 切换到实体标签页
  activeTab.value = 'entity'
}

onMounted(() => {
  loadEventsList()
  loadEntitiesList()
})

// 关联表单
const relationFormRef = ref(null)
const relationForm = reactive({
  event_id: null,
  entity_id: null,
  role: ''
})

const relationRules = {
  event_id: { required: true, message: '请选择事件', trigger: 'change' },
  entity_id: { required: true, message: '请选择实体', trigger: 'change' }
}

const eventOptions = ref([])
const entityOptions = ref([])

const loadEvents = async () => {
  try {
    const response = await eventApi.getEvents({ limit: 1000 })
    eventOptions.value = response.data.map(e => ({
      label: e.title,
      value: e.id
    }))
  } catch (error) {
    console.error('加载事件失败:', error)
  }
}

const loadEntities = async () => {
  try {
    const response = await entityApi.getEntities({ limit: 1000 })
    entityOptions.value = response.data.map(e => ({
      label: `${e.name} (${e.type})`,
      value: e.id
    }))
  } catch (error) {
    console.error('加载实体失败:', error)
  }
}

const submitRelation = async () => {
  try {
    await relationFormRef.value?.validate()
    await relationApi.createRelation(relationForm)
    message.success('关联创建成功！')
    resetRelationForm()
  } catch (error) {
    console.error('创建关联失败:', error)
    console.error('错误详情:', error.response?.data)
    
    let errorMsg = '创建失败，请检查输入'
    if (error.response?.data) {
      const data = error.response.data
      if (data.detail) {
        if (Array.isArray(data.detail)) {
          errorMsg = data.detail.map(err => {
            if (typeof err === 'string') return err
            return `${err.loc?.join('.') || '字段'}: ${err.msg || err.message || '验证失败'}`
          }).join('; ')
        } else if (typeof data.detail === 'string') {
          errorMsg = data.detail
        } else {
          errorMsg = JSON.stringify(data.detail)
        }
      } else if (data.message) {
        errorMsg = data.message
      }
    } else if (error.message) {
      errorMsg = error.message
    }
    
    message.error(errorMsg)
  }
}

const resetRelationForm = () => {
  Object.assign(relationForm, {
    event_id: null,
    entity_id: null,
    role: ''
  })
}
</script>

<style scoped>
.admin-container {
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
}
</style>
