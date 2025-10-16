"""
文本样式预设集成器
负责将样式预设功能集成到主程序中
"""

import tkinter as tk
from typing import Optional, Callable
try:
    from .text_style_presets import TextStylePresetManager, TextStylePreset
    from .text_style_selector import TextStylePresetSelector
except ImportError:
    from text_style_presets import TextStylePresetManager, TextStylePreset
    from text_style_selector import TextStylePresetSelector

class TextStyleIntegrator:
    """文本样式集成器"""
    
    def __init__(self, config_manager=None, log_callback: Optional[Callable[[str], None]] = None):
        self.config_manager = config_manager
        self.log_callback = log_callback or self._default_log
        
        # 组件实例
        self.preset_manager = TextStylePresetManager()
        self.preset_selector = None
        self.current_preset = None
        
        # 加载默认预设
        self._load_default_preset()
    
    def _default_log(self, message: str):
        """默认日志输出"""
        print(f"[TextStyle] {message}")
    
    def _load_default_preset(self):
        """加载默认预设"""
        preset_names = self.preset_manager.get_preset_names()
        if preset_names:
            self.current_preset = self.preset_manager.get_preset(preset_names[0])
            self._log(f"已加载默认样式预设: {self.current_preset.name}")
    
    def _log(self, message: str):
        """记录日志"""
        if self.log_callback:
            self.log_callback(message)
    
    def setup_gui(self, parent_frame: tk.Widget) -> TextStylePresetSelector:
        """在父框架中设置GUI组件"""
        try:
            self.preset_selector = TextStylePresetSelector(
                parent_frame, 
                self._on_preset_changed
            )
            self._log("文本样式选择器已初始化")
            return self.preset_selector
            
        except Exception as e:
            self._log(f"初始化文本样式选择器失败: {str(e)}")
            return None
    
    def _on_preset_changed(self, preset: TextStylePreset):
        """预设变更回调"""
        self.current_preset = preset
        self._log(f"文本样式已更改: {preset.name} - 颜色: {preset.font_color}, 背景: {preset.background_color}")
        
        # 如果有配置管理器，保存当前预设名称
        if self.config_manager:
            try:
                # 确保配置段存在
                if not self.config_manager.config.has_section('settings'):
                    self.config_manager.config.add_section('settings')
                # 保存当前预设名称到settings段
                self.config_manager.config.set('settings', 'current_text_style_preset', preset.name)
                self.config_manager.save_config()
                self._log(f"样式预设已保存: {preset.name}")
            except Exception as e:
                self._log(f"保存样式预设配置失败: {str(e)}")
    
    def get_current_preset(self) -> Optional[TextStylePreset]:
        """获取当前预设"""
        return self.current_preset
    
    def set_current_preset(self, preset: TextStylePreset):
        """设置当前预设 - 对外接口方法"""
        self._on_preset_changed(preset)
    
    def get_tkinter_font(self) -> tuple:
        """获取Tkinter字体配置"""
        if self.current_preset:
            return self.preset_manager.get_tkinter_font_tuple(self.current_preset)
        return ("Microsoft YaHei", 16, "bold")
    
    def get_font_color(self) -> str:
        """获取字体颜色"""
        if self.current_preset:
            return self.current_preset.font_color
        return "#FFFF00"
    
    def get_background_color(self) -> str:
        """获取背景颜色"""
        if self.current_preset:
            return self.current_preset.background_color
        return "#000000"
    
    def get_background_alpha(self) -> float:
        """获取背景透明度"""
        if self.current_preset:
            return self.current_preset.background_alpha
        return 0.8
    
    def get_padding(self) -> int:
        """获取边距"""
        if self.current_preset:
            return self.current_preset.padding
        return 8
    
    def get_border_config(self) -> tuple:
        """获取边框配置 (width, color)"""
        if self.current_preset:
            return (self.current_preset.border_width, self.current_preset.border_color)
        return (1, "#333333")
    
    def apply_style_to_widget(self, widget: tk.Widget):
        """将当前样式应用到widget"""
        try:
            if self.current_preset and hasattr(widget, 'config'):
                font_tuple = self.get_tkinter_font()
                widget.config(
                    font=font_tuple,
                    fg=self.get_font_color(),
                    bg=self.get_background_color()
                )
                self._log(f"样式已应用到组件: {widget.__class__.__name__}")
        except Exception as e:
            self._log(f"应用样式到组件失败: {str(e)}")
    
    def get_style_dict(self) -> dict:
        """获取样式字典，用于其他组件"""
        if not self.current_preset:
            self._log("获取样式字典: 使用默认样式（无当前预设）")
            return {
                'font_family': 'Microsoft YaHei',
                'font_size': 16,
                'font_bold': True,
                'font_color': '#FFFF00',
                'background_color': '#000000',
                'background_alpha': 0.8,
                'padding': 8,
                'border_width': 1,
                'border_color': '#333333'
            }
        
        self._log(f"获取样式字典: 使用预设 {self.current_preset.name} - 字体颜色: {self.current_preset.font_color}, 背景颜色: {self.current_preset.background_color}")
        return {
            'font_family': self.current_preset.font_family,
            'font_size': self.current_preset.font_size,
            'font_bold': self.current_preset.font_bold,
            'font_color': self.current_preset.font_color,
            'background_color': self.current_preset.background_color,
            'background_alpha': self.current_preset.background_alpha,
            'padding': self.current_preset.padding,
            'border_width': self.current_preset.border_width,
            'border_color': self.current_preset.border_color,
            'duration': getattr(self.current_preset, 'duration', 8)
        }
    
    def load_preset_from_config(self):
        """从配置文件加载预设"""
        if self.config_manager:
            try:
                preset_name = self.config_manager.get('settings', 'current_text_style_preset', fallback=None)
                if preset_name:
                    preset = self.preset_manager.get_preset(preset_name)
                    if preset:
                        self.current_preset = preset
                        self._log(f"从配置加载样式预设: {preset_name}")
                        
                        # 如果GUI已初始化，更新选择器
                        if self.preset_selector:
                            self.preset_selector.preset_var.set(preset_name)
                            self.preset_selector._load_preset(preset_name)
            except Exception as e:
                self._log(f"从配置加载样式预设失败: {str(e)}")
    
    def get_preview_text(self) -> str:
        """获取当前预设的预览文本"""
        if self.current_preset:
            return self.preset_manager.preview_preset(self.current_preset)
        return "未选择预设"