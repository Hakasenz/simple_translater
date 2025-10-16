"""
滚动GUI管理器测试
验证可滚动界面功能
"""
import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加src目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from managers.scrollable_gui_manager import ScrollableGUIIntegrator


def test_scrollable_gui():
    """测试可滚动GUI功能"""
    print("=== 测试可滚动GUI功能 ===")
    
    # 创建根窗口
    root = tk.Tk()
    root.title("滚动GUI测试")
    
    # 日志回调函数
    log_messages = []
    def log_callback(message):
        log_messages.append(message)
        print(f"[LOG] {message}")
    
    # 创建滚动GUI集成器
    scrollable_gui = ScrollableGUIIntegrator(root, log_callback)
    
    # 设置可滚动界面
    main_frame = scrollable_gui.setup_scrollable_gui()
    
    # 添加大量测试内容
    test_sections = [
        ("基本设置", 5),
        ("高级选项", 8), 
        ("文本处理", 6),
        ("图像处理", 7),
        ("输出设置", 4),
        ("系统配置", 5),
        ("调试选项", 6)
    ]
    
    row = 0
    for section_name, item_count in test_sections:
        # 创建分组框架
        section_frame = ttk.LabelFrame(main_frame, text=section_name, padding="10")
        section_frame.grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 添加测试项目
        for i in range(item_count):
            ttk.Label(section_frame, text=f"{section_name} - 选项 {i+1}:").grid(row=i, column=0, sticky=tk.W, pady=2)
            ttk.Entry(section_frame, width=20).grid(row=i, column=1, padx=5, pady=2)
            if i % 2 == 0:
                ttk.Checkbutton(section_frame, text=f"启用选项{i+1}").grid(row=i, column=2, sticky=tk.W, padx=5)
        
        section_frame.columnconfigure(1, weight=1)
        row += 1
    
    # 添加按钮测试区域
    button_frame = ttk.Frame(main_frame)
    button_frame.grid(row=row, column=0, columnspan=2, pady=20)
    
    buttons = ["测试按钮1", "测试按钮2", "滚动到顶部", "滚动到底部", "退出测试"]
    for i, btn_text in enumerate(buttons):
        if btn_text == "滚动到顶部":
            btn = ttk.Button(button_frame, text=btn_text, command=scrollable_gui.scroll_to_top)
        elif btn_text == "滚动到底部":
            btn = ttk.Button(button_frame, text=btn_text, command=scrollable_gui.scroll_to_bottom)
        elif btn_text == "退出测试":
            btn = ttk.Button(button_frame, text=btn_text, command=root.quit)
        else:
            btn = ttk.Button(button_frame, text=btn_text)
        
        btn.pack(side=tk.LEFT, padx=5)
    
    # 添加状态显示区域
    status_frame = ttk.LabelFrame(main_frame, text="测试状态", padding="10")
    status_frame.grid(row=row+1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
    
    status_text = tk.Text(status_frame, height=8, width=70)
    status_scrollbar = ttk.Scrollbar(status_frame, orient=tk.VERTICAL, command=status_text.yview)
    status_text.configure(yscrollcommand=status_scrollbar.set)
    
    status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    status_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
    
    status_frame.columnconfigure(0, weight=1)
    status_frame.rowconfigure(0, weight=1)
    
    # 配置主框架权重
    scrollable_gui.configure_weights(
        column_weights={1: 1},
        row_weights={row+1: 1}
    )
    
    # 完成设置
    scrollable_gui.finalize_setup(main_frame)
    
    # 添加测试信息
    status_text.insert(tk.END, "滚动GUI测试界面\n")
    status_text.insert(tk.END, "="*40 + "\n")
    status_text.insert(tk.END, "测试功能:\n")
    status_text.insert(tk.END, "• 鼠标滚轮滚动\n")
    status_text.insert(tk.END, "• 键盘导航 (↑↓ PgUp PgDn Home End)\n")
    status_text.insert(tk.END, "• 滚动条拖拽\n")
    status_text.insert(tk.END, "• 按钮快速跳转\n")
    status_text.insert(tk.END, "\n请尝试不同的滚动方式...\n")
    
    print("测试界面创建完成")
    print(f"收到日志消息: {len(log_messages)} 条")
    
    # 启动事件循环
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("用户中断测试")
    
    print("=== 测试结束 ===")


if __name__ == "__main__":
    test_scrollable_gui()