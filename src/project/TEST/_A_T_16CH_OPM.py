"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.2  第一版，50G PON 波分光功率计项目 适配自动化测试平台
 * 自动化校准
 * 自动化测试
 *
******************************************************************************
"""

import time
import collections
import statistics
import threading
from common.converter import *
from device.eeprom.i2c import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from rdi.i2cm import cmd as _RDI_I2CM_CMD
import instrument
from instrument import i2cm

from instrument.voa.voa  import *
from instrument.osw.osw2 import *
from instrument.opm.opm  import *
from instrument.opm.opm2 import *
from instrument.osc      import *
from instrument.voa.voa_ag import *
from instrument.opm.opm_ag import *

from common.testReport import report
import openpyxl as xl
from common.autoTest.parameter_cfg import PARAMETER_CFG
from common.autoTest.option_select import OPTION_SELECT
import datetime

from common.autoTest.sUI_execute_test.aTs_show_log import PrintToTextApp
from common.autoTest.parameter_cfg import PARAMETER_CFG as pCFG
from common.autoTest.option_select import OPTION_SELECT as oSelect
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from instrument.bert._800g import _BERT as BERT
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG


# maximum 8KB, for each lane
LUT_SIZE_MAX = 8192

is_mbert = True 

# for 16CH OPM
_16CH_LUT_SIZE_MAX = 4096

# OPM minimum value
OPM_MIN_VAL = -65.0

I2C_ADDR = 0xFFFFFFFF

_aRegADC = [0xC0,0xC2,0xC4,0xC6]
_aRegADC_16CH = [0x90,0x92,0x94,0x96,0x98,0x9A,0x9C,0x9E,0xA0,0xA2,0xA4,0xA6,0xA8,0xAA,0xAC,0xAE]
wavelength_list = [1271,1291,1311,1331,1351,1371,1391,1411,1431,1451,1471,1491,1511,1531,1551,1571]

opm_type = '' # 16ch_OPM

class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self,sName='OPM')
        print("OPM preloop")
        testerName = PARAMETER_CFG.getParameterConfig(self)

        # self._aRegADC = [0xC0,0xC2,0xC4,0xC6]
        # supported product table
        self.product_table()
        # self.do_calibrate(args="")
    
    def product_table(self):
        self._productTable = {
        'OPM-7100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSC-6100',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1296,    ''      ),
                                (   1,         1,          1300,    ''      ),
                                (   2,         2,          1305,    ''      ),
                                (   3,         3,          1309,    ''      ),
                              ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                              ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                # (     60.0,      -0.1,       0.2    ),
                                (     10.0,      8,       0.5    ),
                              ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                              ],
        },

        'OPM-8100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1270,    ''      ),
                                (   1,         0,          1290,    ''      ),
                                (   2,         0,          1310,    ''      ),
                                (   3,         0,          1330,    ''      ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      35.0,       1.0    ),
                                (     35.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },
        'OPM-G100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSC-G100',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1304,    ''      ),
                                (   1,         0,          1306,    ''      ),
                                (   2,         0,          1309,    ''      ),
                                (   3,         0,          1311,    ''      ),
                                ],

            'CalibrateMap'  : [
                                (     60.0,      50.0,       0.2    ),  # 50
                                (     50.0,      40.0,       0.5    ),  # 20
                                (     40.0,      35.0,       1.0    ),  # 5
                                (     35.0,      10.0,       5.0    ),  # 5
                                (     10.0,       5.0,       0.5    ),  # 10
                                (      5.0,       1.8,       0.2    ),  # 16
                                (      1.8,       0.5,       1.3    ),  # 1
                                (      0.5,      -0.1,       0.5    ),  # 1
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },
        'OPM-8104C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1270,    'Connect Fiber to OPM-DUT(CH0)'  ),
                                (   0,         1,          1290,    ''                               ),
                                (   0,         2,          1310,    ''                               ),
                                (   0,         3,          1330,    ''                               ),
                                (   1,         0,          1270,    'Connect Fiber to OPM-DUT(CH1)'  ),
                                (   1,         1,          1290,    ''                               ),
                                (   1,         2,          1310,    ''                               ),
                                (   1,         3,          1330,    ''                               ),
                                (   2,         0,          1270,    'Connect Fiber to OPM-DUT(CH2)'  ),
                                (   2,         1,          1290,    ''                               ),
                                (   2,         2,          1310,    ''                               ),
                                (   2,         3,          1330,    ''                               ),
                                (   3,         0,          1270,    'Connect Fiber to OPM-DUT(CH3)'  ),
                                (   3,         1,          1290,    ''                               ),
                                (   3,         2,          1310,    ''                               ),
                                (   3,         3,          1330,    ''                               ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },

        'OPM-3100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1310,    'Connect Fiber to OPM-DUT(CH0)'  ),
                                (   1,         0,          1310,    'Connect Fiber to OPM-DUT(CH1)'  ),
                                (   2,         0,          1310,    'Connect Fiber to OPM-DUT(CH2)'  ),
                                (   3,         0,          1310,    'Connect Fiber to OPM-DUT(CH3)'  ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },

        'OPM-E100C' : {
            'MaxLane'     : 1,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1270,     ''      ),
                                (   0,         1,          1290,     ''      ),
                                (   0,         2,          1310,     ''      ),
                                (   0,         3,          1330,     ''      ),
                                (   0,         4,          1350,     ''      ),
                                (   0,         5,          1370,     ''      ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                                ],
        },

        'OPM-F102C' : {
            'MaxLane'     : 2,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1490,     ''      ),
                                (   1,         0,          1577,     ''      ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.2    ),
                                (     40.0,      30.0,       0.5    ),
                                (     30.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -50.0,      5.00,      3.00  ),
                                (    -50.0,     -45.0,      0.50,      0.30  ),
                                (    -45.0,     -40.0,      0.30,      0.15  ),
                                (    -40.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },

        'OPM-F104C' : {
            'MaxLane'     : 4,
            'OscType'     : 'OSW-6103',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1270,     'Connect Fiber to OPM-DUT(1270/1310nm)-IN'  ),
                                (   1,         0,          1310,     ''                                          ),
                                (   2,         0,          1490,     'Connect Fiber to OPM-DUT(1490/1577nm)-IN'  ),
                                (   3,         0,          1577,     ''                                          ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),
                                (     50.0,      40.0,       0.2    ),
                                (     40.0,      30.0,       0.5    ),
                                (     30.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -50.0,      5.00,      3.00  ),
                                (    -50.0,     -45.0,      0.50,      0.30  ),
                                (    -45.0,     -40.0,      0.30,      0.15  ),
                                (    -40.0,       2.0,      0.10,      0.05  ),
                                (      2.0,      99.9,      0.30,      0.15  ),
                                ],
        },
        
        # OPM PN需要根据实机情况进行更改 目前做测试用
        'OPM-G109A' : {
            'MaxLane'     : 3,
            'OscType'     : '50G-PON-BERT',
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
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1342,    ''      ),   # 1366
                                (   1,         0,          1490,    ''      ),
                                (   2,         0,          1577,    ''      ),
                                # (   3,         0,          1577,    ''      ),
                                ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      50.0,       0.2    ),   # 50
                                (     50.0,      40.0,       0.5    ),
                                (     40.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                                ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     60.0,      -0.1,       0.2    ),
                                ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                                ],
        },

        'OPM-H100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'EEPROM',
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-H100D Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | EEPROM | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1351,    ''      ),
                                (   1,         1,          1371,    ''      ),
                                (   2,         2,          1391,    ''      ),
                                (   3,         3,          1411,    ''      ),
                              ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                # (     60.0,      50.0,       0.2    ),
                                # (     50.0,      40.0,       0.5    ),
                                # (     40.0,      10.0,       5.0    ),

                                # (     45.0,      10.0,       5.0    ),   # 42
                                # (     10.0,      5.0,       0.5    ),   # 8
                                # (      5.0,      -0.1,       0.2    ),   # 25
                                # 130610.txt

                                # (     45.0,      35.0,       0.2    ),  # 50
                                # (     35.0,      16.0,       1.0    ),  # 19
                                # (     16.0,       5.0,       0.5    ),  # 25
                                # (      5.0,       1.8,       0.2    ),  # 16
                                # (      1.8,       0.5,       1.3    ),  # 1
                                # (      0.5,      -0.1,       0.5    ),  # 1

                                (     45.0,      34.2,       5.0    ),   # 42
                                (     34.2,      33.0,       0.1    ),   # 6   0.2
                                (     33.0,      14.4,       0.2    ),   # 37  0.5
                                (     14.4,      0.1,       0.2    ),   # 72
                                (      0.1,      0.0,       0.1    ),

                              ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     45.0,      -0.1,       0.2    ),
                              ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                              ],
        },

        'OPM-J100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'EEPROM',
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-J100D Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | EEPROM | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1511,    ''      ),
                                (   1,         1,          1531,    ''      ),
                                (   2,         2,          1551,    ''      ),
                                (   3,         3,          1571,    ''      ),
                              ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                # (     60.0,      50.0,       0.2    ),
                                # (     50.0,      40.0,       0.5    ),
                                # (     40.0,      10.0,       5.0    ),
                                (     45.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                              ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     40.0,      -0.1,       0.2    ),
                              ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                              ],
        },

        'OPM-I100C' : {
            'MaxLane'     : 4,
            'OscType'     : 'EEPROM',
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-I100D Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | EEPROM | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1431,    ''      ),
                                (   1,         1,          1451,    ''      ),
                                (   2,         2,          1471,    ''      ),
                                (   3,         3,          1491,    ''      ),
                              ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                # (     60.0,      50.0,       0.2    ),
                                # (     50.0,      40.0,       0.5    ),
                                # (     40.0,      10.0,       5.0    ),
                                (     50.0,      45.0,       0.5    ),
                                (     45.0,      10.0,       5.0    ),
                                (     10.0,       5.0,       0.5    ),
                                (      5.0,      -0.1,       0.2    ),
                              ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     40.0,      -0.1,       0.2    ),
                              ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                              ],
        },

        'OPM-K100C' : {
            'MaxLane'     : 16,
            'OscType'     : 'EEPROM',
            'Description' : '''
                            '======================================================================================='
                            '=                            OPM-K100C Calibrate Connection                            '
                            '======================================================================================='
                            '                                                                                       '
                            '                                                        OUT1   -----------             '
                            '      ----------       ---------       ----------    /------> | OPM (REF) |            '
                            '     | EEPROM | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
                            '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
                            '                                                        OUT2   -----------             '
                            '                                                                                       '
                            '======================================================================================='
                            ''',
            'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
                                (   0,         0,          1271,    ''      ),
                                (   1,         1,          1291,    ''      ),
                                (   2,         2,          1311,    ''      ),
                                (   3,         3,          1331,    ''      ),

                                (   4,         4,          1351,    ''      ),
                                (   5,         5,          1371,    ''      ),
                                (   6,         6,          1391,    ''      ),
                                (   7,         7,          1411,    ''      ),

                                (   8,         8,          1431,    ''      ),
                                (   9,         9,          1451,    ''      ),
                                (   10,        10,         1471,    ''      ),
                                (   11,        11,         1491,    ''      ),

                                (   12,        12,         1511,    ''      ),
                                (   13,        13,         1531,    ''      ),
                                (   14,        14,         1551,    ''      ),
                                (   15,        15,         1571,    ''      ),
                              ],

            'CalibrateMap'  : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     50.0,      34.2,       2.0    ),   # 42
                                (     34.2,      33.0,       0.1    ),   # 6   0.2
                                (     33.0,      14.4,       0.2    ),   # 37  0.5
                                (     14.4,      0.1,       0.2    ),   # 72
                                (      0.1,      -0.1,       0.1    ),

                                
                              ],
            'VerifyMap'     : [
                                #  ATT_Start   ATT_Stop    ATT_Step
                                (     50.0,      -0.1,       0.5    ),  # 45.0,      -0.1,       0.2
                              ],
            'VerifySpec'    : [
                                #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
                                (    -99.9,     -55.0,     50.00,     30.00  ),
                                (    -60.0,     -55.0,      1.00,      0.50  ),
                                (    -55.0,     -50.0,      0.30,      0.15  ),
                                (    -50.0,       0.0,      0.10,      0.05  ),
                                (      0.0,      99.9,      0.30,      0.15  ),
                              ],
        },


    }

    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

    def do_init(self, args):
        'init --- Init for OPM'

        # do basic configuration
        self.Printf('\n 初始化基础配置  ........................... ')
        self.initBasicConfig()
        self.Printf('\n初始化完成.\n')

        self.Printf('\n 重启DUT  ........................... ')
        self.Reboot()
        self.Printf('\n重启完成.\n')

        return False

    def _switchPageSelf(self,i2cAddr,page):
        self.write(i2cAddr,0x7F,page)
        time.sleep(0.5)

    def _enterPwdSelf(self,i2cAddr,pwd):
        # self.write(i2cAddr,0x7B,pwd)
        self.write(i2cAddr,0x7B,UintToList(pwd,32,8))
        time.sleep(0.5)

    def _getADC(self, vLane, vTolerance=0x3):
        if _vendorPN == 'OPM-K100C':
            _aRegADC = _aRegADC_16CH
        else:
            _aRegADC = _aRegADC
        aAdcBuf = [0xFFFF for i in range(8)]
        self.SwitchPage(0xC0)
        self._enterPwdSelf(I2C_ADDR,PWD.FACTORY)
        self._enterPwdSelf(I2C_ADDR,PWD.DIAG)
        for i in range(10000//200):  # (10000//200)
            time.sleep(0.1)
            vADC = ListToUint(self.Read(_aRegADC[vLane],2))

            for j in range(len(aAdcBuf)-1):
                aAdcBuf[j] = aAdcBuf[j+1]
            aAdcBuf[len(aAdcBuf)-1] = vADC

            if abs(max(aAdcBuf)-min(aAdcBuf)) <= vTolerance:
                # ADC stable
                return (statistics.mean(aAdcBuf))

        # time.sleep(0.5)
        for i in range(4):
            time.sleep(0.2)
            aAdcBuf[i] = ListToUint(self.Read(_aRegADC[vLane],2))
        return (statistics.mean(aAdcBuf))

    def _getADC_READ(self, vLane, vTolerance=0x3):
        if _vendorPN == 'OPM-K100C':
            _aRegADC = _aRegADC_16CH
        else:
            _aRegADC = _aRegADC
        aAdcBuf = [0xFFFF for i in range(8)]
        self.SwitchPage(0xC0)
        self._enterPwdSelf(I2C_ADDR,PWD.FACTORY)
        self._enterPwdSelf(I2C_ADDR,PWD.DIAG)
        vADC = ListToUint(self.Read(_aRegADC[vLane],2))
        return (vADC)


    def _resetOffset(self, vLane):
        time.sleep(0.04)
        self._switchPageSelf(I2C_ADDR,0x00)
        self.Write(0xA0+vLane*2, [0x00,0x00])
        time.sleep(0.5)
        vADC = self._getADC(vLane)
        
        time.sleep(0.0)

        return vADC

    def _recordTime(self):
        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x80)
        self.Write(0xF0, list(sTime))
        self._i2cm.SetWriteDelay(0)
        return sTime

    def _getDeltaColor(self, vDelta, vOpm):
        
        for (vOpmStart,vOpmEnd,vAlarmTH,vWarnTH) in self._verifySpec:
            if (vOpm >= vOpmStart) and (vOpm < vOpmEnd):
                if abs(vDelta) > vAlarmTH:
                    # global abnormalPoints
                    # abnormalPoints += 1
                    print('             F', end='')
                    self.fail_num += 1
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    print('             W', end='')
                    self.pass_num += 1
                    return 'YELLOW'
                else:
                    print('             P', end='')
                    self.pass_num += 1
                    return 'NORMAL'
        return 'NORMAL'

    def recordLutData(self,ATT_List,OPM_REF_List,ADC_List,Record_List,laneID):
        pass
        
    def recordVerifyData(self,record_num,ATT_List,OPM_REF_List,OPM_DUT_List,Delta_List):
        report.REPORT().record_opm_verify_data(
            record_num,
            ATT_List,
            OPM_REF_List,
            OPM_DUT_List,
            Delta_List)

    def clear_opm_wl_init(self,vlane):
        # 切换页数
        self._switchPageSelf(I2C_ADDR,0x81)

        self._enterPwdSelf(I2C_ADDR,PWD.FACTORY)
        self._enterPwdSelf(I2C_ADDR,PWD.DIAG)

        zero = {0x00,0x00}

        # 进行对应通道清零
        target_channel_low= 0x80 + vlane*2
        target_channel_high = 0x81 + vlane*2 

        self.write(I2C_ADDR,target_channel_low,0x00)
        time.sleep(0.5)
        self.write(I2C_ADDR,target_channel_high,0x00)  

    def calibrate(self, vLane, vWavelengthID, vWavelength,wb):
        print(f'=====================Calibrate Lane {vLane}, Wavelength {vWavelength} =====================')

        self.clear_opm_wl_init(vLane)

        print(f'设置VOA波长({vWavelength}nm) ....... ' ,end='')
        self._voa.SetWavelength(vWavelength)
        print('设置完成.\n',end='')

        print(f'设置参考({vWavelength}nm) ....... ', end='')
        self._opm_ref.SetWavelength(vWavelength)
        print('设置完成.\n',end='')

        print('将OSC输出失能 ................ ', end='')
        if self.mbert != None:
            self.enable_dut_channel_output(0x010, 0x82, 0)
            self.enable_dut_channel_output(0x110, 0x82, 0)
        self._osw.Activate([0,1])
        self._voa.SetOutputEnable(False)
        time.sleep(0.1)   # wait for optical stable
        print('Done.\n',end='')

        if vWavelengthID == 0:
            print('重置Lane偏移值 ................. ', end='')
            vOffset = int(self._resetOffset(vLane))
            print(f'重置完成. {vOffset:#x}\n', end='')

        print('将OSC输出使能 ................. ',end='')
        if self.mbert != None:
            if vLane < 8:
                self.enable_dut_channel_output(0x010, 0x82, vWavelength)
            else:
                self.enable_dut_channel_output(0x110, 0x82, vWavelength)
        
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        print('Done\n',end='')

        print('开始查找LUT .................. \n',end='')

        vLutStart = _16CH_LUT_SIZE_MAX*vLane
        vLutWavelength = vLutStart
        vLutNumStart = vLutStart + 0x2 
        vLutManualOffset = vLutStart + 0x4   # 手动偏移
        vLutGateStart = vLutStart + 0x30    # 48-447  
        vLutSlopeStart = vLutStart + 0x1C0  # slope
        vLutOffsetStart = vLutStart + 0x4E0 # offset

        print('(LutStart[%.4X]) \n' % vLutStart, end='')
        print('(vLutWavelength[%.4X]) \n' % vLutWavelength, end='')
        print('(vLutNumStart[%.4X]) \n' % vLutNumStart, end='')
        print('(vLutManualOffset[%.4X]) \n' % vLutManualOffset, end='')
        print('(vLutGateStart[%.4X]) \n' % vLutGateStart, end='')
        print('(vLutSlopeStart[%.4X]) \n' % vLutSlopeStart, end='')
        print('(vLutOffsetStart[%.4X]) \n' % vLutOffsetStart, end='')
        
        if _vendorPN == 'OPM-K100C':
            vLutStart = _16CH_LUT_SIZE_MAX*vLane
            size_max = _16CH_LUT_SIZE_MAX*(vLane+1)
            LUT_HEADER_SIZE = 48
            LUT_INDEX_SIZE  = 4
        else:
            vLutStart = LUT_SIZE_MAX*vLane
            size_max = LUT_SIZE_MAX*(vLane+1)
            LUT_HEADER_SIZE = 16
            LUT_INDEX_SIZE  = 4
            
        # while vLutStart < size_max:
        #     wavelength = ListToUint(self._eeprom.Read(vLutStart+0,2))
        #     lutSize    = ListToUint(self._eeprom.Read(vLutStart+4,1))*0x80
        #     if wavelength == 0xFFFF:
        #         print('Fail 无校准查找表数据\n', end='')
        #         break
        #     elif vWavelength == wavelength:
        #         # print('Fail.已退出校准',end='')
        #         # raise Exception('There is LUT already existed for Wavelength[%d]!\n' % vWavelength)
        #         break
        #     print('=')
        #     vLutStart += lutSize
        # else:
        #     # print('Fail.',end='')
        #     # raise Exception('LUT Page Full!')
        #     print(' ')
        print(f'Done. (LutStart[{vLutStart:#x}]) \n',end='')

        print('开始校准:')
        AttList = []
        OpmRefList = []
        ADCList = []
        RecordPointList = []
        cal_num_flag = 0
        aCalibrateTable = []
        for (vAttStart,vAttEnd,vAttStep) in self._calibrateMap:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self._voa.SetAttenuation(vATT)
                AttList.append(vATT)
                
                # read OPM power
                self._osw.Activate([0,0])
                time.sleep(0.5)
                vOPM = self._opm_ref.GetPower()
                original_OPM_ref = round((vOPM*100),2) # 保留小数点后两位  四舍五入
                OpmRefList.append(vOPM)
                vOPM_F = "{0:.{1}f}".format(vOPM, 2)
                print(f'  ATT: {vATT}dB   OPM-REF: {vOPM_F}dBm',end='')

                if vOPM < OPM_MIN_VAL:
                    print('                 (ignored)\n',end='')
                else:
                    # read ADC
                    
                    self._osw.Activate([0,1])
                    time.sleep(0.5)
                    vADC = self._getADC(vLane)
                    print('    ADC: %s' % vADC,end='')
                    ADCList.append(vADC)

                    # record this point
                    # vOPM = int(round(vOPM*100)) & 0xFFFF
                    # aCalibrateTable[vADC] = vOPM
                    RecordPoint=vOPM
                    RecordPointList.append(RecordPoint)

                    # 记录LUT
                    cal_data = (vATT, original_OPM_ref, vADC)
                    aCalibrateTable.append(cal_data)    
                    cal_num_flag += 1

                    print('\n', end='')
                
        # generate LUT contents
        print('校准点数：%d \n' % cal_num_flag, end='')
        print('生成LUT数据：\n', end='')
        LUT_GATE_LIST = []
        LUT_SLOPE_LIST = []
        LUT_OFFSET_LIST = []
        LUT_CAL_NUM_LIST = []
        LUT_CAL_WAVELENGTH_LIST = []
        LUT_CAL_MANUAL_OFFSET_LIST = []
        try:
            for i in range(len(aCalibrateTable)-1):
                (ATT_SET0,OPM_REF0,OPM_DUT0) = aCalibrateTable[i+0]
                (ATT_SET1,OPM_REF1,OPM_DUT1) = aCalibrateTable[i+1]

                slope = ((OPM_REF1) - (OPM_REF0)) / (OPM_DUT1-OPM_DUT0)
                offset = OPM_REF0 - (slope * OPM_DUT0)

                slope_hex = int(round(slope*4096)) & 0xFFFFFFFF
                offset_hex = int(round(offset)) & 0xFFFFFFFF

                OPM_REF0 = int(round(OPM_REF0))
                OPM_REF1 = int(round(OPM_REF1))
                OPM_DUT0 = int(round(OPM_DUT0))
                OPM_DUT1 = int(round(OPM_DUT1))

                try:
                    # 打印LUT数据
                    print('Gate:   %.4x  ' % int(OPM_DUT1), end='')
                    print('Slope:  %.8x  ' % (slope_hex), end='')
                    print('Offset: %.8x  ' % (offset_hex), end='')
                    print('\n', end='')
                except Exception as e:
                    print(e)

                # gate
                gate_low = (OPM_DUT1>>0)&0xFF
                gate_high = (OPM_DUT1>>8)&0xFF
                LUT_GATE_LIST.append(gate_low)
                LUT_GATE_LIST.append(gate_high)
                # LUT_GATE_LIST.append(gate_high)
                # LUT_GATE_LIST.append(gate_low)

                # slope
                slope_low1 = int(slope_hex)&0xFF
                slope_low2 = int(slope_hex>>8)&0xFF
                slope_high1 = int(slope_hex>>16)&0xFF
                slope_high2 = int(slope_hex>>24)&0xFF
                LUT_SLOPE_LIST.append(slope_low1)
                LUT_SLOPE_LIST.append(slope_low2)
                LUT_SLOPE_LIST.append(slope_high1)
                LUT_SLOPE_LIST.append(slope_high2)
                # LUT_SLOPE_LIST.append(slope_high2)
                # LUT_SLOPE_LIST.append(slope_high1)
                # LUT_SLOPE_LIST.append(slope_low2)
                # LUT_SLOPE_LIST.append(slope_low1)

                # offset
                offset_low1 = int(offset_hex)&0xFF
                offset_low2 = int(offset_hex>>8)&0xFF
                offset_high1 = int(offset_hex>>16)&0xFF
                offset_high2 = int(offset_hex>>24)&0xFF
                LUT_OFFSET_LIST.append(offset_low1)
                LUT_OFFSET_LIST.append(offset_low2)
                LUT_OFFSET_LIST.append(offset_high1)
                LUT_OFFSET_LIST.append(offset_high2)
                # LUT_OFFSET_LIST.append(offset_high2)
                # LUT_OFFSET_LIST.append(offset_high1)
                # LUT_OFFSET_LIST.append(offset_low2)
                # LUT_OFFSET_LIST.append(offset_low1)

        except Exception as e:
            print('Fail. (%s)' % e)
            raise
        time.sleep(0.2)
        cal_wavelength = int(vWavelength) & 0xFFFF
        cal_wavelength_low = int(cal_wavelength) & 0xFF
        cal_wavelength_high = int(cal_wavelength >>8) & 0xFF
        LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_low)
        LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_high)
        # LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_high)
        # LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_low)

        cal_manual_offset = 0x0
        cal_manual_offset_low = int(cal_manual_offset) & 0xFF
        cal_manual_offset_high = int(cal_manual_offset >>8) & 0xFF
        LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_low)
        LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_high)
        # LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_high)
        # LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_low)
        
        cal_num_flag_low = int(cal_num_flag) & 0xFF
        cal_num_flag_high = int(cal_num_flag >>8) & 0xFF
        LUT_CAL_NUM_LIST.append(cal_num_flag_low)
        LUT_CAL_NUM_LIST.append(cal_num_flag_high)
        # LUT_CAL_NUM_LIST.append(cal_num_flag_high)
        # LUT_CAL_NUM_LIST.append(cal_num_flag_low)

        # eeprom 写入校准点数量
        print('在内存中写入LUT数据 ................ ')
        self._eeprom.Write(vLutWavelength, LUT_CAL_WAVELENGTH_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutManualOffset, LUT_CAL_MANUAL_OFFSET_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutNumStart, LUT_CAL_NUM_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutGateStart, LUT_GATE_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutSlopeStart, LUT_SLOPE_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutOffsetStart, LUT_OFFSET_LIST)
        print('Done.\n')

        print('将VOA重置为最大衰减 .. ')
        self._voa.SetAttenuation(0xFFFF)
        print('Done.\n')

        print('失能OSC输出 ................ ')
        if vLane < 8:
            self.enable_dut_channel_output(0x010, 0x82, 0)
        else:
            self.enable_dut_channel_output(0x110, 0x82, 0)
        print('Done.\n')

    def verify(self, vLane, ID, vWavelength,wb,index):
        print(f'=====================Verify Lane {vLane}, Wavelength [{vWavelength}nm] =====================\n', end='')

        print(f'设置OSC波长({vWavelength}nm) ....... ', end='')
        if vLane < 8:
            self.enable_dut_channel_output(0x010, 0x82, vWavelength)
        else:
            self.enable_dut_channel_output(0x110, 0x82, vWavelength)
        print('Done.\n', end='')

        print(f'设置VOA波长({vWavelength}nm) ....... ',end='')
        self._voa.SetWavelength(vWavelength)
        print('Done.\n', end='')

        print(f'设置参考OPM波长({vWavelength}nm) ... ', end='')
        self._opm_ref.SetWavelength(vWavelength)
        print('Done.\n', end='')

        print(f'设置待测OPM波长({vWavelength}nm) ... ', end='')
        self._opm_dut.SetWavelength(vWavelength, vLane)
        print('Done.\n', end='')

        print('使能OSC输出 ................. ', end='')
        if vLane < 8:
            self.enable_dut_channel_output(0x010, 0x82, vWavelength)
        else:
            self.enable_dut_channel_output(0x110, 0x82, vWavelength)

        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        print('Done.\n', end='')

        print('start verify: \n', end='')
        AttList = []
        OpmRefList = []
        OpmDutList = []
        DeltaList = []
        for (vAttStart,vAttEnd,vAttStep) in self._verifyMap:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                time_title = time.strftime(" -> %Y%m%d-%H%M%S", time.localtime())
                print(f'{time_title}  ATT: {vATT}dB', end='')
                self._voa.SetAttenuation(vATT)
                AttList.append(vATT)

                # read OPM-REF power
                self._osw.Activate([0,0])
                time.sleep(0.1)
                vOPM_REF = self._opm_ref.GetPower()
                vOPM_REF_F = "{0:.{1}f}".format(vOPM_REF, 2)
                print(f'    OPM(REF): {vOPM_REF_F}dBm', end='')
                OpmRefList.append(vOPM_REF)

                # read OPM-DUT power
                self._osw.Activate([0,1])
                time.sleep(0.1)
                vOPM_DUT = self._opm_dut.GetPower(vLane)
                vOPM_DUT_F = "{0:.{1}f}".format(vOPM_DUT, 2)
                print(f'    OPM(DUT): {vOPM_DUT_F}dBm', end='')
                OpmDutList.append(vOPM_DUT)

                # calculate delta value
                vDelta = vOPM_REF - vOPM_DUT
                vDelta_F = "{0:.{1}f}".format(vDelta, 2)
                print('    Delta: ', end='')
                print(f'{vDelta_F}dBm', end='')
                bHighlight=self._getDeltaColor(vDelta,vOPM_REF)
                DeltaList.append(vDelta)

                if bHighlight == 'RED':
                    vADC = self._getADC(vLane)
                    print('    ADC: %s' % vADC,end='')

                print('\n',end='')
        
        self.recordVerifyData(getTestIdDict[index],AttList,OpmRefList,OpmDutList,DeltaList)

        print('Reset VOA to Maximum Attenuation .. ', end='')
        self._voa.SetAttenuation(0xFFFF)
        print('Done.\n', end='')

        print('Disable OSC Output ................ ', end='')
        if vLane < 8:
            self.enable_dut_channel_output(0x010, 0x82, 0)
        else:
            self.enable_dut_channel_output(0x110, 0x82, 0)
        print('Done.\n', end='')
    
    def show_description(self):
        show_self_description = self._productInfo['Description']
        return show_self_description

    def do_calibrate(self, args):
        'calibrate {--verify-only} --- Calibrate OPM'
        _pass_num_this_test = 0
        _fail_num_this_test = 0
        _all_statistical_time = 0
        _cal_statistical_time_list = []
        _mea_statistical_time_list = []
        # argument check
        bVerifyOnly = False
        try:
            if len(args) == 0:
                pass
            elif len(args) == 1:
                if args[0] == '--verify-only':
                    bVerifyOnly = True
            else:
                raise Exception()
        except:
            # self.Printf(' (Invalid Input Arguments)\n')
            print(' (Invalid Input Arguments)\n')
            return False

        # check whether VendorPN is supported
        if _vendorPN not in self._productTable:
            # self.Printf(' (Unsupported Vendor PN)\n')
            print(' (Unsupported Vendor PN)\n')
            return False

        # get product information
        self._productInfo  = self._productTable[_vendorPN]
        sDescription       = self._productInfo['Description']         # 描述
        sOscType           = self._productInfo['OscType']             # OSC(光源)类型 对于16通道OPM，分为单模块single/多通道集合collection

        vMaxLane           = self._productInfo['MaxLane']             # 最大通道数
        aWavelengthTable   = self._productInfo['WavelengthMap']       # 波长表
        self._calibrateMap = self._productInfo['CalibrateMap']        # 校准表
        self._verifyMap    = self._productInfo['VerifyMap']           # 验证表
        self._verifySpec   = self._productInfo['VerifySpec']          # 验证规格

        # re-connect RDI
        get_rdi.Connect()

        # show information
        self.show_info()

        # print('\n' + '='*79)

        vOffset_OpmRef = 0.3
        
        sOpmOffset= 0.0   # 0.3
        vOffset_OpmRef = sOpmOffset 
        print(f'Input OPM-REF Offset (dBm): {vOffset_OpmRef}')       

        self.Printf('初始化光源  关闭所有通道出光 ....... \n')
        
        # if self.mbert != None:
        #     self.enable_dut_channel_output(0x010, 0x82, 0)
        #     self.enable_dut_channel_output(0x110, 0x82, 0)
        

        print('Init OSW ....... ')
        self._osw = OSW2(_instrument, sType='OSW-6101')
        _osw_device_name = self._osw.GetDeviceName()
        print(f'Done. DeviceName: {_osw_device_name}')

        # print('Init VOA ....... ')
        # self._voa = VOA()
        # _voa_device_name = self._voa.GetDeviceName()
        # print(f'Done. DeviceName: {_voa_device_name}')

        print('Init OPM-REF ... ')
        self._opm_ref = OPM_AG(vPowerOffset=vOffset_OpmRef)
        _opm_ref_device_name = self._opm_ref.GetDeviceName()
        print(f'Done. DeviceName: {_opm_ref_device_name}')

        self._opm_dut = OPM2(_instrument, sType=_vendorPN)
        get_opm_dut_device_name = self._opm_dut.GetDeviceName()
        print(f'Done. (DeviceName: {get_opm_dut_device_name})', end='')
        print('\n', end='') 

        try:
            workbook = xl.Workbook()
            if 'Sheet' in workbook.sheetnames:
                workbook.remove(workbook['Sheet']) # 删除默认的Sheet
            global formattedTime
            now = datetime.now()
            formattedTime = now.strftime("%Y%m%d-%H%M")
        except Exception as e:
            print(f"创建Excel文件失败: {e}")

        print('\n', end='')

        for item in aWavelengthTable:
            # 提取所有LaneID（每个元组的第一个元素）
            vLane = item[0]
            vWavelengthID = item[1]
            vWavelength = item[2]
            cal_LaneName = f'calibrate_CH_{vLane}'
            calLaneValue = int(getTestName[cal_LaneName])
            measure_LaneName = f'measure_CH_{vLane}'
            measure_LaneValue = int(getTestName[measure_LaneName])

            if calLaneValue == 1:
                (cal_start_time,cal_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)
                # self.calibrate(vLane, vWavelengthID, vWavelength,workbook)

                
                self.SwitchPage(0xC0)
                self._enterPwdSelf(I2C_ADDR,PWD.FACTORY)
                self._enterPwdSelf(I2C_ADDR,PWD.DIAG)
                # while True:
                    # 持续读取ADC
                    # vADC = self._getADC(vLane)
                    # vADC = self._getADC_READ(vLane)
                    # print('    ADC: %s \n' % vADC,end='')

                # 持续读取参考功率计
                print(f'设置参考({vWavelength}nm) ....... ', end='')
                self._opm_ref.SetWavelength(vWavelength)
                print('设置完成.\n',end='')
                print(f'设置待测OPM波长({vWavelength}nm) ... ', end='')
                self._opm_dut.SetWavelength(vWavelength, vLane)
                print('Done.\n', end='')
                # print(f'设置VOA波长({vWavelength}nm) ....... ' ,end='')
                # self._voa.SetWavelength(vWavelength)
                # print('设置完成.\n',end='')

                # self._voa.SetOutputEnable(True)

                
                # vATT = [1,2,3,4,5,6,7,8,9]
                # i=0
                while True:

                    self._osw.Activate([0,0])
                    time.sleep(0.5)
                    now = datetime.datetime.now()
                    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
                    print('****** %s ****** ' % (now_str) , end='')
                    vOPM = self._opm_ref.GetPower()
                    original_OPM_ref = round((vOPM*100),2) # 保留小数点后两位  四舍五入
                    vOPM_F = "{0:.{1}f}".format(vOPM, 2)
                    print(f'OPM-REF: {vOPM_F}dBm',end='')


                    # self._voa.SetAttenuation(vATT[i])
                    # i+=1
                    # if i>=len(vATT)-1:
                    #     i=0
                    

                    self._osw.Activate([0,1])
                    time.sleep(0.5)
                    vOPM_DUT = self._opm_dut.GetPower(vLane)
                    vOPM_DUT_F = "{0:.{1}f}".format(vOPM_DUT, 2)
                    print(f'    OPM(DUT): {vOPM_DUT_F}dBm', end='')
                    vADC = self._getADC(vLane)
                    print('    ADC: %s ' % vADC,end='')

                    print("\n", end='')

                    time.sleep(2)

                    



                # print('更新EEPROM校验和 ..... \n', end='')
                # print('请耐心等待 ..... ', end='')

                # self.eepromSig(LUT_SIZE_MAX*vMaxLane)
                # print('Done.\n', end='')

                print('记录校准时间 ... ', end='')
                sTime = self._recordTime()
                print(f'Done. {sTime} \n', end='')

                # backup EEPROM   注释后就不再进行EEPROM数据备份
                # self.do_eeprom_backup([])

                # print('Reboot DUT  ........................... ', end='')
                # self.Reboot()
                # print('Done.\n', end='')

                # print('Wait for DUT Connection ............... ', end='')
                # time.sleep(11)
                # while not self.Probe():
                #     pass
                print('Done.\n', end='')
                (cal_end_time,cal_end_time_str) = report.REPORT.getRportParameters_single_end_time_process(self)
                _cal_statistical_time_list.append((cal_end_time - cal_start_time)) 

            if measure_LaneValue == 1:
                (mea_start_time,mea_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)
                print('Init OPM-DUT ... ',end='')
                self._opm_dut = OPM2(_instrument, sType=_vendorPN)
                get_opm_dut_device_name = self._opm_dut.GetDeviceName()
                print(f'Done. (DeviceName: {get_opm_dut_device_name})', end='')
                print('\n', end='') 
                self.verify(vLane, vWavelengthID, vWavelength,workbook,measure_LaneName)
                if self.fail_num < 1:
                    _pass_num_this_test += 1
                    _fail_num_this_test = 0
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"PASS")
                    self.pass_num = 0
                elif (self.fail_num >= 1) and (self.fail_num < 6) :
                    _pass_num_this_test += 1
                    _fail_num_this_test = 0
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"PASS")
                    self.pass_num = 0    
                else:
                    _fail_num_this_test += 1
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"FAIL")
                    self.pass_num = 0
                (mea_end_time,mea_end_time_str) = report.REPORT.getRportParameters_single_end_time_process(self)
                _mea_statistical_time_list.append((mea_end_time-mea_start_time))
        _all_statistical_time = int(sum(_cal_statistical_time_list)) + int(sum(_mea_statistical_time_list))
        report.REPORT.getRportParameters_execute_time(self,_all_statistical_time)
        
        print('测试执行流程结束。 \n', end='') 
        print('（建议）根据实际需求，手动进行测试日志保存\n', end='') 
        _pass_num_this_test = 0
        _fail_num_this_test = 0
        return False       
    
    def switchPageSelf(self,i2cAddr,page):
        self.write(i2cAddr,0x7F,page)
        time.sleep(0.02)

    def switchPageSelf_MBERT(self,i2cAddr,page):
        self.mbert.Write_MBERT(i2cAddr,0x7E,UintToList(page,16,8))
        time.sleep(0.02)
    
    def EnterPwdSelf(self,i2cAddr,pwd):
        # self.write(i2cAddr,0x7B,pwd)
        self.write(i2cAddr,0x7B,UintToList(pwd,32,8))
        time.sleep(0.02)
      
    def do_testOSC(self,args):
        'testOSC --- debug OSC'
        # 110-1017-00-01-08-05_Memmap
        # A2 0x6E 6 RT_CTRL_SW_TXDIS
        self.writeBit(0x000000A2,0x6E,6,1)  #

    def do_read_adc(self,args):
        'read_adc --- 读取ADC'
        # 创建excel文件
        workbook = xl.Workbook()
        sheet = workbook.active

        i2c_addr = 0xA2
        readADC_addr = 0x00 # adc地址，需要根据实际情况修改
        adc_values_list = []
        for i in range(0,1000,1):
            vADC = ListToUint(self.read(i2c_addr,readADC_addr,2))
            adc_values_list.append(vADC)
            
            time.sleep(0.5) # 延时500s

        sheet.append(adc_values_list)
        workbook.save(filename="read_adc_1000.xlsx")

    def show_info(self):      
        print(" ============= DUT Information ==============")
        print(f"  -> Vendor Name    : {_vendorName}")
        print(f"  -> Vendor PN       : {_vendorPN}")
        print(f"  -> Vendor SN       : {_vendorSN}")
        print(f"  -> Date   Code     : {_dateCode}")
        print(f"  -> Firmware Version: {_fwVersion}")
        print(f"  -> State Machine   : {_machineState}")
        print(" ============================================")

    def enable_dut_channel_output(self,page,register_address,target_wavelength):
        data = {
            0x10: {
                0x82: [
                    {"binary": "11111111", "hex": 0xFF, "wavelength": 0},  # 0这个波长无实际意义，用来关闭光源输出
                    {"binary": "11111110", "hex": 0xFE, "wavelength": 1271},
                    {"binary": "11111101", "hex": 0xFD, "wavelength": 1291},
                    {"binary": "11111011", "hex": 0xFB, "wavelength": 1311},
                    {"binary": "11110111", "hex": 0xF7, "wavelength": 1331},
                    {"binary": "11101111", "hex": 0xEF, "wavelength": 1351},
                    {"binary": "11011111", "hex": 0xDF, "wavelength": 1371},
                    {"binary": "10111111", "hex": 0xBF, "wavelength": 1391},
                    {"binary": "01111111", "hex": 0x7F, "wavelength": 1411},
                ]
            },
            0x110: {
                0x82: [
                    {"binary": "11111111", "hex": 0xFF, "wavelength": 0},
                    {"binary": "11111110", "hex": 0xFE, "wavelength": 1431},
                    {"binary": "11111101", "hex": 0xFD, "wavelength": 1451},
                    {"binary": "11111011", "hex": 0xFB, "wavelength": 1471},
                    {"binary": "11110111", "hex": 0xF7, "wavelength": 1491},
                    {"binary": "11101111", "hex": 0xEF, "wavelength": 1511},
                    {"binary": "11011111", "hex": 0xDF, "wavelength": 1531},
                    {"binary": "10111111", "hex": 0xBF, "wavelength": 1551},
                    {"binary": "01111111", "hex": 0x7F, "wavelength": 1571},
                ]
            }
        }
        # 定义一个变量值
        output_value = 0
        for entry in data[page][register_address]:
            if entry["wavelength"] == target_wavelength:
                output_value = entry["hex"]

        # 切页操作
        self.switchPageSelf_MBERT(0x000000A0,page)
        time.sleep(0.2)

        # 在对应寄存器写入输出值
        self.mbert.Write_MBERT(0x000000A0,register_address,output_value)
        time.sleep(0.2)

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
        testFilePath = 'project/TEST/_A_T_16CH_OPM/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()
        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        (get_i2cm,get_info) = self.transfer_connect_device_info()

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

        self._eeprom = EEPROM(get_m_i2c, 0xA8, 'AT24C512')

        testP_cfg = pCFG() # 创建一个参数配置类的实例
        testO_cfg = oSelect()  # 创建一个测试项类的实例
        self.mbert = None
        # if is_mbert == True: # 如果使用的mbert对应的单个模块（直接是16ch）
        #     self._instrument = instrument.Instrument()
        #     self.mbert = BERT(self._instrument,0xFFFFFFFF,'ZMBERT')
        #     print("mbert初始化完成")
        
        getParam  = testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
        (getTestId,getTestName,getCaseSwith,getTestIdDict) = testO_cfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
        
        getReportSwith = testO_cfg.getReportSwitch(testFilePath,testOpFileName)

        isRV = getParam['isReleaseVersion']  #根据设备是否处于研发阶段，关联对应的memmap
        memPath = getParam['localMemapFilePath']
        mamName = getParam['localMemapFileName']
        saveFileName = getParam['ReportFileName']

        self.product_table()

        # 执行测试前，读取用例数等信息
        if getReportSwith == 1:
            # 获取测试用例总数
            self.test_case_all_num = report.REPORT.getRportParameters_all_test_case_number(self,testFilePath,testOpFileName)
            # 获取将要执行的测试用例数
            self.test_case_run_num = report.REPORT.getRportParameters_test_case_will_run(self,testFilePath,testOpFileName)
            self.test_case_skip_num = self.test_case_all_num  - self.test_case_run_num

        else:
            print('未开启测试报告保存，需要注意手动留存数据！！！！！！')

        report.REPORT.init_global_parameters(self)

        self.device_uid = UPLOAD_LOG().return_get_uid()
        print("Device UID: %s \n" % self.device_uid)
        self.do_calibrate(args="")  # 将args设置为空字符串
