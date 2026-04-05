# Omni - 历史事件对比分析系统

一个用于对比分析历史事件、人物、组织的跨时空数据可视化系统。

## 技术栈

### 前端
- **Vue 3** - 渐进式 JavaScript 框架
- **Naive UI** - 工业风格 UI 组件库
- **Echarts** - 数据可视化图表库
- **Vite** - 快速的前端构建工具

### 后端
- **Python 3.9+** - 后端语言
- **DuckDB** - 高性能列式分析数据库
- **FastAPI** - 现代 Python Web 框架
- **Pydantic** - 数据验证

## 项目结构

```
Omni/
├── frontend/          # Vue 3 前端项目
│   ├── src/
│   │   ├── views/    # 页面组件
│   │   ├── components/ # 通用组件
│   │   ├── api/      # API 调用
│   │   └── router/   # 路由配置
│   └── package.json
├── backend/           # Python 后端项目
│   ├── app/
│   │   ├── models/   # 数据模型
│   │   ├── api/      # API 路由
│   │   └── db/       # 数据库操作
│   └── requirements.txt
└── data/              # DuckDB 数据库文件
```

## 快速开始

### 一键启动（推荐）

在项目根目录运行：

```bash
python start.py
```

这个脚本会：
- 自动检查并安装依赖（Python 和 Node.js）
- 自动初始化数据库（如果尚未初始化）
- 同时启动前端和后端服务
- 在一个窗口内显示所有日志
- 按 `Ctrl+C` 关闭所有服务

**服务地址：**
- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

### 手动启动（可选）

如果需要分别启动，请参考 `QUICKSTART.md` 文件。

## 核心功能

1. **全局时间轴** - 无限缩放的时间轴视图，支持从小时级到千年级的时间跨度
2. **多轨对比** - 并排显示多个实体（人物/组织/国家）的时间线
3. **数据录入** - 手动输入或自动抓取历史事件数据

## 数据库设计

- **Entities** - 实体表（人物、组织、国家）
- **Events** - 事件表（历史事件）
- **Relations** - 关联表（实体与事件的多对多关系）
