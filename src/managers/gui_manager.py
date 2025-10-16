#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI管理器 - 处理主界面的GUI相关功能
从main.py中拆分出GUI相关的方法
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import os

from text_style import TextStylePresetSelector


class GUIManager:
    """GUI管理器 - 处理界面创建和基础交互"""
    
    def __init__(self, app):
        """
        初始化GUI管理器
        
        Args:
            app: 主应用实例
        """
        self.app = app
        
    def setup_gui(self):
        """设置GUI界面"""
        self.app.root = tk.Tk()
        self.app.root.title("屏幕字幕截取工具")
        
        # 初始化滚动GUI集成器
        from managers.scrollable_gui_manager import ScrollableGUIIntegrator
        self.app.scrollable_gui = ScrollableGUIIntegrator(self.app.root, self.app.log_message)
        
        # 创建可滚动的主框架
        main_frame = self.app.scrollable_gui.setup_scrollable_gui(padding="10")
        
        # 截图区域设置
        self._create_area_settings(main_frame)
        
        # 处理选项设置
        self._create_processing_options(main_frame)
        
        # 控制按钮区域
        self._create_control_buttons(main_frame)
        
        # 状态显示
        self._create_status_display(main_frame)
        
        # 结果显示区域
        self._create_result_display(main_frame)
        
        # 绑定关闭事件
        self.app.root.protocol("WM_DELETE_WINDOW", self.app.on_close)
        
    def _create_area_settings(self, parent):
        """创建截图区域设置"""
        area_frame = ttk.LabelFrame(parent, text="截图区域设置", padding="10")
        area_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 坐标输入
        coords_frame = ttk.Frame(area_frame)
        coords_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(coords_frame, text="X:").pack(side=tk.LEFT)
        self.app.x_var = tk.StringVar(value=self.app.config_manager.get('area', 'x', fallback='100'))
        ttk.Entry(coords_frame, textvariable=self.app.x_var, width=8).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(coords_frame, text="Y:").pack(side=tk.LEFT)
        self.app.y_var = tk.StringVar(value=self.app.config_manager.get('area', 'y', fallback='100'))
        ttk.Entry(coords_frame, textvariable=self.app.y_var, width=8).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(coords_frame, text="宽:").pack(side=tk.LEFT)
        self.app.width_var = tk.StringVar(value=self.app.config_manager.get('area', 'width', fallback='800'))
        ttk.Entry(coords_frame, textvariable=self.app.width_var, width=8).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(coords_frame, text="高:").pack(side=tk.LEFT)
        self.app.height_var = tk.StringVar(value=self.app.config_manager.get('area', 'height', fallback='600'))
        ttk.Entry(coords_frame, textvariable=self.app.height_var, width=8).pack(side=tk.LEFT, padx=(0, 10))
        
        # 区域选择和预览按钮
        buttons_frame = ttk.Frame(area_frame)
        buttons_frame.pack(fill=tk.X, pady=5)
        
        from gui.gui_components import AreaSelector
        self.app.area_selector = AreaSelector(self.app.root, self.app.update_area_coordinates)
        ttk.Button(buttons_frame, text="选择区域", command=self.app.area_selector.start_selection).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="预览区域", command=self.app.preview_area).pack(side=tk.LEFT)
        
    def _create_processing_options(self, parent):
        """创建处理选项设置"""
        options_frame = ttk.LabelFrame(parent, text="处理选项", padding="10")
        options_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 第一行：基础选项
        basic_options_frame = ttk.Frame(options_frame)
        basic_options_frame.pack(fill=tk.X, pady=2)
        
        # 智能切割选项
        self.app.smart_crop_var = tk.BooleanVar(value=self.app.config_manager.getboolean('settings', 'smart_crop', fallback=False))
        smart_crop_cb = ttk.Checkbutton(basic_options_frame, text="智能切割(减少无用背景)", 
                                      variable=self.app.smart_crop_var, command=self.app.on_smart_crop_changed)
        smart_crop_cb.pack(side=tk.LEFT, padx=(0, 20))
        
        # 文本叠加选项
        self.app.text_overlay_var = tk.BooleanVar(value=self.app.config_manager.getboolean('settings', 'text_overlay_enabled', fallback=True))
        text_overlay_cb = ttk.Checkbutton(basic_options_frame, text="保存文本叠加图像", 
                                        variable=self.app.text_overlay_var, command=self.app.on_text_overlay_changed)
        text_overlay_cb.pack(side=tk.LEFT, padx=(0, 20))
        
        # 屏幕叠加选项  
        self.app.screen_overlay_var = tk.BooleanVar(value=self.app.config_manager.getboolean('settings', 'screen_overlay_enabled', fallback=True))
        screen_overlay_cb = ttk.Checkbutton(basic_options_frame, text="屏幕实时文本叠加显示", 
                                          variable=self.app.screen_overlay_var, command=self.app.on_screen_overlay_changed)
        screen_overlay_cb.pack(side=tk.LEFT)
        
        # 第二行：输出设置
        output_frame = ttk.Frame(options_frame)
        output_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(output_frame, text="输出目录:").pack(side=tk.LEFT)
        self.app.output_var = tk.StringVar(value=self.app.config_manager.get('settings', 'output_dir'))
        ttk.Entry(output_frame, textvariable=self.app.output_var, width=40).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Button(output_frame, text="选择", command=self.app.select_output_dir).pack(side=tk.RIGHT)
        
    def _create_control_buttons(self, parent):
        """创建控制按钮区域"""
        control_frame = ttk.LabelFrame(parent, text="控制操作", padding="10")
        control_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 第一行按钮：主要功能
        main_buttons_frame = ttk.Frame(control_frame)
        main_buttons_frame.pack(anchor=tk.W, pady=5)
        
        # 开始截取按钮
        self.app.start_button = ttk.Button(main_buttons_frame, text="开始截取", command=self.app.start_capture)
        self.app.start_button.pack(side=tk.LEFT, padx=5)
        
        # 停止截取按钮
        self.app.stop_button = ttk.Button(main_buttons_frame, text="停止截取", command=self.app.stop_capture)
        self.app.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Ollama识别按钮
        self.app.ollama_button = ttk.Button(main_buttons_frame, text="Ollama视觉识别", command=self.app.run_ollama_recognition)
        self.app.ollama_button.pack(side=tk.LEFT, padx=5)
        
        # 多重处理识别按钮
        self.app.multi_button = ttk.Button(main_buttons_frame, text="多重处理识别", command=self.app.multi_process_recognize)
        self.app.multi_button.pack(side=tk.LEFT, padx=5)
        
        # 多区域独立识别按钮
        self.app.multi_region_button = ttk.Button(main_buttons_frame, text="多区域独立识别", command=self.app.run_multi_region_recognition)
        self.app.multi_region_button.pack(side=tk.LEFT, padx=5)
        
        # 第二行按钮：设置和管理
        settings_buttons_frame = ttk.Frame(control_frame)
        settings_buttons_frame.pack(anchor=tk.W, pady=5)
        
        ttk.Button(settings_buttons_frame, text="保存设置", command=self.app.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="清空字幕历史", command=self.app.clear_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看字幕历史", command=self.app.view_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看切割图像", command=self.app.view_cropped_images).pack(side=tk.LEFT, padx=5)
        
    def _create_status_display(self, parent):
        """创建状态显示区域"""
        status_frame = ttk.LabelFrame(parent, text="运行状态", padding="10")
        status_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 状态文本区域
        status_text_frame = ttk.Frame(status_frame)
        status_text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.app.status_text = tk.Text(status_text_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar_status = ttk.Scrollbar(status_text_frame, orient=tk.VERTICAL, command=self.app.status_text.yview)
        self.app.status_text.configure(yscrollcommand=scrollbar_status.set)
        
        self.app.status_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_status.pack(side=tk.RIGHT, fill=tk.Y)
        
    def _create_result_display(self, parent):
        """创建结果显示区域"""
        result_frame = ttk.LabelFrame(parent, text="识别结果", padding="10")
        result_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 结果文本区域
        result_text_frame = ttk.Frame(result_frame)
        result_text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.app.result_text = tk.Text(result_text_frame, height=12, wrap=tk.WORD)
        scrollbar_result = ttk.Scrollbar(result_text_frame, orient=tk.VERTICAL, command=self.app.result_text.yview)
        self.app.result_text.configure(yscrollcommand=scrollbar_result.set)
        
        self.app.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_result.pack(side=tk.RIGHT, fill=tk.Y)
        
    def setup_style_selector(self):
        """在GUI界面中添加样式选择器"""
        if not hasattr(self.app, 'style_integrator') or not self.app.style_integrator:
            return
        
        try:
            # 找到主框架
            main_frame = None
            for child in self.app.root.winfo_children():
                if isinstance(child, tk.Canvas):
                    # 找到画布内的框架
                    for canvas_child in child.winfo_children():
                        if isinstance(canvas_child, ttk.Frame):
                            main_frame = canvas_child
                            break
                    break
            
            if main_frame is None:
                self.app.log_message("警告：无法找到主框架，跳过样式选择器设置")
                return
            
            # 创建样式选择器框架
            style_frame = ttk.LabelFrame(main_frame, text="字幕样式设置", padding="10")
            style_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
            
            # 在样式框架中添加样式选择器
            def on_style_changed(preset):
                """当样式改变时的回调"""
                try:
                    self.app.style_integrator.set_current_preset(preset)
                    self.app.log_message(f"样式已更新为: {preset.name}")
                except Exception as e:
                    self.app.log_message(f"更新样式失败: {str(e)}")
            
            # 创建样式选择器
            style_selector = TextStylePresetSelector(style_frame, on_style_changed)
            
            # 配置网格权重
            main_frame.grid_rowconfigure(5, weight=0)
            main_frame.grid_columnconfigure(0, weight=1)
            
            self.app.log_message("样式选择器已添加到界面")
            
        except Exception as e:
            self.app.log_message(f"设置样式选择器失败: {str(e)}")
    
    def log_message(self, message):
        """在状态区域显示日志信息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\\n"
        
        self.app.status_text.config(state=tk.NORMAL)
        self.app.status_text.insert(tk.END, formatted_message)
        self.app.status_text.see(tk.END)
        self.app.status_text.config(state=tk.DISABLED)
        
        # 同时输出到控制台
        print(formatted_message.strip())
        
        # 更新界面
        self.app.root.update_idletasks()
    
    def update_area_coordinates(self, x, y, width, height):
        """更新截图区域坐标"""
        self.app.x_var.set(str(x))
        self.app.y_var.set(str(y))
        self.app.width_var.set(str(width))
        self.app.height_var.set(str(height))
        self.app.log_message(f"截图区域已更新: ({x}, {y}, {width}, {height})")
    
    def preview_area(self):
        """预览截图区域"""
        try:
            x, y = int(self.app.x_var.get()), int(self.app.y_var.get())
            width, height = int(self.app.width_var.get()), int(self.app.height_var.get())
            
            screenshot = self.app.screen_capture.capture_screenshot(x, y, width, height)
            if screenshot:
                from gui.gui_components import PreviewWindow
                PreviewWindow.show_preview(self.app.root, screenshot)
                self.app.log_message("预览窗口已打开")
            else:
                messagebox.showerror("预览失败", "无法获取截图，请检查坐标设置")
        except ValueError:
            messagebox.showerror("参数错误", "请输入有效的坐标数值")
        except Exception as e:
            messagebox.showerror("预览失败", f"预览过程中出现错误: {str(e)}")
    
    def select_output_dir(self):
        """选择输出目录"""
        directory = filedialog.askdirectory(title="选择输出目录")
        if directory:
            self.app.output_var.set(directory)
            self.app.log_message(f"输出目录设置为: {directory}")