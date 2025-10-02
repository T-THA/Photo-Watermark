#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用配置管理模块
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

class AppSettings:
    """应用设置管理类"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".watermark_pro"
        self.config_file = self.config_dir / "settings.json"
        self.templates_dir = self.config_dir / "templates"
        
        # 默认设置
        self.default_settings = {
            "window": {
                "width": 1200,
                "height": 800,
                "x": 100,
                "y": 100
            },
            "paths": {
                "last_input_dir": str(Path.home()),
                "last_output_dir": str(Path.home() / "Desktop")
            },
            "watermark": {
                "text": "Sample Watermark",
                "font_size": 30,
                "font_color": "white",
                "position": "bottom-right",
                "opacity": 80
            },
            "export": {
                "format": "JPEG",
                "quality": 95,
                "naming_rule": "suffix",
                "suffix": "_watermarked"
            },
            "ui": {
                "show_grid": False,
                "auto_preview": True,
                "theme": "default"
            }
        }
        
        self.settings = self.default_settings.copy()
        self._ensure_config_dir()
        self.load_settings()
    
    def _ensure_config_dir(self):
        """确保配置目录存在"""
        self.config_dir.mkdir(exist_ok=True)
        self.templates_dir.mkdir(exist_ok=True)
    
    def load_settings(self) -> bool:
        """加载设置文件"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    # 递归更新设置，保留默认值
                    self._update_nested_dict(self.settings, loaded_settings)
                return True
        except Exception as e:
            print(f"加载设置失败: {e}")
        return False
    
    def save_settings(self) -> bool:
        """保存设置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存设置失败: {e}")
            return False
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """获取设置值，支持点分隔的路径"""
        keys = key_path.split('.')
        value = self.settings
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any):
        """设置值，支持点分隔的路径"""
        keys = key_path.split('.')
        target = self.settings
        
        # 导航到目标字典
        for key in keys[:-1]:
            if key not in target:
                target[key] = {}
            target = target[key]
        
        # 设置最终值
        target[keys[-1]] = value
    
    def reset_to_default(self):
        """重置为默认设置"""
        self.settings = self.default_settings.copy()
    
    def _update_nested_dict(self, target: Dict, source: Dict):
        """递归更新嵌套字典"""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._update_nested_dict(target[key], value)
            else:
                target[key] = value


# 全局设置实例
app_settings = AppSettings()