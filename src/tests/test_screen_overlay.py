"""
屏幕叠加功能测试
用于验证屏幕文字叠加是否正常工作
"""
import tkinter as tk
import sys
import os

# 添加src目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from managers.screen_overlay_manager import ScreenOverlayWindow


def test_simple_overlay():
    """测试简单的屏幕叠加"""
    print("=== 屏幕叠加测试 ===")
    
    # 创建测试窗口
    root = tk.Tk()
    root.title("屏幕叠加测试")
    root.geometry("400x300+100+100")
    
    def show_overlay():
        """显示测试叠加"""
        # 在屏幕中央区域显示叠加
        x, y = 300, 300  # 屏幕位置
        width, height = 400, 200  # 叠加区域大小
        
        # 创建叠加窗口
        overlay = ScreenOverlayWindow(x, y, width, height)
        overlay.create_overlay_window()
        
        # 添加测试文字
        overlay.add_text_overlay("测试文字 1", 50, 50, 16, "yellow", "black")
        overlay.add_text_overlay("Test Text 2", 50, 80, 14, "cyan", "blue") 
        overlay.add_text_overlay("这是叠加测试", 50, 110, 18, "white", "red")
        
        print("叠加窗口已创建，应该能在屏幕上看到测试文字")
        print(f"叠加位置: ({x}, {y}), 大小: {width}x{height}")
        
        # 5秒后自动关闭
        def auto_close():
            overlay.destroy_overlay_window()
            print("叠加窗口已关闭")
            
        root.after(5000, auto_close)
    
    def show_at_mouse():
        """在鼠标位置显示叠加"""
        mouse_x = root.winfo_pointerx()
        mouse_y = root.winfo_pointery()
        
        print(f"在鼠标位置显示叠加: ({mouse_x}, {mouse_y})")
        
        overlay = ScreenOverlayWindow(mouse_x, mouse_y, 300, 100)
        overlay.create_overlay_window()
        overlay.add_text_overlay("鼠标位置叠加测试", 10, 30, 14, "green", "black")
        
        # 3秒后关闭
        root.after(3000, lambda: overlay.destroy_overlay_window())
    
    # 创建测试按钮
    tk.Button(root, text="显示屏幕叠加测试", command=show_overlay, 
              font=("Arial", 12)).pack(pady=20)
    
    tk.Button(root, text="在鼠标位置显示", command=show_at_mouse,
              font=("Arial", 12)).pack(pady=10)
    
    tk.Button(root, text="退出测试", command=root.quit,
              font=("Arial", 12)).pack(pady=10)
    
    # 添加说明
    info_text = tk.Text(root, height=8, width=50)
    info_text.pack(pady=10)
    info_text.insert(tk.END, "屏幕叠加测试说明：\n\n")
    info_text.insert(tk.END, "1. 点击'显示屏幕叠加测试'按钮\n")
    info_text.insert(tk.END, "2. 叠加窗口会在屏幕上显示彩色文字\n")
    info_text.insert(tk.END, "3. 文字会覆盖在屏幕内容上方\n")
    info_text.insert(tk.END, "4. 5秒后自动消失\n\n")
    info_text.insert(tk.END, "如果看不到叠加文字，可能的原因：\n")
    info_text.insert(tk.END, "- 叠加窗口被其他窗口遮挡\n")
    info_text.insert(tk.END, "- 系统不支持透明窗口效果\n")
    info_text.insert(tk.END, "- 权限或显示设置问题")
    
    print("测试程序已启动，点击按钮测试屏幕叠加功能")
    root.mainloop()
    print("测试结束")


if __name__ == "__main__":
    test_simple_overlay()