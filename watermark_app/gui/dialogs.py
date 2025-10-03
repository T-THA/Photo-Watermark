"""
对话框集合 - 包含模板管理对话框实现
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from typing import Callable, Dict, Any
import json
from core.watermark_engine import WatermarkConfig


class TemplateManagerDialog:
    """模板管理对话框

    参数:
    - parent: 父窗口
    - config_manager: 应用的 ConfigManager 实例
    - get_current_config_cb: 无参回调，返回当前 WatermarkConfig
    - apply_preset_cb: 接收一个 dict 类型的 preset 配置并应用到界面 (name->preset)
    """

    def __init__(self, parent, config_manager, get_current_config_cb: Callable[[], WatermarkConfig], apply_preset_cb: Callable[[Dict[str, Any]], None]):
        self.parent = parent
        self.config_manager = config_manager
        self.get_current_config_cb = get_current_config_cb
        self.apply_preset_cb = apply_preset_cb

        self.window = tk.Toplevel(parent)
        self.window.title("模板管理")
        self.window.transient(parent)
        self.window.resizable(False, False)

        self._build_ui()
        self._load_presets()

    def _build_ui(self):
        frm = ttk.Frame(self.window, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(frm)
        left.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(left, text="已保存模板:").pack(anchor=tk.W)
        self.listbox = tk.Listbox(left, width=30, height=12)
        self.listbox.pack(pady=(5, 0))
        self.listbox.bind('<Double-Button-1>', lambda e: self._apply_selected())
        self.listbox.bind('<<ListboxSelect>>', lambda e: self._on_list_selection())

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill=tk.X, pady=(6, 0))

        ttk.Button(btn_frame, text="应用", command=self._apply_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="删除", command=self._delete_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="重命名", command=self._rename_selected).pack(side=tk.LEFT, padx=2)

        right = ttk.Frame(frm)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        ttk.Label(right, text="操作:").pack(anchor=tk.W)

        ttk.Button(right, text="保存当前为模板", command=self._save_current_as_preset).pack(fill=tk.X, pady=4)
        ttk.Button(right, text="导出模板到文件", command=self._export_selected).pack(fill=tk.X, pady=4)
        ttk.Button(right, text="从文件导入模板", command=self._import_from_file).pack(fill=tk.X, pady=4)
        ttk.Button(right, text="设为默认模板", command=self._set_selected_as_default).pack(fill=tk.X, pady=4)

        # 详情显示区（描述、时间戳）
        details_frame = ttk.LabelFrame(right, text="模板信息", padding=6)
        details_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.desc_label = ttk.Label(details_frame, text="描述: ")
        self.desc_label.pack(anchor=tk.W)
        self.created_label = ttk.Label(details_frame, text="创建时间: ")
        self.created_label.pack(anchor=tk.W, pady=(4, 0))
        self.modified_label = ttk.Label(details_frame, text="修改时间: ")
        self.modified_label.pack(anchor=tk.W, pady=(2, 0))
        ttk.Button(details_frame, text="编辑描述", command=self._edit_description).pack(anchor=tk.E, pady=(6, 0))

        # 关闭按钮
        close_frame = ttk.Frame(self.window)
        close_frame.pack(fill=tk.X, pady=(6, 10))
        ttk.Button(close_frame, text="关闭", command=self.close).pack(side=tk.RIGHT, padx=10)

    def _load_presets(self):
        self.listbox.delete(0, tk.END)
        presets = self.config_manager.get_watermark_presets()
        default = None
        try:
            cfg = self.config_manager.get_config()
            default = cfg.default_watermark
        except Exception:
            default = None

        self._presets = presets
        for name in sorted(presets.keys()):
            label = name
            # indicate default
            if default:
                try:
                    if presets[name] == default:
                        label = f"{name}  (默认)"
                except Exception:
                    pass
            self.listbox.insert(tk.END, label)
        # clear details
        self._refresh_details(None)

    def _get_selected_name(self) -> str:
        sel = self.listbox.curselection()
        if not sel:
            return ""
        label = self.listbox.get(sel[0])
        # strip default marker
        if label.endswith("  (默认)"):
            return label[:-6]
        return label

    def _on_list_selection(self):
        name = self._get_selected_name()
        if name:
            self._refresh_details(name)
        else:
            self._refresh_details(None)

    def _refresh_details(self, name: str):
        """更新右侧详情显示"""
        if not name:
            self.desc_label.config(text="描述: ")
            self.created_label.config(text="创建时间: ")
            self.modified_label.config(text="修改时间: ")
            return
        meta = self.config_manager.get_preset_meta(name)
        desc = meta.get('description', '')
        created = meta.get('created_at', '')
        modified = meta.get('modified_at', '')
        self.desc_label.config(text=f"描述: {desc}")
        self.created_label.config(text=f"创建时间: {created}")
        self.modified_label.config(text=f"修改时间: {modified}")

    def _apply_selected(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        preset = self._presets.get(name)
        if not preset:
            messagebox.showerror("错误", "未找到所选模板")
            return
        try:
            # apply via callback
            self.apply_preset_cb(preset)
        except Exception as e:
            messagebox.showerror("应用模板失败", str(e))

    def _save_current_as_preset(self):
        # get current config
        try:
            cfg = self.get_current_config_cb()
            if not isinstance(cfg, WatermarkConfig):
                # try to convert
                cfg = WatermarkConfig(**(cfg if isinstance(cfg, dict) else {}))
        except Exception as e:
            messagebox.showerror("错误", f"获取当前水印配置失败: {e}")
            return

        name = simpledialog.askstring("模板名称", "请输入模板名称:", parent=self.window)
        if not name:
            return
        desc = simpledialog.askstring("模板描述", "可选：请输入模板描述:", parent=self.window)
        # avoid name collision
        if name in self._presets:
            res = messagebox.askyesno("覆盖确认", f"模板 '{name}' 已存在，是否覆盖？")
            if not res:
                return
        try:
            self.config_manager.save_watermark_preset(name, cfg)
            if desc:
                self.config_manager.set_preset_meta(name, {'description': desc})
            self._load_presets()
            messagebox.showinfo("保存成功", f"已保存模板: {name}")
        except Exception as e:
            messagebox.showerror("保存失败", str(e))

    def _delete_selected(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        res = messagebox.askyesno("删除确认", f"确定要删除模板 '{name}' 吗？")
        if not res:
            return
        try:
            ok = self.config_manager.delete_watermark_preset(name)
            if ok:
                self._load_presets()
                messagebox.showinfo("删除成功", f"已删除模板: {name}")
            else:
                messagebox.showerror("删除失败", "删除模板失败")
        except Exception as e:
            messagebox.showerror("删除失败", str(e))

    def _rename_selected(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        new_name = simpledialog.askstring("重命名模板", "请输入新的模板名称:", initialvalue=name, parent=self.window)
        if not new_name or new_name == name:
            return
        # perform rename: load data, save under new name, delete old
        try:
            preset = self._presets.get(name)
            if not preset:
                messagebox.showerror("错误", "未找到所选模板")
                return
            # check collision
            if new_name in self._presets:
                res = messagebox.askyesno("覆盖确认", f"模板 '{new_name}' 已存在，是否覆盖？")
                if not res:
                    return
            # preserve meta
            old_meta = self.config_manager.get_preset_meta(name)
            self.config_manager.save_watermark_preset(new_name, WatermarkConfig(**preset))
            if old_meta:
                self.config_manager.set_preset_meta(new_name, old_meta)
            self.config_manager.delete_watermark_preset(name)
            self._load_presets()
            messagebox.showinfo("重命名成功", f"模板已重命名为: {new_name}")
        except Exception as e:
            messagebox.showerror("重命名失败", str(e))

    def _export_selected(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        preset = self._presets.get(name)
        if not preset:
            messagebox.showerror("错误", "未找到所选模板")
            return
        # ask file
        fpath = filedialog.asksaveasfilename(title="导出模板", defaultextension=".json",
                                             filetypes=[("JSON 文件", "*.json" )], initialfile=f"{name}.json")
        if not fpath:
            return
        try:
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump({'name': name, 'preset': preset, 'meta': self.config_manager.get_preset_meta(name)}, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("导出成功", f"模板已导出到: {fpath}")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def _import_from_file(self):
        fpath = filedialog.askopenfilename(title="导入模板文件", filetypes=[("JSON 文件", "*.json" )])
        if not fpath:
            return
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # support two formats: {'name': name, 'preset': {...}} or {name: preset, ...}
            if isinstance(data, dict) and 'name' in data and 'preset' in data:
                name = data['name']
                preset = data['preset']
                meta = data.get('meta')
                if name in self._presets:
                    res = messagebox.askyesno("覆盖确认", f"模板 '{name}' 已存在，是否覆盖？")
                    if not res:
                        return
                self.config_manager.save_watermark_preset(name, WatermarkConfig(**preset))
                if meta:
                    self.config_manager.set_preset_meta(name, meta)
                self._load_presets()
                messagebox.showinfo("导入成功", f"已导入模板: {name}")
                return
            # otherwise try to interpret as mapping
            if isinstance(data, dict):
                count = 0
                for k, v in data.items():
                    try:
                        # v may be {'preset':..., 'meta':...} or bare preset dict
                        if isinstance(v, dict) and 'preset' in v:
                            preset = v['preset']
                            meta = v.get('meta')
                        else:
                            preset = v
                            meta = None
                        self.config_manager.save_watermark_preset(k, WatermarkConfig(**preset))
                        if meta:
                            self.config_manager.set_preset_meta(k, meta)
                        count += 1
                    except Exception:
                        continue
                if count > 0:
                    self._load_presets()
                    messagebox.showinfo("导入成功", f"已导入 {count} 个模板")
                    return
            messagebox.showerror("导入失败", "无法识别的模板文件格式")
        except Exception as e:
            messagebox.showerror("导入失败", str(e))

    def _set_selected_as_default(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        preset = self._presets.get(name)
        if not preset:
            messagebox.showerror("错误", "未找到所选模板")
            return
        try:
            self.config_manager.set_default_watermark(WatermarkConfig(**preset))
            messagebox.showinfo("设置成功", f"已将模板 '{name}' 设为默认")
            self._load_presets()
        except Exception as e:
            messagebox.showerror("设置默认失败", str(e))

    def _edit_description(self):
        name = self._get_selected_name()
        if not name:
            messagebox.showinfo("提示", "请先选择一个模板")
            return
        desc = simpledialog.askstring("编辑描述", "请输入新的描述:", parent=self.window)
        if not desc:
            return
        try:
            self.config_manager.set_preset_meta(name, {'description': desc})
            self._refresh_details(name)
            messagebox.showinfo("编辑成功", f"模板 '{name}' 的描述已更新")
        except Exception as e:
            messagebox.showerror("编辑失败", str(e))

    def show(self):
        self.window.grab_set()
        self.parent.wait_window(self.window)

    def close(self):
        try:
            self.window.grab_release()
        except Exception:
            pass
        try:
            self.window.destroy()
        except Exception:
            pass
