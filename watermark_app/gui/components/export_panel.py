#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导出设置面板组件 - 配置图片导出参数
"""

import tkinter as tk
from tkinter import ttk, filedialog
import os
from typing import Optional
from core.file_handler import ExportSettings


class ExportPanel:
    """导出设置面板组件"""
    
    def __init__(self, parent: tk.Widget):
        self.parent = parent
        self.settings = ExportSettings(output_dir="")
        
        # 新增滚动区域
        self.canvas = tk.Canvas(parent)
        self.scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.content_frame = ttk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        self.content_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        self._create_widgets(self.content_frame)
    
    def _create_widgets(self, parent):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 输出目录设置
        dir_frame = ttk.LabelFrame(self.main_frame, text="输出目录", padding=5)
        dir_frame.pack(fill=tk.X, pady=(0, 10))
        
        dir_inner_frame = ttk.Frame(dir_frame)
        dir_inner_frame.pack(fill=tk.X)
        
        self.output_dir_var = tk.StringVar()
        dir_entry = ttk.Entry(dir_inner_frame, textvariable=self.output_dir_var, state="readonly")
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(dir_inner_frame, text="浏览...", command=self._browse_output_dir, width=8).pack(side=tk.RIGHT)
        
        # 格式设置
        format_frame = ttk.LabelFrame(self.main_frame, text="输出格式", padding=5)
        format_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.format_var = tk.StringVar(value=self.settings.format)
        format_combo = ttk.Combobox(format_frame, textvariable=self.format_var,
                                   values=["JPEG", "PNG"], state="readonly", width=15)
        format_combo.pack(anchor=tk.W)
        format_combo.bind('<<ComboboxSelected>>', self._on_format_changed)
        
        # JPEG质量设置
        self.quality_frame = ttk.LabelFrame(self.main_frame, text="JPEG质量", padding=5)
        self.quality_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.quality_var = tk.IntVar(value=self.settings.quality)
        
        quality_scale = ttk.Scale(self.quality_frame, from_=1, to=100, variable=self.quality_var,
                                 orient=tk.HORIZONTAL)
        quality_scale.pack(fill=tk.X, pady=(0, 5))
        
        quality_bottom_frame = ttk.Frame(self.quality_frame)
        quality_bottom_frame.pack(fill=tk.X)
        
        ttk.Label(quality_bottom_frame, text="质量:").pack(side=tk.LEFT)
        quality_spinbox = ttk.Spinbox(quality_bottom_frame, from_=1, to=100, 
                                     textvariable=self.quality_var, width=8)
        quality_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(quality_bottom_frame, text="(1-100)").pack(side=tk.LEFT)
        
        # 文件命名设置
        naming_frame = ttk.LabelFrame(self.main_frame, text="文件命名", padding=5)
        naming_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.naming_rule_var = tk.StringVar(value=self.settings.naming_rule)
        
        # 命名规则选项
        rules = [
            ("保持原名", "keep"),
            ("添加前缀", "prefix"),
            ("添加后缀", "suffix"),
            ("使用模板", "template")
        ]
        
        for text, value in rules:
            ttk.Radiobutton(naming_frame, text=text, variable=self.naming_rule_var,
                           value=value, command=self._on_naming_rule_changed).pack(anchor=tk.W)
        
        # 前缀设置
        self.prefix_frame = ttk.Frame(naming_frame)
        self.prefix_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(self.prefix_frame, text="前缀:").pack(side=tk.LEFT)
        self.prefix_var = tk.StringVar(value=self.settings.prefix)
        ttk.Entry(self.prefix_frame, textvariable=self.prefix_var, width=15).pack(side=tk.LEFT, padx=(5, 0))
        
        # 后缀设置
        self.suffix_frame = ttk.Frame(naming_frame)
        self.suffix_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(self.suffix_frame, text="后缀:").pack(side=tk.LEFT)
        self.suffix_var = tk.StringVar(value=self.settings.suffix)
        ttk.Entry(self.suffix_frame, textvariable=self.suffix_var, width=15).pack(side=tk.LEFT, padx=(5, 0))
        
        # 模板设置
        self.template_frame = ttk.Frame(naming_frame)
        self.template_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(self.template_frame, text="模板:").pack(side=tk.LEFT)
        self.template_var = tk.StringVar(value=self.settings.template)
        ttk.Entry(self.template_frame, textvariable=self.template_var, width=20).pack(side=tk.LEFT, padx=(5, 0))
        
        # 模板说明
        template_help = ttk.Label(naming_frame, 
                                 text="模板变量: {filename} {date} {time} {datetime}",
                                 font=("Arial", 8), foreground="gray")
        template_help.pack(anchor=tk.W, pady=(2, 0))
        
        # 尺寸调整设置
        resize_frame = ttk.LabelFrame(self.main_frame, text="尺寸调整", padding=5)
        resize_frame.pack(fill=tk.X)
        
        self.resize_enabled_var = tk.BooleanVar(value=self.settings.resize_enabled)
        ttk.Checkbutton(resize_frame, text="启用尺寸调整", variable=self.resize_enabled_var,
                       command=self._on_resize_enabled_changed).pack(anchor=tk.W)
        
        # 调整模式
        self.resize_options_frame = ttk.Frame(resize_frame)
        self.resize_options_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.resize_mode_var = tk.StringVar(value=self.settings.resize_mode)
        
        modes = [
            ("保持原尺寸", "keep"),
            ("按宽度调整", "width"),
            ("按高度调整", "height"),
            ("按百分比调整", "percent"),
            ("自定义尺寸", "custom")
        ]
        
        for text, value in modes:
            ttk.Radiobutton(self.resize_options_frame, text=text, variable=self.resize_mode_var,
                           value=value, command=self._on_resize_mode_changed).pack(anchor=tk.W)
        
        # 尺寸参数
        self.size_params_frame = ttk.Frame(self.resize_options_frame)
        self.size_params_frame.pack(fill=tk.X, pady=(5, 0))
        
        # 宽度
        width_frame = ttk.Frame(self.size_params_frame)
        width_frame.pack(fill=tk.X)
        
        ttk.Label(width_frame, text="宽度:").pack(side=tk.LEFT)
        self.target_width_var = tk.IntVar(value=self.settings.target_width)
        ttk.Spinbox(width_frame, from_=1, to=9999, textvariable=self.target_width_var, 
                   width=8).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(width_frame, text="像素").pack(side=tk.LEFT)
        
        # 高度
        height_frame = ttk.Frame(self.size_params_frame)
        height_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(height_frame, text="高度:").pack(side=tk.LEFT)
        self.target_height_var = tk.IntVar(value=self.settings.target_height)
        ttk.Spinbox(height_frame, from_=1, to=9999, textvariable=self.target_height_var, 
                   width=8).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(height_frame, text="像素").pack(side=tk.LEFT)
        
        # 百分比
        percent_frame = ttk.Frame(self.size_params_frame)
        percent_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(percent_frame, text="百分比:").pack(side=tk.LEFT)
        self.resize_percent_var = tk.DoubleVar(value=self.settings.resize_percent)
        ttk.Spinbox(percent_frame, from_=10, to=200, textvariable=self.resize_percent_var, 
                   width=8, increment=5).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(percent_frame, text="%").pack(side=tk.LEFT)
        
        # 保持宽高比
        self.keep_aspect_var = tk.BooleanVar(value=self.settings.keep_aspect_ratio)
        ttk.Checkbutton(self.resize_options_frame, text="保持宽高比", 
                       variable=self.keep_aspect_var).pack(anchor=tk.W, pady=(5, 0))
        
        # 初始化界面状态
        self._update_interface_state()
    
    def get_output_directory(self) -> str:
        """获取输出目录"""
        return self.output_dir_var.get()
    
    def set_output_directory(self, directory: str):
        """设置输出目录"""
        self.output_dir_var.set(directory)
    
    def get_export_settings(self) -> ExportSettings:
        """获取导出设置"""
        return ExportSettings(
            output_dir=self.output_dir_var.get(),
            format=self.format_var.get(),
            quality=self.quality_var.get(),
            naming_rule=self.naming_rule_var.get(),
            prefix=self.prefix_var.get(),
            suffix=self.suffix_var.get(),
            template=self.template_var.get(),
            resize_enabled=self.resize_enabled_var.get(),
            resize_mode=self.resize_mode_var.get(),
            target_width=self.target_width_var.get(),
            target_height=self.target_height_var.get(),
            resize_percent=self.resize_percent_var.get(),
            keep_aspect_ratio=self.keep_aspect_var.get()
        )
    
    def _browse_output_dir(self):
        """浏览输出目录"""
        current_dir = self.output_dir_var.get()
        if not current_dir:
            current_dir = os.path.expanduser("~/Desktop")
        
        directory = filedialog.askdirectory(
            title="选择输出目录",
            initialdir=current_dir
        )
        
        if directory:
            self.output_dir_var.set(directory)
    
    def _on_format_changed(self, event=None):
        """格式改变事件"""
        format_type = self.format_var.get()
        # 控制JPEG质量设置的显示
        if format_type == "JPEG":
            # 保证插入到输出格式设置下方
            children = self.main_frame.winfo_children()
            idx = None
            for i, child in enumerate(children):
                if hasattr(child, 'cget') and child.cget('text') == "输出格式":
                    idx = i
                    break
            if self.quality_frame.winfo_manager():
                self.quality_frame.pack_forget()
            # 目标组件必须已 pack 才能用 before，否则用普通 pack
            target = children[idx+1] if idx is not None and len(children) > idx+1 and children[idx+1].winfo_manager() else None
            if target:
                self.quality_frame.pack(fill=tk.X, pady=(0, 10), before=target)
            else:
                self.quality_frame.pack(fill=tk.X, pady=(0, 10))
        else:
            self.quality_frame.pack_forget()
    
    def _on_naming_rule_changed(self):
        """命名规则改变事件"""
        self._update_naming_interface()
    
    def _on_resize_enabled_changed(self):
        """尺寸调整启用状态改变事件"""
        self._update_resize_interface()
    
    def _on_resize_mode_changed(self):
        """尺寸调整模式改变事件"""
        self._update_resize_interface()
    
    def _update_interface_state(self):
        """更新界面状态"""
        self._on_format_changed()
        self._update_naming_interface()
        self._update_resize_interface()
    
    def _update_naming_interface(self):
        """更新命名规则界面"""
        rule = self.naming_rule_var.get()
        
        # 隐藏所有选项
        self.prefix_frame.pack_forget()
        self.suffix_frame.pack_forget()
        self.template_frame.pack_forget()
        
        # 显示对应选项
        if rule == "prefix":
            self.prefix_frame.pack(fill=tk.X, pady=(5, 0))
        elif rule == "suffix":
            self.suffix_frame.pack(fill=tk.X, pady=(5, 0))
        elif rule == "template":
            self.template_frame.pack(fill=tk.X, pady=(5, 0))
    
    def _update_resize_interface(self):
        """更新尺寸调整界面"""
        enabled = self.resize_enabled_var.get()
        mode = self.resize_mode_var.get()
        
        # 控制选项框的状态
        if enabled:
            self.resize_options_frame.pack(fill=tk.X, pady=(5, 0))
            
            # 控制具体参数的显示
            for child in self.size_params_frame.winfo_children():
                child.pack_forget()
            
            if mode == "width":
                self.size_params_frame.winfo_children()[0].pack(fill=tk.X)  # 宽度框
            elif mode == "height":
                self.size_params_frame.winfo_children()[1].pack(fill=tk.X, pady=(5, 0))  # 高度框
            elif mode == "percent":
                self.size_params_frame.winfo_children()[2].pack(fill=tk.X, pady=(5, 0))  # 百分比框
            elif mode == "custom":
                self.size_params_frame.winfo_children()[0].pack(fill=tk.X)  # 宽度框
                self.size_params_frame.winfo_children()[1].pack(fill=tk.X, pady=(5, 0))  # 高度框
        else:
            self.resize_options_frame.pack_forget()