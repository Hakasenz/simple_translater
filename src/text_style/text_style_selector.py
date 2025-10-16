"""
文本样式预设选择器GUI组件
提供预设选择、预览和自定义功能
"""

import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
from typing import Callable, Optional
try:
    from .text_style_presets import TextStylePresetManager, TextStylePreset
except ImportError:
    from text_style_presets import TextStylePresetManager, TextStylePreset

class TextStylePresetSelector:
    """文本样式预设选择器"""
    
    def __init__(self, parent_frame: tk.Widget, on_preset_changed: Callable[[TextStylePreset], None]):
        self.parent_frame = parent_frame
        self.on_preset_changed = on_preset_changed
        self.preset_manager = TextStylePresetManager()
        self.current_preset = None
        
        # GUI变量
        self.preset_var = tk.StringVar()
        self.font_family_var = tk.StringVar()
        self.font_size_var = tk.IntVar()
        self.font_bold_var = tk.BooleanVar()
        self.font_color_var = tk.StringVar()
        self.bg_color_var = tk.StringVar()
        self.bg_alpha_var = tk.DoubleVar()
        self.padding_var = tk.IntVar()
        self.duration_var = tk.IntVar(value=8)  # 新增：字幕显示时长，单位秒
        
        self._create_widgets()
        self._load_first_preset()
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.LabelFrame(self.parent_frame, text="文本样式预设", padding="10")
        main_frame.pack(fill=tk.X, pady=5)
        
        # 预设选择行
        preset_frame = ttk.Frame(main_frame)
        preset_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(preset_frame, text="选择预设:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.preset_combo = ttk.Combobox(preset_frame, textvariable=self.preset_var, 
                                        values=self.preset_manager.get_preset_names(),
                                        state="readonly", width=15)
        self.preset_combo.pack(side=tk.LEFT, padx=5)
        self.preset_combo.bind('<<ComboboxSelected>>', self._on_preset_selected)
        
        ttk.Button(preset_frame, text="预览", command=self._show_preview).pack(side=tk.LEFT, padx=5)
        ttk.Button(preset_frame, text="新建", command=self._create_custom_preset).pack(side=tk.LEFT, padx=5)
        ttk.Button(preset_frame, text="删除", command=self._delete_preset).pack(side=tk.LEFT, padx=5)
        
        # 快速调整面板（可折叠）
        self.adjustment_frame = ttk.LabelFrame(main_frame, text="快速调整", padding="5")
        self.adjustment_frame.pack(fill=tk.X, pady=5)
        
        # 字体设置行
        font_frame = ttk.Frame(self.adjustment_frame)
        font_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(font_frame, text="字体:").grid(row=0, column=0, sticky=tk.W, padx=5)
        
        font_combo = ttk.Combobox(font_frame, textvariable=self.font_family_var, 
                                 values=["Microsoft YaHei", "Arial", "SimHei", "Consolas", "Times New Roman"],
                                 width=12)
        font_combo.grid(row=0, column=1, padx=5)
        font_combo.bind('<KeyRelease>', self._on_setting_changed)
        font_combo.bind('<<ComboboxSelected>>', self._on_setting_changed)
        
        ttk.Label(font_frame, text="大小:").grid(row=0, column=2, sticky=tk.W, padx=5)
        size_spin = ttk.Spinbox(font_frame, from_=8, to=48, textvariable=self.font_size_var, width=5)
        size_spin.grid(row=0, column=3, padx=5)
        size_spin.bind('<KeyRelease>', self._on_setting_changed)
        
        ttk.Checkbutton(font_frame, text="粗体", variable=self.font_bold_var,
                       command=self._on_setting_changed).grid(row=0, column=4, padx=5)
        
        # 颜色设置行
        color_frame = ttk.Frame(self.adjustment_frame)
        color_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(color_frame, text="文字色:").grid(row=0, column=0, sticky=tk.W, padx=5)
        
        self.font_color_btn = tk.Button(color_frame, text="   ", width=3, 
                                       command=lambda: self._choose_color('font'))
        self.font_color_btn.grid(row=0, column=1, padx=5)
        
        ttk.Label(color_frame, text="背景色:").grid(row=0, column=2, sticky=tk.W, padx=5)
        
        self.bg_color_btn = tk.Button(color_frame, text="   ", width=3,
                                     command=lambda: self._choose_color('background'))
        self.bg_color_btn.grid(row=0, column=3, padx=5)
        
        # 背景透明度设置行
        alpha_frame = ttk.Frame(self.adjustment_frame)
        alpha_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(alpha_frame, text="背景透明度:").grid(row=0, column=0, sticky=tk.W, padx=5)
        bg_alpha_scale = ttk.Scale(alpha_frame, from_=0.0, to=1.0,
                                 variable=self.bg_alpha_var, orient=tk.HORIZONTAL, length=120)
        bg_alpha_scale.grid(row=0, column=1, padx=5)
        bg_alpha_scale.bind('<ButtonRelease-1>', self._on_setting_changed)
        
        self.bg_alpha_label = ttk.Label(alpha_frame, text="80%")
        self.bg_alpha_label.grid(row=0, column=5, padx=5)
        
        # 边距与时长设置
        padding_frame = ttk.Frame(self.adjustment_frame)
        padding_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(padding_frame, text="边距:").grid(row=0, column=0, sticky=tk.W, padx=5)
        padding_spin = ttk.Spinbox(padding_frame, from_=0, to=20, textvariable=self.padding_var, width=5)
        padding_spin.grid(row=0, column=1, padx=5)
        padding_spin.bind('<KeyRelease>', self._on_setting_changed)
        
        ttk.Label(padding_frame, text="显示时长(秒):").grid(row=0, column=2, sticky=tk.W, padx=5)
        duration_spin = ttk.Spinbox(padding_frame, from_=1, to=60, textvariable=self.duration_var, width=5)
        duration_spin.grid(row=0, column=3, padx=5)
        duration_spin.bind('<KeyRelease>', self._on_setting_changed)
        
        # 应用按钮
        ttk.Button(padding_frame, text="应用设置", command=self._apply_current_settings).grid(row=0, column=4, padx=20)
        
        # 绑定透明度变化事件
        self.bg_alpha_var.trace('w', self._update_alpha_labels)
    
    def _load_first_preset(self):
        """加载第一个预设"""
        preset_names = self.preset_manager.get_preset_names()
        if preset_names:
            self.preset_var.set(preset_names[0])
            self._load_preset(preset_names[0])
    
    def _on_preset_selected(self, event=None):
        """预设选择变化时的回调"""
        preset_name = self.preset_var.get()
        self._load_preset(preset_name)
    
    def _load_preset(self, preset_name: str):
        """加载指定预设"""
        preset = self.preset_manager.get_preset(preset_name)
        if preset:
            self.current_preset = preset
            
            # 更新GUI变量
            self.font_family_var.set(preset.font_family)
            self.font_size_var.set(preset.font_size)
            self.font_bold_var.set(preset.font_bold)
            self.font_color_var.set(preset.font_color)
            self.bg_color_var.set(preset.background_color)
            self.bg_alpha_var.set(preset.background_alpha)
            self.padding_var.set(preset.padding)
            self.duration_var.set(getattr(preset, 'duration', 8))
            
            # 更新颜色按钮
            self._update_color_buttons()
            
            # 通知外部
            if self.on_preset_changed:
                self.on_preset_changed(preset)
    
    def _update_color_buttons(self):
        """更新颜色按钮的显示"""
        try:
            self.font_color_btn.config(bg=self.font_color_var.get())
            self.bg_color_btn.config(bg=self.bg_color_var.get())
        except tk.TclError:
            # 颜色格式错误时使用默认颜色
            pass
    
    def _update_alpha_labels(self, *args):
        """更新透明度标签"""
        bg_percent = int(self.bg_alpha_var.get() * 100)
        self.bg_alpha_label.config(text=f"{bg_percent}%")
    
    def _choose_color(self, color_type: str):
        """选择颜色"""
        title = "选择文字颜色" if color_type == 'font' else "选择背景颜色"
        current_color = self.font_color_var.get() if color_type == 'font' else self.bg_color_var.get()
        
        try:
            color = colorchooser.askcolor(title=title, color=current_color)
            if color[1]:  # 用户选择了颜色
                if color_type == 'font':
                    self.font_color_var.set(color[1])
                else:
                    self.bg_color_var.set(color[1])
                self._update_color_buttons()
                self._on_setting_changed()
        except Exception as e:
            print(f"颜色选择失败: {e}")
    
    def _on_setting_changed(self, event=None):
        """设置变化时的回调"""
        # 标记为自定义设置
        if self.current_preset:
            self.preset_var.set(f"{self.current_preset.name} (已修改)")
    
    def _apply_current_settings(self):
        """应用当前设置"""
        try:
            # 创建当前设置的预设对象
            current_settings = TextStylePreset(
                name="当前设置",
                font_family=self.font_family_var.get(),
                font_size=self.font_size_var.get(),
                font_color=self.font_color_var.get(),
                font_bold=self.font_bold_var.get(),
                background_color=self.bg_color_var.get(),
                background_alpha=self.bg_alpha_var.get(),
                padding=self.padding_var.get(),
                border_width=1,
                border_color="#333333",
                duration=self.duration_var.get()
            )
            
            # 通知外部
            if self.on_preset_changed:
                self.on_preset_changed(current_settings)
                
        except Exception as e:
            messagebox.showerror("错误", f"应用设置失败: {str(e)}")
    
    def _show_preview(self):
        """显示预设预览"""
        preset_name = self.preset_var.get().replace(" (已修改)", "")
        preset = self.preset_manager.get_preset(preset_name)
        
        if preset:
            preview_text = self.preset_manager.preview_preset(preset)
            messagebox.showinfo(f"预设预览: {preset.name}", preview_text)
    
    def _create_custom_preset(self):
        """创建自定义预设"""
        # 创建简单的输入对话框
        dialog = tk.Toplevel()
        dialog.title("创建自定义预设")
        dialog.geometry("300x100")
        dialog.transient(self.parent_frame.winfo_toplevel())
        dialog.grab_set()
        
        ttk.Label(dialog, text="预设名称:").pack(pady=10)
        name_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=name_var, width=30)
        entry.pack(pady=5)
        entry.focus()
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        
        def save_preset():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("警告", "请输入预设名称")
                return
            
            if name in self.preset_manager.get_preset_names():
                messagebox.showwarning("警告", "预设名称已存在")
                return
            
            # 创建新预设
            new_preset = TextStylePreset(
                name=name,
                font_family=self.font_family_var.get(),
                font_size=self.font_size_var.get(),
                font_color=self.font_color_var.get(),
                font_bold=self.font_bold_var.get(),
                background_color=self.bg_color_var.get(),
                background_alpha=self.bg_alpha_var.get(),
                padding=self.padding_var.get(),
                border_width=1,
                border_color="#333333",
                duration=self.duration_var.get()
            )
            
            if self.preset_manager.add_preset(new_preset):
                # 更新下拉框
                self.preset_combo.config(values=self.preset_manager.get_preset_names())
                self.preset_var.set(name)
                self.current_preset = new_preset
                messagebox.showinfo("成功", f"预设 '{name}' 已保存")
                dialog.destroy()
            else:
                messagebox.showerror("错误", "保存预设失败")
        
        ttk.Button(button_frame, text="保存", command=save_preset).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        # 绑定回车键
        entry.bind('<Return>', lambda e: save_preset())
    
    def _delete_preset(self):
        """删除预设"""
        preset_name = self.preset_var.get().replace(" (已修改)", "")
        
        if messagebox.askyesno("确认删除", f"确定要删除预设 '{preset_name}' 吗？"):
            if self.preset_manager.delete_preset(preset_name):
                # 更新下拉框
                self.preset_combo.config(values=self.preset_manager.get_preset_names())
                self._load_first_preset()
                messagebox.showinfo("成功", f"预设 '{preset_name}' 已删除")
            else:
                messagebox.showwarning("失败", "无法删除默认预设")
    
    def get_current_preset(self) -> Optional[TextStylePreset]:
        """获取当前预设"""
        return self.current_preset