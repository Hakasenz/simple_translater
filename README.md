# 简单字幕截图翻译工具

🚀 **现代化字幕截取和OCR识别工具** - 支持多种识别引擎，智能图像处理，模块化架构

## ✨ 主要功能

- 📸 **智能截图**: 拖拽选择区域，自动定时截取
- 🔍 **多重识别**: EasyOCR + Ollama双引擎，20种图像处理变体
- 🎯 **智能切割**: 自动检测文字区域，优化识别效果
- 📊 **结果对比**: 智能分析选择最佳识别结果
- 🎨 **文本叠加**: 在原图坐标位置显示识别结果
- 📁 **文件管理**: 历史记录、去重、分类查看

## 🚀 快速开始

### 1. 启动程序
```bash
# 方式1: 使用启动脚本（推荐）
start.bat

# 方式2: 直接运行
cd src
python main.py
```

### 2. 基本使用
1. 点击"拖拽选择区域"选择字幕区域
2. 点击"开始截取"进行自动截图识别
3. 或使用"Ollama视觉识别"进行高精度识别
4. 查看`output/`目录中的结果文件

## 🏗️ 项目结构

```
src/
├── main.py                     # 程序入口
├── screen_capture.py           # 屏幕截图和OCR
├── ollama_service.py           # Ollama服务
├── multi_processor.py          # 多重处理识别
├── image_preprocessor.py       # 智能图像处理
├── gui_components.py           # GUI组件
├── subtitle_manager.py         # 字幕管理
├── capture_task.py             # 截图任务
├── config_manager.py           # 配置管理
├── path_manager.py             # 路径管理
├── text_overlay_integrator.py  # 文本叠加集成器
└── text_overlay/               # 文本叠加模块
    ├── __init__.py
    ├── text_overlay_manager.py  # 文本叠加管理器
    ├── demo_overlay.py         # 使用演示
    └── README.md               # 功能说明
```

## 🛠️ 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖：
- `easyocr` - OCR识别引擎
- `pillow` - 图像处理
- `tkinter` - GUI界面
- `requests` - Ollama服务通信

## ⚙️ 配置说明

程序会自动生成 `src/config.ini` 配置文件，包含：
- 截图区域坐标
- OCR语言设置
- 输出目录路径
- 智能切割开关

## 🔧 高级功能

### Ollama视觉识别
- 使用qwen2.5-coder:7b模型进行高精度识别
- 首次使用会自动下载模型
- 支持智能图像优化

### 多重处理识别
- 20种图像处理变体并行识别
- 双引擎结果对比分析
- 自动选择最佳识别结果

### 智能切片查看
- 自动生成文字区域切片
- 可视化检测结果
- 评估切割效果

## 📝 输出文件

- `subtitle_*.txt` - 字幕识别结果
- `ollama_result_*.txt` - Ollama识别结果
- `multi_process_report_*.txt` - 多重处理分析报告
- `*_slice_*.png` - 文字区域切片
- `*_annotated_*.png` - 标注检测区域图

## 🐛 故障排除

**程序启动失败**
```bash
# 检查Python版本 (需要3.7+)
python --version

# 重新安装依赖
pip install -r requirements.txt
```

**Ollama识别失败**
- 确保已安装Ollama (https://ollama.ai)
- 检查网络连接
- 等待模型下载完成

## 📄 许可证

MIT License

---

💡 **提示**: 首次使用Ollama功能需要下载约4GB的模型文件，请确保网络畅通。