#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
路径管理工具
统一处理项目中的所有路径转换和管理
"""

import os
from pathlib import Path


class PathManager:
    """统一的路径管理器"""
    
    def __init__(self):
        # 获取项目根目录（src的父目录）
        self.src_dir = Path(__file__).parent
        self.project_root = self.src_dir.parent
    
    def resolve_output_dir(self, output_dir_config):
        """
        解析输出目录配置，统一处理相对路径和绝对路径
        
        Args:
            output_dir_config (str): 配置文件中的输出目录
            
        Returns:
            Path: 解析后的绝对路径
        """
        if not output_dir_config:
            # 默认输出目录
            return self.project_root / "output"
        
        if output_dir_config.startswith('./'):
            # 相对于项目根目录的路径
            return self.project_root / output_dir_config[2:]
        elif output_dir_config.startswith('../'):
            # 相对于项目根目录的上级路径
            return self.project_root.parent / output_dir_config[3:]
        elif Path(output_dir_config).is_absolute():
            # 绝对路径
            return Path(output_dir_config)
        else:
            # 相对路径，相对于项目根目录
            return self.project_root / output_dir_config
    
    def ensure_output_dir(self, output_dir_config):
        """
        确保输出目录存在，如果不存在则创建
        
        Args:
            output_dir_config (str): 配置文件中的输出目录
            
        Returns:
            Path: 创建后的输出目录路径
        """
        output_dir = self.resolve_output_dir(output_dir_config)
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    
    def get_project_root(self):
        """获取项目根目录"""
        return self.project_root
    
    def get_src_dir(self):
        """获取src目录"""
        return self.src_dir
    
    def get_config_path(self):
        """获取配置文件路径"""
        return self.project_root / "config" / "config.ini"
    
    def normalize_path(self, path):
        """标准化路径格式"""
        return Path(path).resolve()


# 全局路径管理器实例
path_manager = PathManager()