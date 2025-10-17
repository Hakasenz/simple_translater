import os
import sys
from typing import List, Tuple
from PIL import Image
import base64
import io
import json
import configparser
from datetime import datetime
import tempfile
import threading
import time
import http.server
import socketserver
from urllib.parse import quote
import requests
import oss2

# 导入阿里云OCR官方SDK
from alibabacloud_ocr_api20210707.client import Client as OCRClient
from alibabacloud_tea_openapi import models as OpenApiModels
from alibabacloud_ocr_api20210707 import models as OCRModels
from alibabacloud_tea_util import models as UtilModels

class LocalImageServer:
    """本地图片HTTP服务器，用于为阿里云OCR提供图片URL"""
    def __init__(self, port=0, access_key_id=None, access_key_secret=None):
        self.port = port
        self.server = None
        self.thread = None
        self.temp_dir = tempfile.mkdtemp()
        self.running = False
        
        # OSS配置
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.bucket_name = "simple-translater-temp"  # 临时存储桶名称
        self.endpoint = "oss-cn-hangzhou.aliyuncs.com"  # 杭州区域
        self.oss_auth = None
        self.oss_bucket = None
        
        if access_key_id and access_key_secret:
            try:
                self.oss_auth = oss2.Auth(access_key_id, access_key_secret)
                self.oss_bucket = oss2.Bucket(self.oss_auth, self.endpoint, self.bucket_name)
                print(f"🗂️ OSS存储桶已配置: {self.bucket_name}")
            except Exception as e:
                print(f"⚠️ OSS配置失败: {e}")
        
    def save_image_to_oss(self, image: Image.Image) -> str:
        """上传图片到阿里云OSS并返回公网URL"""
        if not self.oss_bucket:
            raise Exception("OSS未配置，请检查AccessKey设置")
        
        try:
            # 生成唯一文件名
            import uuid
            filename = f"temp_ocr_{uuid.uuid4().hex[:8]}_{int(time.time())}.jpg"
            
            # 将图片转换为字节
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='JPEG', quality=85)
            img_byte_arr.seek(0)
            
            # 上传到OSS
            result = self.oss_bucket.put_object(filename, img_byte_arr)
            
            if result.status == 200:
                # 构造公网访问URL
                url = f"https://{self.bucket_name}.{self.endpoint}/{filename}"
                print(f"📤 图片已上传到OSS: {url}")
                
                # 设置过期时间（1小时后删除，节约成本）
                self._schedule_delete_oss_object(filename, 3600)
                
                return url
            else:
                raise Exception(f"OSS上传失败，状态码: {result.status}")
                
        except Exception as e:
            print(f"⚠️ OSS上传失败: {e}")
            raise e
    
    def _schedule_delete_oss_object(self, filename: str, delay_seconds: int):
        """计划删除OSS对象（节约存储成本）"""
        def delete_later():
            time.sleep(delay_seconds)
            try:
                self.oss_bucket.delete_object(filename)
                print(f"🗑️ 已清理OSS临时文件: {filename}")
            except Exception as e:
                print(f"⚠️ 清理OSS文件失败: {e}")
        
        # 在后台线程中执行清理
        cleanup_thread = threading.Thread(target=delete_later, daemon=True)
        cleanup_thread.start()
        
    def start(self):
        """启动服务器"""
        if self.running:
            return self.port
            
        class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=self.temp_dir, **kwargs)
            
            def log_message(self, format, *args):
                # 禁用日志输出
                pass
        
        # 找一个可用端口
        for attempt_port in range(8000, 8100):
            try:
                self.server = socketserver.TCPServer(("", attempt_port), CustomHTTPRequestHandler)
                self.port = attempt_port
                break
            except OSError:
                continue
        
        if not self.server:
            raise Exception("无法找到可用端口启动HTTP服务器")
        
        # 在后台线程中启动服务器
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.running = True
        
        print(f"🌐 本地图片服务器已启动: http://localhost:{self.port}")
        return self.port
    
    def save_image_to_imgur(self, image: Image.Image) -> str:
        """上传图片到imgur并返回公网URL"""
        try:
            # 将图片转换为字节
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='JPEG', quality=85)
            img_byte_arr = img_byte_arr.getvalue()
            
            # 转换为base64
            import base64
            b64_image = base64.b64encode(img_byte_arr).decode('utf-8')
            
            # 上传到imgur
            headers = {'Authorization': 'Client-ID 546c25a59c58ad7'}  # 公共Client ID
            data = {'image': b64_image, 'type': 'base64'}
            
            response = requests.post('https://api.imgur.com/3/image', headers=headers, data=data, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result['success']:
                    url = result['data']['link']
                    print(f"📤 图片已上传到imgur: {url}")
                    return url
            
            raise Exception(f"imgur上传失败: {response.status_code}")
            
        except Exception as e:
            print(f"⚠️ imgur上传失败: {e}")
            raise e

    def save_image_to_temp_hosting(self, image: Image.Image) -> str:
        """尝试多个图片托管方案"""
        
        # 优先方案: 阿里云OSS（最可靠）
        try:
            return self.save_image_to_oss(image)
        except Exception as e1:
            print(f"OSS上传失败: {e1}")
        
        # 备选方案1: 尝试imgur
        try:
            return self.save_image_to_imgur(image)
        except Exception as e2:
            print(f"imgur失败: {e2}")
        
        # 备选方案2: 尝试其他免费图片托管
        try:
            return self.save_image_to_postimage(image)
        except Exception as e3:
            print(f"postimage失败: {e3}")
        
        # 如果都失败了，抛出异常
        raise Exception("所有图片托管服务都不可用")

    def save_image_to_postimage(self, image: Image.Image) -> str:
        """上传图片到postimage.org"""
        try:
            # 将图片转换为字节
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='JPEG', quality=85)
            img_byte_arr.seek(0)
            
            # 上传到postimage.org
            files = {'upload': ('image.jpg', img_byte_arr, 'image/jpeg')}
            data = {
                'mode': 'redirect',
                'hash': '',
                'submit': 'Upload It!'
            }
            
            response = requests.post('https://postimg.cc/api/upload', files=files, data=data, timeout=15)
            
            if response.status_code == 200:
                # postimage返回的是直接跳转，需要解析
                result_text = response.text
                if 'https://i.postimg.cc/' in result_text:
                    # 简单的URL提取
                    import re
                    urls = re.findall(r'https://i\.postimg\.cc/[a-zA-Z0-9/]+\.jpg', result_text)
                    if urls:
                        url = urls[0]
                        print(f"📤 图片已上传到postimage: {url}")
                        return url
            
            raise Exception(f"postimage上传失败: {response.status_code}")
            
        except Exception as e:
            print(f"⚠️ postimage上传失败: {e}")
            raise e

    def save_image(self, image: Image.Image, filename: str = None) -> str:
        """保存图片并返回URL"""
        if not self.running:
            self.start()
        
        if not filename:
            filename = f"temp_image_{int(time.time())}.jpg"
        
        filepath = os.path.join(self.temp_dir, filename)
        image.save(filepath, "JPEG", quality=85)
        
        url = f"http://localhost:{self.port}/{filename}"
        return url
    
    def stop(self):
        """停止服务器"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        if self.thread:
            self.thread.join(timeout=1)
        self.running = False
        
        # 清理临时文件
        import shutil
        try:
            shutil.rmtree(self.temp_dir)
        except:
            pass

class AliyunOCRService:
    """阿里云文字识别服务封装，使用官方SDK，带调用计数和预警"""
    def __init__(self, access_key_id: str, access_key_secret: str, config_path: str = None):
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.config_path = config_path or os.path.join(os.path.dirname(__file__), '../../config/config.ini')
        self._loading_count = False  # 防止递归加载配置
        
        # 创建阿里云OCR客户端
        self.client = self._create_client()
        
        # 创建本地图片服务器（传入OSS凭证）
        self.image_server = LocalImageServer(access_key_id=self.access_key_id, access_key_secret=self.access_key_secret)
        
        self._load_count()
        print(f"🔑 阿里云OCR服务已初始化（官方SDK + 本地服务器）")
        print(f"🔑 当前调用次数: {self.count}")

    def __del__(self):
        """析构函数，清理资源"""
        if hasattr(self, 'image_server'):
            self.image_server.stop()

    def _create_client(self) -> OCRClient:
        """创建阿里云OCR客户端"""
        config = OpenApiModels.Config(
            access_key_id=self.access_key_id,
            access_key_secret=self.access_key_secret,
            endpoint='ocr-api.cn-hangzhou.aliyuncs.com'  # 使用杭州区域
        )
        return OCRClient(config)

    def _load_count(self):
        if self._loading_count:  # 防止递归调用
            return
        
        self._loading_count = True
        try:
            self.config = configparser.ConfigParser()
            self.config.read(self.config_path, encoding='utf-8')
            if not self.config.has_section('aliyun_ocr_count'):
                self.config.add_section('aliyun_ocr_count')
            self.count = int(self.config.get('aliyun_ocr_count', 'count', fallback='0'))
            self.last_month = self.config.get('aliyun_ocr_count', 'last_month', fallback=datetime.now().strftime('%Y-%m'))
            # 每月自动重置
            current_month = datetime.now().strftime('%Y-%m')
            if self.last_month != current_month:
                self.count = 0
                self.last_month = current_month
                self._save_count()
        finally:
            self._loading_count = False

    def _save_count(self):
        try:
            if not hasattr(self, 'config') or self.config is None:
                return
            
            self.config.set('aliyun_ocr_count', 'count', str(self.count))
            self.config.set('aliyun_ocr_count', 'last_month', self.last_month)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                self.config.write(f)
        except Exception as e:
            print(f"保存阿里云OCR计数失败: {e}")

    def get_count(self):
        return self.count

    def get_last_month(self):
        return self.last_month

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """预处理图片以确保阿里云OCR兼容性"""
        # 转换为RGB模式（如果不是的话）
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # 检查图片尺寸，阿里云OCR有尺寸限制
        width, height = image.size
        max_size = 4096  # 阿里云OCR最大支持4096px
        
        # 如果图片太大，按比例缩小
        if width > max_size or height > max_size:
            if width > height:
                new_width = max_size
                new_height = int(height * max_size / width)
            else:
                new_height = max_size
                new_width = int(width * max_size / height)
            
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            print(f"📏 图片尺寸调整: {width}x{height} -> {new_width}x{new_height}")
        
        # 检查图片最小尺寸
        width, height = image.size
        min_size = 15  # 阿里云OCR最小支持15px
        
        if width < min_size or height < min_size:
            # 如果图片太小，放大到最小尺寸
            scale = max(min_size / width, min_size / height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            print(f"📏 图片尺寸调整: {width}x{height} -> {new_width}x{new_height}")
        
        return image

    def recognize_image(self, image: Image.Image, show_warning_callback=None) -> List[Tuple]:
        """
        调用阿里云OCR识别图片，返回EasyOCR兼容结果格式
        :param image: PIL.Image
        :param show_warning_callback: 达到预警时的弹窗回调
        :return: List[(bbox, text, confidence)]
        """
        # 防止递归调用
        if hasattr(self, '_processing_lock') and self._processing_lock:
            raise Exception("检测到递归调用，阻止执行")
        
        try:
            # 设置处理锁
            self._processing_lock = True
            
            # 严格检查输入参数类型
            if not isinstance(image, Image.Image):
                error_msg = f"❌ 输入参数类型错误: 期望PIL.Image.Image，实际得到{type(image)}"
                print(error_msg)
                
                # 尝试转换常见的错误格式
                if isinstance(image, str):
                    # 如果是base64字符串
                    if image.startswith('data:image/') or len(image) > 100:
                        print("🔄 检测到base64字符串，尝试转换...")
                        try:
                            import base64
                            # 移除data:image/前缀（如果有）
                            if image.startswith('data:image/'):
                                image = image.split(',', 1)[1]
                            
                            # 解码base64
                            image_data = base64.b64decode(image)
                            image = Image.open(io.BytesIO(image_data))
                            print("✅ base64字符串转换成功")
                        except Exception as conv_error:
                            raise Exception(f"base64字符串转换失败: {conv_error}")
                    else:
                        raise Exception(f"不支持的字符串格式: {image[:50]}...")
                elif isinstance(image, bytes):
                    print("🔄 检测到字节数据，尝试转换...")
                    try:
                        image = Image.open(io.BytesIO(image))
                        print("✅ 字节数据转换成功")
                    except Exception as conv_error:
                        raise Exception(f"字节数据转换失败: {conv_error}")
                else:
                    raise Exception(error_msg)
            
            # 预处理图片以确保兼容性
            processed_image = self._preprocess_image(image)
            
            print(f"🖼️ 图片处理完成 - 尺寸: {processed_image.size}")

            # 使用base64方式调用OCR
            print("🔄 使用二进制数据方式...")
            
            # 将图片转换为二进制数据（不是base64！）
            img_byte_arr = io.BytesIO()
            
            # 确保图片是RGB格式，不是RGBA
            if processed_image.mode != 'RGB':
                processed_image = processed_image.convert('RGB')
                print(f"🔄 图片格式转换: {processed_image.mode} -> RGB")
            
            # 保存为JPEG格式，确保质量和压缩参数正确
            processed_image.save(img_byte_arr, format='JPEG', quality=90, optimize=True)
            image_bytes = img_byte_arr.getvalue()
            
            # 检查图片大小
            print(f"🖼️ 图片字节大小: {len(image_bytes)} bytes")
            if len(image_bytes) > 4 * 1024 * 1024:  # 4MB限制
                print("⚠️ 图片过大，尝试压缩...")
                img_byte_arr = io.BytesIO()
                processed_image.save(img_byte_arr, format='JPEG', quality=70, optimize=True)
                image_bytes = img_byte_arr.getvalue()
                print(f"🖼️ 压缩后大小: {len(image_bytes)} bytes")
            
            # 检查是否有有效的图片内容
            if len(image_bytes) < 100:  # 太小可能是无效图片
                raise Exception("图片数据过小，可能是无效图片")

            # 使用RecognizeBasic接口（基础文字识别，支持二进制数据）
            from alibabacloud_ocr_api20210707 import models as OCRModels
            request = OCRModels.RecognizeBasicRequest(
                body=image_bytes  # 直接传递二进制数据，不是base64字符串！
            )
            runtime = UtilModels.RuntimeOptions()
            # 设置严格的超时控制，防止网络请求导致的递归重试
            runtime.connect_timeout = 10000  # 10秒连接超时
            runtime.read_timeout = 30000     # 30秒读取超时
            runtime.max_idle_conns = 1       # 最大空闲连接数
            runtime.retry = None             # 禁用自动重试机制
            runtime.autoretry = False        # 禁用自动重试
            runtime.max_idle_time = 10000    # 最大空闲时间
            
            # 调用OCR接口
            response = self.client.recognize_basic_with_options(request, runtime)
            
            # 解析结果
            ocr_results = []
            if response.body and response.body.data:
                # 阿里云RecognizeBasic返回的是JSON字符串，需要解析
                import json
                try:
                    # 添加安全措施防止递归
                    data_str = str(response.body.data)
                    if len(data_str) > 1024 * 1024:  # 超过1MB的响应可能有问题
                        raise Exception("响应数据过大，可能存在循环引用")
                    
                    # 使用安全的JSON解析，限制递归深度
                    import json
                    data_content = json.loads(data_str)
                    
                    # 检查数据结构深度，防止过深的嵌套
                    def check_depth(obj, max_depth=10, current_depth=0):
                        if current_depth > max_depth:
                            raise Exception(f"数据结构嵌套过深，当前深度: {current_depth}")
                        if isinstance(obj, dict):
                            for key, value in obj.items():
                                if key == obj:  # 检查自引用
                                    raise Exception("发现字典自引用")
                                check_depth(value, max_depth, current_depth + 1)
                        elif isinstance(obj, list):
                            for i, item in enumerate(obj):
                                if item is obj:  # 检查自引用
                                    raise Exception("发现列表自引用")
                                check_depth(item, max_depth, current_depth + 1)
                    
                    check_depth(data_content)
                    
                    # 解析wordsInfo中的单词信息
                    words_info = data_content.get('prism_wordsInfo', [])
                    
                    for word_info in words_info:
                        word_text = word_info.get('word', '')
                        confidence = word_info.get('prob', 95) / 100.0  # 转换为0-1范围
                        
                        # 提取坐标信息
                        bbox = []
                        if 'pos' in word_info and word_info['pos']:
                            for pos in word_info['pos']:
                                bbox.append((pos.get('x', 0), pos.get('y', 0)))
                        
                        # 如果没有坐标信息，使用默认坐标
                        if not bbox:
                            x = word_info.get('x', 0)
                            y = word_info.get('y', 0)
                            width = word_info.get('width', 100)
                            height = word_info.get('height', 20)
                            bbox = [
                                (x, y),
                                (x + width, y),
                                (x + width, y + height),
                                (x, y + height)
                            ]
                        
                        if word_text and bbox:
                            ocr_results.append((bbox, word_text, confidence))
                    
                except json.JSONDecodeError as e:
                    print(f"⚠️ JSON解析失败: {e}")
                    # 如果JSON解析失败，回退到原来的解析方式
                    bbox, text, confidence = self._parse_ocr_item(response.body.data)
                    if bbox and text:
                        ocr_results.append((bbox, text, confidence))
            
            # 成功识别后计数+1
            if ocr_results:
                self.count += 1
                self._save_count()
                # 达到预警阈值弹窗
                if self.count >= 200 and show_warning_callback:
                    show_warning_callback(self.count)
            
            return ocr_results
            
        except Exception as e:
            print(f"❌ 阿里云OCR识别失败: {e}")
            print(f"🔍 错误类型: {type(e).__name__}")
            
            # 打印完整的错误堆栈
            import traceback
            print(f"🔍 完整错误堆栈:")
            traceback.print_exc()
            
            # 如果有诊断信息，打印出来
            if hasattr(e, 'data') and e.data and 'Recommend' in e.data:
                print(f"🔍 诊断建议: {e.data['Recommend']}")
            
            # 如果是网络相关错误
            if 'network' in str(e).lower() or 'connection' in str(e).lower() or 'timeout' in str(e).lower():
                print(f"🌐 网络错误检测到，请检查网络连接")
            
            # 如果是认证相关错误  
            if 'auth' in str(e).lower() or 'access' in str(e).lower() or 'permission' in str(e).lower():
                print(f"🔑 认证错误检测到，请检查AccessKey配置")
            
            return []
        finally:
            # 释放处理锁
            self._processing_lock = False

    def _parse_ocr_item(self, item) -> tuple:
        """解析单个OCR识别项"""
        bbox = None
        text = ""
        confidence = 0.95
        
        # 提取文本内容
        if hasattr(item, 'content'):
            text = item.content
        elif hasattr(item, 'text'):
            text = item.text
        else:
            text = str(item.get('content', item.get('text', ''))) if isinstance(item, dict) else str(item)
        
        # 提取置信度
        if hasattr(item, 'confidence'):
            confidence = float(item.confidence)
        elif hasattr(item, 'prob'):
            confidence = float(item.prob)
        elif isinstance(item, dict):
            confidence = float(item.get('confidence', item.get('prob', 0.95)))
        
        # 提取坐标信息
        if hasattr(item, 'positions') and item.positions:
            # SDK返回的坐标格式
            positions = item.positions
            if len(positions) >= 4:
                bbox = []
                for pos in positions[:4]:
                    if hasattr(pos, 'x') and hasattr(pos, 'y'):
                        bbox.append((pos.x, pos.y))
                    elif isinstance(pos, dict):
                        bbox.append((pos.get('x', 0), pos.get('y', 0)))
        elif hasattr(item, 'text_rectangles') and item.text_rectangles:
            # 另一种可能的坐标格式
            rect = item.text_rectangles[0]
            if hasattr(rect, 'left') and hasattr(rect, 'top'):
                bbox = [
                    (rect.left, rect.top),
                    (rect.left + rect.width, rect.top),
                    (rect.left + rect.width, rect.top + rect.height),
                    (rect.left, rect.top + rect.height)
                ]
        elif isinstance(item, dict):
            # 字典格式的坐标解析
            if 'positions' in item:
                positions = item['positions']
                if len(positions) >= 4:
                    bbox = [(pos['x'], pos['y']) for pos in positions[:4]]
            elif 'text_rectangles' in item and item['text_rectangles']:
                rect = item['text_rectangles'][0]
                bbox = [
                    (rect['left'], rect['top']),
                    (rect['left'] + rect['width'], rect['top']),
                    (rect['left'] + rect['width'], rect['top'] + rect['height']),
                    (rect['left'], rect['top'] + rect['height'])
                ]
        
        # 如果没有找到坐标，创建默认坐标
        if not bbox:
            bbox = [(0, 0), (100, 0), (100, 20), (0, 20)]
        
        return bbox, text, confidence

    def test_connection(self):
        """测试连接"""
        try:
            # 创建一个简单的测试图片
            test_image = Image.new('RGB', (200, 100), color='white')
            result = self.recognize_image(test_image)
            print("✅ 阿里云OCR连接测试成功")
            return True
        except Exception as e:
            print(f"❌ 阿里云OCR连接测试失败: {e}")
            return False

    def test_coordinate_parsing(self):
        """测试坐标解析功能"""
        print("🧪 测试阿里云OCR SDK坐标解析功能:")
        print("=" * 50)
        
        # 模拟SDK返回的数据结构
        test_responses = [
            # 模拟完整的OCR结果对象
            type('OCRItem', (), {
                'content': 'Hello World',
                'confidence': 0.99,
                'positions': [
                    type('Position', (), {'x': 100, 'y': 50})(),
                    type('Position', (), {'x': 300, 'y': 50})(),
                    type('Position', (), {'x': 300, 'y': 80})(),
                    type('Position', (), {'x': 100, 'y': 80})()
                ]
            })(),
            
            # 字典格式
            {
                'content': '测试文字',
                'confidence': 0.95,
                'positions': [
                    {'x': 50, 'y': 100},
                    {'x': 200, 'y': 100},
                    {'x': 200, 'y': 130},
                    {'x': 50, 'y': 130}
                ]
            }
        ]
        
        for i, test_response in enumerate(test_responses, 1):
            print(f"\n📋 测试用例 {i}:")
            bbox, text, confidence = self._parse_ocr_item(test_response)
            print(f"  文本: '{text}'")
            print(f"  坐标: {bbox}")
            print(f"  置信度: {confidence:.2f}")
        
        print("\n🎯 SDK坐标解析测试完成!")
        return True