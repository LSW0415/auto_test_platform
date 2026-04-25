import tkinter as tk
import pandas as pd
from tkinter import ttk, messagebox
import os
import subprocess
import sys
from pathlib import Path
from common.autoTest.sUI_home.aTs_ui_home_select_device import TARGET_SELECTED,PATH_SELECT
from common.autoTest.sUI_start.aTs_start_device import START_DEVICE


class GET_TARGET_SCRIPT(object):
    # 获取到目标脚本的完整名称。拼接“.py”扩展名
    def get_target_scrit_name(self,name):
        put_together_flie_name = name + ".py"
        select_path = PATH_SELECT()
        target_select_path = select_path.target_path_selected()

        self.target_whole_file_path_window_path = str(name)
        target_whole_file_path_str = str(target_select_path / put_together_flie_name)
        
        return target_whole_file_path_str
    
    # 点击”用例执行”--“开始”按钮 后调用的函数
    def execute_target_script(self,name):
        exe_file = START_DEVICE()
        exe_file.execute_target_script(name)  # default_connect 

    def show_connect(self,project,root,script_name):
        return START_DEVICE.show_equipment_connection_diagram(self,project,root,script_name)

    # 本地测试用例路径以及文件名
    def local_test_case_file_name(self):
        current_dir = Path(__file__).resolve().parent
        cutting_script_py_name = self.target_whole_file_path_window_path.split("【")[1].split("】")[1]
        cutting_script_name = cutting_script_py_name.split(".")[0]
        src_dir = current_dir.parents[2] / 'project' / 'TEST' / cutting_script_name / 'cfg' 
        cfg_path_dir = str(src_dir) + "/" + "testSelectionOption.xlsx"
        return cfg_path_dir
    
    # 读取本地excel文件
    def read_local_test_case_file(self,file,case_tree,frame=''):
        try:
            # 使用pandas读取Excel文件
            self.flie_path = file
            df = pd.read_excel(file)

            # 存储所有复选框的变量，方便后续获取状态
            self.checkbox_vars = []
            
            # 清空现有测试用例列表
            test_cases = []
            
            # 将DataFrame转换为列表格式
            for i, row in df.iterrows():
                # 提取测试用例数据（根据Excel列名调整）
                case_id = row.get("用例ID", "")
                case_tittle = row.get("用例标题", "")
                switch = row.get("测试开启", "")
                priority = row.get("用例级别", "")
                condition = row.get("测试条件", "")
                method = row.get("测试方法", "")
                module = row.get("所属模块", "")
                expectation = row.get("预期结果", "")
                description = row.get("用例描述", "")
                
                # 添加到测试用例列表
                test_cases.append([case_id, case_tittle, switch, priority, condition, method, module, expectation, description])
            
            # 清空表格
            for item in case_tree.get_children():
                case_tree.delete(item)
            
            # 通过循环插入数据到表格
            for case in test_cases:
                case_tree.insert("", "end", values=case)

            # 绑定双击事件
            case_tree.bind("<Double-Button-1>",self.on_double_click)

            
            return test_cases
            
            
            
        except Exception as e:
            messagebox.showerror("错误", f"TG:加载文件失败: {str(e)}")



    # 目前测试用例列表中，只需要让使用者双击“测试开启”对应栏即可
    def on_double_click(self,event):
        tree = event.widget
        row = tree.identify_row(event.y)    # 获取点击的行
        col = tree.identify_column(event.x)  # 获取点击的列（如 #2）

        # 仅允许编辑“测试开启”列（第三列，索引2）
        if col != "#3":
            return

        # 获取单元格坐标，创建Entry覆盖
        x, y, width, height = tree.bbox(row, col)
        self.entry = ttk.Entry(tree, font=("微软雅黑", 9), justify="center")
        # self.entry.place(x=x, y=y, width=width, height=height)

        # 填充原始值并聚焦
        original_value = tree.item(row, "values")[2]  # 第三列是“测试开启” 
        self.entry.insert(0, original_value)
        self.entry.focus_set()
        required_width = max(width, len(original_value) * 8)
        self.entry.place(x=x, y=y, width=required_width, height=height)


        # 绑定事件：回车或失去焦点时更新Treeview
        # self.entry.bind("<Return>", lambda e: self.update_tree(e, tree, row))
        self.entry.bind("<FocusOut>", lambda e: self.update_tree(e, tree, row))

    # 更新Treeview数据并销毁Entry
    def update_tree(self, event, tree, row):
        new_value = self.entry.get()
        # 更新Treeview对应单元格
        values = list(tree.item(row, "values"))
        values[2] = new_value  # 第三列是需要更改的
        tree.item(row, values=values)
        self.save_select_to_excel(tree,self.flie_path ,None)
        self.entry.destroy()

    # 全部进行测试开启按钮
    def all_run_case_btn(self, tree, flie,set_value): #  row 是str类型  例如：“I004”
        new_value = set_value
        # 更新Treeview对应单元格
        for row in tree.get_children()[1:]:
            values = list(tree.item(row, "values"))
            values[2] = new_value  # 第三列是需要更改的
            tree.item(row, values=values)
        self.save_select_to_excel(tree,flie ,None)
    # 将Treeview数据保存回Excel
    def save_select_to_excel(self,tree,excel_path,param_widow):
        try:
            known_file_path = os.path.normpath(excel_path)
            
            # 获取已知文件所在的目录（本路径）
            current_dir = os.path.dirname(known_file_path)
            
            # 拼接目标文件名，生成完整路径
            target_file = "testSelectionOption.xlsx"
            target_path = os.path.join(current_dir, target_file) 

            # 从Treeview提取数据
            data = []
            for child in tree.get_children():
                data.append(tree.item(child, "values"))
            
            # 转换为DataFrame并保存
            df = pd.DataFrame(data, columns=["用例ID", "用例标题", "测试开启", "用例级别", "测试条件", "测试方法", "所属模块", "预期结果", "用例描述"])
            df.to_excel(target_path, index=False, engine="openpyxl",sheet_name='TestCase')

            if param_widow != None:
                param_widow.destroy()
        except Exception as e:
            messagebox.showerror("保存失败", f"错误：{str(e)}")