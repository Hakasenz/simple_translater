#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单字幕截图翻译工具 - 主界面（重构版）
功能：定时截取指定区域的屏幕内容，使用EasyOCR提取文字

重构说明：
- GUI相关功能 -> gui_manager.py
- 识别处理功能 -> recognition_processor.py  
- 工具和辅助功能 -> utility_manager.py
"""

import tkinter as tk
from datetime import datetime

# 导入自定义模块
from managers.config_manager import ConfigManager
from services.screen_capture import ScreenCapture
from managers.subtitle_manager import SubtitleManager
from processors.capture_task import CaptureTask
from services.ollama_service import OllamaService
from services.ollama_service_manager import OllamaServiceManager
from managers.path_manager import path_manager
from processors.multi_processor import MultiProcessRecognizer
from text_style import TextStyleIntegrator

# 导入重构后的管理器
from managers.gui_manager import GUIManager
from processors.recognition_processor import RecognitionProcessor
from managers.utility_manager import UtilityManager


class ScreenCaptureOCR:
    def __init__(self):
        # 初始化各个模块
        self.config_manager = ConfigManager()
        
        # 初始化路径管理器
        self.path_manager = path_manager
        
        # 获取OCR语言设置
        ocr_languages_str = self.config_manager.get('settings', 'ocr_languages', fallback='ch_sim,en')
        languages = ocr_languages_str.split(',') if ocr_languages_str else ['ch_sim', 'en']
        languages = [lang.strip() for lang in languages]
        self.screen_capture = ScreenCapture(languages)
        
        # 获取EasyOCR服务和图像预处理器实例（从screen_capture中）
        self.easyocr_service = self.screen_capture
        from processors.image_preprocessor import ImagePreprocessor
        self.image_preprocessor = ImagePreprocessor()
        
        # 初始化字幕管理器
        output_dir_config = self.config_manager.get('settings', 'output_dir')
        output_dir = self.path_manager.ensure_output_dir(output_dir_config)
        self.subtitle_manager = SubtitleManager(str(output_dir))
        
        # 初始化Ollama相关服务
        self.ollama_service = OllamaService()
        self.ollama_service_manager = OllamaServiceManager()
        
        # 初始化处理器
        self.multi_processor = MultiProcessRecognizer(self.screen_capture, self.ollama_service)
        
        # 初始化阿里云OCR服务
        from services.aliyun_ocr_service import AliyunOCRService
        aliyun_access_key_id = self.config_manager.get('aliyun_ocr', 'access_key_id', fallback=None)
        aliyun_access_key_secret = self.config_manager.get('aliyun_ocr', 'access_key_secret', fallback=None)
        
        print(f"🔍 初始化阿里云OCR服务:")
        print(f"  access_key_id: {aliyun_access_key_id}")
        print(f"  access_key_secret: {'***' if aliyun_access_key_secret else None}")
        print(f"  两个参数都存在: {bool(aliyun_access_key_id and aliyun_access_key_secret)}")
        
        try:
            if aliyun_access_key_id and aliyun_access_key_secret:
                print(f"🔄 尝试创建AliyunOCRService实例...")
                self.aliyun_ocr_service = AliyunOCRService(aliyun_access_key_id, aliyun_access_key_secret)
                print(f"✅ AliyunOCRService创建成功: {type(self.aliyun_ocr_service)}")
                print(f"🔍 创建后立即检查: {self.aliyun_ocr_service}")
            else:
                print(f"❌ 缺少必要的配置参数，跳过AliyunOCRService初始化")
                self.aliyun_ocr_service = None
        except Exception as e:
            print(f"❌ AliyunOCRService初始化失败: {e}")
            import traceback
            traceback.print_exc()
            self.aliyun_ocr_service = None

        # 初始化多段文本处理器
        from processors.multi_text_processor import MultiTextProcessor
        from processors.multi_region_overlay_manager import MultiRegionOverlayManager
        self.multi_text_processor = MultiTextProcessor(
            easyocr_service=self.easyocr_service,
            ollama_service=self.ollama_service,
            image_preprocessor=self.image_preprocessor,
            aliyun_ocr_service=self.aliyun_ocr_service
        )
        self.multi_region_overlay = MultiRegionOverlayManager()
        
        # 初始化管理器（在创建GUI之前创建，以便设置回调）
        self.gui_manager = GUIManager(self)
        self.recognition_processor = RecognitionProcessor(self)
        self.utility_manager = UtilityManager(self)
        
        # 创建GUI
        self.gui_manager.setup_gui()
        
        # GUI创建后检查阿里云OCR服务状态
        print(f"🔍 GUI创建后检查阿里云OCR服务: {self.aliyun_ocr_service}")
        print(f"🔍 MultiTextProcessor中的服务: {self.multi_text_processor.aliyun_ocr_service}")
        
        # 初始化任务管理器（需要log_message，所以在GUI创建后）
        self.capture_task = CaptureTask(
            self.screen_capture,
            self.subtitle_manager, 
            self.config_manager,
            self.log_message
        )
        
        # 在GUI创建后初始化需要log_message的组件
        # 初始化样式集成器
        self.style_integrator = TextStyleIntegrator(self.config_manager, self.log_message)
        
        # 初始化文本叠加集成器
        from gui.text_overlay_integrator import TextOverlayIntegrator
        self.text_overlay = TextOverlayIntegrator(self.config_manager, self.path_manager, font_size=16)
        
        # 初始化屏幕叠加集成器
        from managers.screen_overlay_manager import ScreenOverlayIntegrator
        self.screen_overlay = ScreenOverlayIntegrator(self.config_manager, self.style_integrator)
        
        # 设置多段文本处理器的服务
        self.multi_text_processor.easyocr_service = self.easyocr_service
        self.multi_text_processor.ollama_service = self.ollama_service
        self.multi_text_processor.image_preprocessor = self.image_preprocessor
        
        # 设置多区域叠加管理器的样式
        self.multi_region_overlay.style_integrator = self.style_integrator
        
        # 确保所有配置项存在
        self.utility_manager._ensure_all_config_items()
        
        # 在GUI界面中添加样式选择器
        self.gui_manager.setup_style_selector()
    
    # ========== 委托方法 - 将方法调用委托给相应的管理器 ==========
    
    # GUI相关方法委托
    def log_message(self, message):
        """委托给GUI管理器"""
        return self.gui_manager.log_message(message)
    
    def update_area_coordinates(self, x, y, width, height):
        """委托给GUI管理器"""
        return self.gui_manager.update_area_coordinates(x, y, width, height)
    
    def preview_area(self):
        """委托给GUI管理器"""
        return self.gui_manager.preview_area()
    
    def select_output_dir(self):
        """委托给GUI管理器"""
        return self.gui_manager.select_output_dir()
    
    # 识别处理方法委托
    def run_ollama_recognition(self):
        """委托给识别处理器"""
        return self.recognition_processor.run_ollama_recognition()
    
    def multi_process_recognize(self):
        """委托给识别处理器"""
        return self.recognition_processor.multi_process_recognize()
    
    def run_multi_region_recognition(self):
        """委托给识别处理器"""
        return self.recognition_processor.run_multi_region_recognition()
    
    # 工具方法委托
    def save_settings(self):
        """委托给工具管理器"""
        return self.utility_manager.save_settings()
    
    def start_capture(self):
        """委托给工具管理器"""
        return self.utility_manager.start_capture()
    
    def stop_capture(self):
        """委托给工具管理器"""
        return self.utility_manager.stop_capture()
    
    def on_close(self):
        """委托给工具管理器"""
        return self.utility_manager.on_close()
    
    def clear_subtitle_history(self):
        """委托给工具管理器"""
        return self.utility_manager.clear_subtitle_history()
    
    def view_subtitle_history(self):
        """委托给工具管理器"""
        return self.utility_manager.view_subtitle_history()
    
    def view_cropped_images(self):
        """委托给工具管理器"""
        return self.utility_manager.view_cropped_images()
    
    def on_smart_crop_changed(self):
        """委托给工具管理器"""
        return self.utility_manager.on_smart_crop_changed()
    
    def on_text_overlay_changed(self):
        """委托给工具管理器"""
        return self.utility_manager.on_text_overlay_changed()
    
    def on_screen_overlay_changed(self):
        """委托给工具管理器"""
        return self.utility_manager.on_screen_overlay_changed()
    
    def run(self):
        """运行程序"""
        # 设置智能预处理初始状态
        initial_smart_crop = self.smart_crop_var.get()
        self.screen_capture.set_smart_preprocessing(initial_smart_crop)
        self.log_message(f"智能切割: {'开启' if initial_smart_crop else '关闭'}")
        
        self.log_message("程序启动完成，请配置截图区域后点击开始截取")
        self.root.mainloop()


def main():
    """主函数"""
    try:
        app = ScreenCaptureOCR()
        app.run()
    except Exception as e:
        print(f"程序启动失败: {str(e)}")


if __name__ == "__main__":
    main()

