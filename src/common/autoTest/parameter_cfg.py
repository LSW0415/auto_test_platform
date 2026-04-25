'''
Author: Created by Geralt on {time}
Last Modified: Last Modified by Geralt on {time}
File Name: {fileName}
File Format: {fileFormat}
Project Name: {projectName}
Project Version: {projectVersion}
Project Description: {projectDescription}
'''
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

class PARAMETER_CFG(object):
    # 通过读取外部文件，获取脚本所需的参数
    def getParameterConfig(self):
        parameterConfig_dict = {}

        ParameterCfgFilePath = 'project\TEST\_A_T_50G_PON_WD_OPM\cfg\parameterConfig.txt'

        # 获取当前脚本的路径
        scriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 拼接路径
        filePath = os.path.join(scriptDir,ParameterCfgFilePath)
        parameterConfig = []

        try:
            with open(filePath, 'r',encoding='utf-8') as pfile:
                for line in pfile:
                    #去除行尾的换行符，并跳过空行或注释（以#开头）
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    # 将每一行分割成键值对
                    key,value = line.split('=',1)
                    parameterConfig_dict[key.strip()] = value.strip()
                
                global setTesters,ATH_ReportFileName,set_CalLutFileName,set_CalLutFilePath,set_TestDevType,set_ReleaseVersion,set_isDebug,set_localMammepFilePath,set_localMammepFileName
                # 获取到的参数都是string类型
                set_TestDevType      = parameterConfig_dict["setTestDevType"]
                setTesters           = parameterConfig_dict["setTexters"]
                ATH_ReportFileName   = parameterConfig_dict["ReportFileName"]
                set_CalLutFileName   = parameterConfig_dict["CalibrateLutFileName"]
                set_CalLutFilePath   = parameterConfig_dict["CalibrateLutFileDir"]
                set_ReleaseVersion   = parameterConfig_dict["isReleaseVersion"]
                set_isDebug          = parameterConfig_dict["isDebug"]
                set_localMammepFilePath = parameterConfig_dict["localMemapFilePath"]
                set_localMammepFileName = parameterConfig_dict["localMemapFileName"]
                parameterConfig.append(setTesters)
                parameterConfig.append(set_TestDevType)
                parameterConfig.append(ATH_ReportFileName)
                parameterConfig.append(set_CalLutFileName)
                parameterConfig.append(set_CalLutFilePath)
                parameterConfig.append(set_ReleaseVersion)
                parameterConfig.append(set_isDebug)
                parameterConfig.append(set_localMammepFilePath)
                parameterConfig.append(set_localMammepFileName)
        except FileNotFoundError:
            self.Printf('配置文件%s未找到，请检查文件路径。\n' % filePath)
        except Exception as e:
            self.Printf('读取配置文件时发生错误：%s \n' % e)

        return parameterConfig

    def getParameterName(self,filePath):
        # 加载工作簿和工作表
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['参数配置']

        # A列 参数名 遍历 获取非空单元格的值（从A列第2行开始，跳过标题行）
        paramCfgNames = []
        for row in paramCfgSheet.iter_rows(min_row=2, max_row=paramCfgSheet.max_row, max_col=1):
            cell = row[0] # 第一列的单元格
            if cell.value is not None:  # 如果单元格值不为空
                paramCfgNames.append(cell.value)
        return paramCfgNames
    def getParameterValue(self,filePath):
        # 加载工作簿和工作表
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['参数配置']

        # B列 参数明对应的值 遍历 获取非空单元格的值（从B列第2行开始，跳过标题行）
        paramCfgValue = []
        for row in paramCfgSheet.iter_rows(min_row=2, max_row=paramCfgSheet.max_row, max_col=2):
            cell = row[1] # 第一列的单元格
            if cell.value is not None:  # 如果单元格值不为空
                paramCfgValue.append(cell.value)
        return paramCfgValue
    
    def getSetValue(self,filePath):
        # 加载工作簿和工作表
        workbook = load_workbook(filePath)
        paramCfgSheet = workbook['参数配置']

        # B列 参数明对应的值 遍历 获取非空单元格的值（从B列第2行开始，跳过标题行）
        paramCfgValue = []
        for row in paramCfgSheet.iter_rows(min_row=2, max_row=paramCfgSheet.max_row, max_col=3, min_col=3,values_only=True):
            # cell = row[3] # 第一列的单元格
            if row[0] is not None:  # 如果单元格值不为空
                paramCfgValue.append(float(row[0]))
        return paramCfgValue
    def getParameterConfig_excel(self,filePath,fileName):
        '通过读取excel文件的方式读取测试参数'
        # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # 根据传入得filePath与fileName 组成字符串
        getParameterCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getParameterCfgFilePath)
        key = self.getParameterName(getfilePath)
        value = self.getParameterValue(getfilePath)
        paramCfgDict = dict(zip(key,value))
        
        return paramCfgDict
    
    def getSetParameter_excel(self,filePath,fileName):
        '通过读取excel文件的方式读取设置的测试参数'
        getScriptDir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # 根据传入得filePath与fileName 组成字符串
        getParameterCfgFilePath =filePath + fileName 
        # 拼接路径
        getfilePath = os.path.join(getScriptDir,getParameterCfgFilePath)
        key = self.getParameterName(getfilePath)
        value = self.getSetValue(getfilePath)
        paramSetDict = dict(zip(key,value))
        
        return paramSetDict




