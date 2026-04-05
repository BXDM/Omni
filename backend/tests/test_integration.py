"""
集成测试：测试完整的工作流程
"""
import pytest
from httpx import AsyncClient


class TestIntegration:
    """集成测试类"""
    
    @pytest.mark.asyncio
    async def test_full_workflow(self, client: AsyncClient, test_db):
        """测试完整的工作流程：创建实体 -> 创建事件 -> 创建关联"""
        # 1. 创建实体
        entity_data = {
            "name": "集成测试人物",
            "type": "person",
            "birth_date": (200 - 1970) * 31536000,
            "death_date": (250 - 1970) * 31536000,
            "bio": "用于集成测试"
        }
        entity_response = await client.post("/api/entities", json=entity_data)
        assert entity_response.status_code == 200
        entity_id = entity_response.json()["id"]
        
        # 2. 创建事件
        event_data = {
            "timestamp": (220 - 1970) * 31536000,
            "title": "集成测试事件",
            "location": "测试地点",
            "importance": 9,
            "source_url": "https://example.com",
            "description": "用于集成测试的事件"
        }
        event_response = await client.post("/api/events", json=event_data)
        assert event_response.status_code == 200
        event_id = event_response.json()["id"]
        
        # 3. 创建关联关系
        relation_data = {
            "event_id": event_id,
            "entity_id": entity_id,
            "role": "发起者"
        }
        relation_response = await client.post("/api/relations", json=relation_data)
        assert relation_response.status_code == 200
        
        # 4. 验证可以通过实体获取事件
        events_response = await client.get(f"/api/entities/{entity_id}/events")
        assert events_response.status_code == 200
        events = events_response.json()
        assert len(events) == 1
        assert events[0]["id"] == event_id
        assert events[0]["title"] == event_data["title"]
    
    @pytest.mark.asyncio
    async def test_query_events_by_time_range(self, client: AsyncClient, test_db):
        """测试按时间范围查询事件的完整流程"""
        # 创建多个不同时间的事件
        events_data = [
            {"timestamp": (200 - 1970) * 31536000, "title": "早期事件", "importance": 5},
            {"timestamp": (220 - 1970) * 31536000, "title": "中期事件", "importance": 7},
            {"timestamp": (250 - 1970) * 31536000, "title": "晚期事件", "importance": 9}
        ]
        
        created_events = []
        for event_data in events_data:
            response = await client.post("/api/events", json=event_data)
            assert response.status_code == 200
            created_events.append(response.json())
        
        # 查询时间范围内的事件
        start_time = (210 - 1970) * 31536000
        end_time = (240 - 1970) * 31536000
        
        response = await client.get(
            "/api/events",
            params={"start_time": start_time, "end_time": end_time, "min_importance": 6}
        )
        assert response.status_code == 200
        filtered_events = response.json()
        
        # 应该只返回中期事件（在时间范围内且重要性 >= 6）
        assert len(filtered_events) == 1
        assert filtered_events[0]["title"] == "中期事件"
    
    @pytest.mark.asyncio
    async def test_multiple_entities_one_event(self, client: AsyncClient, test_db):
        """测试多个实体关联到同一个事件"""
        # 创建多个实体
        entities = []
        for i in range(3):
            entity_data = {
                "name": f"实体{i+1}",
                "type": "person",
                "birth_date": (200 - 1970) * 31536000,
                "death_date": (250 - 1970) * 31536000
            }
            response = await client.post("/api/entities", json=entity_data)
            assert response.status_code == 200
            entities.append(response.json())
        
        # 创建一个事件
        event_data = {
            "timestamp": (220 - 1970) * 31536000,
            "title": "多人参与的事件",
            "importance": 8
        }
        event_response = await client.post("/api/events", json=event_data)
        assert event_response.status_code == 200
        event_id = event_response.json()["id"]
        
        # 为每个实体创建关联关系
        roles = ["发起者", "参与者", "见证者"]
        for i, entity in enumerate(entities):
            relation_data = {
                "event_id": event_id,
                "entity_id": entity["id"],
                "role": roles[i]
            }
            response = await client.post("/api/relations", json=relation_data)
            assert response.status_code == 200
        
        # 验证所有实体都能获取到这个事件
        for entity in entities:
            response = await client.get(f"/api/entities/{entity['id']}/events")
            assert response.status_code == 200
            events = response.json()
            assert len(events) == 1
            assert events[0]["id"] == event_id
