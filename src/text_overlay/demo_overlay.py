"""
文本叠加功能使用示例
演示如何使用TextOverlayManager在图像上叠加识别结果
"""
import sys
import os
import cv2
import numpy as np

# 添加src目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from text_overlay.text_overlay_manager import TextOverlayManager


def demo_text_overlay():
    """演示文本叠加功能"""
    print("=== 文本叠加功能演示 ===")
    
    # 创建文本叠加管理器
    overlay_manager = TextOverlayManager(font_size=20)
    
    # 模拟OCR结果
    mock_ocr_results = [
        # [四个角点, 文本, 置信度]
        [[[100, 50], [200, 50], [200, 80], [100, 80]], "Hello World", 0.95],
        [[[100, 100], [250, 100], [250, 130], [100, 130]], "测试文本", 0.88],
        [[[100, 150], [300, 150], [300, 180], [100, 180]], "Text Recognition", 0.92]
    ]
    
    # 提取坐标
    overlay_manager.extract_coordinates_from_ocr(mock_ocr_results)
    
    # 创建测试图像
    test_image = np.ones((400, 500, 3), dtype=np.uint8) * 255  # 白色背景
    
    # 模拟识别结果
    recognition_results = {
        "Hello World": "你好世界",
        "测试文本": "Test Text", 
        "Text Recognition": "文本识别"
    }
    
    # 创建叠加图像
    overlay_image = overlay_manager.create_overlay_image(
        test_image, 
        recognition_results, 
        overlay_type="translation"
    )
    
    # 保存结果
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    cv2.imwrite(os.path.join(output_dir, "text_overlay_demo.png"), overlay_image)
    print("演示图像已保存到 output/text_overlay_demo.png")
    
    # 显示坐标信息
    coordinates_info = overlay_manager.get_coordinates_info()
    print("\n提取的坐标信息:")
    for i, info in enumerate(coordinates_info):
        print(f"  文本 {i+1}: '{info['text']}'")
        print(f"    边界框: {info['bbox']}")
        print(f"    中心点: {info['center']}")
        print(f"    置信度: {info['confidence']:.2f}")
        print()


if __name__ == "__main__":
    demo_text_overlay()