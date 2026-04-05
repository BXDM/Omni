"""
Entities API 单元测试
"""
import pytest
from httpx import AsyncClient


class TestEntitiesAPI:
    """实体 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_create_entity(self, client: AsyncClient, test_db):
        """测试创建实体"""
        entity_data = {
            "name": "测试人物",
            "type": "person",
            "birth_date": (200 - 1970) * 31536000,
            "death_date": (250 - 1970) * 31536000,
            "bio": "这是一个测试人物"
        }
        
        response = await client.post("/api/entities", json=entity_data)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == entity_data["name"]
        assert data["type"] == entity_data["type"]
        assert "id" in data
        
        # 验证数据库中的数据
        result = test_db.execute("SELECT * FROM entities WHERE id = ?", [data["id"]]).fetchone()
        assert result is not None
        assert result[1] == entity_data["name"]
    
    @pytest.mark.asyncio
    async def test_create_entity_country(self, client: AsyncClient):
        """测试创建国家实体"""
        entity_data = {
            "name": "测试国家",
            "type": "country",
            "birth_date": (200 - 1970) * 31536000,
            "death_date": (300 - 1970) * 31536000,
            "bio": "这是一个测试国家"
        }
        
        response = await client.post("/api/entities", json=entity_data)
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "country"
    
    @pytest.mark.asyncio
    async def test_get_entities_empty(self, client: AsyncClient):
        """测试获取空实体列表"""
        response = await client.get("/api/entities")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_get_entities_with_data(self, client: AsyncClient, test_db):
        """测试获取实体列表（有数据）"""
        # 创建多个实体
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES 
                ('e1', '人物1', 'person', ?, ?, '简介1'),
                ('e2', '国家1', 'country', ?, ?, '简介2'),
                ('e3', '人物2', 'person', ?, ?, '简介3')
        """, [
            (200 - 1970) * 31536000, (250 - 1970) * 31536000,
            (300 - 1970) * 31536000, (400 - 1970) * 31536000,
            (500 - 1970) * 31536000, (600 - 1970) * 31536000
        ])
        test_db.commit()
        
        response = await client.get("/api/entities")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        # 应该按名称排序
        assert data[0]["name"] <= data[1]["name"]
    
    @pytest.mark.asyncio
    async def test_get_entities_by_type(self, client: AsyncClient, test_db):
        """测试按类型筛选实体"""
        # 创建不同类型的实体
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES 
                ('e1', '人物1', 'person', ?, ?, '简介'),
                ('e2', '国家1', 'country', ?, ?, '简介'),
                ('e3', '人物2', 'person', ?, ?, '简介')
        """, [
            (200 - 1970) * 31536000, (250 - 1970) * 31536000,
            (300 - 1970) * 31536000, (400 - 1970) * 31536000,
            (500 - 1970) * 31536000, (600 - 1970) * 31536000
        ])
        test_db.commit()
        
        # 筛选人物类型
        response = await client.get("/api/entities", params={"type": "person"})
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(entity["type"] == "person" for entity in data)
    
    @pytest.mark.asyncio
    async def test_get_entity_by_id(self, client: AsyncClient, test_db):
        """测试根据 ID 获取单个实体"""
        entity_id = "test-entity-123"
        test_db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            entity_id,
            "测试实体",
            "person",
            (200 - 1970) * 31536000,
            (250 - 1970) * 31536000,
            "测试简介"
        ])
        test_db.commit()
        
        response = await client.get(f"/api/entities/{entity_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == entity_id
        assert data["name"] == "测试实体"
    
    @pytest.mark.asyncio
    async def test_get_entity_not_found(self, client: AsyncClient):
        """测试获取不存在的实体"""
        response = await client.get("/api/entities/non-existent-id")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @pytest.mark.asyncio
    async def test_get_entity_events(self, client: AsyncClient, test_db):
        """测试获取实体关联的事件"""
        # 创建实体和事件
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
        
        test_db.execute("""
            INSERT INTO relations (id, event_id, entity_id, role)
            VALUES (?, ?, ?, ?)
        """, ["rel-1", event_id, entity_id, "发起者"])
        
        test_db.commit()
        
        # 获取实体的事件
        response = await client.get(f"/api/entities/{entity_id}/events")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == event_id
        assert data[0]["role"] == "发起者"
    
    @pytest.mark.asyncio
    async def test_get_entities_with_limit(self, client: AsyncClient, test_db):
        """测试限制返回数量"""
        # 创建多个实体
        import uuid
        for i in range(10):
            test_db.execute("""
                INSERT INTO entities (id, name, type, birth_date, death_date, bio)
                VALUES (?, ?, 'person', NULL, NULL, NULL)
            """, [str(uuid.uuid4()), f"实体{i}"])
        test_db.commit()
        
        # 测试限制
        response = await client.get("/api/entities", params={"limit": 5})
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5
