# 测试文档

## 测试结构

```
tests/
├── conftest.py          # pytest 配置和测试固件
├── test_events.py       # Events API 单元测试
├── test_entities.py     # Entities API 单元测试
├── test_relations.py    # Relations API 单元测试
└── test_integration.py  # 集成测试
```

## 测试覆盖

### Events API 测试 (`test_events.py`)
- ✅ 创建事件
- ✅ 获取事件列表（空列表）
- ✅ 获取事件列表（有数据）
- ✅ 按时间范围筛选事件
- ✅ 按重要性筛选事件
- ✅ 根据 ID 获取单个事件
- ✅ 获取不存在的事件（404 错误）
- ✅ 限制返回数量

### Entities API 测试 (`test_entities.py`)
- ✅ 创建实体（人物）
- ✅ 创建实体（国家）
- ✅ 获取实体列表（空列表）
- ✅ 获取实体列表（有数据）
- ✅ 按类型筛选实体
- ✅ 根据 ID 获取单个实体
- ✅ 获取不存在的实体（404 错误）
- ✅ 获取实体关联的事件
- ✅ 限制返回数量

### Relations API 测试 (`test_relations.py`)
- ✅ 创建关联关系
- ✅ 创建没有角色的关联关系
- ✅ 创建关联关系时事件不存在（404 错误）
- ✅ 创建关联关系时实体不存在（404 错误）
- ✅ 为同一事件创建多个关联关系

### 集成测试 (`test_integration.py`)
- ✅ 完整工作流程：创建实体 -> 创建事件 -> 创建关联
- ✅ 按时间范围查询事件的完整流程
- ✅ 多个实体关联到同一个事件

## 运行测试

### 方法 1：使用 pytest

```bash
cd backend
pytest tests/ -v
```

### 方法 2：运行特定测试文件

```bash
cd backend
pytest tests/test_events.py -v
pytest tests/test_entities.py -v
pytest tests/test_relations.py -v
pytest tests/test_integration.py -v
```

### 方法 3：运行特定测试用例

```bash
cd backend
pytest tests/test_events.py::TestEventsAPI::test_create_event -v
```

### 方法 4：使用便捷脚本

```bash
cd backend
python run_tests.py
```

## 测试特性

1. **数据库隔离**：每个测试使用独立的内存数据库，互不干扰
2. **自动清理**：测试结束后自动清理测试数据
3. **完整覆盖**：覆盖所有 API 端点的正常和异常情况
4. **集成测试**：验证完整的工作流程

## 测试数据

测试使用内存数据库（`:memory:`），不会影响生产数据库。每个测试函数都会获得一个全新的数据库实例。

## 注意事项

- 确保已安装所有依赖：`pip install -r requirements.txt`
- 测试使用 `pytest-asyncio` 处理异步测试
- 测试使用 `httpx.AsyncClient` 进行 HTTP 请求测试
