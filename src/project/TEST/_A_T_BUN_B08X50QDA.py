"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用  
 * BUN-B08X50QDA
 * v0.3  代码适配QSFP112 1U老化升级 高温70-80℃   适配自动化测试平台UI
 * memmap: 把Q28/90°的memmap按老化的来
 * 先对传感器的进行校准
    * 连接 BUN-G06N25SFA
    * 1、PTC 的 PWM
    * RT_EVB_CTRL_DUT_CaseTEMP_MODE  1=Cfg

    * 2、通道选择 通道使能  RT_EVB_CTRL_DUT0_EN
    * RT_EVB_CTRL_PTC_DUTY 脚本控制占比

    * 3、DDM_ADC_DUT0_TEMP   传感器的温度
    * 要读模块的温度做为DDM

    * 3、DDM_DUT0_TEMP  模块温度  

 * 通过读取参数，按照参数进行温度等设置
 * 使用方式：
 * 1、启动UI界面前先不用连接温箱bert板，在启动完成后在进行连接。
 * 2、点击“执行脚本”进入脚本测试页面，此时连接bert板，后续点击测试即可。
 *
******************************************************************************
"""
import os
import sys
import time
import instrument
import statistics
import datetime
import openpyxl as xl
from device.eeprom.i2c import *
from common import converter
from common.converter import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from instrument.bert._qsfp28 import _BERT as BERT
from instrument.TEC.tec import TEC
from instrument import i2cm

from common.autoTest.parameter_cfg import PARAMETER_CFG as pCFG
from common.autoTest.option_select import OPTION_SELECT as oSelect
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from rdi.i2cm import cmd as _RDI_I2CM_CMD
from common.testReport import report
from common.testReport.report import REPORT 
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG

tecCtrlBoardAddr = 0xFFFFFFFF
ddm_dut_shell_addr = 0xA0
aParamTable = {
    # 0:{
    #     'RT_EVB_CTRL_DUT_CaseTEMP' : 0x40,
    #     'RT_EVB_CTRL_DUT_EN' : 0x4C,
    #     'DDM_DUT_TEMP' : 0x50,
    # },
    0:{
        'RT_DUT_TYPE' : 0x41,                  # RT_DUT_TYPE FF[00].41   设置TYPE
        'RT_DUT_CTRL' : 0x40,                  # RT_DUT_CTRL0 FF[00].40 设置模块POWER
        'DDM_DUT_CaseTEMP' : 0x68,             # DDM_DUT_CaseTEMP FF[00].68-69
        'RT_EVB_CTRL_TEMP_CTRL_Enable' : 0x70, # RT_EVB_CTRL_TEMP_CTRL_Enable FF[00].70.1  即设置70.3为1   使能模块控制
        'RT_EVB_CTRL_DUT_CaseTEMP'  : 0x71,    # RT_EVB_CTRL_DUT_CaseTEMP FF[00].71-72 设置控制温度
    },
    
}

# 子板地址
subBoardAddr = {
    0:0x00000870,
    1:0x00000872,
    2:0x00000874,
    3:0x00000876,
    4:0x00000878,
    5:0x0000087A,
    6:0x0000087C,
    7:0x0000087E,
}



class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

class PROJECT_CMD(_RDI_CMD,REPORT,BERT):
    def run(self,cmd_file=None):
        # 这里可以添加启动时需要执行的代码，例如创建 PROJECT_CMD 实例并调用相关方法
        # 设备基础信息
        global _vendorPN,_vendorName,_vendorSN,_dateCode,_fwId,_fwVersion,_machineState
        global get_rdi,_instrument

        # 当前测试结果

        self.pass_num = 0
        self.fail_num = 0

        # 测试参数
        global getParam,getTestId,getTestName,saveFileName,getTestIdDict
        testFilePath = 'project/TEST/_A_T_BUN_B08X50QDA/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()


        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        self.testP_cfg = pCFG() # 创建一个参数配置类的实例
        self.testO_cfg = oSelect()  # 创建一个测试项类的实例
        getParam  = self.testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
        (getTestId,getTestName,getCaseSwith,getTestIdDict) = self.testO_cfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
        getReportSwith = self.testO_cfg.getReportSwitch(testFilePath,testOpFileName)

        isRV = getParam['isReleaseVersion']  #根据设备是否处于研发阶段，关联对应的memmap
        memPath = getParam['localMemapFilePath']
        mamName = getParam['localMemapFileName']
        saveFileName = getParam['ReportFileName']
        sMemmap = None
        
        (get_i2cm,get_info) = self.transfer_connect_device_info()
        self.get_ui_memmap(sMemmap,isRV,memPath,mamName)


        _vendorPN = _from__110_F001_20.GetVendorPN()
        GENERATE_REPORT.get_device_PN(self, _vendorPN)
        _vendorName = _from__110_F001_20.GetVendorName()
        GENERATE_REPORT.get_vendor_name(self, _vendorName)
        _vendorSN   = _from__110_F001_20.GetVendorSN()
        GENERATE_REPORT.get_device_SN(self, _vendorSN)
        _dateCode   = _from__110_F001_20.GetDateCode()
        _fwId       = _from__110_F001_20.GetFwId()
        _fwVersion  = _from__110_F001_20.GetFwVersion()
        _machineState = _from__110_F001_20.GetStateMachine()


        

        rdi_i2cm_cmd = _RDI_I2CM_CMD.RDI_CMD()
        get_info_vInterface= rdi_i2cm_cmd.return_vInterface()
        (get_rdi,get_m_i2c) = rdi_i2cm_cmd.preloop(
            vInterface=get_info_vInterface,
            vDutAddr=get_info['vDutAddr'],
            bCMIS=get_info['_bCMIS'],
            )

        _instrument = instrument.Instrument()

        self._eeprom = EEPROM(get_m_i2c, 0xA0, 'AT24C512')


        self.tec_object = TEC(_instrument,sType="BUN", sName="BUN-B08X50QDA")
        # self._set_bert = BERT(_instrument,0,sName='2CH-QSFP28')

        TEC_vendorPN = self.tec_object.getVendorPN()
        TEC_vendorSN = self.tec_object.GetVendorSN()
        print("设备信息：\n" , end='')
        print("设备PN: %s \n" % TEC_vendorPN , end='')
        print("设备SN: %s \n" % TEC_vendorSN , end='')
        

        report.REPORT.init_global_parameters(self)

        # 执行测试前，读取用例数等信息
        if getReportSwith == 1:
            # 获取测试用例总数
            self.test_case_all_num = report.REPORT.getRportParameters_all_test_case_number(self,testFilePath,testOpFileName)
            # 获取将要执行的测试用例数
            self.test_case_run_num = report.REPORT.getRportParameters_test_case_will_run(self,testFilePath,testOpFileName)
            self.test_case_skip_num = self.test_case_all_num  - self.test_case_run_num

        else:
            print('未开启测试报告保存，需要注意手动留存数据！！！！！！')

        self.toleranceVAPD = 0.005    #
        self.toleranceADC  = 0x05
        try:
            self.upload_flag = 0
            # 进入到自动测试流程
            self.device_uid = UPLOAD_LOG().return_get_uid()
            print("dev_uid: %s \n" % self.device_uid)
            self.do_auto_test(args="")  # 将args设置为空字符串
            
        except Exception as e:
            # time.sleep(0.3)
            # self.CFG_SET("RT_EVB_CTRL_DUT_CaseTEMP_EN",0)
            # time.sleep(0.3)
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

            self.tec_object.tec_write(aParamTable[0]['RT_DUT_TYPE'],0)
            time.sleep(0.2)
            callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_TYPE'],1)
            if callback_read == 0:
                print("设置制热失能成功 type=%s\n" % callback_read, end='')
            else:
                print("设置制热失能失败 type=%s\n" % callback_read, end='')
            time.sleep(0.3)
            # 2、设置DUT POWER RT_DUT_CTRL_MOD_LOWPWR 0x40.1 置0    即RT_DUT_CTRL0置1 
            self.tec_object.tec_write(aParamTable[0]['RT_DUT_CTRL'],3)
            time.sleep(0.2)
            callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_CTRL'],1)
            if callback_read == 3:
                print("设置DUT LOW POWER 成功 Value= %s\n" % callback_read, end='')
            else:
                print("设置DUT LOW POWER 失败 Value=%s\n" % callback_read, end='')
            
            # 4、温度控制使能
            self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],0)
            time.sleep(0.2)
            callback_read_value = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
            if callback_read_value == 0:
                print("温度控制失能成功 Value= %s\n" % callback_read_value, end='')
            else:
                print("温度控制失能失败 Value=%s\n" % callback_read_value, end='')
            time.sleep(0.3)

    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

    # 读取设定的参数值
    def read_set_parameter(self):
        testFilePath = 'project/TEST/_A_T_BUN_B08X50QDA/cfg/'
        testFileName = 'parameterData.xlsx'
        read_set_param = self.testP_cfg.getSetParameter_excel(testFilePath,testFileName)
        return read_set_param
    
    def recordVerifyData(self,record_num,TEC_TEMP_List,CASE_TEMP_List):
        report.REPORT.record_TEC_verify_data(self,record_num,TEC_TEMP_List,CASE_TEMP_List)

    def do_auto_test(self, args):
        'auto_test --- auto test process'
        _mea_statistical_time_list = []
        get_read_setParam = self.read_set_parameter()
        # 获取到设定的参数值
        self.alarmCaseTempMax = get_read_setParam['alarmCaseTempMax']
        self.alarmCaseTempMin = get_read_setParam['alarmCaseTempMin']
        self.normalTempMax = get_read_setParam['normalTempMax']
        self.normalTempMin = get_read_setParam['normalTempMin']
        self.targetTecTempH = get_read_setParam['targetTecTempH']
        self.targetTecTempL = get_read_setParam['targetTecTempL']
        self.selectDut = int(get_read_setParam['selectDut'])
        self.ddmDutType = int(get_read_setParam['dutType'])


        self.tec_temp_list = []
        self.case_temp_list = []

        func = [self.test_temp_H_0, self.test_temp_L_1]   # 执行传感器温度校准阶段只打开用例1的开启设置

        self.test_temperaqure_cycling(aParamTable[0])

        for test_case in range(len(getTestId)):
            test_case_name = f'test_case_{test_case}'
            test_case_switch = getTestName[test_case_name]
            if test_case_switch == "1":
                logTime = self.time_title()
                print('%s -- 开始执行测试用例： ' % (logTime), end='')
                (mea_start_time,mea_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)

                func[test_case]()

        
        if self.upload_flag == 1:
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.reportTestCaseStatus(
                self,
                all_num=self.test_case_run_num,     # 测试用例执行总数
                success_num=1,                      # 测试用例执行后成功数
                fail_num=0,                         # 测试用例执行后失败数
                skip_num=self.test_case_skip_num    # 测试用例未执行数
            )
        
            (mea_end_time,mea_end_time_str) = report.REPORT.getRportParameters_single_end_time_process(self)
            _mea_statistical_time_list.append((mea_end_time-mea_start_time))
            _all_statistical_time = int(sum(_mea_statistical_time_list))
            report.REPORT.getRportParameters_execute_time(self,_all_statistical_time)

            self.recordVerifyData(getTestIdDict[test_case_name],self.tec_temp_list,self.case_temp_list)
            self.tec_temp_list.clear()
            self.case_temp_list.clear()

            # 上传测试报告准备
            file_up_one_level_name = str("BUN_G06N25SFA".split("_")[0])   # 截取出来的upload会做为TEST目录下的一级子目录
            # 测试报告文件
            # 测试报告
            workbook = xl.Workbook()
            if 'Sheet' in workbook.sheetnames:
                workbook.remove(workbook['Sheet']) # 删除默认的Sheet
            now = datetime.datetime.now()
            report.REPORT.reportFile(
                    self,
                    wb = workbook,
                    flieName = "BUN_B08X50QDA",
                    toTestDrivcePN = _vendorPN,    # PN
                    toTestDrivceSN = _vendorSN,    # SN
                    toTestDriveName = "BUN_B08X50QDA",
                    toTestVD = _vendorName,
                    toTaskName = "BUN_B08X50QDA",      # 本次测试任务名称
                    toTestTime = _all_statistical_time,          # 本次测试总耗时
                    toTestNum = self.test_case_all_num,               # 本次测试用例总数
                    toTestUser = "Geralt.Liao",
                    toTestProjecName = "_A_T_BUN_B08X50QDA",  # 关联了脚本名称对应的配置文件夹
                    toDeviceType = "BUN",
                    now = now

                )
            _SaveExcelFileDir = '%s\\%s' % (os.environ.get('LOG_DIR'),'TEST\\'+file_up_one_level_name+'\\'+"BUN_B08X50QDA")
            if not os.path.exists(_SaveExcelFileDir):
                os.makedirs(_SaveExcelFileDir) 
                # 测试报告路径
            
            reportFilePath = os.path.join(_SaveExcelFileDir, (str("BUN_B08X50QDA")+ "-" + now.strftime("%Y%m%d%H%M%S") +".xlsx"))
            # 上传测试报告
            try:
                UPLOAD_LOG().upload_test_log_document(self.device_uid,reportFilePath,"测试日志")
            except Exception as e:
                print(e)

    # 温度测试
    def test_temperaqure_cycling(self,param_table):
        try:
            # 检测当前温箱温度是否处于常温  TEC温度
            # # 读取PTC当前温度
            # readTecTemp = ToTemperature(ListToUint(self.tec_object.read(0xFFFFFFFF,aParamTable[self.selectDut]['DDM_DUT_TEMP'],2)))   #.
            # 读取模块壳温
            readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))

            logTime = self.time_title()
            print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
            if self.normalTempMin <= readCaseTemp <= self.normalTempMax:
                print('%s -- 符合测试条件，开始温度测试\n' % logTime, end='')
            else:
                print('%s -- 温箱温度不符合测试范围，开始恢复到常温\n' % logTime, end='')
                # self.tec_ctl_en_state(0)
                while True: # 开始持续检测温度
                    # 读取模块壳温
                    readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
                    if self.normalTempMin <= readCaseTemp <= self.normalTempMax:
                        # 检测TEC温度所使用的判断依据
                        logTime = self.time_title()
                        print('\n', end='')
                        print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
                        print('%s -- 符合测试条件，开始温度测试\n', end='')
                        break
                    else:
                        print('.', end='')
                        time.sleep(1)
        except Exception as e:
            print(e)

    # TEC状态控制
    def tec_ctl_en_state(self,ctl):
        # self.isTecEnable = self.CFG_GET(aParamTable[0]['TEC_ENABLE_STATE'])  # 0 表示失能状态  F表示使能状态
        self.isTecEnable = self.tec_object.tec_read(aParamTable[0]['TEC_ENABLE_STATE'],1)
        if ctl == 0:
            # self.CFG_SET(aParamTable[0]['TEC_ENABLE_STATE'], (ctl))
            self.tec_object.tec_write(aParamTable[0]['TEC_ENABLE_STATE'],ctl)
        else:
            # self.CFG_SET(aParamTable[0]['TEC_ENABLE_STATE'], (ctl))
            self.tec_object.tec_write(aParamTable[0]['TEC_ENABLE_STATE'],ctl)

    # 高温测试
    def test_temp_H_0(self):
        print('高温测试\n',end='')
        test_flag = 1 
        _pass_num_this_test = 0
        _fail_num_this_test = 0

        # 1、设置type 1为COOL制冷  2为HEAT加热
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_TYPE'],self.ddmDutType)
        time.sleep(0.2)
        callback_read = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_TYPE'],1)
        if callback_read == 2:
            print("设置制热成功 type=%s\n" % callback_read, end='')
        elif callback_read == 1:
            print("设置制热成功 type=%s\n" % callback_read, end='')
        else:
            print("设置制热失败 type=%s\n" % callback_read, end='')
            print("需要在参数配置中进行正确加热设置\n")
            return 

        # 2、设置DUT POWER RT_DUT_CTRL_MOD_LOWPWR 0x40.1 置0    即RT_DUT_CTRL0置1 
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_CTRL'],1)
        time.sleep(0.2)
        callback_read = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_CTRL'],1)
        if callback_read == 1:
            print("设置DUT HIGHT POWER 成功 Value= %s\n" % callback_read, end='')
        else:
            print("设置DUT HIGHT POWER 失败 Value=%s\n" % callback_read, end='')

        time.sleep(0.4)

        # 先设置目标温度  转换为int类型
        targetTecTempH_int = int(self.targetTecTempH * 256)
        targetTecTempH_list = UintToList(targetTecTempH_int,16,8)
        # 写入目标温度到
        if self.selectDut == 0:
            dut_num = "CH0"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 1:
            dut_num = "CH1"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 2:
            dut_num = "CH2"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 3:
            dut_num = "CH3"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 4:
            dut_num = "CH4"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 5:
            dut_num = "CH5"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 6:
            dut_num = "CH6"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 7:
            dut_num = "CH7"
            print("当前测试通道为 %s" % dut_num, end='')
        else:
            print('请选择正确的DUT')
            return
        
        # 3、设置目标温度
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_DUT_CaseTEMP'],targetTecTempH_list)
        time.sleep(0.3)
        reread_target_temp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_DUT_CaseTEMP'],2)))
        # 回读目标温度
        if int(reread_target_temp) != int(self.targetTecTempH):
            print("reread_target_temp %s type %s\n" % (reread_target_temp,type(reread_target_temp)))
            print("reread_target_temp %s type %s\n" % (self.targetTecTempH,type(self.targetTecTempH)))
            print('目标温度设置失败')
            return
        else:
            print('目标温度 %s 设置成功 \n' % reread_target_temp, end='')
        
        # 4、温度控制使能
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        time.sleep(0.2)
        callback_read_value = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        if callback_read_value == 1:
            print("温度控制使能成功 Value= %s\n" % callback_read_value, end='')
        else:
            print("温度控制使能失败 Value=%s\n" % callback_read_value, end='')
        

        start_time = time.time()
        
        logTime = self.time_title()

        # 读取模块壳温
        readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
        print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
        self.case_temp_list.append(readCaseTemp)
        while readCaseTemp <= self.alarmCaseTempMax:
            time.sleep(5)
            logTime = self.time_title()
            # 读取模块壳温
            readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
            self.case_temp_list.append(readCaseTemp)
            print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
            testing_time = time.time()
            testing_time_delta = testing_time - start_time
            if testing_time_delta >= 600:  # 
                test_flag = 0
                break
        print(self.tec_temp_list)
        print(self.case_temp_list)
        if(test_flag == 1):
            end_time = time.time()
            print('高温测试控制完成！！！', end='')

            self.delta_time(start_time,end_time)
            time.sleep(0.5)
            # 当模块温度达到了目标温度，开始测试壳温稳定性  持续20分钟
            test_temperature_stabilization_time_begins = time.time()
            test_sta_temperature_stabilization_time_begins = time.time()
            test_temperature_stabilization_time_end = test_temperature_stabilization_time_begins
            print("*******************开始测试控温稳定性********************\n", end='')
            while True:
                logTime = self.time_title()
                sta_readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
                print('%s -- 测试控温稳定性 模块当前壳温： %.1f ℃\n' % (logTime,sta_readCaseTemp), end='')
                if abs(self.alarmCaseTempMax - sta_readCaseTemp) <= 3.0:
                    if test_temperature_stabilization_time_end - test_temperature_stabilization_time_begins >= 600:  # 10分钟
                        if abs(self.alarmCaseTempMax - sta_readCaseTemp) <= 3.0:
                            test_flag == 1
                        else:
                            test_flag = 0
                        break
                    else:
                        test_temperature_stabilization_time_end = time.time()  
                else:
                    if test_temperature_stabilization_time_end - test_sta_temperature_stabilization_time_begins >= 600:  # 10分钟
                        test_flag = 0
                        break
                    else:
                        test_temperature_stabilization_time_end = time.time() 

                time.sleep(5)

        
        if test_flag == 1:
            _pass_num_this_test += 1
            _fail_num_this_test = 0
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"PASS")
            self.get_result_state("PASS")
            self.upload_flag = 1
        elif test_flag == 0:
            _fail_num_this_test += 1
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"FAIL")
            self.get_result_state("FAIL")

        time.sleep(0.3)
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_TYPE'],0)
        time.sleep(0.2)
        callback_read = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_TYPE'],1)
        if callback_read == 0:
            print("设置制热失能成功 type=%s\n" % callback_read, end='')
        else:
            print("设置制热失能失败 type=%s\n" % callback_read, end='')
            print("需要在参数配置中进行正确加热设置\n")
        # 2、设置DUT POWER RT_DUT_CTRL_MOD_LOWPWR 0x40.1 置0    即RT_DUT_CTRL0置1 
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_CTRL'],3)
        time.sleep(0.2)
        callback_read = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_DUT_CTRL'],1)
        if callback_read == 3:
            print("设置DUT LOW POWER 成功 Value= %s\n" % callback_read, end='')
        else:
            print("设置DUT LOW POWER 失败 Value=%s\n" % callback_read, end='')
        
        # 4、温度控制使能
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],0)
        time.sleep(0.2)
        callback_read_value = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        if callback_read_value == 0:
            print("温度控制失能成功 Value= %s\n" % callback_read_value, end='')
        else:
            print("温度控制失能失败 Value=%s\n" % callback_read_value, end='')
        time.sleep(0.3)

        
    # 低温测试   
    def test_temp_L_1(self):
        return
        print('低温测试\n',end='')
        test_flag = 1 
        _pass_num_this_test = 0
        _fail_num_this_test = 0

        # 1、设置type 1为COOL制冷  2为HEAT加热
        if self.ddmDutType == 1:
            self.tec_object.tec_write(aParamTable[0]['RT_DUT_TYPE'],1)
            time.sleep(0.2)
            callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_TYPE'],1)
            if callback_read == 1:
                print("设置COOL制冷成功 type=%s\n" % callback_read, end='')
            else:
                print("设置COOL制冷失败 type=%s\n" % callback_read, end='')
        else:
            print("需要在参数配置中进行正确制冷设置")

        # 2、设置DUT POWER RT_DUT_CTRL_MOD_LOWPWR 0x40.1 置0    即RT_DUT_CTRL0置1 
        self.tec_object.tec_write(aParamTable[0]['RT_DUT_CTRL'],1)
        time.sleep(0.2)
        callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_CTRL'],1)
        if callback_read == 1:
            print("设置DUT HIGHT POWER 成功 Value= %s\n" % callback_read, end='')
        else:
            print("设置DUT HIGHT POWER 失败 Value=%s\n" % callback_read, end='')

        time.sleep(0.4)

        # 先设置目标温度  转换为int类型
        targetTecTempH_int = int(self.targetTecTempH * 256)
        targetTecTempH_list = UintToList(targetTecTempH_int,16,8)
        # 写入目标温度到
        if self.selectDut == 0:
            dut_num = "CH0"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 1:
            dut_num = "CH1"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 2:
            dut_num = "CH2"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 3:
            dut_num = "CH3"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 4:
            dut_num = "CH4"
            print("当前测试通道为 %s" % dut_num, end='')
        elif self.selectDut == 5:
            dut_num = "CH5"
            print("当前测试通道为 %s" % dut_num, end='')
        else:
            print('请选择正确的DUT')
            return
        
        # 3、设置目标温度
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_DUT_CaseTEMP'],targetTecTempH_list)
        time.sleep(0.3)
        reread_target_temp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_DUT_CaseTEMP'],2)))
        # 回读目标温度
        if int(reread_target_temp) != int(self.targetTecTempH):
            print("reread_target_temp %s type %s\n" % (reread_target_temp,type(reread_target_temp)))
            print("reread_target_temp %s type %s\n" % (self.targetTecTempH,type(self.targetTecTempH)))
            print('目标温度设置失败')
            return
        else:
            print('目标温度 %s 设置成功 \n' % reread_target_temp, end='')
        
        # 4、温度控制使能
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        time.sleep(0.2)
        callback_read_value = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        if callback_read_value == 1:
            print("温度控制使能成功 Value= %s\n" % callback_read_value, end='')
        else:
            print("温度控制使能失败 Value=%s\n" % callback_read_value, end='')
        

        start_time = time.time()
        
        logTime = self.time_title()

        # 读取模块壳温
        readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
        print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
        self.case_temp_list.append(readCaseTemp)
        while self.alarmCaseTempMax <= readCaseTemp :
            time.sleep(5)
            logTime = self.time_title()
            # 读取模块壳温
            readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
            self.case_temp_list.append(readCaseTemp)
            print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
            testing_time = time.time()
            testing_time_delta = testing_time - start_time
            if testing_time_delta >= 600:  # 
                test_flag = 0
                break
        print(self.tec_temp_list)
        print(self.case_temp_list)
        if(test_flag == 1):
            end_time = time.time()
            print('高温测试控制完成！！！', end='')

            self.delta_time(start_time,end_time)
            time.sleep(0.5)
            # 当模块温度达到了目标温度，开始测试壳温稳定性  持续20分钟
            test_temperature_stabilization_time_begins = time.time()
            test_sta_temperature_stabilization_time_begins = time.time()
            test_temperature_stabilization_time_end = test_temperature_stabilization_time_begins
            print("*******************开始测试控温稳定性********************\n", end='')
            while True:
                logTime = self.time_title()
                sta_readCaseTemp = ToTemperature(ListToUint(self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['DDM_DUT_CaseTEMP'],2)))
                print('%s -- 测试控温稳定性 模块当前壳温： %.1f ℃\n' % (logTime,sta_readCaseTemp), end='')
                if abs(self.alarmCaseTempMin - sta_readCaseTemp) <= 2.0:
                    if test_temperature_stabilization_time_end - test_temperature_stabilization_time_begins >= 600:  # 10分钟
                        if abs(self.alarmCaseTempMin - sta_readCaseTemp) <= 2.0:
                            test_flag == 1
                        else:
                            test_flag = 0
                        break
                    else:
                        test_temperature_stabilization_time_end = time.time()  
                else:
                    if test_temperature_stabilization_time_end - test_sta_temperature_stabilization_time_begins >= 600:  # 10分钟
                        test_flag = 0
                        break
                    else:
                        test_temperature_stabilization_time_end = time.time() 

                time.sleep(5)

        
        if test_flag == 1:
            _pass_num_this_test += 1
            _fail_num_this_test = 0
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"PASS")
            self.get_result_state("PASS")
        elif test_flag == 0:
            _fail_num_this_test += 1
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"FAIL")
            self.get_result_state("FAIL")

        time.sleep(0.3)
        if self.ddmDutType == 1:
            self.tec_object.tec_write(aParamTable[0]['RT_DUT_TYPE'],0)
            time.sleep(0.2)
            callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_TYPE'],1)
            if callback_read == 0:
                print("设置COOL制冷失能成功 type=%s\n" % callback_read, end='')
            else:
                print("设置COOL制冷失能失败 type=%s\n" % callback_read, end='')
        else:
            print("需要在参数配置中进行正确制冷设置")
        # 2、设置DUT POWER RT_DUT_CTRL_MOD_LOWPWR 0x40.1 置0    即RT_DUT_CTRL0置1 
        self.tec_object.tec_write(aParamTable[0]['RT_DUT_CTRL'],3)
        time.sleep(0.2)
        callback_read = self.tec_object.tec_read(aParamTable[0]['RT_DUT_CTRL'],1)
        if callback_read == 3:
            print("设置DUT LOW POWER 成功 Value= %s\n" % callback_read, end='')
        else:
            print("设置DUT LOW POWER 失败 Value=%s\n" % callback_read, end='')
        
        # 4、温度控制使能
        self.tec_object.write(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],0)
        time.sleep(0.2)
        callback_read_value = self.tec_object.read(subBoardAddr[self.selectDut],aParamTable[0]['RT_EVB_CTRL_TEMP_CTRL_Enable'],1)
        if callback_read_value == 0:
            print("温度控制失能成功 Value= %s\n" % callback_read_value, end='')
        else:
            print("温度控制失能失败 Value=%s\n" % callback_read_value, end='')
        time.sleep(0.3)


    def cal_temp_sensor_1(self):
        print('温度传感器校准 DUT_CH_%d \n' % self.selectDut,end='')

        # # 1、设置PTC 控制模式
        # self.CFG_SET("RT_EVB_CTRL_DUT_CaseTEMP_MODE",1)
        # temp = self.CFG_GET("RT_EVB_CTRL_DUT_CaseTEMP_MODE")
        # if temp == 1:
        #     print("PTC 控制模式设置成功")
        # else:
        #     print("PTC 控制模式设置失败")
        # time.sleep(0.2)

        # # 2、根据配置，选择对应模块通道进行使能
        # self.cal_temp_sensor_dut_en(1)

        # defualt_aLutData = []

        # # 设置默认LUT数据
        # defualt_aLutData.extend(converter.UintToList(0x6400,    16))
        # defualt_aLutData.extend(converter.UintToList(0x00001000,32))   # 
        # defualt_aLutData.extend(converter.UintToList(0x00000000,32))   # 
        # defualt_aLutData.extend([0x00] * (128-len(defualt_aLutData))) # 扩展列表长度到128，如果当前列表长度不足128，则会向列表末尾追加足够的0x00元素使其长度达到128

        # # 3、设置对应通道默认LUT
        # self.cal_temp_sensor_dut_lut(self.selectDut,defualt_aLutData)

        # # 4、开始校准流程
        # self.cal_temp_sensor_cal_process(self.selectDut)

        # # 5、开始校验流程
        # self.cal_temp_sensor_mea_process(self.selectDut)


        # self.CFG_SET("RT_EVB_CTRL_DUT_CaseTEMP_MODE",0)
        # temp = self.CFG_GET("RT_EVB_CTRL_DUT_CaseTEMP_MODE")
        # if temp == 0:
        #     print("PTC 控制模式设置为0成功")
        # else:
        #     print("PTC 控制模式设置失败")
        # time.sleep(0.2)

        # # 6、结束
        # print('\n', end='')
        # print('温度传感器校准完成！！！,请务必保存数据记录\n', end='')

        

    # 温度传感器校准流程
    def cal_temp_sensor_cal_process(self, dut_ch):
        # 设置十一个点，每个点依次设置0 10 20 30 40 50 60 70 80 90 100
        set_target_duty = [0,5,10,15,20,25,30,35,40,45,50]
        # 定义一个列表，分别存储每个点的标准温度和ADC值
        aCalcTable = []
        # self.cal_temp_sensor_duty(set_target_duty[3])  # set_target_duty[i]
        for i in range(11):
             # 设置当前点的占比值
            self.cal_temp_sensor_duty(set_target_duty[i])  # set_target_duty[i]
            # 温度稳定检测
            temp_readings = []
            adc_readings = []
            recard_data_num = 0
            while True:
                # 分别读取标准模块温度和板子的ADC值  都是取平均值
                recard_data_num += 1
                read_standard_dut_temp = self.read_standard_dut_temp_single()   #self.read_standard_dut_temp_avg() 
                # 读取ddm温度
                # mea_read_ddm_dut_ch = self.read_ddm_dut_ch_avg(dut_ch)   # 验证用
                if dut_ch == 0:
                    read_ddm_adc_dut_ch = self.get_adc_single("DDM_ADC_DUT0_TEMP")   # self.get_adc_avg("DDM_ADC_DUT0_TEMP")
                elif dut_ch == 1:
                    read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT1_TEMP")
                elif dut_ch == 2:
                    read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT2_TEMP")
                elif dut_ch == 3:
                    read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT3_TEMP")
                elif dut_ch == 4:
                    read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT4_TEMP")
                elif dut_ch == 5:
                    read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT5_TEMP")
                else:
                    print("通道号错误,无法进行传感器校准流程")
                    return
                now = datetime.datetime.now()
                now_str = now.strftime("%Y-%m-%d %H:%M:%S")
                print('****** %s ******  %d ' % (now_str,recard_data_num) , end='')
                # print('DUT_CH_%d 校准点 %d 校准模块温度 %.2f DDM温度 %.2f 校准ADC %.2f \n' % (dut_ch,set_target_duty[3],read_standard_dut_temp,mea_read_ddm_dut_ch,read_ddm_adc_dut_ch),end='')
                print('DUT_CH_%d 校准点 %d 校准模块温度 %.2f 校准ADC %.2f \n' % (dut_ch,set_target_duty[i],read_standard_dut_temp,read_ddm_adc_dut_ch),end='')
            
                # 温度稳定检测
                temp_readings.append(read_standard_dut_temp)
                adc_readings.append(read_ddm_adc_dut_ch)
                if len(temp_readings) > 20:
                    temp_readings.pop(0)  # 保持最近20次读数
                    adc_readings.pop(0)  # 保持最近20次读数
                # 检查连续3次温度差值是否在±1°以内
                if len(temp_readings) == 20:
                    max_temp = max(temp_readings)
                    min_temp = min(temp_readings)
                    if recard_data_num >= 20:
                        recard_data_num = 0
                    if max_temp - min_temp <= 0.5:
                        # 温度稳定，记录数据
                        print('温度稳定，记录数据')
                        vCalc_data = (statistics.mean(temp_readings),statistics.mean(adc_readings))
                        aCalcTable.append(vCalc_data)
                        print('DUT_CH_%d 校准点 %d 校准模块温度 %.2f 校准ADC %.2f \n' % (dut_ch,set_target_duty[i],statistics.mean(temp_readings),statistics.mean(adc_readings)),end='')
                        break
                # 间隔10秒
                time.sleep(10)
            # vCalc_data = (read_standard_dut_temp,read_ddm_adc_dut_ch)
            # aCalcTable.append(vCalc_data)
        
        print('\n生成LUT表格:\n', end='')
        print('   Gate         Slope      Offset        \n', end='')
        print(' ============ ============ ============ \n', end='')
        aLut_data = []
        for i in range(len(aCalcTable)-1):
            (standard_ref0,dut_adc0) = aCalcTable[i+0]
            (standard_ref1,dut_adc1) = aCalcTable[i+1]

            temp_slope = (standard_ref1 - standard_ref0) / (dut_adc1 - dut_adc0)
            temp_offset = standard_ref0 - temp_slope * dut_adc0
            temp_slope_dut = int(round(temp_slope*4096)) & 0xFFFFFFFF
            temp_offset_dut = int(round(temp_offset)) & 0xFFFFFFFF

            print('   %.4X     %10.4f/%.8X     %10.4f/%.8X \n' % (dut_adc1,temp_slope,temp_slope_dut,temp_offset,temp_offset_dut),end='')
            aLut_data.append(converter.UintToList(dut_adc1,16))
            aLut_data.append(converter.UintToList(temp_slope_dut,32))
            aLut_data.append(converter.UintToList(temp_offset_dut,32))

        aLut_data.extend([0x00] * (128-len(aLut_data)))

        print('\n写入查找表内容 ...... ', end='')

        self._i2cm.SetWriteDelay(-1)
        self.cal_temp_sensor_dut_lut(dut_ch,aLut_data)
        self._i2cm.SetWriteDelay(0)

        print('写入完成.\n', end='')
  
        # 恢复占比为0
        self.cal_temp_sensor_duty(0)


    # 温度传感器校验流程
    def cal_temp_sensor_mea_process(self, dut_ch):
        # 设置十一个点，每个点依次设置0 10 20 30 40 50 60 70 80 90 100
        set_mea_target_duty = [0,10,20,30,40,50,60,70,80,90,100]
        # 每个点依次对比标准模块温度和DDM温度
        for i in range(len(set_mea_target_duty)):
            # 设置当前点的占比值
            self.cal_temp_sensor_duty(set_mea_target_duty[i])
            
            # 读取标准模块温度
            mea_read_standard_dut_temp = self.read_standard_dut_temp_avg()
            # 读取ddm温度
            mea_read_ddm_dut_ch = self.read_ddm_dut_ch_avg(dut_ch)
            # 读取ADC值  做为排查问题参考
            if dut_ch == 0:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT0_TEMP")
            elif dut_ch == 1:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT1_TEMP")
            elif dut_ch == 2:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT2_TEMP")
            elif dut_ch == 3:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT3_TEMP")
            elif dut_ch == 4:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT4_TEMP")
            elif dut_ch == 5:
                mea_read_ddm_adc_dut_ch = self.get_adc_avg("DDM_ADC_DUT5_TEMP")
            else:
                print("通道号错误")
                return None
            
            # 计算二者温度的差值
            temp_delta = mea_read_standard_dut_temp - mea_read_ddm_dut_ch

            # 打印输出 校准点 校准模块温度 校准ADC 校准DDM温度
            print('DUT_CH_%d 校准点 %d 校准模块温度 %.2f 校准DDM温度 %.2f 校准ADC %.2f 温度差值 %.2f' % (dut_ch,set_mea_target_duty[i],mea_read_standard_dut_temp,mea_read_ddm_dut_ch,mea_read_ddm_adc_dut_ch,temp_delta),end='')

            self.getDeltaColor(temp_delta, 0.5, 1)

            print('\n')

        # 校验流程结束
        #恢复占比为0
        self.cal_temp_sensor_duty(0)
    
    # 多次读取ADC值取平均值
    def get_adc_avg(self,sMemName, getNum=5):
        aDataBuf = [0 for i in range(getNum)]
        for i in range(40):     # assume maximum measure data ready time: 2000ms 假设最大测量数据准备时间：2000ms
            time.sleep(0.05)
            # for循环的作用是将aDataBuf中的数据向前移动一位，为新的读数准备空间
            for j in range(len(aDataBuf)-1):
                aDataBuf[j] = aDataBuf[j+1]
            # 获取最新的ADC读数并存入缓冲区的末尾
            aDataBuf[len(aDataBuf)-1] = self.CFG_GET(sMemName)
            # 若缓冲区的读数差异在误差范围内，则认为读数稳定
            if abs(max(aDataBuf)-min(aDataBuf)) <= self.toleranceADC:
                # measure data stable
                # 返回稳定读数的平均值
                return statistics.mean(aDataBuf)  # 
            else:
                # 再次尝试获取5个读数
                for i in range(getNum):
                    time.sleep(0.05)
                    aDataBuf[i] = self.CFG_GET(sMemName)
                # 返回5个读数的平均值
                return statistics.mean(aDataBuf)

    def get_adc_single(self,sMemName):
        return self.CFG_GET(sMemName)

    # 多次读取标准模块温度取平均值
    def read_standard_dut_temp_avg(self):
        read_standard_dut_temp = []
        # 间隔0.5秒读取10次温度  多次取平均
        for i in range(10):
            time.sleep(0.5)
            temp = ToTemperature(ListToUint(self._set_bert.read_dut(self.ddm_dut_shell_addr,0x60,2)))  # DDM_CaseTEMP I2C.A2.60-61
            read_standard_dut_temp.append(temp)
        return statistics.mean(read_standard_dut_temp)
    
    def read_standard_dut_temp_single(self):
        # 只单次读取温度
        temp = ToTemperature(ListToUint(self._set_bert.read_dut(self.ddm_dut_shell_addr,0x60,2)))  # DDM_CaseTEMP I2C.A2.60-61
        return temp
    
    # 多次读取板子对应通道DDM平均值
    def read_ddm_dut_ch_avg(self,dut_ch):
        read_ddm_dut_ch = []
        # 间隔0.5秒读取10次温度
        for i in range(10):
            time.sleep(0.5)
            if dut_ch == 0:
                ddm_temp = ToTemperature(ListToUint(self.Read(0x50,2)))
            elif dut_ch == 1:
                ddm_temp = ToTemperature(self.CFG_GET("DDM_DUT1_TEMP"))
            elif dut_ch == 2:
                ddm_temp = ToTemperature(self.CFG_GET("DDM_DUT2_TEMP")) 
            elif dut_ch == 3:
                ddm_temp = ToTemperature(self.CFG_GET("DDM_DUT3_TEMP")) 
            elif dut_ch == 4:
                ddm_temp = ToTemperature(self.CFG_GET("DDM_DUT4_TEMP")) 
            elif dut_ch == 5:
                ddm_temp = ToTemperature(self.CFG_GET("DDM_DUT5_TEMP"))  
            else:
                print("通道号错误")
                return None
            read_ddm_dut_ch.append(ddm_temp)
        return statistics.mean(read_ddm_dut_ch)

    def getDeltaColor(self, vDelta, vWarnTH, vAlarmTH):
        if abs(vDelta) > vAlarmTH:
            print('     F       ',end='')
            self.fail_num += 1
            return 'RED'
        elif abs(vDelta) > vWarnTH:
            print('     W       ',end='')
            self.pass_num += 1
            return 'YELLOW'
        else:
            print('     P       ',end='')
            self.pass_num += 1
            return 'GREEN'         

    def cal_temp_sensor_dut_lut(self,dut_ch,aLutData):

        self.switchPageSelf(0xFFFFFFFF,0x84)
        time.sleep(0.2)
        self.EnterPwdSelf(0xFFFFFFFF,PWD.FACTORY)
        time.sleep(0.3)
        self.EnterPwdSelf(0xFFFFFFFF,PWD.DIAG)
        time.sleep(0.2)
        # 根据通道设置
        if dut_ch == 0:
            self._i2cm.SetWriteDelay(-1)
            self.CFG_SET("LUT_Calibrate_DUT0_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        elif dut_ch == 1:
            self._i2cm.SetWriteDelay(-1)
            self.CFG_SET("LUT_Calibrate_DUT1_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        elif dut_ch == 2:
            self._i2cm.SetWriteDelay(-1)
            self.CFG_SET("LUT_Calibrate_DUT2_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        elif dut_ch == 3:
            self._i2cm.SetWriteDelay(-1)
            self.CFG_SET("LUT_Calibrate_DUT3_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        elif dut_ch == 4:
            self._i2cm.SetWriteDelay(-1)
            self.CFG_SET("LUT_Calibrate_DUT4_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        elif dut_ch == 5:
            self._i2cm.SetWriteDelay(0)
            self.CFG_SET("LUT_Calibrate_DUT5_TEMP",  aLutData)
            self._i2cm.SetWriteDelay(0)
        else:
            print("通道号错误")
        
    def cal_temp_sensor_duty(self,duty):
        try:
            duty_10 = int(duty * 10)
            duty_10_list = UintToList(duty_10,16,8)
            self.CFG_SET("RT_EVB_CTRL_PTC_DUTY",duty_10_list)
            # 回读控制占比
            duty_10_read = self.CFG_GET("RT_EVB_CTRL_PTC_DUTY")
            # print(duty_10_read)
            if duty_10_read == duty_10:
                print("当前占比为：%d%% " % (duty_10_read/10), end='')
            else:
                print("控制占比设置失败")
            
            # 等待，确保温度稳定
            wait_time_to_stable = 30
            print("等待 %d 秒，确保温度稳定 \n" % wait_time_to_stable,end='')
            time.sleep(wait_time_to_stable)
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")


    def cal_temp_sensor_dut_en(self,en):
        self.tec_object.SwitchPage(0x00)
        if self.selectDut == 0 :
            self.tec_object.write(0xFFFFFFFF,0x80,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0x80,1)
            if(temp == 8):
                print("DUT0 使能成功")
            else:
                print("DUT0 使能失败")
        elif self.selectDut == 1:
            self.tec_object.write(0xFFFFFFFF,0x88,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0x88,1)
            if(temp == 8):
                print("DUT1 使能成功")
            else:
                print("DUT1 使能失败")
        elif self.selectDut == 2:
            self.tec_object.write(0xFFFFFFFF,0x90,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0x90,1)
            if(temp == 8):
                print("DUT2 使能成功")
            else:
                print("DUT2 使能失败")
        elif self.selectDut == 3:
            self.tec_object.write(0xFFFFFFFF,0x98,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0x98,1)
            if(temp == 8):
                print("DUT3 使能成功")
            else:
                print("DUT3 使能失败")
        elif self.selectDut == 4:
            self.tec_object.write(0xFFFFFFFF,0xA0,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0xA0,1)
            if(temp == 8):
                print("DUT4 使能成功")
            else:
                print("DUT4 使能失败")
        elif self.selectDut == 5:
            self.tec_object.write(0xFFFFFFFF,0xA8,UintToList(en,8,8))
            time.sleep(0.2)
            temp = self.tec_object.read(0xFFFFFFFF,0xA8,1)
            if(temp == 8):
                print("DUT5 使能成功")
            else:
                print("DUT5 使能失败")
        else:
            print('选择的模块通道有误\n',end='')

    def switchPageSelf(self,i2cAddr,page):
        self.write(i2cAddr,0x7F,page)
        time.sleep(0.02)
    
    def EnterPwdSelf(self,i2cAddr,pwd):
        # self.write(i2cAddr,0x7B,pwd)
        self.write(i2cAddr,0x7B,UintToList(pwd,32,8))
        time.sleep(0.02)

    def time_title(self):
       time_title = time.strftime(" -> %Y%m%d-%H%M%S", time.localtime())
       return time_title

    def delta_time(self,start_t,end_t):
        delta_time = end_t - start_t

        # 转换为小时、分钟、秒
        hours = int(delta_time // 3600)
        minutes = int((delta_time % 3600) // 60)
        seconds = delta_time % 60

        # 格式化输出
        time_str = []
        if hours > 0:
            time_str.append(f"{hours}小时")
        if minutes > 0:
            time_str.append(f"{minutes}分钟")
        time_str.append(f"{seconds:.2f}秒")

        print('本次测试用时：', end='')
        print(f"{''.join(time_str)}")
        print('\n', end='')
        print(delta_time)
        if delta_time > 300:  # 超过五分钟
            print('升温时间超过5分钟，测试不通过！！！\n', end='')
            self.get_result_state("FAIL")
        else:
            self.get_result_state("PASS")
            print('升温时间在5分钟以内，测试通过！！！\n', end='')

    def bert_ctl(self):
        
        # dut0 all lane
        vDut  = 0
        vLane = -1
        
        self._set_bert.GlobalConfig('KP4')
        time.sleep(0.5)
        self._set_ed.Config(vLane, 'NRZ', 'PRBS31')
        self._set_ed.Restart(vLane)
        time.sleep(0.5)
        self._set_ppg.Config(vLane, 'NRZ', 'PRBS31')
        self._set_ppg.Restart(vLane)
        time.sleep(0.5)
        print('bert板初始化以及配置完成！！！', end='')

    def bert_diable(self):
        vLane = -1
        self._set_ed.Disable(vLane)
        time.sleep(0.5)
        self._set_ed.Disable(vLane)
        time.sleep(0.5)
        self._set_ppg.Disable(vLane)
        time.sleep(0.5)
