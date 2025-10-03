#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水印设置面板组件 - 水印参数配置界面
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
from core.watermark_engine import WatermarkConfig
import os
from pathlib import Path
from dataclasses import asdict


class WatermarkPanel:
    """水印设置面板组件"""
    
    def __init__(self, parent: tk.Widget, change_callback: Callable[[], None], config_manager=None):
        self.parent = parent
        self.change_callback = change_callback
        self.config_manager = config_manager
        self.config = WatermarkConfig()
        # store default offsets so preset selection can reset offsets (avoid leftover drag offsets)
        self._default_x_offset = self.config.x_offset
        self._default_y_offset = self.config.y_offset
        
        self._create_widgets()
        self._bind_events()
    
    def _create_widgets(self):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建笔记本组件用于分类设置
        notebook = ttk.Notebook(self.main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 基础设置页面
        basic_frame = ttk.Frame(notebook)
        notebook.add(basic_frame, text="基础设置")
        self._create_basic_settings(basic_frame)
        
        # 高级设置页面
        advanced_frame = ttk.Frame(notebook)
        notebook.add(advanced_frame, text="高级设置")
        self._create_advanced_settings(advanced_frame)
        
        # 位置设置页面
        position_frame = ttk.Frame(notebook)
        notebook.add(position_frame, text="位置设置")
        self._create_position_settings(position_frame)
    
    def _create_basic_settings(self, parent):
        """创建基础设置"""
        # 模板选择和快速操作（如果有配置管理器）
        if getattr(self, 'config_manager', None):
            preset_frame_top = ttk.Frame(parent)
            preset_frame_top.pack(fill=tk.X, pady=(0, 8))

            ttk.Label(preset_frame_top, text="模板:").pack(side=tk.LEFT)
            self.preset_var = tk.StringVar()
            self.preset_combobox = ttk.Combobox(preset_frame_top, textvariable=self.preset_var, state="readonly", width=20)
            self.preset_combobox.pack(side=tk.LEFT, padx=(5, 5))
            self.preset_combobox.bind("<<ComboboxSelected>>", lambda e: self._on_preset_selected())

            ttk.Button(preset_frame_top, text="应用", width=6, command=self._on_preset_apply).pack(side=tk.LEFT, padx=(0, 2))
            ttk.Button(preset_frame_top, text="保存", width=6, command=self._on_preset_save).pack(side=tk.LEFT, padx=(2, 2))
            ttk.Button(preset_frame_top, text="删除", width=6, command=self._on_preset_delete).pack(side=tk.LEFT, padx=(2, 2))
            ttk.Button(preset_frame_top, text="管理", width=6, command=self._open_manage_dialog).pack(side=tk.LEFT, padx=(2, 0))

            self._refresh_preset_list()

        # 水印文本
        text_frame = ttk.LabelFrame(parent, text="水印文本", padding=10)
        text_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.text_var = tk.StringVar(value=self.config.text)
        text_entry = tk.Text(text_frame, height=3, wrap=tk.WORD)
        text_entry.pack(fill=tk.X)
        text_entry.insert(tk.END, self.config.text)
        
        # 绑定文本变化事件
        text_entry.bind('<KeyRelease>', self._on_text_changed)
        self.text_widget = text_entry
        
        # 字体大小
        size_frame = ttk.LabelFrame(parent, text="字体大小", padding=10)
        size_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.font_size_var = tk.IntVar(value=self.config.font_size)
        
        size_scale = ttk.Scale(size_frame, from_=8, to=200, variable=self.font_size_var, 
                              orient=tk.HORIZONTAL, command=self._on_setting_changed)
        size_scale.pack(fill=tk.X, pady=(0, 5))
        
        size_spinbox = ttk.Spinbox(size_frame, from_=8, to=200, textvariable=self.font_size_var,
                                  width=10, command=self._on_setting_changed)
        size_spinbox.pack()
        
        # 字体样式（粗体/斜体）已删除
        
        # 字体颜色
        color_frame = ttk.LabelFrame(parent, text="字体颜色", padding=10)
        color_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.font_color_var = tk.StringVar(value=self.config.font_color)
        
        # 预设颜色按钮
        color_buttons_frame = ttk.Frame(color_frame)
        color_buttons_frame.pack(fill=tk.X, pady=(0, 5))
        
        colors = [
            ("白色", "white", "#FFFFFF"),
            ("黑色", "black", "#000000"),
            ("红色", "red", "#FF0000"),
            ("绿色", "green", "#00FF00"),
            ("蓝色", "blue", "#0000FF"),
            ("黄色", "yellow", "#FFFF00")
        ]
        
        for i, (name, value, hex_color) in enumerate(colors):
            btn = tk.Button(color_buttons_frame, text=name, bg=hex_color, width=6,
                           command=lambda v=value: self._set_color(v))
            btn.grid(row=i//3, column=i%3, padx=2, pady=2)
        
        # 自定义颜色输入
        custom_color_frame = ttk.Frame(color_frame)
        custom_color_frame.pack(fill=tk.X)
        
        ttk.Label(custom_color_frame, text="自定义颜色:").pack(side=tk.LEFT)
        color_entry = ttk.Entry(custom_color_frame, textvariable=self.font_color_var, width=15)
        color_entry.pack(side=tk.LEFT, padx=(5, 0))
        color_entry.bind('<KeyRelease>', self._on_setting_changed)
        
        # 透明度
        opacity_frame = ttk.LabelFrame(parent, text="透明度", padding=10)
        opacity_frame.pack(fill=tk.X)
        
        self.opacity_var = tk.IntVar(value=self.config.opacity)
        
        opacity_scale = ttk.Scale(opacity_frame, from_=0, to=100, variable=self.opacity_var,
                                 orient=tk.HORIZONTAL, command=self._on_setting_changed)
        opacity_scale.pack(fill=tk.X, pady=(0, 5))
        
        opacity_frame_bottom = ttk.Frame(opacity_frame)
        opacity_frame_bottom.pack(fill=tk.X)
        
        ttk.Label(opacity_frame_bottom, text="透明度:").pack(side=tk.LEFT)
        opacity_spinbox = ttk.Spinbox(opacity_frame_bottom, from_=0, to=100, 
                                     textvariable=self.opacity_var, width=8,
                                     command=self._on_setting_changed)
        opacity_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(opacity_frame_bottom, text="%").pack(side=tk.LEFT)
    
    def _create_advanced_settings(self, parent):
        """创建高级设置"""
        from PIL import ImageFont
        font_frame = ttk.LabelFrame(parent, text="字体选择 (高级功能)", padding=10)
        font_frame.pack(fill=tk.X, pady=(0, 10))
        # 设置默认字体为微软雅黑
        default_display_name = "微软雅黑 (Microsoft YaHei)"
        self.font_family_var = tk.StringVar(value=default_display_name)
        font_dir = Path(r"C:/Windows/Fonts")
        font_files = []
        font_name_map = {}
        manual_map = {
            "simhei": "黑体 (SimHei)",
            "simsun": "宋体 (SimSun)",
            "msyh": "微软雅黑 (Microsoft YaHei)",
            "msyhbd": "微软雅黑 Bold",
            "msyhl": "微软雅黑 Light",
            "arial": "Arial",
            "times": "Times New Roman",
            "calibri": "Calibri",
            "consola": "Consolas",
            "cour": "Courier New",
            "dejavusans": "DejaVu Sans",
            "liberationsans": "Liberation Sans",
            "fangsong": "仿宋 (FangSong)",
            "kaiu": "楷体 (KaiTi)",
            "stsong": "华文宋体 (STSong)",
            "stfangsong": "华文仿宋 (STFangSong)",
            "stzhongsong": "华文中宋 (STZhongsong)",
            "stxinwei": "华文新魏 (STXinwei)",
            "stcaiyun": "华文彩云 (STCaiyun)"
        }
        if font_dir.exists():
            for f in font_dir.iterdir():
                if f.suffix.lower() in [".ttf", ".ttc", ".otf"]:
                    name = f.stem
                    display_name = manual_map.get(name.lower(), None)
                    if not display_name:
                        try:
                            font_obj = ImageFont.truetype(str(f), 20)
                            font_name = font_obj.getname()[0]
                            display_name = str(font_name)
                        except Exception:
                            display_name = str(name)
                    # 防止编码异常
                    try:
                        display_name = str(display_name)
                    except Exception:
                        display_name = name
                    font_files.append(display_name)
                    font_name_map[display_name] = str(f)
        font_files = sorted(set(font_files))
        self._font_path_map = font_name_map
        font_dropdown = ttk.Combobox(font_frame, textvariable=self.font_family_var, values=font_files, state="readonly", width=30)
        font_dropdown.pack(fill=tk.X)
        font_dropdown.bind("<<ComboboxSelected>>", self._on_setting_changed)
        
        # 阴影设置
        shadow_frame = ttk.LabelFrame(parent, text="阴影效果 (高级功能)", padding=10)
        shadow_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.shadow_var = tk.BooleanVar(value=self.config.shadow)
        ttk.Checkbutton(shadow_frame, text="启用阴影", variable=self.shadow_var,
                       command=self._on_setting_changed).pack(anchor=tk.W)
        
        # 阴影颜色
        shadow_color_frame = ttk.Frame(shadow_frame)
        shadow_color_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(shadow_color_frame, text="阴影颜色:").pack(side=tk.LEFT)
        self.shadow_color_var = tk.StringVar(value=self.config.shadow_color)
        shadow_color_entry = ttk.Entry(shadow_color_frame, textvariable=self.shadow_color_var, width=15)
        shadow_color_entry.pack(side=tk.LEFT, padx=(5, 0))
        shadow_color_entry.bind('<KeyRelease>', self._on_setting_changed)
        
        # 旋转设置
        rotation_frame = ttk.LabelFrame(parent, text="旋转角度 (高级功能)", padding=10)
        rotation_frame.pack(fill=tk.X)
        
        self.rotation_var = tk.DoubleVar(value=self.config.rotation)
        
        rotation_scale = ttk.Scale(rotation_frame, from_=0, to=360, variable=self.rotation_var,
                                  orient=tk.HORIZONTAL, command=self._on_setting_changed)
        rotation_scale.pack(fill=tk.X, pady=(0, 5))
        
        rotation_bottom_frame = ttk.Frame(rotation_frame)
        rotation_bottom_frame.pack(fill=tk.X)
        
        ttk.Label(rotation_bottom_frame, text="角度:").pack(side=tk.LEFT)
        rotation_spinbox = ttk.Spinbox(rotation_bottom_frame, from_=0, to=360, 
                                      textvariable=self.rotation_var, width=8,
                                      command=self._on_setting_changed)
        rotation_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(rotation_bottom_frame, text="°").pack(side=tk.LEFT)
        
        # 快速角度按钮
        quick_rotation_frame = ttk.Frame(rotation_frame)
        quick_rotation_frame.pack(fill=tk.X, pady=(5, 0))
        
        quick_angles = [0, 45, 90, 180, 270]
        for angle in quick_angles:
            ttk.Button(quick_rotation_frame, text=f"{angle}°", width=6,
                      command=lambda a=angle: self._set_rotation(a)).pack(side=tk.LEFT, padx=(0, 5))
    
    def _create_position_settings(self, parent):
        """创建位置设置"""
        # 预设位置
        preset_frame = ttk.LabelFrame(parent, text="预设位置", padding=10)
        preset_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.position_var = tk.StringVar(value=self.config.position)
        
        # 九宫格布局
        positions = [
            ("左上", "top-left", 0, 0),
            ("上中", "top-center", 0, 1),
            ("右上", "top-right", 0, 2),
            ("左中", "center-left", 1, 0),
            ("正中", "center", 1, 1),
            ("右中", "center-right", 1, 2),
            ("左下", "bottom-left", 2, 0),
            ("下中", "bottom-center", 2, 1),
            ("右下", "bottom-right", 2, 2)
        ]
        
        for text, value, row, col in positions:
            # do not bind Radiobutton to _on_setting_changed directly —
            # we rely on position_var.trace to reset offsets before notifying change
            btn = ttk.Radiobutton(preset_frame, text=text, variable=self.position_var,
                                 value=value)
            btn.grid(row=row, column=col, padx=5, pady=2, sticky="w")
        
        # 偏移设置
        offset_frame = ttk.LabelFrame(parent, text="位置偏移", padding=10)
        offset_frame.pack(fill=tk.X)
        
        # X偏移
        x_offset_frame = ttk.Frame(offset_frame)
        x_offset_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(x_offset_frame, text="X偏移:").pack(side=tk.LEFT)
        self.x_offset_var = tk.IntVar(value=self.config.x_offset)
        x_offset_spinbox = ttk.Spinbox(x_offset_frame, from_=0, to=200, 
                                      textvariable=self.x_offset_var, width=8,
                                      command=self._on_setting_changed)
        x_offset_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(x_offset_frame, text="像素").pack(side=tk.LEFT)
        
        # Y偏移
        y_offset_frame = ttk.Frame(offset_frame)
        y_offset_frame.pack(fill=tk.X)
        
        ttk.Label(y_offset_frame, text="Y偏移:").pack(side=tk.LEFT)
        self.y_offset_var = tk.IntVar(value=self.config.y_offset)
        y_offset_spinbox = ttk.Spinbox(y_offset_frame, from_=0, to=200, 
                                      textvariable=self.y_offset_var, width=8,
                                      command=self._on_setting_changed)
        y_offset_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(y_offset_frame, text="像素").pack(side=tk.LEFT)
    
    def _bind_events(self):
        """绑定事件"""
        # 变量绑定已在组件创建时完成
        # intercept position changes to reset offsets when user picks a preset
        # bind variable trace for position_var
        try:
            self.position_var.trace_add('write', lambda *args: self._on_position_changed())
        except Exception:
            # older tkinter
            try:
                self.position_var.trace('w', lambda *args: self._on_position_changed())
            except Exception:
                pass
    
    def get_config(self) -> WatermarkConfig:
        """获取当前配置"""
        # 获取文本内容
        text_content = self.text_widget.get("1.0", tk.END).strip()
        
        # 更新配置
        self.config.text = text_content
        self.config.font_size = self.font_size_var.get()
        self.config.font_color = self.font_color_var.get()
        self.config.opacity = self.opacity_var.get()
        self.config.position = self.position_var.get()
        self.config.x_offset = self.x_offset_var.get()
        self.config.y_offset = self.y_offset_var.get()
        # 已删除粗体/斜体相关
        self.config.shadow = self.shadow_var.get()
        self.config.shadow_color = self.shadow_color_var.get()
        self.config.rotation = self.rotation_var.get()
        # 字体选择（传递路径）
        font_key = self.font_family_var.get() if hasattr(self, 'font_family_var') else "微软雅黑 (Microsoft YaHei)"
        font_path = self._font_path_map.get(font_key, font_key)
        self.config.font_family = font_path
        
        return self.config
    
    def set_config(self, config: WatermarkConfig):
        """设置配置"""
        self.config = config
        
        # 更新界面
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", config.text)
        
        self.font_size_var.set(config.font_size)
        self.font_color_var.set(config.font_color)
        self.opacity_var.set(config.opacity)
        self.position_var.set(config.position)
        self.x_offset_var.set(config.x_offset)
        self.y_offset_var.set(config.y_offset)
        # 已删除粗体/斜体相关
        self.shadow_var.set(config.shadow)
        self.shadow_color_var.set(config.shadow_color)
        self.rotation_var.set(config.rotation)

        # update preset selection if this config matches a saved preset
        try:
            if getattr(self, 'config_manager', None):
                presets = self.config_manager.get_watermark_presets()
                for name, pdata in presets.items():
                    try:
                        if pdata == asdict(self.config):
                            self.preset_var.set(name)
                            break
                    except Exception:
                        continue
        except Exception:
            pass
    
    def _on_text_changed(self, event=None):
        """文本改变事件"""
        if self.change_callback:
            self.change_callback()
    
    def _on_setting_changed(self, event=None):
        """设置改变事件"""
        if self.change_callback:
            self.change_callback()
    
    def _on_position_changed(self):
        """当预设位置改变时，重置偏移为默认值，避免之前拖拽后的偏移影响预设位置"""
        try:
            new_pos = self.position_var.get()
            # if position actually changed relative to current config, reset offsets to defaults
            if hasattr(self, 'config') and getattr(self.config, 'position', None) != new_pos:
                # Reset offsets so preset snaps exactly to the anchor (avoid leftover drag offsets)
                # Use 0 so watermark aligns with the preset anchor; user can adjust offsets afterwards
                self.x_offset_var.set(0)
                self.y_offset_var.set(0)
                # update internal config to match the preset selection so get_config returns consistent values
                try:
                    self.config.position = new_pos
                    self.config.x_offset = 0
                    self.config.y_offset = 0
                except Exception:
                    pass
                # notify change
                if self.change_callback:
                    self.change_callback()
        except Exception:
            pass
    
    def _set_color(self, color: str):
        """设置颜色"""
        self.font_color_var.set(color)
        self._on_setting_changed()
    
    def _set_rotation(self, angle: float):
        """设置旋转角度"""
        self.rotation_var.set(angle)
        self._on_setting_changed()

    # --- preset helpers ---
    def _refresh_preset_list(self):
        try:
            presets = self.config_manager.get_watermark_presets()
            names = sorted(presets.keys())
            self.preset_combobox['values'] = names
            # keep current selection if present
            if hasattr(self, 'preset_var') and self.preset_var.get() not in names:
                self.preset_var.set('')
        except Exception:
            pass

    def _on_preset_selected(self):
        name = self.preset_var.get()
        if not name:
            return
        # do not apply immediately — user can click 应用, but apply on selection as convenience
        self._on_preset_apply()

    def _on_preset_apply(self):
        name = self.preset_var.get()
        if not name:
            return
        try:
            preset_cfg = self.config_manager.load_watermark_preset(name)
            if preset_cfg:
                self.set_config(preset_cfg)
                if self.change_callback:
                    self.change_callback()
        except Exception as e:
            messagebox.showerror("应用模板失败", str(e))

    def _on_preset_save(self):
        # ask for name
        try:
            name = tk.simpledialog.askstring("模板名称", "请输入模板名称:", parent=self.parent)
            if not name:
                return
            cfg = self.get_config()
            # confirm overwrite
            if name in self.config_manager.get_watermark_presets():
                res = messagebox.askyesno("覆盖确认", f"模板 '{name}' 已存在，是否覆盖？")
                if not res:
                    return
            self.config_manager.save_watermark_preset(name, cfg)
            self._refresh_preset_list()
            messagebox.showinfo("保存成功", f"已保存模板: {name}")
        except Exception as e:
            messagebox.showerror("保存失败", str(e))

    def _on_preset_delete(self):
        name = self.preset_var.get()
        if not name:
            messagebox.showinfo("提示", "请先在下拉框选择要删除的模板")
            return
        res = messagebox.askyesno("删除确认", f"确定要删除模板 '{name}' 吗？")
        if not res:
            return
        try:
            ok = self.config_manager.delete_watermark_preset(name)
            if ok:
                self._refresh_preset_list()
                messagebox.showinfo("删除成功", f"已删除模板: {name}")
                self.preset_var.set('')
            else:
                messagebox.showerror("删除失败", "删除模板失败")
        except Exception as e:
            messagebox.showerror("删除失败", str(e))

    def _open_manage_dialog(self):
        try:
            from gui.dialogs import TemplateManagerDialog
            dlg = TemplateManagerDialog(self.parent.winfo_toplevel(), self.config_manager, self.get_config, lambda p: self.set_config(WatermarkConfig(**p)))
            dlg.show()
            # after dialog closed, refresh list
            self._refresh_preset_list()
        except Exception as e:
            messagebox.showerror("错误", f"无法打开模板管理: {e}")