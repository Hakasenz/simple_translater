"""
文本样式预设管理器
负责管理文本叠加的字体、背景、大小和透明度预设
"""

import tkinter as tk
from tkinter import ttk
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import json
import os

@dataclass
class TextStylePreset:
    """文本样式预设数据类"""
    name: str
    font_family: str
    font_size: int
    font_color: str
    font_bold: bool
    background_color: str
    background_alpha: float  # 0.0-1.0
    padding: int
    border_width: int
    border_color: str
    duration: int = 8  # 字幕显示时长，单位秒，默认8秒

class TextStylePresetManager:
    """文本样式预设管理器"""
    
    def __init__(self, config_dir: str = "src"):
        self.config_dir = config_dir
        self.config_file = os.path.join(config_dir, "text_style_presets.json")
        self.presets = {}
        self._load_default_presets()
        self._load_user_presets()
    
    def _load_default_presets(self):
        """加载默认预设"""
        self.presets = {
            "经典黄字黑底": TextStylePreset(
                name="经典黄字黑底",
                font_family="Microsoft YaHei",
                font_size=16,
                font_color="#FFFF00",
                font_bold=True,
                background_color="#000000",
                background_alpha=0.8,
                padding=8,
                border_width=1,
                border_color="#333333",
                duration=8
            ),
            "清晰白字蓝底": TextStylePreset(
                name="清晰白字蓝底",
                font_family="Microsoft YaHei",
                font_size=14,
                font_color="#FFFFFF",
                font_bold=False,
                background_color="#1E3A8A",
                background_alpha=0.9,
                padding=6,
                border_width=0,
                border_color="#000000",
                duration=8
            ),
            "简约黑字白底": TextStylePreset(
                name="简约黑字白底",
                font_family="Arial",
                font_size=12,
                font_color="#000000",
                font_bold=False,
                background_color="#FFFFFF",
                background_alpha=0.95,
                padding=5,
                border_width=1,
                border_color="#CCCCCC",
                duration=8
            ),
            "护眼绿字深底": TextStylePreset(
                name="护眼绿字深底",
                font_family="Consolas",
                font_size=15,
                font_color="#00FF88",
                font_bold=True,
                background_color="#1A1A1A",
                background_alpha=0.85,
                padding=10,
                border_width=1,
                border_color="#444444",
                duration=8
            ),
            "透明橙字": TextStylePreset(
                name="透明橙字",
                font_family="Microsoft YaHei",
                font_size=18,
                font_color="#FF8800",
                font_bold=True,
                background_color="#000000",
                background_alpha=0.3,
                padding=4,
                border_width=2,
                border_color="#FF8800",
                duration=8
            ),
            "大字号红字": TextStylePreset(
                name="大字号红字",
                font_family="SimHei",
                font_size=20,
                font_color="#FF3333",
                font_bold=True,
                background_color="#FFFFFF",
                background_alpha=0.9,
                padding=12,
                border_width=2,
                border_color="#FF3333",
                duration=8
            )
        }
    
    def _load_user_presets(self):
        """加载用户自定义预设"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for name, preset_data in data.get('user_presets', {}).items():
                        # 移除旧的 text_alpha 参数（向后兼容）
                        preset_data.pop('text_alpha', None)
                        self.presets[name] = TextStylePreset(**preset_data)
        except Exception as e:
            print(f"加载用户预设失败: {e}")
    
    def save_user_presets(self):
        """保存用户自定义预设"""
        try:
            user_presets = {}
            default_names = {"经典黄字黑底", "清晰白字蓝底", "简约黑字白底", "护眼绿字深底", "透明橙字", "大字号红字"}
            
            for name, preset in self.presets.items():
                if name not in default_names:  # 只保存用户自定义的预设
                    user_presets[name] = {
                        'name': preset.name,
                        'font_family': preset.font_family,
                        'font_size': preset.font_size,
                        'font_color': preset.font_color,
                        'font_bold': preset.font_bold,
                        'background_color': preset.background_color,
                        'background_alpha': preset.background_alpha,
                        'padding': preset.padding,
                        'border_width': preset.border_width,
                        'border_color': preset.border_color
                    }
            
            os.makedirs(self.config_dir, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump({'user_presets': user_presets}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存用户预设失败: {e}")
    
    def get_preset(self, name: str) -> Optional[TextStylePreset]:
        """获取预设"""
        return self.presets.get(name)
    
    def get_preset_names(self) -> List[str]:
        """获取所有预设名称"""
        return list(self.presets.keys())
    
    def add_preset(self, preset: TextStylePreset) -> bool:
        """添加新预设"""
        try:
            self.presets[preset.name] = preset
            self.save_user_presets()
            return True
        except Exception as e:
            print(f"添加预设失败: {e}")
            return False
    
    def delete_preset(self, name: str) -> bool:
        """删除预设（不能删除默认预设）"""
        default_names = {"经典黄字黑底", "清晰白字蓝底", "简约黑字白底", "护眼绿字深底", "透明橙字", "大字号红字"}
        if name in default_names:
            return False
        
        if name in self.presets:
            del self.presets[name]
            self.save_user_presets()
            return True
        return False
    
    def get_tkinter_font_tuple(self, preset: TextStylePreset) -> Tuple[str, int, str]:
        """获取Tkinter字体元组格式"""
        weight = "bold" if preset.font_bold else "normal"
        return (preset.font_family, preset.font_size, weight)
    
    def get_rgba_color(self, color_hex: str, alpha: float) -> str:
        """将十六进制颜色转换为RGBA格式"""
        # 移除#号
        color_hex = color_hex.lstrip('#')
        # 转换为RGB
        r = int(color_hex[0:2], 16)
        g = int(color_hex[2:4], 16)
        b = int(color_hex[4:6], 16)
        # 返回RGBA格式
        return f"rgba({r}, {g}, {b}, {alpha})"
    
    def preview_preset(self, preset: TextStylePreset) -> str:
        """生成预设的文字描述预览"""
        bg_alpha_percent = int(preset.background_alpha * 100)
        bold_text = "粗体" if preset.font_bold else "普通"
        
        return (f"{preset.font_family} {preset.font_size}px {bold_text}\n"
                f"文字: {preset.font_color}\n"
                f"背景: {preset.background_color} ({bg_alpha_percent}%)\n"
                f"边距: {preset.padding}px")