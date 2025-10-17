"""
屏幕文本叠加管理器
在屏幕上直接显示文本叠加，而不是保存为图像文件
"""
import tkinter as tk
from tkinter import ttk
import time
import threading
from typing import List, Dict, Tuple, Optional
from text_style import TextStyleIntegrator


class ScreenOverlayWindow:
    """屏幕叠加窗口类"""
    
    def __init__(self, x, y, width, height, style_integrator=None):
        """
        初始化叠加窗口
        
        Args:
            x, y: 叠加区域左上角坐标
            width, height: 叠加区域大小
            style_integrator: 样式集成器
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.style_integrator = style_integrator
        self.overlay_window = None
        self.text_labels = []
        self.is_showing = False
        
    def create_overlay_window(self, window_alpha=None):
        """创建透明叠加窗口"""
        if self.overlay_window:
            self.destroy_overlay_window()
            
        # 创建顶层窗口
        self.overlay_window = tk.Toplevel()
        
        # 设置窗口属性
        self.overlay_window.title("文本叠加")
        self.overlay_window.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        
        # 设置窗口为无边框、置顶、透明背景
        self.overlay_window.overrideredirect(True)  # 无边框
        self.overlay_window.lift()  # 置顶
        self.overlay_window.wm_attributes("-topmost", True)  # 始终置顶
        self.overlay_window.wm_attributes("-transparentcolor", "white")  # 白色透明
        
        # 设置背景为透明色
        self.overlay_window.configure(bg='white')
        
        # 智能窗口透明度设置 - 优先保证文字清晰度
        if window_alpha is not None:
            try:
                if window_alpha <= 0.2:
                    # 完全透明背景 - 窗口保持不透明，只让白色透明
                    print(f"[DEBUG] 完全透明背景模式，窗口保持不透明")
                elif window_alpha <= 0.6:
                    # 半透明背景 - 适度降低窗口透明度
                    alpha = max(0.8, min(1.0, window_alpha + 0.4))
                    self.overlay_window.wm_attributes("-alpha", alpha)
                    print(f"[DEBUG] 半透明背景模式，窗口透明度: {alpha}")
                else:
                    # 不透明背景 - 窗口完全不透明
                    print(f"[DEBUG] 不透明背景模式，窗口保持不透明")
            except tk.TclError:
                print(f"[DEBUG] 系统不支持窗口透明度设置")
        else:
            print(f"[DEBUG] 使用默认窗口设置")
        
        # 让窗口点击穿透（Windows系统）
        try:
            self.overlay_window.wm_attributes("-disabled", True)
        except tk.TclError:
            # 在某些系统上可能不支持
            pass
        
        self.is_showing = True
        
    def add_text_overlay(self, text, x, y, style_dict=None, bbox=None):
        """
        在叠加窗口上添加文本
        
        Args:
            text: 要显示的文本
            x, y: 文本在叠加区域内的相对坐标
            style_dict: 样式字典，包含字体、颜色等配置
        """
        if not self.overlay_window:
            return
        
        # 使用样式字典或从样式集成器获取
        if style_dict is None:
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
                print(f"[DEBUG] 从样式集成器获取样式: 字体颜色={style_dict.get('font_color')}, 背景颜色={style_dict.get('background_color')}")
            else:
                style_dict = {
                    'font_family': 'Microsoft YaHei',
                    'font_size': 16,
                    'font_bold': True,
                    'font_color': '#FFFF00',
                    'background_color': '#000000',
                    'padding': 8,
                    'border_width': 1,
                    'border_color': '#333333'
                }
                print(f"[DEBUG] 使用默认样式: 字体颜色={style_dict.get('font_color')}, 背景颜色={style_dict.get('background_color')}")
        
        # 构建字体元组
        font_weight = "bold" if style_dict.get('font_bold', True) else "normal"
        font_tuple = (
            style_dict.get('font_family', 'Microsoft YaHei'),
            style_dict.get('font_size', 16),
            font_weight
        )

        # 智能文本处理和换行
        display_text = self._process_text_for_display(text, font_tuple, x, y)

        # 获取透明度设置
        bg_alpha = style_dict.get('background_alpha', 0.8)
        
        print(f"[DEBUG] 透明度设置: 背景={bg_alpha}")
        
        # 确保文字始终清晰 - 使用高对比度颜色和清晰设置
        font_color = style_dict.get('font_color', '#FFFF00')
        
        # 背景处理 - 根据透明度提供不同的背景效果
        if bg_alpha <= 0.2:  # 完全透明背景
            bg_color = 'white'  # 使用窗口透明色
            relief_style = tk.FLAT
            border_width = 0
            # 为了文字清晰度，添加文字阴影效果（通过边框模拟）
            print(f"[DEBUG] 使用完全透明背景")
        elif bg_alpha <= 0.6:  # 半透明背景
            bg_color = style_dict.get('background_color', '#000000')
            relief_style = tk.FLAT
            border_width = 1
            print(f"[DEBUG] 使用半透明背景: {bg_color}")
        else:  # 不透明背景
            bg_color = style_dict.get('background_color', '#000000')
            relief_style = tk.RAISED
            border_width = style_dict.get('border_width', 1)
            print(f"[DEBUG] 使用不透明背景: {bg_color}")
        
        # 增强文字清晰度 - 使用更大的内边距确保文字不被裁切
        padding_x = max(8, style_dict.get('padding', 8))
        padding_y = max(6, style_dict.get('padding', 8) // 2)
        
        # 创建高清晰度文本标签
        label = tk.Label(
            self.overlay_window,
            text=display_text,
            font=font_tuple,
            fg=font_color,
            bg=bg_color,
            relief=relief_style,
            borderwidth=border_width,
            padx=padding_x,
            pady=padding_y,
            # 确保文字渲染质量
            justify=tk.LEFT,
            anchor='nw'
        )
        
        print(f"[DEBUG] 标签样式: 背景色={bg_color}, 文字色={font_color}, 边框={relief_style}, 内边距=({padding_x}, {padding_y})")

        # 计算相对位置，确保在窗口范围内
        rel_x = max(0, min(x, self.width - 50))  # 确保不超出窗口边界
        rel_y = max(0, min(y, self.height - 30))
        
        print(f"[DEBUG] 标签放置: 原始位置({x}, {y}) -> 实际位置({rel_x}, {rel_y}), 窗口大小({self.width}, {self.height})")
        print(f"[DEBUG] 显示文本: {display_text[:100]}{'...' if len(display_text) > 100 else ''}")

        label.place(x=rel_x, y=rel_y)
        self.text_labels.append(label)
    
    def _process_text_for_display(self, text, font_tuple, start_x, start_y):
        """智能处理文本显示，支持自动换行和长文本处理"""
        print(f"[DEBUG] 原始文本: {text[:100]}{'...' if len(text) > 100 else ''}")
        
        # 简单的文本长度控制 - 基于屏幕区域大小
        available_width = self.width - start_x - 40  # 留出边距
        font_size = font_tuple[1] if len(font_tuple) > 1 else 16
        
        # 根据字体大小粗略估算每行字符数
        estimated_char_width = font_size * 0.6  # 中文字符大概是字体大小的0.6倍
        max_chars_per_line = max(15, int(available_width / estimated_char_width))
        max_lines = max(3, int((self.height - start_y - 40) / (font_size + 5)))  # 每行高度约为字体大小+5
        
        print(f"[DEBUG] 显示参数: 可用宽度={available_width}, 每行字符={max_chars_per_line}, 最大行数={max_lines}")
        
        # 简单分行处理
        if len(text) <= max_chars_per_line:
            # 文本足够短，直接显示
            print(f"[DEBUG] 短文本，直接显示: {text}")
            return text
        
        # 长文本分行
        lines = []
        remaining_text = text
        
        for line_num in range(max_lines):
            if not remaining_text:
                break
                
            if len(remaining_text) <= max_chars_per_line:
                # 剩余文本能放在一行
                lines.append(remaining_text)
                break
            else:
                # 需要截断
                line_text = remaining_text[:max_chars_per_line]
                
                # 尝试在标点符号处截断
                for i in range(len(line_text) - 1, max(0, len(line_text) - 10), -1):
                    if line_text[i] in '。！？，；、 ':
                        line_text = remaining_text[:i + 1]
                        break
                
                lines.append(line_text)
                remaining_text = remaining_text[len(line_text):].strip()
        
        # 如果还有剩余文本，最后一行加省略号
        if remaining_text and lines:
            if len(lines[-1]) > 3:
                lines[-1] = lines[-1][:-3] + "..."
        
        result = '\n'.join(lines)
        print(f"[DEBUG] 分行结果: {len(lines)}行, 内容: {result[:100]}{'...' if len(result) > 100 else ''}")
        
        return result
        
    def clear_text_overlays(self):
        """清除所有文本叠加"""
        for label in self.text_labels:
            try:
                label.destroy()
            except tk.TclError:
                pass
        self.text_labels.clear()
        
    def destroy_overlay_window(self):
        """销毁叠加窗口"""
        if self.overlay_window:
            try:
                self.overlay_window.destroy()
            except tk.TclError:
                pass
            self.overlay_window = None
            self.text_labels.clear()
            self.is_showing = False
            
    def is_visible(self):
        """检查叠加窗口是否可见"""
        return self.is_showing and self.overlay_window is not None


class ScreenTextOverlayManager:
    """屏幕文本叠加管理器"""
    
    def __init__(self, style_integrator=None):
        """初始化叠加管理器"""
        self.overlay_window = None
        self.style_integrator = style_integrator
        self.text_coordinates = []  # 存储文本坐标信息
        self.capture_area = (0, 0, 800, 200)  # 默认截图区域
        self.auto_hide_timer = None
        self.display_duration = 5  # 默认显示5秒
        
    def set_capture_area(self, x, y, width, height):
        """
        设置截图区域
        
        Args:
            x, y: 区域左上角坐标
            width, height: 区域大小
        """
        self.capture_area = (x, y, width, height)
        
    def extract_text_coordinates(self, ocr_results):
        """
        从OCR结果提取文本坐标
        
        Args:
            ocr_results: EasyOCR返回的结果列表
        """
        self.text_coordinates.clear()
        
        for result in ocr_results:
            if len(result) >= 2:
                bbox_points = result[0]  # 四个角点
                text = result[1]
                confidence = result[2] if len(result) > 2 else 0.0
                
                # 计算边界框
                x_coords = [point[0] for point in bbox_points]
                y_coords = [point[1] for point in bbox_points]
                
                x1, x2 = min(x_coords), max(x_coords)
                y1, y2 = min(y_coords), max(y_coords)
                
                self.text_coordinates.append({
                    'text': text,
                    'bbox': (int(x1), int(y1), int(x2), int(y2)),
                    'confidence': confidence
                })
    
    def show_text_overlay(self, recognized_texts, display_duration=None):
        """
        在屏幕上显示文本叠加
        
        Args:
            recognized_texts: 识别结果字典 {"原文": "翻译文本"}
            display_duration: 显示时长（秒），None表示使用默认时长
        """
        if not self.text_coordinates:
            return False
            
        # 获取截图区域
        x, y, width, height = self.capture_area
        
        # 创建叠加窗口
        if self.overlay_window:
            self.overlay_window.destroy_overlay_window()
            
        # 获取样式中的透明度设置 - 优先保证文字清晰
        window_alpha = None  # 默认不设置窗口透明度
        if self.style_integrator:
            style_dict = self.style_integrator.get_style_dict()
            bg_alpha = style_dict.get('background_alpha', 0.8)
            
            # 根据背景透明度决定窗口透明度策略
            if bg_alpha <= 0.6:  # 需要透明/半透明背景时
                window_alpha = bg_alpha
                
            print(f"[DEBUG] 文字清晰优先 - 背景透明度={bg_alpha}, 窗口透明度={'不设置' if window_alpha is None else window_alpha}")
            
        self.overlay_window = ScreenOverlayWindow(x, y, width, height, self.style_integrator)
        self.overlay_window.create_overlay_window(window_alpha)
        
        # 添加文本叠加
        for coord_info in self.text_coordinates:
            original_text = coord_info['text']
            bbox = coord_info['bbox']
            # 查找对应的翻译文本
            overlay_text = recognized_texts.get(original_text, original_text)
            # 计算在叠加窗口中的相对位置
            rel_x = bbox[0] - x  # 相对于截图区域的X坐标
            rel_y = bbox[1] - y  # 相对于截图区域的Y坐标
            
            # 添加文本叠加，传递 bbox
            self.overlay_window.add_text_overlay(
                overlay_text,
                rel_x,
                rel_y,
                style_dict=None,  # 让add_text_overlay使用内部样式获取逻辑
                bbox=(rel_x, rel_y, bbox[2] - x, bbox[3] - y)
            )
        
        # 设置自动隐藏
        duration = display_duration if display_duration is not None else self.display_duration
        self._set_auto_hide_timer(duration)
        
        return True
    
    def _set_auto_hide_timer(self, duration):
        """设置自动隐藏计时器"""
        if self.auto_hide_timer:
            try:
                self.auto_hide_timer.cancel()
            except:
                pass
        
        def hide_overlay():
            if self.overlay_window:
                self.overlay_window.destroy_overlay_window()
                
        self.auto_hide_timer = threading.Timer(duration, hide_overlay)
        self.auto_hide_timer.start()
    
    def hide_overlay(self):
        """手动隐藏叠加"""
        if self.overlay_window:
            self.overlay_window.destroy_overlay_window()
        
        if self.auto_hide_timer:
            try:
                self.auto_hide_timer.cancel()
            except:
                pass
    
    def is_overlay_visible(self):
        """检查叠加是否可见"""
        return self.overlay_window and self.overlay_window.is_visible()
    
    def set_display_duration(self, duration):
        """
        设置显示时长
        
        Args:
            duration: 显示时长（秒）
        """
        self.display_duration = duration
    
    def clear_coordinates(self):
        """清除坐标记录"""
        self.text_coordinates.clear()


class ScreenOverlayIntegrator:
    """屏幕叠加集成器"""
    
    def __init__(self, config_manager, style_integrator=None):
        """
        初始化集成器
        
        Args:
            config_manager: 配置管理器
            style_integrator: 样式集成器
        """
        self.config_manager = config_manager
        self.style_integrator = style_integrator
        self.overlay_manager = ScreenTextOverlayManager(style_integrator)
        
    def is_screen_overlay_enabled(self):
        """检查是否启用屏幕叠加"""
        # 尝试两个可能的配置键名
        enabled = self.config_manager.getboolean('settings', 'screen_overlay_enabled', fallback=None)
        if enabled is None:
            enabled = self.config_manager.getboolean('settings', 'screen_overlay', fallback=False)
        return enabled
    
    def setup_capture_area(self, x, y, width, height):
        """设置截图区域"""
        self.overlay_manager.set_capture_area(x, y, width, height)
    
    def extract_and_show_overlay(self, screenshot, ocr_reader, recognized_texts, log_callback=None):
        """
        提取坐标并显示屏幕叠加
        
        Args:
            screenshot: 截图图像
            ocr_reader: OCR读取器
            recognized_texts: 识别结果字典
            log_callback: 日志回调函数
            
        Returns:
            bool: 是否成功显示
        """
        if not self.is_screen_overlay_enabled():
            return False
            
        try:
            if log_callback:
                log_callback("正在提取文本坐标用于屏幕叠加...")
            
            # 提取文本坐标
            import numpy as np
            ocr_results = ocr_reader.readtext(np.array(screenshot))
            self.overlay_manager.extract_text_coordinates(ocr_results)
            
            # 获取样式中的显示时长
            duration = 8
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
                duration = style_dict.get('duration', 8)
            # 显示叠加，传递时长
            success = self.overlay_manager.show_text_overlay(recognized_texts, display_duration=duration)
            
            if success and log_callback:
                log_callback("文本叠加已显示在屏幕上")
            elif log_callback:
                log_callback("无文本坐标信息，跳过屏幕叠加")
                
            return success
            
        except Exception as e:
            if log_callback:
                log_callback(f"屏幕叠加显示失败: {str(e)}")
            return False
    
    def hide_overlay(self):
        """隐藏叠加"""
        self.overlay_manager.hide_overlay()
    
    def set_display_duration(self, duration):
        """设置显示时长"""
        self.overlay_manager.set_display_duration(duration)
    
    def show_simple_overlay(self, x, y, width, height, text, duration=5):
        """
        显示简单的屏幕叠加
        
        Args:
            x, y: 截图区域位置
            width, height: 截图区域大小  
            text: 要显示的文本
            duration: 显示时长（秒）
            
        Returns:
            bool: 是否成功显示
        """
        try:
            # 设置截图区域
            self.overlay_manager.set_capture_area(x, y, width, height)
            
            # 创建叠加窗口
            if self.overlay_manager.overlay_window:
                self.overlay_manager.overlay_window.destroy_overlay_window()
                
            # 获取样式中的透明度设置 - 确保文字清晰
            window_alpha = None  # 默认不设置窗口透明度
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
                bg_alpha = style_dict.get('background_alpha', 0.8)
                # 只有需要透明/半透明背景时才设置窗口透明度
                if bg_alpha <= 0.6:
                    window_alpha = bg_alpha
                
            self.overlay_manager.overlay_window = ScreenOverlayWindow(x, y, width, height, self.style_integrator)
            self.overlay_manager.overlay_window.create_overlay_window(window_alpha)
            
            # 获取样式配置
            style_dict = None
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
            
            # 优化文本放置位置 - 所有文本都从左上角开始，确保完整显示
            display_x = 10  # 固定从左边开始，留出小边距
            display_y = 10  # 固定从上边开始，留出小边距
            
            print(f"[DEBUG] 窗口尺寸: {width}x{height}, 文本长度: {len(text)}, 显示位置: ({display_x}, {display_y})")
            print(f"[DEBUG] 显示文本内容: {text[:200]}{'...' if len(text) > 200 else ''}")
            
            self.overlay_manager.overlay_window.add_text_overlay(
                text, display_x, display_y, style_dict
            )
            
            # 设置自动隐藏
            self.overlay_manager._set_auto_hide_timer(duration)
            
            return True
            
        except Exception as e:
            print(f"简单屏幕叠加失败: {str(e)}")
            return False