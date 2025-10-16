#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多区域屏幕叠加管理器
支持同时显示多个独立的文本区域叠加
"""

import tkinter as tk
from typing import List, Dict, Tuple, Optional
import threading
import time
from .multi_text_processor import TextRegion


class MultiRegionOverlayWindow:
    """多区域叠加窗口"""
    
    def __init__(self, capture_x: int, capture_y: int, 
                 capture_width: int, capture_height: int,
                 style_integrator=None):
        self.capture_x = capture_x
        self.capture_y = capture_y
        self.capture_width = capture_width
        self.capture_height = capture_height
        self.style_integrator = style_integrator
        
        self.overlay_windows = []  # 存储多个叠加窗口
        self.region_windows = {}   # 区域ID到窗口的映射
        
    def create_multi_region_overlay(self, regions: List[TextRegion], 
                                  window_alpha: Optional[float] = None):
        """创建多区域叠加"""
        try:
            self.clear_all_overlays()
            
            for i, region in enumerate(regions):
                if not region.translation and not region.text:
                    continue
                
                # 计算原始窗口位置（相对于屏幕的绝对位置）
                x1, y1, x2, y2 = region.bbox
                window_x = self.capture_x + x1
                window_y = self.capture_y + y1
                original_width = x2 - x1
                original_height = y2 - y1
                
                # 根据翻译文本计算实际需要的窗口大小
                display_text = region.translation or region.text
                adjusted_width, adjusted_height = self._calculate_text_dimensions(
                    display_text, original_width, original_height
                )
                
                # 创建单个区域叠加窗口
                overlay_window = SingleRegionOverlay(
                    window_x, window_y, adjusted_width, adjusted_height,
                    region, self.style_integrator, window_alpha,
                    original_width, original_height  # 传递原始尺寸用于参考
                )
                
                if overlay_window.create_window():
                    self.overlay_windows.append(overlay_window)
                    self.region_windows[i] = overlay_window
                    
            return len(self.overlay_windows) > 0
            
        except Exception as e:
            print(f"创建多区域叠加失败: {e}")
            return False
    
    def _calculate_text_dimensions(self, text: str, original_width: int, original_height: int) -> Tuple[int, int]:
        """根据文本内容计算合适的窗口尺寸"""
        if not text:
            return original_width, original_height
        
        # 获取样式配置
        style_dict = {}
        if hasattr(self, 'style_integrator') and self.style_integrator:
            style_dict = self.style_integrator.get_style_dict()
        
        font_size = style_dict.get('font_size', 14)
        padding = style_dict.get('padding', 5)
        
        # 估算字符宽度（中文字符相对较宽）
        avg_char_width = font_size * 0.8  # 估算平均字符宽度
        chinese_char_ratio = len([c for c in text if ord(c) > 127]) / len(text) if text else 0
        if chinese_char_ratio > 0.5:  # 主要是中文
            avg_char_width = font_size * 1.0
        
        # 按行分割文本
        lines = text.split('\n')
        if not lines:
            lines = [text]
        
        # 计算最长行的宽度
        max_line_length = max(len(line) for line in lines) if lines else 0
        estimated_text_width = max_line_length * avg_char_width
        
        # 计算高度（行数 × 行高）
        line_height = font_size * 1.4  # 行高通常是字体大小的1.4倍
        estimated_text_height = len(lines) * line_height
        
        # 添加内边距
        total_width = estimated_text_width + padding * 2
        total_height = estimated_text_height + padding * 2
        
        # 应用扩展策略
        # X轴：确保宽度足够，最小为原始宽度的1.2倍
        min_width = max(original_width * 1.2, total_width)
        max_width = original_width * 3.0  # 最大不超过原始宽度的3倍
        adjusted_width = min(min_width, max_width)
        
        # Y轴：根据内容动态调整，但有合理的限制
        min_height = max(original_height, total_height)
        max_height = original_height * 2.5  # 最大不超过原始高度的2.5倍
        adjusted_height = min(min_height, max_height)
        
        return int(adjusted_width), int(adjusted_height)
    
    def clear_all_overlays(self):
        """清除所有叠加窗口"""
        for window in self.overlay_windows:
            try:
                window.destroy()
            except:
                pass
        
        self.overlay_windows.clear()
        self.region_windows.clear()
    
    def update_region_text(self, region_id: int, new_text: str):
        """更新特定区域的文本"""
        if region_id in self.region_windows:
            self.region_windows[region_id].update_text(new_text)
    
    def set_visibility(self, visible: bool):
        """设置所有叠加窗口的可见性"""
        for window in self.overlay_windows:
            window.set_visibility(visible)


class SingleRegionOverlay:
    """单个区域的叠加窗口"""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 region: TextRegion, style_integrator=None, 
                 window_alpha: Optional[float] = None,
                 original_width: int = None, original_height: int = None):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.region = region
        self.style_integrator = style_integrator
        self.window_alpha = window_alpha
        self.original_width = original_width or width
        self.original_height = original_height or height
        
        self.root = None
        self.label = None
        
    def create_window(self) -> bool:
        """创建叠加窗口"""
        try:
            # 创建顶层窗口
            self.root = tk.Toplevel()
            self.root.title("Region Overlay")
            
            # 设置窗口属性
            self.root.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
            self.root.overrideredirect(True)  # 无边框
            self.root.wm_attributes("-topmost", True)  # 置顶
            
            # 获取样式配置
            style_dict = {}
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
            
            # 设置背景和透明度
            bg_color = style_dict.get('background_color', '#000000')
            bg_alpha = style_dict.get('background_alpha', 0.8)
            
            # 根据背景透明度决定窗口策略
            if bg_alpha <= 0.3:
                # 高透明背景：使用transparentcolor
                self.root.config(bg='white')
                self.root.wm_attributes("-transparentcolor", "white")
                actual_bg = bg_color
            else:
                # 普通背景：直接设置背景色
                actual_bg = bg_color
                self.root.config(bg=actual_bg)
                
            # 设置窗口透明度
            if self.window_alpha is not None:
                self.root.wm_attributes("-alpha", self.window_alpha)
            
            # 创建文本标签
            display_text = self.region.translation or self.region.text
            
            # 文本处理和自动换行
            processed_text = self._process_text_for_display(display_text)
            
            # 动态计算字体大小（基于窗口大小调整）
            base_font_size = style_dict.get('font_size', 14)
            adjusted_font_size = self._calculate_font_size(processed_text, base_font_size)
            
            self.label = tk.Label(
                self.root,
                text=processed_text,
                font=(
                    style_dict.get('font_family', 'Microsoft YaHei'),
                    adjusted_font_size,
                    'bold' if style_dict.get('font_bold', False) else 'normal'
                ),
                fg=style_dict.get('font_color', '#FFFF00'),
                bg=actual_bg,
                wraplength=max(self.width - 20, 100),  # 自动换行
                justify='left',
                anchor='nw',
                padx=style_dict.get('padding', 5),
                pady=style_dict.get('padding', 5)
            )
            self.label.pack(fill='both', expand=True)
            
            # 如果使用transparentcolor，标签也需要相同背景
            if bg_alpha <= 0.3:
                self.label.config(bg=actual_bg)
            
            return True
            
        except Exception as e:
            print(f"创建区域叠加窗口失败: {e}")
            return False
    
    def _calculate_font_size(self, text: str, base_font_size: int) -> int:
        """根据文本长度和窗口大小动态调整字体大小"""
        if not text:
            return base_font_size
        
        # 计算文本行数和最长行长度
        lines = text.split('\n')
        max_line_length = max(len(line) for line in lines) if lines else 0
        line_count = len(lines)
        
        # 根据窗口宽度调整字体大小
        available_width = self.width - 20  # 减去内边距
        if max_line_length > 0:
            # 估算每字符需要的宽度
            char_width_ratio = available_width / max_line_length
            font_size_from_width = int(char_width_ratio * 0.8)  # 保守估算
        else:
            font_size_from_width = base_font_size
        
        # 根据窗口高度调整字体大小
        available_height = self.height - 20  # 减去内边距
        if line_count > 0:
            line_height_ratio = available_height / line_count
            font_size_from_height = int(line_height_ratio * 0.7)  # 行高通常是字体大小的1.4倍
        else:
            font_size_from_height = base_font_size
        
        # 取较小值以确保文本适合窗口
        adjusted_font_size = min(font_size_from_width, font_size_from_height)
        
        # 限制字体大小范围
        min_font_size = max(8, base_font_size // 2)  # 最小不小于8且不小于基础字体的一半
        max_font_size = base_font_size + 4  # 最大不超过基础字体+4
        
        return max(min_font_size, min(adjusted_font_size, max_font_size))
    
    def _process_text_for_display(self, text: str, max_line_length: int = 30) -> str:
        """处理文本以适合显示"""
        if not text:
            return ""
        
        # 按现有换行符分割
        lines = text.split('\n')
        processed_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 长行自动换行
            if len(line) <= max_line_length:
                processed_lines.append(line)
            else:
                # 尝试在标点符号处换行
                import re
                sentences = re.split(r'([。！？；，])', line)
                current_line = ""
                
                for sentence in sentences:
                    if len(current_line + sentence) <= max_line_length:
                        current_line += sentence
                    else:
                        if current_line:
                            processed_lines.append(current_line.strip())
                        current_line = sentence
                
                if current_line:
                    processed_lines.append(current_line.strip())
        
        return '\n'.join(processed_lines[:5])  # 最多显示5行
    
    def update_text(self, new_text: str):
        """更新文本内容"""
        if self.label:
            processed_text = self._process_text_for_display(new_text)
            self.label.config(text=processed_text)
    
    def set_visibility(self, visible: bool):
        """设置可见性"""
        if self.root:
            if visible:
                self.root.deiconify()
            else:
                self.root.withdraw()
    
    def destroy(self):
        """销毁窗口"""
        if self.root:
            try:
                self.root.destroy()
            except:
                pass
            self.root = None
            self.label = None


class MultiRegionOverlayManager:
    """多区域叠加管理器"""
    
    def __init__(self, style_integrator=None):
        self.style_integrator = style_integrator
        self.current_overlay = None
        self.auto_hide_timer = None
        
    def show_multi_region_overlay(self, capture_x: int, capture_y: int,
                                capture_width: int, capture_height: int,
                                regions: List[TextRegion], 
                                duration: int = 8) -> bool:
        """
        显示多区域叠加
        
        Args:
            capture_x, capture_y: 截图区域位置
            capture_width, capture_height: 截图区域大小
            regions: 文本区域列表
            duration: 显示时长（秒）
            
        Returns:
            bool: 是否成功显示
        """
        try:
            # 清除现有叠加
            self.hide_overlay()
            
            # 获取透明度设置
            window_alpha = None
            if self.style_integrator:
                style_dict = self.style_integrator.get_style_dict()
                bg_alpha = style_dict.get('background_alpha', 0.8)
                if bg_alpha <= 0.6:
                    window_alpha = bg_alpha
            
            # 创建多区域叠加
            self.current_overlay = MultiRegionOverlayWindow(
                capture_x, capture_y, capture_width, capture_height,
                self.style_integrator
            )
            
            success = self.current_overlay.create_multi_region_overlay(
                regions, window_alpha
            )
            
            if success:
                # 设置自动隐藏定时器
                self._set_auto_hide_timer(duration)
                print(f"多区域叠加显示成功，共 {len(regions)} 个区域")
                return True
            else:
                print("多区域叠加显示失败")
                return False
                
        except Exception as e:
            print(f"多区域叠加显示异常: {e}")
            return False
    
    def hide_overlay(self):
        """隐藏叠加"""
        if self.current_overlay:
            self.current_overlay.clear_all_overlays()
            self.current_overlay = None
            
        if self.auto_hide_timer:
            try:
                self.auto_hide_timer.cancel()
            except:
                pass
            self.auto_hide_timer = None
    
    def _set_auto_hide_timer(self, duration: int):
        """设置自动隐藏定时器"""
        if self.auto_hide_timer:
            try:
                self.auto_hide_timer.cancel()
            except:
                pass
        
        def hide_after_delay():
            time.sleep(duration)
            self.hide_overlay()
        
        self.auto_hide_timer = threading.Thread(target=hide_after_delay, daemon=True)
        self.auto_hide_timer.start()
    
    def is_overlay_active(self) -> bool:
        """检查是否有活跃的叠加"""
        return self.current_overlay is not None