"""
Omni 本地 DuckDB 与远程 MySQL（omni_cloud）双向同步。

启动时调用：缺失行互相同步；同一主键若双方内容不同，以 updated_at 较大的一方为准。
表顺序：entities -> events -> relations。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

import pymysql
from pymysql.cursors import DictCursor

from app.db import DB_PATH, get_db
from app.mysql_sync_config import get_mysql_config

logger = logging.getLogger(__name__)


def _connect_mysql(use_database: bool = True):
    c = get_mysql_config()
    kw = {
        "host": c["host"],
        "port": c["port"],
        "user": c["user"],
        "password": c["password"],
        "charset": c["charset"],
        "cursorclass": DictCursor,
    }
    if use_database:
        kw["database"] = c["database"]
    return pymysql.connect(**kw)


def ensure_duckdb_sync_columns():
    """为 DuckDB 表补充 updated_at（毫秒时间戳）。"""
    db = get_db()
    for table in ("entities", "events", "relations"):
        try:
            info = db.execute(f"PRAGMA table_info('{table}')").fetchall()
            cols = {row[1] for row in info}
            if "updated_at" not in cols:
                db.execute(f"ALTER TABLE {table} ADD COLUMN updated_at BIGINT DEFAULT 0")
                db.commit()
                logger.info("DuckDB: 已为 %s 添加 updated_at", table)
        except Exception as e:
            logger.warning("DuckDB 迁移 %s.updated_at: %s", table, e)


def ensure_mysql_schema():
    """在 MySQL 中创建库表（若不存在）。"""
    c = get_mysql_config()
    conn = _connect_mysql(use_database=False)
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{c['database']}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()

    conn = _connect_mysql(use_database=True)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS entities (
                    id VARCHAR(64) PRIMARY KEY,
                    name VARCHAR(512) NOT NULL,
                    type VARCHAR(64) NOT NULL,
                    birth_date BIGINT,
                    death_date BIGINT,
                    bio TEXT,
                    updated_at BIGINT NOT NULL DEFAULT 0,
                    KEY idx_entities_updated (updated_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id VARCHAR(64) PRIMARY KEY,
                    timestamp BIGINT NOT NULL,
                    title VARCHAR(1024) NOT NULL,
                    location VARCHAR(512),
                    importance INTEGER DEFAULT 5,
                    source_url VARCHAR(2048),
                    description TEXT,
                    updated_at BIGINT NOT NULL DEFAULT 0,
                    KEY idx_events_updated (updated_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS relations (
                    id VARCHAR(64) PRIMARY KEY,
                    event_id VARCHAR(64) NOT NULL,
                    entity_id VARCHAR(64) NOT NULL,
                    role VARCHAR(256),
                    updated_at BIGINT NOT NULL DEFAULT 0,
                    KEY idx_rel_event (event_id),
                    KEY idx_rel_entity (entity_id),
                    KEY idx_rel_updated (updated_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
        conn.commit()
    finally:
        conn.close()


def _row_entities(fetchall) -> List[Dict[str, Any]]:
    out = []
    for row in fetchall:
        out.append(
            {
                "id": row[0],
                "name": row[1],
                "type": row[2],
                "birth_date": row[3],
                "death_date": row[4],
                "bio": row[5],
                "updated_at": int(row[6] or 0),
            }
        )
    return out


def _row_events(fetchall) -> List[Dict[str, Any]]:
    out = []
    for row in fetchall:
        out.append(
            {
                "id": row[0],
                "timestamp": row[1],
                "title": row[2],
                "location": row[3],
                "importance": row[4],
                "source_url": row[5],
                "description": row[6],
                "updated_at": int(row[7] or 0),
            }
        )
    return out


def _row_relations(fetchall) -> List[Dict[str, Any]]:
    out = []
    for row in fetchall:
        out.append(
            {
                "id": row[0],
                "event_id": row[1],
                "entity_id": row[2],
                "role": row[3],
                "updated_at": int(row[4] or 0),
            }
        )
    return out


def _load_local_entities(db) -> Dict[str, Dict[str, Any]]:
    r = db.execute(
        """
        SELECT id, name, type, birth_date, death_date, bio,
               COALESCE(updated_at, 0) AS updated_at
        FROM entities
        """
    ).fetchall()
    return {x["id"]: x for x in _row_entities(r)}


def _load_local_events(db) -> Dict[str, Dict[str, Any]]:
    r = db.execute(
        """
        SELECT id, timestamp, title, location, importance, source_url, description,
               COALESCE(updated_at, 0) AS updated_at
        FROM events
        """
    ).fetchall()
    return {x["id"]: x for x in _row_events(r)}


def _load_local_relations(db) -> Dict[str, Dict[str, Any]]:
    r = db.execute(
        """
        SELECT id, event_id, entity_id, role, COALESCE(updated_at, 0) AS updated_at
        FROM relations
        """
    ).fetchall()
    return {x["id"]: x for x in _row_relations(r)}


def _entity_tuple(d: Dict[str, Any]) -> Tuple:
    return (d["name"], d["type"], d["birth_date"], d["death_date"], d["bio"])


def _event_tuple(d: Dict[str, Any]) -> Tuple:
    return (
        d["timestamp"],
        d["title"],
        d["location"],
        d["importance"],
        d["source_url"],
        d["description"],
    )


def _relation_tuple(d: Dict[str, Any]) -> Tuple:
    return (d["event_id"], d["entity_id"], d["role"])


def _merge_entities(
    local: Dict[str, Dict[str, Any]], remote: Dict[str, Dict[str, Any]], db, mysql_conn
) -> Tuple[int, int, int]:
    """返回 (pull_count, push_count, merge_count)"""
    pull, push, merge = 0, 0, 0
    all_ids = set(local) | set(remote)
    for eid in all_ids:
        lo = local.get(eid)
        ro = remote.get(eid)
        if lo and not ro:
            with mysql_conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO entities (id, name, type, birth_date, death_date, bio, updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    ON DUPLICATE KEY UPDATE
                      name=VALUES(name), type=VALUES(type), birth_date=VALUES(birth_date),
                      death_date=VALUES(death_date), bio=VALUES(bio), updated_at=VALUES(updated_at)
                    """,
                    (
                        eid,
                        lo["name"],
                        lo["type"],
                        lo["birth_date"],
                        lo["death_date"],
                        lo["bio"],
                        lo["updated_at"],
                    ),
                )
            mysql_conn.commit()
            push += 1
        elif ro and not lo:
            db.execute(
                """
                INSERT INTO entities (id, name, type, birth_date, death_date, bio, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    eid,
                    ro["name"],
                    ro["type"],
                    ro["birth_date"],
                    ro["death_date"],
                    ro["bio"],
                    ro["updated_at"],
                ],
            )
            db.commit()
            pull += 1
        elif lo and ro:
            if _entity_tuple(lo) == _entity_tuple(ro) and lo["updated_at"] == ro["updated_at"]:
                continue
            if ro["updated_at"] > lo["updated_at"]:
                db.execute(
                    """
                    UPDATE entities SET name=?, type=?, birth_date=?, death_date=?, bio=?, updated_at=?
                    WHERE id=?
                    """,
                    [
                        ro["name"],
                        ro["type"],
                        ro["birth_date"],
                        ro["death_date"],
                        ro["bio"],
                        ro["updated_at"],
                        eid,
                    ],
                )
                db.commit()
                pull += 1
                merge += 1
            elif lo["updated_at"] > ro["updated_at"]:
                with mysql_conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE entities SET name=%s, type=%s, birth_date=%s, death_date=%s, bio=%s, updated_at=%s
                        WHERE id=%s
                        """,
                        (
                            lo["name"],
                            lo["type"],
                            lo["birth_date"],
                            lo["death_date"],
                            lo["bio"],
                            lo["updated_at"],
                            eid,
                        ),
                    )
                mysql_conn.commit()
                push += 1
                merge += 1
            else:
                # updated_at 相同但内容不一致：以云端为准
                if _entity_tuple(lo) != _entity_tuple(ro):
                    db.execute(
                        """
                        UPDATE entities SET name=?, type=?, birth_date=?, death_date=?, bio=?, updated_at=?
                        WHERE id=?
                        """,
                        [
                            ro["name"],
                            ro["type"],
                            ro["birth_date"],
                            ro["death_date"],
                            ro["bio"],
                            ro["updated_at"],
                            eid,
                        ],
                    )
                    db.commit()
                    pull += 1
                    merge += 1
    return pull, push, merge


def _merge_events(
    local: Dict[str, Dict[str, Any]], remote: Dict[str, Dict[str, Any]], db, mysql_conn
) -> Tuple[int, int, int]:
    pull, push, merge = 0, 0, 0
    all_ids = set(local) | set(remote)
    for eid in all_ids:
        lo = local.get(eid)
        ro = remote.get(eid)
        if lo and not ro:
            with mysql_conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO events (id, timestamp, title, location, importance, source_url, description, updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    ON DUPLICATE KEY UPDATE
                      timestamp=VALUES(timestamp), title=VALUES(title), location=VALUES(location),
                      importance=VALUES(importance), source_url=VALUES(source_url), description=VALUES(description),
                      updated_at=VALUES(updated_at)
                    """,
                    (
                        eid,
                        lo["timestamp"],
                        lo["title"],
                        lo["location"],
                        lo["importance"],
                        lo["source_url"],
                        lo["description"],
                        lo["updated_at"],
                    ),
                )
            mysql_conn.commit()
            push += 1
        elif ro and not lo:
            db.execute(
                """
                INSERT INTO events (id, timestamp, title, location, importance, source_url, description, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    eid,
                    ro["timestamp"],
                    ro["title"],
                    ro["location"],
                    ro["importance"],
                    ro["source_url"],
                    ro["description"],
                    ro["updated_at"],
                ],
            )
            db.commit()
            pull += 1
        elif lo and ro:
            if _event_tuple(lo) == _event_tuple(ro) and lo["updated_at"] == ro["updated_at"]:
                continue
            if ro["updated_at"] > lo["updated_at"]:
                db.execute(
                    """
                    UPDATE events SET timestamp=?, title=?, location=?, importance=?, source_url=?, description=?, updated_at=?
                    WHERE id=?
                    """,
                    [
                        ro["timestamp"],
                        ro["title"],
                        ro["location"],
                        ro["importance"],
                        ro["source_url"],
                        ro["description"],
                        ro["updated_at"],
                        eid,
                    ],
                )
                db.commit()
                pull += 1
                merge += 1
            elif lo["updated_at"] > ro["updated_at"]:
                with mysql_conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE events SET timestamp=%s, title=%s, location=%s, importance=%s, source_url=%s, description=%s, updated_at=%s
                        WHERE id=%s
                        """,
                        (
                            lo["timestamp"],
                            lo["title"],
                            lo["location"],
                            lo["importance"],
                            lo["source_url"],
                            lo["description"],
                            lo["updated_at"],
                            eid,
                        ),
                    )
                mysql_conn.commit()
                push += 1
                merge += 1
            else:
                if _event_tuple(lo) != _event_tuple(ro):
                    db.execute(
                        """
                        UPDATE events SET timestamp=?, title=?, location=?, importance=?, source_url=?, description=?, updated_at=?
                        WHERE id=?
                        """,
                        [
                            ro["timestamp"],
                            ro["title"],
                            ro["location"],
                            ro["importance"],
                            ro["source_url"],
                            ro["description"],
                            ro["updated_at"],
                            eid,
                        ],
                    )
                    db.commit()
                    pull += 1
                    merge += 1
    return pull, push, merge


def _merge_relations(
    local: Dict[str, Dict[str, Any]], remote: Dict[str, Dict[str, Any]], db, mysql_conn
) -> Tuple[int, int, int]:
    pull, push, merge = 0, 0, 0
    all_ids = set(local) | set(remote)
    for rid in all_ids:
        lo = local.get(rid)
        ro = remote.get(rid)
        if lo and not ro:
            with mysql_conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO relations (id, event_id, entity_id, role, updated_at)
                    VALUES (%s,%s,%s,%s,%s)
                    ON DUPLICATE KEY UPDATE
                      event_id=VALUES(event_id), entity_id=VALUES(entity_id), role=VALUES(role), updated_at=VALUES(updated_at)
                    """,
                    (rid, lo["event_id"], lo["entity_id"], lo["role"], lo["updated_at"]),
                )
            mysql_conn.commit()
            push += 1
        elif ro and not lo:
            db.execute(
                """
                INSERT INTO relations (id, event_id, entity_id, role, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [rid, ro["event_id"], ro["entity_id"], ro["role"], ro["updated_at"]],
            )
            db.commit()
            pull += 1
        elif lo and ro:
            if _relation_tuple(lo) == _relation_tuple(ro) and lo["updated_at"] == ro["updated_at"]:
                continue
            if ro["updated_at"] > lo["updated_at"]:
                db.execute(
                    """
                    UPDATE relations SET event_id=?, entity_id=?, role=?, updated_at=?
                    WHERE id=?
                    """,
                    [ro["event_id"], ro["entity_id"], ro["role"], ro["updated_at"], rid],
                )
                db.commit()
                pull += 1
                merge += 1
            elif lo["updated_at"] > ro["updated_at"]:
                with mysql_conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE relations SET event_id=%s, entity_id=%s, role=%s, updated_at=%s
                        WHERE id=%s
                        """,
                        (lo["event_id"], lo["entity_id"], lo["role"], lo["updated_at"], rid),
                    )
                mysql_conn.commit()
                push += 1
                merge += 1
            else:
                if _relation_tuple(lo) != _relation_tuple(ro):
                    db.execute(
                        """
                        UPDATE relations SET event_id=?, entity_id=?, role=?, updated_at=?
                        WHERE id=?
                        """,
                        [ro["event_id"], ro["entity_id"], ro["role"], ro["updated_at"], rid],
                    )
                    db.commit()
                    pull += 1
                    merge += 1
    return pull, push, merge


def _fetch_mysql_entities(conn) -> Dict[str, Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, name, type, birth_date, death_date, bio, updated_at FROM entities"
        )
        rows = cur.fetchall()
    out = {}
    for r in rows:
        out[r["id"]] = {
            "id": r["id"],
            "name": r["name"],
            "type": r["type"],
            "birth_date": r["birth_date"],
            "death_date": r["death_date"],
            "bio": r["bio"],
            "updated_at": int(r["updated_at"] or 0),
        }
    return out


def _fetch_mysql_events(conn) -> Dict[str, Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, timestamp, title, location, importance, source_url, description, updated_at FROM events"
        )
        rows = cur.fetchall()
    out = {}
    for r in rows:
        out[r["id"]] = {
            "id": r["id"],
            "timestamp": r["timestamp"],
            "title": r["title"],
            "location": r["location"],
            "importance": r["importance"],
            "source_url": r["source_url"],
            "description": r["description"],
            "updated_at": int(r["updated_at"] or 0),
        }
    return out


def _fetch_mysql_relations(conn) -> Dict[str, Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute("SELECT id, event_id, entity_id, role, updated_at FROM relations")
        rows = cur.fetchall()
    out = {}
    for r in rows:
        out[r["id"]] = {
            "id": r["id"],
            "event_id": r["event_id"],
            "entity_id": r["entity_id"],
            "role": r["role"],
            "updated_at": int(r["updated_at"] or 0),
        }
    return out


def run_startup_sync() -> bool:
    """
    执行一次双向同步。失败时返回 False（不抛异常，便于启动脚本继续）。
    """
    if not DB_PATH.exists():
        logger.info("DuckDB 不存在，跳过 MySQL 同步: %s", DB_PATH)
        return True

    try:
        ensure_duckdb_sync_columns()
        ensure_mysql_schema()
    except Exception as e:
        logger.warning("MySQL 同步准备失败（将跳过后续同步）: %s", e)
        reset_global_db_connection_after_sync()
        return False

    mysql_conn = None
    try:
        mysql_conn = _connect_mysql(use_database=True)
        db = get_db()

        le = _load_local_entities(db)
        re = _fetch_mysql_entities(mysql_conn)
        p1, u1, m1 = _merge_entities(le, re, db, mysql_conn)
        logger.info(
            "同步 entities: 从云端拉取 %s 条, 推送到云端 %s 条, 冲突合并 %s 条",
            p1,
            u1,
            m1,
        )

        lev = _load_local_events(db)
        rev = _fetch_mysql_events(mysql_conn)
        p2, u2, m2 = _merge_events(lev, rev, db, mysql_conn)
        logger.info(
            "同步 events: 从云端拉取 %s 条, 推送到云端 %s 条, 冲突合并 %s 条",
            p2,
            u2,
            m2,
        )

        lr = _load_local_relations(db)
        rr = _fetch_mysql_relations(mysql_conn)
        p3, u3, m3 = _merge_relations(lr, rr, db, mysql_conn)
        logger.info(
            "同步 relations: 从云端拉取 %s 条, 推送到云端 %s 条, 冲突合并 %s 条",
            p3,
            u3,
            m3,
        )

        return True
    except Exception as e:
        logger.warning("MySQL 双向同步失败: %s", e)
        return False
    finally:
        if mysql_conn:
            mysql_conn.close()
        reset_global_db_connection_after_sync()


def reset_global_db_connection_after_sync():
    """同步写入后关闭全局 DuckDB 连接，便于后续 uvicorn 进程重新打开。"""
    import app.db as db_mod

    if db_mod.conn is not None:
        try:
            db_mod.conn.close()
        except Exception:
            pass
        db_mod.conn = None
