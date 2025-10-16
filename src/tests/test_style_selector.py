"""
测试文本样式预设功能
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

import tkinter as tk
from tkinter import ttk

def test_style_selector():
    """测试样式选择器"""
    try:
        from text_style.text_style_integrator import TextStyleIntegrator
        
        root = tk.Tk()
        root.title("样式预设测试")
        root.geometry("800x600")
        
        def log_message(msg):
            print(f"日志: {msg}")
        
        # 创建样式集成器
        style_integrator = TextStyleIntegrator(None, log_message)
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 设置样式选择器
        selector = style_integrator.setup_gui(main_frame)
        
        if selector:
            print("✅ 样式选择器创建成功！")
            
            # 添加测试标签
            test_label = ttk.Label(main_frame, text="如果您能看到上方的'文本样式预设'面板，说明功能正常工作")
            test_label.pack(pady=20)
            
        else:
            print("❌ 样式选择器创建失败")
            
        root.mainloop()
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("开始测试样式预设功能...")
    test_style_selector()