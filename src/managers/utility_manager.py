#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具方法管理器 - 处理配置、历史记录和其他辅助功能
从main.py中拆分出工具和辅助方法
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import os


class UtilityManager:
    """工具方法管理器 - 处理配置、历史和辅助功能"""
    
    def __init__(self, app):
        """
        初始化工具管理器
        
        Args:
            app: 主应用实例
        """
        self.app = app
    
    def _ensure_all_config_items(self):
        """确保所有配置项都存在"""
        # 默认配置项
        default_configs = {
            'area': {
                'x': '100',
                'y': '100', 
                'width': '800',
                'height': '600'
            },
            'settings': {
                'interval': '5.0',
                'output_dir': 'output',
                'ocr_languages': 'ch_sim,en',
                'smart_crop': 'False',
                'text_overlay_enabled': 'True',
                'screen_overlay_enabled': 'True',
                'current_text_style_preset': '经典黄字黑底'
            }
        }
        
        # 检查并添加缺失的配置项
        for section, items in default_configs.items():
            if not self.app.config_manager.config.has_section(section):
                self.app.config_manager.config.add_section(section)
            
            for key, default_value in items.items():
                if not self.app.config_manager.config.has_option(section, key):
                    self.app.config_manager.config.set(section, key, default_value)
        
        # 保存配置
        self.app.config_manager.save_config()
    
    def save_settings(self):
        """保存当前设置到配置文件"""
        try:
            # 保存截图区域设置
            self.app.config_manager.set('area', 'x', self.app.x_var.get())
            self.app.config_manager.set('area', 'y', self.app.y_var.get())
            self.app.config_manager.set('area', 'width', self.app.width_var.get())
            self.app.config_manager.set('area', 'height', self.app.height_var.get())
            
            # 保存其他设置
            self.app.config_manager.set('settings', 'output_dir', self.app.output_var.get())
            self.app.config_manager.set('settings', 'smart_crop', str(self.app.smart_crop_var.get()))
            self.app.config_manager.set('settings', 'text_overlay_enabled', str(self.app.text_overlay_var.get()))
            self.app.config_manager.set('settings', 'screen_overlay_enabled', str(self.app.screen_overlay_var.get()))
            
            # 保存到文件
            self.app.config_manager.save_config()
            
            # 更新屏幕捕获的智能预处理设置
            self.app.screen_capture.set_smart_preprocessing(self.app.smart_crop_var.get())
            
            # 通知样式集成器保存当前样式预设
            if hasattr(self.app, 'style_integrator') and self.app.style_integrator:
                # TextStyleIntegrator 在预设更改时自动保存配置，无需手动调用
                pass
            
            self.app.log_message("设置已保存")
            messagebox.showinfo("保存成功", "设置已成功保存到配置文件")
            
        except Exception as e:
            error_msg = f"保存设置时发生错误: {str(e)}"
            self.app.log_message(error_msg)
            messagebox.showerror("保存失败", error_msg)
    
    def start_capture(self):
        """开始截取任务"""
        try:
            # 获取设置值
            x = int(self.app.x_var.get())
            y = int(self.app.y_var.get())
            width = int(self.app.width_var.get())
            height = int(self.app.height_var.get())
            
            # 启动截取任务
            self.app.capture_task.start_capture()
            
            self.app.start_button.config(state='disabled')
            self.app.stop_button.config(state='normal')
            self.app.log_message("截取任务已启动")
            
        except ValueError:
            messagebox.showerror("参数错误", "请输入有效的坐标和尺寸数值")
        except Exception as e:
            self.app.log_message(f"启动截取失败: {str(e)}")
            messagebox.showerror("启动失败", f"启动截取任务时发生错误: {str(e)}")
    
    def stop_capture(self):
        """停止截取任务"""
        self.app.capture_task.stop_capture()
        self.app.start_button.config(state='normal')
        self.app.stop_button.config(state='disabled')
        self.app.log_message("截取任务已停止")
    
    def stop_ollama_service(self):
        """停止Ollama服务"""
        stopped = self.app.ollama_service_manager.stop()
        if stopped:
            self.app.log_message("Ollama服务已停止")
        else:
            self.app.log_message("停止Ollama服务失败")
    
    def on_close(self):
        """程序关闭时的处理"""
        # 停止截取任务
        self.app.capture_task.stop_capture()
        # 停止Ollama服务（如果正在运行）
        self.stop_ollama_service()
        # 销毁窗口
        self.app.root.destroy()
    
    def clear_subtitle_history(self):
        """清空字幕历史"""
        result = messagebox.askyesno("确认", "确定要清空所有字幕历史记录吗？")
        if result:
            self.app.subtitle_manager.clear_history()
            self.app.log_message("字幕历史已清空")
    
    def view_subtitle_history(self):
        """查看字幕历史"""
        from gui.gui_components import SubtitleHistoryWindow
        SubtitleHistoryWindow(self.app.root, self.app.subtitle_manager)
    
    def view_cropped_images(self):
        """查看切割图像"""
        try:
            # 获取输出目录
            output_dir_config = self.app.config_manager.get('settings', 'output_dir')
            output_dir = self.app.path_manager.resolve_output_dir(output_dir_config)
            
            # 查找切割图像文件
            cropped_files = []
            slice_files = []
            
            if os.path.exists(output_dir):
                for file in os.listdir(output_dir):
                    if file.startswith('cropped_') and file.endswith('.png'):
                        cropped_files.append(file)
                    elif file.startswith(('slice_', 'ollama_slice_', 'test_slice_')) and file.endswith('.png'):
                        slice_files.append(file)
            
            # 按时间排序
            cropped_files.sort(reverse=True)
            slice_files.sort(reverse=True)
            
            if not cropped_files and not slice_files:
                messagebox.showinfo("提示", "没有找到切割图像文件")
                return
            
            # 创建查看窗口
            viewer_window = tk.Toplevel(self.app.root)
            viewer_window.title("切割图像查看器")
            viewer_window.geometry("600x500")
            viewer_window.grab_set()
            
            main_frame = ttk.Frame(viewer_window, padding="10")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 标题
            title_label = ttk.Label(main_frame, text="切割图像文件列表", font=("", 12, "bold"))
            title_label.pack(pady=(0, 10))
            
            # 创建笔记本控件（选项卡）
            notebook = ttk.Notebook(main_frame)
            notebook.pack(fill=tk.BOTH, expand=True)
            
            # 切割图像选项卡
            if cropped_files:
                cropped_frame = ttk.Frame(notebook)
                notebook.add(cropped_frame, text=f"智能切割图像 ({len(cropped_files)})")
                
                # 列表框
                listbox_frame = ttk.Frame(cropped_frame)
                listbox_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
                
                listbox = tk.Listbox(listbox_frame)
                scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL, command=listbox.yview)
                listbox.configure(yscrollcommand=scrollbar.set)
                
                listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                
                # 添加文件
                for file in cropped_files:
                    listbox.insert(tk.END, file)
                
                # 按钮
                button_frame = ttk.Frame(cropped_frame)
                button_frame.pack(fill=tk.X)
                
                def open_selected():
                    selection = listbox.curselection()
                    if selection:
                        filename = listbox.get(selection[0])
                        filepath = output_dir / filename
                        try:
                            os.startfile(str(filepath))
                        except Exception as e:
                            messagebox.showerror("错误", f"无法打开文件: {str(e)}")
                
                def open_folder():
                    try:
                        os.startfile(str(output_dir))
                    except Exception as e:
                        messagebox.showerror("错误", f"无法打开文件夹: {str(e)}")
                
                def delete_selected():
                    selection = listbox.curselection()
                    if selection:
                        filename = listbox.get(selection[0])
                        result = messagebox.askyesno("确认删除", f"确定要删除文件 '{filename}' 吗？")
                        if result:
                            try:
                                filepath = output_dir / filename
                                os.remove(str(filepath))
                                listbox.delete(selection[0])
                                self.app.log_message(f"已删除文件: {filename}")
                            except Exception as e:
                                messagebox.showerror("删除失败", f"删除文件失败: {str(e)}")
                
                ttk.Button(button_frame, text="打开选中文件", command=open_selected).pack(side=tk.LEFT, padx=(0, 5))
                ttk.Button(button_frame, text="打开文件夹", command=open_folder).pack(side=tk.LEFT, padx=5)
                ttk.Button(button_frame, text="删除选中文件", command=delete_selected).pack(side=tk.LEFT, padx=5)
                
                # 双击打开
                listbox.bind('<Double-Button-1>', lambda e: open_selected())
            
            # 区域切片选项卡
            if slice_files:
                slice_frame = ttk.Frame(notebook)
                notebook.add(slice_frame, text=f"区域切片 ({len(slice_files)})")
                
                # 列表框
                slice_listbox_frame = ttk.Frame(slice_frame)
                slice_listbox_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
                
                slice_listbox = tk.Listbox(slice_listbox_frame)
                slice_scrollbar = ttk.Scrollbar(slice_listbox_frame, orient=tk.VERTICAL, command=slice_listbox.yview)
                slice_listbox.configure(yscrollcommand=slice_scrollbar.set)
                
                slice_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                slice_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                
                # 添加切片文件
                for file in slice_files:
                    slice_listbox.insert(tk.END, file)
                
                # 按钮
                slice_button_frame = ttk.Frame(slice_frame)
                slice_button_frame.pack(fill=tk.X)
                
                def open_slice_selected():
                    selection = slice_listbox.curselection()
                    if selection:
                        filename = slice_listbox.get(selection[0])
                        filepath = output_dir / filename
                        try:
                            os.startfile(str(filepath))
                        except Exception as e:
                            messagebox.showerror("错误", f"无法打开文件: {str(e)}")
                
                ttk.Button(slice_button_frame, text="打开选中切片", command=open_slice_selected).pack(side=tk.LEFT, padx=(0, 5))
                ttk.Button(slice_button_frame, text="打开文件夹", command=open_folder).pack(side=tk.LEFT, padx=5)
                
                # 双击打开
                slice_listbox.bind('<Double-Button-1>', lambda e: open_slice_selected())
            
            # 关闭按钮
            ttk.Button(main_frame, text="关闭", command=viewer_window.destroy).pack(pady=(10, 0))
            
            self.app.log_message(f"切割图像查看器已打开，共 {len(cropped_files)} 个切割图像，{len(slice_files)} 个区域切片")
            
        except Exception as e:
            messagebox.showerror("错误", f"打开切割图像查看器失败: {str(e)}")
            self.app.log_message(f"切割图像查看器打开失败: {str(e)}")
    
    def on_smart_crop_changed(self):
        """智能切割选项改变时的处理"""
        enabled = self.app.smart_crop_var.get()
        self.app.screen_capture.set_smart_preprocessing(enabled)
        self.app.log_message(f"智能切割: {'启用' if enabled else '禁用'}")
    
    def on_text_overlay_changed(self):
        """文本叠加选项改变时的处理"""
        enabled = self.app.text_overlay_var.get()
        self.app.log_message(f"文本叠加: {'启用' if enabled else '禁用'}")
    
    def on_screen_overlay_changed(self):
        """屏幕叠加选项改变时的处理"""
        enabled = self.app.screen_overlay_var.get()
        self.app.log_message(f"屏幕叠加: {'启用' if enabled else '禁用'}")