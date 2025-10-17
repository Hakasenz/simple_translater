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
            app: 主应用程序实例，用于访问各种服务和配置
        """
        self.app = app
    
    def run_multi_region_recognition(self):
        """多区域独立识别和翻译"""
        try:
            # 创建结果窗口
            result_window = tk.Toplevel(self.app.root)
            result_window.title("多区域独立识别结果")
            result_window.geometry("1000x900")
            result_window.grab_set()
            result_window.resizable(True, True)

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
            ttk.Radiobutton(mode_frame, text="阿里云OCR模式 - 高速高精度", 
                           variable=mode_var, value="aliyun_ocr").pack(anchor=tk.W)

            # 集成阿里云OCR调用次数控件
            from services.aliyun_ocr_usage_widget import AliyunOCRUsageWidget
            aliyun_ocr_widget = AliyunOCRUsageWidget(main_frame, getattr(self.app, 'aliyun_ocr_service', None))
            
            def on_mode_change(*args):
                aliyun_ocr_widget.set_mode(mode_var.get())
            
            mode_var.trace_add('write', on_mode_change)
            aliyun_ocr_widget.set_mode(mode_var.get())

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
                    update_progress(f"使用{processing_mode}模式处理多区域文本...")

                    if processing_mode == "aliyun_ocr":
                        # 确保使用正确的阿里云OCR服务实例
                        aliyun_service = getattr(self.app, 'aliyun_ocr_service', None)
                        print(f"🔍 检查阿里云OCR服务:")
                        print(f"  主应用服务: {aliyun_service}")
                        print(f"  主应用服务类型: {type(aliyun_service)}")
                        print(f"  MultiTextProcessor服务: {self.app.multi_text_processor.aliyun_ocr_service}")
                        print(f"  MultiTextProcessor服务类型: {type(self.app.multi_text_processor.aliyun_ocr_service)}")
                        
                        # 检查app对象的所有属性
                        app_attrs = [attr for attr in dir(self.app) if 'aliyun' in attr.lower()]
                        print(f"  app对象中包含aliyun的属性: {app_attrs}")
                        
                        if aliyun_service and self.app.multi_text_processor.aliyun_ocr_service:
                            print(f"🔍 确保使用主应用的阿里云OCR服务")
                            # 确保MultiTextProcessor使用主应用的服务实例
                            self.app.multi_text_processor.aliyun_ocr_service = aliyun_service
                        elif not aliyun_service:
                            print(f"❌ 主应用的阿里云OCR服务不存在")
                            # 尝试重新创建服务
                            try:
                                from services.aliyun_ocr_service import AliyunOCRService
                                print(f"🔍 重新创建服务时的配置检查:")
                                print(f"  config_manager: {self.app.config_manager}")
                                print(f"  config_manager类型: {type(self.app.config_manager)}")
                                
                                access_key_id = self.app.config_manager.get('aliyun_ocr', 'access_key_id', fallback=None)
                                access_key_secret = self.app.config_manager.get('aliyun_ocr', 'access_key_secret', fallback=None)
                                
                                print(f"  读取到的access_key_id: {access_key_id}")
                                print(f"  读取到的access_key_secret: {'***' if access_key_secret else None}")
                                print(f"  两个参数都存在: {bool(access_key_id and access_key_secret)}")
                                
                                if access_key_id and access_key_secret:
                                    print(f"🔄 尝试重新创建阿里云OCR服务...")
                                    aliyun_service = AliyunOCRService(access_key_id, access_key_secret)
                                    self.app.aliyun_ocr_service = aliyun_service
                                    self.app.multi_text_processor.aliyun_ocr_service = aliyun_service
                                    print(f"✅ 阿里云OCR服务重新创建成功")
                                else:
                                    print(f"❌ 配置参数缺失，无法重新创建服务")
                                    print(f"  尝试直接读取配置文件...")
                                    try:
                                        import configparser
                                        import os
                                        
                                        # 尝试多个可能的配置文件路径
                                        possible_paths = [
                                            'config/config.ini',
                                            './config/config.ini',
                                            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.ini'),
                                            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'config', 'config.ini')
                                        ]
                                        
                                        print(f"  当前工作目录: {os.getcwd()}")
                                        print(f"  __file__路径: {__file__}")
                                        
                                        config_found = False
                                        for path in possible_paths:
                                            abs_path = os.path.abspath(path)
                                            print(f"  尝试路径: {abs_path}")
                                            print(f"  路径存在: {os.path.exists(abs_path)}")
                                            
                                            if os.path.exists(abs_path):
                                                config = configparser.ConfigParser()
                                                config.read(abs_path, encoding='utf-8')
                                                print(f"  配置文件段落: {list(config.sections())}")
                                                
                                                if 'aliyun_ocr' in config.sections():
                                                    print(f"  aliyun_ocr段存在")
                                                    print(f"  aliyun_ocr段内容: {dict(config['aliyun_ocr'])}")
                                                    
                                                    direct_key_id = config.get('aliyun_ocr', 'access_key_id', fallback=None)
                                                    direct_key_secret = config.get('aliyun_ocr', 'access_key_secret', fallback=None)
                                                    print(f"  直接读取access_key_id: {direct_key_id}")
                                                    print(f"  直接读取access_key_secret: {'***' if direct_key_secret else None}")
                                                    
                                                    if direct_key_id and direct_key_secret:
                                                        print(f"🔄 使用直接读取的配置创建服务...")
                                                        aliyun_service = AliyunOCRService(direct_key_id, direct_key_secret)
                                                        self.app.aliyun_ocr_service = aliyun_service
                                                        self.app.multi_text_processor.aliyun_ocr_service = aliyun_service
                                                        print(f"✅ 使用直接配置创建服务成功")
                                                        config_found = True
                                                        break
                                                else:
                                                    print(f"  aliyun_ocr段不存在")
                                        
                                        if not config_found:
                                            print(f"❌ 在所有路径中都没有找到有效的aliyun_ocr配置")
                                            
                                    except Exception as direct_e:
                                        print(f"❌ 直接读取配置也失败: {direct_e}")
                            except Exception as e:
                                print(f"❌ 重新创建阿里云OCR服务失败: {e}")
                        elif not self.app.multi_text_processor.aliyun_ocr_service:
                            print(f"❌ MultiTextProcessor的阿里云OCR服务不存在")
                        
                        print(f"🔍 处理截图: {type(screenshot)}, 尺寸: {screenshot.size if hasattr(screenshot, 'size') else 'unknown'}")
                        regions = self.app.multi_text_processor.process_multi_text_image(
                            screenshot, processing_mode
                        )
                        print(f"🔍 OCR处理结果: {len(regions) if regions else 0} 个区域")
                        aliyun_ocr_widget.update_count()
                    else:
                        regions = self.app.multi_text_processor.process_multi_text_image(
                            screenshot, processing_mode
                        )

                    if not regions:
                        print(f"❌ 最终结果: 未检测到任何文本区域")
                        print(f"🔍 处理模式: {processing_mode}")
                        print(f"🔍 截图信息: {type(screenshot)}")
                        if hasattr(screenshot, 'size'):
                            print(f"🔍 截图尺寸: {screenshot.size}")
                        if hasattr(screenshot, 'mode'):
                            print(f"🔍 截图模式: {screenshot.mode}")
                        result_text.insert(tk.END, "未检测到任何文本区域\n")
                        return
                    
                    print(f"✅ 成功检测到 {len(regions)} 个文本区域")

                    result_text.insert(tk.END, f"=== 多区域识别结果 ({processing_mode}模式) ===\n\n")
                    result_text.insert(tk.END, f"检测到 {len(regions)} 个文本区域\n\n")

                    # 显示识别结果
                    for i, region in enumerate(regions, 1):
                        result_text.insert(tk.END, f"--- 区域 {i} ---\n")
                        result_text.insert(tk.END, f"位置: {region.bbox}\n")
                        result_text.insert(tk.END, f"面积: {region.area} 像素\n")
                        result_text.insert(tk.END, f"置信度: {region.confidence:.2f}\n")
                        result_text.insert(tk.END, f"原文: {region.text}\n")
                        if region.translation:
                            result_text.insert(tk.END, f"翻译: {region.translation}\n")
                        result_text.insert(tk.END, "\n")

                    # 翻译处理
                    if any(region.text for region in regions):
                        update_progress("翻译文本区域...")
                        print(f"🔍 开始翻译处理，区域数量: {len(regions)}")
                        for i, region in enumerate(regions):
                            print(f"  区域{i+1}: '{region.text}' -> 翻译前: '{region.translation}'")
                        
                        translated_regions = self.app.multi_text_processor.translate_regions(
                            regions, batch_translate=True
                        )
                        
                        print(f"🔍 翻译处理完成，结果区域数量: {len(translated_regions)}")
                        for i, region in enumerate(translated_regions):
                            print(f"  区域{i+1}: '{region.text}' -> 翻译后: '{region.translation}'")
                        
                        result_text.insert(tk.END, "=== 翻译结果 ===\n\n")
                        for i, region in enumerate(translated_regions, 1):
                            if region.translation:
                                result_text.insert(tk.END, f"区域 {i} 翻译: {region.translation}\n")
                            else:
                                print(f"⚠️ 区域{i}没有翻译结果: '{region.text}'")
                        
                        update_progress("显示屏幕叠加...")
                        print(f"🔍 检查屏幕叠加设置...")
                        print(f"  screen_overlay对象: {self.app.screen_overlay}")
                        screen_overlay_enabled = self.app.screen_overlay.is_screen_overlay_enabled()
                        print(f"  屏幕叠加启用状态: {screen_overlay_enabled}")
                        
                        if screen_overlay_enabled:
                            success = self.app.multi_region_overlay.show_multi_region_overlay(
                                x, y, width, height, translated_regions, duration=10
                            )
                            if success:
                                result_text.insert(tk.END, "\n✅ 多区域屏幕叠加已显示！\n")
                                self.app.log_message("多区域屏幕叠加显示成功")
                            else:
                                result_text.insert(tk.END, "\n❌ 多区域屏幕叠加显示失败\n")
                        else:
                            result_text.insert(tk.END, "\n❌ 屏幕叠加未启用\n")

                        # 保存结果
                        update_progress("保存结果...")
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

                        # 使用智能排版保存字幕
                        if translated_regions:
                            # 导入TextRegion类
                            from managers.subtitle_manager import TextRegion
                            
                            # 转换为TextRegion对象
                            text_regions = []
                            for region in translated_regions:
                                if region.translation:  # 只包含有翻译的区域
                                    # 转换bbox格式：从(x1, y1, x2, y2)转换为[(x1,y1), (x2,y2), (x3,y3), (x4,y4)]
                                    x1, y1, x2, y2 = region.bbox
                                    converted_bbox = [
                                        (x1, y1),  # 左上
                                        (x2, y1),  # 右上
                                        (x2, y2),  # 右下
                                        (x1, y2)   # 左下
                                    ]
                                    
                                    text_region = TextRegion(
                                        text=region.translation,
                                        bbox=converted_bbox,
                                        confidence=region.confidence
                                    )
                                    text_regions.append(text_region)
                            
                            if text_regions:
                                # 使用智能排版保存
                                filename = f"multi_region_layout_{timestamp}.txt"
                                layout_file = self.app.subtitle_manager.save_subtitle_with_layout(text_regions, filename)
                                result_text.insert(tk.END, f"智能排版字幕已保存: {filename}\n")
                                
                                # 分析布局并显示
                                layout_analysis = self.app.subtitle_manager.analyze_text_layout(text_regions)
                                result_text.insert(tk.END, f"\n=== 布局分析 ===\n")
                                result_text.insert(tk.END, f"文本区域总数: {layout_analysis['total_regions']}\n")
                                result_text.insert(tk.END, f"布局分组数: {layout_analysis['layout_groups']}\n")
                                result_text.insert(tk.END, f"平均区域面积: {layout_analysis['average_area']:.0f} 像素\n")
                                result_text.insert(tk.END, f"平均置信度: {layout_analysis['average_confidence']:.2f}\n")
                                
                                # 显示阅读顺序预览
                                reading_order = layout_analysis['reading_order'][:3]  # 只显示前3个
                                preview = " → ".join(reading_order)
                                if len(layout_analysis['reading_order']) > 3:
                                    preview += "..."
                                result_text.insert(tk.END, f"阅读顺序预览: {preview}\n")
                            
                            # 同时保存传统的合并字幕（向后兼容）
                            combined_translation = "\n".join([
                                region.translation for region in translated_regions 
                                if region.translation
                            ])
                            
                            if combined_translation:
                                simple_filename = f"multi_region_simple_{timestamp}.txt"
                                self.app.subtitle_manager.save_subtitle(combined_translation, simple_filename)
                                result_text.insert(tk.END, f"传统字幕已保存: {simple_filename}\n")

                    update_progress("多区域识别完成！")

                except Exception as e:
                    result_text.insert(tk.END, f"\n❌ 错误: {str(e)}\n")
                    result_text.insert(tk.END, f"🔍 错误类型: {type(e).__name__}\n")
                    
                    # 打印完整的错误堆栈到终端
                    import traceback
                    print(f"❌ 多区域识别处理错误:")
                    print(f"错误类型: {type(e).__name__}")
                    print(f"错误信息: {str(e)}")
                    print(f"完整堆栈:")
                    traceback.print_exc()
                    
                    update_progress(f"错误: {str(e)}")

                finally:
                    progress_bar.stop()
                    start_button.config(state='normal')

            # 在新线程中运行
            def start_recognition_thread():
                thread = threading.Thread(target=run_recognition, daemon=True)
                thread.start()

            start_button.config(command=start_recognition_thread)

        except Exception as e:
            messagebox.showerror("错误", f"启动多区域识别失败: {str(e)}")
            self.app.log_message(f"多区域识别启动失败: {str(e)}")