"""
文本叠加管理器
用于记录文本坐标并在图像上叠加识别结果
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import List, Tuple, Dict, Optional
import os


class TextCoordinate:
    """文本坐标信息"""
    def __init__(self, text: str, bbox: Tuple[int, int, int, int], confidence: float = 0.0):
        self.text = text
        self.bbox = bbox  # (x1, y1, x2, y2)
        self.confidence = confidence
        self.center = ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)
        

class TextOverlayManager:
    """文本叠加管理器"""
    
    def __init__(self, font_path: Optional[str] = None, font_size: int = 16):
        """
        初始化文本叠加管理器
        
        Args:
            font_path: 字体文件路径
            font_size: 字体大小
        """
        self.text_coordinates: List[TextCoordinate] = []
        self.font_size = font_size
        self.font_path = font_path
        
        # 尝试加载字体
        try:
            if font_path and os.path.exists(font_path):
                self.font = ImageFont.truetype(font_path, font_size)
            else:
                # 尝试系统默认字体
                self.font = ImageFont.truetype("msyh.ttc", font_size)  # 微软雅黑
        except:
            try:
                self.font = ImageFont.truetype("arial.ttf", font_size)
            except:
                self.font = ImageFont.load_default()
    
    def clear_coordinates(self):
        """清空所有坐标记录"""
        self.text_coordinates.clear()
    
    def add_text_coordinate(self, text: str, bbox: Tuple[int, int, int, int], confidence: float = 0.0):
        """
        添加文本坐标
        
        Args:
            text: 原始文本
            bbox: 边界框 (x1, y1, x2, y2)
            confidence: 置信度
        """
        coord = TextCoordinate(text, bbox, confidence)
        self.text_coordinates.append(coord)
    
    def extract_coordinates_from_ocr(self, ocr_results: List) -> None:
        """
        从OCR结果中提取坐标信息
        
        Args:
            ocr_results: EasyOCR返回的结果列表
        """
        self.clear_coordinates()
        
        for result in ocr_results:
            if len(result) >= 2:
                bbox_points = result[0]  # 四个角点
                text = result[1]
                confidence = result[2] if len(result) > 2 else 0.0
                
                # 将四个角点转换为矩形边界框
                x_coords = [point[0] for point in bbox_points]
                y_coords = [point[1] for point in bbox_points]
                
                x1, x2 = min(x_coords), max(x_coords)
                y1, y2 = min(y_coords), max(y_coords)
                
                bbox = (int(x1), int(y1), int(x2), int(y2))
                self.add_text_coordinate(text, bbox, confidence)
    
    def create_overlay_image(self, base_image: np.ndarray, 
                           recognized_texts: Dict[str, str], 
                           overlay_type: str = "translation") -> np.ndarray:
        """
        创建带有文本叠加的图像
        
        Args:
            base_image: 基础图像 (numpy array)
            recognized_texts: 识别结果字典 {"original_text": "recognized_text"}
            overlay_type: 叠加类型 ("translation", "ocr", "both")
            
        Returns:
            带有文本叠加的图像
        """
        # 转换为PIL图像
        if isinstance(base_image, np.ndarray):
            if len(base_image.shape) == 3 and base_image.shape[2] == 3:
                # BGR to RGB
                base_image = cv2.cvtColor(base_image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(base_image)
        else:
            pil_image = base_image.copy()
        
        draw = ImageDraw.Draw(pil_image)
        
        for coord in self.text_coordinates:
            original_text = coord.text
            bbox = coord.bbox
            
            # 查找对应的识别文本
            overlay_text = None
            if overlay_type == "translation" and original_text in recognized_texts:
                overlay_text = recognized_texts[original_text]
            elif overlay_type == "ocr":
                overlay_text = original_text
            elif overlay_type == "both" and original_text in recognized_texts:
                overlay_text = f"{original_text}\n{recognized_texts[original_text]}"
            
            if overlay_text:
                self._draw_text_with_background(draw, overlay_text, bbox)
        
        # 转换回numpy数组
        result_array = np.array(pil_image)
        if len(result_array.shape) == 3:
            result_array = cv2.cvtColor(result_array, cv2.COLOR_RGB2BGR)
        
        return result_array
    
    def _draw_text_with_background(self, draw: ImageDraw.Draw, text: str, bbox: Tuple[int, int, int, int]):
        """
        在指定位置绘制带背景的文本
        
        Args:
            draw: PIL绘制对象
            text: 要绘制的文本
            bbox: 原始文本的边界框
        """
        x1, y1, x2, y2 = bbox
        
        # 处理多行文本
        lines = text.split('\n')
        
        # 计算文本尺寸
        line_heights = []
        max_width = 0
        
        for line in lines:
            bbox_text = draw.textbbox((0, 0), line, font=self.font)
            line_width = bbox_text[2] - bbox_text[0]
            line_height = bbox_text[3] - bbox_text[1]
            line_heights.append(line_height)
            max_width = max(max_width, line_width)
        
        total_height = sum(line_heights) + (len(lines) - 1) * 2  # 行间距
        
        # 确定文本绘制位置（优先在原位置，如果空间不够则调整）
        text_x = x1
        text_y = y1
        
        # 边界检查和调整
        draw_width, draw_height = draw.im.size
        if text_x + max_width > draw_width:
            text_x = max(0, draw_width - max_width)
        if text_y + total_height > draw_height:
            text_y = max(0, draw_height - total_height)
        
        # 绘制背景矩形
        bg_margin = 2
        bg_rect = [
            text_x - bg_margin,
            text_y - bg_margin,
            text_x + max_width + bg_margin,
            text_y + total_height + bg_margin
        ]
        
        # 半透明背景
        draw.rectangle(bg_rect, fill=(0, 0, 0, 180))  # 黑色半透明背景
        
        # 绘制文本
        current_y = text_y
        for i, line in enumerate(lines):
            draw.text((text_x, current_y), line, fill=(255, 255, 0), font=self.font)  # 黄色文字
            current_y += line_heights[i] + 2
    
    def save_overlay_image(self, base_image: np.ndarray, 
                          recognized_texts: Dict[str, str],
                          output_path: str,
                          overlay_type: str = "translation") -> bool:
        """
        保存带有文本叠加的图像
        
        Args:
            base_image: 基础图像
            recognized_texts: 识别结果字典
            output_path: 输出路径
            overlay_type: 叠加类型
            
        Returns:
            是否保存成功
        """
        try:
            overlay_image = self.create_overlay_image(base_image, recognized_texts, overlay_type)
            cv2.imwrite(output_path, overlay_image)
            return True
        except Exception as e:
            print(f"保存叠加图像失败: {e}")
            return False
    
    def get_coordinates_info(self) -> List[Dict]:
        """
        获取所有坐标信息
        
        Returns:
            坐标信息列表
        """
        info_list = []
        for coord in self.text_coordinates:
            info_list.append({
                'text': coord.text,
                'bbox': coord.bbox,
                'center': coord.center,
                'confidence': coord.confidence
            })
        return info_list
    
    def update_font(self, font_path: Optional[str] = None, font_size: int = 16):
        """
        更新字体设置
        
        Args:
            font_path: 字体文件路径
            font_size: 字体大小
        """
        self.font_size = font_size
        self.font_path = font_path
        
        try:
            if font_path and os.path.exists(font_path):
                self.font = ImageFont.truetype(font_path, font_size)
            else:
                self.font = ImageFont.truetype("msyh.ttc", font_size)
        except:
            try:
                self.font = ImageFont.truetype("arial.ttf", font_size)
            except:
                self.font = ImageFont.load_default()