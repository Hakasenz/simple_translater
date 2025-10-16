#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama服务管理模块
功能：启动ollama服务，使用qwen2.5vl:7b模型进行图像识别
"""

import subprocess
import requests
import base64
import json
import time
import io
from PIL import Image


class OllamaService:
    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model_name = "qwen2.5vl:7b"
        self.service_process = None
        
    def check_ollama_installed(self):
        """检查ollama是否已安装"""
        try:
            result = subprocess.run(['ollama', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def start_ollama_service(self):
        """启动ollama服务"""
        try:
            # 检查服务是否已经运行
            if self.is_service_running():
                print("Ollama服务已经在运行")
                return True
            
            print("正在启动Ollama服务...")
            # 启动ollama serve
            self.service_process = subprocess.Popen(['ollama', 'serve'], 
                                                  stdout=subprocess.PIPE, 
                                                  stderr=subprocess.PIPE)
            
            # 等待服务启动
            max_wait = 30  # 最多等待30秒
            for i in range(max_wait):
                if self.is_service_running():
                    print("Ollama服务启动成功")
                    return True
                time.sleep(1)
                print(f"等待服务启动... ({i+1}/{max_wait})")
            
            print("Ollama服务启动超时")
            return False
            
        except Exception as e:
            print(f"启动Ollama服务失败: {e}")
            return False
    
    def is_service_running(self):
        """检查ollama服务是否运行"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def check_model_available(self):
        """检查qwen2.5vl:7b模型是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                models = response.json().get('models', [])
                for model in models:
                    if model.get('name', '').startswith(self.model_name):
                        return True
            return False
        except Exception as e:
            print(f"检查模型失败: {e}")
            return False
    
    def pull_model(self, progress_callback=None):
        """拉取qwen2.5vl:7b模型"""
        try:
            print(f"正在拉取模型 {self.model_name}...")
            if progress_callback:
                progress_callback("正在拉取模型，请耐心等待...")
            
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": self.model_name},
                stream=True,
                timeout=1800  # 30分钟超时
            )
            
            if response.status_code == 200:
                # 处理流式响应
                for line in response.iter_lines():
                    if line:
                        try:
                            data = json.loads(line.decode('utf-8'))
                            status = data.get('status', '')
                            if progress_callback:
                                progress_callback(f"模型下载: {status}")
                            print(f"模型下载进度: {status}")
                            
                            # 检查是否完成
                            if data.get('status') == 'success':
                                print("模型下载完成")
                                if progress_callback:
                                    progress_callback("模型下载完成")
                                return True
                        except json.JSONDecodeError:
                            continue
            
            return False
            
        except Exception as e:
            print(f"拉取模型失败: {e}")
            if progress_callback:
                progress_callback(f"模型拉取失败: {e}")
            return False
    
    def optimize_image_for_ollama(self, image):
        """为Ollama识别优化图像"""
        try:
            # 转换为RGB模式
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # 获取当前尺寸
            width, height = image.size
            total_pixels = width * height
            
            # 如果图像太大，进行适度缩放以提高处理速度
            # 保持文字清晰的同时减少处理时间
            max_pixels = 800 * 600  # 48万像素上限
            
            if total_pixels > max_pixels:
                # 计算缩放比例
                scale_factor = (max_pixels / total_pixels) ** 0.5
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                
                # 使用高质量重采样
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                print(f"Ollama优化: {width}x{height} → {new_width}x{new_height}")
            
            return image
            
        except Exception as e:
            print(f"图像优化失败: {str(e)}")
            return image  # 返回原图

    def image_to_base64(self, image):
        """将PIL图像转换为base64编码"""
        try:
            # 先进行Ollama优化
            optimized_image = self.optimize_image_for_ollama(image)
            
            # 将图像保存到字节流
            buffer = io.BytesIO()
            optimized_image.save(buffer, format='JPEG', quality=85)
            buffer.seek(0)
            
            # 转换为base64
            image_base64 = base64.b64encode(buffer.read()).decode('utf-8')
            
            # 输出优化信息
            file_size_kb = len(image_base64) * 3 / 4 / 1024  # base64大概是原文件的4/3
            print(f"图像编码完成，传输大小: {file_size_kb:.1f}KB")
            
            return image_base64
            
        except Exception as e:
            print(f"图像转换失败: {e}")
            return None
    
    def translate_text(self, text, model_name="huihui_ai/qwen2.5-1m-abliterated:7b"):
        """使用指定模型翻译文本"""
        try:
            print(f"正在使用{model_name}翻译文本...")
            
            # 构造翻译请求 - 确保只返回翻译结果，控制长度
            prompt = f"请将以下内容翻译成中文，要求：1)只返回翻译结果，不要解释 2)保持简洁，避免冗长 3)如果原文很长，可以总结要点翻译：\n{text}"
            
            payload = {
                "model": model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # 更低的随机性，确保一致性
                    "top_p": 0.8,        # 减少候选范围
                    "top_k": 20,         # 进一步限制候选
                    "repeat_penalty": 1.0,  # 不惩罚重复
                    "num_ctx": 2048,
                    "num_predict": 512   # 减少预测长度，避免冗长回复
                }
            }
            
            # 发送翻译请求
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=60  # 1分钟超时
            )
            
            if response.status_code == 200:
                result = response.json()
                translated_text = result.get('response', '').strip()
                
                if translated_text:
                    # 清理可能的多余内容
                    cleaned_text = self._clean_translation_result(translated_text)
                    print(f"翻译成功，结果长度: {len(cleaned_text)}")
                    return cleaned_text, None
                else:
                    return None, "翻译结果为空"
            else:
                return None, f"翻译请求失败: HTTP {response.status_code}"
                
        except requests.exceptions.Timeout:
            return None, "翻译请求超时"
        except Exception as e:
            print(f"翻译过程出错: {e}")
            return None, str(e)

    def _clean_translation_result(self, text):
        """清理翻译结果，移除可能的多余内容"""
        # 移除常见的AI回复前缀
        prefixes_to_remove = [
            "翻译结果：",
            "翻译如下：",
            "中文翻译：",
            "翻译：",
            "答案：",
            "结果：",
            "译文：",
            "翻译内容：",
            "中文：",
            "Translation:",
            "Result:",
        ]
        
        cleaned = text.strip()
        
        for prefix in prefixes_to_remove:
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix):].strip()
                break
        
        # 移除引号包围
        if (cleaned.startswith('"') and cleaned.endswith('"')) or \
           (cleaned.startswith("'") and cleaned.endswith("'")):
            cleaned = cleaned[1:-1].strip()
        
        # 移除可能的解释性后缀（如果包含解释）
        lines = cleaned.split('\n')
        if len(lines) > 1:
            # 如果有多行，通常第一行是翻译结果
            first_line = lines[0].strip()
            if first_line and not first_line.startswith("这是") and not first_line.startswith("以上"):
                cleaned = first_line
        
        # 长度控制 - 如果翻译结果过长，进行智能截断
        if len(cleaned) > 200:  # 超过200字符的翻译结果
            # 尝试在句号处截断
            sentences = cleaned.split('。')
            if len(sentences) > 1 and len(sentences[0]) < 150:
                cleaned = sentences[0] + '。'
            else:
                # 直接截断并添加省略号
                cleaned = cleaned[:180] + "..."
            print(f"[DEBUG] 翻译结果过长，已截断到 {len(cleaned)} 字符")
        
        return cleaned

    def recognize_image(self, image, prompt="请识别这张图片中的所有文字内容，按照原始布局输出。"):
        """使用qwen2.5vl:7b模型识别图像"""
        try:
            # 转换图像为base64
            image_base64 = self.image_to_base64(image)
            if not image_base64:
                return None, "图像转换失败"
            
            print("正在调用Ollama进行图像识别...")
            
            # 构造API请求 - 添加性能优化参数
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "images": [image_base64],
                "stream": False,
                "options": {
                    "temperature": 0.1,  # 降低随机性，提高一致性和速度
                    "top_p": 0.9,       # 减少候选词范围
                    "top_k": 20,        # 限制每步的候选数量
                    "repeat_penalty": 1.0,  # 不惩罚重复，减少计算
                    "num_ctx": 2048,    # 减少上下文长度，提高速度
                    "num_predict": 512  # 限制输出长度，加快生成
                }
            }
            
            # 发送请求
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120  # 2分钟超时
            )
            
            if response.status_code == 200:
                result = response.json()
                text_result = result.get('response', '').strip()
                
                if text_result:
                    print(f"Ollama识别成功，文字长度: {len(text_result)}")
                    return text_result, None
                else:
                    return None, "模型返回空结果"
            else:
                error_msg = f"API请求失败: {response.status_code}"
                print(error_msg)
                return None, error_msg
                
        except requests.exceptions.Timeout:
            return None, "请求超时，模型响应时间过长"
        except Exception as e:
            error_msg = f"图像识别失败: {str(e)}"
            print(error_msg)
            return None, error_msg
    
    def ensure_service_ready(self, progress_callback=None):
        """确保ollama服务和模型准备就绪"""
        # 检查ollama是否安装
        if not self.check_ollama_installed():
            return False, "Ollama未安装。请先安装Ollama: https://ollama.ai"
        
        # 启动服务
        if not self.start_ollama_service():
            return False, "Ollama服务启动失败"
        
        # 检查模型
        if not self.check_model_available():
            if progress_callback:
                progress_callback("模型不存在，正在下载...")
            
            if not self.pull_model(progress_callback):
                return False, "模型下载失败"
        
        return True, "服务准备就绪"
    
    def stop_service(self):
        """停止ollama服务"""
        if self.service_process:
            try:
                self.service_process.terminate()
                self.service_process.wait(timeout=5)
                print("Ollama服务已停止")
            except:
                try:
                    self.service_process.kill()
                except:
                    pass
            finally:
                self.service_process = None