#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多段文本独立处理模块
确保不同区域的文本保持独立，避免提取和翻译混乱
"""

import threading
import time
from typing import List, Dict, Tuple, Optional
from PIL import Image
import numpy as np


class TextRegion:
    """文本区域数据类"""
    
    def __init__(self, bbox: Tuple[int, int, int, int], text: str = "", 
                 confidence: float = 0.0, translation: str = ""):
        self.bbox = bbox  # (x1, y1, x2, y2)
        self.text = text
        self.confidence = confidence
        self.translation = translation
        self.processed = False
    
    @property
    def area(self):
        """计算区域面积"""
        return (self.bbox[2] - self.bbox[0]) * (self.bbox[3] - self.bbox[1])
    
    @property
    def center(self):
        """计算区域中心点"""
        x = (self.bbox[0] + self.bbox[2]) / 2
        y = (self.bbox[1] + self.bbox[3]) / 2
        return (x, y)


class MultiTextProcessor:
    """多段文本独立处理器"""
    
    def __init__(self, easyocr_service=None, ollama_service=None, 
                 image_preprocessor=None, aliyun_ocr_service=None):
        self.easyocr_service = easyocr_service
        self.ollama_service = ollama_service
        self.image_preprocessor = image_preprocessor
        self.aliyun_ocr_service = aliyun_ocr_service
        # 处理参数
        self.min_region_area = 200  # 最小处理区域面积
        self.max_regions_per_batch = 5  # 每批最大处理区域数
        self.region_padding = 5  # 区域裁剪时的边距
        
    def process_multi_text_image(self, image: Image.Image, 
                                processing_mode: str = "hybrid") -> List[TextRegion]:
        """
        处理包含多段文本的图像
        
        Args:
            image: 输入图像
            processing_mode: 处理模式
                - "ocr_only": 仅使用OCR
                - "ollama_only": 仅使用Ollama整图识别
                - "hybrid": 混合模式（推荐）
                - "region_ollama": 区域分割+Ollama识别
               - "aliyun_ocr": 使用阿里云OCR识别
                
        Returns:
            List[TextRegion]: 处理后的文本区域列表
        """
        if processing_mode == "ocr_only":
            return self._process_ocr_only(image)
        elif processing_mode == "ollama_only":
            return self._process_ollama_only(image)
        elif processing_mode == "region_ollama":
            return self._process_region_ollama(image)
        elif processing_mode == "aliyun_ocr":
            return self._process_aliyun_ocr(image)
        else:  # hybrid
            return self._process_hybrid(image)
    def _process_aliyun_ocr(self, image: Image.Image) -> List[TextRegion]:
        """使用阿里云OCR识别图片"""
        regions = []
        if not self.aliyun_ocr_service:
            return regions
        try:
            ocr_results = self.aliyun_ocr_service.recognize_image(image)
            for result in ocr_results:
                if len(result) >= 2:
                    bbox_points = result[0]
                    text = result[1]
                    confidence = result[2] if len(result) > 2 else 0.0
                    x_coords = [point[0] for point in bbox_points]
                    y_coords = [point[1] for point in bbox_points]
                    x1, x2 = min(x_coords), max(x_coords)
                    y1, y2 = min(y_coords), max(y_coords)
                    bbox = (int(x1), int(y1), int(x2), int(y2))
                    region = TextRegion(bbox, text, confidence)
                    regions.append(region)
            return regions
        except Exception as e:
            print(f"❌ MultiTextProcessor Aliyun OCR处理失败: {e}")
            print(f"🔍 错误类型: {type(e).__name__}")
            import traceback
            print(f"🔍 完整错误堆栈:")
            traceback.print_exc()
            
            # 检查服务是否存在
            if not self.aliyun_ocr_service:
                print(f"❌ aliyun_ocr_service 为 None")
            else:
                print(f"✅ aliyun_ocr_service 存在: {type(self.aliyun_ocr_service)}")
                
            return regions
    
    def _process_ocr_only(self, image: Image.Image) -> List[TextRegion]:
        """使用OCR独立识别每个区域"""
        regions = []
        
        if not self.easyocr_service:
            return regions
        
        try:
            # 使用EasyOCR识别
            ocr_results = self.easyocr_service.recognize_image(image)
            
            for result in ocr_results:
                if len(result) >= 2:
                    bbox_points = result[0]
                    text = result[1]
                    confidence = result[2] if len(result) > 2 else 0.0
                    
                    # 计算边界框
                    x_coords = [point[0] for point in bbox_points]
                    y_coords = [point[1] for point in bbox_points]
                    
                    x1, x2 = min(x_coords), max(x_coords)
                    y1, y2 = min(y_coords), max(y_coords)
                    bbox = (int(x1), int(y1), int(x2), int(y2))
                    
                    # 创建文本区域
                    region = TextRegion(bbox, text, confidence)
                    regions.append(region)
                    
            return regions
            
        except Exception as e:
            print(f"OCR处理失败: {e}")
            return regions
    
    def _process_ollama_only(self, image: Image.Image) -> List[TextRegion]:
        """使用Ollama整图识别（存在混合风险）"""
        regions = []
        
        if not self.ollama_service:
            return regions
            
        try:
            # 使用Ollama识别整图
            prompt = ("请识别图片中的所有文字内容。"
                     "如果有多段文字，请用换行符分隔每一段。"
                     "保持原始的文字顺序和布局。")
            
            result, error = self.ollama_service.recognize_image(image, prompt)
            
            if result and not error:
                # 将结果按行分割
                lines = [line.strip() for line in result.split('\n') if line.strip()]
                
                # 为每行创建一个虚拟区域（无法确定具体位置）
                image_width, image_height = image.size
                line_height = image_height // max(len(lines), 1)
                
                for i, line in enumerate(lines):
                    # 创建虚拟边界框
                    bbox = (0, i * line_height, image_width, (i + 1) * line_height)
                    region = TextRegion(bbox, line, 1.0)
                    regions.append(region)
                    
            return regions
            
        except Exception as e:
            print(f"Ollama处理失败: {e}")
            return regions
    
    def _process_region_ollama(self, image: Image.Image) -> List[TextRegion]:
        """区域分割 + Ollama独立识别（推荐用于高精度）"""
        regions = []
        
        if not self.image_preprocessor or not self.ollama_service:
            return self._process_ocr_only(image)
        
        try:
            # 1. 检测文本区域
            text_boxes = self.image_preprocessor._detect_text_regions(image)
            
            if not text_boxes:
                return self._process_ollama_only(image)
            
            print(f"检测到 {len(text_boxes)} 个文本区域，开始独立处理...")
            
            # 2. 对每个区域进行独立的Ollama识别
            for i, (x, y, w, h) in enumerate(text_boxes):
                try:
                    # 扩展区域边界以确保完整文字
                    x1 = max(0, x - self.region_padding)
                    y1 = max(0, y - self.region_padding)
                    x2 = min(image.width, x + w + self.region_padding)
                    y2 = min(image.height, y + h + self.region_padding)
                    
                    # 裁剪区域
                    region_image = image.crop((x1, y1, x2, y2))
                    
                    # 检查区域大小
                    region_area = (x2 - x1) * (y2 - y1)
                    if region_area < self.min_region_area:
                        continue
                    
                    # 使用Ollama识别单个区域
                    prompt = ("请识别这个文字区域中的文本内容。"
                             "只输出文字内容，不要添加任何说明。")
                    
                    result, error = self.ollama_service.recognize_image(region_image, prompt)
                    
                    if result and not error:
                        result = result.strip()
                        if result:
                            bbox = (x1, y1, x2, y2)
                            region = TextRegion(bbox, result, 1.0)
                            regions.append(region)
                            print(f"区域 {i+1}: '{result[:30]}...'")
                    else:
                        print(f"区域 {i+1} 识别失败: {error}")
                        
                except Exception as e:
                    print(f"区域 {i+1} 处理异常: {e}")
                    continue
            
            return regions
            
        except Exception as e:
            print(f"区域分割处理失败: {e}")
            return self._process_ocr_only(image)
    
    def _process_hybrid(self, image: Image.Image) -> List[TextRegion]:
        """混合模式：OCR定位 + Ollama验证"""
        regions = []
        
        try:
            # 1. 先用OCR获取精确坐标
            ocr_regions = self._process_ocr_only(image)
            
            if not ocr_regions:
                # OCR失败时回退到Ollama整图
                return self._process_ollama_only(image)
            
            # 2. 对较大的区域使用Ollama进行二次识别验证
            for region in ocr_regions:
                if region.area > 500:  # 较大区域才使用Ollama验证
                    try:
                        # 裁剪区域图像
                        x1, y1, x2, y2 = region.bbox
                        region_image = image.crop((x1, y1, x2, y2))
                        
                        # 使用Ollama重新识别
                        prompt = "请识别这个区域中的文字，只输出文字内容。"
                        ollama_result, error = self.ollama_service.recognize_image(
                            region_image, prompt)
                        
                        if ollama_result and not error:
                            ollama_result = ollama_result.strip()
                            # 如果Ollama结果更完整，使用Ollama结果
                            if len(ollama_result) > len(region.text):
                                region.text = ollama_result
                                region.confidence = 1.0
                                
                    except Exception as e:
                        print(f"混合模式Ollama验证失败: {e}")
                        # 失败时保持OCR结果
                        pass
                
                regions.append(region)
            
            return regions
            
        except Exception as e:
            print(f"混合模式处理失败: {e}")
            return self._process_ocr_only(image)
    
    def translate_regions(self, regions: List[TextRegion], 
                         batch_translate: bool = True) -> List[TextRegion]:
        """
        翻译文本区域
        
        Args:
            regions: 文本区域列表
            batch_translate: 是否批量翻译
            
        Returns:
            List[TextRegion]: 翻译后的区域列表
        """
        if not self.ollama_service or not regions:
            return regions
        
        if batch_translate:
            return self._batch_translate_regions(regions)
        else:
            return self._individual_translate_regions(regions)
    
    def _individual_translate_regions(self, regions: List[TextRegion]) -> List[TextRegion]:
        """独立翻译每个区域"""
        for region in regions:
            if region.text:
                try:
                    translation, error = self.ollama_service.translate_text(region.text)
                    if translation and not error:
                        region.translation = translation
                    else:
                        region.translation = region.text  # 翻译失败时保持原文
                except Exception as e:
                    print(f"翻译失败: {e}")
                    region.translation = region.text
        
        return regions
    
    def _batch_translate_regions(self, regions: List[TextRegion]) -> List[TextRegion]:
        """批量翻译区域（保持顺序对应）"""
        try:
            # 收集所有文本
            texts = []
            valid_regions = []
            
            for region in regions:
                if region.text.strip():
                    texts.append(region.text)
                    valid_regions.append(region)
            
            if not texts:
                return regions
            
            # 构造批量翻译文本（使用分隔符）
            batch_text = " |SEPARATOR| ".join(texts)
            
            # 批量翻译
            translation, error = self.ollama_service.translate_text(
                batch_text + "\n\n请将以上用 |SEPARATOR| 分隔的多段文本分别翻译，"
                "在翻译结果中保持相同的分隔符。"
            )
            
            if translation and not error:
                # 分割翻译结果
                translated_parts = translation.split("|SEPARATOR|")
                
                # 分配翻译结果
                for i, region in enumerate(valid_regions):
                    if i < len(translated_parts):
                        region.translation = translated_parts[i].strip()
                    else:
                        region.translation = region.text
            else:
                # 批量翻译失败，回退到独立翻译
                return self._individual_translate_regions(regions)
                
        except Exception as e:
            print(f"批量翻译失败，回退到独立翻译: {e}")
            return self._individual_translate_regions(regions)
        
        return regions
    
    def get_processing_summary(self, regions: List[TextRegion]) -> Dict:
        """获取处理摘要"""
        return {
            'total_regions': len(regions),
            'processed_regions': sum(1 for r in regions if r.text),
            'translated_regions': sum(1 for r in regions if r.translation),
            'average_confidence': sum(r.confidence for r in regions) / len(regions) if regions else 0,
            'total_area_covered': sum(r.area for r in regions),
            'regions_info': [
                {
                    'bbox': r.bbox,
                    'text_length': len(r.text),
                    'translation_length': len(r.translation),
                    'confidence': r.confidence
                }
                for r in regions
            ]
        }