#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用配置管理模块 - 统一管理应用设置和用户偏好
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from core.watermark_engine import WatermarkConfig
from core.file_handler import ExportSettings
from datetime import datetime


@dataclass
class AppConfig:
    """应用配置数据类"""
    # 窗口设置
    window_width: int = 1200
    window_height: int = 800
    window_x: int = -1  # -1表示居中
    window_y: int = -1
    window_maximized: bool = False
    
    # 界面设置
    theme: str = "default"  # default, dark
    language: str = "zh_CN"  # zh_CN, en_US
    show_thumbnails: bool = True
    thumbnail_size: int = 120
    
    # 文件设置
    last_input_dir: str = ""
    last_output_dir: str = ""
    remember_paths: bool = True
    auto_backup: bool = True
    
    # 性能设置
    max_image_size: int = 4096  # 最大图片尺寸
    preview_quality: str = "medium"  # low, medium, high
    parallel_processing: bool = True
    max_workers: int = 4
    
    # 水印默认设置
    default_watermark: Optional[Dict[str, Any]] = None
    
    # 导出默认设置
    default_export: Optional[Dict[str, Any]] = None


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: Optional[str] = None):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置目录路径，如果为None则使用默认位置
        """
        if config_dir is None:
            # 使用用户目录下的应用配置目录
            self.config_dir = Path.home() / ".watermark_app"
        else:
            self.config_dir = Path(config_dir)
        
        self.config_dir.mkdir(exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.presets_file = self.config_dir / "presets.json"
        
        self.config = AppConfig()
        self.watermark_presets: Dict[str, Dict[str, Any]] = {}
        # lightweight metadata for presets: {name: {description, created_at, modified_at}}
        self.watermark_presets_meta: Dict[str, Dict[str, Any]] = {}
        self.export_presets: Dict[str, Dict[str, Any]] = {}
        
        self._load_config()
        self._load_presets()
    
    def load_config(self) -> AppConfig:
        """加载配置"""
        return self._load_config()
    
    def save_config(self, config: Optional[AppConfig] = None) -> bool:
        """保存配置"""
        if config:
            self.config = config
        
        try:
            config_data = asdict(self.config)
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    def get_config(self) -> AppConfig:
        """获取当前配置"""
        return self.config
    
    def update_config(self, **kwargs) -> bool:
        """更新配置项"""
        try:
            for key, value in kwargs.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
            
            return self.save_config()
        except Exception as e:
            print(f"更新配置失败: {e}")
            return False
    
    def reset_config(self) -> bool:
        """重置配置为默认值"""
        self.config = AppConfig()
        return self.save_config()
    
    # 水印预设管理
    def save_watermark_preset(self, name: str, config: WatermarkConfig) -> bool:
        """保存水印预设"""
        try:
            now = datetime.now().isoformat()
            preset_dict = asdict(config)
            self.watermark_presets[name] = preset_dict
            meta = self.watermark_presets_meta.get(name, {})
            # set created_at if not exists
            if 'created_at' not in meta:
                meta['created_at'] = now
            meta['modified_at'] = now
            # keep description if already present
            self.watermark_presets_meta[name] = meta
            return self._save_presets()
        except Exception as e:
            print(f"保存水印预设失败: {e}")
            return False
    
    def load_watermark_preset(self, name: str) -> Optional[WatermarkConfig]:
        """加载水印预设"""
        if name in self.watermark_presets:
            try:
                data = self.watermark_presets[name]
                return WatermarkConfig(**data)
            except Exception as e:
                print(f"加载水印预设失败: {e}")
        return None
    
    def get_watermark_presets(self) -> Dict[str, Dict[str, Any]]:
        """获取所有水印预设"""
        # return legacy-compatible mapping name->preset dict (without meta)
        return self.watermark_presets.copy()
    
    def get_preset_meta(self, name: str) -> Dict[str, Any]:
        """获取指定模板的元数据（描述、时间戳等）"""
        return self.watermark_presets_meta.get(name, {}).copy()
    
    def set_preset_meta(self, name: str, meta: Dict[str, Any]) -> bool:
        """设置或更新模板元数据并保存"""
        try:
            cur = self.watermark_presets_meta.get(name, {})
            cur.update(meta or {})
            # ensure modified_at updated
            cur['modified_at'] = datetime.now().isoformat()
            if 'created_at' not in cur:
                cur['created_at'] = cur['modified_at']
            self.watermark_presets_meta[name] = cur
            return self._save_presets()
        except Exception as e:
            print(f"设置模板元数据失败: {e}")
            return False
    
    def delete_watermark_preset(self, name: str) -> bool:
        """删除水印预设"""
        if name in self.watermark_presets:
            del self.watermark_presets[name]
            # also remove meta
            if name in self.watermark_presets_meta:
                del self.watermark_presets_meta[name]
            return self._save_presets()
        return False
    
    # 导出预设管理
    def save_export_preset(self, name: str, settings: ExportSettings) -> bool:
        """保存导出预设"""
        try:
            self.export_presets[name] = asdict(settings)
            return self._save_presets()
        except Exception as e:
            print(f"保存导出预设失败: {e}")
            return False
    
    def load_export_preset(self, name: str) -> Optional[ExportSettings]:
        """加载导出预设"""
        if name in self.export_presets:
            try:
                data = self.export_presets[name]
                return ExportSettings(**data)
            except Exception as e:
                print(f"加载导出预设失败: {e}")
        return None
    
    def get_export_presets(self) -> Dict[str, Dict[str, Any]]:
        """获取所有导出预设"""
        return self.export_presets.copy()
    
    def delete_export_preset(self, name: str) -> bool:
        """删除导出预设"""
        if name in self.export_presets:
            del self.export_presets[name]
            return self._save_presets()
        return False
    
    # 默认设置管理
    def set_default_watermark(self, config: WatermarkConfig):
        """设置默认水印配置"""
        self.config.default_watermark = asdict(config)
        self.save_config()
    
    def get_default_watermark(self) -> WatermarkConfig:
        """获取默认水印配置"""
        if self.config.default_watermark:
            try:
                return WatermarkConfig(**self.config.default_watermark)
            except:
                pass
        return WatermarkConfig()
    
    def set_default_export(self, settings: ExportSettings):
        """设置默认导出设置"""
        self.config.default_export = asdict(settings)
        self.save_config()
    
    def get_default_export(self) -> ExportSettings:
        """获取默认导出设置"""
        if self.config.default_export:
            try:
                return ExportSettings(**self.config.default_export)
            except:
                pass
        return ExportSettings(output_dir="")
    
    # 路径管理
    def update_last_paths(self, input_dir: str = None, output_dir: str = None):
        """更新最后使用的路径"""
        if self.config.remember_paths:
            if input_dir:
                self.config.last_input_dir = input_dir
            if output_dir:
                self.config.last_output_dir = output_dir
            self.save_config()
    
    def get_last_input_dir(self) -> str:
        """获取最后使用的输入目录"""
        if self.config.remember_paths and self.config.last_input_dir:
            return self.config.last_input_dir
        return str(Path.home())
    
    def get_last_output_dir(self) -> str:
        """获取最后使用的输出目录"""
        if self.config.remember_paths and self.config.last_output_dir:
            return self.config.last_output_dir
        return str(Path.home() / "Documents")
    
    # 私有方法
    def _load_config(self) -> AppConfig:
        """加载配置文件"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 创建配置对象，忽略未知字段
                valid_fields = {k: v for k, v in data.items() 
                               if k in AppConfig.__annotations__}
                self.config = AppConfig(**valid_fields)
                
            except Exception as e:
                print(f"加载配置失败，使用默认配置: {e}")
                self.config = AppConfig()
        else:
            # 首次运行，创建默认配置
            self.config = AppConfig()
            self.save_config()
        
        return self.config
    
    def _load_presets(self):
        """加载预设文件"""
        if self.presets_file.exists():
            try:
                with open(self.presets_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.watermark_presets = data.get('watermark_presets', {})
                # load optional meta mapping
                self.watermark_presets_meta = data.get('watermark_meta', {})
                self.export_presets = data.get('export_presets', {})
                
            except Exception as e:
                print(f"加载预设失败: {e}")
                self.watermark_presets = {}
                self.export_presets = {}
        
        # 添加一些默认预设
        self._create_default_presets()
    
    def _save_presets(self) -> bool:
        """保存预设文件"""
        try:
            data = {
                'watermark_presets': self.watermark_presets,
                'watermark_meta': self.watermark_presets_meta,
                'export_presets': self.export_presets
            }
            
            with open(self.presets_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"保存预设失败: {e}")
            return False
    
    def _create_default_presets(self):
        """创建默认预设"""
        # 默认水印预设
        if not self.watermark_presets:
            default_watermarks = {
                "简单白色": (WatermarkConfig(
                    text="水印文字",
                    font_size=30,
                    font_color="white",
                    position="bottom-right",
                    opacity=80
                ), "简单白色文字水印"),
                "大号居中": (WatermarkConfig(
                    text="版权所有",
                    font_size=60,
                    font_color="white",
                    position="center",
                    opacity=50
                ), "大号居中水印"),
                "小号左上": (WatermarkConfig(
                    text="© 2024",
                    font_size=20,
                    font_color="black",
                    position="top-left",
                    opacity=70
                ), "小号左上角版权信息")
            }
            
            for name, (config, desc) in default_watermarks.items():
                self.watermark_presets[name] = asdict(config)
                now = datetime.now().isoformat()
                self.watermark_presets_meta[name] = {'description': desc, 'created_at': now, 'modified_at': now}
        
        # 默认导出预设
        if not self.export_presets:
            default_exports = {
                "高质量JPEG": ExportSettings(
                    output_dir="",
                    format="JPEG",
                    quality=95,
                    naming_rule="suffix"
                ),
                "PNG无损": ExportSettings(
                    output_dir="",
                    format="PNG",
                    quality=100,
                    naming_rule="suffix"
                ),
                "网页优化": ExportSettings(
                    output_dir="",
                    format="JPEG",
                    quality=85,
                    naming_rule="suffix",
                    resize_enabled=True,
                    resize_mode="width",
                    target_width=1920
                )
            }
            
            for name, settings in default_exports.items():
                self.export_presets[name] = asdict(settings)
        
        self._save_presets()


# 全局配置管理器实例
_config_manager = None


def get_config_manager() -> ConfigManager:
    """获取全局配置管理器实例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def init_config(config_dir: Optional[str] = None) -> ConfigManager:
    """初始化配置管理器"""
    global _config_manager
    _config_manager = ConfigManager(config_dir)
    return _config_manager