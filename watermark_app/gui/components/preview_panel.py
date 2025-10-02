#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览面板组件 - 显示图片预览和水印效果
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from typing import Optional


class PreviewPanel:
    """预览面板组件"""
    
    def __init__(self, parent: tk.Widget):
        self.parent = parent
        self.current_image: Optional[Image.Image] = None
        self.display_image: Optional[ImageTk.PhotoImage] = None
        self.zoom_factor = 1.0
        self.max_size = (600, 400)  # 预览区域最大尺寸
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建控制栏
        control_frame = ttk.Frame(self.main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 缩放控制
        ttk.Label(control_frame, text="缩放:").pack(side=tk.LEFT)
        
        self.zoom_var = tk.StringVar(value="适应窗口")
        zoom_combo = ttk.Combobox(control_frame, textvariable=self.zoom_var, 
                                 values=["25%", "50%", "75%", "100%", "125%", "150%", "200%", "适应窗口"],
                                 state="readonly", width=10)
        zoom_combo.pack(side=tk.LEFT, padx=(5, 10))
        zoom_combo.bind('<<ComboboxSelected>>', self._on_zoom_changed)
        
        # 图片信息标签
        self.info_label = ttk.Label(control_frame, text="")
        self.info_label.pack(side=tk.RIGHT)
        
        # 创建滚动预览区域
        canvas_frame = ttk.Frame(self.main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Canvas和滚动条
        self.canvas = tk.Canvas(canvas_frame, bg='#f0f0f0', highlightthickness=0)
        
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 布局
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定事件
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<B1-Motion>', self._on_canvas_drag)
        self.canvas.bind('<MouseWheel>', self._on_mouse_wheel)
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        
        # 显示默认状态
        self._show_empty_state()
    
    def show_image(self, image_path: str):
        """显示图片"""
        try:
            # 加载图片
            self.current_image = Image.open(image_path)
            
            # 更新信息标签
            width, height = self.current_image.size
            self.info_label.config(text=f"{width} x {height}")
            
            # 刷新显示
            self._update_display()
            
        except Exception as e:
            print(f"加载图片失败: {e}")
            self.show_placeholder("加载失败")
    
    def show_processed_image(self, image: Image.Image, filename: str = ""):
        """显示处理后的图片"""
        self.current_image = image.copy()
        
        # 更新信息标签
        width, height = image.size
        info_text = f"{width} x {height}"
        if filename:
            info_text = f"{filename} - {info_text}"
        self.info_label.config(text=info_text)
        
        # 刷新显示
        self._update_display()
    
    def show_placeholder(self, text: str):
        """显示占位符文本"""
        self.current_image = None
        self.canvas.delete("all")
        
        # 在canvas中心显示文本
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width > 1 and canvas_height > 1:
            self.canvas.create_text(
                canvas_width // 2, canvas_height // 2,
                text=text, font=("Arial", 14), fill="#666666"
            )
        
        self.info_label.config(text="")
    
    def clear(self):
        """清空预览"""
        self.current_image = None
        self.canvas.delete("all")
        self.info_label.config(text="")
        self._show_empty_state()
    
    def fit_to_window(self):
        """适应窗口大小"""
        self.zoom_var.set("适应窗口")
        self._update_display()
    
    def actual_size(self):
        """实际尺寸显示"""
        self.zoom_var.set("100%")
        self._update_display()
    
    def _show_empty_state(self):
        """显示空状态"""
        self.show_placeholder("请选择图片进行预览")
    
    def _update_display(self):
        """更新显示"""
        if not self.current_image:
            return
        
        # 清除之前的显示
        self.canvas.delete("all")
        
        # 计算显示尺寸
        display_size = self._calculate_display_size()
        
        if display_size[0] <= 0 or display_size[1] <= 0:
            return
        
        # 缩放图片
        display_image = self.current_image.resize(display_size, Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        self.display_image = ImageTk.PhotoImage(display_image)
        
        # 在canvas上显示
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # 计算居中位置
        x = max(0, (canvas_width - display_size[0]) // 2)
        y = max(0, (canvas_height - display_size[1]) // 2)
        
        self.canvas.create_image(x, y, anchor=tk.NW, image=self.display_image)
        
        # 更新滚动区域
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def _calculate_display_size(self):
        """计算显示尺寸"""
        if not self.current_image:
            return (0, 0)
        
        original_width, original_height = self.current_image.size
        canvas_width = max(self.canvas.winfo_width(), 100)
        canvas_height = max(self.canvas.winfo_height(), 100)
        
        zoom_text = self.zoom_var.get()
        
        if zoom_text == "适应窗口":
            # 计算适合窗口的缩放比例
            scale_x = (canvas_width - 20) / original_width
            scale_y = (canvas_height - 20) / original_height
            scale = min(scale_x, scale_y, 1.0)  # 不超过原尺寸
            
            display_width = int(original_width * scale)
            display_height = int(original_height * scale)
        else:
            # 按百分比缩放
            if zoom_text.endswith('%'):
                try:
                    zoom_percent = int(zoom_text[:-1])
                    scale = zoom_percent / 100.0
                except ValueError:
                    scale = 1.0
            else:
                scale = 1.0
            
            display_width = int(original_width * scale)
            display_height = int(original_height * scale)
        
        return (display_width, display_height)
    
    def _on_zoom_changed(self, event=None):
        """缩放改变事件"""
        self._update_display()
    
    def _on_canvas_click(self, event):
        """Canvas点击事件"""
        self.canvas.focus_set()
        self._last_x = event.x
        self._last_y = event.y
    
    def _on_canvas_drag(self, event):
        """Canvas拖拽事件"""
        if hasattr(self, '_last_x') and hasattr(self, '_last_y'):
            dx = event.x - self._last_x
            dy = event.y - self._last_y
            
            self.canvas.scan_dragto(event.x, event.y, gain=1)
            
            self._last_x = event.x
            self._last_y = event.y
    
    def _on_mouse_wheel(self, event):
        """鼠标滚轮事件"""
        # 实现缩放功能
        if event.delta > 0:
            self._zoom_in()
        else:
            self._zoom_out()
    
    def _on_canvas_configure(self, event):
        """Canvas配置改变事件"""
        # 当canvas大小改变时，如果是适应窗口模式，重新计算显示
        if self.zoom_var.get() == "适应窗口":
            self.parent.after_idle(self._update_display)
    
    def _zoom_in(self):
        """放大"""
        current_zoom = self.zoom_var.get()
        zoom_levels = ["25%", "50%", "75%", "100%", "125%", "150%", "200%"]
        
        if current_zoom in zoom_levels:
            current_index = zoom_levels.index(current_zoom)
            if current_index < len(zoom_levels) - 1:
                self.zoom_var.set(zoom_levels[current_index + 1])
                self._update_display()
    
    def _zoom_out(self):
        """缩小"""
        current_zoom = self.zoom_var.get()
        zoom_levels = ["25%", "50%", "75%", "100%", "125%", "150%", "200%"]
        
        if current_zoom in zoom_levels:
            current_index = zoom_levels.index(current_zoom)
            if current_index > 0:
                self.zoom_var.set(zoom_levels[current_index - 1])
                self._update_display()