#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片列表组件 - 显示和管理导入的图片列表
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Callable, Optional
from core.file_handler import ImageInfo


class ImageListWidget:
    """图片列表组件"""
    
    def __init__(self, parent: tk.Widget, selection_callback: Callable[[int], None]):
        self.parent = parent
        self.selection_callback = selection_callback
        self.image_items: List[ImageInfo] = []
        self.selected_indices: List[int] = []
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建工具栏
        toolbar = ttk.Frame(self.main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(toolbar, text="全选", command=self.select_all, width=8).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(toolbar, text="反选", command=self.invert_selection, width=8).pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(toolbar, text="删除", command=self.remove_selected, width=8).pack(side=tk.LEFT)
        
        # 图片计数标签
        self.count_label = ttk.Label(toolbar, text="共 0 张图片")
        self.count_label.pack(side=tk.RIGHT)
        
        # 创建列表框架
        list_frame = ttk.Frame(self.main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Treeview
        columns = ('name', 'size', 'dimensions')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='tree headings', height=10)
        
        # 设置列标题
        self.tree.heading('#0', text='图片', anchor=tk.W)
        self.tree.heading('name', text='文件名', anchor=tk.W)
        self.tree.heading('size', text='大小', anchor=tk.CENTER)
        self.tree.heading('dimensions', text='尺寸', anchor=tk.CENTER)
        
        # 设置列宽
        self.tree.column('#0', width=50, minwidth=50)
        self.tree.column('name', width=120, minwidth=80)
        self.tree.column('size', width=60, minwidth=50)
        self.tree.column('dimensions', width=80, minwidth=60)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # 布局
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定事件
        self.tree.bind('<<TreeviewSelect>>', self._on_selection_changed)
        self.tree.bind('<Double-1>', self._on_double_click)
    
    def add_images(self, images: List[ImageInfo]):
        """添加图片到列表"""
        for image in images:
            self.image_items.append(image)
            
            # 格式化显示信息
            size_str = self._format_file_size(image.size)
            dimensions_str = f"{image.dimensions[0]}x{image.dimensions[1]}"
            
            # 插入到树形视图
            item_id = self.tree.insert('', tk.END, 
                                     text=f"#{len(self.image_items)}", 
                                     values=(image.filename, size_str, dimensions_str))
        
        self._update_count_label()
    
    def remove_selected(self):
        """移除选中的图片"""
        selected_items = self.tree.selection()
        if not selected_items:
            return
        
        # 获取要删除的索引
        indices_to_remove = []
        for item in selected_items:
            index = self.tree.index(item)
            indices_to_remove.append(index)
        
        # 按倒序删除
        for index in sorted(indices_to_remove, reverse=True):
            if 0 <= index < len(self.image_items):
                del self.image_items[index]
                self.tree.delete(self.tree.get_children()[index])
        
        # 重新编号
        self._renumber_items()
        self._update_count_label()
    
    def clear(self):
        """清空列表"""
        self.image_items.clear()
        self.selected_indices.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._update_count_label()
    
    def select_all(self):
        """全选"""
        all_items = self.tree.get_children()
        self.tree.selection_set(all_items)
    
    def invert_selection(self):
        """反选"""
        all_items = self.tree.get_children()
        selected_items = self.tree.selection()
        
        # 计算要选中的项目
        items_to_select = []
        for item in all_items:
            if item not in selected_items:
                items_to_select.append(item)
        
        self.tree.selection_set(items_to_select)
    
    def select_item(self, index: int):
        """选择指定索引的项目"""
        if 0 <= index < len(self.image_items):
            items = self.tree.get_children()
            if index < len(items):
                self.tree.selection_set(items[index])
                self.tree.focus(items[index])
                self.tree.see(items[index])
    
    def get_selected_indices(self) -> List[int]:
        """获取选中项目的索引"""
        selected_items = self.tree.selection()
        indices = []
        for item in selected_items:
            index = self.tree.index(item)
            indices.append(index)
        return sorted(indices)
    
    def _on_selection_changed(self, event):
        """选择改变事件"""
        selected_items = self.tree.selection()
        if selected_items:
            # 获取第一个选中项的索引
            first_selected = selected_items[0]
            index = self.tree.index(first_selected)
            
            # 更新选中索引列表
            self.selected_indices = self.get_selected_indices()
            
            # 调用回调
            if self.selection_callback:
                self.selection_callback(index)
    
    def _on_double_click(self, event):
        """双击事件"""
        # 双击时可以执行特定操作，比如预览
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