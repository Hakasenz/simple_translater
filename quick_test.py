#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import configparser
from PIL import Image, ImageDraw, ImageFont

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_real_usage():
    """模拟正式使用场景进行测试"""
    print("🔍 模拟正式使用场景测试...")
    
    try:
        # 1. 读取配置
        config_path = os.path.join(os.path.dirname(__file__), 'config', 'config.ini')
        config = configparser.ConfigParser()
        config.read(config_path, encoding='utf-8')
        
        access_key_id = config.get('aliyun_ocr', 'access_key_id')
        access_key_secret = config.get('aliyun_ocr', 'access_key_secret')
        
        # 2. 导入并初始化OCR服务（就像main.py中那样）
        from services.aliyun_ocr_service import AliyunOCRService
        ocr_service = AliyunOCRService(access_key_id, access_key_secret, config_path)
        
        # 3. 创建一个简单的测试图片（模拟截图）
        test_image = Image.new('RGB', (300, 100), color='white')
        draw = ImageDraw.Draw(test_image)
        
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        draw.text((20, 30), "Hello World", fill='black', font=font)
        test_image.save("quick_test.png")
        
        # 4. 调用OCR识别（就像multi_text_processor.py中那样）
        print("📸 开始OCR识别...")
        results = ocr_service.recognize_image(test_image)
        
        # 5. 检查结果
        if results:
            print(f"✅ 识别成功！找到 {len(results)} 个文本区域:")
            for i, (bbox, text, confidence) in enumerate(results):
                print(f"  区域 {i+1}: '{text}' (置信度: {confidence:.2f})")
            return True
        else:
            print("❌ 识别失败：没有找到任何文本区域")
            return False
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 清理测试文件
        if os.path.exists("quick_test.png"):
            os.remove("quick_test.png")

if __name__ == "__main__":
    test_real_usage()