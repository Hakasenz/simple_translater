#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
截图和OCR处理模块
处理屏幕截图和文字识别功能
"""

import numpy as np
import pyautogui
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import easyocr
import sys
import os

# 添加src目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processors.image_preprocessor import ImagePreprocessor


class ScreenCapture:
    def __init__(self, languages=['ch_sim', 'en']):
        """初始化OCR读取器"""
        self.ocr_reader = easyocr.Reader(languages)
        self.enable_smart_preprocessing = True  # 启用智能预处理
        self.image_processor = ImagePreprocessor()  # 初始化图像处理器
    
    def capture_screenshot(self, x, y, width, height):
        """截取指定区域的屏幕"""
        try:
            screenshot = pyautogui.screenshot(region=(x, y, width, height))
            return screenshot
        except Exception as e:
            raise Exception(f"截图失败: {str(e)}")
    
    def extract_text(self, image):
        """使用EasyOCR提取文字 - 优化版本，解决文字碎片化问题"""
        try:
            # 图像预处理提高识别准确性
            processed_image = self._preprocess_image(image)
            
            # 将PIL图像转换为numpy数组
            image_array = np.array(processed_image)
            
            # 针对正规字体和混合语言优化的OCR参数
            results = self.ocr_reader.readtext(
                image_array,
                width_ths=0.9,          # 提高宽度阈值，适合正规字体
                height_ths=0.9,         # 提高高度阈值，适合正规字体
                paragraph=True,         # 启用段落合并处理混合语言
                batch_size=1,           # 单批处理提高准确性
                allowlist=None,         # 不限制字符，支持混合语言
                blocklist=None,         # 不屏蔽字符
                detail=1,
                rotation_info=None,     # 不考虑旋转，正规字体通常不旋转
                text_threshold=0.7,     # 提高文字检测阈值，适合清晰字体
                low_text=0.4,          # 降低弱文字阈值，捕获更多正规字体
                link_threshold=0.4,     # 调整连接阈值，适合正规字体间距
                canvas_size=2560,       # 增加画布尺寸，提高大字体识别
                mag_ratio=1.5          # 适度放大，提高小字体识别
            )
            
            if not results:
                return ""
            
            # 智能文字过滤和合并
            filtered_results = []
            
            # 第一步：过滤噪声和低质量文字
            for result in results:
                # 处理不同格式的结果
                if len(result) == 3:
                    bbox, text, confidence = result
                elif len(result) == 2:
                    bbox, text = result
                    confidence = 1.0  # 如果没有置信度，设为1.0
                else:
                    continue
                    
                text = text.strip()
                if not text:
                    continue
                    
                # 针对正规字体的置信度策略
                if len(text) == 1:
                    # 单字符需要高置信度，但允许常见的中英文字符
                    if text.isalnum() or ord(text[0]) > 127:  # 字母数字或中文
                        min_confidence = 0.7  # 正规字体单字符要求更高置信度
                    else:
                        continue  # 过滤单个标点符号
                elif len(text) == 2:
                    min_confidence = 0.6  # 双字符要求较高置信度
                elif len(text) <= 5:
                    min_confidence = 0.4  # 短词组适中置信度
                else:
                    min_confidence = 0.2  # 长文本可以接受较低置信度
                
                # 额外的正规字体质量检查
                # 过滤明显不是文字的内容
                if any(char in text for char in '|_-=+[]{}()<>'):
                    if confidence < 0.8:  # 包含符号的需要更高置信度
                        continue
                
                if confidence >= min_confidence:
                    filtered_results.append((bbox, text, confidence))
            
            # 第二步：按位置排序和合并
            if not filtered_results:
                return ""
            
            # 按Y坐标排序（从上到下）
            try:
                filtered_results.sort(key=lambda x: (x[0][0][1] + x[0][2][1]) / 2)
            except (IndexError, TypeError):
                # 如果bbox格式不正确，使用简单排序
                filtered_results.sort(key=lambda x: x[0][0] if len(x[0]) > 0 else 0)
            
            # 合并同一行的文字
            lines = []
            current_line_items = []
            current_y_center = None
            line_height_threshold = 25  # 行间距阈值
            
            for bbox, text, confidence in filtered_results:
                try:
                    y_center = (bbox[0][1] + bbox[2][1]) / 2
                    x_left = bbox[0][0]
                except (IndexError, TypeError):
                    # 处理bbox格式问题
                    if isinstance(bbox, (list, tuple)) and len(bbox) > 0:
                        y_center = bbox[0] if isinstance(bbox[0], (int, float)) else 0
                        x_left = bbox[1] if len(bbox) > 1 and isinstance(bbox[1], (int, float)) else 0
                    else:
                        y_center = 0
                        x_left = 0
                
                # 判断是否是同一行
                if (current_y_center is None or 
                    abs(y_center - current_y_center) <= line_height_threshold):
                    
                    current_line_items.append((x_left, text, confidence))
                    current_y_center = y_center if current_y_center is None else current_y_center
                else:
                    # 处理完整的一行
                    if current_line_items:
                        # 按X坐标排序（从左到右）
                        current_line_items.sort(key=lambda x: x[0])
                        
                        # 智能合并文字块
                        line_text = self._merge_line_text(current_line_items)
                        if line_text:
                            lines.append(line_text)
                    
                    # 开始新的一行
                    current_line_items = [(x_left, text, confidence)]
                    current_y_center = y_center
            
            # 处理最后一行
            if current_line_items:
                current_line_items.sort(key=lambda x: x[0])
                line_text = self._merge_line_text(current_line_items)
                if line_text:
                    lines.append(line_text)
            
            # 最终文字清理
            final_text = '\n'.join(lines)
            return final_text.strip()
            
        except Exception as e:
            raise Exception(f"OCR识别失败: {str(e)}")
    
    def _merge_line_text(self, line_items):
        """智能合并一行中的文字块"""
        if not line_items:
            return ""
        
        if len(line_items) == 1:
            return line_items[0][1]  # 只有一个文字块，直接返回
        
        merged_text = []
        prev_x = None
        
        for x_pos, text, confidence in line_items:
            if prev_x is not None:
                # 计算文字块间距
                gap = x_pos - prev_x
                
                # 根据间距决定是否添加空格
                if gap > 20:  # 如果间距较大，添加空格
                    merged_text.append(' ')
            
            merged_text.append(text)
            prev_x = x_pos + len(text) * 10  # 估算文字宽度
        
        result = ''.join(merged_text)
        
        # 清理多余的空格
        result = ' '.join(result.split())
        
        return result
    
    def _preprocess_image(self, image):
        """针对正规字体和混合语言的图像预处理优化"""
        try:
            # 1. 智能缩放 - 针对正规字体优化
            width, height = image.size
            if height < 40:  # 字体太小，放大2.5倍
                scale_factor = 2.5
            elif height < 60:  # 字体较小，放大1.8倍
                scale_factor = 1.8
            else:
                scale_factor = 1.0
                
            if scale_factor > 1.0:
                new_size = (int(width * scale_factor), int(height * scale_factor))
                image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # 2. 转换为灰度图
            if image.mode != 'L':
                image = image.convert('L')
            
            # 3. 针对正规字体的对比度优化
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.8)  # 更强的对比度增强，适合正规字体
            
            # 4. 适度锐化 - 正规字体边缘更清晰
            image = image.filter(ImageFilter.UnsharpMask(radius=1, percent=120, threshold=3))
            
            # 5. 智能背景处理
            img_array = np.array(image)
            avg_brightness = np.mean(img_array)
            
            # 更精确的背景判断
            if avg_brightness < 100:  # 明显的深色背景
                image = ImageOps.invert(image)
            elif avg_brightness < 140:  # 中等亮度，可能需要增强
                # 增强亮度
                enhancer = ImageEnhance.Brightness(image)
                image = enhancer.enhance(1.3)
            
            # 6. 轻度去噪 - 保持正规字体清晰度
            # 使用高斯模糊的轻量版本去除噪点
            try:
                image = image.filter(ImageFilter.GaussianBlur(radius=0.3))
            except:
                pass  # 如果滤镜失败，继续使用原图
            
            return image
        except Exception as e:
            print(f"图像预处理警告: {e}")
            # 如果预处理失败，返回原图
            return image
    
    def extract_text_with_smart_crop(self, image):
        """使用智能切割的文字识别"""
        try:
            if self.enable_smart_preprocessing:
                # 使用智能预处理和切割
                processed_image, processing_info = self.image_processor.preprocess_with_text_detection(
                    image, enable_smart_crop=True
                )
                
                # 如果应用了切割，记录信息
                if processing_info.get('crop_applied'):
                    print(f"智能切割: 检测到 {processing_info['text_regions_found']} 个文字区域")
                    print(f"尺寸变化: {processing_info['original_size']} -> {processing_info['final_size']}")
                
            else:
                # 使用传统预处理
                processed_image = self._preprocess_image(image)
            
            # 执行OCR识别
            image_array = np.array(processed_image)
            
            results = self.ocr_reader.readtext(
                image_array,
                width_ths=0.9,
                height_ths=0.9,
                paragraph=True,
                batch_size=1,
                allowlist=None,
                blocklist=None,
                detail=1,
                rotation_info=None,
                text_threshold=0.7,
                low_text=0.4,
                link_threshold=0.4,
                canvas_size=2560,
                mag_ratio=1.5
            )
            
            # 处理识别结果
            return self._process_ocr_results(results)
            
        except Exception as e:
            # 如果智能识别失败，回退到标准识别
            print(f"智能识别失败，使用标准识别: {e}")
            return self.extract_text(image)
    
    def set_smart_preprocessing(self, enabled):
        """设置是否启用智能预处理"""
        self.enable_smart_preprocessing = enabled
    
    def _process_ocr_results(self, results):
        """处理OCR识别结果的通用方法"""
        if not results:
            return ""
        
        # 按照y坐标排序，组织成行
        filtered_results = []
        
        for result in results:
            if len(result) == 3:
                bbox, text, confidence = result
            elif len(result) == 2:
                bbox, text = result
                confidence = 1.0
            else:
                continue
                
            text = text.strip()
            if not text:
                continue
                
            # 置信度过滤
            if len(text) == 1:
                if text.isalnum() or ord(text[0]) > 127:
                    if confidence < 0.3:
                        continue
                else:
                    if confidence < 0.5:
                        continue
            else:
                if confidence < 0.4:
                    continue
            
            filtered_results.append((bbox, text, confidence))
        
        if not filtered_results:
            return ""
        
        # 按y坐标排序并组织成行
        lines = []
        current_line_items = []
        current_y_center = None
        
        for bbox, text, confidence in filtered_results:
            y_center = (bbox[0][1] + bbox[2][1]) / 2
            x_left = min(point[0] for point in bbox)
            
            if current_y_center is None:
                current_y_center = y_center
                current_line_items = [(x_left, text, confidence)]
            else:
                y_diff = abs(y_center - current_y_center)
                
                if y_diff <= 15:
                    current_line_items.append((x_left, text, confidence))
                else:
                    if current_line_items:
                        current_line_items.sort(key=lambda x: x[0])
                        line_text = self._merge_line_text(current_line_items)
                        if line_text:
                            lines.append(line_text)
                    
                    current_line_items = [(x_left, text, confidence)]
                    current_y_center = y_center
        
        # 处理最后一行
        if current_line_items:
            current_line_items.sort(key=lambda x: x[0])
            line_text = self._merge_line_text(current_line_items)
            if line_text:
                lines.append(line_text)
        
        final_text = '\n'.join(lines)
        return final_text.strip()
    
    def update_languages(self, languages):
        """更新OCR语言设置"""
        self.ocr_reader = easyocr.Reader(languages)
    
    def recognize_image(self, image):
        """识别图像中的文字 - 兼容 MultiTextProcessor 接口"""
        try:
            # 将PIL图像转换为numpy数组
            if hasattr(image, 'convert'):
                image_array = np.array(image.convert('RGB'))
            else:
                image_array = np.array(image)
            
            # 使用EasyOCR进行文字识别
            results = self.ocr_reader.readtext(
                image_array,
                width_ths=0.7,
                height_ths=0.7,
                paragraph=False,  # 不合并段落，保持独立区域
                detail=1,  # 返回详细信息包括边界框
                batch_size=1
            )
            
            return results
        except Exception as e:
            print(f"OCR识别错误: {str(e)}")
            return []