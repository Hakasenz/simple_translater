#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕历史管理模块
处理字幕的去重、保存和历史记录管理
"""

from datetime import datetime
from pathlib import Path


class SubtitleManager:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.subtitle_history = []  # 历史字幕列表
        self.last_subtitle = ""     # 上次识别的字幕
        self.subtitle_count = 0     # 字幕计数
    
    def process_subtitle(self, text, timestamp, count):
        """处理字幕：去重、保存历史、合并保存"""
        # 清理文本
        cleaned_text = text.strip()
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 检查是否与上次识别的字幕相同
        if cleaned_text == self.last_subtitle:
            return False, "重复字幕，跳过保存"
        
        # 更新字幕历史
        self.last_subtitle = cleaned_text
        self.subtitle_count += 1
        
        # 添加到历史记录
        subtitle_entry = {
            'id': self.subtitle_count,
            'text': cleaned_text,
            'timestamp': timestamp,
            'time': current_time,
            'capture_count': count
        }
        self.subtitle_history.append(subtitle_entry)
        
        # 保存单独的字幕文件
        self.save_individual_subtitle(subtitle_entry)
        
        # 保存合并的历史文件
        self.save_subtitle_history()
        
        # 返回处理结果
        preview_text = cleaned_text[:50] + ('...' if len(cleaned_text) > 50 else '')
        return True, f"新字幕[{self.subtitle_count}]: {preview_text}"
    
    def save_individual_subtitle(self, entry):
        """保存单个字幕文件"""
        text_file = self.output_dir / f"subtitle_{entry['timestamp']}.txt"
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(f"字幕编号: {entry['id']}\n")
            f.write(f"截图时间: {entry['time']}\n")
            f.write(f"截图次数: {entry['capture_count']}\n")
            f.write(f"识别内容:\n{entry['text']}\n")
    
    def save_subtitle_history(self):
        """保存完整的字幕历史文件"""
        history_file = self.output_dir / "subtitle_history.txt"
        with open(history_file, 'w', encoding='utf-8') as f:
            f.write(f"字幕历史记录 - 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总计字幕数量: {len(self.subtitle_history)}\n")
            f.write("=" * 60 + "\n\n")
            
            for entry in self.subtitle_history:
                f.write(f"[{entry['id']}] {entry['time']} (第{entry['capture_count']}次截图)\n")
                f.write(f"{entry['text']}\n")
                f.write("-" * 40 + "\n\n")
    
    def save_subtitle(self, text, filename=None):
        """
        保存字幕文本到指定文件
        用于Ollama等单次识别结果的保存
        
        Args:
            text (str): 要保存的文字内容
            filename (str, optional): 文件名，如果不提供则自动生成
        
        Returns:
            str: 保存的文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"subtitle_{timestamp}.txt"
        
        # 确保文件名以.txt结尾
        if not filename.endswith('.txt'):
            filename += '.txt'
        
        file_path = self.output_dir / filename
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"识别时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"文件名: {filename}\n")
            f.write("=" * 60 + "\n")
            f.write(text)
            f.write("\n" + "=" * 60 + "\n")
        
        # 将结果也添加到历史记录中（如果内容不重复）
        cleaned_text = text.strip()
        if cleaned_text != self.last_subtitle:
            self.last_subtitle = cleaned_text
            self.subtitle_count += 1
            
            subtitle_entry = {
                'id': self.subtitle_count,
                'text': cleaned_text,
                'timestamp': datetime.now().strftime('%Y%m%d_%H%M%S'),
                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'capture_count': 'manual',  # 标记为手动识别
                'source': 'ollama'  # 标记来源
            }
            self.subtitle_history.append(subtitle_entry)
            
            # 更新历史文件
            self.save_subtitle_history()
        
        return str(file_path)
    
    def clear_history(self):
        """清空字幕历史"""
        self.subtitle_history = []
        self.last_subtitle = ""
        self.subtitle_count = 0
    
    def get_history(self):
        """获取字幕历史"""
        return self.subtitle_history
    
    def get_history_count(self):
        """获取历史字幕数量"""
        return len(self.subtitle_history)
    
    def update_output_dir(self, output_dir):
        """更新输出目录"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)