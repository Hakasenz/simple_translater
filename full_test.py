#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import configparser
import time
from PIL import Image, ImageDraw, ImageFont, ImageGrab

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_like_main_app():
    """完全模拟主应用的使用方式"""
    print("🔍 完全模拟主应用使用方式...")
    
    try:
        # 1. 像main.py一样读取配置
        config_path = os.path.join(os.path.dirname(__file__), 'config', 'config.ini')
        config = configparser.ConfigParser()
        config.read(config_path, encoding='utf-8')
        
        # 检查是否有阿里云配置
        if not config.has_section('aliyun_ocr'):
            print("❌ 配置文件中没有aliyun_ocr部分")
            return False
            
        access_key_id = config.get('aliyun_ocr', 'access_key_id', fallback='')
        access_key_secret = config.get('aliyun_ocr', 'access_key_secret', fallback='')
        
        if not access_key_id or not access_key_secret:
            print("❌ 阿里云OCR配置不完整")
            return False
        
        print(f"✅ 配置检查通过 - AccessKey: {access_key_id[:8]}...")
        
        # 2. 像main.py一样初始化OCR服务
        from services.aliyun_ocr_service import AliyunOCRService
        aliyun_ocr_service = AliyunOCRService(access_key_id, access_key_secret) if (access_key_id and access_key_secret) else None
        
        if not aliyun_ocr_service:
            print("❌ OCR服务初始化失败")
            return False
            
        print("✅ OCR服务初始化成功")
        
        # 3. 创建测试图片（模拟截图场景）
        test_scenarios = [
            # 场景1: 简单英文
            {"text": "Hello World", "size": (200, 50), "font_size": 20},
            # 场景2: 中文
            {"text": "你好世界", "size": (200, 50), "font_size": 20},
            # 场景3: 数字和符号
            {"text": "123 ABC !@#", "size": (200, 50), "font_size": 20},
            # 场景4: 较小的文字
            {"text": "Small Text", "size": (150, 30), "font_size": 12},
            # 场景5: 空白图片
            {"text": "", "size": (100, 50), "font_size": 20},
        ]
        
        success_count = 0
        total_count = len(test_scenarios)
        
        for i, scenario in enumerate(test_scenarios):
            print(f"\n📋 测试场景 {i+1}/{total_count}: '{scenario['text']}'")
            
            # 创建测试图片
            image = Image.new('RGB', scenario['size'], color='white')
            draw = ImageDraw.Draw(image)
            
            if scenario['text']:  # 只在有文字时绘制
                try:
                    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", scenario['font_size'])
                except:
                    font = ImageFont.load_default()
                
                # 计算文字位置（居中）
                bbox = draw.textbbox((0, 0), scenario['text'], font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                x = (scenario['size'][0] - text_width) // 2
                y = (scenario['size'][1] - text_height) // 2
                
                draw.text((x, y), scenario['text'], fill='black', font=font)
            
            # 4. 像multi_text_processor.py一样调用OCR
            start_time = time.time()
            results = aliyun_ocr_service.recognize_image(image)
            end_time = time.time()
            
            print(f"⏱️ 识别耗时: {end_time - start_time:.2f}秒")
            
            # 5. 分析结果
            if scenario['text']:  # 期望有文字
                if results:
                    print(f"✅ 成功识别到 {len(results)} 个文本区域:")
                    for j, (bbox, text, confidence) in enumerate(results):
                        print(f"   区域 {j+1}: '{text}' (置信度: {confidence:.2f})")
                        if scenario['text'].replace(' ', '') in text.replace(' ', ''):
                            success_count += 1
                            break
                    else:
                        print(f"⚠️ 识别的文字与期望不符：期望'{scenario['text']}' 实际'{[r[1] for r in results]}'")
                else:
                    print(f"❌ 未识别到文字，期望: '{scenario['text']}'")
            else:  # 期望空白
                if not results:
                    print("✅ 正确识别为空白图片")
                    success_count += 1
                else:
                    print(f"⚠️ 空白图片却识别到文字: {[r[1] for r in results]}")
        
        # 6. 总结
        print(f"\n📊 测试总结:")
        print(f"   成功: {success_count}/{total_count}")
        print(f"   成功率: {success_count/total_count*100:.1f}%")
        
        if success_count >= total_count * 0.8:  # 80%成功率
            print("✅ OCR服务工作正常")
            return True
        else:
            print("❌ OCR服务可能存在问题")
            return False
            
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_like_main_app()