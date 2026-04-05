import os
import duckdb
import time
from pathlib import Path

# 数据库文件路径
DB_PATH = Path(__file__).parent.parent.parent / "data" / "omni.duckdb"

# 全局数据库连接
conn = None


def get_db():
    """获取数据库连接（每次请求创建新连接，避免多进程冲突）"""
    # 确保数据目录存在
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # DuckDB 不支持多进程同时写入，所以每次创建新连接
    # 在 FastAPI 中，每个请求都在同一个进程中，所以可以安全地共享连接
    global conn
    if conn is None:
        max_retries = 3
        retry_delay = 0.5
        
        for attempt in range(max_retries):
            try:
                conn = duckdb.connect(str(DB_PATH), read_only=False)
                return conn
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避
                else:
                    raise Exception(f"无法连接数据库，已重试 {max_retries} 次: {e}")
    return conn


def _ensure_updated_at_columns(db):
    """旧库补充 updated_at（毫秒），供 MySQL 双向同步冲突解决。"""
    for table in ("entities", "events", "relations"):
        try:
            info = db.execute(f"PRAGMA table_info('{table}')").fetchall()
            cols = {row[1] for row in info}
            if "updated_at" not in cols:
                db.execute(f"ALTER TABLE {table} ADD COLUMN updated_at BIGINT DEFAULT 0")
        except Exception:
            pass


def init_db():
    """初始化数据库表结构"""
    db = get_db()
    
    # 创建 Entities 表
    db.execute("""
        CREATE TABLE IF NOT EXISTS entities (
            id VARCHAR PRIMARY KEY,
            name VARCHAR NOT NULL,
            type VARCHAR NOT NULL,
            birth_date BIGINT,
            death_date BIGINT,
            bio TEXT,
            updated_at BIGINT DEFAULT 0
        )
    """)
    
    # 创建 Events 表
    db.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id VARCHAR PRIMARY KEY,
            timestamp BIGINT NOT NULL,
            title VARCHAR NOT NULL,
            location VARCHAR,
            importance INTEGER DEFAULT 5,
            source_url VARCHAR,
            description TEXT,
            updated_at BIGINT DEFAULT 0
        )
    """)
    
    # 创建 Relations 表（实体与事件的多对多关系）
    db.execute("""
        CREATE TABLE IF NOT EXISTS relations (
            id VARCHAR PRIMARY KEY,
            event_id VARCHAR NOT NULL,
            entity_id VARCHAR NOT NULL,
            role VARCHAR,
            updated_at BIGINT DEFAULT 0
        )
    """)
    
    _ensure_updated_at_columns(db)
    
    # 注意：DuckDB 是列式数据库，会自动优化查询，不需要手动创建索引
    
    db.commit()
    print(f"数据库初始化完成: {DB_PATH}")
