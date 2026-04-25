import os
import tkinter as tk
from tkinter import ttk, messagebox
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from datetime import datetime

# 显示出厂检验报告
class SHOW_FACT_INS(object):
    def __init__(self):
        self.entry_vars = {}
        self.check_result_vars = {}
        self.judgment_vars = {}
        self.text_widgets = {}

    def factory_inspection_view(self, window, device_pn, device_sn,firmware):
        # 创建报告标题
        self.fact_ins_tittle = ttk.Label(
            window, 
            text='出厂检验', 
            font=("SimHei", 16, "bold")
        )
        self.fact_ins_tittle.pack(pady=15)

        # 创建主框架
        fact_ins_report_frame = ttk.LabelFrame(window, text="自制设备出厂检验报告单")
        fact_ins_report_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 创建基本信息区域
        basic_info_frame = ttk.Frame(fact_ins_report_frame)
        basic_info_frame.pack(fill=tk.X, padx=10, pady=10)

        # 第一行：NO
        ttk.Label(basic_info_frame, text="NO:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        # 设备型号+部门代码+日期  部门代码暂定为01	
        self.entry_vars['no'] = tk.StringVar(value=f"{device_pn}_01_{datetime.now().strftime('%Y%m%d%H%M')}")
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['no'], width=40, state='readonly').grid(row=0, column=1, columnspan=3, sticky=tk.W, padx=5, pady=5)

        # 第二行：产品名称、规格型号、抽查个数
        ttk.Label(basic_info_frame, text="产品名称：").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['product_name'] = tk.StringVar(value=device_pn)
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['product_name'], width=20, state='readonly').grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="规格型号：").grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['spec_model'] = tk.StringVar(value=f"{device_pn}_{device_sn}")
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['spec_model'], width=20, state='readonly').grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="抽查个数：").grid(row=1, column=4, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['sample_count'] = tk.StringVar()
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['sample_count'], width=15).grid(row=1, column=5, sticky=tk.W, padx=5, pady=5)

        # 第三行：检测依据、订单数量、生产部门
        ttk.Label(basic_info_frame, text="检测依据：").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['inspection_basis'] = tk.StringVar(value="(需求文档编号)")
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['inspection_basis'], width=20).grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="订单数量：").grid(row=2, column=2, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['order_quantity'] = tk.StringVar()
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['order_quantity'], width=20).grid(row=2, column=3, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="生产部门：").grid(row=2, column=4, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['production_dept'] = tk.StringVar()
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['production_dept'], width=15).grid(row=2, column=5, sticky=tk.W, padx=5, pady=5)

        # 第四行：客户、固件版本、硬件版本
        ttk.Label(basic_info_frame, text="客户：").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['customer'] = tk.StringVar()
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['customer'], width=20).grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="固件版本：").grid(row=3, column=2, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['firmware_version'] = tk.StringVar(value=firmware)
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['firmware_version'], width=20,state='readonly').grid(row=3, column=3, sticky=tk.W, padx=5, pady=5)

        ttk.Label(basic_info_frame, text="硬件版本：").grid(row=3, column=4, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['hardware_version'] = tk.StringVar()
        ttk.Entry(basic_info_frame, textvariable=self.entry_vars['hardware_version'], width=15, state='readonly').grid(row=3, column=5, sticky=tk.W, padx=5, pady=5)

        # 创建检验项目表格
        inspection_frame = ttk.Frame(fact_ins_report_frame)
        inspection_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 创建表格标题
        ttk.Label(inspection_frame, text="检验项目", font=('SimHei', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Label(inspection_frame, text="情况描述", font=('SimHei', 10, 'bold')).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Label(inspection_frame, text="检查结果", font=('SimHei', 10, 'bold')).grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        ttk.Label(inspection_frame, text="判定", font=('SimHei', 10, 'bold')).grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)

        # 定义检验项目数据
        inspection_items = [
            ("数量：", "根据客户要求，数量是否准确，无增多无减少", "result_quantity"),
            ("产品外观：", "有无污点，有无划痕，有无破损", "result_appearance"),
            ("设备性能：", "软件功能是否满足要求", "result_performance"),
            ("附配件：", "齐全有无遗漏，质量是否可靠无损坏", "result_accessories"),
            ("内部件：", "电气：焊接是否到位，有无遗漏，性能是否可靠，连接正确是否无误差\n结构：安装结构件有无遗漏，结构件是否松动", "result_internal"),
            ("结构与外形尺寸：", "外形尺寸是否与设计相符", "result_structure")
        ]

        # 创建表格内容
        for i, (item_name, description, result_key) in enumerate(inspection_items, start=1):
            ttk.Label(inspection_frame, text=item_name).grid(row=i, column=0, sticky=tk.NW, padx=5, pady=5)
            ttk.Label(inspection_frame, text=description, justify=tk.LEFT).grid(row=i, column=1, sticky=tk.NW, padx=5, pady=5)
            
            # 检查结果输入框
            self.check_result_vars[result_key] = tk.StringVar()
            if "内部件" in item_name:
                # 使用Text组件支持多行输入
                text_widget = tk.Text(inspection_frame, width=40, height=3)
                text_widget.grid(row=i, column=2, sticky=tk.NW, padx=5, pady=5)
                # 保存Text组件引用以便后续获取内容
                self.text_widgets[result_key] = text_widget  # 保存到字典
            else:
                ttk.Entry(inspection_frame, textvariable=self.check_result_vars[result_key], width=40).grid(row=i, column=2, sticky=tk.NW, padx=5, pady=5)
            
            # 判定选项
            judgment_frame = ttk.Frame(inspection_frame)
            judgment_frame.grid(row=i, column=3, sticky=tk.NW, padx=5, pady=5)
            
            self.judgment_vars[result_key] = tk.StringVar()
            ttk.Radiobutton(judgment_frame, text="合格", variable=self.judgment_vars[result_key], value="合格").pack(side=tk.LEFT, padx=5)
            ttk.Radiobutton(judgment_frame, text="不合格", variable=self.judgment_vars[result_key], value="不合格").pack(side=tk.LEFT, padx=5)
            ttk.Radiobutton(judgment_frame, text="让步接受", variable=self.judgment_vars[result_key], value="让步接受").pack(side=tk.LEFT, padx=5)

        # 创建说明区域
        note_frame = ttk.Frame(fact_ins_report_frame)
        note_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(note_frame, text="说明：", font=('SimHei', 10, 'bold')).pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_vars['note'] = tk.StringVar()
        ttk.Entry(note_frame, textvariable=self.entry_vars['note'], width=80).pack(side=tk.LEFT, padx=5, pady=5)

        # 创建结果区域
        result_frame = ttk.Frame(fact_ins_report_frame)
        result_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(result_frame, text="结果", font=('SimHei', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        
        self.entry_vars['final_result'] = tk.StringVar()
        judgment_frame = ttk.Frame(result_frame)
        judgment_frame.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Radiobutton(judgment_frame, text="合格", variable=self.entry_vars['final_result'], value="合格").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(judgment_frame, text="不合格", variable=self.entry_vars['final_result'], value="不合格").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(judgment_frame, text="让步接受", variable=self.entry_vars['final_result'], value="让步接受").pack(side=tk.LEFT, padx=10)

        # 创建检验员和日期区域
        inspector_frame = ttk.Frame(fact_ins_report_frame)
        inspector_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(inspector_frame, text="检验员").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['inspector'] = tk.StringVar()
        ttk.Entry(inspector_frame, textvariable=self.entry_vars['inspector'], width=20, state='readonly').grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(inspector_frame, text="日期").grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        self.entry_vars['date'] = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(inspector_frame, textvariable=self.entry_vars['date'], width=20, state='readonly').grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)

        # 创建按钮区域
        button_frame = ttk.Frame(fact_ins_report_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=20)

        ttk.Button(button_frame, text="生成Excel表格", command=self.generate_excel).pack(side=tk.RIGHT, padx=10, pady=5)

    def generate_excel(self):
        """生成Excel表格"""
        try:
            # 创建工作簿
            wb = Workbook()
            ws = wb.active
            ws.title = "出厂检验报告"

            # 设置标题
            ws.merge_cells('A1:I1')
            ws['A1'] = '自制设备出厂检验报告单'
            ws['A1'].font = Font(name='SimHei', size=20, bold=True)
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
            ws.row_dimensions[1].height = 40
            # 设置基本信息
            basic_info_font = Font(name='SimHei', size=11)
            basic_info_alignment = Alignment(horizontal='left', vertical='center')
            
            ws['A2'] = 'NO:'
            ws['A2'].font = basic_info_font
            ws['A2'].alignment = basic_info_alignment
            ws.merge_cells('B2:I2')
            ws['B2'] = self.entry_vars['no'].get()
            ws['B2'].font = Font(name='SimSun', size=11)
            ws['B2'].alignment = basic_info_alignment
            
            ws['A3'] = '产品名称：'
            ws['A3'].font = basic_info_font
            ws['A3'].alignment = basic_info_alignment
            ws.merge_cells('B3:C3')
            ws['B3'] = self.entry_vars['product_name'].get()
            ws['B3'].font = Font(name='SimSun', size=11)
            ws['B3'].alignment = basic_info_alignment
            
            ws['D3'] = '规格型号：'
            ws['D3'].font = basic_info_font
            ws['D3'].alignment = basic_info_alignment
            ws.merge_cells('E3:F3')
            ws['E3'] = self.entry_vars['spec_model'].get()
            ws['E3'].font = Font(name='SimSun', size=11)
            ws['E3'].alignment = basic_info_alignment
            
            ws['G3'] = '抽查数量：'
            ws['G3'].font = basic_info_font
            ws['G3'].alignment = basic_info_alignment
            ws.merge_cells('H3:I3')
            ws['H3'] = self.entry_vars['sample_count'].get()
            ws['H3'].font = Font(name='SimSun', size=11)
            ws['H3'].alignment = basic_info_alignment
            
            ws['A4'] = '检测依据：'
            ws['A4'].font = basic_info_font
            ws['A4'].alignment = basic_info_alignment
            ws.merge_cells('B4:C4')
            ws['B4'] = self.entry_vars['inspection_basis'].get()
            ws['B4'].font = Font(name='SimSun', size=11)
            ws['B4'].alignment = basic_info_alignment
            
            ws['D4'] = '订单数量：'
            ws['D4'].font = basic_info_font
            ws['D4'].alignment = basic_info_alignment
            ws.merge_cells('E4:F4')
            ws['E4'] = self.entry_vars['order_quantity'].get()
            ws['E4'].font = Font(name='SimSun', size=11)
            ws['E4'].alignment = basic_info_alignment
            
            ws['G4'] = '生产部门：'
            ws['G4'].font = basic_info_font
            ws['G4'].alignment = basic_info_alignment
            ws.merge_cells('H4:I4')
            ws['H4'] = self.entry_vars['production_dept'].get()
            ws['H4'].font = Font(name='SimSun', size=11)
            ws['H4'].alignment = basic_info_alignment
            
            ws['A5'] = '客户：'
            ws['A5'].font = basic_info_font
            ws['A5'].alignment = basic_info_alignment
            ws.merge_cells('B5:C5')
            ws['B5'] = self.entry_vars['customer'].get()
            ws['B5'].font = Font(name='SimSun', size=11)
            ws['B5'].alignment = basic_info_alignment
            
            ws['D5'] = '固件版本：'
            ws['D5'].font = basic_info_font
            ws['D5'].alignment = basic_info_alignment
            ws.merge_cells('E5:F5')
            ws['E5'] = self.entry_vars['firmware_version'].get()
            ws['E5'].font = Font(name='SimSun', size=11)
            ws['E5'].alignment = basic_info_alignment
            
            ws['G5'] = '硬件版本：'
            ws['G5'].font = basic_info_font
            ws['G5'].alignment = basic_info_alignment
            ws.merge_cells('H5:I5')
            ws['H5'] = self.entry_vars['hardware_version'].get()
            ws['H5'].font = Font(name='SimSun', size=11)
            ws['H5'].alignment = basic_info_alignment
            # 设置表格标题
            table_headers = ['检验项目', '情况描述', '检查结果', '判定']
            header_font = Font(name='SimHei', size=12, bold=True)
            header_alignment = Alignment(horizontal='center', vertical='center')
            header_fill = PatternFill(start_color='C2E0FF', end_color='C2E0FF', fill_type='solid')
            
            ws['A6'] = '检验项目'
            ws['A6'].font = header_font
            ws['A6'].alignment = header_alignment
            ws['A6'].fill = header_fill

            ws.merge_cells('B6:E6')
            ws['B6'] = '情况描述'
            ws['B6'].font = header_font
            ws['B6'].alignment = header_alignment
            ws['B6'].fill = header_fill

            ws.merge_cells('F6:H6')
            ws['F6'] = '检查结果'
            ws['F6'].font = header_font
            ws['F6'].alignment = header_alignment
            ws['F6'].fill = header_fill

            ws['I6'] = '判定'
            ws['I6'].font = header_font
            ws['I6'].alignment = header_alignment
            ws['I6'].fill = header_fill

            # 设置表格内容
            inspection_items = [
                ("数量", "根据客户要求，数量是否准确，无增多无减少", "result_quantity"),
                ("产品外观", "有无污点，有无划痕，有无破损", "result_appearance"),
                ("设备性能", "软件功能是否满足要求", "result_performance"),
                ("附配件", "齐全有无遗漏，质量是否可靠无损坏", "result_accessories"),
                ("内部件", "电气：焊接是否到位，有无遗漏，性能是否可靠，连接正确是否无误差\n结构：安装结构件有无遗漏，结构件是否松动", "result_internal"),
                ("结构与外形尺寸", "外形尺寸是否与设计相符", "result_structure")

            ]
            content_font = Font(name='SimSun', size=11)
            content_alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
            
            for i, (item_name, description, result_key) in enumerate(inspection_items, start=7):
                # ws.merge_cells(f'B{i}:C{i}')
                ws.merge_cells(f'B{i}:E{i}')
                ws.merge_cells(f'F{i}:H{i}')
                ws.cell(row=i, column=1, value=item_name)
                ws.cell(row=i, column=1).font = Font(name='SimHei', size=11)
                ws.cell(row=i, column=1).alignment = content_alignment
                
                ws.cell(row=i, column=2, value=description)
                ws.cell(row=i, column=2).font = content_font
                ws.cell(row=i, column=2).alignment = content_alignment

                
                
                # 获取检查结果，区分Text和Entry组件
                if result_key in self.text_widgets:
                    result_value = self.text_widgets[result_key].get("1.0", tk.END).strip()
                else:
                    result_value = self.check_result_vars[result_key].get()
                    
                ws.cell(row=i, column=6, value=result_value)
                ws.cell(row=i, column=6).font = content_font
                ws.cell(row=i, column=6).alignment = content_alignment
                
                ws.cell(row=i, column=9, value=self.judgment_vars[result_key].get() or "")
                ws.cell(row=i, column=9).font = content_font
                ws.cell(row=i, column=9).alignment = content_alignment
                
                # 调整行高
                ws.row_dimensions[i].height = 57 if "内部件" in item_name else 25
            # 设置说明
            ws.merge_cells('A13:A19')
            ws.merge_cells('B13:I19')
            ws['A13'] = '说明'
            ws['A13'].font = basic_info_font
            ws['A13'].alignment = basic_info_alignment
            ws['B13'] = self.entry_vars['note'].get()
            ws['B13'].font = content_font
            ws['B13'].alignment = content_alignment
            ws.row_dimensions[13].height = 25
            # 设置结果
            ws['A20'] = '结果'
            ws['A20'].font = basic_info_font
            ws['A20'].alignment = basic_info_alignment
            ws.merge_cells('B20:I20')
            ws['B20'] = f"{self.entry_vars['final_result'].get() or ''}"
            ws['B20'].font = content_font
            ws['B20'].alignment = content_alignment
            ws.row_dimensions[20].height = 30
            # 设置检验员和日期
            ws.merge_cells('A21:B21')
            ws['A21'] = '检验员'
            ws['A21'].font = basic_info_font
            ws['A21'].alignment = basic_info_alignment
            ws.merge_cells('C21:D21')
            ws['C21'] = self.entry_vars['inspector'].get()
            ws['C21'].font = content_font
            ws['C21'].alignment = content_alignment

            ws.merge_cells('E21:F21')
            ws['E21'] = '日期'
            ws['E21'].font = basic_info_font
            ws['E21'].alignment = basic_info_alignment
            ws.merge_cells('G21:I21')
            ws['G21'] = self.entry_vars['date'].get()
            ws['G21'].font = content_font
            ws['G21'].alignment = content_alignment
            ws.row_dimensions[21].height = 30
            # 设置边框
            thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                                top=Side(style='thin'), bottom=Side(style='thin'))
            thick_border = Border(left=Side(style='thick'), right=Side(style='thick'), 
                                top=Side(style='thick'), bottom=Side(style='thick'))
            
            # 表格区域边框
            for row in ws.iter_rows(min_row=1, max_row=21, min_col=1, max_col=9):
                for cell in row:
                    cell.border = thin_border
            # 标题行粗边框
            for cell in ws[6]:
                cell.border = thick_border
            # 调整列宽
            ws.column_dimensions['A'].width = 18
            ws.column_dimensions['B'].width = 18
            ws.column_dimensions['C'].width = 18
            ws.column_dimensions['D'].width = 18
            ws.column_dimensions['E'].width = 18
            ws.column_dimensions['F'].width = 18
            ws.column_dimensions['G'].width = 18
            ws.column_dimensions['H'].width = 18
            ws.column_dimensions['I'].width = 18

            # 设置纸张大小和页边距
            ws.page_setup.paper_size = ws.PAPERSIZE_A4
            ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
            ws.page_margins.left = 2.5
            ws.page_margins.right = 2.5
            ws.page_margins.top = 3.0
            ws.page_margins.bottom = 3.0
            # 保存文件  保存路径为本工程根目录下
            # filename = f"出厂检验报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            # wb.save(filename)

            # 保存文件 保存路径为系统桌面
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            filename = f"出厂检验报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            full_path = os.path.join(desktop_path,filename)
            wb.save(full_path)


            messagebox.showinfo("成功", f"出厂报告：{filename} 已生成，放置位置为系统桌面")
        except Exception as e:
            messagebox.showerror("错误", f"生成出厂报告失败：{str(e)}")


