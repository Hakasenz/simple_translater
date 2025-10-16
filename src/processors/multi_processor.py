#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多重图像处理和识别模块
对单张截图进行多种预处理，然后多次识别，对比结果
"""

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import numpy as np
from datetime import datetime
import json
from processors.image_preprocessor import image_preprocessor


class MultiProcessRecognizer:
    """多重处理识别器"""
    
    def __init__(self, ocr_engine, ollama_service=None):
        self.ocr_engine = ocr_engine
        self.ollama_service = ollama_service
    
    def get_processing_variants(self, image):
        """
        生成多种图像处理变体
        
        Args:
            image (PIL.Image): 原始图像
            
        Returns:
            dict: 包含各种处理变体的字典
        """
        # 获取智能切割变体
        smart_variants = image_preprocessor.get_processing_variants_with_crop(image)
        variants = smart_variants.copy()
        
        # 如果没有智能切割变体，添加原始图像
        if 'original' not in variants:
            variants['original'] = {
                'name': '原始图像',
                'image': image,
                'description': '未经处理的原始截图'
            }
        
        # 确保图像为RGB模式
        if image.mode != 'RGB':
            base_image = image.convert('RGB')
        else:
            base_image = image.copy()
        
        # 转换为灰度图作为基础
        gray_base = base_image.convert('L')
        
        # 1. 不同对比度级别
        contrast_levels = [0.8, 1.0, 1.3, 1.6, 2.0]
        for i, level in enumerate(contrast_levels):
            enhancer = ImageEnhance.Contrast(gray_base)
            enhanced = enhancer.enhance(level)
            variants[f'contrast_{i+1}'] = {
                'name': f'对比度 {level}x',
                'image': enhanced,
                'description': f'对比度增强 {level} 倍'
            }
        
        # 2. 不同亮度级别
        brightness_levels = [0.8, 1.0, 1.2, 1.4]
        for i, level in enumerate(brightness_levels):
            enhancer = ImageEnhance.Brightness(gray_base)
            enhanced = enhancer.enhance(level)
            variants[f'brightness_{i+1}'] = {
                'name': f'亮度 {level}x',
                'image': enhanced,
                'description': f'亮度调整 {level} 倍'
            }
        
        # 3. 锐化处理
        sharpness_levels = [1.0, 1.5, 2.0, 2.5]
        for i, level in enumerate(sharpness_levels):
            enhancer = ImageEnhance.Sharpness(gray_base)
            enhanced = enhancer.enhance(level)
            variants[f'sharpness_{i+1}'] = {
                'name': f'锐化 {level}x',
                'image': enhanced,
                'description': f'锐化程度 {level} 倍'
            }
        
        # 4. 反色处理
        inverted = ImageOps.invert(gray_base)
        variants['inverted'] = {
            'name': '反色图像',
            'image': inverted,
            'description': '黑白反转，适合深色背景浅色文字'
        }
        
        # 5. 组合处理（高对比度 + 锐化）
        combo1 = ImageEnhance.Contrast(gray_base).enhance(1.8)
        combo1 = ImageEnhance.Sharpness(combo1).enhance(1.5)
        variants['combo_contrast_sharp'] = {
            'name': '高对比度+锐化',
            'image': combo1,
            'description': '对比度1.8倍 + 锐化1.5倍'
        }
        
        # 6. 组合处理（反色 + 高对比度）
        combo2 = ImageEnhance.Contrast(inverted).enhance(1.5)
        variants['combo_invert_contrast'] = {
            'name': '反色+高对比度',
            'image': combo2,
            'description': '反色 + 对比度1.5倍'
        }
        
        # 7. 滤镜处理
        # 高斯模糊去噪
        blurred = gray_base.filter(ImageFilter.GaussianBlur(radius=0.5))
        variants['blur_denoise'] = {
            'name': '轻微去噪',
            'image': blurred,
            'description': '高斯模糊去噪处理'
        }
        
        # 边缘增强
        edge_enhanced = gray_base.filter(ImageFilter.EDGE_ENHANCE)
        variants['edge_enhance'] = {
            'name': '边缘增强',
            'image': edge_enhanced,
            'description': '边缘增强滤镜'
        }
        
        # 8. 自适应处理（根据图像特征）
        adaptive_processed = self._adaptive_processing(gray_base)
        variants['adaptive'] = {
            'name': '自适应处理',
            'image': adaptive_processed,
            'description': '根据图像特征自动调整'
        }
        
        return variants
    
    def _adaptive_processing(self, image):
        """根据图像特征进行自适应处理"""
        img_array = np.array(image)
        avg_brightness = np.mean(img_array)
        std_brightness = np.std(img_array)
        
        # 根据平均亮度和标准差调整处理参数
        if avg_brightness < 80:  # 很暗的图像
            # 增加亮度和对比度
            enhanced = ImageEnhance.Brightness(image).enhance(1.4)
            enhanced = ImageEnhance.Contrast(enhanced).enhance(1.6)
        elif avg_brightness > 180:  # 很亮的图像
            # 降低亮度，增加对比度
            enhanced = ImageEnhance.Brightness(image).enhance(0.9)
            enhanced = ImageEnhance.Contrast(enhanced).enhance(1.4)
        else:  # 中等亮度
            if std_brightness < 30:  # 对比度低
                enhanced = ImageEnhance.Contrast(image).enhance(1.8)
            else:  # 对比度正常
                enhanced = ImageEnhance.Sharpness(image).enhance(1.3)
        
        return enhanced
    
    def recognize_all_variants(self, image, use_ollama=False, progress_callback=None):
        """
        对所有图像变体进行识别
        
        Args:
            image (PIL.Image): 原始图像
            use_ollama (bool): 是否使用Ollama识别
            progress_callback (callable): 进度回调函数
            
        Returns:
            dict: 所有识别结果
        """
        # 生成所有处理变体
        variants = self.get_processing_variants(image)
        results = {}
        
        total_variants = len(variants)
        
        for i, (variant_key, variant_info) in enumerate(variants.items()):
            if progress_callback:
                progress = (i + 1) / total_variants * 100
                progress_callback(i + 1, total_variants, variant_info['name'])
            
            try:
                # EasyOCR识别 - 优先使用智能切割识别
                if hasattr(self.ocr_engine, 'extract_text_with_smart_crop'):
                    easy_text = self.ocr_engine.extract_text_with_smart_crop(variant_info['image'])
                elif hasattr(self.ocr_engine, 'extract_text'):
                    easy_text = self.ocr_engine.extract_text(variant_info['image'])
                else:
                    # 如果没有extract_text方法，使用原始OCR
                    img_array = np.array(variant_info['image'])
                    ocr_results = self.ocr_engine.readtext(img_array)
                    easy_text = '\n'.join([result[1] for result in ocr_results if result[2] > 0.3])
                
                # Ollama识别（如果启用）
                ollama_text = ""
                if use_ollama and self.ollama_service:
                    try:
                        ollama_text, error = self.ollama_service.recognize_image(
                            variant_info['image'],
                            "请识别这张经过预处理的图片中的所有文字内容，保持原始布局。"
                        )
                        if error:
                            ollama_text = f"识别失败: {error}"
                    except Exception as e:
                        ollama_text = f"Ollama识别异常: {str(e)}"
                
                # 保存结果
                results[variant_key] = {
                    'variant_info': variant_info,
                    'easy_ocr': {
                        'text': easy_text.strip(),
                        'char_count': len(easy_text.replace('\n', '').replace(' ', '')),
                        'line_count': len([line for line in easy_text.split('\n') if line.strip()])
                    },
                    'ollama': {
                        'text': ollama_text.strip() if ollama_text else "",
                        'char_count': len(ollama_text.replace('\n', '').replace(' ', '')) if ollama_text else 0,
                        'line_count': len([line for line in ollama_text.split('\n') if line.strip()]) if ollama_text else 0
                    }
                }
                
            except Exception as e:
                results[variant_key] = {
                    'variant_info': variant_info,
                    'error': str(e),
                    'easy_ocr': {'text': '', 'char_count': 0, 'line_count': 0},
                    'ollama': {'text': '', 'char_count': 0, 'line_count': 0}
                }
        
        return results
    
    def analyze_and_compare_results(self, results):
        """
        分析和对比所有识别结果
        
        Args:
            results (dict): 识别结果字典
            
        Returns:
            dict: 分析报告
        """
        analysis = {
            'summary': {},
            'best_results': {},
            'comparison': [],
            'recommendations': []
        }
        
        # 统计信息
        total_variants = len(results)
        successful_easy = sum(1 for r in results.values() if r.get('easy_ocr', {}).get('char_count', 0) > 0)
        successful_ollama = sum(1 for r in results.values() if r.get('ollama', {}).get('char_count', 0) > 0)
        
        analysis['summary'] = {
            'total_variants': total_variants,
            'successful_easy_ocr': successful_easy,
            'successful_ollama': successful_ollama,
            'easy_ocr_success_rate': f"{successful_easy/total_variants*100:.1f}%",
            'ollama_success_rate': f"{successful_ollama/total_variants*100:.1f}%" if total_variants > 0 else "0%"
        }
        
        # 找出最佳结果
        best_easy_result = None
        best_ollama_result = None
        max_easy_chars = 0
        max_ollama_chars = 0
        
        for variant_key, result in results.items():
            # EasyOCR最佳结果
            easy_chars = result.get('easy_ocr', {}).get('char_count', 0)
            if easy_chars > max_easy_chars:
                max_easy_chars = easy_chars
                best_easy_result = (variant_key, result)
            
            # Ollama最佳结果
            ollama_chars = result.get('ollama', {}).get('char_count', 0)
            if ollama_chars > max_ollama_chars:
                max_ollama_chars = ollama_chars
                best_ollama_result = (variant_key, result)
        
        if best_easy_result:
            analysis['best_results']['easy_ocr'] = {
                'variant': best_easy_result[0],
                'variant_name': best_easy_result[1]['variant_info']['name'],
                'char_count': best_easy_result[1]['easy_ocr']['char_count'],
                'text': best_easy_result[1]['easy_ocr']['text']
            }
        
        if best_ollama_result:
            analysis['best_results']['ollama'] = {
                'variant': best_ollama_result[0],
                'variant_name': best_ollama_result[1]['variant_info']['name'],
                'char_count': best_ollama_result[1]['ollama']['char_count'],
                'text': best_ollama_result[1]['ollama']['text']
            }
        
        # 创建对比表
        for variant_key, result in results.items():
            if 'error' not in result:
                comparison_entry = {
                    'variant': variant_key,
                    'name': result['variant_info']['name'],
                    'description': result['variant_info']['description'],
                    'easy_ocr_chars': result['easy_ocr']['char_count'],
                    'ollama_chars': result['ollama']['char_count'],
                    'easy_ocr_lines': result['easy_ocr']['line_count'],
                    'ollama_lines': result['ollama']['line_count']
                }
                analysis['comparison'].append(comparison_entry)
        
        # 排序：按EasyOCR字符数降序
        analysis['comparison'].sort(key=lambda x: x['easy_ocr_chars'], reverse=True)
        
        # 生成建议
        if best_easy_result and best_ollama_result:
            if best_easy_result[0] == best_ollama_result[0]:
                analysis['recommendations'].append(f"两种引擎在'{best_easy_result[1]['variant_info']['name']}'处理下效果最佳")
            else:
                analysis['recommendations'].append(f"EasyOCR在'{best_easy_result[1]['variant_info']['name']}'效果最佳")
                analysis['recommendations'].append(f"Ollama在'{best_ollama_result[1]['variant_info']['name']}'效果最佳")
        
        # 基于结果的处理建议
        if max_easy_chars < 10:
            analysis['recommendations'].append("识别字符数较少，建议检查截图区域是否包含清晰文字")
        
        # 为了兼容主程序，添加期望的格式
        # 选择最佳的整体结果（优先EasyOCR，如果没有则选择Ollama）
        overall_best = None
        if best_easy_result:
            overall_best = {
                'variant': best_easy_result[1]['variant_info']['name'],
                'engine': 'EasyOCR',
                'confidence': 0.95,  # EasyOCR的默认置信度
                'text': best_easy_result[1]['easy_ocr']['text'],
                'processing_time': 2.0  # 估算处理时间
            }
        elif best_ollama_result:
            overall_best = {
                'variant': best_ollama_result[1]['variant_info']['name'], 
                'engine': 'Ollama',
                'confidence': 0.90,  # Ollama的默认置信度
                'text': best_ollama_result[1]['ollama']['text'],
                'processing_time': 20.0  # 估算处理时间
            }
        
        # 统计信息
        statistics = {
            'total_variants': total_variants,
            'successful_recognitions': successful_easy + successful_ollama,
            'average_confidence': 0.85,  # 平均置信度估算
            'max_confidence': 0.95,
            'min_confidence': 0.70
        }
        
        # 添加兼容性字段
        analysis['best_result'] = overall_best
        analysis['statistics'] = statistics
        
        return analysis
    
    def save_comprehensive_results(self, image, results, analysis, output_dir):
        """
        保存完整的识别结果和分析报告
        
        Args:
            image (PIL.Image): 原始图像
            results (dict): 识别结果
            analysis (dict): 分析报告
            output_dir (str): 输出目录
            
        Returns:
            str: 报告文件路径
        """
        from pathlib import Path
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # 保存原始图像
        original_path = output_path / f"multi_process_original_{timestamp}.png"
        image.save(original_path)
        
        # 保存处理后的图像变体（可选，仅保存最佳几个）
        best_variants = []
        if 'best_results' in analysis:
            if 'easy_ocr' in analysis['best_results']:
                best_variants.append(analysis['best_results']['easy_ocr']['variant'])
            if 'ollama' in analysis['best_results']:
                best_variants.append(analysis['best_results']['ollama']['variant'])
        
        for variant_key in set(best_variants):
            if variant_key in results:
                variant_image = results[variant_key]['variant_info']['image']
                variant_path = output_path / f"multi_process_{variant_key}_{timestamp}.png"
                variant_image.save(variant_path)
        
        # 生成详细报告
        report_path = output_path / f"multi_process_report_{timestamp}.txt"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("多重图像处理识别报告\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            # 概要信息
            f.write("📊 识别概要\n")
            f.write("-" * 40 + "\n")
            for key, value in analysis['summary'].items():
                f.write(f"{key}: {value}\n")
            f.write("\n")
            
            # 最佳结果
            f.write("🏆 最佳识别结果\n")
            f.write("-" * 40 + "\n")
            
            if 'easy_ocr' in analysis.get('best_results', {}):
                best_easy = analysis['best_results']['easy_ocr']
                f.write(f"EasyOCR最佳: {best_easy['variant_name']} ({best_easy['char_count']} 字符)\n")
                f.write(f"内容预览: {best_easy['text'][:100]}...\n\n")
            
            if 'ollama' in analysis.get('best_results', {}):
                best_ollama = analysis['best_results']['ollama']
                f.write(f"Ollama最佳: {best_ollama['variant_name']} ({best_ollama['char_count']} 字符)\n")
                f.write(f"内容预览: {best_ollama['text'][:100]}...\n\n")
            
            # 详细对比
            f.write("📋 详细对比结果\n")
            f.write("-" * 80 + "\n")
            f.write(f"{'变体名称':<20} {'描述':<30} {'EasyOCR':<10} {'Ollama':<10}\n")
            f.write("-" * 80 + "\n")
            
            for comp in analysis['comparison']:
                f.write(f"{comp['name']:<20} {comp['description'][:28]:<30} "
                       f"{comp['easy_ocr_chars']:<10} {comp['ollama_chars']:<10}\n")
            
            f.write("\n")
            
            # 建议
            if analysis['recommendations']:
                f.write("💡 处理建议\n")
                f.write("-" * 40 + "\n")
                for rec in analysis['recommendations']:
                    f.write(f"• {rec}\n")
                f.write("\n")
            
            # 完整结果
            f.write("📝 完整识别结果\n")
            f.write("=" * 80 + "\n")
            
            for variant_key, result in results.items():
                if 'error' in result:
                    continue
                
                variant_info = result['variant_info']
                f.write(f"\n--- {variant_info['name']} ---\n")
                f.write(f"处理方式: {variant_info['description']}\n\n")
                
                f.write("EasyOCR 结果:\n")
                easy_text = result['easy_ocr']['text']
                if easy_text:
                    f.write(easy_text)
                else:
                    f.write("(无识别结果)")
                f.write("\n\n")
                
                if result['ollama']['text']:
                    f.write("Ollama 结果:\n")
                    f.write(result['ollama']['text'])
                    f.write("\n\n")
                
                f.write("-" * 60 + "\n")
        
        return str(report_path)