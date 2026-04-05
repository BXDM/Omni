from fastapi import APIRouter, HTTPException
from typing import List
import uuid
import time
from app.db import get_db


def _now_ms() -> int:
    return int(time.time() * 1000)
from app.models import Relation, RelationCreate

router = APIRouter()


@router.post("", response_model=Relation)
async def create_relation(relation: RelationCreate):
    """创建实体与事件的关联关系"""
    db = get_db()
    
    # 验证事件和实体是否存在
    event = db.execute("SELECT id FROM events WHERE id = ?", [relation.event_id]).fetchone()
    entity = db.execute("SELECT id FROM entities WHERE id = ?", [relation.entity_id]).fetchone()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    relation_id = str(uuid.uuid4())
    
    db.execute("""
        INSERT INTO relations (id, event_id, entity_id, role, updated_at)
        VALUES (?, ?, ?, ?, ?)
    """, [
        relation_id,
        relation.event_id,
        relation.entity_id,
        relation.role,
        _now_ms(),
    ])
    
    db.commit()
    
    return Relation(id=relation_id, **relation.dict())
