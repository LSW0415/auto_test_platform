import os
import importlib
import sys
import traceback
import ctypes
import time
import instrument
from pathlib import Path
from tkinter import ttk, messagebox
import tkinter as tk
from PIL import Image, ImageTk

script_name = ''

class START_DEVICE(object):
    def __init__(self):
        
        self.get_target_connect_device_info = None
        self.get_cmd = None
        self.get_ets_cmd = None
    def default_connect(self,project_file_name="_template",isloop=False):  #getProjectName
        get_project_import = importlib.import_module(project_file_name)

        argBridgeName = None
        argServerMode = None
        
        try:
            self.get_cmd = get_project_import.PROJECT_CMD()
            self.get_cmd.cmdloop(argBridgeName,argServerMode,isloop)
            
        except Exception as e:
            print(e)

    def get_device_list(self):
        list = []
        list = self.get_cmd.get_connect_device_list()
        return list
    
    def start_device_uid(self):
        return self.get_cmd.get_uid()
    
    def get_device_pn(self,pn):
        self.get_cmd.tempplate_upload_script_to_PN(pn)
    
    def change_device_sn(self,sn):
        self.get_cmd.change_device_sn(sn)

    def get_pcb_pn(self):
        return self.get_cmd.get_itla_pcb_pn()
    
    def get_pcb_sn(self):
        return self.get_cmd.get_itla_pcb_sn()

    def get_quick_command_dict(self):
        list = []
        list = self.get_cmd.param_structure_dict()
        return list
    
    def execute_target_command(self):
        command_dict = self.get_cmd.user_operate_method()
        return command_dict

    
    def execute_target_script(self,project_file_name="_template"):
        global script_name
        get_project_import = importlib.import_module(project_file_name)
        argBridgeName = None
        argServerMode = None
        script_name = get_project_import
        
        
        try:
            self.get_ets_cmd = get_project_import.PROJECT_CMD()
            self.get_ets_cmd.run()
            

        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
            # traceback.print_exc()

    def show_equipment_connection_diagram(self,project,root='', script_name=''):
        # 创建实列
        get_connect_show = EQUIPMENT_CONNECTION_STATUS()
        # 以print输出形式进行展示
        # 调用方法  作用是初始化字典
        # get_connect_show.product_table()
        # description = get_connect_show.ALL_device_Table[project]['Description']
        # return description

        # 以图片的形式进行展示
        get_connect_show.show_image_popup(project,root, script_name)    
        
    
class EQUIPMENT_CONNECTION_STATUS(object):
    def product_table(self):
        self.ALL_device_Table = {
        'OPM-7100C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-7100C Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | OSC-6100 | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

        'OPM-8100C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-8100C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1290nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1330nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },
        'OPM-G100C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-G100C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                                                       '
                            '                                                                  OUT1   -----------   '
                            '   --------            ----------              ---------       /------> | OPM (REF) |  '
                            '  |OSC-G100| -------> |  HP-8156  | --------> | OSW-6101 | --           -----------    '
                            '   --------                                    ---------       \------> | OPM (DUT) |  '
                            '                                                                  OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },
        'OPM-8104C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-8104C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1290nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1330nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

        'OPM-3100C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-3100C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1290nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1330nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

        'OPM-E100C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-E100C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1290nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1330nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

        'OPM-F102C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-F102C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1490nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1577nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

        'OPM-F104C' : {
            'Description' : '''
                            '======================================================================================='
                            '=                           OPM-F104C Calibrate Connection                             '
                            '======================================================================================='
                            '                                                                                       '
                            '   ------                                                                              '
                            '  |1270nm|                                                        OUT1   -----------   '
                            '  |1490nm|      ----------       ---------       ----------    /------> | OPM (REF) |  '
                            '  |1310nm| ==> | OSW-6103 | --> | HP-8156 | --> | OSW-6101 | --          -----------   '
                            '  |1577nm|      ----------       ---------       ----------    \------> | OPM (DUT) |  '
                            '   ------                                                         OUT2   -----------   '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },
        
        # OPM PN需要根据实机情况进行更改 目前做测试用
        'OPM-G109A' : {
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-G109A Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | OSC-6100 | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
        },

    }

    # 创建弹窗并显示图片
    def show_image_popup(self,project,root,img_script_name):
        # 获取当前文件的路径
        current_file = Path(__file__).resolve().parent
        src_path = current_file.parents[2]  # 向上导航2级
        # \project\TEST\‘脚本名称’\img
        img_path = str(src_path / 'project' / 'TEST' / img_script_name / 'img')   #<class 'pathlib.WindowsPath'>
        
        if not os.path.exists(img_path):
            messagebox.showerror("错误", f"图片路径不存在：\n{img_path}")
            return
        
        # 如果路径是文件夹，尝试获取第一个PNG文件
        if os.path.isdir(img_path):
            # 查找文件夹中的PNG文件
            png_files = [f for f in os.listdir(img_path) 
                        if f.lower().endswith('.png')]
            
            if not png_files:
                messagebox.showerror("错误", f"指定文件夹中没有PNG图片：\n{img_path}")
                return
                
            # 使用找到的第一个PNG文件
            img_name = project + ".png"
            self.image_path = os.path.join(img_path, img_name)
        
        try:
            # 创建弹窗
            popup = tk.Toplevel(root)
            popup.title("图片预览")
            popup.geometry("800x600")  # 设置弹窗初始大小
            
            # 加载并显示图片
            image = Image.open(self.image_path)
            
            # 按比例缩放图片以适应窗口（最大800x600）
            image.thumbnail((780, 580))  # 留一些边距
            photo = ImageTk.PhotoImage(image)
            
            # 显示图片的标签
            img_label = ttk.Label(popup, image=photo)
            img_label.image = photo  # 保持引用，防止被垃圾回收
            img_label.pack(padx=10, pady=10)
            
            # 添加图片信息标签
            info_frame = ttk.Frame(popup)
            info_frame.pack(fill=tk.X, padx=10, pady=5)
            
            ttk.Label(
                info_frame, 
                text=f"图片: {os.path.basename(self.image_path)}"
            ).pack(side=tk.LEFT)
            
            ttk.Label(
                info_frame, 
                text=f"尺寸: {image.size[0]}x{image.size[1]}"
            ).pack(side=tk.RIGHT)
            
        except Exception as e:
            messagebox.showerror("加载失败", f"无法加载图片：\n{str(e)}")
        