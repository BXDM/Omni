"""
手动执行一次 Omni 本地 DuckDB 与远程 MySQL（omni_cloud）双向同步。

用法（在 backend 目录下）:
    python -m scripts.sync_omni_mysql
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

from app.sync_mysql import run_startup_sync  # noqa: E402


def main():
    ok = run_startup_sync()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
