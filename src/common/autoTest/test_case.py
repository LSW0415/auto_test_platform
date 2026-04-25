import pandas as pd
import tkinter as tk
import ttkbootstrap as ttkb
import os
import platform
from tkinter import ttk, filedialog, messagebox
from common.autoTest.system_ui import AutomatedTestingUI

class TestCase(object,tk.Tk):
    def __init__(self):
        root = ttkb.Window()
        self.TC_ATUI = AutomatedTestingUI(root)
    # 搜索测试用例
    def search_test_case(self):
        print(1)

    # 新建测试用例
    def create_test_case(self):
        print(2)

    # 编辑测试用例
    def edit_test_case(self):
        print(3)

    # 删除测试用例
    def delete_test_case(self):
        print(4)

    # 导入测试用例
    def import_test_case(self):
        self.TC_ATUI.clear_view_frame()

    # 导出测试用例
    def export_test_case(self):
        print(6)
    
    
    