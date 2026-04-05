"""
Relations API 单元测试
"""
import pytest
from httpx import AsyncClient


class TestRelationsAPI:
    """关联关系 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_create_relation(self, client: AsyncClient, test_db):
        """测试创建关联关系"""
        # 先创建实体和事件
        entity_id = "test-entity-123"
        event_id = "test-event-123"
        
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [entity_id, "测试实体", "person", None, None, None])
        
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [event_id, (220 - 1970) * 31536000, "测试事件", "地点", 8, None, None])
        
        test_db.commit()
        
        # 创建关联关系
        relation_data = {
            "event_id": event_id,
            "entity_id": entity_id,
            "role": "发起者"
        }
        
        response = await client.post("/api/relations", json=relation_data)
        assert response.status_code == 200
        data = response.json()
        assert data["event_id"] == event_id
        assert data["entity_id"] == entity_id
        assert data["role"] == "发起者"
        assert "id" in data
        
        # 验证数据库中的数据
        result = test_db.execute(
            "SELECT * FROM relations WHERE id = ?",
            [data["id"]]
        ).fetchone()
        assert result is not None
        assert result[1] == event_id
        assert result[2] == entity_id
    
    @pytest.mark.asyncio
    async def test_create_relation_without_role(self, client: AsyncClient, test_db):
        """测试创建没有角色的关联关系"""
        entity_id = "test-entity-456"
        event_id = "test-event-456"
        
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [entity_id, "测试实体2", "person", None, None, None])
        
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [event_id, (220 - 1970) * 31536000, "测试事件2", "地点", 8, None, None])
        
        test_db.commit()
        
        relation_data = {
            "event_id": event_id,
            "entity_id": entity_id
        }
        
        response = await client.post("/api/relations", json=relation_data)
        assert response.status_code == 200
        data = response.json()
        assert data["role"] is None
    
    @pytest.mark.asyncio
    async def test_create_relation_event_not_found(self, client: AsyncClient, test_db):
        """测试创建关联关系时事件不存在"""
        entity_id = "test-entity-123"
        
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [entity_id, "测试实体", "person", None, None, None])
        test_db.commit()
        
        relation_data = {
            "event_id": "non-existent-event",
            "entity_id": entity_id,
            "role": "发起者"
        }
        
        response = await client.post("/api/relations", json=relation_data)
        assert response.status_code == 404
        assert "event" in response.json()["detail"].lower()
    
    @pytest.mark.asyncio
    async def test_create_relation_entity_not_found(self, client: AsyncClient, test_db):
        """测试创建关联关系时实体不存在"""
        event_id = "test-event-123"
        
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [event_id, (220 - 1970) * 31536000, "测试事件", "地点", 8, None, None])
        test_db.commit()
        
        relation_data = {
            "event_id": event_id,
            "entity_id": "non-existent-entity",
            "role": "发起者"
        }
        
        response = await client.post("/api/relations", json=relation_data)
        assert response.status_code == 404
        assert "entity" in response.json()["detail"].lower()
    
    @pytest.mark.asyncio
    async def test_create_multiple_relations(self, client: AsyncClient, test_db):
        """测试为同一事件创建多个关联关系"""
        entity1_id = "entity-1"
        entity2_id = "entity-2"
        event_id = "test-event-123"
        
        # 创建两个实体和一个事件
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES 
                (?, '实体1', 'person', NULL, NULL, NULL),
                (?, '实体2', 'person', NULL, NULL, NULL)
        """, [entity1_id, entity2_id])
        
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [event_id, (220 - 1970) * 31536000, "测试事件", "地点", 8, None, None])
        
        test_db.commit()
        
        # 创建两个关联关系
        relation1 = {
            "event_id": event_id,
            "entity_id": entity1_id,
            "role": "发起者"
        }
        relation2 = {
            "event_id": event_id,
            "entity_id": entity2_id,
            "role": "参与者"
        }
        
        response1 = await client.post("/api/relations", json=relation1)
        response2 = await client.post("/api/relations", json=relation2)
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # 验证两个关联关系都已创建
        result = test_db.execute(
            "SELECT COUNT(*) FROM relations WHERE event_id = ?",
            [event_id]
        ).fetchone()
        assert result[0] == 2
