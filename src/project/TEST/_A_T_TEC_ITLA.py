"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.3  代码适配ITLA TEC 温箱自制设备   适配自动化测试平台UI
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
import openpyxl as xl
import datetime
from device.eeprom.i2c import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from instrument.bert._qsfp28 import _PPG as PPG
from instrument.bert._qsfp28 import _ED as ED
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
    0: {
        'TEC_Temperature'      : 0x5E,
        'TEC_ENABLE_STATE'     : 0x52,
        'TEC_TARGET_TEMP'      : 0x50,
        
        'DUT_CASETEMP_Addr'             : 0x16,    # 模块i2c地址
        },
}


class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

class PROJECT_CMD(_RDI_CMD,REPORT,PPG,ED,BERT):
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
        testFilePath = 'project/TEST/_A_T_TEC_ITLA/cfg/'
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

        # self._set_ed = ED(_instrument,0,sName='2CH-QSFP28')
        # self._set_ppg  = PPG(_instrument,0,sName='2CH-QSFP28')
        # self._set_bert = BERT(_instrument,0,sName='2CH-QSFP28')
        self.tec_object = TEC(_instrument,sType="TEC", sName="TEC-DRV")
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
            # 进入到自动测试流程
            self.device_uid = UPLOAD_LOG().return_get_uid()
            print("设备UID: %s \n" % self.device_uid,end='')
            self.do_auto_test(args="")  # 将args设置为空字符串
            
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

    # 读取设定的参数值
    def read_set_parameter(self):
        testFilePath = 'project/TEST/_A_T_TEC_ITLA/cfg/'
        testFileName = 'parameterData.xlsx'
        read_set_param = self.testP_cfg.getSetParameter_excel(testFilePath,testFileName)
        return read_set_param
    
    def recordVerifyData(self,record_num,TEC_TEMP_List):
        report.REPORT.record_TEC_ITLA_verify_data(self,record_num,TEC_TEMP_List)

    def do_auto_test(self, args):
        'auto_test --- auto test process'
        _mea_statistical_time_list = []
        mea_start_time = 0
        get_read_setParam = self.read_set_parameter()
        # 获取到设定的参数值
        self.alarmCaseTempMax = get_read_setParam['alarmCaseTempMax']
        self.alarmCaseTempMin = get_read_setParam['alarmCaseTempMin']
        self.normalTempMax = get_read_setParam['normalTempMax']
        self.normalTempMin = get_read_setParam['normalTempMin']
        self.targetTecTempH = get_read_setParam['targetTecTempH']
        self.targetTecTempL = get_read_setParam['targetTecTempL']
        self.selectDut = int(get_read_setParam['selectDut'])
        if(self.selectDut == 0):
            self.ddm_dut_shell_addr = 0xA0
        elif(self.selectDut == 1):
            self.ddm_dut_shell_addr = 0x1A0

        self.tec_temp_list = []
        self.case_temp_list = []

        func = [self.test_temp_H_0, self.test_temp_L_1]

        self.test_temperaqure_cycling(aParamTable[0])

        for test_case in range(len(getTestId)):
            test_case_name = f'test_case_{test_case}'
            test_case_switch = getTestName[test_case_name]
            if test_case_switch == "1":
                logTime = self.time_title()
                print('%s -- 开始执行测试用例： ' % (logTime), end='')
                (mea_start_time,mea_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)
                # 进行模块使能
                # self.bert_ctl()
                # 进行温度测试
                func[test_case]()
                self.tec_ctl_en_state(0)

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

        self.recordVerifyData(getTestIdDict[test_case_name],self.tec_temp_list)
        self.tec_temp_list.clear()

        # 上传测试报告准备
        file_up_one_level_name = str("ITLA_TEC".split("_")[0])   # 截取出来的upload会做为TEST目录下的一级子目录
        # 测试报告文件
        # 测试报告
        workbook = xl.Workbook()
        if 'Sheet' in workbook.sheetnames:
            workbook.remove(workbook['Sheet']) # 删除默认的Sheet
        now = datetime.datetime.now()
        report.REPORT.reportFile(
                self,
                wb = workbook,
                flieName = "ITLA_TEC",
                toTestDrivcePN = _vendorPN,    # PN
                toTestDrivceSN = _vendorSN,    # SN
                toTestDriveName = "ITLA-DC",
                toTestVD = _vendorName,
                toTaskName = "ITLA_TEC",      # 本次测试任务名称
                toTestTime = _all_statistical_time,          # 本次测试总耗时
                toTestNum = self.test_case_all_num,               # 本次测试用例总数
                toTestUser = "Geralt.Liao",
                toTestProjecName = "_A_T_TEC_ITLA",  # 关联了脚本名称对应的配置文件夹
                toDeviceType = "TEC",
                now = now

            )
        _SaveExcelFileDir = '%s\\%s' % (os.environ.get('LOG_DIR'),'TEST\\'+file_up_one_level_name+'\\'+"ITLA_TEC")
        if not os.path.exists(_SaveExcelFileDir):
            os.makedirs(_SaveExcelFileDir) 
            # 测试报告路径
        
        reportFilePath = os.path.join(_SaveExcelFileDir, (str("ITLA_TEC")+ "-" + now.strftime("%Y%m%d%H%M%S") +".xlsx"))
        # 上传测试报告
        try:
            UPLOAD_LOG().upload_test_log_document(self.device_uid,reportFilePath,"测试日志")
        except Exception as e:
            print(e)


    # 温度测试
    def test_temperaqure_cycling(self,param_table):
        try:
            # 检测当前温箱温度是否处于常温  TEC温度
            # readTecTemp = ToTemperature(self.CFG_GET(param_table['TEC_Temperature']))
            readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(param_table['TEC_Temperature'],2)))
            # 存在模块地址时，取消注释
            # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,param_table['DUT_CASETEMP_Addr'],2)))

            logTime = self.time_title()
            print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
            # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')

            if self.normalTempMin <= readTecTemp <= self.normalTempMax:
                print('%s -- 符合测试条件，开始温度测试\n' % logTime, end='')
            else:
                print('%s -- 温箱温度不符合测试范围，开始恢复到常温\n' % logTime, end='')
                self.tec_ctl_en_state(0)
                while True: # 开始持续检测温度
                    # readTecTemp = ToTemperature(self.CFG_GET(param_table['TEC_Temperature']))
                    readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(param_table['TEC_Temperature'],2)))
                    # 存在模块地址时，取消注释
                    # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,param_table['DUT_CASETEMP_Addr'],2)))
                    if self.normalTempMin <= readTecTemp <= self.normalTempMax:
                        # 检测TEC温度所使用的判断依据
                        logTime = self.time_title()
                        print('\n', end='')
                        print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
                        # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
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

    def test_temp_H_0(self):
        print('高温测试\n',end='')
        test_flag = 1 
        _pass_num_this_test = 0
        _fail_num_this_test = 0
        # 先设置目标温度  转换为int类型
        targetTecTempH_int = int(self.targetTecTempH * 256)
        targetTecTempH_list = UintToList(targetTecTempH_int,16,8)
        self.tec_object.tec_write(aParamTable[0]['TEC_TARGET_TEMP'],targetTecTempH_list)
        time.sleep(0.5)
        # 使能TEC温箱
        self.tec_ctl_en_state(1)
        start_time = time.time()
        

        logTime = self.time_title()
        readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(aParamTable[0]['TEC_Temperature'],2)))
        # 存在模块地址时，取消注释
        # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,aParamTable[0]['DUT_CASETEMP_Addr'],2)))
        print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
        # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
        self.tec_temp_list.append(readTecTemp)
        # self.case_temp_list.append(readCaseTemp)
        while readTecTemp <= self.alarmCaseTempMax:
            time.sleep(5)
            logTime = self.time_title()
            readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(aParamTable[0]['TEC_Temperature'],2)))
            # 存在模块地址时，取消注释
            # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,aParamTable[0]['DUT_CASETEMP_Addr'],2)))
            self.tec_temp_list.append(readTecTemp)
            # self.case_temp_list.append(readCaseTemp)
            print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
            # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
            testing_time = time.time()
            testing_time_delta = testing_time - start_time
            if testing_time_delta >= 1800:  # 30分钟
                test_flag = 0
                break
        end_time = time.time()
        if test_flag == 1:
            _pass_num_this_test += 1
            _fail_num_this_test = 0
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"PASS")
        elif test_flag == 0:
            _fail_num_this_test += 1
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"FAIL")

        print('高温测试完成！！！', end='')
        self.delta_time(start_time,end_time)
        # self.bert_diable()


    def test_temp_L_1(self):
        print('低温测试\n',end='')
        test_flag = 1 
        _pass_num_this_test = 0
        _fail_num_this_test = 0
        # 先设置目标温度  转换为int类型
        targetTecTempL_int = int(self.targetTecTempL * 256)
        targetTecTempL_list = UintToList(targetTecTempL_int,16,8)
        self.tec_object.tec_write(aParamTable[0]['TEC_TARGET_TEMP'],targetTecTempL_list)
        time.sleep(0.5)
        # 使能TEC温箱
        self.tec_ctl_en_state(1)
        start_time = time.time()
    

        logTime = self.time_title()
        readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(aParamTable[0]['TEC_Temperature'],2)))
        # 存在模块地址时，取消注释
        # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,aParamTable[0]['DUT_CASETEMP_Addr'],2)))
        print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
        # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
        self.tec_temp_list.append(readTecTemp)
        # self.case_temp_list.append(readCaseTemp)
        while readTecTemp >= self.alarmCaseTempMin:
            time.sleep(5)
            logTime = self.time_title()
            readTecTemp = ToTemperature(ListToUint(self.tec_object.tec_read(aParamTable[0]['TEC_Temperature'],2)))
            # 存在模块地址时，取消注释
            # readCaseTemp = ToTemperature(ListToUint(self.read(self.ddm_dut_shell_addr,aParamTable[0]['DUT_CASETEMP_Addr'],2)))
            print('%s -- 温箱当前温度： %.1f ℃\n' % (logTime,readTecTemp), end='')
            # print('%s -- 模块当前壳温： %.1f ℃\n' % (logTime,readCaseTemp), end='')
            self.tec_temp_list.append(readTecTemp)
            # self.case_temp_list.append(readCaseTemp)
            testing_time = time.time()
            testing_time_delta = testing_time - start_time
            if testing_time_delta >= 1800:  # 30分钟
                test_flag = 0
                break
        end_time = time.time()
        if test_flag == 1:
            _pass_num_this_test += 1
            _fail_num_this_test = 0
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"PASS")
        elif test_flag == 0:
            _fail_num_this_test += 1
            report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
            report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
            report.REPORT.get_test_conclusion(self,self.fail_num)
            report.REPORT.getRportParameters_single_result(self,"FAIL")

        

        print('低温测试完成！！！', end='')
        self.delta_time(start_time,end_time)
        # self.bert_diable()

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


        # 增加判断 检测温度控制效率是否符合要求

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
