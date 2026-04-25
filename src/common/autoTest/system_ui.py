import os
import sys
import time
import datetime
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import webbrowser
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import platform
import ctypes
import pandas as pd
import openpyxl as xl
from pathlib import Path
from common.autoTest.sUI_home.autoTest_system_ui_home import HOME_WELCOME
from common.autoTest.sUI_execute_test.aTs_get_target_script import GET_TARGET_SCRIPT
from common.autoTest.sUI_execute_test.aTs_show_log import PrintToTextApp
from common.autoTest.sUI_show_result.aTs_show_current_result import SHOW_CURRENT_RESULT
from common.autoTest.sUI_generate_report.aTs_show_report_preview import ReportPreview
from common.testReport.report import REPORT
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from common.autoTest.sUI_help_view.aTs_show_help import SHOW_HELP
from common.autoTest.sUI_home.aTs_quick_command import QUICK_COMMAND
from common.autoTest.sUI_Parameter.aTs_read_excel_parameter import READ_EXCEL_PARAMETER
from common.autoTest.sUI_database.aTs_database import DATABASE
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG
from common.autoTest.sUI_database.aTs_ATE import ATE_REQUEST
from common.autoTest.sUI_generate_report.aTs_show_factory_inspection_view import SHOW_FACT_INS
from common.autoTest.sUI_generate_report.aTs_show_spec_view import SHOW_SPEC_VIEW

BTN_STATUS = 'disabled'

# True: 显示RDI窗口，调试用
# False: 不显示RDI窗口，正常用
IS_DISPLAY_RDI_CMD = True

# True: 测试板,用于调试代码，固定UID；
# False: 非测试板，正常流程
is_test_board = False
is_test_board_uid = "TESTVOA20260420"

# True: ITLA测试用，需要与ATE进行交互；
# False: 非ITLA测试用，自制设备部门使用，正常流程
is_itla_use_ate = False
# 如果已经登录，则不用再次进行登录验证
is_ate_already_login = False

class AutomatedTestingUI():
    def __init__(self, root):
        # self._vt = VT()
        self.root = root
        self.root.title("自动化测试平台 -- 智能装备部")
        self.root.geometry("1500x900")
        self.root.resizable(True, True)
        # 让窗口居中显示
        self.center_window(self.root)

        self.db = DATABASE()
        
        # 设置主题
        self.style = ttkb.Style(theme="flatly")    
        
        # 确保中文显示正常
        if platform.system() == "Windows":
            default_font = ("Microsoft YaHei UI", 10)
        else:
            default_font = ("SimHei", 10)
            
        self.style.configure('.', font=default_font)
        # 未选中时的按钮样式
        self.style.configure("TButton", 
                             background="#687783", 
                             foreground="white")  #字体颜色
        # 选中时的按钮样式
        self.style.configure("Selected.TButton", 
                             background="#1E3D5D", 
                             foreground="white")

        # 记录当前选中的菜单项
        self.current_menu = None
        
        # 创建主框架
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill=BOTH, expand=True)
        
        # 创建左侧导航栏
        self.sidebar_frame = ttk.Frame(self.main_frame, width=200)
        self.sidebar_frame.pack(side=LEFT, fill=Y)
        self.sidebar_frame.pack_propagate(False)

        # 按钮组4 主页  测试执行  结果分析  报告生成  出厂检验  系统设置  帮助
        self.button_group_4 = []
        

        # 按钮组5： 刷新信息 选择设备 执行脚本
        self.button_group_5 = []
        
        # # 插入公司logo图片
        self.logo_frame = ttk.Frame(self.sidebar_frame, height=50)
        self.logo_frame.pack(fill=X, pady=(10, 20))
        self.logo_frame.pack_propagate(False)
        # # 加载并显示图片（添加异常处理）
        try:
            # 获取当前文件路径
            current_dir = os.path.dirname(os.path.abspath(__file__))
            target_keyword = "RDI-V8.5.8.1"
            # 初始化目标路径
            target_root_path = None
            # 最大遍历层数
            max_level = 10
            current_path = os.path.abspath(current_dir)

            for level in range(max_level):
                if os.path.basename(current_path) == target_keyword:
                    target_root_path = current_path
                    break
                # 获取上一级目录
                parent_path = os.path.dirname(current_path)
                
                # 如果已经到根目录（无法再向上），终止循环
                if parent_path == current_path:
                    break

                # 更新当前路径为父目录，继续下一次循环
                current_path = parent_path
            logo_path = target_root_path + "/" + "log/TEST/LOGO/LOGO.png"
            icon_path = target_root_path + "/" + "log/TEST/LOGO/ICON.png"
            self.logo_photo = tk.PhotoImage(file=logo_path)  # 作为类属性保存，防止引用丢失
            
            # 创建图片标签
            self.logo_label = ttk.Label(self.logo_frame, image=self.logo_photo)
            self.logo_label.pack(expand=True)
            self.logo_label.bind("<Button-1>", lambda e: self.open_website())  
                   
        except Exception as e:
            # 图片加载失败时显示文本备用
            print(f"图片加载失败: {e}")
            self.logo_label = ttk.Label(
                self.logo_frame, 
                text="德科立.菁锐\n自动化测试平台", 
                font=("SimHei", 14, "bold"),
                justify=CENTER
            )
            self.logo_label.pack(expand=True)
            self.logo_label.bind("<Button-1>", lambda e: self.open_website())
        
        # 创建主内容区域
        self.content_frame = ttk.Frame(self.main_frame)
        self.content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        # 创建主视图区域
        self.view_frame = ttk.Frame(self.content_frame)
        self.view_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        # 配置主视图网格权重
        self.view_frame.grid_rowconfigure(0, weight=0)  # 标题行
        self.view_frame.grid_rowconfigure(1, weight=0)  # 设备信息行
        self.view_frame.grid_rowconfigure(2, weight=0)  # 中间按钮行
        self.view_frame.grid_rowconfigure(3, weight=0)  # 测试记录行
        self.view_frame.grid_rowconfigure(4, weight=0)  # 底部按钮行
        self.view_frame.grid_rowconfigure(5, weight=0)
        self.view_frame.grid_columnconfigure(0, weight=1)
        # self.view_frame.grid_columnconfigure(1, weight=0)
        

        # 创建状态栏
        self.status_frame = ttk.Frame(self.content_frame, height=20)
        self.status_frame.pack(fill=X)
        self.status_frame.pack_propagate(False)

        # 创建导航菜单
        self.create_navigation_menu()
        
        # 创建页脚
        self.footer_frame = ttk.Frame(root, height=30)
        self.footer_frame.pack(side=BOTTOM, fill=X)
        self.footer_frame.pack_propagate(False)
        
        # 页脚文本
        footer_text = "德科立.菁锐 Copyright © 2025 成都市德科立菁锐光电子 002-000-001"
        self.footer_label = ttk.Label(
            self.footer_frame, 
            text=footer_text, 
            font=("SimHei", 9)
        )
        self.footer_label.pack(expand=True)
        self.footer_label.bind("<Button-1>", lambda e: self.open_website())
        
        # 存储当前视图
        self.current_view = None
    # 创建左侧导航菜单
    def create_navigation_menu(self):
        # 菜单列表
        menu_items = [
            {"text": "主页", "icon": "🏠",  "command": lambda: self.select_menu("main")},
            {"text": "测试执行", "icon": "📌", "command": lambda: self.select_menu("test_execution")},
            {"text": "结果分析", "icon": "📊", "command": lambda: self.select_menu("result_analysis")},
            {"text": "报告生成", "icon": "📝", "command": lambda: self.select_menu("report_generation")},
            {"text": "SPEC报告", "icon": "📄", "command": lambda: self.select_menu("spec_report")},
            {"text": "出厂检验", "icon": "📄", "command": lambda: self.select_menu("factory_inspection")},
            {"text": "系统设置", "icon": "⚙️", "command": lambda: self.select_menu("settings")},
            {"text": "帮助", "icon": "❓", "command":  lambda: self.select_menu("help")}
        ]
        self.menu_buttons = {}

        # 创建菜单按钮
        for item in menu_items:
            self.btn = ttk.Button(
                self.sidebar_frame,
                text=f"{item['icon']} {item['text']}",
                command=item["command"],
                width=20,
                style="TButton",

            )
            self.btn.pack(fill=X, padx=10, pady=5, anchor=W)
            self.menu_buttons[item["text"]] = self.btn
            self.button_group_4.append(self.btn)
        # 默认选中主页
        self.select_menu("main")

    # 导航菜单选项样式
    def select_menu(self, menu_name):
        # 重置所有菜单项样式
        for name, btn in self.menu_buttons.items():
            btn.configure(style="TButton")
        
        # 设置当前选中项样式并显示对应内容
        if menu_name == "main":
            self.menu_buttons["主页"].configure(style="Selected.TButton")
            self.show_main_view()
        elif menu_name == "test_execution":
            self.menu_buttons["测试执行"].configure(style="Selected.TButton")
            self.show_test_execution_view(self.target_exe_script)
        elif menu_name == "result_analysis":
            self.menu_buttons["结果分析"].configure(style="Selected.TButton")
            try:
                self.show_result_analysis_view()
            except Exception as e:
                print(e)
                messagebox.showerror("前置条件错误", f"无测试数据，无法显示结果分析页，请先执行测试流程！")
        elif menu_name == "report_generation":
            self.menu_buttons["报告生成"].configure(style="Selected.TButton")
            self.show_report_generation_view()
        elif menu_name == "spec_report":
            self.menu_buttons["SPEC报告"].configure(style="Selected.TButton")
            self.show_spec_check_view()
        elif menu_name == "factory_inspection":
            self.menu_buttons["出厂检验"].configure(style="Selected.TButton")
            self.show_factory_inspection_view()
        elif menu_name == "settings":
            self.menu_buttons["系统设置"].configure(style="Selected.TButton") # 
            self.show_settings_view()
        elif menu_name == "help":
            self.menu_buttons["帮助"].configure(style="Selected.TButton")
            self.show_help_view()
        
        self.current_menu = menu_name
    
    # 清除当前视图
    def clear_view_frame(self):
        for widget in self.view_frame.winfo_children():
            widget.destroy()
    
    # 显示主界面
    def show_main_view(self):
        self.clear_view_frame()
        self.current_view = "main"

        # 留存设备信息
        self.target_device = ""
        self.target_device_UID = ""

        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()

        # 创建欢迎标签
        self.show_welcome_title(self.view_frame)
        self.home_to_select_device = HOME_WELCOME()
        # 欢迎信息
        self.device_status_info()
        # 展示测试记录
        self.ui_generate_report = REPORT()
        self.show_history()
        # 快捷指令
        self.quick_command()
          
    # 显示测试用例管理界面  产品类型--测试用例
    def show_test_case_view(self):
        self.clear_view_frame()
        self.current_view = "test_case"
        # 读取本地测试用例文件
        self.current_test_case_file = r"D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST\TEST_CASE_MANAGER\test_case_list.xlsx"
        # 存储当前加载的文件路径
        self.read_case_file_path = r"D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST\TEST_CASE_MANAGER"
        
        # 创建标题
        title_label = ttk.Label(
            self.view_frame, 
            text="测试用例管理", 
            font=("SimHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 创建工具栏
        toolbar_frame = ttk.Frame(self.view_frame)
        toolbar_frame.pack(fill=X, padx=10, pady=5)
        
        # 搜索框
        search_frame = ttk.Frame(toolbar_frame)
        search_frame.pack(side=LEFT, padx=5)
        
        search_label = ttk.Label(search_frame, text="分类搜索:")
        search_label.pack(side=LEFT, padx=5)
        # 一级分类  二级分类  型号
        # 创建带有占位符的搜索框
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, width=30, textvariable=self.search_var)
        search_entry.pack(side=LEFT, padx=5)
        
        # 设置占位符文本
        self.set_search_placeholder(search_entry)
        
        # 绑定焦点事件处理占位符显示
        search_entry.bind("<FocusIn>", lambda e: self.clear_search_placeholder(e, search_entry))
        search_entry.bind("<FocusOut>", lambda e: self.set_search_placeholder(search_entry))
        
        
        search_btn = ttk.Button(search_frame, text="搜索", width=10, command=lambda:self.search_test_case())
        search_btn.pack(side=LEFT, padx=5)
        
        # 按钮组
        btn_frame = ttk.Frame(toolbar_frame)
        btn_frame.pack(side=RIGHT, padx=5)
        
        add_btn = ttk.Button(btn_frame, text="新建", width=10, command=lambda:self.create_new_test_case_open_dialog())
        add_btn.pack(side=LEFT, padx=5)
        
        edit_btn = ttk.Button(btn_frame, text="编辑", width=10, command=lambda:self.edit_test_case_open_dialog())
        edit_btn.pack(side=LEFT, padx=5)
        
        delete_btn = ttk.Button(btn_frame, text="删除", width=10, command=lambda:self.delete_test_case())
        delete_btn.pack(side=LEFT, padx=5)
        
        # 创建产品分类表格
        columns = ("classLevel1", "classLevel2", "deviceName", "model", "code", "firmware", "description")
        tree_frame = ttk.Frame(self.view_frame)
        tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        self.test_case_tree = ttk.Treeview(tree_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.test_case_tree.heading("classLevel1", text="一级分类")
        self.test_case_tree.heading("classLevel2", text="二级分类")
        self.test_case_tree.heading("deviceName", text="名称")
        self.test_case_tree.heading("model", text="型号")
        self.test_case_tree.heading("code", text="成品代码")
        self.test_case_tree.heading("firmware", text="F/W")
        self.test_case_tree.heading("description", text="描述")
        
        
        # 设置列宽
        self.test_case_tree.column("classLevel1", width=60, anchor=CENTER)
        self.test_case_tree.column("classLevel2", width=60, anchor=CENTER)
        self.test_case_tree.column("deviceName", width=60, anchor=CENTER)
        self.test_case_tree.column("model", width=80, anchor=CENTER)
        self.test_case_tree.column("firmware", width=80, anchor=CENTER)
        self.test_case_tree.column("code", width=80, anchor=CENTER)
        self.test_case_tree.column("description", width=120, anchor=CENTER)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.test_case_tree.yview)
        self.test_case_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.test_case_tree.pack(fill=BOTH, expand=True)

        # 刷新状态提示
        self.test_case_status = ttk.Label(
            self.view_frame, 
            text="请选择一个Excel文件导入测试用例", 
            font=("SimHei", 10)
        )
        self.test_case_status.pack(pady=10)
        refresh_btn = ttk.Button(btn_frame, text="刷新", width=10,command=lambda: self.refresh_test_case_view(self.current_test_case_file))
        refresh_btn.pack(side=LEFT, padx=5)

        self.load_test_case_data(self.current_test_case_file)
    
    # 显示测试执行界面
    def show_test_execution_view(self,target_exe_script):
        # 测试执行前，先进行PN匹配，PN匹配上则查询物料代码
        # part_number = "None"
        # dut_item_code = None
        if is_itla_use_ate == True:
            (self.part_number,self.dut_item_code) = self.pn_and_item_code_match()
            if(self.part_number == None):
                return False
        self.clear_view_frame()
        self.current_view = "test_execution"
        self.menu_buttons["测试执行"].configure(style="Selected.TButton")
        self.current_menu = "test_execution"
        # 下载选择的脚本到本地
        if target_exe_script: 
            self.db.download_script(target_exe_script)  
        self.target_script() # 脚本下载后，无法执行最新的脚本  待解决BUG

        # 创建标题
        title_label = ttk.Label(
            self.view_frame, 
            text="测试执行", 
            font=("SimHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 创建测试配置区域
        config_frame = ttk.LabelFrame(self.view_frame, text="测试详情")
        config_frame.pack(fill=X, padx=10, pady=5)
        
        # 测试环境选择
        env_frame = ttk.Frame(config_frame)
        env_frame.pack(fill=X, padx=10, pady=5)
        
        env_label = ttk.Label(env_frame, text="待测试设备:")
        env_label.pack(side=LEFT, padx=5)
        waiting_test_device_combobox_content = self.get_waiting_test_device_name()
        self.waiting_t_device = tk.StringVar(value=waiting_test_device_combobox_content)
        env_combobox = ttk.Entry(env_frame, textvariable=self.waiting_t_device,width=30,state="readonly")
        env_combobox.pack(side=LEFT, padx=5)

        # 产品代码
        if is_itla_use_ate == True:
            item_code_label = ttk.Label(env_frame, text="产品代码:")
            item_code_label.pack(side=LEFT, padx=5) 
            item_code_var = tk.StringVar(value=self.dut_item_code)
            item_code_entry = ttk.Entry(env_frame, textvariable=item_code_var,width=30,state="readonly") 
            item_code_entry.pack(side=LEFT, padx=5)
        
        # 测试类型选择
        type_frame = ttk.Frame(config_frame)
        type_frame.pack(fill=X, padx=10, pady=5)
        
        type_label = ttk.Label(type_frame, text="测试类型:")
        type_label.pack(side=LEFT, padx=5)
        
        type_combobox = ttk.Combobox(type_frame, values=["校准", "校验", "校准+校验"], state="readonly", width=30)
        type_combobox.pack(side=LEFT, padx=5)
        type_combobox.current(2)  # 默认“校准+校验”

        # 产品型号
        if is_itla_use_ate == True:
            item_pn_label = ttk.Label(type_frame, text="产品型号:")
            item_pn_label.pack(side=LEFT, padx=5) 
            part_number_var = tk.StringVar(value=self.part_number)
            item_pn_entry = ttk.Entry(type_frame, textvariable=part_number_var,width=30,state="readonly")  
            item_pn_entry.pack(side=LEFT, padx=5) 

        
        # 测试用例选择
        case_frame = ttk.Frame(config_frame)
        case_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        case_label = ttk.Label(case_frame, text="测试用例列表")
        case_label.pack(anchor=W, padx=5)
        
        columns = ("id", "tittle", "switch", "priority", "condition", "method", "module", "expectation", "description")
        case_tree = ttk.Treeview(case_frame, columns=columns, show="headings", selectmode="extended")

        # 设置列标题
        case_tree.heading("id", text="用例ID")
        case_tree.heading("tittle", text="用例标题")
        case_tree.heading("switch", text="测试开启")
        case_tree.heading("priority", text="用例级别")
        case_tree.heading("condition", text="测试条件")
        case_tree.heading("method", text="测试方法")
        case_tree.heading("module", text="所属模块")
        case_tree.heading("expectation", text="预期结果")
        case_tree.heading("description", text="用例描述")
        
        # 设置列宽
        case_tree.column("id", width=80, anchor=CENTER)
        case_tree.column("tittle", width=80, anchor=CENTER)
        case_tree.column("switch", width=80, anchor=CENTER)
        case_tree.column("priority", width=80, anchor=CENTER)
        case_tree.column("condition", width=80, anchor=CENTER)
        case_tree.column("method", width=80, anchor=CENTER)
        case_tree.column("module", width=80, anchor=CENTER)
        case_tree.column("expectation", width=80, anchor=CENTER)
        case_tree.column("description", width=80, anchor=CENTER)
        
        get_file = self.get_file
        
        # 添加示例数据
        self.test_cases = []
        self.test_cases = GET_TARGET_SCRIPT().read_local_test_case_file(get_file,case_tree,case_label)
        # 通过读取测试用例文件，获取测试用例数据
        
        # 添加滚动条
        case_scrollbar = ttk.Scrollbar(case_frame, orient="vertical", command=case_tree.yview)
        case_tree.configure(yscroll=case_scrollbar.set)
        case_scrollbar.pack(side=RIGHT, fill=Y)
        case_tree.pack(fill=BOTH, expand=True)
        
        # 全选/取消全选按钮
        select_frame = ttk.Frame(config_frame)
        select_frame.pack(fill=X, padx=10, pady=5)

        self.deselect_all_btn = ttk.Button(select_frame, text="取消全开", command=lambda:GET_TARGET_SCRIPT().all_run_case_btn(case_tree,get_file,0),width=7 ) # state=BTN_STATUS
        self.deselect_all_btn.pack(side=RIGHT, padx=2)
        
        self.select_all_btn = ttk.Button(select_frame, text="全部开启", command=lambda:GET_TARGET_SCRIPT().all_run_case_btn(case_tree,get_file,1), width=7) # state=BTN_STATUS
        self.select_all_btn.pack(side=RIGHT, padx=2)

        self.refresh_all_btn = ttk.Button(select_frame, text="刷新", command=lambda:self.refresh_execute_test_case_list(case_tree), width=7)
        self.refresh_all_btn.pack(side=RIGHT, padx=2)
        read_params = READ_EXCEL_PARAMETER()
        self.parameter_change_btn = ttk.Button(select_frame, text="参数", width=7, command=lambda:read_params.read_parameter(self.view_frame,get_file))
        self.parameter_change_btn.pack(side=LEFT, padx=2)

        self.edit_selected_btn = ttk.Button(select_frame, text="编辑", command=lambda:self.edit_selected_row(case_tree),width=7)
        self.edit_selected_btn.pack(side=LEFT, padx=2)
        # 展示设备之间需要如何连接
        # connection_display_frame = ttk.Frame(select_frame)
        # connection_display_frame.pack(fill=X, padx=10, pady=5)
        get_project_name = waiting_test_device_combobox_content.split('_', 1)[0]  # 截取第一个下划线之前的字符
        get_script_name = self.script_var.get()
        self.show_connection_btn = ttk.Button(select_frame, text="仪器连接图", width=8,command=lambda: self.getSelected.show_connect(get_project_name,select_frame,get_script_name))
        self.show_connection_btn.pack(side=LEFT, padx=2)
        
        # 创建执行区域
        execute_frame = ttk.LabelFrame(self.view_frame, text="测试执行")
        execute_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)

                
        # 执行控制按钮
        control_frame = ttk.Frame(execute_frame)
        control_frame.pack(fill=X, padx=10, pady=5)

        # 测试日志
        log_frame = ttk.Frame(execute_frame)
        log_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)

        log_label = ttk.Label(log_frame, text="测试日志:")
        log_label.pack(anchor=W, padx=5)

        log_text = scrolledtext.ScrolledText(
            log_frame, 
            height=15,
            wrap=tk.WORD,
            bg="#f8f8f8",  # 浅灰色背景
            state="disabled",
            )
        log_text.pack(fill=BOTH, expand=True)
        

        # 初始化PrintToTextApp实列
        self.print_app = PrintToTextApp(self.root, log_text)
        self.print_app.get_text_area(log_text)
        # 开始按钮回调函数
        def exe_func():
            self.ui_generate_report.exchange_result_state(self.show_result_display)
            self.start_execute_script()
            
        def start_command():
             # 更新按钮状态
            self.print_app.set_button_group_state(self.button_group_1, False)
            self.print_app.set_button_group_state(self.button_group_3, False)
            self.print_app.set_button_group_state(self.button_group_2, True)
            self.print_app.set_button_group_state(self.button_group_4, False) 
            self.print_app.set_button_group_state(self.button_group_5, False)
            self.set_result_state(self.show_result_display,"TESTING")
            self.print_app.run_in_thread(exe_func)

        # 暂停/继续按钮回调
        def pause_resume_func():
            is_paused = self.print_app.pause_resume()
            if is_paused:
                self.pause_btn.config(text="继续")
            else:
                self.pause_btn.config(text="暂停")

        # 停止按钮回调
        def stop_func():
            self.print_app.stop()
            # 重置按钮状态
            self.print_app.set_button_group_state(self.button_group_1, True)
            self.print_app.set_button_group_state(self.button_group_3, True)
            self.print_app.set_button_group_state(self.button_group_2, False)
            self.print_app.set_button_group_state(self.button_group_4, True)
            self.print_app.set_button_group_state(self.button_group_5, True)
            
            self.pause_btn.config(state=DISABLED, text="暂停")
            

            
        self.run_btn = ttk.Button(control_frame, text="开始", width=10, style="Success.TButton", command=start_command) # 将要执行的脚本放到子线程中运行，可以实时刷新输出到“测试日志”文本框中
        self.run_btn.pack(side=LEFT, padx=5)
        
        self.pause_btn = ttk.Button(control_frame, text="暂停", width=10, state=DISABLED) # command = pause_resume_func
        self.pause_btn.pack(side=LEFT, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="停止", width=10, state=DISABLED)  # , command=stop_func
        self.stop_btn.pack(side=LEFT, padx=5)
        
        # 测试进度条
        progress_frame = ttk.Frame(execute_frame)
        progress_frame.pack(fill=X, padx=5, pady=5)          

        self.clear_btn = ttk.Button(log_frame, text="清空日志", command=lambda: self.print_app.clear_output(log_text), width=7)
        self.clear_btn.pack(side=RIGHT, padx=5, pady=5)
        
        save_btn = ttk.Button(log_frame, text="保存日志", command=lambda: self.print_app.save_output(get_project_name), width=7)
        save_btn.pack(side=RIGHT, padx=5, pady=5)

        self.show_result_btn = ttk.Button(log_frame, text="测试结果", command=lambda: self.select_menu("result_analysis"), width=7)
        self.show_result_btn.pack(side=LEFT, padx=5, pady=5)

        self.save_result_btn = ttk.Button(log_frame, text="报告生成", command=lambda: self.select_menu("report_generation"), width=7)
        self.save_result_btn.pack(side=LEFT, padx=5, pady=5)

        progress_label = ttk.Label(log_frame, text="测试进度:")
        progress_label.pack(side=LEFT, padx=5)
        
        progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(log_frame, variable=progress_var, length=200)
        progress_bar.pack(side=LEFT, padx=5)
        
        progress_value_label = ttk.Label(log_frame, text="0%")
        progress_value_label.pack(side=LEFT, padx=5)

        show_result_label = ttk.Label(log_frame, text="测试结果:")
        show_result_label.pack(side=LEFT, padx=5)
        self.show_result_display = ttk.Label(log_frame, 
                                        text="",
                                        borderwidth=2,  # 边框
                                        relief="solid",  # 边框样式
                                        width=10,  # 宽度（字符数） PASS FAIL 
                                        anchor=tk.CENTER  # 文本在标签控件中的位置（单/多行文本题材均有效）
                                        )
        self.show_result_display.pack(side=LEFT, padx=5)
        self.set_result_state(self.show_result_display,"NotStarted")
        # 按钮分组
        # 按钮组1：开始
        self.button_group_1 = [self.run_btn]
        # 按钮组2：暂停  停止
        self.button_group_2 = [self.pause_btn, self.stop_btn]
        # 按钮组3：参数  编辑  仪器连接图  刷新  全选  取消全选  测试报告  报告生成  清空日志
        self.button_group_3 = [self.parameter_change_btn, 
                               self.edit_selected_btn, 
                               self.show_connection_btn, 
                               self.refresh_all_btn, 
                               self.select_all_btn, 
                               self.deselect_all_btn, 
                               self.show_result_btn, 
                               self.save_result_btn, 
                               self.clear_btn
                               ]

    # 通过ATE进行PN匹配
    def pn_and_item_code_match(self):
        # 先读取PCB板本地SN
        # itla_pcb_PN = "WXTRPGCNS6L31"  
        # itla_pcb_SN = "WX87238000030" 
        itla_pcb_PN = self.home_to_select_device.get_itla_pcb_pn()
        itla_pcb_SN = self.home_to_select_device.get_itla_pcb_sn()

        print("ATE-ITLA-PCB-PN: %s \n" % itla_pcb_PN, end='')
        print("ATE-ITLA-PCB-SN: %s \n" % itla_pcb_SN, end='')

        # 发送WIP信息请求
        ate_wip_info = self.itla_ate.send_wip_info_request(itla_pcb_SN)
        self.ate_pcb_pn = ate_wip_info['part_number']
        self.ate_pcb_item_code = ate_wip_info['item_code']

        # print("ATE-PCB-PN: %s \n" % ate_pcb_pn, end='')
        # print("ATE-PCB-Item-Code: %s \n" % ate_pcb_item_code, end='')
        self.itla_ate.transmit_params()

        if itla_pcb_PN != self.ate_pcb_pn:
            messagebox.showwarning("AT-ATE-WIP-提示", "PCB PN不匹配！, 无法执行后续流程")
            return (None,None)
        else:
            return (self.ate_pcb_pn,self.ate_pcb_item_code)

    # 单独对“测试执行”页的“测试结果”进行逻辑处理  self.set_result_state(show_result_display,"PASS")
    def set_result_state(self,display_label,state):
        # 定义三种状态样式配置
        self.display_styles = {
            "PASS": {
                "bg": "#28a745",  # 绿色
                "fg": "white",    # 白色文字
                "text": "PASS"
            },
            "FAIL": {
                "bg": "#dc3545",  # 红色
                "fg": "white",
                "text": "FAIL"
            },
            "TESTING": {
                "bg": "#FFD767",
                "fg": "white",
                "text": "TESTING"
            },
            "NotStarted":{
                "bg": "#687783",  # 蓝色
                "fg": "white",
                "text": "NotStarted"
            }
        }
        show_result_config = self.display_styles[state]
        display_label.config(
            text=show_result_config["text"],
            background=show_result_config["bg"],
            foreground=show_result_config["fg"],
            font=("SimHei", 10, "bold"),  # 加粗字体，支持中文
            padding=(10, 2)  # 内边距（左右10px，上下2px），避免文字贴边
        )
        
    # 显示结果分析界面
    def show_result_analysis_view(self):
        try:
            self.clear_view_frame()
            self.current_view = "result_analysis"
            # 恢复print输出 解除重定向
            restore_show_window = PrintToTextApp(self.root, None)
            restore_show_window.restore_redirect()
            
            # 创建标题
            title_label = ttk.Label(
                self.view_frame, 
                text="结果分析", 
                font=("SimHei", 16, "bold")
            )
            title_label.pack(pady=10)
            
            # 创建工具栏
            toolbar_frame = ttk.Frame(self.view_frame)
            toolbar_frame.pack(fill=X, padx=10, pady=5)
            
            # 测试报告选择
            report_frame = ttk.Frame(toolbar_frame)
            report_frame.pack(side=LEFT, padx=5)
            
            report_label = ttk.Label(report_frame, text="报告文件:")
            report_label.pack(side=LEFT, padx=5)
            # 显示报告名称
            self.report_result_var = tk.StringVar(value=self.show_report_file_name())
            report_entry = ttk.Entry(report_frame, textvariable=self.report_result_var,width=44,state="readonly")
            report_entry.pack(side=LEFT, padx=5)
            
            # 按钮组
            btn_frame = ttk.Frame(toolbar_frame)
            btn_frame.pack(side=RIGHT, padx=5)
            
            # refresh_btn = ttk.Button(btn_frame, text="报告刷新", width=10)
            # refresh_btn.pack(side=LEFT, padx=5)
            
            export_btn = ttk.Button(btn_frame, text="报告生成",  command=lambda: self.select_menu("report_generation"), width=10)
            export_btn.pack(side=LEFT, padx=5)
            
            # 创建结果展示区域
            result_frame = ttk.Frame(self.view_frame)
            result_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
            
            # 创建统计信息面板
            stats_frame = ttk.LabelFrame(result_frame, text="测试统计")
            stats_frame.pack(fill=X, padx=5, pady=5)

            # 创建详细结果表格
            detail_frame = ttk.LabelFrame(result_frame, text="详细结果")
            detail_frame.pack(fill=BOTH, expand=True, padx=5, pady=5)
            
            columns = ("id", "name", "module", "status", "start_time", "end_time", "duration")
            tree = ttk.Treeview(detail_frame, columns=columns, show="headings")
            
            # 统计数据
            self.show_testing_statistics()
            # 添加示例数据
            data1 = self.show_detailed_data(tree)    # 用例ID 用例标题 所属模块
            data2 = self.show_single_test_result()   # 测试结果
            data3 = self.show_single_test_time()     # 单个用例执行时间  [开始时间，结束时间，时间差]
            stats_data = [
                {"label": "用例执行数量", "value": self.show_test_all_number, "color": "primary"},
                {"label": "用例跳过数量", "value": self.show_test_skip_number, "color": "warning"},
                {"label": "本次通过数量", "value": self.show_test_pass_number, "color": "success"},
                {"label": "本次失败数量", "value": self.show_test_fail_number, "color": "danger"},
                {"label": "本次通过率", "value": self.show_test_success_rate_src, "color": "info"},
                {"label": "执行测试时间", "value": self.show_test_time, "color": "secondary"}
            ]
            # 创建统计卡片
            for i, data in enumerate(stats_data):
                card = ttk.Frame(stats_frame, padding=10, relief="solid", borderwidth=1)
                card.grid(row=i//3, column=i%3, padx=10, pady=10, sticky="nsew")
                
                # 设置网格权重
                stats_frame.grid_rowconfigure(i//3, weight=1)
                stats_frame.grid_columnconfigure(i%3, weight=1)
                
                # 卡片内容
                label = ttk.Label(card, text=data["label"], font=("SimHei", 12))
                label.pack(pady=5)
                
                value = ttk.Label(card, text=data["value"], font=("SimHei", 16, "bold"), 
                                style=f"{data['color']}.TLabel")
                value.pack(pady=5)
            
            
            # 设置列标题
            tree.heading("id", text="用例ID")
            tree.heading("name", text="用例名称")
            tree.heading("module", text="所属模块")
            tree.heading("status", text="测试结果")
            tree.heading("start_time", text="开始时间")
            tree.heading("end_time", text="结束时间")
            tree.heading("duration", text="耗时")
            
            # 设置列宽
            tree.column("id", width=80, anchor=CENTER)
            tree.column("name", width=80, anchor=CENTER)
            tree.column("module", width=80, anchor=CENTER)
            tree.column("status", width=80, anchor=CENTER)
            tree.column("start_time", width=80, anchor=CENTER)
            tree.column("end_time", width=80, anchor=CENTER)
            tree.column("duration", width=80, anchor=CENTER)
            
            # 拼接数据
            test_results_combind = []
            for d1,d2,d3 in zip(data1,data2,data3):
                # d1是列表，直接扩展；d2是单个元素；d3是元组，转换为列表后扩展
                combined_item = d1 + [d2] + list(d3)
                test_results_combind.append(combined_item)

            for result in test_results_combind:
                tag = ""
                if result[3] == "PASS":
                    tag = "success"
                elif result[3] == "FAIL":
                    tag = "danger"
                elif result[3] == "SKIP":
                    tag = "warning"
                tree.insert("", "end", values=(*result,),tags=(tag,)) # 末尾的逗号，确保是元组形式
            
            # 设置行样式
            tree.tag_configure("success", foreground="green")
            tree.tag_configure("danger", foreground="red")
            tree.tag_configure("warning", foreground="orange")
            
            # 添加滚动条
            scrollbar = ttk.Scrollbar(detail_frame, orient="vertical", command=tree.yview)
            tree.configure(yscroll=scrollbar.set)
            scrollbar.pack(side=RIGHT, fill=Y)
            tree.pack(fill=BOTH, expand=True)
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
    # 显示报告生成界面
    def show_report_generation_view(self):
        self.clear_view_frame()
        self.current_view = "report_generation"
        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()
        
        # 创建标题
        title_label = ttk.Label(
            self.view_frame, 
            text="报告生成", 
            font=("SimHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 创建报告配置区域
        config_frame = ttk.LabelFrame(self.view_frame, text="报告配置")
        config_frame.pack(fill=X, padx=10, pady=5)
        
        # 报告类型选择
        type_frame = ttk.Frame(config_frame)
        type_frame.pack(fill=X, padx=10, pady=5)
        
        type_label = ttk.Label(type_frame, text="报告类型:")
        type_label.pack(side=LEFT, padx=5)
        
        type_combobox = ttk.Combobox(type_frame, values=["详细报告", "摘要报告"], width=20)   #, "趋势报告", "对比报告"
        type_combobox.pack(side=LEFT, padx=5)
        type_combobox.current(0)
        
        # 时间范围选择目前不用考虑
        # 展示报告名字  生成的文件名依据该名字命名
        save_report_name = self.show_report_file_name()
        self.g_save_report_name = save_report_name
        # 显示报告名称
        report_name_label = ttk.Label(type_frame, text="文件名称:")
        report_name_label.pack(side=LEFT, padx=5)
        self.report_name_var = tk.StringVar(value=save_report_name)
        report_name_entry = ttk.Entry(type_frame, textvariable=self.report_name_var,width=44,state="readonly")
        report_name_entry.pack(side=LEFT, padx=5)
        
        
        # 报告内容选择
        content_frame = ttk.Frame(config_frame)
        content_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        # 创建报告生成区域
        generate_frame = ttk.LabelFrame(self.view_frame, text="报告预览")
        generate_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        # 报告预览
        preview_frame = ttk.Frame(generate_frame)
        preview_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        

        
        # 报告预览区域
        preview_area = ttk.Frame(preview_frame, relief="solid", borderwidth=1, height=800)
        preview_area.pack(fill=BOTH, expand=True, pady=5)
        
        # 预览内容
        preview_text = ttk.Label(
            preview_area, 
            text="报告预览将显示在这里",
            justify=LEFT,
            anchor=NW,
            padding=10
        )
        preview_text.pack(fill=BOTH, expand=True)
        
        # 生成按钮
        button_frame = ttk.Frame(generate_frame)
        button_frame.pack(fill=X, padx=10, pady=5)

        workbook = xl.Workbook()
        if 'Sheet' in workbook.sheetnames:
            workbook.remove(workbook['Sheet']) # 删除默认的Sheet
        self.get_report_gen_params()
        self.ui_generate_report.reportTestCaseStatus(self.show_test_all_number, self.show_test_pass_number, self.show_test_fail_number, self.show_test_skip_number)
        
        pre_show = ReportPreview()
        
        # 获取测试报告存放位置
        current_exe_file_path = Path(__file__).resolve().parent # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\common\autoTest\sUI_home
        src_dir = current_exe_file_path.parents[2]  # 向上导航3级
        no_xlsx_save_report_name = os.path.splitext(save_report_name)[0]
        file_up_one_level_name = str(no_xlsx_save_report_name.split("_")[0])
        log_dir = str(src_dir / 'log' / 'TEST' / file_up_one_level_name / no_xlsx_save_report_name)
        preview_btn = ttk.Button(button_frame, text="报告预览", command=lambda:pre_show.show_excel_as_image(preview_area,log_dir,save_report_name), width=15)
        preview_btn.pack(side=RIGHT, padx=5)
        generate_btn = ttk.Button(
            button_frame, 
            text="生成报告", 
            command=lambda:self.ui_generate_report.reportFile(
                wb=workbook,
                flieName=self.gen_file_name,
                toTestDrivcePN=self.gen_device_PN,
                toTestDrivceSN=self.gen_device_SN,
                toTestDriveName=self.get_waiting_test_device_name(),
                toTestVD=self.gen_vendor_name,
                toTaskName=self.gen_task_name,
                toTestTime=self.gen_record_time,
                toTestNum=self.gen_test_case_num,
                toTestUser=self.gen_tester_name,
                toTestProjecName=self.get_report_script_name,
                toDeviceType=file_up_one_level_name
                ), 
            width=15)
        generate_btn.pack(side=RIGHT, padx=5)
  
    # 显示SPEC检查页面
    def show_spec_check_view(self):
        # 显示SPEC检验报告UI  按照文档  读取
        self.clear_view_frame()
        self.current_view = "spec_report"
        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()

        s_spec_chk_view = SHOW_SPEC_VIEW()
        s_spec_chk_view.show_spec_view(self.view_frame)

    # 显示出厂检验页面
    def show_factory_inspection_view(self):
        # 显示出厂检验UI  按照文档  读取
        self.clear_view_frame()
        self.current_view = "factory_inspection"
        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()
        
        s_fact_ins_view = SHOW_FACT_INS()
        # 通过获取报告名称   进而通过下划线得到设备PN和SN
        document_name_value=self.show_report_file_name()
        if document_name_value:
            # 移除文件扩展名
            file_name_without_ext = document_name_value.rsplit('.', 1)[0] if '.' in document_name_value else document_name_value
            # 按下划线分割
            parts = file_name_without_ext.split('_')
            if len(parts) >= 2:
                equipment_pn = parts[0]  # 获取设备型号
                equipment_sn = parts[1]  # 获取设备编号
        s_fact_ins_view.factory_inspection_view(self.view_frame,equipment_pn,equipment_sn,"")
    # 显示设置界面
    def show_settings_view(self): 
        self.clear_view_frame()
        self.current_view = "settings"
        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()
        
        # 创建标题
        title_label = ttk.Label(
            self.view_frame, 
            text="系统设置", 
            font=("SimHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 创建设置选项卡
        notebook = ttk.Notebook(self.view_frame)
        notebook.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        # 常规设置选项卡
        general_frame = ttk.Frame(notebook)
        notebook.add(general_frame, text="常规设置")
        
        # 数据库设置选项卡
        db_frame = ttk.Frame(notebook)
        notebook.add(db_frame, text="数据库设置")
        
        # 邮件设置选项卡
        email_frame = ttk.Frame(notebook)
        notebook.add(email_frame, text="邮件设置")
        
        # 测试环境设置选项卡
        env_frame = ttk.Frame(notebook)
        notebook.add(env_frame, text="测试环境设置")
        
        # 插件设置选项卡
        plugin_frame = ttk.Frame(notebook)
        notebook.add(plugin_frame, text="插件设置")
        
        # 常规设置内容
        # 项目名称
        project_frame = ttk.Frame(general_frame)
        project_frame.pack(fill=X, padx=20, pady=10)
        
        project_label = ttk.Label(project_frame, text="项目名称:")
        project_label.pack(side=LEFT, padx=5, pady=5)
        
        project_entry = ttk.Entry(project_frame, width=50)
        project_entry.pack(side=LEFT, padx=5, pady=5)
        project_entry.insert(0, "德科立自动化测试项目")
        
        # 版本号
        version_frame = ttk.Frame(general_frame)
        version_frame.pack(fill=X, padx=20, pady=10)
        
        version_label = ttk.Label(version_frame, text="版本号:")
        version_label.pack(side=LEFT, padx=5, pady=5)
        
        version_entry = ttk.Entry(version_frame, width=20)
        version_entry.pack(side=LEFT, padx=5, pady=5)
        version_entry.insert(0, "1.0.0")
        
        # 自动保存
        autosave_frame = ttk.Frame(general_frame)
        autosave_frame.pack(fill=X, padx=20, pady=10)
        
        autosave_label = ttk.Label(autosave_frame, text="自动保存:")
        autosave_label.pack(side=LEFT, padx=5, pady=5)
        
        autosave_var = tk.IntVar(value=1)
        autosave_checkbox = ttk.Checkbutton(autosave_frame, variable=autosave_var)
        autosave_checkbox.pack(side=LEFT, padx=5, pady=5)
        
        interval_label = ttk.Label(autosave_frame, text="间隔(分钟):")
        interval_label.pack(side=LEFT, padx=5, pady=5)
        
        interval_entry = ttk.Entry(autosave_frame, width=5)
        interval_entry.pack(side=LEFT, padx=5, pady=5)
        interval_entry.insert(0, "5")
        
        # 数据库设置内容
        # 数据库类型
        db_type_frame = ttk.Frame(db_frame)
        db_type_frame.pack(fill=X, padx=20, pady=10)
        
        db_type_label = ttk.Label(db_type_frame, text="数据库类型:")
        db_type_label.pack(side=LEFT, padx=5, pady=5)
        
        db_type_combobox = ttk.Combobox(db_type_frame, values=["MySQL", "SQLite", "PostgreSQL", "Oracle"], width=20)
        db_type_combobox.pack(side=LEFT, padx=5, pady=5)
        db_type_combobox.current(0)
        
        # 主机地址
        host_frame = ttk.Frame(db_frame)
        host_frame.pack(fill=X, padx=20, pady=10)
        
        host_label = ttk.Label(host_frame, text="主机地址:")
        host_label.pack(side=LEFT, padx=5, pady=5)
        
        host_entry = ttk.Entry(host_frame, width=30)
        host_entry.pack(side=LEFT, padx=5, pady=5)
        host_entry.insert(0, "localhost")
        
        # 端口
        port_frame = ttk.Frame(db_frame)
        port_frame.pack(fill=X, padx=20, pady=10)
        
        port_label = ttk.Label(port_frame, text="端口:")
        port_label.pack(side=LEFT, padx=5, pady=5)
        
        port_entry = ttk.Entry(port_frame, width=10)
        port_entry.pack(side=LEFT, padx=5, pady=5)
        port_entry.insert(0, "3306")
        
        # 用户名
        user_frame = ttk.Frame(db_frame)
        user_frame.pack(fill=X, padx=20, pady=10)
        
        user_label = ttk.Label(user_frame, text="用户名:")
        user_label.pack(side=LEFT, padx=5, pady=5)
        
        user_entry = ttk.Entry(user_frame, width=30)
        user_entry.pack(side=LEFT, padx=5, pady=5)
        user_entry.insert(0, "root")
        
        # 密码
        password_frame = ttk.Frame(db_frame)
        password_frame.pack(fill=X, padx=20, pady=10)
        
        password_label = ttk.Label(password_frame, text="密码:")
        password_label.pack(side=LEFT, padx=5, pady=5)
        
        password_entry = ttk.Entry(password_frame, width=30, show="*")
        password_entry.pack(side=LEFT, padx=5, pady=5)
        
        # 数据库名
        db_name_frame = ttk.Frame(db_frame)
        db_name_frame.pack(fill=X, padx=20, pady=10)
        
        db_name_label = ttk.Label(db_name_frame, text="数据库名:")
        db_name_label.pack(side=LEFT, padx=5, pady=5)
        
        db_name_entry = ttk.Entry(db_name_frame, width=30)
        db_name_entry.pack(side=LEFT, padx=5, pady=5)
        db_name_entry.insert(0, "test_automation")
        
        # 保存按钮
        button_frame = ttk.Frame(self.view_frame)
        button_frame.pack(fill=X, padx=10, pady=5)
        
        save_btn = ttk.Button(button_frame, text="保存设置", width=15, style="Success.TButton")
        save_btn.pack(side=RIGHT, padx=5)
        
        cancel_btn = ttk.Button(button_frame, text="取消", width=10)
        cancel_btn.pack(side=RIGHT, padx=5)
    # 显示帮助界面
    def show_help_view(self):
        self.clear_view_frame()
        self.current_view = "help"
        # 恢复print输出 解除重定向
        restore_show_window = PrintToTextApp(self.root, None)
        restore_show_window.restore_redirect()
        
        # 创建标题
        title_label = ttk.Label(
            self.view_frame, 
            text="帮助与支持", 
            font=("SimHei", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # 创建帮助内容区域
        help_frame = ttk.Frame(self.view_frame)
        help_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        # 创建帮助选项卡
        notebook = ttk.Notebook(help_frame)
        notebook.pack(fill=BOTH, expand=True)
        
        # 使用指南选项卡
        guide_frame = ttk.Frame(notebook)
        notebook.add(guide_frame, text="使用指南")
        
        # 常见问题选项卡
        faq_frame = ttk.Frame(notebook)
        notebook.add(faq_frame, text="常见问题")
        
        # 关于选项卡
        about_frame = ttk.Frame(notebook)
        notebook.add(about_frame, text="关于")
        
        current_dir = Path(__file__).resolve().parent
        src_dir = current_dir.parents[2]
        guide_files_path = str(src_dir / 'src' / 'project' / 'TEST' / 'HELP' / 'guide.txt')
        faq_files_path = str(src_dir / 'src' / 'project' / 'TEST' / 'HELP' / 'faq.txt')
        about_files_path = str(src_dir / 'src' / 'project' / 'TEST' / 'HELP' / 'about.txt')
        
        # 设置中文字体支持
        self.font_config = ("SimHei", 10)
        

        
        # 使用指南内容 文本显示区域
        # 垂直滚动条
        self._guide_vscrollbar = ttk.Scrollbar(guide_frame)
        self._guide_vscrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # 水平滚动条
        self._guide_hscrollbar = ttk.Scrollbar(guide_frame, orient=tk.HORIZONTAL)
        self._guide_hscrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.guide_widget = tk.Text(
            guide_frame,
            wrap=tk.NONE,  # 不自动换行，方便查看代码或表格类文本
            font=self.font_config,
            padx=10,
            pady=10,
            yscrollcommand=self._guide_vscrollbar.set,
            xscrollcommand=self._guide_hscrollbar.set
        )
        self.guide_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        guide_text = SHOW_HELP.read_and_display_file(self, self.guide_widget, guide_files_path)
        
        # 常见问题内容 文本显示区域
        # 垂直滚动条
        self._faq_vscrollbar = ttk.Scrollbar(faq_frame)
        self._faq_vscrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # 水平滚动条
        self._faq_hscrollbar = ttk.Scrollbar(faq_frame, orient=tk.HORIZONTAL)
        self._faq_hscrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.faq_widget = tk.Text(
            faq_frame,
            wrap=tk.NONE,  # 不自动换行，方便查看代码或表格类文本
            font=self.font_config,
            padx=10,
            pady=10,
            yscrollcommand=self._faq_vscrollbar.set,
            xscrollcommand=self._faq_hscrollbar.set
        )
        self.faq_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        faq_text = SHOW_HELP.read_and_display_file(self, self.faq_widget, faq_files_path)
        
        
        # 关于内容 文本显示区域
        # 垂直滚动条
        self._about_vscrollbar = ttk.Scrollbar(about_frame)
        self._about_vscrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        # 水平滚动条
        self._about_hscrollbar = ttk.Scrollbar(about_frame, orient=tk.HORIZONTAL)
        self._about_hscrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.about_widget = tk.Text(
            about_frame,
            wrap=tk.NONE,  # 不自动换行，方便查看代码或表格类文本
            font=self.font_config,
            padx=10,
            pady=10,
            yscrollcommand=self._about_vscrollbar.set,
            xscrollcommand=self._about_hscrollbar.set
        )
        self.about_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        about_text = SHOW_HELP.read_and_display_file(self, self.about_widget, about_files_path)
    

    # 打开公司网站
    def open_website(self):
        webbrowser.open("https://www.taclink.com/")

    # 测试运行时改为橙色
    def start_testing(self):
        self.status_label.config(text="测试中...", foreground="#ff8c00")

    # 测试完成后改为红色（失败）或绿色（成功）
    def test_completed(self, success=True):
        if success:
            self.status_label.config(text="测试成功", foreground="#008000")
        else:
            self.status_label.config(text="测试失败", foreground="#dc143c")

    # 窗口居中
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))

    # 首页欢迎标题
    def show_welcome_title(self,frame):
        # 欢迎信息
        welcome_label = ttk.Label(
            frame,
            text="欢迎使用自动化测试平台",
            font=("SimHei", 16, "bold")
        )
        welcome_label.grid(row=0, column=0, columnspan=2, pady=5, sticky="N")

######################################################################################################################

############################################主页展示相关#############################################################
    # 展示连接设备
    def device_status_info(self,get_device_name=None):
        self.target_flag = 0

        # 设备信息区域
        info_frame = ttk.Frame(self.view_frame)
        info_frame.grid(row=1, column=0, pady=10, sticky="ew")
        info_frame.grid_columnconfigure(0, weight=1)
        info_frame.grid_columnconfigure(1, weight=1)
        # 设备基础信息
        basic_info_frame = ttk.LabelFrame(
            info_frame, 
            text="设备基础信息", 
            relief="solid", 
            borderwidth=1,
            padding=10
        )
        ####################################################################################
        get_device_name_list = self.home_to_select_device.get_connect_device_list()
        if get_device_name == None:
            get_device_name = get_device_name_list[0]
        
        self.device_id_list = self.home_to_select_device.get_basic_equipment_info()
        self.device_id = self.list_dec_to_hex_splice(self.device_id_list)
        if is_test_board == True:
            self.device_id = is_test_board_uid
        self.target_device_UID = self.device_id

        if is_itla_use_ate == False:
            # 增加对设备PN SN关联或者烧录
            # 先进行登录权限验证
            # login_result = self.db.check_login_permission_request(username="", password="")
            # 上传UID 在服务器数据库中进行检索
            (readPN, sep, readSN) = get_device_name.partition('_')
            # 增加对self.target_device_UID的判断，如果是全FF或全0或全A 则不进行匹配
            # if self.target_device_UID == ""
            matching_devices_sn = self.db.send_matching_devices_request(self.target_device_UID,readPN,"设备匹配")
            # print("设备匹配结果： %s \n" % matching_devices_sn, end='')
            if matching_devices_sn == False:
                return
            if matching_devices_sn is not None:
                # print("设备匹配： %s \n" % matching_devices_sn, end='')
                # 当匹配到不为空的SN时，需要自动写入板子
                if matching_devices_sn.get("sn") != readSN:
                    messagebox.showwarning("警告", "当前设备SN与数据库中的SN不一致，将进行自动更新SN")
                    if not isinstance(matching_devices_sn.get("sn"), str):
                        messagebox.showwarning("警告", "获取到的SN必须是字符串类型！，请平台开发工程师检查代码！")
                        return
                    else:
                        self.home_to_select_device.change_device_sn(matching_devices_sn.get("sn"))
                        time.sleep(15)
        elif is_itla_use_ate == True:
            # 进行ATE过站流程检测
            self.itla_ate = None
            try:
                self.itla_ate = ATE_REQUEST()
                self.itla_ate.set_button_group_state(self.button_group_4, False,is_grid=False)

                # 需要验证登录权限得方式################################################
                # global is_ate_already_login
                # self.itla_ate.login_window(self.root)
                # self.is_login_success = self.itla_ate.get_login_is_success()
                # itla_ate_login_role = self.itla_ate.get_user_info()
                
                # print("当前用户： %s \n" % itla_ate_login_role.user_name, end='')
                # print("当前用户角色： %s \n" % itla_ate_login_role.app_roles, end='')
                ######################################################################

                # 固定登录账号密码
                self.itla_ate.process_flow_check_login_window(self.root)
                
                # 读取SN
                itla_pcb_SN = self.home_to_select_device.get_itla_pcb_sn()
                print("ATE-ITLA-PCB-SN: %s \n" % itla_pcb_SN, end='')
                # 过站流程检测
                result = self.itla_ate.pre_process_flow_check(
                    serial_number = itla_pcb_SN,  # 需要填入实际的产品序列号  从模块  "WX87238000030"
                )
                if result:
                    messagebox.showinfo("AT-ATE-成功", "过站流程检测完成！")
                else:
                    messagebox.showerror("AT-ATE-失败", "过站流程检测失败！")
                    return
            except Exception as e:
                messagebox.showerror("AT-ATE-错误", "ATE登录失败！", parent=self.root)
            
            self.itla_ate.set_button_group_state(self.button_group_4, True, is_grid=True)
        #####################################################################################

        basic_info_frame.grid(row=0, column=0, padx=10, sticky="ew")
        basic_info_frame.grid_columnconfigure(1, weight=1)
        # 展示当前连接设备
        ttk.Label(basic_info_frame, text="当前连接设备:").grid(row=0, column=0, sticky="w", pady=5)
        self.device_name_var = tk.StringVar()
        get_device_name_list = self.home_to_select_device.get_connect_device_list()
        if get_device_name == None:
            get_device_name = get_device_name_list[0]
        self.target_device  = get_device_name
        self.device_name_var.set(get_device_name)
        show_device_name = ttk.Combobox(basic_info_frame,textvariable=self.device_name_var,values=get_device_name_list,state="readonly")
        show_device_name.grid(row=0, column=1, sticky="ew", pady=5)
        show_device_name.bind("<<ComboboxSelected>>", self.waiting_test_device)

        # 设备唯一ID
        ttk.Label(basic_info_frame, text="设备唯一ID:").grid(row=1, column=0, sticky="w", pady=5)
        DATABASE().getDrivceInfo(self.target_device_UID) 
        self.device_id_var = tk.StringVar(value=self.device_id)
        ttk.Entry(basic_info_frame,textvariable=self.device_id_var, state="readonly").grid(row=1, column=1, sticky="ew", pady=5)

                
        # 设备配置信息
        config_info_frame = ttk.LabelFrame(
            info_frame, 
            text="设备配置信息", 
            relief="solid", 
            borderwidth=1,
            padding=10
        )
        config_info_frame.grid(row=0, column=1, padx=10, sticky="ew")
        config_info_frame.grid_columnconfigure(1, weight=1)

        # 设备类型
        ttk.Label(config_info_frame, text="设备类型:").grid(row=0, column=0, sticky="w", pady=5)
        self.device_type_var = tk.StringVar()
        # 优先按照'_'分割，确保能正确处理"TEC-C01CN6A_26030600000001"和"EQ2102A_26030600000001"
        if '_' in get_device_name:
            get_device_name = get_device_name.split('_', 1)[0]  # 截取第一个"_"之前的字符作为设备类型
            self.device_type_var.set(get_device_name)
        elif '-' in get_device_name:
            get_device_name = get_device_name.split('-', 1)[0]  # 截取第一个"-"之前的字符作为设备类型
            self.device_type_var.set(get_device_name)
        ttk.Combobox(config_info_frame,textvariable=self.device_type_var, state="readonly").grid(row=0, column=1, sticky="ew", pady=5)
        
        # 脚本选择
        ttk.Label(config_info_frame, text="选择脚本:").grid(row=1, column=0, sticky="w", pady=5)
        self.script_var = tk.StringVar()
        try:
            # 第一种从本地获取脚本  根据PN进行匹配
            # scripts_list = self.home_to_select_device.get_scripts_list(get_device_type) 
            # 
            # 第二种从部门服务器进行获取 
            scripts_list = self.db.send_get_request(self.target_device_UID,"测试脚本",get_device_name)
            self.home_to_select_device.get_basic_equipment_pn(get_device_name)
            py_file = []
            # print("脚本列表：%s" % scripts_list)
            for item in scripts_list:
                # 获取到了服务器的文件路径
                file_url = item["fileUrl"]
                # 获取到了对应文件名
                file_name = os.path.basename(file_url)  # 提取URL中的文件名
                # 检查是否满足条件
                # print(get_device_name)
                # print(file_name)
                if('-' in get_device_name):   # 当脚本名称中包含"-"时，取"-"之前的字符作为设备类型
                    get_device_name = get_device_name.split('-', 1)[0]
                    if get_device_name in file_name and file_name.endswith(".py"):
                        py_file.append(file_name)
                        self.target_exe_script = item["fileUrl"]
                else:
                    if get_device_name in file_name and file_name.endswith(".py"):
                        py_file.append(file_name)
                        self.target_exe_script = item["fileUrl"]
            self.script_var.set(py_file[-1])   
            self.scripts_var_comb = ttk.Combobox(config_info_frame, textvariable=self.script_var, values=py_file[::-1], state="readonly")
            self.scripts_var_comb.grid(row=1, column=1, sticky="ew", pady=5)
        
        except Exception as e:
            print(f"获取脚本列表时出错：{e}")


        
        # 中间按钮
        btn_frame = ttk.Frame(self.view_frame)
        btn_frame.grid(row=2, column=0, pady=5, sticky="e")

        self.device_status_refresh_device_info_btn = ttk.Button(btn_frame, text="刷新信息",command=lambda: self.refresh_device_info())
        self.device_status_refresh_device_info_btn.grid(row=0, column=0, padx=5)
        self.select_device_btn = ttk.Button(btn_frame, text="选择设备",state=BTN_STATUS)
        self.select_device_btn.grid(row=0, column=1, padx=5)
        self.device_status_select_exe_btn = ttk.Button(btn_frame, text="执行脚本",command=lambda: self.select_menu("test_execution"))
        self.device_status_select_exe_btn.grid(row=0, column=2, padx=5)
    
    
        self.button_group_5.append(self.device_status_refresh_device_info_btn)
        self.button_group_5.append(self.select_device_btn)
        self.button_group_5.append(self.device_status_select_exe_btn)

    def list_dec_to_hex_splice(self, list_dec_num):
        result = 0
        for num in list_dec_num:
            # 每次左移8位（相当于乘以256），再加上当前字节值
            result = (result << 8) | num

        return hex(result)[2:].upper()

    # 展示连接设备的历史记录
    def show_history(self):
        # 测试记录区域
        record_frame = ttk.LabelFrame(
            self.view_frame, 
            text="目标设备测试记录", 
            relief="solid", 
            borderwidth=1,
            padding=2
        )
        record_frame.grid(row=3, column=0, pady=5, sticky="nsew")
        record_frame.grid_rowconfigure(0, weight=1)
        record_frame.grid_columnconfigure(0, weight=1)

        # 定义列名
        columns = ("pnNumber","snNumber", "uid", "status", "date")
        # 配置表头样式
        self.style.configure(
            "Treeview.Heading",
            background="#687783",
            foreground="white",
            font=("SimHei", 10, "bold"),
            borderwidth=1,
            relief="solid",
            padding=5
        )
        # 创建Treeview组件
        record_tree = ttk.Treeview(
            record_frame,
            columns=columns,
            show="headings",
            selectmode="browse"  # 单选模式
        )
        record_tree.grid(row=0, column=0, sticky="nsew")

        # 配置列标题和宽度
        for col in columns:
            record_tree.heading(col, text=col.capitalize())  # 临时使用列名作为标题
            record_tree.column(col, width=100, anchor=CENTER)

        # 自定义列标题名称和宽度
        record_tree.heading("pnNumber", text="设备PN")
        record_tree.heading("snNumber", text="设备SN")
        record_tree.heading("uid", text="芯片uid")
        record_tree.heading("status", text="设备状态")
        record_tree.heading("date", text="记录日期")
        
        record_tree.column("pnNumber", width=60, anchor=CENTER)
        record_tree.column("snNumber", width=60, anchor=CENTER)
        record_tree.column("uid", width=60, anchor=CENTER)
        record_tree.column("status", width=60, anchor=CENTER)
        record_tree.column("date", width=60, anchor=CENTER)

        target_device_PN = self.target_device.split('_', 1)[0]
        target_device_SN = self.target_device.split('_', 1)[1]
        record_list = self.db.send_get_request(self.target_device_UID,"测试日志",device_pn=target_device_PN)
        # record_list = []
        
        if (record_list == []) | (record_list == None):
            for index in range(1,2):
                 record_tree.insert("", 
                                "end", 
                                values=(target_device_PN,target_device_SN,self.target_device_UID,"TBD","TBD"))
       
        else:
            for index, record in enumerate(reversed(record_list), start=1):
                record_tree.insert("", 
                                    "end", 
                                    values=(target_device_PN,                    # 设备PN
                                            target_device_SN,                    # 设备SN
                                            record.get('uid', '未知'),            # 芯片uid
                                            record.get('status', '已测试'),         # 设备状态
                                            record.get('date', '未知'),           # 记录日期
                                            ))
                

        # 添加垂直滚动条
        v_scrollbar = ttk.Scrollbar(
            record_frame,
            orient="vertical",
            command=record_tree.yview
        )
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        record_tree.configure(yscrollcommand=v_scrollbar.set)

        # 添加水平滚动条
        h_scrollbar = ttk.Scrollbar(
            record_frame,
            orient="horizontal",
            command=record_tree.xview
        )
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        record_tree.configure(xscrollcommand=h_scrollbar.set)
    
        # 底部按钮
        bottom_btn_frame = ttk.Frame(self.view_frame)
        bottom_btn_frame.grid(row=4, column=0, pady=10, sticky="e")

        ttk.Button(bottom_btn_frame, text="刷新记录",command=lambda: self.refresh_test_log_list()).grid(row=0, column=0, padx=5)
        ttk.Button(bottom_btn_frame, text="上传记录",command=lambda: self.upload_test_record(self.target_device_UID)).grid(row=0, column=1, padx=5)
        ttk.Button(bottom_btn_frame, text="下载记录").grid(row=0, column=2, padx=5)
        # ttk.Button(bottom_btn_frame, text="删除记录",state="disabled").grid(row=0, column=3, padx=5)

    def upload_test_record(self,uid):
        self.upload_log = UPLOAD_LOG()
        self.upload_log.upload_test_log_document_window(uid)

    def refresh_test_log_list(self):
        self.show_history()
        print("刷新记录列表完成")

    def download_test_record(self):
        pass

    # 快捷指令
    def quick_command(self):
        dict_q = self.home_to_select_device.get_quick_command_dict()
        exe_command = self.home_to_select_device.exe_command_dict()

        quick_cmd = QUICK_COMMAND()
        if is_itla_use_ate == True:
            quick_cmd.is_itla_ate(is_itla_use_ate,self.itla_ate)  # 现在先屏蔽，后续根据需要再开放使用
            # 获取当前ITLA加电板连接的模块PN
            try:
                # itla_pcb_PN = self.home_to_select_device.get_itla_pcb_pn()
                # itla_pcb_SN = self.home_to_select_device.get_itla_pcb_sn()
                itla_pcb_PN = "Chip Array 01"
                itla_pcb_SN = "TAC-ITLA_123456"
                # 传入当前模块的PN
                self.itla_ate.ui_to_ate_pn(itla_pcb_SN)

                # 实际是传入
            except Exception as e:
                print(e)
        quick_cmd.quick_command(self.view_frame,dict_q,exe_command)

    # 获取设备唯一ID
    def get_device_id(self):
        device_id = "11111111111111111"
        return device_id 
    
    # 删除下载的脚本
    def delete_download_script(self):
        # 定义目标目录路径
        target_dir = os.path.join(os.getcwd(), 'src', 'project', 'TEST')
        # 遍历目录中的所有文件
        for filename in os.listdir(target_dir):
            # 检查是否是.py文件且文件名包含【】
            if filename.endswith('.py') and '【' in filename and '】' in filename:
                file_path = os.path.join(target_dir, filename)
                # 确保是文件（不是子目录）
                if os.path.isfile(file_path):
                    try:
                        os.remove(file_path)
                        print(f"已删除文件: {file_path}")
                    except Exception as e:
                        print(f"删除文件失败 {file_path}: {str(e)}")
    
    # 刷新设备信息
    def refresh_device_info(self):
        # re_home_welcome = HOME_WELCOME()
        # re_home_welcome.home_welcome_interface()
        # self.device_status_info()
        self.delete_download_script()
        self.select_menu("main")

        messagebox.showinfo("刷新", "连接设备已刷新成功")

    # 选择设备
    def select_device(self):
        # 根据"当前连接设备"的下拉框， 获取目标连接设备
        self.device_status_info(get_device_name=self.show_waiting_test_device_name)

    def check_selection(self, event):
        selected = self.device_c
####################################################################################################################

############################################测试执行相关#############################################################
    # 获取需要执行的脚本
    def target_script(self):
        target = GET_TARGET_SCRIPT()
        get_selected = self.script_var.get()
        # get_selected = '_A_T_50G_PON_WD_OPM2'
        self.getSelected = target
        self.get_report_script_name = get_selected
        self.target_run_py = target.get_target_scrit_name(get_selected)
        self.get_local_test_case_file(target)

    # 读取本地测试用例文件
    def get_local_test_case_file(self,target):
        self.get_file = target.local_test_case_file_name()
    
    # 关联“开始”按钮  功能：点击后即可开始执行脚本测试
    def start_execute_script(self):
        # 更新按钮状态
        get_selected_script = self.script_var.get()
        cutting_selected_script_name = get_selected_script.split("【")[1].split("】")[1]
        selected_script_name_without_ext = os.path.splitext(cutting_selected_script_name)[0]
        # print(selected_script_name_without_ext)
        self.getSelected.execute_target_script(selected_script_name_without_ext)
        # self.ui_generate_report.exchange_result_state(self.show_result_display)
        # 更新按钮状态
        self.print_app.set_button_group_state(self.button_group_1, True)
        self.print_app.set_button_group_state(self.button_group_3, True)
        self.print_app.set_button_group_state(self.button_group_2, False)
        self.print_app.set_button_group_state(self.button_group_4, True)
        self.print_app.set_button_group_state(self.button_group_5, True)

    # 展示被连接的设备  该显示为固定的无法更改 只与前一操作选中的设备有关
    def waiting_test_device(self,event=None):
        self.show_waiting_test_device_name =self.device_name_var.get()  
        
        if self.show_waiting_test_device_name and self.show_waiting_test_device_name != "":
            # 在修改按钮状态前，检查该按钮是否存在
            if hasattr(self, 'select_device_btn') and self.select_device_btn.winfo_exists():
                self.select_device_btn["state"] = "normal"
                self.select_device_btn["command"] = lambda: self.select_device()
        else:
            # 在修改按钮状态前，检查该按钮是否存在
            if hasattr(self, 'select_device_btn') and self.select_device_btn.winfo_exists():
                self.select_device_btn["state"] = "disabled"
    
    def get_waiting_test_device_name(self):
        self.waiting_test_device()
        return self.show_waiting_test_device_name
    
    # 编辑按钮  修改选中的行
    def edit_selected_row(self,tree):
        # 获取选中的行
        selected_items = tree.selection()
        if not selected_items:
            tk.messagebox.showwarning("警告", "请先选择一行数据")
            return
        # 获取选中行的当前值
        current_values = tree.item(selected_items, "values")

        # 创建修改对话框
        edit_case_window = tk.Toplevel(self.root)
        edit_case_window.title("编辑用例")
        edit_case_window.geometry("500x450")
        # 居中显示
        self.center_window(edit_case_window)
        
        # 创建主框架，设置填充
        edit_window_main_frame = tk.Frame(edit_case_window)
        edit_window_main_frame.pack(fill=BOTH, expand=True)

        # 创建输入框和标签
        columns = ("用例ID", "用例标题", "测试开启", "用例级别", "测试条件", "测试方法", "所属模块", "预期结果", "用例描述")
        entries = {}
        # 设置网格权重，使输入框可以扩展
        edit_window_main_frame.columnconfigure(1, weight=1)
        for i, col in enumerate(columns):
            label = ttk.Label(edit_window_main_frame, text=col)
            label.grid(row=i, column=0, padx=10, pady=5)
            # 使用宽度为0（自动）并设置填充
            entry = ttk.Entry(edit_window_main_frame)
            entry.grid(row=i, column=1, padx=5, pady=5, sticky=EW)
            entry.insert(0, current_values[i])  # 填充已有数据
            entries[col] = entry
            if col == "用例ID":
                entry.config(state="readonly")
            elif col == "用例标题":
                entry.config(state="readonly")
            elif col == "所属模块":
                entry.config(state="readonly")

        # 底部按钮框架
        edit_window_button_frame = ttk.Frame(edit_window_main_frame)
        edit_window_button_frame.grid(row=len(columns), column=0, columnspan=2, pady=5, sticky=S)
        # 保存按钮
        save_btn = ttk.Button(edit_window_button_frame, text="保存",command=lambda: self.test_case_after_edit_save(tree, selected_items, entries,edit_case_window)) #
        save_btn.grid(row=len(columns), column=0, columnspan=2, pady=5)

    # 保存测试用例
    def test_case_after_edit_save(self, tree,selected_edit_items, entries,edit_window):
        # 获取输入框中的数据
        columns = ("用例ID", "用例标题", "测试开启", "用例级别", "测试条件", "测试方法", "所属模块", "预期结果", "用例描述")
        new_edit_values = [entries[col].get() for col in columns]
        
        test_enable_index = columns.index("测试开启")
        try:
            if new_edit_values[test_enable_index] in ("", None):
                new_edit_values[test_enable_index] = 0  # 空值默认设为0
            else:
                new_edit_values[test_enable_index] = int(new_edit_values[test_enable_index])
        except ValueError:
            # 默认设置为0
            new_edit_values[test_enable_index] = 0

        # 更新树视图中的数据
        tree.item(selected_edit_items, values=new_edit_values)

        # 保存数据到EXCEL文件
        df = pd.read_excel(self.get_file,sheet_name="TestCase")
        index = int(tree.index(selected_edit_items))

        df.loc[index] = new_edit_values
        # 强制将数字类型的列转换为整数类型
        df["用例ID"] = df["用例ID"].astype(int)
        df["测试开启"] = df["测试开启"].astype(int)
        df["用例级别"] = df["用例级别"].astype(int)


        with pd.ExcelWriter(self.get_file, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
            df.to_excel(writer, sheet_name="TestCase", index=False)

        # 关闭修改窗口
        edit_window.destroy()

        # 刷新
    # 刷新测试用例列表
    def refresh_execute_test_case_list(self,tree):
        if not os.path.exists(self.get_file):
            messagebox.showerror("错误", f"文件不存在: {self.get_file}")
            self.test_case_status.config(text="文件不存在")
            return
        
        # 显示刷新中状态
        self.root.update_idletasks()  # 更新UI显示

        time.sleep(0.5)

        try:
            # 重新加载数据
            GET_TARGET_SCRIPT().read_local_test_case_file(self.get_file,tree)
            messagebox.showinfo("成功", "数据已刷新")
            
        except Exception as e:
            messagebox.showerror("错误", f"刷新失败: {str(e)}")

############################################结果分析相关#############################################################
    # 展示报告文件名
    def show_report_file_name(self):
        # 获取当前时间
        name  = self.get_waiting_test_device_name()
        time = datetime.datetime.now().strftime("%m%d_%H%M")
        report_file_name = SHOW_CURRENT_RESULT.curren_result_report_name(self,None,name=name,time=time)
        return report_file_name
    
    # 展示测试统计数据
    def show_testing_statistics(self):
        try:
            global show_result
            show_result = SHOW_CURRENT_RESULT()
            (self.show_test_all_number,
            self.show_test_pass_number,
            self.show_test_fail_number,
            self.show_test_skip_number,
            self.show_test_success_rate,
            self.show_test_time) = show_result.testing_statistics()
            
            self.show_test_success_rate_src = f"{self.show_test_success_rate * 100:.{0}f}%"
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    # 展示详细结果区域
    def show_detailed_data(self,show_detailed_data_tree):
        try:
            show_data_df = pd.read_excel(self.get_file)
            self.show_data_detailed_list = []
            # 获取到测试用例 用例标题 所属模块
            # 摒弃掉用例标题为“testReport”的用例(不计数)
            for _,row in show_data_df.iterrows():
                show_data_switch = row.get("测试开启", "")
                show_data_case_tittle = row.get("用例标题", "")
                if show_data_switch == 1 and show_data_case_tittle != "testReport":
                    self.show_data_detailed_list.append([row.get("用例ID", ""),
                                                         row.get("用例标题", ""),
                                                         row.get("所属模块", "")])
            return self.show_data_detailed_list
        except Exception as e:
            print(e)

    def show_single_test_result(self):
        show_single_test_result = show_result.show_single_test_result()
        return show_single_test_result
    def show_single_test_time(self):
        global show_single_test_time
        show_single_test_time = show_result.show_single_time()
        return show_single_test_time

############################################报告生成相关#############################################################
    def get_report_gen_params(self):    
        # 'testName', 'toTestDrivcePN', 'toTestDrivceSN', 'toTestDriveName', 'toTestVD', 'toTaskName', 'toTestTime', 'toTestNum', and 'toTestUser'

        # 获取文件名和时间
        (self.gen_file_name,self.gen_record_time) = GENERATE_REPORT.name_capture(self,self.g_save_report_name) 
        # 获取任务名称 
        self.gen_task_name = self.get_report_script_name                   
        # 获取设备PN
        self.gen_device_PN = GENERATE_REPORT.get_device_PN_return(self)
        # 获取设备SN
        self.gen_device_SN = GENERATE_REPORT.get_device_SN_return(self)
        # 获取设备 vender name
        self.gen_vendor_name = GENERATE_REPORT.get_vendor_name_return(self)
        # 获取测试用例总数
        self.gen_test_case_num = int(self.show_test_all_number)+int(self.show_test_skip_number)
        # 测试人员名字 需要从配置文件中获取
        file_dir = os.path.dirname(self.get_file)  # 获取文件所在目录
        file_name = "parameterConfig.xlsx"         # 目标文件名
        # 拼接新的文件路径
        parameter_config_path = os.path.join(file_dir, file_name)
        self.gen_tester_name = GENERATE_REPORT.get_cell_content(self,parameter_config_path,8,1)

####################################################################################################################

class HIDE_CMD_WINDOW(object):  
    def hide_cmd_window():
        """隐藏当前CMD窗口（仅适用于Windows系统）"""
        if sys.platform.startswith('win32'):
            # 获取当前控制台窗口句柄
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd != 0:
                # 隐藏窗口
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # 0 = SW_HIDE
                # 确保窗口不会被再次显示
                ctypes.windll.kernel32.CloseHandle(hwnd)


class App(tk.Tk):
    if IS_DISPLAY_RDI_CMD:
        print("RDI-V8.5.8.1")
    else:
        close_cmd_window = HIDE_CMD_WINDOW.hide_cmd_window()
    root = tk.Tk() #ttkb.Window()
    app = AutomatedTestingUI(root)
    root.mainloop()    