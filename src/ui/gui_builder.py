#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI界面构建器
负责构建主界面的各个组件
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加src目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.gui_components import AreaSelector


class GUIBuilder:
    """GUI界面构建器"""
    
    def __init__(self, parent_app):
        """初始化GUI构建器
        
        Args:
            parent_app: 主应用程序实例
        """
        self.app = parent_app
        
    def setup_gui(self):
        """设置GUI界面"""
        self.app.root = tk.Tk()
        self.app.root.title("屏幕字幕截取工具")
        self.app.root.geometry("600x500")
        
        # 创建主框架
        main_frame = ttk.Frame(self.app.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 构建各个界面组件
        self._setup_area_frame(main_frame)
        self._setup_settings_frame(main_frame)
        self._setup_control_frame(main_frame)
        self._setup_status_frame(main_frame)
        
    def _setup_area_frame(self, parent):
        """设置截图区域配置框架"""
        area_frame = ttk.LabelFrame(parent, text="截图区域设置", padding="10")
        area_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 坐标输入框
        ttk.Label(area_frame, text="X坐标:").grid(row=0, column=0, sticky=tk.W)
        self.app.x_var = tk.StringVar(value=self.app.config_manager.get('settings', 'capture_area_x'))
        ttk.Entry(area_frame, textvariable=self.app.x_var, width=10).grid(row=0, column=1, padx=5)
        
        ttk.Label(area_frame, text="Y坐标:").grid(row=0, column=2, sticky=tk.W, padx=(20,0))
        self.app.y_var = tk.StringVar(value=self.app.config_manager.get('settings', 'capture_area_y'))
        ttk.Entry(area_frame, textvariable=self.app.y_var, width=10).grid(row=0, column=3, padx=5)
        
        ttk.Label(area_frame, text="宽度:").grid(row=1, column=0, sticky=tk.W)
        self.app.width_var = tk.StringVar(value=self.app.config_manager.get('settings', 'capture_area_width'))
        ttk.Entry(area_frame, textvariable=self.app.width_var, width=10).grid(row=1, column=1, padx=5)
        
        ttk.Label(area_frame, text="高度:").grid(row=1, column=2, sticky=tk.W, padx=(20,0))
        self.app.height_var = tk.StringVar(value=self.app.config_manager.get('settings', 'capture_area_height'))
        ttk.Entry(area_frame, textvariable=self.app.height_var, width=10).grid(row=1, column=3, padx=5)
        
        # 初始化区域选择器
        self.app.area_selector = AreaSelector(self.app.root, self.app.update_area_coordinates)
        
        ttk.Button(area_frame, text="拖拽选择区域", 
                  command=self.app.area_selector.show_selection_dialog).grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(area_frame, text="预览区域", 
                  command=self.app.preview_area).grid(row=2, column=2, columnspan=2, pady=10)
    
    def _setup_settings_frame(self, parent):
        """设置其他配置框架"""
        settings_frame = ttk.LabelFrame(parent, text="其他设置", padding="10")
        settings_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 截图间隔设置
        ttk.Label(settings_frame, text="截图间隔(秒):").grid(row=0, column=0, sticky=tk.W)
        self.app.interval_var = tk.StringVar(value=self.app.config_manager.get('settings', 'capture_interval'))
        ttk.Entry(settings_frame, textvariable=self.app.interval_var, width=10).grid(row=0, column=1, padx=5)
        
        # 输出目录设置
        ttk.Label(settings_frame, text="输出目录:").grid(row=1, column=0, sticky=tk.W)
        self.app.output_var = tk.StringVar(value=self.app.config_manager.get('settings', 'output_dir'))
        ttk.Entry(settings_frame, textvariable=self.app.output_var, width=40).grid(row=1, column=1, padx=5)
        ttk.Button(settings_frame, text="选择", 
                  command=self.app.select_output_dir).grid(row=1, column=2, padx=5)
        
        # 保存截图选项
        self.app.save_screenshots_var = tk.BooleanVar(
            value=self.app.config_manager.getboolean('settings', 'save_screenshots'))
        ttk.Checkbutton(settings_frame, text="保存截图文件", 
                       variable=self.app.save_screenshots_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # 智能切割选项
        self.app.smart_crop_var = tk.BooleanVar(
            value=self.app.config_manager.getboolean('settings', 'smart_crop', fallback=True))
        ttk.Checkbutton(settings_frame, text="启用智能切割 (自动检测文字区域)", 
                       variable=self.app.smart_crop_var, 
                       command=self.app.on_smart_crop_changed).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=5)
    
    def _setup_control_frame(self, parent):
        """设置控制按钮框架"""
        control_frame = ttk.Frame(parent)
        control_frame.grid(row=2, column=0, columnspan=2, pady=20)
        
        # 第一行按钮：主要功能
        main_buttons_frame = ttk.Frame(control_frame)
        main_buttons_frame.pack(pady=5)
        
        self.app.start_button = ttk.Button(main_buttons_frame, text="开始截取", command=self.app.start_capture)
        self.app.start_button.pack(side=tk.LEFT, padx=5)
        
        self.app.stop_button = ttk.Button(main_buttons_frame, text="停止截取", 
                                         command=self.app.stop_capture, state=tk.DISABLED)
        self.app.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Ollama识别按钮
        self.app.ollama_button = ttk.Button(main_buttons_frame, text="Ollama视觉识别", 
                                           command=self.app.ollama_recognize)
        self.app.ollama_button.pack(side=tk.LEFT, padx=5)
        
        # 多重处理识别按钮
        self.app.multi_button = ttk.Button(main_buttons_frame, text="多重处理识别", 
                                          command=self.app.multi_process_recognize)
        self.app.multi_button.pack(side=tk.LEFT, padx=5)
        
        # 第二行按钮：设置和管理
        settings_buttons_frame = ttk.Frame(control_frame)
        settings_buttons_frame.pack(pady=5)
        
        ttk.Button(settings_buttons_frame, text="保存设置", command=self.app.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="清空字幕历史", command=self.app.clear_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看字幕历史", command=self.app.view_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看切割图像", command=self.app.view_cropped_images).pack(side=tk.LEFT, padx=5)
    
    def _setup_status_frame(self, parent):
        """设置状态显示框架"""
        status_frame = ttk.LabelFrame(parent, text="运行状态", padding="10")
        status_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 创建滚动文本框显示日志
        self.app.status_text = tk.Text(status_frame, height=10, width=70)
        scrollbar = ttk.Scrollbar(status_frame, orient="vertical", command=self.app.status_text.yview)
        self.app.status_text.configure(yscrollcommand=scrollbar.set)
        
        self.app.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 配置行列权重
        status_frame.grid_rowconfigure(0, weight=1)
        status_frame.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(3, weight=1)
        parent.grid_columnconfigure(0, weight=1)