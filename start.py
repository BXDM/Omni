"""
Omni 统一启动脚本
在一个窗口内同时启动前端和后端服务
关闭窗口时会自动清理所有相关进程
"""
import os
import sys
import time
import signal
import atexit
import subprocess
import threading
import socket
import re
from pathlib import Path

# Windows 下设置控制台编码为 UTF-8
if sys.platform == "win32":
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    except:
        pass

# 项目根目录
ROOT_DIR = Path(__file__).parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"

# 存储子进程
processes = []
threads = []

# 存储实际使用的端口
backend_port = 8000
frontend_port = 3000

# 存储实际使用的端口
backend_port = 8000
frontend_port = 3000


def is_port_in_use(port):
    """检查端口是否被占用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('127.0.0.1', port))
            return False
        except OSError:
            return True


def find_available_port(start_port, max_attempts=10):
    """查找可用端口，从 start_port 开始尝试"""
    for i in range(max_attempts):
        port = start_port + i
        if not is_port_in_use(port):
            return port
    return None


def find_available_port(start_port, max_attempts=10):
    """查找可用端口，从 start_port 开始尝试"""
    for i in range(max_attempts):
        port = start_port + i
        if not is_port_in_use(port):
            return port
    return None


def kill_process_on_port(port):
    """终止占用指定端口的进程（Windows）"""
    if sys.platform != "win32":
        return False
    
    try:
        # 使用 netstat 查找占用端口的进程
        result = subprocess.run(
            f'netstat -ano | findstr ":{port}"',
            shell=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            return False
        
        # 解析输出，提取 PID
        pids = set()
        for line in result.stdout.strip().split('\n'):
            parts = line.split()
            if len(parts) >= 5:
                try:
                    pid = int(parts[-1])
                    pids.add(pid)
                except ValueError:
                    continue
        
        # 终止所有找到的进程
        killed = False
        for pid in pids:
            try:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True,
                    timeout=2
                )
                killed = True
            except:
                pass
        
        if killed:
            time.sleep(1)  # 等待进程完全终止
        return killed
    except Exception:
        return False


def signal_handler(sig, frame):
    """处理关闭信号，清理所有进程"""
    print("\n\n正在关闭所有服务...")
    cleanup()
    sys.exit(0)


def cleanup():
    """清理所有子进程"""
    if not processes:
        return
    
    print("\n正在清理进程...")
    
    # 关闭所有子进程
    for process in processes:
        try:
            if process.poll() is None:  # 进程仍在运行
                if sys.platform == "win32":
                    # Windows: 使用 taskkill 强制终止进程树
                    try:
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                            capture_output=True,
                            timeout=2
                        )
                    except:
                        pass
                else:
                    # Linux/Mac: 优雅终止
                    try:
                        process.terminate()
                        process.wait(timeout=2)
                        if process.poll() is None:
                            process.kill()
                    except:
                        try:
                            process.kill()
                        except:
                            pass
        except Exception as e:
            pass  # 忽略清理错误
    
    # 清空进程列表
    processes.clear()
    
    # Windows 下额外清理：关闭可能残留的进程
    if sys.platform == "win32":
        try:
            # 清理占用端口的进程
            kill_process_on_port(3000)
            kill_process_on_port(8000)
        except:
            pass
    
    print("✅ 所有进程已关闭")


def cleanup_old_processes():
    """清理可能占用数据库的旧进程"""
    if sys.platform == "win32":
        try:
            # 查找可能占用数据库的 Python 进程
            result = subprocess.run(
                'tasklist /FI "IMAGENAME eq python.exe" /FO CSV',
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.strip().split('\n')
                # 跳过标题行
                if len(lines) > 1:
                    print("⚠️  检测到其他 Python 进程正在运行")
                    print("   如果数据库被占用，请手动关闭相关进程")
        except:
            pass


def check_dependencies():
    """检查依赖是否已安装"""
    print("检查依赖...")
    cleanup_old_processes()
    
    # 检查 Python 依赖
    try:
        import fastapi
        import duckdb
        import uvicorn
    except ImportError:
        print("❌ Python 依赖未安装，正在安装...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(BACKEND_DIR / "requirements.txt")],
            check=True
        )
        print("✅ Python 依赖安装完成")
    
    # 检查 Node.js 是否安装
    try:
        if sys.platform == "win32":
            # Windows 上使用 shell=True 和完整命令
            result = subprocess.run(
                "npm --version",
                shell=True,
                capture_output=True,
                check=True,
                text=True,
                timeout=10
            )
        else:
            result = subprocess.run(
                ["npm", "--version"],
                capture_output=True,
                check=True,
                text=True,
                timeout=10
            )
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        print("❌ Node.js 未安装或无法访问，请先安装 Node.js: https://nodejs.org/")
        print(f"   错误详情: {e}")
        sys.exit(1)
    
    # 检查 Node.js 依赖
    node_modules = FRONTEND_DIR / "node_modules"
    package_json = FRONTEND_DIR / "package.json"
    
    # 检查 package.json 是否存在
    if not package_json.exists():
        print("⚠️  警告: frontend/package.json 不存在，跳过 Node.js 依赖检查")
        return
    
    # 检查是否需要安装依赖（node_modules 不存在或为空）
    if not node_modules.exists() or not any(node_modules.iterdir()):
        print("❌ Node.js 依赖未安装，正在安装...")
        try:
            if sys.platform == "win32":
                # Windows 上使用 shell=True
                result = subprocess.run(
                    "npm install",
                    cwd=str(FRONTEND_DIR),
                    shell=True,
                    check=True,
                    timeout=300,  # 5 分钟超时
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
            else:
                result = subprocess.run(
                    ["npm", "install"],
                    cwd=str(FRONTEND_DIR),
                    check=True,
                    timeout=300,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
            print("✅ Node.js 依赖安装完成")
        except subprocess.CalledProcessError as e:
            print(f"❌ Node.js 依赖安装失败")
            if e.stdout:
                print(f"   输出: {e.stdout[:200]}")
            if e.stderr:
                print(f"   错误: {e.stderr[:200]}")
            print(f"   请手动运行: cd frontend && npm install")
            sys.exit(1)
        except subprocess.TimeoutExpired:
            print("❌ Node.js 依赖安装超时（超过 5 分钟）")
            print(f"   请手动运行: cd frontend && npm install")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Node.js 依赖安装失败: {e}")
            print(f"   请手动运行: cd frontend && npm install")
            sys.exit(1)
    
    # 检查数据库是否初始化
    db_path = BACKEND_DIR / "data" / "omni.duckdb"
    if not db_path.exists():
        print("❌ 数据库未初始化，正在初始化...")
        subprocess.run(
            [sys.executable, "-m", "scripts.init_sample_data"],
            cwd=BACKEND_DIR,
            check=True
        )
        print("✅ 数据库初始化完成")


def start_backend():
    """启动后端服务"""
    global backend_port
    print("🚀 启动后端服务 (FastAPI)...")
    
    # 查找可用端口
    backend_port = find_available_port(8000)
    if backend_port is None:
        print("❌ 无法找到可用端口（已尝试 8000-8009）")
        return False
    
    if backend_port != 8000:
        print(f"⚠️  端口 8000 已被占用，使用端口 {backend_port}")
    
    try:
        # 启动 uvicorn（不切换目录，使用 cwd 参数）
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", str(backend_port)],
            cwd=BACKEND_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
        )
        
        processes.append(process)
        
        # 实时输出后端日志
        error_lines = []
        def log_backend():
            try:
                for line in process.stdout:
                    if line:
                        line_stripped = line.rstrip()
                        print(f"[后端] {line_stripped}")
                        # 检测端口冲突错误
                        if "10048" in line or "address already in use" in line.lower() or "bind" in line.lower():
                            error_lines.append(line_stripped)
            except:
                pass
        
        thread = threading.Thread(target=log_backend, daemon=True)
        thread.start()
        threads.append(thread)
        
        # 等待后端启动，检查是否有错误
        time.sleep(3)
        if process.poll() is not None:
            print("❌ 后端服务启动失败")
            if error_lines:
                print(f"   错误信息: {error_lines[-1]}")
            return False
        
        # 再次检查进程状态和端口
        time.sleep(1)
        if process.poll() is not None:
            print("❌ 后端服务启动失败（进程已退出）")
            return False
        
        print(f"✅ 后端服务已启动: http://localhost:{backend_port}")
        return True
            
    except Exception as e:
        print(f"❌ 启动后端失败: {e}")
        return False


def update_vite_config(backend_port):
    """动态更新 vite.config.js 中的后端代理端口"""
    vite_config_path = FRONTEND_DIR / "vite.config.js"
    if not vite_config_path.exists():
        return False
    
    try:
        # 读取配置文件
        with open(vite_config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换后端端口
        # 匹配 target: 'http://localhost:8000' 或 target: "http://localhost:8000"
        pattern = r"(target:\s*['\"])http://localhost:\d+(['\"])"
        replacement = f"\\1http://localhost:{backend_port}\\2"
        new_content = re.sub(pattern, replacement, content)
        
        # 如果替换成功，写回文件
        if new_content != content:
            with open(vite_config_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            return True
        return False
    except Exception as e:
        print(f"⚠️  无法更新 vite.config.js: {e}")
        return False


def start_frontend():
    """启动前端服务"""
    global frontend_port
    print("🚀 启动前端服务 (Vite)...")
    
    # 更新 vite 配置以使用正确的后端端口
    update_vite_config(backend_port)
    
    # 查找可用端口
    frontend_port = find_available_port(3000)
    if frontend_port is None:
        print("❌ 无法找到可用端口（已尝试 3000-3009）")
        return False
    
    if frontend_port != 3000:
        print(f"⚠️  端口 3000 已被占用，使用端口 {frontend_port}")
    
    try:
        # 启动 npm dev（不切换目录，使用 cwd 参数）
        # Windows 上使用 shell=True 时需要传递字符串
        # 通过环境变量传递端口
        env = os.environ.copy()
        env['VITE_PORT'] = str(frontend_port)
        
        if sys.platform == "win32":
            # 使用 --port 参数指定端口
            process = subprocess.Popen(
                f"npm run dev -- --port {frontend_port}",
                cwd=str(FRONTEND_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                shell=True,
                env=env,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            process = subprocess.Popen(
                ["npm", "run", "dev", "--", "--port", str(frontend_port)],
                cwd=str(FRONTEND_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                env=env
            )
        
        processes.append(process)
        
        # 实时输出前端日志
        def log_frontend():
            try:
                for line in process.stdout:
                    if line:
                        print(f"[前端] {line.rstrip()}")
            except:
                pass
        
        thread = threading.Thread(target=log_frontend, daemon=True)
        thread.start()
        threads.append(thread)
        
        # 等待前端启动
        time.sleep(5)
        # 在 Windows 上，shell 进程可能会退出，但实际服务仍在运行
        # 检查端口是否被占用来判断服务是否真的在运行
        if sys.platform == "win32":
            # Windows 上，shell 进程可能已退出，但服务仍在运行
            # 通过检查端口来判断服务是否真的在运行
            if is_port_in_use(frontend_port):
                print(f"✅ 前端服务已启动: http://localhost:{frontend_port}")
                return True
            else:
                print("❌ 前端服务启动失败（端口未被占用）")
                return False
        else:
            if process.poll() is None:
                print(f"✅ 前端服务已启动: http://localhost:{frontend_port}")
                return True
            else:
                print("❌ 前端服务启动失败")
                return False
            
    except Exception as e:
        print(f"❌ 启动前端失败: {e}")
        return False


def main():
    """主函数"""
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Windows 下的特殊处理
    if sys.platform == "win32":
        # 设置控制台标题
        try:
            os.system("title Omni - 历史事件对比分析系统")
        except:
            pass
        
        # Windows 下注册控制台关闭事件
        atexit.register(cleanup)
    
    print("=" * 60)
    print("  Omni - 历史事件对比分析系统")
    print("=" * 60)
    print()
    
    # 检查依赖
    check_dependencies()
    print()

    # 本地 DuckDB 与远程 MySQL（omni_cloud）双向对齐；失败不阻断启动
    sys.path.insert(0, str(BACKEND_DIR))
    try:
        import logging as _logging

        _logging.basicConfig(level=_logging.INFO, format="%(message)s")
        from app.sync_mysql import run_startup_sync

        if run_startup_sync():
            print("☁️  已与云端 MySQL 完成数据对齐（库名 omni_cloud，见 OMNI_MYSQL_*）")
        else:
            print("⚠️  云端 MySQL 同步跳过或失败（可检查网络与账号权限）")
    except Exception as _e:
        print(f"⚠️  云端同步异常: {_e}")
    print()
    
    # 启动后端
    backend_success = start_backend()
    
    if not backend_success:
        print("\n❌ 后端服务启动失败，无法继续启动前端服务")
        cleanup()
        sys.exit(1)
    
    # 等待后端启动后再启动前端
    time.sleep(2)
    
    # 启动前端
    frontend_success = start_frontend()
    
    if not frontend_success:
        print("\n❌ 前端服务启动失败")
        cleanup()
        sys.exit(1)
    
    print()
    print("=" * 60)
    print("  服务已启动！")
    print(f"  前端: http://localhost:{frontend_port}")
    print(f"  后端 API: http://localhost:{backend_port}")
    print(f"  API 文档: http://localhost:{backend_port}/docs")
    print("=" * 60)
    print()
    print("按 Ctrl+C 关闭所有服务...")
    print()
    
    try:
        # 保持主线程运行，监控进程状态
        while True:
            time.sleep(2)
            # 检查进程是否还在运行
            # 在 Windows 上，对于使用 shell=True 的进程，需要检查端口而不是进程状态
            all_running = True
            for i, process in enumerate(processes):
                if sys.platform == "win32" and i == len(processes) - 1:
                    # 最后一个进程是前端，在 Windows 上使用 shell=True
                    # 检查端口是否被占用来判断服务是否运行
                    if not is_port_in_use(frontend_port):
                        print(f"⚠️  检测到前端服务已停止（端口 {frontend_port} 未被占用）")
                        all_running = False
                        break
                else:
                    # 后端进程或其他进程，直接检查进程状态
                    if process.poll() is not None:
                        print(f"⚠️  检测到进程已退出 (PID: {process.pid})")
                        all_running = False
                        break
            
            if not all_running:
                cleanup()
                return
    except KeyboardInterrupt:
        signal_handler(None, None)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        cleanup()
        sys.exit(1)
