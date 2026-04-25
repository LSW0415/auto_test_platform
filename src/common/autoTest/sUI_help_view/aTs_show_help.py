import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os

class SHOW_HELP(object):
    def read_and_display_file(self, text_widget, file_path):
        try:
            # 尝试多种编码读取， 确保中文显示正常
            encodings = ['utf-8', 'gbk', 'gb2312', 'ansi']
            content = None

            # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST\HELP
            # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                    break  # 读取成功则退出循环
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                messagebox.showerror("编码错误", "无法识别文件编码，请确认文件为TXT格式")
                return
            
            # 更新文件信息
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            # 显示文件内容
            text_widget.config(state=tk.NORMAL)    # 临时启用编辑状态
            text_widget.delete(1.0, tk.END)        # 清空现有内容
            text_widget.insert(tk.END, content)    # 插入新内容
            text_widget.config(state=tk.DISABLED)  # 恢复只读状态

        except Exception as e:
            messagebox.showerror("读取失败", f"无法读取文件：\n{str(e)}")