"""
Events API 单元测试
"""
import pytest
from httpx import AsyncClient


class TestEventsAPI:
    """事件 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_create_event(self, client: AsyncClient, test_db):
        """测试创建事件"""
        event_data = {
            "timestamp": (220 - 1970) * 31536000,
            "title": "测试事件",
            "location": "测试地点",
            "importance": 8,
            "source_url": "https://example.com",
            "description": "这是一个测试事件"
        }
        
        response = await client.post("/api/events", json=event_data)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == event_data["title"]
        assert data["timestamp"] == event_data["timestamp"]
        assert data["importance"] == event_data["importance"]
        assert "id" in data
        
        # 验证数据库中的数据
        result = test_db.execute("SELECT * FROM events WHERE id = ?", [data["id"]]).fetchone()
        assert result is not None
        assert result[2] == event_data["title"]
    
    @pytest.mark.asyncio
    async def test_get_events_empty(self, client: AsyncClient):
        """测试获取空事件列表"""
        response = await client.get("/api/events")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    @pytest.mark.asyncio
    async def test_get_events_with_data(self, client: AsyncClient, test_db):
        """测试获取事件列表（有数据）"""
        # 先创建几个事件
        events = [
            {
                "timestamp": (200 - 1970) * 31536000,
                "title": "事件1",
                "importance": 5
            },
            {
                "timestamp": (250 - 1970) * 31536000,
                "title": "事件2",
                "importance": 8
            },
            {
                "timestamp": (300 - 1970) * 31536000,
                "title": "事件3",
                "importance": 3
            }
        ]
        
        import uuid
        for event in events:
            test_db.execute("""
                INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
                VALUES (?, ?, ?, NULL, ?, NULL, NULL)
            """, [str(uuid.uuid4()), event["timestamp"], event["title"], event["importance"]])
        
        test_db.commit()
        
        # 获取所有事件
        response = await client.get("/api/events")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        # 应该按时间倒序排列
        assert data[0]["timestamp"] >= data[1]["timestamp"]
    
    @pytest.mark.asyncio
    async def test_get_events_with_time_filter(self, client: AsyncClient, test_db):
        """测试按时间范围筛选事件"""
        # 创建不同时间的事件
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES 
                ('e1', ?, '早期事件', NULL, 5, NULL, NULL),
                ('e2', ?, '中期事件', NULL, 5, NULL, NULL),
                ('e3', ?, '晚期事件', NULL, 5, NULL, NULL)
        """, [
            (200 - 1970) * 31536000,  # 200 AD
            (220 - 1970) * 31536000,  # 220 AD
            (250 - 1970) * 31536000   # 250 AD
        ])
        test_db.commit()
        
        # 测试时间范围筛选
        start_time = (210 - 1970) * 31536000
        end_time = (240 - 1970) * 31536000
        
        response = await client.get(
            "/api/events",
            params={"start_time": start_time, "end_time": end_time}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "中期事件"
    
    @pytest.mark.asyncio
    async def test_get_events_with_importance_filter(self, client: AsyncClient, test_db):
        """测试按重要性筛选事件"""
        # 创建不同重要性的事件
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES 
                ('e1', ?, '低重要性事件', NULL, 3, NULL, NULL),
                ('e2', ?, '中重要性事件', NULL, 6, NULL, NULL),
                ('e3', ?, '高重要性事件', NULL, 9, NULL, NULL)
        """, [
            (200 - 1970) * 31536000,
            (220 - 1970) * 31536000,
            (250 - 1970) * 31536000
        ])
        test_db.commit()
        
        # 测试重要性筛选
        response = await client.get("/api/events", params={"min_importance": 7})
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "高重要性事件"
    
    @pytest.mark.asyncio
    async def test_get_event_by_id(self, client: AsyncClient, test_db):
        """测试根据 ID 获取单个事件"""
        # 创建事件
        event_id = "test-event-123"
        test_db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            event_id,
            (220 - 1970) * 31536000,
            "测试事件",
            "测试地点",
            8,
            "https://example.com",
            "测试描述"
        ])
        test_db.commit()
        
        # 获取事件
        response = await client.get(f"/api/events/{event_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == event_id
        assert data["title"] == "测试事件"
    
    @pytest.mark.asyncio
    async def test_get_event_not_found(self, client: AsyncClient):
        """测试获取不存在的事件"""
        response = await client.get("/api/events/non-existent-id")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    @pytest.mark.asyncio
    async def test_get_events_with_limit(self, client: AsyncClient, test_db):
        """测试限制返回数量"""
        # 创建多个事件
        for i in range(10):
            test_db.execute("""
                INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
                VALUES (gen_random_uuid()::VARCHAR, ?, ?, NULL, 5, NULL, NULL)
            """, [(200 + i - 1970) * 31536000, f"事件{i}"])
        test_db.commit()
        
        # 测试限制
        response = await client.get("/api/events", params={"limit": 5})
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5
