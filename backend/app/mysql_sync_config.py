"""
远程 MySQL 连接配置。

默认与 StockAnalysis 项目中 sync_duckdb.MySQLConfig 的主机/账号一致，
数据库名使用独立库 omni_cloud（勿与 stock_data 混用）。

可通过环境变量覆盖：OMNI_MYSQL_HOST、OMNI_MYSQL_PORT、OMNI_MYSQL_USER、
OMNI_MYSQL_PASSWORD、OMNI_MYSQL_DATABASE。
"""
import os


def get_mysql_config():
    return {
        "host": os.environ.get("OMNI_MYSQL_HOST", "193.112.98.90"),
        "port": int(os.environ.get("OMNI_MYSQL_PORT", "3306")),
        "user": os.environ.get("OMNI_MYSQL_USER", "bxdm"),
        "password": os.environ.get("OMNI_MYSQL_PASSWORD", "agsj2735"),
        "database": os.environ.get("OMNI_MYSQL_DATABASE", "omni_cloud"),
        "charset": "utf8mb4",
    }
