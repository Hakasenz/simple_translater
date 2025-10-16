"""
文本叠加集成器测试
"""
import sys
import os
import numpy as np
from PIL import Image

# 添加src目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from managers.config_manager import ConfigManager
from managers.path_manager import path_manager
from gui.text_overlay_integrator import TextOverlayIntegrator


def test_integrator():
    """测试文本叠加集成器"""
    print("=== 测试文本叠加集成器 ===")
    
    # 初始化配置管理器
    config_manager = ConfigManager()
    
    # 临时启用文本叠加功能进行测试
    config_manager.set('settings', 'text_overlay', 'true')
    
    # 创建集成器
    integrator = TextOverlayIntegrator(config_manager, path_manager)
    
    print(f"文本叠加是否启用: {integrator.is_enabled()}")
    
    # 创建测试图像
    test_image = np.ones((400, 600, 3), dtype=np.uint8) * 255  # 白色背景
    pil_image = Image.fromarray(test_image)
    
    # 模拟OCR Reader（简化版）
    class MockOCRReader:
        def readtext(self, image_array):
            # 模拟OCR结果
            return [
                [[[100, 50], [300, 50], [300, 80], [100, 80]], "Hello World", 0.95],
                [[[100, 120], [250, 120], [250, 150], [100, 150]], "测试文本", 0.88],
                [[[100, 190], [350, 190], [350, 220], [100, 220]], "Text Overlay Test", 0.92]
            ]
    
    mock_ocr = MockOCRReader()
    
    # 测试坐标提取
    def log_callback(message):
        print(f"[LOG] {message}")
    
    success = integrator.extract_text_coordinates(pil_image, mock_ocr, log_callback)
    print(f"坐标提取成功: {success}")
    
    # 获取坐标信息
    coords_info = integrator.get_coordinates_info()
    print(f"提取到 {len(coords_info)} 个文本坐标:")
    for i, info in enumerate(coords_info):
        print(f"  {i+1}. '{info['text']}' at {info['bbox']}")
    
    # 测试Ollama结果保存
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    ollama_result = "你好世界\n测试文本\n文本叠加测试"
    overlay_path = integrator.save_overlay_image_ollama(
        pil_image, ollama_result, output_dir, log_callback
    )
    
    if overlay_path:
        print(f"Ollama叠加图像已保存: {overlay_path}")
    else:
        print("Ollama叠加图像保存失败")
    
    # 测试多重处理结果保存
    best_result = {
        'text': '多重处理结果',
        'easy_text': 'Multi Process Result',
        'confidence': 0.92
    }
    
    multi_overlay_path = integrator.save_overlay_image_multi(
        pil_image, best_result, output_dir, log_callback
    )
    
    if multi_overlay_path:
        print(f"多重处理叠加图像已保存: {multi_overlay_path}")
    else:
        print("多重处理叠加图像保存失败")
    
    # 测试预览功能
    text_mapping = {"Hello World": "你好世界", "Test": "测试"}
    preview_image = integrator.create_preview_overlay(pil_image, text_mapping)
    print(f"预览图像尺寸: {preview_image.shape}")
    
    print("=== 测试完成 ===")


if __name__ == "__main__":
    test_integrator()