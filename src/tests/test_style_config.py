"""
测试样式预设配置保存功能
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from managers.config_manager import ConfigManager

def test_style_config():
    """测试样式配置保存和读取"""
    print("测试样式预设配置...")
    
    # 创建配置管理器
    config_manager = ConfigManager()
    
    # 确保settings段存在
    if not config_manager.has_section('settings'):
        config_manager.add_section('settings')
    
    # 测试保存样式预设
    try:
        config_manager.set('settings', 'current_text_style_preset', '经典黄字黑底')
        config_manager.save_config()
        print("✅ 样式预设保存成功")
        
        # 测试读取样式预设
        preset_name = config_manager.get('settings', 'current_text_style_preset', fallback=None)
        if preset_name:
            print(f"✅ 样式预设读取成功: {preset_name}")
        else:
            print("❌ 样式预设读取失败")
            
    except Exception as e:
        print(f"❌ 样式预设测试失败: {e}")

    # 查看最终配置文件
    try:
        with open('config.ini', 'r', encoding='utf-8') as f:
            print("\n当前配置文件内容:")
            print(f.read())
    except Exception as e:
        print(f"读取配置文件失败: {e}")

if __name__ == "__main__":
    test_style_config()