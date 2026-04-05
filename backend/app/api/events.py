from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
import uuid
import time
from app.db import get_db


def _now_ms() -> int:
    return int(time.time() * 1000)
from app.models import Event, EventCreate

router = APIRouter()


@router.get("", response_model=List[Event])
async def get_events(
    start_time: Optional[int] = Query(None, description="开始时间戳"),
    end_time: Optional[int] = Query(None, description="结束时间戳"),
    min_importance: Optional[int] = Query(None, description="最小重要性（0-10）"),
    limit: int = Query(100, description="返回数量限制")
):
    """获取事件列表，支持时间范围和重要性筛选"""
    db = get_db()
    
    query = (
        "SELECT id, timestamp, title, location, importance, source_url, description "
        "FROM events WHERE 1=1"
    )
    params = []
    
    if start_time is not None:
        query += " AND timestamp >= ?"
        params.append(start_time)
    
    if end_time is not None:
        query += " AND timestamp <= ?"
        params.append(end_time)
    
    if min_importance is not None:
        query += " AND importance >= ?"
        params.append(min_importance)
    
    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)
    
    result = db.execute(query, params).fetchall()
    
    events = []
    for row in result:
        events.append(Event(
            id=row[0],
            timestamp=row[1],
            title=row[2],
            location=row[3],
            importance=row[4],
            source_url=row[5],
            description=row[6]
        ))
    
    return events


@router.get("/{event_id}", response_model=Event)
async def get_event(event_id: str):
    """获取单个事件详情"""
    db = get_db()
    result = db.execute(
        "SELECT id, timestamp, title, location, importance, source_url, description FROM events WHERE id = ?",
        [event_id],
    ).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return Event(
        id=result[0],
        timestamp=result[1],
        title=result[2],
        location=result[3],
        importance=result[4],
        source_url=result[5],
        description=result[6]
    )


@router.post("", response_model=Event)
async def create_event(event: EventCreate):
    """创建新事件"""
    db = get_db()
    event_id = str(uuid.uuid4())
    
    ts = _now_ms()
    db.execute("""
        INSERT INTO events (id, timestamp, title, location, importance, source_url, description, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        event_id,
        event.timestamp,
        event.title,
        event.location,
        event.importance,
        event.source_url,
        event.description,
        ts,
    ])
    
    db.commit()
    
    return Event(id=event_id, **event.dict())


@router.put("/{event_id}", response_model=Event)
async def update_event(event_id: str, event: EventCreate):
    """更新事件"""
    db = get_db()
    
    # 检查事件是否存在
    result = db.execute("SELECT id FROM events WHERE id = ?", [event_id]).fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Event not found")
    
    db.execute("""
        UPDATE events 
        SET timestamp = ?, title = ?, location = ?, importance = ?, source_url = ?, description = ?, updated_at = ?
        WHERE id = ?
    """, [
        event.timestamp,
        event.title,
        event.location,
        event.importance,
        event.source_url,
        event.description,
        _now_ms(),
        event_id
    ])
    
    db.commit()
    
    return Event(id=event_id, **event.dict())


@router.delete("/{event_id}")
async def delete_event(event_id: str):
    """删除事件"""
    db = get_db()
    
    # 检查事件是否存在
    result = db.execute("SELECT id FROM events WHERE id = ?", [event_id]).fetchone()
    if not result:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # 删除关联关系
    db.execute("DELETE FROM relations WHERE event_id = ?", [event_id])
    # 删除事件
    db.execute("DELETE FROM events WHERE id = ?", [event_id])
    
    db.commit()
    
    return {"message": "Event deleted successfully"}