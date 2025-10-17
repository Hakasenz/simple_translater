# 智能字幕排版系统

## 🎯 概述

基于阿里云OCR返回的精确坐标信息，我们实现了智能字幕排版系统，能够：

- 📍 **按阅读顺序排列文字** - 从上到下、从左到右
- 📐 **计算文字区域属性** - 面积、中心点、边界框
- 🔄 **智能分组形成段落** - 基于垂直间距自动分段
- 📊 **提供详细布局分析** - 统计信息和结构分析

## 🏗 系统架构

### TextRegion 类
```python
class TextRegion:
    def __init__(self, text: str, bbox: List[Tuple[int, int]], confidence: float):
        self.text = text           # 识别的文字内容
        self.bbox = bbox           # 四个顶点坐标 [(x1,y1), (x2,y2), (x3,y3), (x4,y4)]
        self.confidence = confidence # 识别置信度
        self.area = ...            # 计算得出的区域面积
        self.center = ...          # 计算得出的中心点坐标
```

### SubtitleManager 增强功能
- `save_subtitle_with_layout()` - 智能排版保存
- `analyze_text_layout()` - 布局分析
- `_sort_regions_by_reading_order()` - 阅读顺序排序
- `_group_regions_by_layout()` - 布局分组

## 🔄 排版算法

### 1. 阅读顺序排序

```python
def _sort_regions_by_reading_order(regions):
    """按照阅读顺序排序：从上到下，从左到右"""
    
    # 步骤1：按Y坐标分行
    tolerance = 20  # 同一行的Y坐标容忍度
    lines = []
    
    for region in sorted(regions, key=lambda r: r.center[1]):
        # 判断是否属于现有行或需要新建行
        if not lines or abs(region.center[1] - current_line_y) > tolerance:
            lines.append([region])  # 新行
        else:
            lines[-1].append(region)  # 加入当前行
    
    # 步骤2：每行内按X坐标排序
    for line in lines:
        line.sort(key=lambda r: r.center[0])
    
    # 步骤3：合并所有行
    return [region for line in lines for region in line]
```

### 2. 布局分组算法

```python
def _group_regions_by_layout(regions):
    """根据垂直间距分组形成段落"""
    
    groups = []
    current_group = [regions[0]]
    vertical_gap_threshold = 50  # 段落间距阈值
    
    for i in range(1, len(regions)):
        prev_region = regions[i-1]
        curr_region = regions[i]
        
        # 计算垂直间距
        prev_bottom = max(point[1] for point in prev_region.bbox)
        curr_top = min(point[1] for point in curr_region.bbox)
        vertical_gap = curr_top - prev_bottom
        
        if vertical_gap > vertical_gap_threshold:
            groups.append(current_group)  # 结束当前组
            current_group = [curr_region]  # 开始新组
        else:
            current_group.append(curr_region)  # 继续当前组
    
    groups.append(current_group)  # 添加最后一组
    return groups
```

### 3. 区域属性计算

```python
def _calculate_area(bbox):
    """计算文本区域面积"""
    x_coords = [point[0] for point in bbox]
    y_coords = [point[1] for point in bbox]
    
    width = max(x_coords) - min(x_coords)
    height = max(y_coords) - min(y_coords)
    
    return width * height

def _calculate_center(bbox):
    """计算中心点坐标"""
    x_coords = [point[0] for point in bbox]
    y_coords = [point[1] for point in bbox]
    
    center_x = sum(x_coords) // len(x_coords)
    center_y = sum(y_coords) // len(y_coords)
    
    return (center_x, center_y)
```

## 📊 布局分析功能

系统提供详细的布局分析信息：

```python
analysis = {
    "total_regions": 10,                    # 文本区域总数
    "total_area": 24000,                    # 总面积
    "average_area": 2400,                   # 平均面积
    "area_range": (600, 3000),              # 面积范围
    "average_confidence": 0.93,             # 平均置信度
    "confidence_range": (0.87, 0.98),       # 置信度范围
    "bounding_box": {                       # 整体边界框
        "left": 50, "top": 100,
        "right": 580, "bottom": 350
    },
    "layout_groups": 2,                     # 布局分组数量
    "regions_per_group": [8, 2],            # 每组区域数量
    "reading_order": ["Hello", "World", ...] # 阅读顺序
}
```

## 💾 输出格式

### 智能排版字幕文件结构：

```
识别时间: 2025-10-17 19:48:39
文件名: test_smart_layout.txt
文本区域数量: 10
============================================================

--- 区域组 1 ---
Hello
World
!
侧栏
内容

--- 区域组 2 ---
新段落
开始了

============================================================
详细信息:
----------------------------------------
区域 1:
  文本: Hello
  坐标: [(50, 100), (150, 100), (150, 130), (50, 130)]
  面积: 3000 像素
  置信度: 0.95
  中心点: (100, 115)
...
```

## 🎨 应用场景

### 1. 文档OCR处理
- 保持原文档的段落结构
- 按正确顺序输出多栏内容
- 识别标题、正文的层次关系

### 2. 截图翻译
- 按原文位置顺序翻译
- 保持原文的视觉布局
- 支持复杂的页面结构

### 3. 表格内容提取
- 按行列顺序提取表格内容
- 识别表格的结构关系
- 保持数据的逻辑顺序

## ⚙️ 参数调优

### 关键参数：

```python
# 阅读顺序排序
tolerance = 20              # 同一行Y坐标容忍度（像素）

# 布局分组
vertical_gap_threshold = 50 # 段落间垂直间距阈值（像素）
```

### 调优建议：

- **高分辨率图像**：增大容忍度和间距阈值
- **密集文本**：减小间距阈值，增加分组精度
- **多栏布局**：可能需要更复杂的分组算法
- **特殊字体**：根据字体大小调整容忍度

## 🔮 未来扩展

1. **智能列检测** - 自动识别多栏布局
2. **文字方向支持** - 支持竖直文字排版
3. **语义分组** - 基于内容相关性分组
4. **表格结构识别** - 专门的表格处理算法
5. **版面元素识别** - 区分标题、正文、注释等

## 📝 使用示例

```python
# 创建文本区域
regions = [
    TextRegion("Hello", [(50, 100), (150, 130)], 0.95),
    TextRegion("World", [(200, 105), (280, 135)], 0.92),
    # ...
]

# 智能排版保存
subtitle_manager = SubtitleManager("output")
saved_file = subtitle_manager.save_subtitle_with_layout(regions, "smart_layout.txt")

# 布局分析
analysis = subtitle_manager.analyze_text_layout(regions)
print(f"检测到 {analysis['layout_groups']} 个段落")
```

这个智能排版系统充分利用了阿里云OCR提供的精确坐标信息，实现了真正意义上的版面感知字幕处理！🎯