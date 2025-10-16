"""
GUI滚动支持管理器
负责为GUI界面提供完整的滚动功能支持
"""
import tkinter as tk
from tkinter import ttk


class ScrollableGUIManager:
    """可滚动GUI管理器"""
    
    def __init__(self, root_window, initial_geometry="650x600", min_size=(600, 500)):
        """
        初始化滚动GUI管理器
        
        Args:
            root_window: Tkinter根窗口
            initial_geometry: 初始窗口大小 "宽x高"
            min_size: 最小窗口尺寸 (宽, 高)
        """
        self.root = root_window
        self.canvas = None
        self.scrollbar = None
        self.scrollable_frame = None
        self.scroll_speed = 3  # 滚动速度
        self.fast_scroll_speed = 10  # 快速滚动速度
        
        # 设置窗口属性
        self.root.geometry(initial_geometry)
        self.root.minsize(min_size[0], min_size[1])
        
        # 配置根窗口的网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
    
    def create_scrollable_container(self, padding="10"):
        """
        创建可滚动的主容器
        
        Args:
            padding: 内边距设置
            
        Returns:
            ttk.Frame: 可滚动的主框架
        """
        # 创建Canvas和滚动条
        self.canvas = tk.Canvas(self.root)
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas, padding=padding)
        
        # 配置滚动区域
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # 布局滚动组件
        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 绑定滚动事件
        self._setup_scroll_events()
        
        return self.scrollable_frame
    
    def _setup_scroll_events(self):
        """设置所有滚动事件"""
        if not self.canvas:
            return
        
        # 鼠标滚轮事件
        def _on_mousewheel(event):
            # 改善滚动速度和流畅性，支持不同操作系统
            delta = event.delta
            if delta == 0:  # Linux系统
                if event.num == 4:
                    delta = 120
                elif event.num == 5:
                    delta = -120
            self.canvas.yview_scroll(int(-1*(delta/120)), "units")
        
        # 键盘滚动事件
        def _on_key_scroll(event):
            if event.keysym == 'Up':
                self.canvas.yview_scroll(-self.scroll_speed, "units")
            elif event.keysym == 'Down':
                self.canvas.yview_scroll(self.scroll_speed, "units")
            elif event.keysym == 'Page_Up':
                self.canvas.yview_scroll(-self.fast_scroll_speed, "units")
            elif event.keysym == 'Page_Down':
                self.canvas.yview_scroll(self.fast_scroll_speed, "units")
            elif event.keysym == 'Home':
                self.canvas.yview_moveto(0)
            elif event.keysym == 'End':
                self.canvas.yview_moveto(1)
        
        # 为主要组件绑定事件
        self.canvas.bind("<MouseWheel>", _on_mousewheel)
        self.canvas.bind("<Button-4>", _on_mousewheel)  # Linux滚轮向上
        self.canvas.bind("<Button-5>", _on_mousewheel)  # Linux滚轮向下
        
        # 使canvas可以获取焦点以响应键盘事件
        self.canvas.focus_set()
        self.canvas.bind("<Key>", _on_key_scroll)
        
        # 为scrollable_frame绑定鼠标滚轮
        self.scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
        self.scrollable_frame.bind("<Button-4>", _on_mousewheel)
        self.scrollable_frame.bind("<Button-5>", _on_mousewheel)
        
        # 保存事件绑定函数
        self._mousewheel_handler = _on_mousewheel
        self._key_scroll_handler = _on_key_scroll
    
    def bind_scroll_to_widget_recursive(self, widget):
        """
        递归为widget及其所有子组件绑定滚动事件
        
        Args:
            widget: 要绑定的组件
        """
        if not hasattr(self, '_mousewheel_handler'):
            return
        
        # 绑定鼠标滚轮事件
        try:
            widget.bind("<MouseWheel>", self._mousewheel_handler)
            widget.bind("<Button-4>", self._mousewheel_handler)  # Linux支持
            widget.bind("<Button-5>", self._mousewheel_handler)  # Linux支持
        except tk.TclError:
            # 某些组件可能不支持事件绑定
            pass
        
        # 递归绑定所有子组件
        try:
            for child in widget.winfo_children():
                self.bind_scroll_to_widget_recursive(child)
        except (tk.TclError, AttributeError):
            # 处理可能的异常
            pass
    
    def bind_scroll_to_all_widgets(self):
        """为scrollable_frame中的所有组件绑定滚动事件"""
        if self.scrollable_frame:
            self.bind_scroll_to_widget_recursive(self.scrollable_frame)
    
    def scroll_to_top(self):
        """滚动到顶部"""
        if self.canvas:
            self.canvas.yview_moveto(0)
    
    def scroll_to_bottom(self):
        """滚动到底部"""
        if self.canvas:
            self.canvas.yview_moveto(1)
    
    def scroll_to_position(self, position):
        """
        滚动到指定位置
        
        Args:
            position: 位置比例 (0.0 到 1.0)
        """
        if self.canvas:
            self.canvas.yview_moveto(max(0, min(1, position)))
    
    def get_scroll_position(self):
        """
        获取当前滚动位置
        
        Returns:
            tuple: (顶部位置, 底部位置) 都是0.0到1.0的比例
        """
        if self.canvas:
            return self.canvas.yview()
        return (0.0, 1.0)
    
    def update_scroll_region(self):
        """更新滚动区域（当内容大小改变时调用）"""
        if self.canvas and self.scrollable_frame:
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def set_scroll_speed(self, normal_speed=3, fast_speed=10):
        """
        设置滚动速度
        
        Args:
            normal_speed: 普通滚动速度（方向键）
            fast_speed: 快速滚动速度（PgUp/PgDn）
        """
        self.scroll_speed = normal_speed
        self.fast_scroll_speed = fast_speed
    
    def enable_mouse_focus(self):
        """启用鼠标焦点（鼠标移动到canvas时自动获取焦点）"""
        if self.canvas:
            def _on_enter(event):
                self.canvas.focus_set()
            
            self.canvas.bind("<Enter>", _on_enter)
            self.scrollable_frame.bind("<Enter>", _on_enter)
    
    def show_scroll_hint(self, log_callback=None, delay=100):
        """
        显示滚动操作提示
        
        Args:
            log_callback: 日志回调函数
            delay: 延迟显示时间（毫秒）
        """
        if log_callback and self.root:
            def show_hint():
                log_callback("界面支持鼠标滚轮和键盘导航 (↑↓ PgUp PgDn Home End)")
            
            self.root.after(delay, show_hint)
    
    def get_canvas(self):
        """获取Canvas对象"""
        return self.canvas
    
    def get_scrollbar(self):
        """获取Scrollbar对象"""
        return self.scrollbar
    
    def get_scrollable_frame(self):
        """获取可滚动框架"""
        return self.scrollable_frame
    
    def configure_grid_weights(self, frame_weights=None):
        """
        配置网格权重
        
        Args:
            frame_weights: 自定义的框架权重配置字典
        """
        if self.scrollable_frame and frame_weights:
            for col, weight in frame_weights.get('columns', {}).items():
                self.scrollable_frame.columnconfigure(col, weight=weight)
            
            for row, weight in frame_weights.get('rows', {}).items():
                self.scrollable_frame.rowconfigure(row, weight=weight)


class ScrollableGUIIntegrator:
    """滚动GUI功能集成器，用于与主程序集成"""
    
    def __init__(self, root_window, log_callback=None):
        """
        初始化集成器
        
        Args:
            root_window: Tkinter根窗口
            log_callback: 日志回调函数
        """
        self.scroll_manager = ScrollableGUIManager(root_window)
        self.log_callback = log_callback
    
    def setup_scrollable_gui(self, padding="10"):
        """
        设置可滚动GUI并返回主容器
        
        Args:
            padding: 内边距
            
        Returns:
            ttk.Frame: 主容器框架
        """
        # 创建可滚动容器
        main_frame = self.scroll_manager.create_scrollable_container(padding)
        
        # 启用鼠标焦点
        self.scroll_manager.enable_mouse_focus()
        
        return main_frame
    
    def finalize_setup(self, main_frame):
        """
        完成设置（在所有组件创建后调用）
        
        Args:
            main_frame: 主框架
        """
        # 为所有组件绑定滚动事件
        self.scroll_manager.bind_scroll_to_all_widgets()
        
        # 显示操作提示
        self.scroll_manager.show_scroll_hint(self.log_callback)
    
    def get_main_frame(self):
        """获取主框架"""
        return self.scroll_manager.get_scrollable_frame()
    
    def configure_weights(self, column_weights=None, row_weights=None):
        """
        配置网格权重
        
        Args:
            column_weights: 列权重字典 {列索引: 权重}
            row_weights: 行权重字典 {行索引: 权重}
        """
        weights = {}
        if column_weights:
            weights['columns'] = column_weights
        if row_weights:
            weights['rows'] = row_weights
        
        self.scroll_manager.configure_grid_weights(weights)
    
    def scroll_to_top(self):
        """滚动到顶部"""
        self.scroll_manager.scroll_to_top()
    
    def scroll_to_bottom(self):
        """滚动到底部"""
        self.scroll_manager.scroll_to_bottom()