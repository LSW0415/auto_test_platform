import os
import sys
import tkinter as tk
import time
from tkinter import ttk, messagebox
from typing import Callable, Dict, Any, Optional, Tuple  # 导入Tuple类型



class QUICK_COMMAND(object):
    def quick_command(self, view_frame,dict_quick_command,exe_command_dict):
        # 快捷指令区域
        quick_command_frame = ttk.Frame(view_frame)
        quick_command_frame.grid(row=5, column=0, pady=5, sticky="nsew")
        # 设置行权重
        quick_command_frame.grid_rowconfigure(0, weight=1)   # 显示指令列表行
        quick_command_frame.grid_rowconfigure(1, weight=1)   # 显示操作行
        # 设置列权重
        quick_command_frame.grid_columnconfigure(0, weight=1)
        quick_command_frame.grid_columnconfigure(1, weight=1)
        quick_command_frame.grid_columnconfigure(2, weight=1)
        


        show_command_frame = ttk.LabelFrame(
            quick_command_frame, 
            text="快捷指令选项", 
            relief="solid", 
            borderwidth=1,
            padding=10
        )
        show_command_frame.grid(row=0, column=0,columnspan=3, pady=(0, 5), sticky="nsew")


        # 指令列表
        ttk.Label(show_command_frame, text="指令列表：").grid(
            row=0, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 10),  # 与下拉框保持间距
            pady=5
        )
        
        self.command_list_var = tk.StringVar()
        self.command_dict = dict_quick_command
        self.exe_command_dict = exe_command_dict

        self.show_command_list = ttk.Combobox(
            show_command_frame, 
            textvariable=self.command_list_var, 
            values=list(self.command_dict.keys()),
            state="readonly",
            font=("微软雅黑", 10)
        )
        self.show_command_list.grid(
            row=0, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )
        self.show_command_list.current(0) # 默认选择第一个

        show_command_list_button = ttk.Button(
                show_command_frame, 
                text="选择", 
                command= lambda: self.execute_selected_method(),
            )
        
        show_command_list_button.grid(
                row=0, 
                column=2, 
                sticky="w",  # 右对齐
                padx=(10, 0),  # 与下拉框保持间距
                pady=5
            )
        
        # 关联 SPEC检查
        # 提供用户选择框
        try:
            if self.itla_ate != None:
                pass
                # quick_command_frame.grid_columnconfigure(3, weight=1)
                # self.itla_ate.spec_select_box(show_command_frame)
        except Exception as e:
            # messagebox.showerror("AT-快捷指令-错误", f"无法创建快捷指令展示区域")
            print("无法创建快捷指令展示区域")
        # 根据用户选择不同SPEC，需要反馈给ATE不同的功能权限

    def is_itla_ate(self,list_is_ate,itla_ate_spec_list):
        self.itla_ate = None
        if list_is_ate == True:
            self.itla_ate = itla_ate_spec_list
        
    # 执行选择的方法
    def execute_selected_method(self, event=None):  # 允许无事件参数（按钮调用时）
        # 获取用户选中的键名
        selected_key = self.show_command_list.get()
        
        if not selected_key:
            return  # 无选择时不执行

        try:
            # 从字典中获取对应的方法并执行
            selected_method, params = self.parameter_input(selected_key)
        except KeyError:
            print(f"错误：没有找到键 '{selected_key}' 对应的方法")
        except Exception as e:
            print(f"执行方法时出错：{str(e)}")

    def parameter_input(self, selected_key: str) -> Tuple[Callable, Dict[str, Any]]:
        # 创建弹窗输入参数
        param_input_popup = tk.Toplevel()
        param_input_popup.title("输入参数")
        param_input_popup.geometry("350x250") #窗口大小
        self.center_window(param_input_popup)

        # 参数输入区域（动态生成）
        param_frame = tk.Frame(param_input_popup)
        param_frame.pack(pady=10, fill=tk.X, padx=10, expand=True)
        param_entries = {}  # 存储参数输入框的引用：{参数名: (输入值变量, 类型, 是否可选, 默认值)}

        # 根据选择的方法，动态更新参数输入框
        def update_param_inputs(event=None):
            # 检查 param_frame 是否已被销毁，若已销毁则退出
            if not param_frame.winfo_exists():
                return  # 组件不存在，直接返回
            
            # 清空现有输入框
            for widget in param_frame.winfo_children():
                widget.destroy()
            param_entries.clear()

            # 获取选中的方法及其参数配置
            selected_method = self.command_list_var.get()
            params = self.command_dict[selected_method]

            # 为每个参数生成输入框
            for param_name, config in params.items():

                if not isinstance(config, tuple):
                # 解析参数配置（类型、是否可选、默认值）
                    param_type = config
                    is_optional = False
                    default_val = None
                else:
                    # 元组解析：取前3个元素，不足则用默认值
                    param_type = config[0] if len(config) > 0 else "str"
                    default_val = config[1] if len(config) > 1 else None
                    is_optional = config[2] if len(config) > 2 else False

                # if "=" in config:
                #     param_type, default_val = config.split("=", 1)
                # if param_type.endswith("?"):
                #     param_type = param_type[:-1]
                #     is_optional = True

                # 创建参数输入行（标签+输入框）
                row = tk.Frame(param_frame)
                row.pack(fill=tk.X, pady=3)

                # 标签（显示参数名、类型、默认值）
                label_text = f"{param_name}({param_type})"
                tk.Label(row, text=label_text, width=20).pack(side=tk.LEFT)

                # 输入框（默认值预填）
                entry_var = tk.StringVar(value=default_val if default_val else "")
                entry = tk.Entry(row, textvariable=entry_var)
                entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

                # 存储参数信息
                param_entries[param_name] = (entry_var, param_type, is_optional)

        # 初始加载参数输入框，并绑定下拉框变化事件
        update_param_inputs()
        self.show_command_list.bind("<<ComboboxSelected>>", update_param_inputs)

        # 3. 确认按钮逻辑（验证参数并返回）
        result = [None, None]  # 用于存储返回结果：(方法名, 参数字典)

        def on_confirm():
            selected_method = self.command_list_var.get()
            params = {}
            valid = True

            # 验证并转换参数
            for param_name, (entry_var, param_type, is_optional) in param_entries.items():
                input_val = entry_var.get().strip()

                # 检查必填项
                if not input_val and not is_optional:
                    messagebox.showerror("错误", f"参数「{param_name}」为必填项！")
                    valid = False
                    break

                # 处理可选参数（未输入则跳过）
                if not input_val and is_optional:
                    continue

                # 类型转换（int/float/str）
                try:
                    if param_type == "int":
                        params[param_name] = int(input_val)
                    elif param_type == "float":
                        params[param_name] = float(input_val)
                    elif param_type == "str":
                        params[param_name] = input_val
                    else:
                        params[param_name] = input_val  # 未知类型按字符串处理
                except ValueError:
                    messagebox.showerror("错误", f"参数「{param_name}」需为{param_type}类型！")
                    valid = False
                    break

            # 执行选中的方法并返回结果
            exe_command_mathod = self.exe_command_dict[selected_method]
            try:
                exe_command_mathod(** params)
            except Exception as e:
                messagebox.showerror("错误", f"执行方法「{selected_method}」时出错：{str(e)}")

            if valid:
                result[0] = selected_method
                result[1] = params
                param_input_popup.destroy()

        # 4. 按钮区域
        btn_frame = tk.Frame(param_input_popup)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="确认", command=on_confirm, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="取消", command=param_input_popup.destroy, width=10).pack(side=tk.LEFT, padx=5)

        # 模态窗口设置（阻止操作主窗口）
        param_input_popup.transient()
        param_input_popup.grab_set()
        param_input_popup.wait_window()

        return result[0], result[1]  # 返回选择的方法和参数

    
    
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))


