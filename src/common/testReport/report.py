"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1 生成测试报告
 * 可自定义报告格式
 * 报告生成路径：log/TEST/ReportFileName(在对应项目的参数配置文件.txt中命名。)/.xlsx文件
 *
******************************************************************************
"""
import os
import re
import sys
import openpyxl as xl
import time
import datetime
import pandas as pd
from tkinter import ttk, messagebox
from openpyxl.styles import Font,Alignment,PatternFill,Side,Border,numbers
from openpyxl.drawing.image import Image as OPimage
from openpyxl import utils
from openpyxl import load_workbook
from openpyxl.worksheet.hyperlink import Hyperlink
from common.autoTest.option_select import OPTION_SELECT as oSelect
from openpyxl.chart import PieChart,LineChart,DoughnutChart,Reference
from openpyxl.drawing.fill import PatternFillProperties,ColorChoice
from openpyxl.chart import series  as Series

return_start_time = None
retunr_start_time_str = None
return_end_time = None
return_end_time_str = None
get_pass_number = None
get_fial_number = None
opm_all_data = {}
_400G_LOW_POWER_all_data= {}
_50G_LOW_POWER_all_data = {}
tec_all_data = {}
itla_dc_dut = {}

display_label = None


class REPORT(object):
    def __init__(self):
        self.reportSheet = None
        self.opm_all_data = {}

    #设置行高  row 行  col 列
    def setExcelRowHight(self,sheet,row,height):
        # row 行数
        # height 行高
        sheet.row_dimensions[row].height = height
    def setExcelColWidth(self,sheet,col,width):
        # col 列数
        # width 列宽
        sheet.column_dimensions[col].width = width
    # 合并单元格
    def setExcelMergeCell(self,sheet,row,col,row_end,col_end):
        # row 行数 起始行数
        # col 列数 起始列数
        # row_end 结束行数
        # col_end 结束列数
        sheet.merge_cells(start_row=row,start_column=col,end_row=row_end,end_column=col_end)
    
    # 设置单元格内容
    def setExcelCellContent(self,sheet,row,col,content):
        # row 行数
        # col 列数
        # content 内容
        sheet.cell(row=row,column=col).value = content
    
    # 设置单元格内容对齐方式
    def setExcelCellContentAlignment(self,sheet,row,col,horizontal,vertical):
        # row 行数
        # col 列数
        # horizontal 水平对齐方式
        # vertical 垂直对齐方式
        sheet.cell(row=row,column=col).alignment = Alignment(horizontal=horizontal,vertical=vertical)

    # 设置单元格内容字体
    def setExcelCellContentFont(self,sheet,row,col,font_name,font_size,font_bold,font_italic,font_underline,font_color):
        # row 行数
        # col 列数
        # font_name 字体名称
        # font_size 字体大小
        # font_bold 是否加粗
        # font_italic 是否斜体
        # font_underline 下划线  
        # font_color 字体颜色
        sheet.cell(row=row,column=col).font = Font(name=font_name,size=font_size,bold=font_bold,italic=font_italic,underline=font_underline,color=font_color)
    

    # 设置 Excel 单元格的边框样式（支持合并单元格）
    # :param sheet: 工作表对象
    # :param cell_range: 单元格范围，例如 "B4:H5"
    # :param border_style: 边框样式，默认为 "thin"（可选值：'thin', 'medium', 'thick', 'double', 'dashed', 'dotted' 等）
    # :param border_color: 边框颜色，默认为黑色（格式为十六进制字符串，例如 "FF0000" 表示红色）
    def setExcelCellBorder(self,sheet,cell_range,border_style="thin", border_color="000000"):
        # 定义边框样式
        side = Side(style=border_style, color=border_color)
        border = Border(left=side, right=side, top=side, bottom=side)
        # 获取单元格范围的边界
        min_col, min_row, max_col, max_row = utils.range_boundaries(cell_range)

        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                cell = sheet.cell(row=row, column=col)
                if cell.border is None or cell.border == Border():
                    cell.border = border
                else:
                    # 如果单元格已有边框，则更新边框样式
                    existing_border = cell.border
                    new_border = Border(
                        left=side if not existing_border.left.style else existing_border.left,
                        right=side if not existing_border.right.style else existing_border.right,
                        top=side if not existing_border.top.style else existing_border.top,
                        bottom=side if not existing_border.bottom.style else existing_border.bottom
                    )
                    cell.border = new_border

    # 实现了表格之间的超链接
    # 在工作表 A 的单元格 A1 中创建一个超链接，指向同一工作簿中的工作表 B。

    # :param workbook_path: 工作簿的文件路径
    # :param sheet_a_name: 工作表 A 的名称
    # :param sheet_b_name: 工作表 B 的名称
    # 代码使用示例：self.createHyperlinkToSheet(wb,'TestReport','TestCase1','B2')
    def createHyperlinkToSheet(self,wb,sheet_a_name, sheet_b_name, cell,value):
        # 获取工作表对象
        sheet_a = wb[sheet_a_name]
        sheet_b = wb[sheet_b_name]

        # 定义超链接的目标（指向工作表 B 的 A1 单元格）
        hyperlink_target = f"#{sheet_b_name}!A1"  # 方括号内必须是目标工作表名字，且必须不包含空格、特殊字符

        hyperlink = Hyperlink(
            ref=cell,  # 单元格位置
            location=hyperlink_target,  # 目标位置
            display=f"跳转到 {sheet_b_name}"  # 显示的文本
        )
        # 设置工作表 A 的单元格 A1 的值和超链接
        sheet_a[cell].value = value
        sheet_a[cell].hyperlink = hyperlink
        sheet_a[cell].style = "Hyperlink"  # 应用超链接样式（蓝色字体、下划线）

    # 单元格颜色填充
    def setExcelCellFill(self,sheet,cell,fill_type,start_fill_color,end_fill_color):

        sheet[cell].fill = PatternFill(fill_type=fill_type,start_color=start_fill_color,end_color=end_fill_color)
    # 将记录的校验数据存入excel文件中
    def write_verify_data(self,wb,file_name,sheet_name,toDeviceType,case_id):
        try:
            # 字典映射 键为条件，值为对应的处理函数
            day_handlers = {
                "OPM-7100C": opm_all_data,
                "400G-DRIVERV1": _400G_LOW_POWER_all_data,
                "OPM-K100C": opm_all_data,
                "50GPON-TM-OLT": _50G_LOW_POWER_all_data,
                "OPM-H100C": opm_all_data,
                "OPM-J100C": opm_all_data,
                "OPM-I100C": opm_all_data,
                "TEC-DRV": tec_all_data,
                "ITLA-DC": itla_dc_dut,
                "SFP28E-TEST":opm_all_data,
                "EQ1202A": opm_all_data,
                "TEC":tec_all_data,
                "PTC-G04N25SFA" : tec_all_data,
                "BUN-G06N25SFA" : tec_all_data,
                "BUN-G06N25Q2A" : tec_all_data,
                
            }
            if toDeviceType in day_handlers:
                all_data = day_handlers[toDeviceType]

            else:
                raise ValueError("未检索到对应设备的数据\n")
            # 检查文件是否存在，存在则加载，不存在则创建新工作簿
            temp_data = next(iter(all_data.values()))
            headers = temp_data.get('COL_TITLE', [])
            
            # print("case_id %s \n" % case_id, end='')
            # print("case_id type %s \n" % type(case_id), end='')
            # print("all_data %s \n" % all_data, end='') 
            case_id_str = str(case_id)          
            data = all_data[case_id_str]
            
            # 检查工作表是否存在，存在则清空，不存在则创建 
            if sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                for col, header in enumerate(headers, 1):
                    cell = sheet.cell(row=1, column=col)
                    cell.value = header
                    cell.font = Font(bold=True)
            else:
                sheet = wb.create_sheet(title=sheet_name)
                # 设置表头并加粗
                for col, header in enumerate(headers, 1):
                    cell = sheet.cell(row=1, column=col)
                    cell.value = header
                    cell.font = Font(bold=True)
            # 写入数据
            data_length = len(temp_data[headers[0]])
            headers_length = len(headers)
            for i in range(data_length):
                for col_idx, title in enumerate(headers, 1):
                    # 处理空列表：写入空值而非访问索引
                    if len(data[title]) == 0:
                        sheet.cell(row=i+2, column=col_idx).value = None
                    else:
                        # 确保索引在有效范围内
                        if i < len(data[title]):
                            sheet.cell(row=i+2, column=col_idx).value = data[title][i]
                        else:
                            sheet.cell(row=i+2, column=col_idx).value = None
                    # 仅对数值类型设置小数格式
                    cell = sheet.cell(row=i+2, column=col_idx)
                    if isinstance(cell.value, (int, float)):
                        cell.number_format = '0.00'

            
            # 调整列宽
            for col in range(1, 6):
                sheet.column_dimensions[xl.utils.get_column_letter(col)].width = 12
                


        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
        finally:
            # 确保工作簿关闭
            if 'wb' in locals():
                wb.close()
        # 使用外部统一保存文件，避免重复

    # 记录校验数据
    def record_opm_verify_data(self,CASE_ID,ATT_List,OPM_REF_List,OPM_DUT_List,Delta_List):
        try:
            # 记录并收集单次校验数据
            lengths = [len(ATT_List), len(OPM_REF_List), len(OPM_DUT_List), len(Delta_List)]
            if len(set(lengths)) != 1:  # 所有列表长度应相同
                print(f"警告：列表长度不匹配！ATT: {lengths[0]}, REF: {lengths[1]}, DUT: {lengths[2]}, Delta: {lengths[3]}")
            global opm_all_data
            opm_all_data[CASE_ID] = {
                "ATT" : ATT_List,
                "OPM_REF" : OPM_REF_List,
                "OPM_DUT" : OPM_DUT_List,
                "Delta" : Delta_List,
                "COL_TITLE" : ["ATT", "OPM_REF", "OPM_DUT", "Delta"]
            }
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    def record_TEC_verify_data(self,CASE_ID,tec_temp_List,case_temp_List):
        # 记录并收集单次校验数据
        lengths = [len(tec_temp_List), len(case_temp_List)]
        if len(set(lengths)) != 1:  # 所有列表长度应相同
            print(f"警告：列表长度不匹配！TEC_TEMP: {lengths[0]}, CASE_TEMP: {lengths[1]}")
        global tec_all_data
        tec_all_data[CASE_ID] = {
            "TEC_TEMP" : tec_temp_List,
            "CASE_TEMP" : case_temp_List,
            "COL_TITLE" : ["TEC_TEMP", "CASE_TEMP"]
        }
    
    def record_TEC_ITLA_verify_data(self,CASE_ID,tec_temp_List):
        # 只有一个检查，则删除列表长度检查

        global tec_all_data
        tec_all_data[CASE_ID] = {
            "TEC_TEMP" : tec_temp_List,
            "COL_TITLE" : ["TEC_TEMP"]
        }

    def record_itla_dc_data(self,CASE_ID,SET_List,SMU_List,DAC_List,Delta_List):
        lengths = [len(SET_List), len(SMU_List), len(DAC_List), len(Delta_List)]
        if len(set(lengths)) != 1:  # 所有列表长度应相同
            print(f"警告：列表长度不匹配！SET: {lengths[0]}, SMU: {lengths[1]}, DAC: {lengths[2]}, Delta: {lengths[3]}", end='')
        global itla_dc_dut
        itla_dc_dut[CASE_ID] = {
            "SET" : SET_List,
            "SMU" : SMU_List,
            "DAC" : DAC_List,
            "Delta" : Delta_List,
            "COL_TITLE" : ["SET", "SMU", "DAC", "Delta"]
        }


    def record_400G_low_power_data(self,INDEX,SET_LIST,SMU_LIST,DDM_LIST,DDM_DAC_LIST,DDM_ADC_LIST,CTL_Delta_LIST,DDM_Delta_LIST):
        global _400G_LOW_POWER_all_data
        # INDEX 关联对应的测试ID
        _400G_LOW_POWER_all_data[INDEX] = {
            "SET" : SET_LIST,
            "SMU" : SMU_LIST,
            "DDM" : DDM_LIST,
            "DDM_DAC" : DDM_DAC_LIST,
            "DDM_ADC" : DDM_ADC_LIST,
            "CTL_Delta" : CTL_Delta_LIST,
            "DDM_Delta" : DDM_Delta_LIST,
            "COL_TITLE" : ["SET", "SMU", "DDM", "DDM_DAC", "DDM_ADC", "CTL_Delta", "DDM_Delta"]
        }

    def record_50G_low_power_data(self,INDEX,SET_LIST,SMU_LIST,DDM_LIST,DDM_DAC_LIST,DDM_ADC_LIST,CTL_Delta_LIST,DDM_Delta_LIST):
        global _50G_LOW_POWER_all_data
        _50G_LOW_POWER_all_data[INDEX] = {
            "SET" : SET_LIST,
            "SMU" : SMU_LIST,
            "DDM" : DDM_LIST,
            "DDM_DAC" : DDM_DAC_LIST,
            "DDM_ADC" : DDM_ADC_LIST,
            "CTL_Delta" : CTL_Delta_LIST,
            "COL_TITLE" : ["SET", "SMU", "DDM", "DDM_DAC", "DDM_ADC", "CTL_Delta"]
        }

    # 将字典的键值逆转排序
    def sort_dict_by_order(self,dictionary, target_order):
        sorted_items = [(key, dictionary[key]) for key in target_order if key in dictionary]
            
        return dict(sorted_items)

    def reportFile(self,wb,flieName,toTestDrivcePN,toTestDrivceSN,toTestDriveName,toTestVD,toTaskName,toTestTime,toTestNum,toTestUser,toTestProjecName,toDeviceType,now):  #testTotalResult='PASS'
        try:
            # 第一步：去掉开头的【数字】部分（以"】"为分隔符拆分）（兼容有无【】的情况）
            if "】" in toTestProjecName:
                part_after_bracket = toTestProjecName.split("】")[1]
            else:
                part_after_bracket = toTestProjecName
            # 第二步：去掉结尾的.py后缀（以".py"为分隔符拆分）（兼容有无.py的情况）
            if ".py" in part_after_bracket:
                target_str = part_after_bracket.split(".py")[0]
            else:
                target_str = part_after_bracket

            testFilePath = 'project/TEST/' + target_str +'/cfg/'
            
            testOpFileName = 'testSelectionOption.xlsx'
            file_up_one_level_name = str(flieName.split("_")[0])
            _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+file_up_one_level_name+'\\'+flieName)
            if not os.path.exists(_SaveExcelFileDir):
                os.makedirs(_SaveExcelFileDir)  # 如果没有对应文件夹，则创建文件夹

            # 获取当前时间
            reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName)+ "-" + now.strftime("%Y%m%d%H%M%S") +".xlsx"))
            reportSheet1 = wb.create_sheet(title='TestReport')
            global reportGetTestIdList
            reportGetTestIdList = []

            
            reportCfg = oSelect()  # 创建一个测试项类的实例
            (reportGetTestId,reportGetCaseTittle,reportGetCaseSwitch,reportGetID_dict) = reportCfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
            reportGetTestNum = reportCfg.getTestTaskNum(testFilePath,testOpFileName)
            ####################################测试报告名称##################################################
            # 将A列设置为0.62
            self.setExcelColWidth(reportSheet1,'A',0.62)
            # 将第一行的行高设置为7.5cm
            self.setExcelRowHight(reportSheet1,1,7.5)
            # 合并B2到Y3单元格
            self.setExcelMergeCell(reportSheet1,2,2,3,14)
            # 设置B2:N3单元格内容和样式  测试表格tittle
            self.setExcelCellContent(reportSheet1,2,2,"测试数据汇总")
            self.setExcelCellContentAlignment(reportSheet1,2,2,"center","center")
            self.setExcelCellContentFont(reportSheet1,2,2,"微软雅黑",20,True,False,None,"000000")
            ################################################################################################

            ####################################设备制造展示区###############################################
            # 合并B4到D5
            self.setExcelMergeCell(reportSheet1,4,2,5,4)
            self.setExcelCellBorder(reportSheet1,"B4:D5")
            # 设置第4行行高33
            self.setExcelRowHight(reportSheet1,4,33)
            # 设置第5行行高16.5
            # 合并E4到H4
            self.setExcelMergeCell(reportSheet1,4,5,4,8)
            self.setExcelCellBorder(reportSheet1,"E4:H4")
            # 合并E5到H5
            self.setExcelMergeCell(reportSheet1,5,5,5,8)
            self.setExcelCellBorder(reportSheet1,"E5:H5")
            
            ################################################################################################

            ####################################测试报告结果展示区############################################
            # 将第6行的行高设置为7.5
            self.setExcelRowHight(reportSheet1,6,7.5)
            # 将第7行的行高设置为32.25
            self.setExcelRowHight(reportSheet1,7,32.25)
            # 合并B7到H7
            self.setExcelMergeCell(reportSheet1,7,2,7,8)
            # 将B7到H7单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B7:H7")
            # 设置B7:H7单元格填充
            self.setExcelCellFill(reportSheet1,'B7',"solid","BFBFBF","BFBFBF")
            test_conclusion = self.get_test_conclusion_return()
            self.setExcelCellContent(reportSheet1,7,2,test_conclusion)
            self.setExcelCellContentAlignment(reportSheet1,7,2,"center","center")
            ################################################################################################

            ####################################设备信息展示区############################################
            # 合并B9到D9
            self.setExcelMergeCell(reportSheet1,9,2,9,4)
            #设置B9到D9单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(9,9))
            # 合并E9到H9
            self.setExcelMergeCell(reportSheet1,9,5,9,8)
            # 设置E9到H9单元格边框样式
            self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(9,9))
            # 设置第9行行高21
            self.setExcelRowHight(reportSheet1,9,21)

            for i in range(9, 15):
                # 合并单元格B到D
                self.setExcelMergeCell(reportSheet1,i,2,i,4)
                # 设置单元格边框样式
                self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(i,i))
                # 合并单元格Ei到Hi
                self.setExcelMergeCell(reportSheet1,i,5,i,8)
                # 设置单元格边框样式
                self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(i,i))
                # 设置第i行行高21
                self.setExcelRowHight(reportSheet1,i,21)
                # 设置单元格填充
                self.setExcelCellFill(reportSheet1,'B%d'%i,"solid","00B0F0","00B0F0")
            ################################################################################################

            ####################################测试信息展示区###############################################
            # 合并B17到D17
            self.setExcelMergeCell(reportSheet1,17,2,17,4)
            # 设置B17到D17单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(17,17))
            # 设置B17到D17单元格填充
            self.setExcelCellFill(reportSheet1,'B%d'%17,"solid","4F81BD","4F81BD")
            # 合并E17到H17
            self.setExcelMergeCell(reportSheet1,17,5,17,8)
            # 设置E17到H17单元格边框样式
            self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(17,17))

            # 合并B18到D18
            self.setExcelMergeCell(reportSheet1,18,2,18,4)
            # 设置B18到D18单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(18,18))
            # 设置B18到D18单元格填充
            self.setExcelCellFill(reportSheet1,'B%d'%18,"solid","C0504D","C0504D")
            # 合并E18到H18
            self.setExcelMergeCell(reportSheet1,18,5,18,8)
            # 设置E18到H18单元格边框样式
            self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(18,18))

            # 合并B19到D19
            self.setExcelMergeCell(reportSheet1,19,2,19,4)
            # 设置B19到D19单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(19,19))
            # 设置B19到D19单元格填充
            self.setExcelCellFill(reportSheet1,'B%d'%19,"solid","9BBB59","9BBB59")
            # 合并E19到H19
            self.setExcelMergeCell(reportSheet1,19,5,19,8)
            # 设置E19到H19单元格边框样式
            self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(19,19))

            # 合并B20到D20
            self.setExcelMergeCell(reportSheet1,20,2,20,4)
            # 设置B20到D20单元格边框样式
            self.setExcelCellBorder(reportSheet1,"B%d:D%d"%(20,20))
            # 设置B20到D20单元格填充
            self.setExcelCellFill(reportSheet1,'B%d'%20,"solid","8064A2","8064A2")
            # 合并E20到H20
            self.setExcelMergeCell(reportSheet1,20,5,20,8)
            # 设置E20到H20单元格边框样式
            self.setExcelCellBorder(reportSheet1,"E%d:H%d"%(20,20))

            # 将第21行的行高设置为7.5cm
            self.setExcelRowHight(reportSheet1,21,7.5)
            # 将第I列列宽设置为0.62cm
            self.setExcelColWidth(reportSheet1,'I',0.62)

            # 合并B22到C22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,2,i,3)
                self.setExcelCellBorder(reportSheet1,"B%d:C%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'B%d'%22,"solid","00B0F0","00B0F0")
            # 合并D22到E22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,4,i,5)
                self.setExcelCellBorder(reportSheet1,"D%d:E%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'D%d'%22,"solid","00B0F0","00B0F0")
            # 合并F22到G22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,6,i,7)
                self.setExcelCellBorder(reportSheet1,"F%d:G%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'F%d'%22,"solid","00B0F0","00B0F0")
            # 合并H22到J22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,8,i,10)
                self.setExcelCellBorder(reportSheet1,"H%d:J%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'H%d'%22,"solid","00B0F0","00B0F0")
            # 合并K22到L22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,11,i,12)
                self.setExcelCellBorder(reportSheet1,"K%d:L%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'k%d'%22,"solid","00B0F0","00B0F0")
            # 合并M22到N22
            for i in range(22,41,1):
                self.setExcelMergeCell(reportSheet1,i,13,i,14)
                self.setExcelCellBorder(reportSheet1,"M%d:N%d"%(i,i))
            # 设置单元格填充
            self.setExcelCellFill(reportSheet1,'M%d'%22,"solid","00B0F0","00B0F0")
            
            # 合并J4到N11
            self.setExcelMergeCell(reportSheet1,4,10,11,14)
            self.setExcelCellBorder(reportSheet1,"J%d:N%d"%(4,11))

            # 合并J13到N20
            self.setExcelMergeCell(reportSheet1,13,10,20,14)
            self.setExcelCellBorder(reportSheet1,"J%d:N%d"%(13,20))


            #####################################################文字填充####################################
            
            self.setExcelCellContent(reportSheet1,9,2,"Vendor PN")
            self.setExcelCellContent(reportSheet1,9,5,toTestDrivcePN)
            self.setExcelCellContent(reportSheet1,10,2,"Vendor SN")
            self.setExcelCellContent(reportSheet1,10,5,toTestDrivceSN)
            self.setExcelCellContent(reportSheet1,11,2,"Test Task")
            self.setExcelCellContent(reportSheet1,11,5,toTaskName)
            self.setExcelCellContent(reportSheet1,12,2,"Test Time")
            self.setExcelCellContent(reportSheet1,12,5,toTestTime)
            self.setExcelCellContent(reportSheet1,13,2,"Case Number")
            self.setExcelCellContent(reportSheet1,13,5,toTestNum)
            self.setExcelCellContentAlignment(reportSheet1,13,5,"justify","justify")
            self.setExcelCellContent(reportSheet1,14,2,"Tester")
            self.setExcelCellContent(reportSheet1,14,5,toTestUser)
            self.setExcelCellContent(reportSheet1,17,2,"测试总数")
            self.setExcelCellContent(reportSheet1,17,5,test_case_all_num)
            self.setExcelCellContent(reportSheet1,18,2,"成功用例")
            self.setExcelCellContent(reportSheet1,18,5,test_case_success_num)
            self.setExcelCellContent(reportSheet1,19,2,"失败用例")
            self.setExcelCellContent(reportSheet1,19,5,test_case_fail_num)
            self.setExcelCellContent(reportSheet1,20,2,"跳过用例")
            self.setExcelCellContent(reportSheet1,20,5,test_case_skip_num)


            self.setExcelCellContent(reportSheet1,4,5,toTestDriveName)
            self.setExcelCellContent(reportSheet1,5,5,toTestVD)       # 公司名称
            reportSheet1['E5'].hyperlink = "https://gb.taclink.com/"
            for i in range(4,6,1):
                self.setExcelCellContentAlignment(reportSheet1,i,5,"center","center")
                self.setExcelCellContentAlignment(reportSheet1,i,5,"center","center")
                self.setExcelCellContentFont(reportSheet1,i,5,"微软雅黑",10,True,False,None,"000000")

            for i in range(2,15,2):
                if i >= 10:
                    i = i + 1
                self.setExcelCellContentAlignment(reportSheet1,22,i,"center","center")
            self.setExcelCellContent(reportSheet1,22,2,"用例ID")
            for i,value in enumerate(reportGetTestId,start=23):
                self.setExcelCellContent(reportSheet1,i,2,value)
                self.setExcelMergeCell(reportSheet1,i,2,i,3)
                self.setExcelCellBorder(reportSheet1,"B%d:C%d"%(i,i))
                self.setExcelCellContentAlignment(reportSheet1,i,2,"center","center")
            self.setExcelCellContent(reportSheet1,22,4,"测试项")
            for i,value in enumerate(reportGetCaseTittle,start=23):
                self.setExcelCellContent(reportSheet1,i,4,value)
                self.setExcelMergeCell(reportSheet1,i,4,i,5)
                self.setExcelCellBorder(reportSheet1,"D%d:E%d"%(i,i))
                self.setExcelCellContentAlignment(reportSheet1,i,4,"center","center")
            self.setExcelCellContent(reportSheet1,22,11,"耗时(s)")
            for i,value in enumerate(reportGetTestId,start=23):
                self.setExcelMergeCell(reportSheet1,i,11,i,12)
                self.setExcelCellBorder(reportSheet1,"K%d:L%d"%(i,i))
            self.setExcelCellContent(reportSheet1,22,6,"测试开启(超链接)")
            for i,value in enumerate(reportGetCaseSwitch,start=23): # 耗时
                self.setExcelCellContent(reportSheet1,i,6,value)
                self.setExcelMergeCell(reportSheet1,i,6,i,7)
                value = int(value)
                if  value == 1:
                    testTime = self.reportCaseTestTime(value)
                    self.setExcelCellContent(reportSheet1,i,11,value)         
                    self.reportSheet = wb.create_sheet(title='TestCaseID%d' % (int(reportSheet1['B%d'%(i)].value)) )
                    self.write_verify_data(wb,
                                           reportFilePath,
                                           'TestCaseID%d'%(int(reportSheet1['B%d'%(i)].value)),
                                           toDeviceType,
                                           int(reportSheet1['B%d'%(i)].value)
                                           )
                    reportGetTestIdList.append(self.reportSheet)
                    self.createHyperlinkToSheet(wb,'TestReport','TestCaseID%d'%(int(reportSheet1['B%d'%(i)].value)),"F%d"%(i),value)
                else:
                    self.setExcelCellContent(reportSheet1,i,11,'---')
                self.setExcelCellBorder(reportSheet1,"F%d:G%d"%(i,i))
                self.setExcelCellContentAlignment(reportSheet1,i,6,"center","center")
            self.setExcelCellContent(reportSheet1,22,8,"用例描述")
            for i,value in enumerate(reportGetTestId,start=23):
                self.setExcelMergeCell(reportSheet1,i,8,i,10)
                self.setExcelCellBorder(reportSheet1,"H%d:J%d"%(i,i))
            self.setExcelCellContent(reportSheet1,22,13,"结果")
            for i,value in enumerate(reportGetTestId,start=23):
                self.setExcelMergeCell(reportSheet1,i,13,i,14)
                self.setExcelCellBorder(reportSheet1,"M%d:N%d"%(i,i))

            
            ################################################################################################

            ################################################################################################

            ####################################结果图表展示区###############################################
            # self.reportDrawPieChart(wb,reportFilePath,'TestCaseID%d'%(reportSheet1['B%d'%(i)].value),11,13,GroupA="GroupA",GroupB="GroupB",GroupC="GroupC",GroupD="GroupD"),
            ################################################################################################

            
            # global excel_file_name
            if os.path.exists(reportFilePath) and os.path.isfile(reportFilePath):
                messagebox.showwarning(
                title="提示",
                message=f"文件已存在：\n{reportFilePath}")
            else: 
                wb.save(reportFilePath)
                messagebox.showinfo("成功", "测试报告已生成")
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
    # 获取测试用例的总数，成功数，失败数，跳过数
    def reportTestCaseStatus(self,all_num,success_num,fail_num,skip_num):
        global test_case_all_num,test_case_success_num,test_case_fail_num,test_case_skip_num
        test_case_all_num = all_num
        test_case_success_num = success_num
        test_case_fail_num = fail_num
        test_case_skip_num = skip_num

    def reportCaseTestTime(self,caseTestTime):
        getTime = caseTestTime
        return getTime

    def setExcelCellContent(self,sheet,row,col,content):
        # row 行数
        # col 列数
        # content 内容
        sheet.cell(row=row,column=col).value = content
    def reportCaseTestDate(self,wb,flieName,testName,DataTittleList,DataList,targetSheetNum,targetCellCol):
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+flieName)
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName) + '-' + str(testName) +".xlsx"))

        # 加载工作薄
        recordFile = load_workbook(reportFilePath)
        # 遍历sheetList 和titleList  [1:]从第二个工作表开始
        reportSheets = recordFile.sheetnames[targetSheetNum:]
        for reportSheetName in reportSheets:
            workTargetSheet = recordFile[reportSheetName]
            # 在第一行写入完整的标题列表（从第1列开始）  写入tittle
            for col_index, title in enumerate(DataTittleList, start=1):
                self.setExcelCellContent(workTargetSheet, 1, col_index, title)
                for row_index, row_data in enumerate(DataList, start=0):  # 写入每个tittle下的数据
                    self.setExcelCellContent(workTargetSheet, row_index+2, targetCellCol+1, row_data)
                
            break  
                        
        recordFile.save(reportFilePath)
    
    # 厘米转像素函数
    def cmToPixel(self,cm,dpi=96):
        return cm * dpi / 2.54
    # 创建饼状图
    def reportDrawPieChart(self,wb,flieName,testName,col,raw,GroupA,GroupB,GroupC,GroupD):
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+flieName)
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName) + '-' + str(testName) +".xlsx"))

        # 加载工作薄
        recordDrawPieChartFile = load_workbook(reportFilePath)

        # 创建饼图对象
        recordPieChart = PieChart()

        # 设置数据和标签的引用
        labels = Reference(recordDrawPieChartFile['TestReport'], min_col=2, min_row=17, max_row=20,max_col=3)     # 标签
        data_range = Reference(recordDrawPieChartFile['TestReport'], min_col=5, min_row=17, max_row=20,max_col=8)   # 数据

        # 添加数据到饼图
        recordPieChart.add_data(data_range, titles_from_data=False)
        recordPieChart.set_categories(labels)

        # 设置饼图标题
        # recordPieChart.title = "汇总统计"
        # 设置饼图宽度高度（单位：cm）
        recordPieChart.width = self.cmToPixel(0.252)
        recordPieChart.height = self.cmToPixel(0.122)

        # 将饼图添加到工作表设定位置中
        recordDrawPieChartFile['TestReport'].add_chart(recordPieChart, "J%d"%(raw))


        recordDrawPieChartFile.save(reportFilePath)
    # 创建折线图
    def reportDrawLineChart(self,wb,flieName,testName,col,raw):
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+flieName)
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName) + '-' + str(testName) +".xlsx"))

        # 加载工作薄
        recordDrawLineChartFile = load_workbook(reportFilePath)

    # 创建仪表盘图（圆环图）

    # 获取报告参数  执行测试用例总数
    def getRportParameters_execute_all_number(self):
        all_number = count
        return all_number

    # 获取报告参数  执行测试用例通过数
    def getRportParameters_execute_pass_number(self,pass_number):
        global get_pass_number
        get_pass_number = pass_number
    
    def getRportParameters_execute_pass_number_return(self):
        return get_pass_number

    # 获取报告参数  执行测试用例失败数
    def getRportParameters_execute_fail_number(self,fail_number):
        global get_fial_number
        get_fial_number = fail_number
        return get_fial_number
    
    def getRportParameters_execute_fail_number_return(self):
        return get_fial_number

    # 获取报告参数  执行测试用例错误数
    def getRportParameters_execute_skip_number(self):
        # 错误数包括参数不正常，执行过程不正常等数量
        skip_number = case_count - count
        return skip_number

    # 获取报告参数  执行测试用例成功率
    def getRportParameters_success_rate(self):
        success_rate = 0.8
        return success_rate

    # 获取报告参数  执行测试用例总时间
    def getRportParameters_execute_time(self, all_time):
        global exe_case_time
        exe_case_time = all_time
        # 单位 秒
        return exe_case_time
    def getRportParameters_execute_time_return(self):
        return exe_case_time

    # 获取单独一个测试用例的执行结果  PASS or FAIL
    def getRportParameters_single_result(self,single_test_result):
        single_result.append(single_test_result)

    def init_global_parameters(self):
        global single_result
        single_result = []

    def return_single_test_result(self):
        return single_result

    # 获取测试单个用例起始时间
    def getRportParameters_single_start_time_process(self):
        global return_start_time,retunr_start_time_str
        start_time = time.time()
        start_time_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return_start_time = start_time
        retunr_start_time_str = start_time_str
        return start_time,start_time_str
    
    def getRportParameters_single_start_time(self):
        return return_start_time,retunr_start_time_str
    
    # 获取测试单个用例结束时间
    def getRportParameters_single_end_time_process(self):
        global return_end_time,return_end_time_str
        end_time = time.time()
        end_time_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return_end_time = end_time
        return_end_time_str = end_time_str
        return end_time,end_time_str
    
    def getRportParameters_single_end_time(self):
        return return_end_time,return_end_time_str

    # 计算时间差
    def getRportParameters_single_time_difference(self):
        time_difference = int(return_end_time - return_start_time)
        return time_difference

    # 获取测试用例总数
    def getRportParameters_all_test_case_number(self,file_path,file_name):
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 根据传入得filePath与fileName 组成字符串
        getTestOpCfgFilePath =file_path + file_name 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getTestOpCfgFilePath)
        # 读取Excel文件，不将第一行作为表头
        df = pd.read_excel(getfilePath)
        
        # 检查是否存在第二列（索引为1，因为Python从0开始计数）
        if len(df.shape) < 2 or df.shape[1] < 2:
            print("Excel文件中没有第三列数据")
            return
        # 获取第二列数据
        second_column = df.iloc[:, 1]

        # 计算测试用例数
        global case_count
        case_count = second_column.count()
        
        return case_count
    
    # 获取测试开启数量
    def getRportParameters_test_case_will_run(self,file_path,file_name):
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 根据传入得filePath与fileName 组成字符串
        getTestOpCfgFilePath =file_path + file_name 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getTestOpCfgFilePath)
        # 读取Excel文件，不将第一行作为表头
        df = pd.read_excel(getfilePath, header=None)
        
        # 检查是否存在第二列（索引为1，因为Python从0开始计数）
        # 检查DataFrame结构是否正常
        if len(df.shape) < 2:
            print("错误：Excel文件数据结构异常")
            return
        if df.shape[1] <= 2:
            print(f"错误：Excel文件只有{df.shape[1]}列，没有C列")
            return
        
        # 获取第二列数据
        second_column = df.iloc[2:, 2]
        second_column = second_column.astype(int)
        # 计算值为1的数量
        global count
        count = (second_column == 1).sum()
        
        return count

    # 给出测试结论
    def get_test_conclusion_return(self):
        return self_conclusion
    def get_test_conclusion(self,conclusion):
        global self_conclusion
        if conclusion < 1:
            self_conclusion = "PASS"
        # elif conclusion >=1 and conclusion < 6: # 设置获取到的不合格数量的判定容忍值，例如获取到低于10的不合格数量，则判定为Pass，
        #     self_conclusion = "Pass"
        else:
            self_conclusion = "FAIL"
            
    def exchange_result_state(self,Label):
        global display_label
        display_label = Label

    def return_label(self):
        r_dis_label = display_label
        return r_dis_label

    def get_result_state(self,tset_result):
        global tset_result_global
        tset_result_global = tset_result

    def set_result_state(self,display_label):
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
                "bg": "#FFD764",  # 黄色
                "fg": "white",
                "text": "TESTING"
            },
            "NotStarted":{
                "bg": "#687783",  # 灰色
                "fg": "white",
                "text": "NotStarted"
            }
        }
        # self.final_result = "PASS"
        state = tset_result_global
        show_result_config = self.display_styles[state]
        display_label.config(
            text=show_result_config["text"],
            background=show_result_config["bg"],
            foreground=show_result_config["fg"],
            font=("SimHei", 10, "bold"),  # 加粗字体，支持中文
            padding=(10, 2)  # 内边距（左右10px，上下2px），避免文字贴边
        )

    # 保存.bin文件
    def save_bin_file(self,task_name=None,sn=None):
        # 获取当前时间
        now = datetime.datetime.now()
        # 获取当前文件路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 文件路径中的目标key
        target_keyword = "RDI-V8.5.8.1"
        # 初始化目标路径
        target_path = None
        # 最大遍历层数
        max_level = 10
        current_path = os.path.abspath(current_dir)

        for level in range(max_level):
            if os.path.basename(current_path) == target_keyword:
                target_path = current_path
                break
            # 获取上一级目录
            parent_path = os.path.dirname(current_path)
            
            # 如果已经到根目录（无法再向上），终止循环
            if parent_path == current_path:
                break

            # 更新当前路径为父目录，继续下一次循环
            current_path = parent_path

        # 创建文件路径
        itla_pcb_output_bin_path = target_path + "/log/TEST/BIN"+"/" + task_name
        if not os.path.exists(itla_pcb_output_bin_path): 
            os.makedirs(itla_pcb_output_bin_path)
        itla_pcb_output_bin_file = itla_pcb_output_bin_path + "/" + sn + "-"+ now.strftime("%Y%m%d%H%M%S") + ".bin"

        return itla_pcb_output_bin_file