import os
import tkinter as tk
from tkinter import ttk, messagebox
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from datetime import datetime

class SHOW_SPEC_VIEW(object):
    def __init__(self):
        pass

    def show_spec_view(self,window):
        # 创建页面标题
        self.spec_view_tittle = ttk.Label(
            window, 
            text='SPEC报告', 
            font=("SimHei", 16, "bold")
        )
        self.spec_view_tittle.pack(pady=15)

        # 创建主框架
        spec_view_frame = ttk.LabelFrame(window, text="SPEC内容")
        spec_view_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 创建展示区域  通过读取配置文件夹中的sepc.xlsx文件
        spec_view_frame_info = ttk.Frame(spec_view_frame)
        spec_view_frame_info.pack(fill=tk.X, padx=10, pady=10)

        spec_title_column = ("single_item",        # 单项
                       "target_max",               # 指标 - 最大值
                       "target_max_unit",          # 指标 - 最大值 - 单位
                       "target_min",               # 指标 - 最小值
                       "target_min_uint",          # 指标 - 最小值 - 单位
                       "precision",                # 指标 - 精度
                       "target_precision_unit",    # 指标 - 精度 - 单位
                       "actual_max",               # 实际 - 最大值
                       "actual_max_unit",          # 实际 - 最大值 - 单位
                       "actual_min",               # 实际 - 最小值
                       "actual_min_unit",          # 实际 - 最小值 - 单位
                       "actual_precision",         # 实际 - 精度
                       "actual_precision_unit",    # 实际 - 精度 - 单位
                       "remark"                    # 备注
                       )
        sepc_title_tree = ttk.Treeview(spec_view_frame_info, columns=spec_title_column, show="headings", selectmode="extended")
        sepc_title_tree.pack(fill=tk.BOTH, expand=True)

        sepc_title_tree.heading("single_item", text="单项")
        sepc_title_tree.heading("target_max", text="指标-最大值")
        sepc_title_tree.heading("target_max_unit", text="Unit")
        sepc_title_tree.heading("target_min", text="指标-最小值")
        sepc_title_tree.heading("target_min_uint", text="Unit")
        sepc_title_tree.heading("precision", text="指标-精度")
        sepc_title_tree.heading("target_precision_unit", text="Unit")
        sepc_title_tree.heading("actual_max", text="实际-最大值")
        sepc_title_tree.heading("actual_max_unit", text="Unit")
        sepc_title_tree.heading("actual_min", text="实际-最小值")
        sepc_title_tree.heading("actual_min_unit", text="Unit")
        sepc_title_tree.heading("actual_precision", text="实际-精度")
        sepc_title_tree.heading("actual_precision_unit", text="Unit")
        sepc_title_tree.heading("remark", text="备注")

        sepc_title_tree.column("single_item", width=60)
        sepc_title_tree.column("target_max", width=60)
        sepc_title_tree.column("target_max_unit", width=40)



