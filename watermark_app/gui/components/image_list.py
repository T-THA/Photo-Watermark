#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片列表组件 - 显示和管理导入的图片列表
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Callable, Optional
from PIL import Image, ImageTk
import threading
import os
import io
from core.file_handler import ImageInfo


class ImageListWidget:
    """图片列表组件"""
    
    def __init__(self, parent: tk.Widget, selection_callback: Callable[[int], None]):
        self.parent = parent
        self.selection_callback = selection_callback
        self.image_items: List[ImageInfo] = []
        self.selected_indices: List[int] = []
        self.thumbnail_cache = {}  # PhotoImage缓存
        self.thumbnail_size = (80, 80)  # 显示用缩略图尺寸
        # 删除滚动区域，直接创建内容
        self._create_widgets(parent)
    
    def _create_widgets(self, parent):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 工具栏第一排：全选、反选
        toolbar = ttk.Frame(self.main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(toolbar, text="全选", command=self.select_all, width=8).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(toolbar, text="反选", command=self.invert_selection, width=8).pack(side=tk.LEFT, padx=(0, 2))
        
        # 工具栏第二排：删除、清空
        toolbar2 = ttk.Frame(self.main_frame)
        toolbar2.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(toolbar2, text="删除", command=self.remove_selected, width=8).pack(side=tk.LEFT)
        ttk.Button(toolbar2, text="清空", command=self.clear, width=8).pack(side=tk.LEFT, padx=(2, 0))
        
        # 视图切换按钮单独一行
        view_frame = ttk.Frame(self.main_frame)
        view_frame.pack(fill=tk.X, pady=(0, 5))
        self.view_mode = tk.StringVar(value="list")
        ttk.Radiobutton(view_frame, text="列表", variable=self.view_mode, value="list",
                       command=self._on_view_mode_changed).pack(side=tk.LEFT)
        ttk.Radiobutton(view_frame, text="缩略图", variable=self.view_mode, value="thumbnail",
                       command=self._on_view_mode_changed).pack(side=tk.LEFT, padx=(5, 0))
        
        # 图片计数标签
        self.count_label = ttk.Label(toolbar, text="共 0 张图片")
        self.count_label.pack(side=tk.RIGHT, padx=(0, 10))
        
        # 创建容器框架，用于切换不同视图
        self.container_frame = ttk.Frame(self.main_frame)
        self.container_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建列表视图
        self._create_list_view()
        
        # 创建缩略图视图
        self._create_thumbnail_view()
        
        # 初始显示列表视图
        self._show_list_view()
    
    def _create_list_view(self):
        """创建列表视图"""
        self.list_frame = ttk.Frame(self.container_frame)
        
        # 创建Treeview
        columns = ('name', 'size', 'dimensions', 'format')
        self.tree = ttk.Treeview(self.list_frame, columns=columns, show='tree headings', height=10)
        
        # 设置列标题
        self.tree.heading('#0', text='图片', anchor=tk.W)
        self.tree.heading('name', text='文件名', anchor=tk.W)
        self.tree.heading('size', text='大小', anchor=tk.CENTER)
        self.tree.heading('dimensions', text='尺寸', anchor=tk.CENTER)
        self.tree.heading('format', text='格式', anchor=tk.CENTER)
        
        # 设置列宽
        self.tree.column('#0', width=40, minwidth=40)
        self.tree.column('name', width=150, minwidth=100)
        self.tree.column('size', width=70, minwidth=50)
        self.tree.column('dimensions', width=80, minwidth=60)
        self.tree.column('format', width=50, minwidth=40)
        
        # 滚动条
        list_scrollbar = ttk.Scrollbar(self.list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(self.list_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=list_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 布局
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定事件
        self.tree.bind('<<TreeviewSelect>>', self._on_list_selection_changed)
        self.tree.bind('<Double-1>', self._on_double_click)
        self.tree.bind('<Button-3>', self._on_right_click)  # 右键菜单
    
    def _create_thumbnail_view(self):
        """创建缩略图视图"""
        self.thumbnail_frame = ttk.Frame(self.container_frame)
        
        # 创建可滚动的Canvas
        self.thumb_canvas = tk.Canvas(self.thumbnail_frame, bg='#f0f0f0')
        thumb_scrollbar = ttk.Scrollbar(self.thumbnail_frame, orient=tk.VERTICAL, command=self.thumb_canvas.yview)
        self.thumb_canvas.configure(yscrollcommand=thumb_scrollbar.set)
        
        # 创建内部框架
        self.thumb_inner_frame = ttk.Frame(self.thumb_canvas)
        self.thumb_canvas.create_window((0, 0), window=self.thumb_inner_frame, anchor="nw")
        
        # 布局
        self.thumb_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        thumb_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定事件
        self.thumb_inner_frame.bind('<Configure>', self._on_thumb_frame_configure)
        self.thumb_canvas.bind('<Configure>', self._on_thumb_canvas_configure)
        self.thumb_canvas.bind('<MouseWheel>', self._on_thumb_mousewheel)
        
        # 存储缩略图widget引用
        self.thumbnail_widgets = []
    
    def _on_view_mode_changed(self):
        """视图模式改变事件"""
        if self.view_mode.get() == "list":
            self._show_list_view()
        else:
            self._show_thumbnail_view()
    
    def _show_list_view(self):
        """显示列表视图"""
        self.thumbnail_frame.pack_forget()
        self.list_frame.pack(fill=tk.BOTH, expand=True)
    
    def _show_thumbnail_view(self):
        """显示缩略图视图"""
        self.list_frame.pack_forget()
        self.thumbnail_frame.pack(fill=tk.BOTH, expand=True)
        self._update_thumbnail_view()
    
    def _create_thumbnail_from_bytes(self, thumbnail_bytes: bytes) -> Optional[ImageTk.PhotoImage]:
        """从字节数据创建PhotoImage缩略图"""
        try:
            if thumbnail_bytes:
                # 从字节数据创建PIL图像
                thumbnail_image = Image.open(io.BytesIO(thumbnail_bytes))
                # 调整到显示尺寸
                thumbnail_image.thumbnail(self.thumbnail_size, Image.Resampling.LANCZOS)
                # 创建PhotoImage
                return ImageTk.PhotoImage(thumbnail_image)
        except Exception as e:
            print(f"创建缩略图失败: {e}")
        return None
    
    def _update_thumbnail_view(self):
        """更新缩略图视图"""
        # 清空现有缩略图
        for widget in self.thumb_inner_frame.winfo_children():
            widget.destroy()
        self.thumbnail_widgets.clear()
        
        # 创建缩略图网格
        cols = max(1, (self.thumb_canvas.winfo_width() - 20) // 120)  # 动态计算列数
        if cols <= 0:
            cols = 3  # 默认3列
            
        for i, image_info in enumerate(self.image_items):
            row = i // cols
            col = i % cols
            
            # 创建缩略图框架
            thumb_frame = tk.Frame(self.thumb_inner_frame, relief=tk.RAISED, borderwidth=1, 
                                 bg='white', cursor='hand2')
            thumb_frame.grid(row=row, column=col, padx=3, pady=3, sticky="nsew")
            
            # 设置选中状态样式
            if i in self.selected_indices:
                thumb_frame.config(relief=tk.SOLID, borderwidth=2, bg='lightblue')
            
            # 创建缩略图UI
            self._create_thumbnail_ui(image_info, thumb_frame, i)
            
            # 存储widget引用
            self.thumbnail_widgets.append(thumb_frame)
        
        # 配置grid权重
        for i in range(cols):
            self.thumb_inner_frame.grid_columnconfigure(i, weight=1)
        
        # 更新滚动区域
        self.thumb_inner_frame.update_idletasks()
        self.thumb_canvas.configure(scrollregion=self.thumb_canvas.bbox("all"))
    
    def _create_thumbnail_ui(self, image_info: ImageInfo, thumb_frame: tk.Frame, index: int):
        """创建缩略图UI"""
        try:
            # 使用FileHandler生成的缩略图数据
            photo_image = None
            if image_info.thumbnail:
                photo_image = self._create_thumbnail_from_bytes(image_info.thumbnail)
            
            if photo_image:
                # 显示缩略图
                img_label = tk.Label(thumb_frame, image=photo_image, bg=thumb_frame['bg'])
                img_label.image = photo_image  # 保持引用
                img_label.pack(pady=2)
            else:
                # 显示默认图标
                icon_label = tk.Label(thumb_frame, text="📷", font=("Arial", 20), 
                                    bg=thumb_frame['bg'])
                icon_label.pack(pady=5)
            
            # 文件名标签
            filename = image_info.filename
            display_name = filename[:12] + "..." if len(filename) > 12 else filename
            name_label = tk.Label(thumb_frame, text=display_name,
                                font=("Arial", 8), bg=thumb_frame['bg'], wraplength=100)
            name_label.pack(pady=(0, 2))
            
            # 尺寸和大小信息
            info_text = f"{image_info.dimensions[0]}×{image_info.dimensions[1]}\n{self._format_file_size(image_info.size)}"
            info_label = tk.Label(thumb_frame, text=info_text,
                                font=("Arial", 7), fg='gray', bg=thumb_frame['bg'])
            info_label.pack()
            
            # 绑定点击事件到所有子组件
            def bind_click_events(widget):
                widget.bind('<Button-1>', lambda e, idx=index: self._on_thumbnail_click(idx, e))
                widget.bind('<Control-Button-1>', lambda e, idx=index: self._on_thumbnail_ctrl_click(idx, e))
                widget.bind('<Shift-Button-1>', lambda e, idx=index: self._on_thumbnail_shift_click(idx, e))
                for child in widget.winfo_children():
                    bind_click_events(child)
            
            bind_click_events(thumb_frame)
            
        except Exception as e:
            print(f"创建缩略图UI失败: {e}")
            self._show_error_thumbnail(thumb_frame, image_info, index)
    
    def _show_error_thumbnail(self, thumb_frame: tk.Frame, image_info: ImageInfo, index: int):
        """显示错误缩略图"""
        try:
            # 错误图标
            icon_label = tk.Label(thumb_frame, text="❌", font=("Arial", 16), 
                                bg=thumb_frame['bg'])
            icon_label.pack(pady=5)
            
            # 文件名
            name_label = tk.Label(thumb_frame, text=image_info.filename[:10] + "...",
                                font=("Arial", 8), bg=thumb_frame['bg'])
            name_label.pack()
            
            # 错误提示
            error_label = tk.Label(thumb_frame, text="加载失败",
                                 font=("Arial", 7), fg='red', bg=thumb_frame['bg'])
            error_label.pack()
            
        except Exception as e:
            print(f"显示错误缩略图失败: {e}")
    
    def _on_thumbnail_click(self, index: int, event=None):
        """缩略图点击事件"""
        self.selected_indices = [index]
        self._update_thumbnail_selection()
        if self.selection_callback:
            self.selection_callback(index)
    
    def _on_thumbnail_ctrl_click(self, index: int, event=None):
        """缩略图Ctrl+点击事件（多选）"""
        if index in self.selected_indices:
            self.selected_indices.remove(index)
        else:
            self.selected_indices.append(index)
        self._update_thumbnail_selection()
    
    def _on_thumbnail_shift_click(self, index: int, event=None):
        """缩略图Shift+点击事件（范围选择）"""
        if self.selected_indices:
            start = min(self.selected_indices[-1], index)
            end = max(self.selected_indices[-1], index)
            self.selected_indices = list(range(start, end + 1))
        else:
            self.selected_indices = [index]
        self._update_thumbnail_selection()
    
    def _update_thumbnail_selection(self):
        """更新缩略图选中状态"""
        for i, widget in enumerate(self.thumbnail_widgets):
            if i in self.selected_indices:
                widget.config(relief=tk.SOLID, borderwidth=2, bg='lightblue')
                # 更新所有子组件的背景色
                self._update_widget_bg(widget, 'lightblue')
            else:
                widget.config(relief=tk.RAISED, borderwidth=1, bg='white')
                self._update_widget_bg(widget, 'white')
    
    def _update_widget_bg(self, widget, bg_color):
        """递归更新组件背景色"""
        try:
            if hasattr(widget, 'config'):
                widget.config(bg=bg_color)
            for child in widget.winfo_children():
                self._update_widget_bg(child, bg_color)
        except:
            pass
    
    def add_images(self, images: List[ImageInfo]):
        """添加图片到列表"""
        for image in images:
            self.image_items.append(image)
        
            # 用 image.file_size 而不是 image.size
            size_str = self._format_file_size(image.file_size)
            dimensions_str = f"{image.size[0]}×{image.size[1]}"
            
            item_id = self.tree.insert('', tk.END, 
                                    text=f"#{len(self.image_items)}", 
                                    values=(image.filename, size_str, dimensions_str, image.format))
        
        # 如果当前是缩略图视图，更新显示
        if self.view_mode.get() == "thumbnail":
            self._update_thumbnail_view()
        
        self._update_count_label()
    
    def remove_selected(self):
        """移除选中的图片"""
        if not self.selected_indices and self.view_mode.get() == "list":
            # 获取列表视图的选择
            selected_items = self.tree.selection()
            if not selected_items:
                return
            self.selected_indices = [self.tree.index(item) for item in selected_items]
        
        if not self.selected_indices:
            return
        
        # 按倒序删除
        for index in sorted(self.selected_indices, reverse=True):
            if 0 <= index < len(self.image_items):
                # 从缓存中删除
                image_path = self.image_items[index].path
                if image_path in self.thumbnail_cache:
                    del self.thumbnail_cache[image_path]
                
                del self.image_items[index]
                
                # 删除列表视图项目
                if len(self.tree.get_children()) > index:
                    self.tree.delete(self.tree.get_children()[index])
        
        # 清空选择
        self.selected_indices.clear()
        
        # 重新编号
        self._renumber_items()
        self._update_count_label()
        
        # 刷新视图
        if self.view_mode.get() == "thumbnail":
            self._update_thumbnail_view()
    
    def clear(self):
        """清空列表"""
        self.image_items.clear()
        self.selected_indices.clear()
        self.thumbnail_cache.clear()  # 清空缓存
        
        # 清空列表视图
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 清空缩略图视图
        for widget in self.thumb_inner_frame.winfo_children():
            widget.destroy()
        self.thumbnail_widgets.clear()
        
        self._update_count_label()
    
    def select_all(self):
        """全选"""
        if self.view_mode.get() == "list":
            all_items = self.tree.get_children()
            self.tree.selection_set(all_items)
        else:
            self.selected_indices = list(range(len(self.image_items)))
            self._update_thumbnail_selection()
    
    def invert_selection(self):
        """反选"""
        if self.view_mode.get() == "list":
            all_items = self.tree.get_children()
            selected_items = self.tree.selection()
            
            items_to_select = []
            for item in all_items:
                if item not in selected_items:
                    items_to_select.append(item)
            
            self.tree.selection_set(items_to_select)
        else:
            all_indices = set(range(len(self.image_items)))
            selected_set = set(self.selected_indices)
            self.selected_indices = list(all_indices - selected_set)
            self._update_thumbnail_selection()
    
    def select_item(self, index: int):
        """选择指定索引的项目"""
        if 0 <= index < len(self.image_items):
            if self.view_mode.get() == "list":
                items = self.tree.get_children()
                if index < len(items):
                    self.tree.selection_set(items[index])
                    self.tree.focus(items[index])
                    self.tree.see(items[index])
            else:
                self.selected_indices = [index]
                self._update_thumbnail_selection()
    
    def _on_right_click(self, event):
        """右键菜单事件"""
        # 可以在这里添加右键菜单功能
        pass
    
    def _on_thumb_frame_configure(self, event):
        """缩略图内部框架配置事件"""
        self.thumb_canvas.configure(scrollregion=self.thumb_canvas.bbox("all"))
    
    def _on_thumb_canvas_configure(self, event):
        """缩略图Canvas配置事件"""
        # 调整内部框架宽度
        canvas_width = event.width
        if self.thumb_canvas.find_all():
            self.thumb_canvas.itemconfig(self.thumb_canvas.find_all()[0], width=canvas_width)
    
    def _on_thumb_mousewheel(self, event):
        """缩略图区域鼠标滚轮事件"""
        self.thumb_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def get_selected_indices(self) -> List[int]:
        """获取选中项目的索引"""
        if self.view_mode.get() == "list":
            selected_items = self.tree.selection()
            return sorted([self.tree.index(item) for item in selected_items])
        else:
            return sorted(self.selected_indices)
    
    def get_image_info(self, index: int) -> Optional[ImageInfo]:
        """获取指定索引的图片信息"""
        if 0 <= index < len(self.image_items):
            return self.image_items[index]
        return None
    
    def _on_list_selection_changed(self, event):
        """列表选择改变事件"""
        selected_items = self.tree.selection()
        if selected_items:
            first_selected = selected_items[0]
            index = self.tree.index(first_selected)
            
            self.selected_indices = self.get_selected_indices()
            
            if self.selection_callback:
                self.selection_callback(index)
    
    def _on_double_click(self, event):
        """双击事件"""
        pass
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes}B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f}KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f}MB"
    
    def _renumber_items(self):
        """重新编号项目"""
        for i, item in enumerate(self.tree.get_children()):
            self.tree.item(item, text=f"#{i + 1}")
    
    def _update_count_label(self):
        """更新计数标签"""
        count = len(self.image_items)
        self.count_label.config(text=f"共 {count} 张图片")