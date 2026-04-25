'''
Author: Created by Geralt on {time}
Last Modified: Last Modified by Geralt on {time}
File Name: {fileName}
File Format: {fileFormat}
Project Name: {projectName}
Project Version: {projectVersion}
Project Description: {projectDescription}
'''
import os
from openpyxl import load_workbook
import pandas as pd

class OPTION_SELECT(object):
    # 通过读取外部文件，获取自动测试时需要测试输出的测试结果项
    def getTestOptionConfig(self):
        # 从指定路径加载参数配置文件。配置文件中会包含
        config_dict = {}
        #动态获取配置文件的路径
        cfgFilePath = 'cfg\\testSelectionOption.txt'
        #获取当前脚本的路径
        scriptDir = os.path.dirname(os.path.abspath(__file__))
        # file_path = '%s/%s' % (os.environ.get('cfg'),cfgFileName)
        filePath = os.path.join(scriptDir,cfgFilePath)
        try:
            with open(filePath, 'r',encoding='utf-8') as file:
                for line in file:
                    #去除行尾的换行符，并跳过空行或注释（以#开头）
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    # 将每一行分割成键值对
                    key,value = line.split('=',1)
                    config_dict[key.strip()] = value.strip()
                global ATH_testReport,ATH_testTemp,ATH_testHighTemp,ATH_testLowTemp,ATH_testNormalTemp
                ATH_testReport = config_dict["testReport"]
                ATH_testTemp   = config_dict["testTemp"]
                ATH_testHighTemp = config_dict["testHighTemp"]
                ATH_testLowTemp  = config_dict["testLowTemp"]
                ATH_testNormalTemp = config_dict["testNormalTemp"]
        except FileNotFoundError:
            print('配置文件%s未找到，请检查文件路径。\n' % filePath)
        except Exception as e:
            print('读取配置文件时发生错误：%s \n' % e)

    def getTestOptionConfigId(self,filePath):
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['TestCase']

        testOpCfgId = []
        for row in paramCfgSheet.iter_rows(min_row=3, max_row=paramCfgSheet.max_row, max_col=1):
            cell = row[0] # 第一列的单元格
            if cell.value is not None:  # 如果单元格值不为空
                testOpCfgId.append(cell.value)
        return testOpCfgId
    
    def getCaseTittle(self,filePath):
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['TestCase']

        caseTittle = []
        for row in paramCfgSheet.iter_rows(min_row=3, max_row=paramCfgSheet.max_row, max_col=2):
            cell = row[1] # 第二列的单元格
            if cell.value is not None:  # 如果单元格值不为空
                caseTittle.append(cell.value)
        return caseTittle
    
    def getTaseCaseSwitch(self,filePath):
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['TestCase']
        testOpCfgSwitch = []
        for row in paramCfgSheet.iter_rows(min_row=3, max_row=paramCfgSheet.max_row, max_col=3):
            cell = row[2] # 第三列的单元格
            if cell.value is not None:  # 如果单元格值不为空
                testOpCfgSwitch.append(cell.value)
        return testOpCfgSwitch
        
    def getReportSwitch(self,filePath,fileName):
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # 根据传入得filePath与fileName 组成字符串
        getTestOpCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getTestOpCfgFilePath)
        workbook = load_workbook(getfilePath)
        paramCfgSheet = workbook['TestCase']
        testReportwitch = paramCfgSheet.cell(row=2, column=3).value
        
        return int(testReportwitch)
    def getTestOptionConfig_excel(self,filePath,fileName):
        '通过读取excel文件，获取自动测试时的测试用例'
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 根据传入得filePath与fileName 组成字符串
        getTestOpCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getTestOpCfgFilePath)
        caseId = self.getTestOptionConfigId(getfilePath)
        key = self.getCaseTittle(getfilePath)
        value = self.getTaseCaseSwitch(getfilePath)
        caseSwith = value
        caseName = dict(zip(key,value))
        getCaseId = dict(zip(key,caseId))

        return (caseId,caseName,caseSwith,getCaseId)
    
    def getTestTaskNum(self,filePath,fileName):
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 根据传入得filePath与fileName 组成字符串
        getTestOpCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getTestOpCfgFilePath)

        df = pd.read_excel(getfilePath,header=None)

        #统计测试开启数量  df[2]表示取出第C列即测试开启的1数量   value_counts()统计这一列中每个唯一值出现的次数。get(key,default)
        count = df[2].value_counts().get(2,0)

        return count
