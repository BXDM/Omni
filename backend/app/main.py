from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import events, entities, relations
from app.db import init_db

app = FastAPI(title="Omni API", version="1.0.0")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(entities.router, prefix="/api/entities", tags=["entities"])
app.include_router(relations.router, prefix="/api/relations", tags=["relations"])


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    init_db()


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
