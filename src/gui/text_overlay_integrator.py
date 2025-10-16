"""
文本叠加集成器
负责在主程序中集成文本叠加功能
"""
import os
import numpy as np
from datetime import datetime
from text_overlay.text_overlay_manager import TextOverlayManager


class TextOverlayIntegrator:
    """文本叠加功能集成器"""
    
    def __init__(self, config_manager, path_manager, font_size=16):
        """
        初始化文本叠加集成器
        
        Args:
            config_manager: 配置管理器实例
            path_manager: 路径管理器实例
            font_size: 字体大小
        """
        self.config_manager = config_manager
        self.path_manager = path_manager
        self.overlay_manager = TextOverlayManager(font_size=font_size)
        
    def is_enabled(self):
        """检查是否启用了文本叠加功能"""
        return self.config_manager.getboolean('settings', 'text_overlay', fallback=False)
    
    def extract_text_coordinates(self, screenshot, ocr_reader, log_callback=None):
        """
        提取文本坐标
        
        Args:
            screenshot: 截图图像
            ocr_reader: OCR阅读器实例
            log_callback: 日志回调函数
            
        Returns:
            bool: 是否成功提取
        """
        if not self.is_enabled():
            return False
            
        try:
            if log_callback:
                log_callback("正在提取文本坐标...")
                
            # 使用OCR提取文本坐标
            ocr_results = ocr_reader.readtext(np.array(screenshot))
            self.overlay_manager.extract_coordinates_from_ocr(ocr_results)
            
            if log_callback:
                log_callback("文本坐标提取完成")
                
            return True
            
        except Exception as e:
            if log_callback:
                log_callback(f"文本坐标提取失败: {str(e)}")
            return False
    
    def save_overlay_image_ollama(self, screenshot, ollama_result, output_dir, log_callback=None):
        """
        保存Ollama识别结果的叠加图像
        
        Args:
            screenshot: 原始截图
            ollama_result: Ollama识别结果
            output_dir: 输出目录
            log_callback: 日志回调函数
            
        Returns:
            str: 保存的文件路径，失败返回None
        """
        if not self.is_enabled() or not ollama_result:
            return None
            
        try:
            # 创建简化的文本映射
            recognized_texts = {"提取的文本": ollama_result}
            
            # 生成文件路径
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            overlay_filename = f"ollama_overlay_{timestamp}.png"
            overlay_path = os.path.join(output_dir, overlay_filename)
            
            # 保存叠加图像
            success = self.overlay_manager.save_overlay_image(
                screenshot, recognized_texts, overlay_path, "translation"
            )
            
            if success:
                if log_callback:
                    log_callback(f"文本叠加图像已保存: {overlay_filename}")
                return overlay_path
            else:
                if log_callback:
                    log_callback("文本叠加图像保存失败")
                return None
                
        except Exception as e:
            if log_callback:
                log_callback(f"文本叠加保存失败: {str(e)}")
            return None
    
    def save_overlay_image_multi(self, screenshot, best_result, output_dir, log_callback=None):
        """
        保存多重处理识别结果的叠加图像
        
        Args:
            screenshot: 原始截图
            best_result: 最佳识别结果
            output_dir: 输出目录
            log_callback: 日志回调函数
            
        Returns:
            str: 保存的文件路径，失败返回None
        """
        if not self.is_enabled() or not best_result or not best_result.get('text'):
            return None
            
        try:
            # 创建识别结果的文本映射
            recognized_texts = {}
            easy_text = best_result.get('easy_text', '')
            ollama_text = best_result.get('text', '')
            
            if easy_text and ollama_text:
                recognized_texts[easy_text] = ollama_text
            elif ollama_text:
                recognized_texts["识别文本"] = ollama_text
            
            # 生成文件路径
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            overlay_filename = f"text_overlay_{timestamp}.png"
            overlay_path = os.path.join(output_dir, overlay_filename)
            
            # 保存叠加图像
            success = self.overlay_manager.save_overlay_image(
                screenshot, recognized_texts, overlay_path, "translation"
            )
            
            if success:
                if log_callback:
                    log_callback("文本叠加图像保存成功")
                return overlay_path
            else:
                if log_callback:
                    log_callback("文本叠加图像保存失败")
                return None
                
        except Exception as e:
            if log_callback:
                log_callback(f"文本叠加保存失败: {str(e)}")
            return None
    
    def get_coordinates_info(self):
        """
        获取当前提取的坐标信息
        
        Returns:
            list: 坐标信息列表
        """
        return self.overlay_manager.get_coordinates_info()
    
    def clear_coordinates(self):
        """清空坐标记录"""
        self.overlay_manager.clear_coordinates()
    
    def update_font_settings(self, font_path=None, font_size=16):
        """
        更新字体设置
        
        Args:
            font_path: 字体文件路径
            font_size: 字体大小
        """
        self.overlay_manager.update_font(font_path, font_size)
    
    def create_preview_overlay(self, screenshot, text_mapping, overlay_type="translation"):
        """
        创建预览叠加图像（不保存文件）
        
        Args:
            screenshot: 原始截图
            text_mapping: 文本映射字典
            overlay_type: 叠加类型
            
        Returns:
            numpy.ndarray: 叠加后的图像数组
        """
        if not self.is_enabled():
            return screenshot
            
        try:
            return self.overlay_manager.create_overlay_image(
                screenshot, text_mapping, overlay_type
            )
        except Exception as e:
            print(f"创建预览叠加失败: {str(e)}")
            return screenshot