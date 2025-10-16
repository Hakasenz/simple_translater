#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
识别处理器 - 处理各种识别相关的功能
从main.py中拆分出识别处理相关的方法
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import time
import os
import threading


class RecognitionProcessor:
    """识别处理器 - 处理各种识别功能"""
    
    def __init__(self, app):
        """
        初始化识别处理器
        
        Args:
            app: 主应用实例
        """
        self.app = app
    
    def run_ollama_recognition(self):
        """Ollama视觉识别入口，自动检查并启动服务"""
        # 1. 检查服务是否已启动
        if not self.app.ollama_service_manager.is_running():
            self.app.log_message("Ollama服务未运行，正在尝试启动...")
            started = self.app.ollama_service_manager.start()
            if started:
                self.app.log_message("Ollama服务已成功启动！")
            else:
                self.app.log_message("Ollama服务启动失败，请检查Ollama安装和端口！")
                messagebox.showerror("Ollama服务错误", "Ollama服务启动失败，请检查Ollama安装和端口！")
                return
        else:
            self.app.log_message("Ollama服务已在运行，无需重复启动")
        
        # 2. 执行原有Ollama识别流程
        self._run_ollama_recognition_workflow()

    def _run_ollama_recognition_workflow(self):
        """原有Ollama识别逻辑，供run_ollama_recognition调用"""
        # 创建进度窗口
        progress_window = tk.Toplevel(self.app.root)
        progress_window.title("Ollama识别进度")
        progress_window.geometry("400x200")
        progress_window.resizable(False, False)
        
        # 居中显示
        progress_window.transient(self.app.root)
        progress_window.grab_set()
        
        # 进度信息
        progress_frame = ttk.Frame(progress_window, padding="20")
        progress_frame.pack(fill=tk.BOTH, expand=True)
        
        progress_label = ttk.Label(progress_frame, text="准备开始Ollama识别...")
        progress_label.pack(pady=10)
        
        progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate')
        progress_bar.pack(fill=tk.X, pady=10)
        
        result_text = tk.Text(progress_frame, height=6, width=50)
        result_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        def update_progress(message):
            progress_label.config(text=message)
            progress_window.update()
        
        def run_recognition():
            try:
                progress_bar.start()
                
                # 获取截图
                update_progress("获取截图...")
                x, y = int(self.app.x_var.get()), int(self.app.y_var.get())
                width, height = int(self.app.width_var.get()), int(self.app.height_var.get())
                
                screenshot = self.app.screen_capture.capture_screenshot(x, y, width, height)
                if not screenshot:
                    raise Exception("截图失败")
                
                # 图像预处理
                update_progress("预处理图像...")
                from processors.image_preprocessor import ImagePreprocessor
                preprocessor = ImagePreprocessor()
                
                # 获取智能切割设置
                enable_smart_crop = self.app.smart_crop_var.get()
                processed_image, processing_info = preprocessor.preprocess_with_text_detection(
                    screenshot, enable_smart_crop=enable_smart_crop
                )
                
                # 记录切割信息
                crop_info = {
                    "used": processing_info.get('crop_applied', False),
                    "regions": processing_info.get('text_regions_found', 0),
                    "original_size": processing_info.get('original_size', screenshot.size),
                    "cropped_size": processed_image.size,
                    "reduction": 0,
                    "saved_path": None
                }
                
                if crop_info["used"]:
                    original_pixels = crop_info["original_size"][0] * crop_info["original_size"][1]
                    cropped_pixels = crop_info["cropped_size"][0] * crop_info["cropped_size"][1]
                    crop_info["reduction"] = ((original_pixels - cropped_pixels) / original_pixels) * 100
                    
                    # 保存切割后的图像
                    output_dir_config = self.app.config_manager.get('settings', 'output_dir')
                    output_dir_path = self.app.path_manager.resolve_output_dir(output_dir_config)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # 检测文本区域并可选择保存切片
                    text_regions = preprocessor._detect_text_regions(screenshot)
                    crop_info["regions"] = len(text_regions)
                    
                    if text_regions:
                        # 保存文字区域切片（如果启用）
                        save_slices = self.app.config_manager.getboolean('settings', 'save_region_slices', fallback=False)
                        if save_slices:
                            slice_files = preprocessor.save_text_region_slices(
                                screenshot, text_regions, str(output_dir_path), f"ollama_slice_{timestamp}"
                            )
                            crop_info['slice_count'] = len(slice_files)
                        
                    cropped_image = preprocessor._smart_crop_text_regions(screenshot, text_regions)
                    
                    # 保存切割图像  
                    cropped_filename = f"ollama_cropped_{timestamp}.png"
                    cropped_path = output_dir_path / cropped_filename
                    cropped_image.save(str(cropped_path))
                    crop_info["saved_path"] = str(cropped_path)
                    
                    if 'slice_count' in crop_info and crop_info['slice_count'] > 0:
                        self.app.log_message(f"智能切割: 减少{crop_info['reduction']:.1f}%背景，检测到{len(text_regions)}个文字区域，已保存{crop_info['slice_count']}个切片")
                    else:
                        self.app.log_message(f"智能切割: 减少{crop_info['reduction']:.1f}%背景，检测到{len(text_regions)}个文字区域（未保存切片）")
                
                # Ollama识别 - 两步模式
                update_progress("正在进行Ollama图像识别...")
                prompt = ("请仔细识别这张图片中的所有文字内容。"
                        "准确输出所有可见的文字，包括中文、英文、数字等。"
                        "保持文字的原始顺序和格式。"
                        "如果是中英文混合，请按原始顺序输出。"
                        "保持换行格式。")
                
                # 记录开始时间
                recognition_start = time.time()
                
                result, error = self.app.ollama_service.recognize_image(processed_image, prompt)
                
                # 记录识别时间
                recognition_time = time.time() - recognition_start
                
                # 如果识别成功，进行翻译
                translated_result = None
                translation_time = 0
                if result:
                    update_progress("正在翻译识别内容...")
                    translation_start = time.time()
                    translated_result, translation_error = self.app.ollama_service.translate_text(result)
                    translation_time = time.time() - translation_start
                    
                    if not translated_result:
                        self.app.log_message(f"翻译失败: {translation_error}")
                        # 如果翻译失败，使用原始识别结果
                        translated_result = result
                
                progress_bar.stop()
                
                if result:
                    update_progress("识别和翻译完成!")
                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, "=== Ollama识别与翻译结果 ===\\n\\n")
                    
                    # 添加性能和切割信息
                    result_text.insert(tk.END, f"⚡ 识别性能:\\n")
                    result_text.insert(tk.END, f"   • 识别耗时: {recognition_time:.2f} 秒\\n")
                    result_text.insert(tk.END, f"   • 翻译耗时: {translation_time:.2f} 秒\\n")
                    
                    if crop_info["used"]:
                        result_text.insert(tk.END, f"   • 智能切割: 已启用\\n")
                        result_text.insert(tk.END, f"   • 检测区域: {crop_info['regions']} 个\\n")
                        result_text.insert(tk.END, f"   • 原图尺寸: {crop_info['original_size'][0]}x{crop_info['original_size'][1]}\\n")
                        result_text.insert(tk.END, f"   • 切割尺寸: {crop_info['cropped_size'][0]}x{crop_info['cropped_size'][1]}\\n")
                        result_text.insert(tk.END, f"   • 背景减少: {crop_info['reduction']:.1f}%\\n")
                        if crop_info['saved_path']:
                            result_text.insert(tk.END, f"   • 切割图像: {os.path.basename(crop_info['saved_path'])}\\n")
                        if 'slice_count' in crop_info and crop_info['slice_count'] > 0:
                            result_text.insert(tk.END, f"   • 区域切片: {crop_info['slice_count']} 个文件\\n")
                    elif crop_info["regions"] > 0:
                        result_text.insert(tk.END, f"   • 智能切割: 检测到 {crop_info['regions']} 个区域，但未切割\\n")
                    else:
                        result_text.insert(tk.END, f"   • 智能切割: 未启用\\n")
                    
                    result_text.insert(tk.END, f"\\n📝 原始识别:\\n{result}\\n")
                    result_text.insert(tk.END, f"\\n🌐 翻译结果:\\n{translated_result}\\n")
                    result_text.insert(tk.END, "\\n\\n=== 识别与翻译完成 ===")
                    
                    # 保存结果（保存翻译后的内容作为字幕）
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"ollama_result_{timestamp}.txt"
                    subtitle_content = translated_result if translated_result else result
                    self.app.subtitle_manager.save_subtitle(subtitle_content, filename)
                    
                    # 保存文本叠加图像（如果启用，使用翻译结果）
                    output_dir_path = self.app.path_manager.resolve_output_dir(self.app.output_var.get())
                    self.app.text_overlay.save_overlay_image_ollama(
                        screenshot, subtitle_content, output_dir_path, self.app.log_message
                    )
                    
                    # 显示屏幕叠加（如果启用）
                    screen_overlay_enabled = self.app.screen_overlay.is_screen_overlay_enabled()
                    self.app.log_message(f"🔍 屏幕叠加检查: 启用状态={screen_overlay_enabled}")
                    
                    if screen_overlay_enabled:
                        try:
                            self.app.log_message(f"📍 准备在坐标({x}, {y})显示屏幕叠加，区域大小: {width}x{height}")
                            self.app.log_message(f"📝 叠加文本内容: {subtitle_content[:50]}{'...' if len(subtitle_content) > 50 else ''}")
                            success = self.app.screen_overlay.show_simple_overlay(
                                x, y, width, height, subtitle_content, 8
                            )
                            if success:
                                self.app.log_message("✅ 屏幕叠加已显示！请查看截图区域")
                            else:
                                self.app.log_message("❌ 屏幕叠加显示失败")
                        except Exception as e:
                            self.app.log_message(f"❌ 屏幕叠加显示异常: {str(e)}")
                    else:
                        self.app.log_message("❌ 屏幕叠加未启用，请在设置中勾选'屏幕实时文本叠加显示'并保存")
                    self.app.log_message(f"Ollama识别完成，结果已保存: {filename}")
                    
                else:
                    update_progress("识别失败!")
                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, f"识别失败: {error}\\n\\n")
                    result_text.insert(tk.END, "可能的原因:\\n")
                    result_text.insert(tk.END, "1. 图片内容不清晰\\n")
                    result_text.insert(tk.END, "2. 模型响应超时\\n")
                    result_text.insert(tk.END, "3. 网络连接问题\\n")
                    
            except Exception as e:
                progress_bar.stop()
                update_progress("发生错误!")
                result_text.delete(1.0, tk.END)
                result_text.insert(tk.END, f"发生错误: {str(e)}\\n")
        
        # 在新线程中执行识别
        thread = threading.Thread(target=run_recognition)
        thread.daemon = True
        thread.start()

    def multi_process_recognize(self):
        """多重处理识别"""
        try:
            # 创建结果窗口
            result_window = tk.Toplevel(self.app.root)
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
            ttk.Button(main_frame, text="关闭", command=result_window.destroy).pack(pady=10)
            
            def update_progress(text, percent=None):
                progress_label.config(text=text)
                if percent is not None:
                    progress_var.set(percent)
                result_window.update()
            
            def run_multi_recognition():
                try:
                    update_progress("获取截图...", 10)
                    
                    # 获取截图
                    x, y = int(self.app.x_var.get()), int(self.app.y_var.get())
                    width, height = int(self.app.width_var.get()), int(self.app.height_var.get())
                    
                    screenshot = self.app.screen_capture.capture_screenshot(x, y, width, height)
                    if not screenshot:
                        raise Exception("截图失败")
                    
                    update_progress("正在进行多重处理识别...", 30)
                    
                    # 设置进度回调
                    def progress_update(msg):
                        result_text.insert(tk.END, f"{msg}\\n")
                        result_window.update()
                    
                    # 执行多重处理识别
                    def progress_callback(current, total, variant_name):
                        percent = 30 + (current / total) * 50
                        update_progress(f"处理变体: {variant_name} ({current}/{total})", percent)
                    
                    results = self.app.multi_processor.recognize_all_variants(
                        screenshot, 
                        use_ollama=True,
                        progress_callback=progress_callback
                    )
                    
                    update_progress("分析结果...", 85)
                    analysis = self.app.multi_processor.analyze_and_compare_results(results)
                    
                    # 显示结果
                    result_text.insert(tk.END, "\\n=== 多重处理识别结果对比 ===\\n\\n")
                    
                    # 显示最佳结果
                    best_result = analysis.get('best_result')
                    if best_result:
                        result_text.insert(tk.END, f"🏆 最佳结果 ({best_result['method']}):\\n")
                        result_text.insert(tk.END, f"文本: {best_result.get('text', 'N/A')}\\n")
                        result_text.insert(tk.END, f"字符数: {best_result.get('char_count', 0)}\\n")
                        result_text.insert(tk.END, f"置信度: {best_result.get('confidence', 0):.2f}\\n\\n")
                    
                    # 显示各个变体的详细结果
                    for variant_name, result_data in results.items():
                        result_text.insert(tk.END, f"--- {variant_name} ---\\n")
                        
                        # 显示EasyOCR结果
                        easy_result = result_data.get('easy_ocr', {})
                        if easy_result.get('text'):
                            result_text.insert(tk.END, f"EasyOCR文本: {easy_result.get('text')}\\n")
                            result_text.insert(tk.END, f"EasyOCR字符数: {easy_result.get('char_count', 0)}\\n")
                        
                        # 显示Ollama结果  
                        ollama_result = result_data.get('ollama', {})
                        if ollama_result.get('text'):
                            result_text.insert(tk.END, f"Ollama文本: {ollama_result.get('text')}\\n")
                            result_text.insert(tk.END, f"Ollama字符数: {ollama_result.get('char_count', 0)}\\n")
                        
                        # 显示错误信息
                        if 'error' in result_data:
                            result_text.insert(tk.END, f"错误: {result_data['error']}\\n")
                        
                        result_text.insert(tk.END, "\\n")
                    
                    # 保存结果
                    output_dir_config = self.app.config_manager.get('settings', 'output_dir')
                    output_dir = self.app.path_manager.resolve_output_dir(output_dir_config)
                    report_file = self.app.multi_processor.save_comprehensive_results(
                        screenshot, results, analysis, output_dir
                    )
                    
                    result_text.insert(tk.END, f"详细报告已保存至: {report_file}\\n")
                    
                    # 保存文本叠加图像（如果启用）
                    overlay_path = self.app.text_overlay.save_overlay_image_multi(
                        screenshot, best_result, output_dir, 
                        lambda msg: result_text.insert(tk.END, f"{msg}\\n")
                    )
                    
                    if overlay_path:
                        result_text.insert(tk.END, f"文本叠加图像已保存至: {overlay_path}\\n")
                    
                    # 如果有最佳结果，也保存为字幕
                    if best_result and best_result.get('text'):
                        # 生成带有多重处理标识的文件名
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        multi_filename = f"multi_process_subtitle_{timestamp}.txt"
                        filename = self.app.subtitle_manager.save_subtitle(
                            best_result['text'], 
                            multi_filename
                        )
                        result_text.insert(tk.END, f"最佳结果已保存为字幕: {filename}\\n")
                    
                    update_progress("多重处理识别完成!", 100)
                    self.app.log_message(f"多重处理识别完成，共处理 {len(results)} 个变体")
                    
                except Exception as e:
                    update_progress("识别过程中发生错误!", 0)
                    result_text.insert(tk.END, f"\\n错误: {str(e)}\\n")
                    self.app.log_message(f"多重处理识别错误: {str(e)}")
            
            # 在新线程中运行识别
            thread = threading.Thread(target=run_multi_recognition)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动多重处理识别失败: {str(e)}")
            self.app.log_message(f"多重处理识别启动失败: {str(e)}")

    def run_multi_region_recognition(self):
        """多区域独立识别和翻译"""
        try:
            # 创建结果窗口
            result_window = tk.Toplevel(self.app.root)
            result_window.title("多区域独立识别结果")
            result_window.geometry("1000x900")
            result_window.grab_set()
            result_window.resizable(True, True)  # 允许调整大小
            
            # 界面布局
            main_frame = ttk.Frame(result_window, padding="10")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 进度显示
            progress_frame = ttk.Frame(main_frame)
            progress_frame.pack(fill=tk.X, pady=(0, 10))
            
            progress_label = ttk.Label(progress_frame, text="准备开始多区域识别...")
            progress_label.pack(anchor=tk.W)
            
            progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate')
            progress_bar.pack(fill=tk.X, pady=5)
            
            # 处理模式选择
            mode_frame = ttk.LabelFrame(main_frame, text="处理模式", padding="10")
            mode_frame.pack(fill=tk.X, pady=(0, 10))
            
            mode_var = tk.StringVar(value="hybrid")
            
            ttk.Radiobutton(mode_frame, text="混合模式（推荐）- OCR定位 + Ollama验证", 
                           variable=mode_var, value="hybrid").pack(anchor=tk.W)
            ttk.Radiobutton(mode_frame, text="区域分割模式 - 高精度独立处理", 
                           variable=mode_var, value="region_ollama").pack(anchor=tk.W)
            ttk.Radiobutton(mode_frame, text="OCR模式 - 快速但可能不完整", 
                           variable=mode_var, value="ocr_only").pack(anchor=tk.W)
            ttk.Radiobutton(mode_frame, text="Ollama整图模式 - 可能混合文本", 
                           variable=mode_var, value="ollama_only").pack(anchor=tk.W)
            
            # 结果显示
            result_frame = ttk.LabelFrame(main_frame, text="识别结果", padding="10")
            result_frame.pack(fill=tk.BOTH, expand=True)
            
            result_text = tk.Text(result_frame, wrap=tk.WORD)
            scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=result_text.yview)
            result_text.configure(yscrollcommand=scrollbar.set)
            
            result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # 按钮区域
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(fill=tk.X, pady=(10, 0))
            
            start_button = ttk.Button(button_frame, text="开始识别", width=15)
            start_button.pack(side=tk.LEFT, padx=(0, 10))
            
            close_button = ttk.Button(button_frame, text="关闭", width=10,
                                    command=result_window.destroy)
            close_button.pack(side=tk.RIGHT)
            
            # 确保按钮可见的调试信息
            print("按钮已创建: 开始识别, 关闭")
            
            def update_progress(message):
                progress_label.config(text=message)
                result_window.update()
            
            def run_recognition():
                try:
                    start_button.config(state='disabled')
                    progress_bar.start()
                    
                    # 获取截图
                    update_progress("获取截图...")
                    x, y = int(self.app.x_var.get()), int(self.app.y_var.get())
                    width, height = int(self.app.width_var.get()), int(self.app.height_var.get())
                    
                    screenshot = self.app.screen_capture.capture_screenshot(x, y, width, height)
                    if not screenshot:
                        raise Exception("截图失败")
                    
                    # 获取处理模式
                    processing_mode = mode_var.get()
                    
                    # 多区域处理
                    update_progress(f"使用{processing_mode}模式处理多区域文本...")
                    
                    regions = self.app.multi_text_processor.process_multi_text_image(
                        screenshot, processing_mode
                    )
                    
                    if not regions:
                        result_text.insert(tk.END, "未检测到任何文本区域\\n")
                        return
                    
                    result_text.insert(tk.END, f"=== 多区域识别结果 ({processing_mode}模式) ===\\n\\n")
                    result_text.insert(tk.END, f"检测到 {len(regions)} 个文本区域\\n\\n")
                    
                    # 显示识别结果
                    for i, region in enumerate(regions, 1):
                        result_text.insert(tk.END, f"--- 区域 {i} ---\\n")
                        result_text.insert(tk.END, f"位置: {region.bbox}\\n")
                        result_text.insert(tk.END, f"面积: {region.area} 像素\\n")
                        result_text.insert(tk.END, f"置信度: {region.confidence:.2f}\\n")
                        result_text.insert(tk.END, f"原文: {region.text}\\n")
                        
                        if region.translation:
                            result_text.insert(tk.END, f"翻译: {region.translation}\\n")
                        
                        result_text.insert(tk.END, "\\n")
                    
                    # 翻译处理
                    if any(region.text for region in regions):
                        update_progress("翻译文本区域...")
                        translated_regions = self.app.multi_text_processor.translate_regions(
                            regions, batch_translate=True
                        )
                        
                        # 更新显示的翻译结果
                        result_text.insert(tk.END, "=== 翻译结果 ===\\n\\n")
                        for i, region in enumerate(translated_regions, 1):
                            if region.translation:
                                result_text.insert(tk.END, f"区域 {i} 翻译: {region.translation}\\n")
                        
                        # 显示屏幕叠加
                        update_progress("显示屏幕叠加...")
                        screen_overlay_enabled = self.app.screen_overlay.is_screen_overlay_enabled()
                        
                        if screen_overlay_enabled:
                            success = self.app.multi_region_overlay.show_multi_region_overlay(
                                x, y, width, height, translated_regions, duration=10
                            )
                            
                            if success:
                                result_text.insert(tk.END, "\\n✅ 多区域屏幕叠加已显示！\\n")
                                self.app.log_message("多区域屏幕叠加显示成功")
                            else:
                                result_text.insert(tk.END, "\\n❌ 多区域屏幕叠加显示失败\\n")
                        else:
                            result_text.insert(tk.END, "\\n❌ 屏幕叠加未启用\\n")
                        
                        # 保存结果
                        update_progress("保存结果...")
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        
                        # 保存综合字幕
                        combined_translation = "\\n".join([
                            region.translation for region in translated_regions 
                            if region.translation
                        ])
                        
                        if combined_translation:
                            filename = f"multi_region_subtitle_{timestamp}.txt"
                            self.app.subtitle_manager.save_subtitle(combined_translation, filename)
                            result_text.insert(tk.END, f"字幕已保存: {filename}\\n")
                        
                        # 获取处理摘要
                        summary = self.app.multi_text_processor.get_processing_summary(translated_regions)
                        result_text.insert(tk.END, f"\\n=== 处理摘要 ===\\n")
                        result_text.insert(tk.END, f"总区域数: {summary['total_regions']}\\n")
                        result_text.insert(tk.END, f"已处理区域: {summary['processed_regions']}\\n")
                        result_text.insert(tk.END, f"已翻译区域: {summary['translated_regions']}\\n")
                        result_text.insert(tk.END, f"平均置信度: {summary['average_confidence']:.2f}\\n")
                        result_text.insert(tk.END, f"覆盖总面积: {summary['total_area_covered']} 像素\\n")
                    
                    update_progress("多区域识别完成！")
                    
                except Exception as e:
                    result_text.insert(tk.END, f"\\n❌ 错误: {str(e)}\\n")
                    update_progress(f"错误: {str(e)}")
                
                finally:
                    progress_bar.stop()
                    start_button.config(state='normal')
            
            start_button.config(command=run_recognition)
            
            # 在新线程中运行
            def start_recognition_thread():
                thread = threading.Thread(target=run_recognition, daemon=True)
                thread.start()
            
            start_button.config(command=start_recognition_thread)
            
        except Exception as e:
            messagebox.showerror("错误", f"启动多区域识别失败: {str(e)}")
            self.app.log_message(f"多区域识别启动失败: {str(e)}")