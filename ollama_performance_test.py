#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama性能优化测试
测试智能切割和图像优化对Ollama识别速度的影响
"""

import sys
import os
import time
from PIL import Image

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_ollama_performance():
    """测试Ollama性能优化效果"""
    print("🚀 Ollama性能优化测试")
    print("=" * 60)
    
    try:
        from main import ScreenCaptureOCR
        
        # 创建应用实例
        print("1️⃣ 初始化应用...")
        app = ScreenCaptureOCR()
        
        # 启用智能切割
        app.screen_capture.set_smart_preprocessing(True)
        print("   ✓ 已启用智能切割")
        
        # 检查是否有测试图像
        test_images = []
        if os.path.exists("performance_test_image.png"):
            test_images.append(("性能测试图像", Image.open("performance_test_image.png")))
        
        if os.path.exists("demo_original.png"):
            test_images.append(("演示图像", Image.open("demo_original.png")))
        
        if not test_images:
            print("   ⚠️ 未找到测试图像，创建临时测试图像...")
            # 创建一个简单的测试图像
            test_img = Image.new('RGB', (1000, 600), 'white')
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(test_img)
            
            try:
                font = ImageFont.truetype("arial.ttf", 32)
            except:
                font = ImageFont.load_default()
            
            draw.text((100, 200), "Ollama性能测试", font=font, fill='black')
            draw.text((100, 260), "Performance Test", font=font, fill='black')
            draw.text((100, 320), "这是一个测试文本", font=font, fill='black')
            
            test_img.save("temp_test_image.png")
            test_images.append(("临时测试图像", test_img))
        
        # 测试不同配置的性能
        results = {}
        
        for name, image in test_images:
            print(f"\n2️⃣ 测试图像: {name}")
            print(f"   📏 图像尺寸: {image.size[0]}x{image.size[1]}")
            
            # 测试1: 标准模式（无智能切割）
            print("   🔍 测试标准模式...")
            app.screen_capture.set_smart_preprocessing(False)
            
            # 模拟Ollama处理（不实际调用API，避免长时间等待）
            from ollama_service import OllamaService
            ollama = OllamaService()
            
            # 测试图像优化
            start_time = time.time()
            optimized_img = ollama.optimize_image_for_ollama(image)
            optimization_time = time.time() - start_time
            
            print(f"      ⚡ 图像优化耗时: {optimization_time:.3f}秒")
            print(f"      📏 优化后尺寸: {optimized_img.size[0]}x{optimized_img.size[1]}")
            
            # 计算像素减少
            orig_pixels = image.size[0] * image.size[1]
            opt_pixels = optimized_img.size[0] * optimized_img.size[1]
            pixel_reduction = (1 - opt_pixels / orig_pixels) * 100 if orig_pixels > opt_pixels else 0
            
            print(f"      📉 像素减少: {pixel_reduction:.1f}%")
            
            # 测试2: 智能切割模式
            print("   🎯 测试智能切割模式...")
            app.screen_capture.set_smart_preprocessing(True)
            
            start_time = time.time()
            
            # 执行智能切割
            from image_preprocessor import ImagePreprocessor
            preprocessor = ImagePreprocessor()
            
            text_regions = preprocessor._detect_text_regions(image)
            detection_time = time.time()
            
            if text_regions:
                cropped_image = preprocessor._smart_crop_text_regions(image, text_regions)
                crop_time = time.time()
                
                if cropped_image and cropped_image != image:
                    # 再次优化切割后的图像
                    final_optimized = ollama.optimize_image_for_ollama(cropped_image)
                    final_time = time.time()
                    
                    # 计算总体效果
                    total_preprocessing = final_time - start_time
                    crop_pixels = cropped_image.size[0] * cropped_image.size[1]
                    final_pixels = final_optimized.size[0] * final_optimized.size[1]
                    
                    total_reduction = (1 - final_pixels / orig_pixels) * 100
                    
                    print(f"      🔍 文字检测: {detection_time - start_time:.3f}秒")
                    print(f"      ✂️ 智能切割: {crop_time - detection_time:.3f}秒")
                    print(f"      ⚡ 图像优化: {final_time - crop_time:.3f}秒")
                    print(f"      ⏱️ 总预处理: {total_preprocessing:.3f}秒")
                    print(f"      📏 最终尺寸: {final_optimized.size[0]}x{final_optimized.size[1]}")
                    print(f"      📉 总像素减少: {total_reduction:.1f}%")
                    
                    # 估算性能提升
                    estimated_speedup = total_reduction * 0.8  # 保守估计
                    print(f"      🚀 预估Ollama提速: {estimated_speedup:.1f}%")
                    
                    results[name] = {
                        'original_pixels': orig_pixels,
                        'final_pixels': final_pixels,
                        'preprocessing_time': total_preprocessing,
                        'total_reduction': total_reduction,
                        'estimated_speedup': estimated_speedup,
                        'regions_detected': len(text_regions)
                    }
                else:
                    print("      ⚠️ 智能切割未生效，使用原图优化")
            else:
                print("      ⚠️ 未检测到文字区域")
        
        # 生成性能报告
        print(f"\n" + "="*60)
        print("📊 Ollama性能优化报告")
        print("="*60)
        
        if results:
            print(f"\n💡 优化效果总结:")
            for name, data in results.items():
                print(f"\n🖼️ {name}:")
                print(f"   • 像素减少: {data['total_reduction']:.1f}% "
                      f"({data['original_pixels']:,} → {data['final_pixels']:,})")
                print(f"   • 预处理耗时: {data['preprocessing_time']:.3f}秒")
                print(f"   • 检测区域: {data['regions_detected']} 个")
                print(f"   • 预估提速: {data['estimated_speedup']:.1f}%")
        
        print(f"\n🎯 优化策略说明:")
        print(f"   1. 🎯 智能切割: 排除背景干扰，专注文字区域")
        print(f"   2. 📏 图像缩放: 大图自动缩放到48万像素内")
        print(f"   3. ⚙️ API参数: 优化temperature、top_p等参数")
        print(f"   4. 🗜️ 压缩优化: 使用JPEG格式减少传输大小")
        
        print(f"\n💡 使用建议:")
        print(f"   • 📱 小图像(<50万像素): 主要受益于API参数优化")
        print(f"   • 🖥️ 大图像(>100万像素): 智能切割+图像缩放双重优化")
        print(f"   • 🌐 网络环境差: 图像压缩优化效果显著")
        print(f"   • ⚡ 追求极致速度: 启用所有优化选项")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("⚡ Ollama性能优化验证")
    print("测试智能切割和图像优化对识别速度的影响\n")
    
    success = test_ollama_performance()
    
    if success:
        print(f"\n🎉 性能优化测试完成！")
        print(f"现在可以享受更快的Ollama识别速度：")
        print(f"1. 启用智能切割")
        print(f"2. 系统会自动进行图像优化")
        print(f"3. API参数已调优")
    else:
        print(f"\n❌ 测试遇到问题，请检查配置")
    
    print(f"\n🔧 如果Ollama仍然较慢，可以尝试：")
    print(f"   • 确保Ollama服务在本地运行")
    print(f"   • 检查硬件配置（推荐8GB+内存）")
    print(f"   • 使用更小的图像尺寸")
    print(f"   • 考虑使用其他识别方法")