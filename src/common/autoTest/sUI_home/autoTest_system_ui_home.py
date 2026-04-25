import os
import time
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import webbrowser
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import platform
import pandas as pd
import subprocess

from common.autoTest.sUI_home.aTs_ui_home_select_device import TARGET_SELECTED,PATH_SELECT
from common.autoTest.sUI_start.aTs_start_device import START_DEVICE


class HOME_WELCOME(object):

    def __init__(self):
        self.target_start = START_DEVICE()
        self.home_welcome_interface()
    # 获取脚本列表
    def get_scripts_list(self,type):
        global project_scrpit_name
        TEMP = TARGET_SELECTED.device_type_selected(type)
        get_py_file_list = TARGET_SELECTED.get_matching_python_files()
        project_scrpit_name = get_py_file_list
        return get_py_file_list
    # 执行选中的python脚本
    def execute_script(self):
        selected_script = self.select_device_var.get()
        selected_script_path = PATH_SELECT.target_path_selected() / selected_script  #使用 / 操作符来组合 Path 对象和字符串，这是 pathlib 推荐的路径拼接方式
        try:
            # 启动脚本 方式2 针对RDI框架中的脚本
            self.target_start.default_connect(project_scrpit_name[0])

        except Exception as e:
            print(f"执行Python脚本时出错: {e}")
    
    # 欢迎界面 读取设备
    def home_welcome_interface(self):
        # 首先读取当前连接的设备，形成列表
        connect_device_list = self.target_start.default_connect(project_file_name="_template")

    # 获取已连接设备，形成列表
    def get_connect_device_list(self):
        try:
            get_device_list = self.target_start.get_device_list()
            return get_device_list
        except Exception as e:
            print(f"发生错误: {e}")

    # 获取快捷指令列表
    def get_quick_command_dict(self):
        try:
            get_quick_command_list = self.target_start.get_quick_command_dict()
            return get_quick_command_list
        except Exception as e:
            print(f"发生错误: {e}")

    # 执行指令
    def exe_command_dict(self):
        try:
            exe_command_dict = self.target_start.execute_target_command()
            return exe_command_dict
        except Exception as e:
            print(f"发生错误: {e}")

    # 执行测试脚本
    def execute_test_script(self, script_name):
        self.target_start.default_connect(script_name,isloop=True)
        
    # 获取设备基础信息
    def get_basic_equipment_info(self):
        # 获取设备UID
        self.get_device_uid = self.target_start.start_device_uid()
        return self.get_device_uid
    
    def get_basic_equipment_pn(self,pn):
        self.target_start.get_device_pn(pn)
    
    def change_device_sn(self,sn):
        
        self.target_start.change_device_sn(sn)
    
    # 获取ITLA加电板上的模块 PCB PN
    def get_itla_pcb_pn(self):
        itla_pcb_pn = self.target_start.get_pcb_pn()
        return itla_pcb_pn
    
    # 获取ITLA加电板上的模块 PCB SN
    def get_itla_pcb_sn(self):
        itla_pcb_sn = self.target_start.get_pcb_sn()
        return itla_pcb_sn
    
