#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单字幕截图翻译工具 - 主界面
功能：定时截取指定区域的屏幕内容，使用EasyOCR提取文字
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import time
import os

# 导入自定义模块
from config_manager import ConfigManager
from screen_capture import ScreenCapture
from subtitle_manager import SubtitleManager
from capture_task import CaptureTask
from gui_components import AreaSelector, PreviewWindow, SubtitleHistoryWindow
from ollama_service import OllamaService
from path_manager import path_manager
from multi_processor import MultiProcessRecognizer


class ScreenCaptureOCR:
    def __init__(self):
        # 初始化各个模块
        self.config_manager = ConfigManager()
        
        # 初始化路径管理器
        self.path_manager = path_manager
        
        # 获取OCR语言设置
        languages = self.config_manager.get('settings', 'ocr_languages').split(',')
        languages = [lang.strip() for lang in languages]
        self.screen_capture = ScreenCapture(languages)
        
        # 初始化字幕管理器
        output_dir_config = self.config_manager.get('settings', 'output_dir')
        output_dir = self.path_manager.ensure_output_dir(output_dir_config)
        self.subtitle_manager = SubtitleManager(str(output_dir))
        
        # 初始化任务管理器
        self.capture_task = CaptureTask(
            self.screen_capture,
            self.subtitle_manager, 
            self.config_manager,
            self.log_message
        )
        
        # 初始化Ollama服务
        self.ollama_service = OllamaService()
        
        # 初始化多重处理器
        self.multi_processor = MultiProcessRecognizer(self.screen_capture, self.ollama_service)
        
        # 创建GUI
        self.setup_gui()
    
    def setup_gui(self):
        """设置GUI界面"""
        self.root = tk.Tk()
        self.root.title("屏幕字幕截取工具")
        self.root.geometry("600x500")
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 截图区域设置
        area_frame = ttk.LabelFrame(main_frame, text="截图区域设置", padding="10")
        area_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(area_frame, text="X坐标:").grid(row=0, column=0, sticky=tk.W)
        self.x_var = tk.StringVar(value=self.config_manager.get('settings', 'capture_area_x'))
        ttk.Entry(area_frame, textvariable=self.x_var, width=10).grid(row=0, column=1, padx=5)
        
        ttk.Label(area_frame, text="Y坐标:").grid(row=0, column=2, sticky=tk.W, padx=(20,0))
        self.y_var = tk.StringVar(value=self.config_manager.get('settings', 'capture_area_y'))
        ttk.Entry(area_frame, textvariable=self.y_var, width=10).grid(row=0, column=3, padx=5)
        
        ttk.Label(area_frame, text="宽度:").grid(row=1, column=0, sticky=tk.W)
        self.width_var = tk.StringVar(value=self.config_manager.get('settings', 'capture_area_width'))
        ttk.Entry(area_frame, textvariable=self.width_var, width=10).grid(row=1, column=1, padx=5)
        
        ttk.Label(area_frame, text="高度:").grid(row=1, column=2, sticky=tk.W, padx=(20,0))
        self.height_var = tk.StringVar(value=self.config_manager.get('settings', 'capture_area_height'))
        ttk.Entry(area_frame, textvariable=self.height_var, width=10).grid(row=1, column=3, padx=5)
        
        # 初始化区域选择器
        self.area_selector = AreaSelector(self.root, self.update_area_coordinates)
        
        ttk.Button(area_frame, text="拖拽选择区域", command=self.area_selector.show_selection_dialog).grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(area_frame, text="预览区域", command=self.preview_area).grid(row=2, column=2, columnspan=2, pady=10)
        
        # 其他设置
        settings_frame = ttk.LabelFrame(main_frame, text="其他设置", padding="10")
        settings_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(settings_frame, text="截图间隔(秒):").grid(row=0, column=0, sticky=tk.W)
        self.interval_var = tk.StringVar(value=self.config_manager.get('settings', 'capture_interval'))
        ttk.Entry(settings_frame, textvariable=self.interval_var, width=10).grid(row=0, column=1, padx=5)
        
        ttk.Label(settings_frame, text="输出目录:").grid(row=1, column=0, sticky=tk.W)
        self.output_var = tk.StringVar(value=self.config_manager.get('settings', 'output_dir'))
        ttk.Entry(settings_frame, textvariable=self.output_var, width=40).grid(row=1, column=1, padx=5)
        ttk.Button(settings_frame, text="选择", command=self.select_output_dir).grid(row=1, column=2, padx=5)
        
        # 保存截图选项
        self.save_screenshots_var = tk.BooleanVar(value=self.config_manager.getboolean('settings', 'save_screenshots'))
        ttk.Checkbutton(settings_frame, text="保存截图文件", variable=self.save_screenshots_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # 智能切割选项
        self.smart_crop_var = tk.BooleanVar(value=self.config_manager.getboolean('settings', 'smart_crop', fallback=True))
        ttk.Checkbutton(settings_frame, text="启用智能切割 (自动检测文字区域)", variable=self.smart_crop_var, 
                       command=self.on_smart_crop_changed).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # 控制按钮
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=2, column=0, columnspan=2, pady=20)
        
        # 第一行按钮：主要功能
        main_buttons_frame = ttk.Frame(control_frame)
        main_buttons_frame.pack(pady=5)
        
        self.start_button = ttk.Button(main_buttons_frame, text="开始截取", command=self.start_capture)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(main_buttons_frame, text="停止截取", command=self.stop_capture, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Ollama识别按钮
        self.ollama_button = ttk.Button(main_buttons_frame, text="Ollama视觉识别", command=self.ollama_recognize)
        self.ollama_button.pack(side=tk.LEFT, padx=5)
        
        # 多重处理识别按钮
        self.multi_button = ttk.Button(main_buttons_frame, text="多重处理识别", command=self.multi_process_recognize)
        self.multi_button.pack(side=tk.LEFT, padx=5)
        
        # 第二行按钮：设置和管理
        settings_buttons_frame = ttk.Frame(control_frame)
        settings_buttons_frame.pack(pady=5)
        
        ttk.Button(settings_buttons_frame, text="保存设置", command=self.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="清空字幕历史", command=self.clear_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看字幕历史", command=self.view_subtitle_history).pack(side=tk.LEFT, padx=5)
        ttk.Button(settings_buttons_frame, text="查看切割图像", command=self.view_cropped_images).pack(side=tk.LEFT, padx=5)
        
        # 状态显示
        status_frame = ttk.LabelFrame(main_frame, text="运行状态", padding="10")
        status_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.status_text = tk.Text(status_frame, height=10, width=70)
        scrollbar = ttk.Scrollbar(status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)
        
        self.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        status_frame.columnconfigure(0, weight=1)
        status_frame.rowconfigure(0, weight=1)
    
    def log_message(self, message):
        """在状态窗口显示消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.root.update_idletasks()
    
    def update_area_coordinates(self, x, y, width, height):
        """更新区域坐标（由AreaSelector回调）"""
        self.x_var.set(str(x))
        self.y_var.set(str(y))
        self.width_var.set(str(width))
        self.height_var.set(str(height))
        self.log_message(f"已设置截图区域: ({x}, {y}, {width}, {height})")
    
    def preview_area(self):
        """预览截图区域"""
        try:
            x = int(self.x_var.get())
            y = int(self.y_var.get())
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            
            screenshot = self.screen_capture.capture_screenshot(x, y, width, height)
            PreviewWindow.show_preview(self.root, screenshot)
            
        except Exception as e:
            messagebox.showerror("错误", f"预览失败: {str(e)}")
    
    def select_output_dir(self):
        """选择输出目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.output_var.set(directory)
    
    def on_smart_crop_changed(self):
        """智能切割设置变更时的回调"""
        smart_crop = self.smart_crop_var.get()
        self.screen_capture.set_smart_preprocessing(smart_crop)
        self.log_message(f"智能切割: {'开启' if smart_crop else '关闭'}")
    
    def save_settings(self):
        """保存设置"""
        try:
            gui_values = {
                'x': int(self.x_var.get()),
                'y': int(self.y_var.get()),
                'width': int(self.width_var.get()),
                'height': int(self.height_var.get()),
                'interval': int(self.interval_var.get()),
                'output_dir': self.output_var.get(),
                'save_screenshots': self.save_screenshots_var.get(),
                'smart_crop': self.smart_crop_var.get()
            }
            
            self.capture_task.update_config(gui_values)
            self.log_message("设置已保存")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存设置失败: {str(e)}")
    
    def start_capture(self):
        """开始截取"""
        try:
            # 保存当前设置
            self.save_settings()
            
            success, message = self.capture_task.start_capture()
            if success:
                self.start_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.NORMAL)
                self.log_message("开始截图识别...")
            else:
                messagebox.showwarning("警告", message)
            
        except Exception as e:
            messagebox.showerror("错误", f"启动失败: {str(e)}")
    
    def stop_capture(self):
        """停止截取"""
        message = self.capture_task.stop_capture()
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.log_message(message)
    
    def ollama_recognize(self):
        """使用Ollama进行图像识别"""
        try:
            # 创建进度窗口
            progress_window = tk.Toplevel(self.root)
            progress_window.title("Ollama识别进度")
            progress_window.geometry("400x200")
            progress_window.resizable(False, False)
            
            # 居中显示
            progress_window.transient(self.root)
            progress_window.grab_set()
            
            # 进度信息
            progress_label = ttk.Label(progress_window, text="正在准备Ollama服务...")
            progress_label.pack(pady=20)
            
            progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
            progress_bar.pack(pady=10, padx=20, fill='x')
            progress_bar.start()
            
            result_text = tk.Text(progress_window, height=8, wrap=tk.WORD)
            result_text.pack(pady=10, padx=20, fill='both', expand=True)
            
            # 关闭按钮
            close_button = ttk.Button(progress_window, text="关闭", 
                                    command=progress_window.destroy)
            close_button.pack(pady=10)
            
            def update_progress(message):
                """更新进度信息"""
                progress_label.config(text=message)
                progress_window.update()
            
            def run_recognition():
                """执行识别流程"""
                try:
                    # 1. 确保服务准备就绪
                    update_progress("检查Ollama服务...")
                    ready, message = self.ollama_service.ensure_service_ready(update_progress)
                    
                    if not ready:
                        progress_bar.stop()
                        progress_label.config(text=f"服务准备失败: {message}")
                        result_text.insert(tk.END, f"错误: {message}\n\n")
                        result_text.insert(tk.END, "请确保:\n")
                        result_text.insert(tk.END, "1. 已安装Ollama (https://ollama.ai)\n")
                        result_text.insert(tk.END, "2. 网络连接正常\n")
                        result_text.insert(tk.END, "3. 有足够的磁盘空间下载模型\n")
                        return
                    
                    # 2. 获取截图区域
                    update_progress("正在截图...")
                    x = int(self.x_var.get())
                    y = int(self.y_var.get())
                    width = int(self.width_var.get())
                    height = int(self.height_var.get())
                    
                    # 3. 截图
                    screenshot = self.screen_capture.capture_screenshot(x, y, width, height)
                    
                    # 3.5. 智能预处理（如果启用）
                    processed_image = screenshot
                    crop_info = {"used": False, "regions": 0, "reduction": 0}
                    
                    if hasattr(self.screen_capture, 'enable_smart_preprocessing') and self.screen_capture.enable_smart_preprocessing:
                        update_progress("正在进行智能图像预处理...")
                        from image_preprocessor import ImagePreprocessor
                        preprocessor = ImagePreprocessor()
                        
                        # 检测文字区域并智能切割
                        text_regions = preprocessor._detect_text_regions(screenshot)
                        crop_info["regions"] = len(text_regions)
                        
                        if text_regions:
                            # 保存文字区域切片供查看
                            output_dir_config = self.config_manager.get('settings', 'output_dir')
                            output_dir = self.path_manager.ensure_output_dir(output_dir_config)
                            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                            
                            # 保存所有检测到的文字区域切片
                            slice_files = preprocessor.save_text_region_slices(
                                screenshot, text_regions, str(output_dir), f"ollama_slice_{timestamp}"
                            )
                            
                            cropped_image = preprocessor._smart_crop_text_regions(screenshot, text_regions)
                            if cropped_image and cropped_image != screenshot:
                                # 保存切割后图像供用户查看
                                crop_filename = f"ollama_cropped_{timestamp}.png"
                                crop_path = output_dir / crop_filename
                                cropped_image.save(crop_path)
                                
                                # 计算切割效果
                                orig_pixels = screenshot.size[0] * screenshot.size[1]
                                crop_pixels = cropped_image.size[0] * cropped_image.size[1]
                                reduction = (1 - crop_pixels / orig_pixels) * 100
                                
                                processed_image = cropped_image
                                crop_info.update({
                                    "used": True, 
                                    "reduction": reduction,
                                    "original_size": screenshot.size,
                                    "cropped_size": cropped_image.size,
                                    "saved_path": str(crop_path),
                                    "slice_files": slice_files,
                                    "slice_count": len(slice_files) - 1  # 减去标注图像
                                })
                                
                                self.log_message(f"智能切割: 减少{reduction:.1f}%背景，已保存切割图像和{len(slice_files)-1}个区域切片")
                        
                        if not crop_info["used"]:
                            self.log_message(f"智能切割: 检测到{crop_info['regions']}个区域，但未找到有效切割区域")
                    
                    # 4. 使用Ollama识别
                    update_progress("正在使用Ollama识别图像...")
                    
                    # 优化的提示词 - 更简洁，减少处理时间
                    if crop_info["used"]:
                        # 如果使用了智能切割，图像主要是文字区域
                        prompt = "识别图片中的所有文字，按原始布局输出。"
                    else:
                        # 未切割的图像，需要更详细的提示
                        prompt = ("识别图片中的文字内容。"
                                "如果是中英文混合，请按原始顺序输出。"
                                "保持换行格式。")
                    
                    # 记录开始时间
                    recognition_start = time.time()
                    
                    result, error = self.ollama_service.recognize_image(processed_image, prompt)
                    
                    # 记录识别时间
                    recognition_time = time.time() - recognition_start
                    
                    progress_bar.stop()
                    
                    if result:
                        update_progress("识别完成!")
                        result_text.delete(1.0, tk.END)
                        result_text.insert(tk.END, "=== Ollama识别结果 ===\n\n")
                        
                        # 添加性能和切割信息
                        result_text.insert(tk.END, f"⚡ 识别性能:\n")
                        result_text.insert(tk.END, f"   • 识别耗时: {recognition_time:.2f} 秒\n")
                        
                        if crop_info["used"]:
                            result_text.insert(tk.END, f"   • 智能切割: 已启用\n")
                            result_text.insert(tk.END, f"   • 检测区域: {crop_info['regions']} 个\n")
                            result_text.insert(tk.END, f"   • 原图尺寸: {crop_info['original_size'][0]}x{crop_info['original_size'][1]}\n")
                            result_text.insert(tk.END, f"   • 切割尺寸: {crop_info['cropped_size'][0]}x{crop_info['cropped_size'][1]}\n")
                            result_text.insert(tk.END, f"   • 背景减少: {crop_info['reduction']:.1f}%\n")
                            result_text.insert(tk.END, f"   • 切割图像: {os.path.basename(crop_info['saved_path'])}\n")
                            if 'slice_count' in crop_info:
                                result_text.insert(tk.END, f"   • 区域切片: {crop_info['slice_count']} 个文件\n")
                        elif crop_info["regions"] > 0:
                            result_text.insert(tk.END, f"   • 智能切割: 检测到 {crop_info['regions']} 个区域，但未切割\n")
                        else:
                            result_text.insert(tk.END, f"   • 智能切割: 未启用\n")
                        
                        result_text.insert(tk.END, f"\n")
                        
                        result_text.insert(tk.END, "📝 识别内容:\n")
                        result_text.insert(tk.END, result)
                        result_text.insert(tk.END, "\n\n=== 识别完成 ===")
                        
                        # 保存结果
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"ollama_result_{timestamp}.txt"
                        self.subtitle_manager.save_subtitle(result, filename)
                        
                        self.log_message(f"Ollama识别完成，结果已保存: {filename}")
                        
                    else:
                        update_progress("识别失败!")
                        result_text.delete(1.0, tk.END)
                        result_text.insert(tk.END, f"识别失败: {error}\n\n")
                        result_text.insert(tk.END, "可能的原因:\n")
                        result_text.insert(tk.END, "1. 图片内容不清晰\n")
                        result_text.insert(tk.END, "2. 模型响应超时\n")
                        result_text.insert(tk.END, "3. 网络连接问题\n")
                        
                except Exception as e:
                    progress_bar.stop()
                    update_progress("发生错误!")
                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, f"发生错误: {str(e)}\n")
            
            # 在新线程中执行识别
            import threading
            thread = threading.Thread(target=run_recognition)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动Ollama识别失败: {str(e)}")
    
    def clear_subtitle_history(self):
        """清空字幕历史"""
        if messagebox.askyesno("确认", "确定要清空所有字幕历史吗？"):
            self.subtitle_manager.clear_history()
            self.log_message("字幕历史已清空")
    
    def view_subtitle_history(self):
        """查看字幕历史"""
        history = self.subtitle_manager.get_history()
        SubtitleHistoryWindow.show_history(self.root, history)
    
    def view_cropped_images(self):
        """查看智能切割生成的图像"""
        try:
            import os
            import subprocess
            
            output_dir_config = self.config_manager.get('settings', 'output_dir')
            output_dir = self.path_manager.ensure_output_dir(output_dir_config)
            
            # 查找所有切割相关图像
            cropped_files = []
            slice_files = []
            
            for filename in os.listdir(output_dir):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    if 'cropped' in filename:
                        cropped_files.append(os.path.join(output_dir, filename))
                    elif 'slice' in filename:
                        slice_files.append(os.path.join(output_dir, filename))
            
            all_files = cropped_files + slice_files
            
            if not all_files:
                messagebox.showinfo("提示", "未找到智能切割生成的图像。\n请先使用启用智能切割的识别功能。")
                return
            
            # 创建查看窗口
            view_window = tk.Toplevel(self.root)
            view_window.title("智能切割图像查看器")
            view_window.geometry("600x500")
            view_window.grab_set()
            
            # 创建界面
            main_frame = ttk.Frame(view_window, padding="10")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 文件列表
            info_label = f"智能切割图像列表 (切割图像: {len(cropped_files)}, 区域切片: {len(slice_files)}):"
            ttk.Label(main_frame, text=info_label).pack(anchor=tk.W)
            
            # 创建列表框和滚动条
            list_frame = ttk.Frame(main_frame)
            list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
            
            listbox = tk.Listbox(list_frame)
            scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=listbox.yview)
            listbox.configure(yscrollcommand=scrollbar.set)
            
            listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 添加文件到列表，按类型分组
            # 先添加切割图像
            if cropped_files:
                listbox.insert(tk.END, "=== 智能切割图像 ===")
                for file_path in sorted(cropped_files, reverse=True):  # 最新的在前
                    filename = os.path.basename(file_path)
                    # 提取时间信息
                    if '_' in filename:
                        try:
                            time_part = filename.split('_')[-1].split('.')[0]
                            if len(time_part) == 6:  # HHMMSS格式
                                formatted_time = f"{time_part[:2]}:{time_part[2:4]}:{time_part[4:6]}"
                                display_name = f"🖼️ {filename} ({formatted_time})"
                            else:
                                display_name = f"🖼️ {filename}"
                        except:
                            display_name = f"🖼️ {filename}"
                    else:
                        display_name = f"🖼️ {filename}"
                        
                    listbox.insert(tk.END, display_name)
            
            # 再添加区域切片
            if slice_files:
                listbox.insert(tk.END, "")
                listbox.insert(tk.END, "=== 文字区域切片 ===")
                
                # 按时间戳分组
                slice_groups = {}
                for file_path in slice_files:
                    filename = os.path.basename(file_path)
                    # 提取时间戳
                    parts = filename.split('_')
                    if len(parts) >= 3:
                        timestamp = '_'.join(parts[-2:]).split('.')[0]  # 获取时间戳部分
                        if timestamp not in slice_groups:
                            slice_groups[timestamp] = []
                        slice_groups[timestamp].append((file_path, filename))
                
                # 按时间戳排序显示
                for timestamp in sorted(slice_groups.keys(), reverse=True):
                    formatted_time = f"{timestamp[-6:-4]}:{timestamp[-4:-2]}:{timestamp[-2:]}" if len(timestamp) >= 6 else timestamp
                    listbox.insert(tk.END, f"📅 {formatted_time}")
                    
                    for file_path, filename in sorted(slice_groups[timestamp]):
                        if 'annotated' in filename:
                            display_name = f"  🔍 {filename} (标注图)"
                        elif 'region' in filename:
                            region_num = filename.split('region_')[1].split('_')[0] if 'region_' in filename else '?'
                            display_name = f"  📄 区域{region_num}: {filename}"
                        else:
                            display_name = f"  📄 {filename}"
                        listbox.insert(tk.END, display_name)
            
            # 按钮区域
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(fill=tk.X, pady=10)
            
            def open_selected():
                selection = listbox.curselection()
                if selection:
                    selected_text = listbox.get(selection[0])
                    
                    # 跳过分组标题
                    if selected_text.startswith("===") or selected_text.startswith("📅") or selected_text == "":
                        messagebox.showwarning("提示", "请选择具体的图像文件")
                        return
                    
                    # 查找对应的文件
                    selected_file = None
                    
                    # 从显示文本中提取文件名
                    if "🖼️" in selected_text:
                        # 切割图像
                        filename = selected_text.split("🖼️ ")[1].split(" (")[0]
                        for file_path in all_files:
                            if os.path.basename(file_path) == filename:
                                selected_file = file_path
                                break
                    elif "📄" in selected_text or "🔍" in selected_text:
                        # 切片文件
                        filename = selected_text.split(": ")[1] if ": " in selected_text else selected_text.split("🔍 ")[1].split(" (")[0]
                        for file_path in all_files:
                            if os.path.basename(file_path) == filename:
                                selected_file = file_path
                                break
                    
                    if selected_file and os.path.exists(selected_file):
                        try:
                            # 使用系统默认程序打开图像
                            if os.name == 'nt':  # Windows
                                os.startfile(selected_file)
                            elif os.name == 'posix':  # Linux/Mac
                                subprocess.run(['xdg-open', selected_file])
                        except Exception as e:
                            messagebox.showerror("错误", f"无法打开图像: {str(e)}")
                    else:
                        messagebox.showwarning("提示", "未找到对应的图像文件")
                else:
                    messagebox.showwarning("提示", "请先选择一个图像文件")
            
            def open_folder():
                try:
                    # 打开输出目录
                    if os.name == 'nt':  # Windows
                        os.startfile(str(output_dir))
                    elif os.name == 'posix':  # Linux/Mac
                        subprocess.run(['xdg-open', str(output_dir)])
                except Exception as e:
                    messagebox.showerror("错误", f"无法打开文件夹: {str(e)}")
            
            def delete_selected():
                selection = listbox.curselection()
                if selection:
                    selected_text = listbox.get(selection[0])
                    
                    # 跳过分组标题
                    if selected_text.startswith("===") or selected_text.startswith("📅") or selected_text == "":
                        messagebox.showwarning("提示", "请选择具体的图像文件")
                        return
                    
                    # 查找对应的文件
                    selected_file = None
                    filename = ""
                    
                    if "🖼️" in selected_text:
                        filename = selected_text.split("🖼️ ")[1].split(" (")[0]
                    elif "📄" in selected_text or "🔍" in selected_text:
                        filename = selected_text.split(": ")[1] if ": " in selected_text else selected_text.split("🔍 ")[1].split(" (")[0]
                    
                    for file_path in all_files:
                        if os.path.basename(file_path) == filename:
                            selected_file = file_path
                            break
                    
                    if selected_file and os.path.exists(selected_file):
                        if messagebox.askyesno("确认删除", f"确定要删除 {filename} 吗？"):
                            try:
                                os.remove(selected_file)
                                listbox.delete(selection[0])
                                messagebox.showinfo("成功", "图像已删除")
                                
                                # 从列表中移除
                                if selected_file in all_files:
                                    all_files.remove(selected_file)
                                    
                            except Exception as e:
                                messagebox.showerror("错误", f"删除失败: {str(e)}")
                    else:
                        messagebox.showwarning("提示", "未找到对应的图像文件")
                else:
                    messagebox.showwarning("提示", "请先选择一个图像文件")
            
            ttk.Button(button_frame, text="打开图像", command=open_selected).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="打开文件夹", command=open_folder).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="删除选中", command=delete_selected).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="关闭", command=view_window.destroy).pack(side=tk.RIGHT, padx=5)
            
            # 提示信息
            info_text = (
                f"📊 统计: {len(cropped_files)} 个切割图像, {len(slice_files)} 个区域切片\n"
                "🖼️ 切割图像: 完整的智能切割结果\n"
                "📄 区域切片: 检测到的每个文字区域\n"
                "🔍 标注图: 显示所有检测区域的位置\n"
                "双击列表项查看图像，可评估切割合理性"
            )
            ttk.Label(main_frame, text=info_text, foreground="gray").pack(pady=5)
            
            # 双击打开
            listbox.bind('<Double-Button-1>', lambda e: open_selected())
            
            self.log_message(f"切割图像查看器已打开，共 {len(cropped_files)} 个切割图像，{len(slice_files)} 个区域切片")
            
        except Exception as e:
            messagebox.showerror("错误", f"打开切割图像查看器失败: {str(e)}")
            self.log_message(f"切割图像查看器打开失败: {str(e)}")
    
    def multi_process_recognize(self):
        """多重处理识别"""
        try:
            # 创建结果窗口
            result_window = tk.Toplevel(self.root)
            result_window.title("多重处理识别结果")
            result_window.geometry("800x700")
            result_window.grab_set()  # 模态窗口
            
            # 创建界面元素
            main_frame = ttk.Frame(result_window, padding="10")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 进度显示
            progress_frame = ttk.Frame(main_frame)
            progress_frame.pack(fill=tk.X, pady=(0, 10))
            
            progress_label = ttk.Label(progress_frame, text="准备开始多重处理识别...")
            progress_label.pack(anchor=tk.W)
            
            progress_var = tk.DoubleVar()
            progress_bar = ttk.Progressbar(progress_frame, variable=progress_var, maximum=100)
            progress_bar.pack(fill=tk.X, pady=5)
            
            # 结果显示区域
            result_frame = ttk.LabelFrame(main_frame, text="识别结果对比", padding="10")
            result_frame.pack(fill=tk.BOTH, expand=True)
            
            # 创建可滚动的文本区域
            result_text = tk.Text(result_frame, height=25, width=80, wrap=tk.WORD)
            scrollbar_result = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=result_text.yview)
            result_text.configure(yscrollcommand=scrollbar_result.set)
            
            result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar_result.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 关闭按钮
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(fill=tk.X, pady=(10, 0))
            
            ttk.Button(button_frame, text="关闭", command=result_window.destroy).pack(side=tk.RIGHT)
            
            def update_progress(text, percent=None):
                """更新进度显示"""
                progress_label.config(text=text)
                if percent is not None:
                    progress_var.set(percent)
                result_window.update_idletasks()
            
            # 在线程外获取所有GUI变量的值，避免线程中访问tkinter变量
            x = int(self.x_var.get())
            y = int(self.y_var.get()) 
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            output_dir_config = self.output_var.get()
            
            def run_multi_recognition():
                """执行多重识别的函数"""
                try:
                    update_progress("正在截取屏幕...", 10)
                    
                    # 截取屏幕
                    screenshot = self.screen_capture.capture_screenshot(x, y, width, height)
                    if not screenshot:
                        update_progress("截屏失败!", 0)
                        result_text.delete(1.0, tk.END)
                        result_text.insert(tk.END, "错误: 截屏失败，请检查截图区域设置\n")
                        return
                    
                    update_progress("正在进行多重处理识别...", 30)
                    
                    # 执行多重处理识别
                    def progress_callback(current, total, variant_name):
                        percent = 30 + (60 * current / total)  # 30-90%的进度用于识别
                        update_progress(f"正在处理: {variant_name} ({current}/{total})", percent)
                    
                    results = self.multi_processor.recognize_all_variants(
                        screenshot, 
                        progress_callback=progress_callback
                    )
                    
                    update_progress("正在分析结果...", 95)
                    
                    # 分析并显示结果
                    analysis = self.multi_processor.analyze_and_compare_results(results)
                    
                    # 显示结果
                    result_text.delete(1.0, tk.END)
                    
                    # 显示最佳结果
                    result_text.insert(tk.END, "=== 推荐结果 (最高置信度) ===\n\n", "header")
                    best_result = analysis.get('best_result', {})
                    result_text.insert(tk.END, f"处理方式: {best_result.get('variant', '未知')}\n")
                    result_text.insert(tk.END, f"置信度: {best_result.get('confidence', 0):.2f}\n")
                    result_text.insert(tk.END, f"识别文本:\n{best_result.get('text', '无文本')}\n\n")
                    
                    # 显示统计信息
                    result_text.insert(tk.END, "=== 处理统计 ===\n\n", "header")
                    stats = analysis.get('statistics', {})
                    result_text.insert(tk.END, f"总处理数量: {stats.get('total_variants', 0)}\n")
                    result_text.insert(tk.END, f"成功识别: {stats.get('successful_recognitions', 0)}\n")
                    result_text.insert(tk.END, f"平均置信度: {stats.get('average_confidence', 0):.2f}\n")
                    result_text.insert(tk.END, f"最高置信度: {stats.get('max_confidence', 0):.2f}\n")
                    result_text.insert(tk.END, f"最低置信度: {stats.get('min_confidence', 0):.2f}\n\n")
                    
                    # 显示所有结果
                    result_text.insert(tk.END, "=== 所有识别结果 ===\n\n", "header")
                    for i, (variant_key, result_data) in enumerate(results.items(), 1):
                        variant_name = result_data.get('variant_info', {}).get('name', variant_key)
                        result_text.insert(tk.END, f"--- 结果 {i}: {variant_name} ---\n")
                        
                        # 显示EasyOCR结果
                        easy_result = result_data.get('easy_ocr', {})
                        if easy_result.get('text'):
                            result_text.insert(tk.END, f"EasyOCR文本: {easy_result.get('text')}\n")
                            result_text.insert(tk.END, f"EasyOCR字符数: {easy_result.get('char_count', 0)}\n")
                        
                        # 显示Ollama结果  
                        ollama_result = result_data.get('ollama', {})
                        if ollama_result.get('text'):
                            result_text.insert(tk.END, f"Ollama文本: {ollama_result.get('text')}\n")
                            result_text.insert(tk.END, f"Ollama字符数: {ollama_result.get('char_count', 0)}\n")
                        
                        # 显示错误信息
                        if 'error' in result_data:
                            result_text.insert(tk.END, f"错误: {result_data['error']}\n")
                        
                        result_text.insert(tk.END, "\n")
                    
                    # 保存结果
                    output_dir = self.path_manager.resolve_output_dir(output_dir_config)
                    report_file = self.multi_processor.save_comprehensive_results(
                        screenshot, results, analysis, output_dir
                    )
                    
                    result_text.insert(tk.END, f"详细报告已保存至: {report_file}\n")
                    
                    # 如果有最佳结果，也保存为字幕
                    if best_result and best_result.get('text'):
                        # 生成带有多重处理标识的文件名
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        multi_filename = f"multi_process_subtitle_{timestamp}.txt"
                        filename = self.subtitle_manager.save_subtitle(
                            best_result['text'], 
                            multi_filename
                        )
                        result_text.insert(tk.END, f"最佳结果已保存为字幕: {filename}\n")
                    
                    update_progress("多重处理识别完成!", 100)
                    self.log_message(f"多重处理识别完成，共处理 {len(results)} 个变体")
                    
                except Exception as e:
                    update_progress("识别过程中发生错误!", 0)
                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, f"错误: {str(e)}\n")
                    self.log_message(f"多重处理识别错误: {str(e)}")
            
            # 配置文本标签样式
            result_text.tag_configure("header", font=("Arial", 10, "bold"), foreground="blue")
            
            # 在新线程中执行识别
            import threading
            thread = threading.Thread(target=run_multi_recognition)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动多重处理识别失败: {str(e)}")
            self.log_message(f"多重处理识别启动失败: {str(e)}")
    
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