#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕历史管理模块
处理字幕的去重、保存和历史记录管理
支持基于坐标的智能排版和区域分组
"""

from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Dict, Any


class TextRegion:
    """文本区域类，包含文本、坐标和置信度信息"""
    def __init__(self, text: str, bbox: List[Tuple[int, int]], confidence: float = 0.95):
        self.text = text
        self.bbox = bbox  # [(x1,y1), (x2,y2), (x3,y3), (x4,y4)]
        self.confidence = confidence
        
        # 计算区域属性
        self.area = self._calculate_area()
        self.center = self._calculate_center()
        self.top_left = bbox[0] if bbox else (0, 0)
        
    def _calculate_area(self) -> int:
        """计算文本区域面积"""
        if not self.bbox or len(self.bbox) < 4:
            return 0
        
        # 使用简化的矩形面积计算
        x_coords = [point[0] for point in self.bbox]
        y_coords = [point[1] for point in self.bbox]
        
        width = max(x_coords) - min(x_coords)
        height = max(y_coords) - min(y_coords)
        
        return width * height
    
    def _calculate_center(self) -> Tuple[int, int]:
        """计算文本区域中心点"""
        if not self.bbox:
            return (0, 0)
        
        x_coords = [point[0] for point in self.bbox]
        y_coords = [point[1] for point in self.bbox]
        
        center_x = sum(x_coords) // len(x_coords)
        center_y = sum(y_coords) // len(y_coords)
        
        return (center_x, center_y)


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
    
    def save_subtitle_with_layout(self, regions: List[TextRegion], filename: str = None) -> str:
        """
        保存带有智能排版的字幕
        
        Args:
            regions: 文本区域列表，包含坐标信息
            filename: 文件名，如果不提供则自动生成
        
        Returns:
            str: 保存的文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"subtitle_layout_{timestamp}.txt"
        
        # 确保文件名以.txt结尾
        if not filename.endswith('.txt'):
            filename += '.txt'
        
        file_path = self.output_dir / filename
        
        # 智能排版处理
        sorted_regions = self._sort_regions_by_reading_order(regions)
        grouped_regions = self._group_regions_by_layout(sorted_regions)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"识别时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"文件名: {filename}\n")
            f.write(f"文本区域数量: {len(regions)}\n")
            f.write("=" * 60 + "\n\n")
            
            # 写入按区域分组的内容
            for group_idx, group in enumerate(grouped_regions, 1):
                if len(grouped_regions) > 1:
                    f.write(f"--- 区域组 {group_idx} ---\n")
                
                for region in group:
                    f.write(f"{region.text}\n")
                
                if len(grouped_regions) > 1:
                    f.write("\n")
            
            f.write("\n" + "=" * 60 + "\n")
            f.write("详细信息:\n")
            f.write("-" * 40 + "\n")
            
            for i, region in enumerate(sorted_regions, 1):
                f.write(f"区域 {i}:\n")
                f.write(f"  文本: {region.text}\n")
                f.write(f"  坐标: {region.bbox}\n")
                f.write(f"  面积: {region.area} 像素\n")
                f.write(f"  置信度: {region.confidence:.2f}\n")
                f.write(f"  中心点: {region.center}\n")
                f.write("\n")
        
        # 同时保存简化版本（只有文本内容）
        simple_text = self._extract_simple_text(grouped_regions)
        if simple_text.strip() != self.last_subtitle:
            self.last_subtitle = simple_text.strip()
            self.subtitle_count += 1
            
            subtitle_entry = {
                'id': self.subtitle_count,
                'text': simple_text.strip(),
                'timestamp': datetime.now().strftime('%Y%m%d_%H%M%S'),
                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'capture_count': 'layout',
                'source': 'layout_based',
                'regions_count': len(regions)
            }
            self.subtitle_history.append(subtitle_entry)
            self.save_subtitle_history()
        
        return str(file_path)
    
    def _sort_regions_by_reading_order(self, regions: List[TextRegion]) -> List[TextRegion]:
        """
        按照阅读顺序排序文本区域（从上到下，从左到右）
        """
        # 首先按Y坐标分组（行）
        tolerance = 20  # 容错值，同一行的Y坐标差异容忍度
        
        # 按中心点Y坐标排序
        sorted_by_y = sorted(regions, key=lambda r: r.center[1])
        
        lines = []
        current_line = []
        current_y = None
        
        for region in sorted_by_y:
            region_y = region.center[1]
            
            if current_y is None or abs(region_y - current_y) <= tolerance:
                # 同一行
                current_line.append(region)
                current_y = region_y if current_y is None else (current_y + region_y) / 2
            else:
                # 新的一行
                if current_line:
                    # 对当前行按X坐标排序
                    current_line.sort(key=lambda r: r.center[0])
                    lines.append(current_line)
                
                current_line = [region]
                current_y = region_y
        
        # 添加最后一行
        if current_line:
            current_line.sort(key=lambda r: r.center[0])
            lines.append(current_line)
        
        # 合并所有行
        result = []
        for line in lines:
            result.extend(line)
        
        return result
    
    def _group_regions_by_layout(self, regions: List[TextRegion]) -> List[List[TextRegion]]:
        """
        根据布局将文本区域分组（例如分栏、段落等）
        """
        if not regions:
            return []
        
        # 简单的分组策略：基于垂直间距
        groups = []
        current_group = [regions[0]]
        
        vertical_gap_threshold = 50  # 垂直间距阈值
        
        for i in range(1, len(regions)):
            prev_region = regions[i-1]
            curr_region = regions[i]
            
            # 计算垂直间距
            prev_bottom = max(point[1] for point in prev_region.bbox)
            curr_top = min(point[1] for point in curr_region.bbox)
            
            vertical_gap = curr_top - prev_bottom
            
            if vertical_gap > vertical_gap_threshold:
                # 开始新的组
                groups.append(current_group)
                current_group = [curr_region]
            else:
                # 继续当前组
                current_group.append(curr_region)
        
        # 添加最后一组
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def _extract_simple_text(self, grouped_regions: List[List[TextRegion]]) -> str:
        """
        从分组的区域中提取简化的文本内容
        """
        lines = []
        
        for group in grouped_regions:
            group_text = " ".join(region.text for region in group)
            if group_text.strip():
                lines.append(group_text.strip())
        
        return "\n".join(lines)
    
    def analyze_text_layout(self, regions: List[TextRegion]) -> Dict[str, Any]:
        """
        分析文本布局特征
        
        Returns:
            dict: 包含布局分析结果的字典
        """
        if not regions:
            return {"total_regions": 0}
        
        # 计算统计信息
        areas = [region.area for region in regions]
        confidences = [region.confidence for region in regions]
        
        # 分析区域分布
        x_coords = []
        y_coords = []
        for region in regions:
            x_coords.extend([point[0] for point in region.bbox])
            y_coords.extend([point[1] for point in region.bbox])
        
        # 检测可能的列布局
        sorted_regions = self._sort_regions_by_reading_order(regions)
        groups = self._group_regions_by_layout(sorted_regions)
        
        analysis = {
            "total_regions": len(regions),
            "total_area": sum(areas),
            "average_area": sum(areas) / len(areas) if areas else 0,
            "area_range": (min(areas), max(areas)) if areas else (0, 0),
            "average_confidence": sum(confidences) / len(confidences) if confidences else 0,
            "confidence_range": (min(confidences), max(confidences)) if confidences else (0, 0),
            "bounding_box": {
                "left": min(x_coords) if x_coords else 0,
                "top": min(y_coords) if y_coords else 0,
                "right": max(x_coords) if x_coords else 0,
                "bottom": max(y_coords) if y_coords else 0
            },
            "layout_groups": len(groups),
            "regions_per_group": [len(group) for group in groups],
            "reading_order": [region.text for region in sorted_regions]
        }
        
        return analysis
    
    def save_subtitle(self, text, filename=None):
        """
        保存字幕文本到指定文件（兼容原有接口）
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
                'source': 'text_only'  # 标记来源
            }
            self.subtitle_history.append(subtitle_entry)
            
            # 更新历史文件
            self.save_subtitle_history()
        
        return str(file_path)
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