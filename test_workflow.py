#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import configparser
from PIL import Image, ImageDraw, ImageFont

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_real_workflow():
    """测试真实的工作流程"""
    print("🔍 测试真实工作流程...")
    
    try:
        # 1. 模拟主应用初始化
        config_path = os.path.join(os.path.dirname(__file__), 'config', 'config.ini')
        from managers.config_manager import ConfigManager
        config_manager = ConfigManager(config_path)
        
        # 2. 初始化阿里云OCR服务（如main.py中）
        from services.aliyun_ocr_service import AliyunOCRService
        aliyun_access_key_id = config_manager.get('aliyun_ocr', 'access_key_id', fallback=None)
        aliyun_access_key_secret = config_manager.get('aliyun_ocr', 'access_key_secret', fallback=None)
        aliyun_ocr_service = AliyunOCRService(aliyun_access_key_id, aliyun_access_key_secret) if (aliyun_access_key_id and aliyun_access_key_secret) else None

        if not aliyun_ocr_service:
            print("❌ 阿里云OCR服务初始化失败")
            return False
        
        print("✅ 阿里云OCR服务初始化成功")
        
        # 3. 初始化MultiTextProcessor（如main.py中）
        from processors.multi_text_processor import MultiTextProcessor
        multi_text_processor = MultiTextProcessor(
            easyocr_service=None,  # 我们只测试阿里云OCR
            ollama_service=None,
            image_preprocessor=None,
            aliyun_ocr_service=aliyun_ocr_service
        )
        
        print("✅ MultiTextProcessor初始化成功")
        
        # 4. 创建测试图片
        test_image = Image.new('RGB', (400, 200), color='white')
        draw = ImageDraw.Draw(test_image)
        
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        draw.text((50, 50), "Test OCR Recognition", fill='black', font=font)
        draw.text((50, 100), "多行文字测试", fill='black', font=font)
        
        # 5. 使用真实的处理流程
        print("📸 使用 process_multi_text_image 处理...")
        regions = multi_text_processor.process_multi_text_image(test_image, processing_mode="aliyun_ocr")
        
        # 6. 检查结果
        if regions:
            print(f"✅ 识别成功！找到 {len(regions)} 个文本区域:")
            for i, region in enumerate(regions):
                print(f"  区域 {i+1}: '{region.text}' (置信度: {region.confidence:.2f}) bbox: {region.bbox}")
            return True
        else:
            print("❌ 未识别到任何文本区域")
            
            # 直接测试OCR服务
            print("🔍 直接测试OCR服务...")
            direct_results = aliyun_ocr_service.recognize_image(test_image)
            if direct_results:
                print(f"✅ 直接调用OCR成功，返回 {len(direct_results)} 个结果:")
                for i, result in enumerate(direct_results):
                    print(f"  结果 {i+1}: {result}")
            else:
                print("❌ 直接调用OCR也失败")
            
            return False
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_real_workflow()