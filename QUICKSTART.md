# 快速开始指南

## 环境要求

- Python 3.9+
- Node.js 16+
- npm 或 yarn

## 一键启动（推荐）

在项目根目录运行：

```bash
python start.py
```

这个脚本会：
1. 自动检查并安装 Python 和 Node.js 依赖
2. 自动初始化数据库（如果尚未初始化）
3. 同时启动前端和后端服务
4. 在一个窗口内显示所有日志
5. 按 `Ctrl+C` 关闭所有服务

**服务地址：**
- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

## 手动启动（可选）

如果需要分别启动：

### 后端

```bash
cd backend
pip install -r requirements.txt
python -m scripts.init_sample_data  # 首次运行需要初始化数据
python -m app.main
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

## 使用说明

1. **时间轴视图** (`/`): 查看所有历史事件的时间轴，支持时间范围和重要性筛选
2. **对比视图** (`/comparison`): 选择多个实体（人物/国家/组织）进行并排对比
3. **数据录入** (`/admin`): 手动创建实体、事件和关联关系

## 测试数据

示例数据包括：
- **实体**: 司马懿、拿破仑·波拿巴、曹丕、魏国、法兰西第一帝国
- **事件**: 高平陵之变、滑铁卢之战、曹丕称帝、拿破仑加冕称帝、拿破仑入侵俄国
- **关联关系**: 实体与事件之间的多对多关系

## API 文档

启动后端后，访问 `http://localhost:8000/docs` 查看 Swagger API 文档。

## 常见问题

### 数据库文件位置
数据库文件位于 `backend/data/omni.duckdb`，这是一个单文件数据库，可以轻松备份和迁移。

### 时间戳说明
系统使用自定义时间戳格式：
- 1970年 = 0
- 每年前进 31536000 秒（约365.25天）
- 支持负数表示 BC（公元前）年份

### 性能优化
DuckDB 是列式数据库，对于分析型查询（如时间范围筛选、聚合统计）性能优异，无需额外优化。
