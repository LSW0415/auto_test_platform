import os
import sys
import time
from openpyxl import load_workbook
from openpyxl.chart import PieChart, LineChart, Reference, Series
from openpyxl.chart.title import Title
from openpyxl.chart.axis import DateAxis
from openpyxl.chart.text import Text
from openpyxl.chart.data_source import StrRef
from openpyxl.drawing.line import LineProperties

class CHART_DRAWING(object):
    def __init__(self):
        pass
    
    '''
    D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\log\TEST\REPORT_EX\REPORT_EX_CD25081800011_0901_1403.xlsx
    代码示例：
        cd=CHART_DRAWING()
        flieName = f"REPORT_EX"
        testName = F"CD25081800011_0901_1403"
        cd.reportDrawPieChart(flieName,testName,13)
    '''
    # 厘米转像素函数
    def cmToPixel(self,cm,dpi=96):
        return cm * dpi / 2.54
    
    # 绘制饼状图
    def reportDrawPieChart(self,flieName,testName,raw):
        os.environ['LOG_DIR'] = f'D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\log'
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+flieName)
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName) + '_' + str(testName) +".xlsx"))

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
        print(f"已完成绘制饼图: {reportFilePath}")
    
    # 绘制折线图
    def reportDrawLineChart(self,flieName,testName, sheet_name="Sheet1", chart_title="数据折线图", chart_position="H8"):
        os.environ['LOG_DIR'] = f'D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\log'
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST\\'+flieName)
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(flieName) + '_' + str(testName) +".xlsx"))

        # 检查文件是否存在
        if not os.path.exists(reportFilePath):
            raise FileNotFoundError(f"文件不存在: {reportFilePath}")
        
        # 加载工作簿
        workbook = load_workbook(reportFilePath)

        # 检查工作表是否存在
        if sheet_name not in workbook.sheetnames:
            raise ValueError(f"工作表不存在: {sheet_name}")
        
        # 获取工作表
        sheet = workbook[sheet_name]

        # 确定数据范围（假设数据从第1行开始，且有标题行）
        # 找到最后一行有数据的行号
        max_row = sheet.max_row
        if max_row < 2:  # 至少需要标题行和一行数据
            raise ValueError("数据行数不足，至少需要2行（标题行+数据行）")
        
        # 创建折线图对象
        line_chart = LineChart()
        line_chart.title = Title(Text(strRef=StrRef(chart_title)))
        line_chart.style = 13  # 设置图表样式

        # 设置X轴（A列数据）
        x_axis = Reference(sheet, min_col=1, min_row=2, max_row=max_row)
        # 设置X轴标签
        line_chart.set_categories(x_axis)

        # 设置Y轴数据系列（B列和C列）
        # B列数据
        data_b = Reference(sheet, min_col=2, min_row=1, max_row=max_row)
        series_b = Series(data_b, title_from_data=True)
        series_b.graphicalProperties.line = LineProperties(solidFill="FF0000")  # 红色
        line_chart.append(series_b)
        
        
        
        # 设置坐标轴标题
        line_chart.x_axis.title = sheet['A1'].value  # 使用A列标题作为X轴标题
        line_chart.y_axis.title = sheet['B1'].value  # 使用D列标题作为Y轴标题
        
        # 将图表添加到工作表
        sheet.add_chart(line_chart, chart_position)
        
        # 保存工作簿
        workbook.save(reportFilePath)
        print(f"已完成绘制折线图: {reportFilePath}")

if __name__ == "__main__":
    cd=CHART_DRAWING()
    flieName = f"REPORT_EX"
    testName = f"CD25081800011_0901_1403"

    # 绘制饼图
    cd.reportDrawPieChart(flieName,testName,13)
    # 绘制折线图
    cd.reportDrawLineChart(flieName,testName,sheet_name="TestCaseID3")