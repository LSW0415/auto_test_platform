import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd

class READ_EXCEL_PARAMETER(object):
    def read_parameter(self,root,file):
        # 创建弹窗
        show_case_param_window = tk.Toplevel(root)
        show_case_param_window.title("参数弹窗")
        show_case_param_window.geometry("800x600")

        # 弹窗居中
        self.center_window(show_case_param_window)

        show_case_param_main_frame = ttk.Frame(show_case_param_window)
        show_case_param_main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        columns = ("parameter_name", "secondary_parameters", "parameter_values", "describe")
        case_tree = ttk.Treeview(show_case_param_main_frame, 
                                 columns=columns, 
                                 show="headings", 
                                 selectmode="extended")
        case_tree.pack(fill=tk.BOTH, expand=True,pady=(0, 10))
        # 设置列标题
        case_tree.heading("parameter_name", text="参数名")
        case_tree.heading("secondary_parameters", text="次级参数")
        case_tree.heading("parameter_values", text="参数值")
        case_tree.heading("describe", text="描述")
        
        # 设置列宽
        case_tree.column("parameter_name", width=200, anchor=tk.CENTER)
        case_tree.column("secondary_parameters", width=150, anchor=tk.CENTER)
        case_tree.column("parameter_values", width=150, anchor=tk.CENTER)
        case_tree.column("describe", width=250, anchor=tk.CENTER)

        case_tree.bind("<Double-Button-1>",self.on_double_click)

        param_data = []
        param_data = self.read_local_param_data_file(file,case_tree)
        

        show_case_param_button_frame = ttk.Frame(show_case_param_main_frame)
        show_case_param_button_frame.pack(fill=tk.X, pady=5)
        # 保存按钮
        save_param_btn = ttk.Button(show_case_param_button_frame, text="保存", command=lambda: self.save_to_excel(case_tree,file,show_case_param_window)) #command=lambda: self.test_case_after_edit_save(tree, selected_items, entries,edit_case_window)
        save_param_btn.pack(side=tk.RIGHT, padx=20, pady=5)  # 靠右对齐，留间距

    # 窗口居中
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))

    # 添加参数数据
    def read_local_param_data_file(self, file, case_tree):
        try:
            # 1. 规范化已知文件路径（处理正反斜杠、相对路径等）
            known_file_path = os.path.normpath(file)
            
            # 2. 获取已知文件所在的目录（本路径）
            current_dir = os.path.dirname(known_file_path)
            
            # 3. 拼接目标文件名，生成完整路径
            target_file = "parameterData.xlsx"
            target_path = os.path.join(current_dir, target_file) 

            df = pd.read_excel(target_path)
            # 清空现有测试用例列表
            test_cases = []

            for _, row in df.iterrows():
                # 提取测试用例数据（根据Excel列名调整）
                parameter_name = row.get("参数名", "")
                secondary_parameters = row.get("次级参数", "")
                parameter_values = row.get("参数值", "")
                describe = row.get("描述", "")

                
                # 添加到测试用例列表
                test_cases.append([parameter_name, secondary_parameters, parameter_values, describe])
            # 清空表格
            for item in case_tree.get_children():
                case_tree.delete(item)

            # 通过循环插入数据到表格
            for case in test_cases:
                case_tree.insert("", "end", values=case)
            return test_cases

        except Exception as e:
            messagebox.showerror("错误", f"REP:加载文件失败: {str(e)}")

    # 双击单元格时进入编辑模式（仅允许编辑“参数值”列）
    def on_double_click(self,event):
        tree = event.widget
        row = tree.identify_row(event.y)    # 获取点击的行
        col = tree.identify_column(event.x)  # 获取点击的列（如 #2）

        # 仅允许编辑“参数值”列（第三列，索引2）
        if col != "#3":
            return

        # 获取单元格坐标，创建Entry覆盖
        x, y, width, height = tree.bbox(row, col)
        self.entry = ttk.Entry(tree, font=("微软雅黑", 9), justify="center")
        # self.entry.place(x=x, y=y, width=width, height=height)

        # 填充原始值并聚焦
        original_value = tree.item(row, "values")[2]  # 第三列是参数值 
        self.entry.insert(0, original_value)
        self.entry.focus_set()
        required_width = max(width, len(original_value) * 8)
        self.entry.place(x=x, y=y, width=required_width, height=height)


        # 绑定事件：回车或失去焦点时更新Treeview
        self.entry.bind("<Return>", lambda e: self.update_tree(e, tree, row))
        self.entry.bind("<FocusOut>", lambda e: self.update_tree(e, tree, row))

    # 更新Treeview数据并销毁Entry
    def update_tree(self, event, tree, row):
        new_value = self.entry.get()
        # 更新Treeview对应单元格
        values = list(tree.item(row, "values"))
        values[2] = new_value  # 第三列是参数值
        tree.item(row, values=values)
        self.entry.destroy()

    # 将Treeview数据保存回Excel
    def save_to_excel(self,tree,excel_path,param_widow):
        try:
            known_file_path = os.path.normpath(excel_path)
            
            # 获取已知文件所在的目录（本路径）
            current_dir = os.path.dirname(known_file_path)
            
            # 拼接目标文件名，生成完整路径
            target_file = "parameterData.xlsx"
            target_path = os.path.join(current_dir, target_file) 

            # 从Treeview提取数据
            data = []
            for child in tree.get_children():
                data.append(tree.item(child, "values"))
            
            # 转换为DataFrame并保存
            df = pd.DataFrame(data, columns=["参数名", "次级参数", "参数值", "描述"])
            df.to_excel(target_path, index=False, engine="openpyxl",sheet_name='参数配置')

            param_widow.destroy()
        except Exception as e:
            messagebox.showerror("保存失败", f"错误：{str(e)}")
    
