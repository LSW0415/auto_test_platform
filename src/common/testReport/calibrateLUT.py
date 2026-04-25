"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1 生成LUT查找表
 * 根据校准数据生成LUT内容
 * 路径：src/project/TEST/自定义文件夹名称/cal/自定义查找表名称.xlsx文件
 *
******************************************************************************
"""

import os
import re
import sys
import openpyxl as xl
from openpyxl.styles import Font,Alignment,PatternFill,Side,Border,numbers
from openpyxl.drawing.image import Image as OPimage
from openpyxl.chart import LineChart,Reference
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment

class CLIBRATE_LUT(object):
    # 生成LUT查找表文件
    def generateCalLUT(self,folderName,filename,sheetName,sheetIndex=0):
        calLUTFilePath_str =  folderName + "/" + filename + ".xlsx"
        # getScriptDir = os.path.dirname(os.path.abspath(__file__))
        getScriptDir = os.getcwd()

        # 路径拼接
        calLUTFilePath = os.path.join(getScriptDir,calLUTFilePath_str)

        # 如果该路径下没有对应文件
        if not os.path.exists(calLUTFilePath):
            # 创建Excel文件
            calFile = xl.Workbook()
            calFileSheet = calFile.create_sheet()
            calFile.save(calLUTFilePath_str)

        # 加载Excel文件
        calFile = xl.load_workbook(calLUTFilePath,data_only=True)
        if 'Sheet' in calFile.sheetnames:
            calFile.remove(calFile['Sheet']) # 删除默认的Sheet
        elif 'Sheet1' in calFile.sheetnames:
            calFile.remove(calFile['Sheet1'])
        # 设置sheet名称
        calFlieSheetName = sheetName
        calFileSheet = calFile.create_sheet(title=calFlieSheetName,index=sheetIndex)
        calFile.save(calLUTFilePath)

    # 记录校准数据
    def recordData(self,wb,fileName,testName,list1,list2):
        _SaveRecordDataFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST')
        reportFilePath = os.path.join(_SaveRecordDataFileDir, (str(fileName) + str(testName) + ".xlsx"))

        sheet2 = wb.create_sheet(title="Data")
        sheet2.cell(row=1,column=1).value = "序号"
        sheet2.cell(row=1,column=2).value = "_SET"
        sheet2.cell(row=1,column=3).value = "_SMU"

        sheet2.nunber_format = '0.00'

        for i in range(len(list1)):
            sheet2.cell(row=i+2,column=1).value = i
            sheet2.cell(row=i+2,column=2).value = list1[i]
            sheet2.cell(row=i+2,column=3).value = list2[i]
        max_row = len(list1)
        chartValues = Reference(sheet2, min_col=2, min_row=1, max_col=2, max_row=max_row)
        TchartCategory = Reference(sheet2, min_col=5, min_row=2, max_col=5, max_row=max_row)
        
        case0Chart = LineChart()
        case0Chart.title = "校准数据"
        case0Chart.style = 13
        case0Chart.y_axis.title = "设置值"
        case0Chart.x_axis.title = "源表值"
        case0Chart.add_data(chartValues, titles_from_data=False)
        case0Chart.set_categories(TchartCategory)
        case0Chart.width =  15
        case0Chart.height = 8
        sheet2.add_chart(case0Chart, "K4")

        wb.save(reportFilePath)

    # 记录校准数据  
    def  record_cal_data(self,filePath,fileName,sheet_name,headers_title,retention_data):  #testTotalResult='PASS'
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # 根据传入得filePath与fileName 组成字符串
        getParameterCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getParameterCfgFilePath)
        # 
        
        
        try:
            # 检查文件是否存在，不存在则创建
            if not os.path.exists(getfilePath):
                # 这里可以添加创建新Excel文件的逻辑
                from openpyxl import Workbook
                wb = Workbook()
                # 移除默认创建的工作表
                default_sheet = wb.active
                wb.remove(default_sheet)
            else:
                # 加载现有文件
                wb = load_workbook(getfilePath)
            
            # 检查ORI_DATA工作表是否存在，不存在则创建
            if sheet_name not in wb.sheetnames:
                ws = wb.create_sheet(title=sheet_name)
                # 设置表头样式
                header_font = Font(bold=True, color="000000")
                header_align = Alignment(horizontal="center", vertical="center")
                
                # 假设第一行为表头，可根据实际情况修改
                headers = headers_title # ["序号", "校准项", "校准值", "标准值", "偏差", "校准时间", "操作员"]
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col)
                    cell.value = header
                    cell.font = header_font
                    cell.alignment = header_align
                    # 自动调整列宽
                    ws.column_dimensions[get_column_letter(col)].width = len(header) + 2
            else:
                ws = wb[sheet_name]
            
            # 确定数据起始行（从已有数据的下一行开始）
            start_row = ws.max_row + 1
            
            # 写入留存数据
            for row_idx, data_row in enumerate(retention_data, start_row):
                for col_idx, value in enumerate(data_row, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)
            
            # 保存文件
            wb.save(getfilePath)
            print(f"留存数据已成功保存到 {getfilePath} 的 {sheet_name} 工作表")
            
            return True
            
        except Exception as e:
            print(f"保存留存数据时发生错误: {str(e)}")
            return False