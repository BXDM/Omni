from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
import uuid
from app.db import get_db
from app.models import Entity, EntityCreate

router = APIRouter()


@router.get("", response_model=List[Entity])
async def get_entities(
    type: Optional[str] = Query(None, description="实体类型筛选"),
    limit: int = Query(100, description="返回数量限制")
):
    """获取实体列表"""
    db = get_db()
    
    query = "SELECT * FROM entities WHERE 1=1"
    params = []
    
    if type:
        query += " AND type = ?"
        params.append(type)
    
    query += " ORDER BY name LIMIT ?"
    params.append(limit)
    
    result = db.execute(query, params).fetchall()
    
    entities = []
    for row in result:
        entities.append(Entity(
            id=row[0],
            name=row[1],
            type=row[2],
            birth_date=row[3],
            death_date=row[4],
            bio=row[5]
        ))
    
    return entities


@router.get("/{entity_id}", response_model=Entity)
async def get_entity(entity_id: str):
    """获取单个实体详情"""
    db = get_db()
    result = db.execute("SELECT * FROM entities WHERE id = ?", [entity_id]).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    return Entity(
        id=result[0],
        name=result[1],
        type=result[2],
        birth_date=result[3],
        death_date=result[4],
        bio=result[5]
    )


@router.post("", response_model=Entity)
async def create_entity(entity: EntityCreate):
    """创建新实体"""
    db = get_db()
    entity_id = str(uuid.uuid4())
    
    db.execute("""
        INSERT INTO entities (id, name, type, birth_date, death_date, bio)
        VALUES (?, ?, ?, ?, ?, ?)
    """, [
        entity_id,
        entity.name,
        entity.type,
        entity.birth_date,
        entity.death_date,
        entity.bio
    ])
    
    db.commit()
    
    return Entity(id=entity_id, **entity.dict())


@router.put("/{entity_id}", response_model=Entity)
async def update_entity(entity_id: str, entity: EntityCreate):
    """更新实体"""
    db = get_db()
    
    # 检查实体是否存在
    result = db.execute("SELECT id FROM entities WHERE id = ?", [entity_id]).fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    db.execute("""
        UPDATE entities 
        SET name = ?, type = ?, birth_date = ?, death_date = ?, bio = ?
        WHERE id = ?
    """, [
        entity.name,
        entity.type,
        entity.birth_date,
        entity.death_date,
        entity.bio,
        entity_id
    ])
    
    db.commit()
    
    return Entity(id=entity_id, **entity.dict())


@router.delete("/{entity_id}")
async def delete_entity(entity_id: str):
    """删除实体"""
    db = get_db()
    
    # 检查实体是否存在
    result = db.execute("SELECT id FROM entities WHERE id = ?", [entity_id]).fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    # 删除关联关系
    db.execute("DELETE FROM relations WHERE entity_id = ?", [entity_id])
    # 删除实体
    db.execute("DELETE FROM entities WHERE id = ?", [entity_id])
    
    db.commit()
    
    return {"message": "Entity deleted successfully"}


@router.get("/{entity_id}/events")
async def get_entity_events(entity_id: str):
    """获取实体关联的所有事件"""
    db = get_db()
    
    result = db.execute("""
        SELECT e.*, r.role
        FROM events e
        JOIN relations r ON e.id = r.event_id
        WHERE r.entity_id = ?
        ORDER BY e.timestamp DESC
    """, [entity_id]).fetchall()
    
    events = []
    for row in result:
        events.append({
            "id": row[0],
            "timestamp": row[1],
            "title": row[2],
            "location": row[3],
            "importance": row[4],
            "source_url": row[5],
            "description": row[6],
            "role": row[7]
        })
    
    return events
