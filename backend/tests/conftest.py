"""
Pytest 配置和测试固件
"""
import pytest
import duckdb
from pathlib import Path
import sys
from unittest.mock import patch

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app
from app.db import init_db, get_db, DB_PATH


@pytest.fixture(scope="function")
def test_db():
    """创建测试数据库（内存数据库）"""
    # 使用内存数据库进行测试
    conn = duckdb.connect(":memory:")
    
    # 初始化表结构
    conn.execute("""
        CREATE TABLE entities (
            id VARCHAR PRIMARY KEY,
            name VARCHAR NOT NULL,
            type VARCHAR NOT NULL,
            birth_date BIGINT,
            death_date BIGINT,
            bio TEXT,
            updated_at BIGINT DEFAULT 0
        )
    """)
    
    conn.execute("""
        CREATE TABLE events (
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
    
    conn.execute("""
        CREATE TABLE relations (
            id VARCHAR PRIMARY KEY,
            event_id VARCHAR NOT NULL,
            entity_id VARCHAR NOT NULL,
            role VARCHAR,
            updated_at BIGINT DEFAULT 0
        )
    """)
    
    yield conn
    
    conn.close()


@pytest.fixture(scope="function")
async def client(test_db):
    """创建测试客户端，使用测试数据库"""
    from app.db import get_db
    
    # 临时替换 get_db 函数返回测试数据库
    def get_test_db():
        return test_db
    
    # 使用 patch 替换所有模块中的 get_db
    patches = [
        patch('app.db.get_db', get_test_db),
        patch('app.api.events.get_db', get_test_db),
        patch('app.api.entities.get_db', get_test_db),
        patch('app.api.relations.get_db', get_test_db),
    ]
    
    for p in patches:
        p.start()
    
    try:
        from httpx import AsyncClient, ASGITransport
        from app.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        for p in patches:
            p.stop()


@pytest.fixture
def sample_entity_data():
    """示例实体数据"""
    return {
        "name": "测试人物",
        "type": "person",
        "birth_date": (200 - 1970) * 31536000,  # 200 AD
        "death_date": (250 - 1970) * 31536000,  # 250 AD
        "bio": "这是一个测试人物"
    }


@pytest.fixture
def sample_event_data():
    """示例事件数据"""
    return {
        "timestamp": (220 - 1970) * 31536000,  # 220 AD
        "title": "测试事件",
        "location": "测试地点",
        "importance": 8,
        "source_url": "https://example.com",
        "description": "这是一个测试事件"
    }
