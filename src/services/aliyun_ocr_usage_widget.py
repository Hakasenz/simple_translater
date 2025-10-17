import tkinter as tk
from tkinter import ttk, messagebox

class AliyunOCRUsageWidget:
    """
    阿里云OCR调用次数显示与预警控件
    用法：
        widget = AliyunOCRUsageWidget(parent, aliyun_ocr_service)
        widget.pack(fill=tk.X)
        widget.hide() / widget.show()
        widget.update_count()
        widget.set_mode(mode)  # 根据模式自动显示/隐藏
        widget.get_warning_callback()  # 获取弹窗回调
    """
    def __init__(self, parent, aliyun_ocr_service):
        self.aliyun_ocr_service = aliyun_ocr_service
        self.frame = ttk.Frame(parent)
        self.label = ttk.Label(self.frame, text="阿里云OCR本月调用次数: 未知", foreground="blue")
        self.label.pack(anchor=tk.W)
        self.frame.pack_forget()

    def show(self):
        self.frame.pack(fill=tk.X, pady=(0, 5))
        self.update_count()

    def hide(self):
        self.frame.pack_forget()

    def update_count(self):
        service = self.aliyun_ocr_service
        if service:
            count = service.get_count()
            last_month = service.get_last_month()
            warn_text = ""
            if count >= 200:
                warn_text = "（已达预警阈值！）"
                self.label.config(foreground="red")
            else:
                self.label.config(foreground="blue")
            self.label.config(text=f"阿里云OCR本月调用次数: {count} {warn_text}（{last_month}）")
        else:
            self.label.config(text="阿里云OCR本月调用次数: 未知")

    def set_mode(self, mode):
        if mode == "aliyun_ocr":
            self.show()
        else:
            self.hide()

    def get_warning_callback(self):
        def show_warning(count):
            messagebox.showwarning("阿里云OCR额度预警", f"本月阿里云OCR调用次数已达{count}次，建议关注额度使用情况！")
            self.update_count()
        return show_warning
