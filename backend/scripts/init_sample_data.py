"""
初始化示例数据脚本
包含：三国时期、拿破仑时期、二战等历史事件
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db import get_db, init_db
import uuid

# 时间戳辅助函数：将年份转换为时间戳（简化版，实际应该考虑 BC/AD）
def year_to_timestamp(year, is_bc=False):
    """将年份转换为时间戳（简化处理，实际应该更精确）
    使用 Unix 时间戳格式，但为了支持历史年份，我们使用自定义时间戳
    1970年1月1日 = 0，每年前进 31536000 秒（约365.25天）
    """
    if is_bc:
        # BC 年份用负数表示（公元前年份）
        return -year * 31536000
    else:
        # AD 年份，从 1970 年开始计算（Unix epoch）
        # 例如：179 AD -> (179 - 1970) * 31536000
        return (year - 1970) * 31536000


def init_sample_data():
    """初始化示例数据"""
    db = get_db()
    init_db()
    
    # 清空现有数据（可选）
    db.execute("DELETE FROM relations")
    db.execute("DELETE FROM events")
    db.execute("DELETE FROM entities")
    
    # 1. 创建实体（人物、国家、组织）
    entities_data = [
        {
            "id": str(uuid.uuid4()),
            "name": "司马懿",
            "type": "person",
            "birth_date": year_to_timestamp(179),
            "death_date": year_to_timestamp(251),
            "bio": "三国时期魏国权臣，西晋王朝的奠基人之一"
        },
        {
            "id": str(uuid.uuid4()),
            "name": "拿破仑·波拿巴",
            "type": "person",
            "birth_date": year_to_timestamp(1769),
            "death_date": year_to_timestamp(1821),
            "bio": "法国军事家、政治家，法兰西第一帝国皇帝"
        },
        {
            "id": str(uuid.uuid4()),
            "name": "魏国",
            "type": "country",
            "birth_date": year_to_timestamp(220),
            "death_date": year_to_timestamp(265),
            "bio": "三国时期的一个政权，由曹丕建立"
        },
        {
            "id": str(uuid.uuid4()),
            "name": "曹丕",
            "type": "person",
            "birth_date": year_to_timestamp(187),
            "death_date": year_to_timestamp(226),
            "bio": "魏国开国皇帝，曹操之子"
        },
        {
            "id": str(uuid.uuid4()),
            "name": "法兰西第一帝国",
            "type": "country",
            "birth_date": year_to_timestamp(1804),
            "death_date": year_to_timestamp(1815),
            "bio": "由拿破仑建立的法兰西帝国"
        }
    ]
    
    entity_ids = {}
    for entity in entities_data:
        entity_ids[entity["name"]] = entity["id"]
        db.execute("""
            INSERT INTO entities (id, name, type, birth_date, death_date, bio)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            entity["id"], entity["name"], entity["type"],
            entity["birth_date"], entity["death_date"], entity["bio"]
        ])
    
    # 2. 创建事件
    events_data = [
        {
            "id": str(uuid.uuid4()),
            "timestamp": year_to_timestamp(249),
            "title": "高平陵之变",
            "location": "洛阳",
            "importance": 9,
            "source_url": "https://zh.wikipedia.org/wiki/高平陵之变",
            "description": "司马懿发动政变，控制曹魏政权"
        },
        {
            "id": str(uuid.uuid4()),
            "timestamp": year_to_timestamp(1815),
            "title": "滑铁卢之战",
            "location": "滑铁卢（今比利时）",
            "importance": 10,
            "source_url": "https://zh.wikipedia.org/wiki/滑铁卢战役",
            "description": "拿破仑的最后一战，标志着拿破仑时代的结束"
        },
        {
            "id": str(uuid.uuid4()),
            "timestamp": year_to_timestamp(220),
            "title": "曹丕称帝",
            "location": "洛阳",
            "importance": 8,
            "source_url": "https://zh.wikipedia.org/wiki/曹丕",
            "description": "曹丕建立魏国，正式开启三国时代"
        },
        {
            "id": str(uuid.uuid4()),
            "timestamp": year_to_timestamp(1804),
            "title": "拿破仑加冕称帝",
            "location": "巴黎",
            "importance": 9,
            "source_url": "https://zh.wikipedia.org/wiki/拿破仑一世",
            "description": "拿破仑在巴黎圣母院加冕为法兰西第一帝国皇帝"
        },
        {
            "id": str(uuid.uuid4()),
            "timestamp": year_to_timestamp(1812),
            "title": "拿破仑入侵俄国",
            "location": "莫斯科",
            "importance": 9,
            "source_url": "https://zh.wikipedia.org/wiki/1812年俄法战争",
            "description": "拿破仑率军入侵俄国，最终以失败告终"
        }
    ]
    
    event_ids = {}
    for event in events_data:
        event_ids[event["title"]] = event["id"]
        db.execute("""
            INSERT INTO events (id, timestamp, title, location, importance, source_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            event["id"], event["timestamp"], event["title"],
            event["location"], event["importance"], event["source_url"], event["description"]
        ])
    
    # 3. 创建关联关系
    relations_data = [
        {
            "event_id": event_ids["高平陵之变"],
            "entity_id": entity_ids["司马懿"],
            "role": "发起者"
        },
        {
            "event_id": event_ids["滑铁卢之战"],
            "entity_id": entity_ids["拿破仑·波拿巴"],
            "role": "主要参与者"
        },
        {
            "event_id": event_ids["曹丕称帝"],
            "entity_id": entity_ids["魏国"],
            "role": "建立者"
        },
        {
            "event_id": event_ids["曹丕称帝"],
            "entity_id": entity_ids["曹丕"],
            "role": "发起者"
        },
        {
            "event_id": event_ids["拿破仑加冕称帝"],
            "entity_id": entity_ids["拿破仑·波拿巴"],
            "role": "主要参与者"
        },
        {
            "event_id": event_ids["拿破仑加冕称帝"],
            "entity_id": entity_ids["法兰西第一帝国"],
            "role": "建立者"
        },
        {
            "event_id": event_ids["拿破仑入侵俄国"],
            "entity_id": entity_ids["拿破仑·波拿巴"],
            "role": "发起者"
        }
    ]
    
    for relation in relations_data:
        db.execute("""
            INSERT INTO relations (id, event_id, entity_id, role)
            VALUES (?, ?, ?, ?)
        """, [
            str(uuid.uuid4()),
            relation["event_id"],
            relation["entity_id"],
            relation["role"]
        ])
    
    db.commit()
    print("示例数据初始化完成！")
    print(f"- 实体数量: {len(entities_data)}")
    print(f"- 事件数量: {len(events_data)}")
    print(f"- 关联关系: {len(relations_data)}")


if __name__ == "__main__":
    init_sample_data()
