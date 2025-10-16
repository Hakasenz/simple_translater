#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能图像预处理模块
包含文字区域检测、无用块过滤、智能切割等功能
"""

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw, ImageOps
import cv2


class ImagePreprocessor:
    """智能图像预处理器"""
    
    def __init__(self):
        self.min_text_area = 100  # 最小文字区域面积
        self.max_aspect_ratio = 10  # 最大宽高比（过长的区域可能不是文字）
        self.min_density = 0.1  # 最小像素密度（太稀疏的区域可能不是文字）
    
    def preprocess_with_text_detection(self, image, enable_smart_crop=True):
        """
        带文字检测的智能预处理
        
        Args:
            image (PIL.Image): 输入图像
            enable_smart_crop (bool): 是否启用智能切割
            
        Returns:
            PIL.Image: 处理后的图像
            dict: 处理信息
        """
        processing_info = {
            'original_size': image.size,
            'text_regions_found': 0,
            'crop_applied': False,
            'filters_applied': []
        }
        
        try:
            # 1. 基础预处理
            processed_image = self._basic_preprocess(image)
            processing_info['filters_applied'].append('basic_preprocess')
            
            # 2. 文字区域检测（如果启用智能切割）
            if enable_smart_crop:
                text_regions = self._detect_text_regions(processed_image)
                processing_info['text_regions_found'] = len(text_regions)
                
                if text_regions:
                    # 3. 智能切割：保留主要文字区域
                    cropped_image = self._smart_crop_text_regions(processed_image, text_regions)
                    if cropped_image:
                        processed_image = cropped_image
                        processing_info['crop_applied'] = True
                        processing_info['filters_applied'].append('smart_crop')
            
            # 4. 最终优化
            final_image = self._final_optimization(processed_image)
            processing_info['filters_applied'].append('final_optimization')
            processing_info['final_size'] = final_image.size
            
            return final_image, processing_info
            
        except Exception as e:
            print(f"智能预处理失败，使用基础处理: {e}")
            basic_image = self._basic_preprocess(image)
            processing_info['filters_applied'] = ['basic_preprocess_fallback']
            processing_info['final_size'] = basic_image.size
            return basic_image, processing_info
    
    def _basic_preprocess(self, image):
        """基础图像预处理"""
        # 智能缩放
        width, height = image.size
        if height < 40:
            scale_factor = 2.5
        elif height < 60:
            scale_factor = 1.8
        else:
            scale_factor = 1.0
            
        if scale_factor > 1.0:
            new_size = (int(width * scale_factor), int(height * scale_factor))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        # 转换为灰度
        if image.mode != 'L':
            image = image.convert('L')
        
        # 对比度增强
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.8)
        
        # 适度锐化
        image = image.filter(ImageFilter.UnsharpMask(radius=1, percent=120, threshold=3))
        
        # 智能背景处理
        img_array = np.array(image)
        avg_brightness = np.mean(img_array)
        
        if avg_brightness < 100:
            image = ImageOps.invert(image)
        elif avg_brightness < 140:
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(1.3)
        
        # 轻度去噪
        try:
            image = image.filter(ImageFilter.GaussianBlur(radius=0.3))
        except:
            pass
            
        return image
    
    def _detect_text_regions(self, image):
        """
        检测图像中的文字区域
        
        Args:
            image (PIL.Image): 输入图像
            
        Returns:
            list: 文字区域列表 [(x, y, w, h), ...]
        """
        try:
            # 转换为OpenCV格式（确保颜色空间正确）
            if image.mode == 'L':  # 灰度图
                gray = np.array(image)
            else:  # RGB或其他彩色图
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                opencv_image = np.array(image)
                # RGB转BGR，再转灰度
                opencv_image = cv2.cvtColor(opencv_image, cv2.COLOR_RGB2BGR)
                gray = cv2.cvtColor(opencv_image, cv2.COLOR_BGR2GRAY)
            
            # 使用MSER检测文字区域（兼容不同OpenCV版本）
            try:
                # 尝试使用带下划线的参数（新版本）
                mser = cv2.MSER_create(
                    _delta=5,
                    _min_area=50,
                    _max_area=14400,
                    _max_variation=0.25,
                    _min_diversity=0.2,
                    _max_evolution=200,
                    _area_threshold=1.01,
                    _min_margin=0.003,
                    _edge_blur_size=5
                )
            except TypeError:
                try:
                    # 尝试不带下划线的参数（旧版本）
                    mser = cv2.MSER_create(
                        delta=5,
                        min_area=50,
                        max_area=14400,
                        max_variation=0.25,
                        min_diversity=0.2,
                        max_evolution=200,
                        area_threshold=1.01,
                        min_margin=0.003,
                        edge_blur_size=5
                    )
                except TypeError:
                    # 使用默认参数
                    mser = cv2.MSER_create()
            
            regions, _ = mser.detectRegions(gray)
            
            # 转换为边界框
            text_boxes = []
            for region in regions:
                x, y, w, h = cv2.boundingRect(region.reshape(-1, 1, 2))
                
                # 过滤无效区域
                if self._is_valid_text_region(w, h, region):
                    text_boxes.append((x, y, w, h))
            
            # 合并重叠的区域
            merged_boxes = self._merge_overlapping_boxes(text_boxes)
            
            return merged_boxes
            
        except Exception as e:
            print(f"文字区域检测失败: {e}")
            return []
    
    def _is_valid_text_region(self, width, height, region):
        """
        判断是否为有效的文字区域
        
        Args:
            width (int): 区域宽度
            height (int): 区域高度  
            region (numpy.ndarray): 区域像素点
            
        Returns:
            bool: 是否为有效文字区域
        """
        # 1. 面积过滤
        area = width * height
        if area < self.min_text_area:
            return False
        
        # 2. 宽高比过滤
        aspect_ratio = max(width, height) / min(width, height)
        if aspect_ratio > self.max_aspect_ratio:
            return False
        
        # 3. 像素密度过滤
        region_area = len(region)
        bbox_area = width * height
        if bbox_area > 0:
            density = region_area / bbox_area
            if density < self.min_density:
                return False
        
        # 4. 尺寸合理性检查
        if width < 10 or height < 8:  # 太小的区域
            return False
        
        if width > 2000 or height > 500:  # 太大的区域可能不是文字
            return False
            
        return True
    
    def _merge_overlapping_boxes(self, boxes, overlap_threshold=0.3):
        """
        合并重叠的边界框
        
        Args:
            boxes (list): 边界框列表 [(x, y, w, h), ...]
            overlap_threshold (float): 重叠阈值
            
        Returns:
            list: 合并后的边界框列表
        """
        if not boxes:
            return []
        
        # 按x坐标排序
        boxes = sorted(boxes, key=lambda x: x[0])
        merged = []
        
        for box in boxes:
            x, y, w, h = box
            
            # 检查与已有框的重叠
            merged_with_existing = False
            for i, (mx, my, mw, mh) in enumerate(merged):
                # 计算重叠面积
                overlap_x = max(0, min(x + w, mx + mw) - max(x, mx))
                overlap_y = max(0, min(y + h, my + mh) - max(y, my))
                overlap_area = overlap_x * overlap_y
                
                box_area = w * h
                merged_area = mw * mh
                
                # 如果重叠比例超过阈值，合并
                if overlap_area / min(box_area, merged_area) > overlap_threshold:
                    # 扩展已有框
                    new_x = min(x, mx)
                    new_y = min(y, my)
                    new_w = max(x + w, mx + mw) - new_x
                    new_h = max(y + h, my + mh) - new_y
                    merged[i] = (new_x, new_y, new_w, new_h)
                    merged_with_existing = True
                    break
            
            if not merged_with_existing:
                merged.append(box)
        
        return merged
    
    def _smart_crop_text_regions(self, image, text_regions):
        """
        智能切割：保留主要文字区域
        
        Args:
            image (PIL.Image): 输入图像
            text_regions (list): 文字区域列表
            
        Returns:
            PIL.Image: 切割后的图像，如果没有合适区域则返回None
        """
        if not text_regions:
            return None
        
        width, height = image.size
        
        # 1. 计算所有文字区域的总边界框
        min_x = min(x for x, y, w, h in text_regions)
        min_y = min(y for x, y, w, h in text_regions)
        max_x = max(x + w for x, y, w, h in text_regions)
        max_y = max(y + h for x, y, w, h in text_regions)
        
        # 2. 添加适当的边距
        padding_x = max(10, (max_x - min_x) * 0.1)
        padding_y = max(10, (max_y - min_y) * 0.1)
        
        crop_x = max(0, min_x - padding_x)
        crop_y = max(0, min_y - padding_y)
        crop_w = min(width, max_x + padding_x) - crop_x
        crop_h = min(height, max_y + padding_y) - crop_y
        
        # 3. 验证切割区域的合理性
        original_area = width * height
        crop_area = crop_w * crop_h
        
        # 如果切割后面积太小，保持原图
        if crop_area < original_area * 0.1:
            return None
        
        # 如果切割区域太接近原图大小，不切割
        if crop_area > original_area * 0.9:
            return None
        
        # 4. 执行切割
        try:
            cropped = image.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
            return cropped
        except Exception:
            return None
    
    def _final_optimization(self, image):
        """最终优化处理"""
        # 最终对比度微调
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.1)
        
        # 最终锐化
        try:
            image = image.filter(ImageFilter.EDGE_ENHANCE_MORE)
        except:
            pass
        
        return image
    
    def get_processing_variants_with_crop(self, image):
        """
        生成多种预处理变体（包含不同的切割策略）
        
        Args:
            image (PIL.Image): 输入图像
            
        Returns:
            dict: 处理变体字典
        """
        variants = {}
        
        # 1. 原始图像（无切割）
        variants['original'] = {
            'image': image,
            'name': '原始图像',
            'description': '未经处理的原始截图'
        }
        
        # 2. 基础处理（无切割）
        basic_processed, _ = self.preprocess_with_text_detection(image, enable_smart_crop=False)
        variants['basic'] = {
            'image': basic_processed,
            'name': '基础处理',
            'description': '对比度增强和去噪处理，未切割'
        }
        
        # 3. 智能切割版本
        smart_processed, info = self.preprocess_with_text_detection(image, enable_smart_crop=True)
        if info['crop_applied']:
            variants['smart_crop'] = {
                'image': smart_processed,
                'name': '智能切割',
                'description': f'检测到{info["text_regions_found"]}个文字区域并智能切割'
            }
        
        # 4. 高对比度切割版本
        high_contrast = self._create_high_contrast_variant(image)
        high_contrast_processed, info = self.preprocess_with_text_detection(high_contrast, enable_smart_crop=True)
        if info['crop_applied']:
            variants['high_contrast_crop'] = {
                'image': high_contrast_processed,
                'name': '高对比度切割',
                'description': '高对比度处理后智能切割'
            }
        
        return variants
    
    def _create_high_contrast_variant(self, image):
        """创建高对比度变体"""
        # 转换为灰度
        if image.mode != 'L':
            image = image.convert('L')
        
        # 极高对比度
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.5)
        
        return image

    def save_text_region_slices(self, image, text_regions, output_dir, prefix="slice"):
        """
        保存检测到的文字区域切片
        
        Args:
            image (PIL.Image): 原始图像
            text_regions (list): 文字区域列表 [(x, y, w, h), ...]
            output_dir (str): 输出目录路径
            prefix (str): 文件名前缀
            
        Returns:
            list: 保存的切片文件路径列表
        """
        import os
        from datetime import datetime
        
        try:
            saved_files = []
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            
            # 保存原图（带标注）
            annotated_image = image.copy()
            if hasattr(self, '_draw_region_annotations'):
                annotated_image = self._draw_region_annotations(annotated_image, text_regions)
            
            annotated_path = os.path.join(output_dir, f"{prefix}_annotated_{timestamp}.png")
            annotated_image.save(annotated_path)
            saved_files.append(annotated_path)
            
            # 保存每个文字区域切片
            for i, (x, y, w, h) in enumerate(text_regions):
                try:
                    # 添加一些边距
                    padding = 5
                    x1 = max(0, x - padding)
                    y1 = max(0, y - padding)
                    x2 = min(image.width, x + w + padding)
                    y2 = min(image.height, y + h + padding)
                    
                    # 裁切区域
                    slice_image = image.crop((x1, y1, x2, y2))
                    
                    # 保存切片
                    slice_filename = f"{prefix}_region_{i+1:03d}_{timestamp}.png"
                    slice_path = os.path.join(output_dir, slice_filename)
                    slice_image.save(slice_path)
                    
                    saved_files.append(slice_path)
                    
                    print(f"已保存切片 {i+1}: {slice_filename} (尺寸: {slice_image.size})")
                    
                except Exception as e:
                    print(f"保存切片 {i+1} 失败: {str(e)}")
                    continue
            
            print(f"文字区域切片保存完成，共 {len(saved_files)} 个文件")
            return saved_files
            
        except Exception as e:
            print(f"保存文字区域切片失败: {str(e)}")
            return []
    
    def _draw_region_annotations(self, image, text_regions):
        """在图像上绘制文字区域标注"""
        try:
            from PIL import ImageDraw, ImageFont
            
            # 创建副本用于绘制
            annotated = image.copy()
            draw = ImageDraw.Draw(annotated)
            
            # 尝试加载字体
            try:
                font = ImageFont.truetype("arial.ttf", 16)
            except:
                font = ImageFont.load_default()
            
            # 绘制每个区域
            colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown']
            
            for i, (x, y, w, h) in enumerate(text_regions):
                color = colors[i % len(colors)]
                
                # 绘制矩形框
                draw.rectangle([x, y, x + w, y + h], outline=color, width=2)
                
                # 绘制区域编号
                draw.text((x + 2, y + 2), str(i + 1), fill=color, font=font)
            
            return annotated
            
        except Exception as e:
            print(f"绘制区域标注失败: {str(e)}")
            return image


# 创建全局预处理器实例
image_preprocessor = ImagePreprocessor()