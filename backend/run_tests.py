"""
运行测试的便捷脚本
"""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    backend_dir = Path(__file__).parent
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
        cwd=backend_dir
    )
    sys.exit(result.returncode)
