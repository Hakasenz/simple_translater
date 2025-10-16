#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
截图任务管理模块
处理定时截图任务的执行和管理
"""

import time
import threading
from datetime import datetime
from pathlib import Path
import sys
import os

# 添加src目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from managers.path_manager import path_manager


class CaptureTask:
    def __init__(self, screen_capture, subtitle_manager, config_manager, log_callback):
        self.screen_capture = screen_capture
        self.subtitle_manager = subtitle_manager
        self.config_manager = config_manager
        self.log_callback = log_callback
        
        self.is_capturing = False
        self.capture_thread = None
    
    def start_capture(self):
        """开始截取任务"""
        if self.is_capturing:
            return False, "任务已在运行中"
        
        self.is_capturing = True
        self.capture_thread = threading.Thread(target=self.capture_loop)
        self.capture_thread.daemon = True
        self.capture_thread.start()
        
        return True, "截图任务已启动"
    
    def stop_capture(self):
        """停止截取任务"""
        self.is_capturing = False
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=1)
        return "截图任务已停止"
    
    def capture_loop(self):
        """截图循环任务"""
        capture_count = 0
        
        while self.is_capturing:
            capture_count += 1
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            try:
                # 获取截图参数
                x = int(self.config_manager.get('settings', 'capture_area_x'))
                y = int(self.config_manager.get('settings', 'capture_area_y'))
                width = int(self.config_manager.get('settings', 'capture_area_width'))
                height = int(self.config_manager.get('settings', 'capture_area_height'))
                
                # 截图
                screenshot = self.screen_capture.capture_screenshot(x, y, width, height)
                
                # 保存截图（如果启用）
                if self.config_manager.getboolean('settings', 'save_screenshots'):
                    output_dir_config = self.config_manager.get('settings', 'output_dir')
                    output_dir = path_manager.ensure_output_dir(output_dir_config)
                    screenshot_path = output_dir / f"screenshot_{timestamp}.png"
                    screenshot.save(screenshot_path)
                
                # OCR识别 - 使用智能切割功能
                if hasattr(self.screen_capture, 'extract_text_with_smart_crop'):
                    extracted_text = self.screen_capture.extract_text_with_smart_crop(screenshot)
                else:
                    extracted_text = self.screen_capture.extract_text(screenshot)
                
                if extracted_text.strip():
                    # 处理字幕历史和去重
                    success, message = self.subtitle_manager.process_subtitle(
                        extracted_text, timestamp, capture_count
                    )
                    self.log_callback(f"第{capture_count}次截图 - {message}")
                else:
                    self.log_callback(f"第{capture_count}次截图 - 未识别到文字")
                
            except Exception as e:
                self.log_callback(f"第{capture_count}次截图 - 错误: {str(e)}")
            
            # 等待指定间隔
            interval = float(self.config_manager.get('settings', 'capture_interval'))
            time.sleep(interval)
    
    def update_config(self, new_config):
        """更新配置"""
        self.config_manager.update_from_gui(new_config)
        
        # 更新字幕管理器的输出目录
        output_dir_config = self.config_manager.get('settings', 'output_dir')
        output_dir = path_manager.ensure_output_dir(output_dir_config)
        self.subtitle_manager.update_output_dir(str(output_dir))
        
        # 更新OCR语言设置
        languages = self.config_manager.get('settings', 'ocr_languages').split(',')
        languages = [lang.strip() for lang in languages]
        self.screen_capture.update_languages(languages)