from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class EntityBase(BaseModel):
    name: str
    type: str  # person, country, organization
    birth_date: Optional[int] = None  # Unix timestamp 或自定义时间戳（支持 BC）
    death_date: Optional[int] = None
    bio: Optional[str] = None


class EntityCreate(EntityBase):
    pass


class Entity(EntityBase):
    id: str
    
    class Config:
        from_attributes = True


class EventBase(BaseModel):
    timestamp: int  # Unix timestamp 或自定义时间戳
    title: str
    location: Optional[str] = None
    importance: int = 5  # 0-10
    source_url: Optional[str] = None
    description: Optional[str] = None


class EventCreate(EventBase):
    pass


class Event(EventBase):
    id: str
    
    class Config:
        from_attributes = True


class RelationBase(BaseModel):
    event_id: str
    entity_id: str
    role: Optional[str] = None  # 如：发起者、参与者、受害者


class RelationCreate(RelationBase):
    pass


class Relation(RelationBase):
    id: str
    
    class Config:
        from_attributes = True
