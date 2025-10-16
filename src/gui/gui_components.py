#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI界面模块
处理图形用户界面相关功能
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk


class AreaSelector:
    """区域选择器"""
    
    def __init__(self, parent, callback):
        self.parent = parent
        self.callback = callback
    
    def start_selection(self):
        """开始选择区域 - 对外接口方法"""
        self.show_selection_dialog()
        
    def show_selection_dialog(self):
        """显示选择区域对话框"""
        select_window = tk.Toplevel(self.parent)
        select_window.title("选择区域")
        select_window.geometry("300x150")
        select_window.resizable(False, False)
        select_window.transient(self.parent)
        select_window.grab_set()
        
        # 居中显示
        select_window.geometry("+%d+%d" % (self.parent.winfo_rootx() + 50, self.parent.winfo_rooty() + 50))
        
        instruction_label = tk.Label(select_window, 
                                   text="点击开始选择区域\n然后拖拽鼠标选择截图区域", 
                                   font=("Arial", 12), 
                                   pady=20)
        instruction_label.pack()
        
        button_frame = tk.Frame(select_window)
        button_frame.pack(pady=10)
        
        start_button = tk.Button(button_frame, text="开始选择", 
                               command=lambda: self.start_area_selection(select_window),
                               bg="#4CAF50", fg="white", font=("Arial", 10))
        start_button.pack(side=tk.LEFT, padx=5)
        
        cancel_button = tk.Button(button_frame, text="取消", 
                                command=select_window.destroy,
                                bg="#f44336", fg="white", font=("Arial", 10))
        cancel_button.pack(side=tk.LEFT, padx=5)
    
    def start_area_selection(self, select_window):
        """开始区域选择"""
        select_window.destroy()
        self.parent.withdraw()  # 隐藏主窗口
        
        # 创建全屏透明覆盖窗口
        self.create_selection_overlay()
    
    def create_selection_overlay(self):
        """创建全屏选择覆盖层"""
        self.overlay = tk.Toplevel()
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)
        self.overlay.configure(bg='black')
        self.overlay.attributes('-topmost', True)
        
        # 创建画布
        self.canvas = tk.Canvas(self.overlay, highlightthickness=0, bg='black')
        self.canvas.pack(fill='both', expand=True)
        
        # 绑定鼠标事件
        self.canvas.bind('<Button-1>', self.on_mouse_press)
        self.canvas.bind('<B1-Motion>', self.on_mouse_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_mouse_release)
        
        # 绑定ESC键退出
        self.overlay.bind('<Escape>', self.cancel_selection)
        self.overlay.focus_set()
        
        # 添加提示文字
        screen_width = self.overlay.winfo_screenwidth()
        screen_height = self.overlay.winfo_screenheight()
        self.canvas.create_text(screen_width//2, 50, 
                              text="拖拽鼠标选择区域 | 按ESC取消", 
                              fill='white', font=('Arial', 16))
        
        # 初始化选择变量
        self.start_x = None
        self.start_y = None
        self.rect_id = None
    
    def on_mouse_press(self, event):
        """鼠标按下事件"""
        self.start_x = event.x
        self.start_y = event.y
        
        # 删除之前的矩形
        if self.rect_id:
            self.canvas.delete(self.rect_id)
    
    def on_mouse_drag(self, event):
        """鼠标拖拽事件"""
        if self.start_x is not None and self.start_y is not None:
            # 删除之前的矩形
            if self.rect_id:
                self.canvas.delete(self.rect_id)
            
            # 绘制新矩形
            self.rect_id = self.canvas.create_rectangle(
                self.start_x, self.start_y, event.x, event.y,
                outline='red', width=2, fill='', tags='selection'
            )
    
    def on_mouse_release(self, event):
        """鼠标释放事件"""
        if self.start_x is not None and self.start_y is not None:
            # 计算选择区域
            x1, y1 = self.start_x, self.start_y
            x2, y2 = event.x, event.y
            
            # 确保坐标正确（左上角到右下角）
            x = min(x1, x2)
            y = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            # 最小区域检查
            if width < 10 or height < 10:
                messagebox.showwarning("警告", "选择区域太小，请重新选择")
                self.cancel_selection()
                return
            
            # 关闭选择窗口
            self.finish_selection(x, y, width, height)
    
    def cancel_selection(self, event=None):
        """取消选择"""
        self.cleanup_selection()
    
    def finish_selection(self, x, y, width, height):
        """完成选择"""
        self.cleanup_selection()
        
        # 调用回调函数
        if self.callback:
            self.callback(x, y, width, height)
    
    def cleanup_selection(self):
        """清理选择相关资源"""
        if hasattr(self, 'overlay') and self.overlay:
            self.overlay.destroy()
        
        # 恢复主窗口
        self.parent.deiconify()
        self.parent.lift()
        self.parent.focus_set()
    
    def on_mouse_drag(self, event):
        """鼠标拖拽事件"""
        if self.start_x is not None and self.start_y is not None:
            # 删除之前的矩形
            if self.rect_id:
                self.canvas.delete(self.rect_id)
            
            # 绘制新的选择矩形
            self.rect_id = self.canvas.create_rectangle(
                self.start_x, self.start_y, event.x, event.y,
                outline='red', width=2, fill='white', stipple='gray25'
            )
    
    def on_mouse_release(self, event):
        """鼠标释放事件"""
        if self.start_x is not None and self.start_y is not None:
            # 计算选择区域
            x1, y1 = self.start_x, self.start_y
            x2, y2 = event.x, event.y
            
            # 确保坐标正确
            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            # 检查区域是否有效
            if width > 10 and height > 10:
                # 回调函数更新坐标
                self.callback(left, top, width, height)
            else:
                messagebox.showwarning("警告", "选择区域太小，请重新选择")
            
            # 关闭覆盖层并显示主窗口
            self.close_selection_overlay()
    
    def cancel_selection(self, event=None):
        """取消选择"""
        self.close_selection_overlay()
    
    def close_selection_overlay(self):
        """关闭选择覆盖层"""
        if hasattr(self, 'overlay'):
            self.overlay.destroy()
        self.parent.deiconify()  # 显示主窗口


class PreviewWindow:
    """预览窗口"""
    
    @staticmethod
    def show_preview(parent, screenshot):
        """显示预览窗口"""
        try:
            preview_window = tk.Toplevel(parent)
            preview_window.title("区域预览")
            
            # 调整图片大小以适应窗口
            max_size = 400
            width, height = screenshot.size
            ratio = min(max_size/width, max_size/height)
            new_width = int(width * ratio)
            new_height = int(height * ratio)
            
            screenshot = screenshot.resize((new_width, new_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(screenshot)
            
            label = ttk.Label(preview_window, image=photo)
            label.image = photo  # 保持引用
            label.pack(padx=10, pady=10)
            
        except Exception as e:
            messagebox.showerror("错误", f"预览失败: {str(e)}")


class SubtitleHistoryWindow:
    """字幕历史查看窗口"""
    
    @staticmethod
    def show_history(parent, subtitle_history):
        """显示字幕历史窗口"""
        if not subtitle_history:
            messagebox.showinfo("字幕历史", "暂无字幕历史记录")
            return
        
        # 创建字幕历史查看窗口
        history_window = tk.Toplevel(parent)
        history_window.title(f"字幕历史 - 共{len(subtitle_history)}条")
        history_window.geometry("600x400")
        
        # 创建滚动文本框
        frame = ttk.Frame(history_window)
        frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        text_widget = tk.Text(frame, wrap='word', font=('Arial', 10))
        scrollbar = ttk.Scrollbar(frame, orient='vertical', command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # 填充历史内容
        for entry in subtitle_history:
            text_widget.insert('end', f"[{entry['id']}] {entry['time']}\n")
            text_widget.insert('end', f"{entry['text']}\n")
            text_widget.insert('end', "-" * 50 + "\n\n")
        
        text_widget.config(state='disabled')  # 只读