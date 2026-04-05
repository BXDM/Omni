import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 事件相关 API
export const eventApi = {
  // 获取事件列表（支持时间范围、重要性筛选）
  getEvents: (params) => api.get('/events', { params }),
  // 获取单个事件详情
  getEvent: (id) => api.get(`/events/${id}`),
  // 创建事件
  createEvent: (data) => api.post('/events', data),
  // 更新事件
  updateEvent: (id, data) => api.put(`/events/${id}`, data),
  // 删除事件
  deleteEvent: (id) => api.delete(`/events/${id}`)
}

// 实体相关 API
export const entityApi = {
  // 获取实体列表
  getEntities: (params) => api.get('/entities', { params }),
  // 获取单个实体详情
  getEntity: (id) => api.get(`/entities/${id}`),
  // 创建实体
  createEntity: (data) => api.post('/entities', data),
  // 更新实体
  updateEntity: (id, data) => api.put(`/entities/${id}`, data),
  // 删除实体
  deleteEntity: (id) => api.delete(`/entities/${id}`)
}

// 关联关系 API
export const relationApi = {
  // 获取实体的所有关联事件
  getEntityEvents: (entityId) => api.get(`/entities/${entityId}/events`),
  // 创建关联关系
  createRelation: (data) => api.post('/relations', data)
}

export default api
