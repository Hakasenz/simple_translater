"""
Ollama服务管理器
自动启动/关闭 Ollama 服务进程
"""
import subprocess
import os
import signal
import time
import sys

class OllamaServiceManager:
    def __init__(self, ollama_exe_path='ollama', port=11434):
        self.ollama_exe_path = ollama_exe_path
        self.port = port
        self.process = None

    def is_running(self):
        """检查 Ollama 服务是否已运行"""
        import socket
        try:
            sock = socket.create_connection(('127.0.0.1', self.port), timeout=1)
            sock.close()
            return True
        except Exception:
            return False

    def start(self):
        """启动 Ollama 服务（如未运行）"""
        if self.is_running():
            return True
        try:
            # Windows下用shell=True启动后台服务
            self.process = subprocess.Popen(
                [self.ollama_exe_path, 'serve'],
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform.startswith('win') else 0
            )
            # 等待服务启动
            for _ in range(10):
                if self.is_running():
                    return True
                time.sleep(1)
            return self.is_running()
        except Exception as e:
            print(f"启动Ollama服务失败: {e}")
            return False

    def stop(self):
        """关闭 Ollama 服务"""
        if self.process:
            try:
                if sys.platform.startswith('win'):
                    # Windows下关闭新控制台进程
                    os.kill(self.process.pid, signal.SIGTERM)
                else:
                    self.process.terminate()
                self.process = None
            except Exception as e:
                print(f"关闭Ollama服务失败: {e}")
        else:
            # 如果是外部已启动的服务，尝试用命令关闭
            try:
                import requests
                requests.post(f'http://127.0.0.1:{self.port}/shutdown')
            except Exception:
                pass

    def ensure_running(self):
        """确保服务已启动"""
        if not self.is_running():
            return self.start()
        return True

    def ensure_stopped(self):
        """确保服务已关闭"""
        self.stop()

# 用法示例：
if __name__ == "__main__":
    manager = OllamaServiceManager()
    print("启动Ollama服务...")
    manager.start()
    print("服务状态:", manager.is_running())
    input("按回车关闭服务...")
    manager.stop()
    print("服务已关闭")
