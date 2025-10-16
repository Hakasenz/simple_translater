#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
处理配置文件的读取、保存和管理
"""

import os
import configparser


class ConfigManager:
    def __init__(self, config_file="config/config.ini"):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            self.config.read(self.config_file, encoding='utf-8')
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """创建默认配置文件"""
        self.config.add_section('settings')
        self.config.set('settings', 'capture_area_x', '100')
        self.config.set('settings', 'capture_area_y', '100')
        self.config.set('settings', 'capture_area_width', '800')
        self.config.set('settings', 'capture_area_height', '200')
        self.config.set('settings', 'capture_interval', '5')
        self.config.set('settings', 'output_dir', './output')
        self.config.set('settings', 'ocr_languages', 'ch_sim,en')
        self.config.set('settings', 'save_screenshots', 'true')
        self.config.set('settings', 'smart_crop', 'true')
        self.config.set('settings', 'save_slices', 'true')
        self.config.set('settings', 'text_overlay', 'false')
        self.config.set('settings', 'screen_overlay', 'false')
        
        self.save_config()
    
    def save_config(self):
        """保存配置到文件"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            self.config.write(f)
    
    def get(self, section, key, fallback=None):
        """获取配置值"""
        return self.config.get(section, key, fallback=fallback)
    
    def getboolean(self, section, key, fallback=False):
        """获取布尔配置值"""
        return self.config.getboolean(section, key, fallback=fallback)
    
    def set(self, section, key, value):
        """设置配置值"""
        self.config.set(section, key, value)
    
    def update_from_gui(self, gui_values):
        """从GUI界面更新配置"""
        self.set('settings', 'capture_area_x', str(gui_values['x']))
        self.set('settings', 'capture_area_y', str(gui_values['y']))
        self.set('settings', 'capture_area_width', str(gui_values['width']))
        self.set('settings', 'capture_area_height', str(gui_values['height']))
        self.set('settings', 'capture_interval', str(gui_values['interval']))
        self.set('settings', 'output_dir', str(gui_values['output_dir']))
        self.set('settings', 'save_screenshots', str(gui_values['save_screenshots']).lower())
        self.set('settings', 'smart_crop', str(gui_values['smart_crop']).lower())
        self.set('settings', 'save_slices', str(gui_values['save_slices']).lower())
        self.set('settings', 'text_overlay', str(gui_values['text_overlay']).lower())
        if 'screen_overlay' in gui_values:
            self.set('settings', 'screen_overlay', str(gui_values['screen_overlay']).lower())
        self.save_config()
    
    def get_all_settings(self):
        """获取所有配置设置"""
        settings = {}
        for section in self.config.sections():
            settings[section] = dict(self.config.items(section))
        return settings