"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1  第一版，50G PON 波分光功率计项目 
 * 自动化校准
 * 自动化测试
 *
******************************************************************************
"""

import time
import collections
import statistics
from common.converter import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD

from instrument.voa.voa  import *
from instrument.osw.osw2 import *
from instrument.opm.opm  import *
from instrument.opm.opm2 import *
from instrument.osc      import *

from common.testReport import report
import openpyxl as xl
from common.autoTest.parameter_cfg import PARAMETER_CFG
from common.autoTest.option_select import OPTION_SELECT
from datetime import datetime

# maximum 8KB, for each lane
LUT_SIZE_MAX = 8192

# OPM minimum value
OPM_MIN_VAL = -65.0

class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self,sName='OPM')
        testerName = PARAMETER_CFG.getParameterConfig(self)

        self._aRegADC = [0xC0,0xC2,0xC4,0xC6]

        # supported product table
        self._productTable = {
            # 'OPM-7100C' : {
            #     'MaxLane'     : 4,
            #     'OscType'     : 'OSC-6100',
            #     'Description' : '''
            #                     '======================================================================================='
            #                     '=                            OPM-7100C Calibrate Connection                            '
            #                     '======================================================================================='
            #                     '                                                                                       '
            #                     '                                                        OUT1   -----------             '
            #                     '      ----------       ---------       ----------    /------> | OPM (REF) |            '
            #                     '     | OSC-6100 | --> | HP-8156 | --> | OSW-6101 | --          -----------             '
            #                     '      ----------       ---------       ----------    \------> | OPM (DUT) |            '
            #                     '                                                        OUT2   -----------             '
            #                     '                                                                                       '
            #                     '======================================================================================='
            #                     ''',
            #     'WavelengthMap' : [ # LaneID  WavelengthID  Wavelength  PromptMsg
            #                         (   0,         0,          1296,    ''      ),
            #                         (   1,         0,          1300,    ''      ),
            #                         (   2,         0,          1305,    ''      ),
            #                         (   3,         0,          1309,    ''      ),
            #                       ],

            #     'CalibrateMap'  : [
            #                         #  ATT_Start   ATT_Stop    ATT_Step
            #                         (     60.0,      50.0,       0.2    ),
            #                         (     50.0,      40.0,       0.5    ),
            #                         (     40.0,      10.0,       5.0    ),
            #                         (     10.0,       5.0,       0.5    ),
            #                         (      5.0,      -0.1,       0.2    ),
            #                       ],
            #     'VerifyMap'     : [
            #                         #  ATT_Start   ATT_Stop    ATT_Step
            #                         (     60.0,      -0.1,       0.2    ),
            #                       ],
            #     'VerifySpec'    : [
            #                         #  OPM_Start  OPM_Stop    Alarm_TH   Warn_TH
            #                         (    -99.9,     -55.0,     50.00,     30.00  ),
            #                         (    -60.0,     -55.0,      1.00,      0.50  ),
            #                         (    -55.0,     -50.0,      0.30,      0.15  ),
            #                         (    -50.0,       0.0,      0.10,      0.05  ),
            #                         (      0.0,      99.9,      0.30,      0.15  ),
            #                       ],
            # },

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
                                    (     60.0,      50.0,       0.2    ),
                                    (     50.0,      40.0,       0.5    ),
                                    (     40.0,      35.0,       1.0    ),
                                    (     35.0,      10.0,       5.0    ),
                                    (     10.0,       5.0,       0.5    ),
                                    (      5.0,       1.8,       0.2    ),
                                    (      1.8,       0.5,       1.3    ),
                                    (      0.5,      -0.1,       0.5    ),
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
                                    # (   0,         0,          1342,    ''      ),   # 1366
                                    # (   1,         0,          1490,    ''      ),
                                    (   2,         0,          1577,    ''      ),
                                    # (   3,         0,          1577,    ''      ),
                                  ],

                'CalibrateMap'  : [
                                    #  ATT_Start   ATT_Stop    ATT_Step
                                    (     60.0,      50.0,       0.2    ),   # 50  0.2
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

        }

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

    def _getADC(self, vLane, vTolerance=0x3):
        aAdcBuf = [0xFFFF for i in range(8)]
        self.SwitchPage(0xC0)
        for i in range(10000//200):
            time.sleep(0.2)
            vADC = ListToUint(self.Read(self._aRegADC[vLane],2))

            for j in range(len(aAdcBuf)-1):
                aAdcBuf[j] = aAdcBuf[j+1]
            aAdcBuf[len(aAdcBuf)-1] = vADC

            if abs(max(aAdcBuf)-min(aAdcBuf)) <= vTolerance:
                # ADC stable
                return int(statistics.mean(aAdcBuf))&0xFFFF

        time.sleep(0.5)
        for i in range(4):
            time.sleep(0.2)
            aAdcBuf[i] = ListToUint(self.Read(self._aRegADC[vLane],2))
        return int(statistics.mean(aAdcBuf))&0xFFFF

    def _resetOffset(self, vLane):
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x81)
        self.Write(0x80+vLane*2, [0x00,0x00])
        self.Write(0x90+vLane*2, [0x00,0x00])
        time.sleep(0.5)
        vADC = self._getADC(vLane)
        self.SwitchPage(0x81)
        self.Write(0x90+vLane*2, [(vADC>>8)&0xFF,(vADC>>0)&0xFF])
        self._i2cm.SetWriteDelay(0)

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
                    self.Printf('    F ')
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    self.Printf('    W ')
                    return 'YELLOW'
                else:
                    self.Printf('    P ')
                    return 'NORMAL'
        return 'NORMAL'
    
    def ctlLightSource(self,i2cAddr,offset,isOn):
        #  _RDI_CMD.preloop(self,sName='50G-PON')
        #  self.writeBit(i2cAddr,offset,7,isOn)
         time.sleep(0.5)

    def recordLutData(self,wb,fileName,testName,ATT_List,OPM_RED_List,ADC_List,Record_List,laneID):
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST')
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(fileName) + str(testName) + ".xlsx"))

        sheet1 = wb.create_sheet(title="LUT Data")

        sheet1.cell(row=1,column=1).value = "序号"
        sheet1.cell(row=1,column=2).value = "ATT"
        sheet1.cell(row=1,column=3).value = "OPM-REF"
        # sheet1.cell(row=1,column=4).value = "ADC"
        sheet1.cell(row=1,column=5).value = "记录点"
        sheet1.cell(row=1,column=6).value = "LaneID"
        sheet1.nunber_format = '0.00'
        for i in range(len(ATT_List)):
            sheet1.cell(row=i+2,column=1).value = i 
            sheet1.cell(row=i+2,column=2).value = ATT_List[i]
            sheet1.cell(row=i+2,column=3).value = OPM_RED_List[i]
            # sheet1.cell(row=i+2,column=4).value = ADC_List[i]
            sheet1.cell(row=i+2,column=5).value = Record_List[i]
            sheet1.cell(row=i+2,column=6).value = laneID

        # wb.save(reportFilePath)

        # self.Printf('数据记录已完成！\n')

    def recordVerifyData(self,wb,fileName,testName,ATT_List,OPM_RED_List,OPM_DUT_List,Delta_List):
        _SaveExcelFileDir = '%s/%s' % (os.environ.get('LOG_DIR'),'TEST')
        reportFilePath = os.path.join(_SaveExcelFileDir, (str(fileName) + str(testName) + ".xlsx"))

        sheet2 = wb.create_sheet(title="Test Data")

        sheet2.cell(row=1,column=1).value = "序号"
        sheet2.cell(row=1,column=2).value = "ATT"
        sheet2.cell(row=1,column=3).value = "OPM-REF"
        sheet2.cell(row=1,column=4).value = "OPM-DUT"
        sheet2.cell(row=1,column=5).value = "Delta"
        sheet2.nunber_format = '0.00'
        for i in range(len(ATT_List)):
            sheet2.cell(row=i+2,column=1).value = i 
            sheet2.cell(row=i+2,column=2).value = ATT_List[i]
            sheet2.cell(row=i+2,column=3).value = OPM_RED_List[i]
            sheet2.cell(row=i+2,column=4).value = OPM_DUT_List[i]
            sheet2.cell(row=i+2,column=5).value = Delta_List[i]

        wb.save(reportFilePath)
    def calibrate(self, vLane, vWavelengthID, vWavelength,wb):
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        # self.Printf('设置OSC波长(%dnm) ....... ' % vWavelength)
        # self._osc.SetWavelength(vWavelength)
        # self.Printf('设置完成.\n')

        self.Printf('设置VOA波长(%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('设置完成.\n')

        self.Printf('设置参考(%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('设置完成.\n')

        self.Printf('将OSC输出失能 ................ ')
        # if vLane == 0:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 1:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 2:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        self._osw.Activate([0,1])
        self._voa.SetOutputEnable(False)
        time.sleep(1)   # wait for optical stable
        self.Printf('Done.\n')

        if vWavelengthID == 0:
            self.Printf('重置Lane偏移值 ................. ')
            vOffset = self._resetOffset(vLane)
            self.Printf('重置完成. (%.4X)\n' % vOffset)

        self.Printf('将OSC输出使能 ................. ')
        # self._osc.SetOutputEnable(True)
        # if vLane == 0:
        #     self.ctlLightSource(0x000000A2,0x6E,1)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 1:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,1)
        # elif vLane == 2:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,1)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('开始查找LUT .................. ')
        vLutStart = LUT_SIZE_MAX*vLane
        while vLutStart < LUT_SIZE_MAX*(vLane+1):
            wavelength = ListToUint(self._eeprom.Read(vLutStart+0,2))
            lutSize    = ListToUint(self._eeprom.Read(vLutStart+4,1))*0x80
            if wavelength == 0xFFFF:
                break
            elif vWavelength == wavelength:
                # self.Printf('Fail.')
                # raise Exception('There is LUT already existed for Wavelength[%d]!' % vWavelength)
                break
            vLutStart += lutSize
        else:
            self.Printf('Fail.')
            raise Exception('LUT Page Full!')
        self.Printf('Done. (LutStart[%.4X]) \n' % vLutStart)

        self.Printf('开始校准: \n')
        AttList = []
        OpmRefList = []
        ADCList = []
        RecordPointList = []
        aCalibrateTable = collections.OrderedDict()
        for (vAttStart,vAttEnd,vAttStep) in self._calibrateMap:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)
                AttList.append(vATT)
                
                # read OPM power
                self.Printf('    OPM-REF: ')
                self._osw.Activate([0,0])
                time.sleep(0.5)
                vOPM = self._opm_ref.GetPower()
                self.Printf('%7.3fdBm' % vOPM)
                OpmRefList.append(vOPM)

                if vOPM < OPM_MIN_VAL:
                    self.Printf('                 (ignored)')
                else:
                    # read ADC
                    self.Printf('    ADC: ')
                    self._osw.Activate([0,1])
                    time.sleep(1)
                    vADC = self._getADC(vLane)
                    self.Printf('%.4X' % vADC)
                    self.Printf('    %s' % vADC)
                    ADCList.append(vADC)

                    # record this point
                    vOPM = int(round(vOPM*100)) & 0xFFFF
                    self.Printf('    (%.4X / %.4X)' % (vADC, vOPM))
                    aCalibrateTable[vADC] = vOPM
                    RecordPoint=vOPM
                    RecordPointList.append(RecordPoint)
                
                self.Printf('\n')
        # self.recordLutData(wb,'50G_PON_OPM',formattedTime,AttList,OpmRefList,ADCList,RecordPointList,vLane)
        # generate LUT contents
        self.Printf('生成LUT数据 ............. ')
        LUT_HEADER_SIZE = 16
        LUT_INDEX_SIZE  = 4
        vLUTLen = LUT_HEADER_SIZE + len(aCalibrateTable)*LUT_INDEX_SIZE
        vLUTPageCount = (vLUTLen+0x7F)//0x80
        vLUTLen = vLUTPageCount*0x80
        aLUTBuf = [0x00 for i in range(0x80*vLUTPageCount)]
        aLUTBuf[0] = (vWavelength>>8)&0xFF
        aLUTBuf[1] = (vWavelength>>0)&0xFF
        aLUTBuf[2] = (len(aCalibrateTable)>>8)&0xFF
        aLUTBuf[3] = (len(aCalibrateTable)>>0)&0xFF
        aLUTBuf[4] = vLUTPageCount
        vLUTIndex = 0
        for vADC in aCalibrateTable:
            vOPM = aCalibrateTable[vADC]
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+0] = (vADC>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+1] = (vADC>>0)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+2] = (vOPM>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+3] = (vOPM>>0)&0xFF
            vLUTIndex += 1
        if vLUTLen > LUT_SIZE_MAX:
            self.Printf('Fail.')
            raise Exception('LUT Oversize!')
        self.Printf('Done. (LutSize[%.4X])\n' % vLUTLen)
        time.sleep(0.5)

        self.Printf('在内存中写入LUT数据 ................ ')
        self._eeprom.Write(vLutStart, aLUTBuf)
        self.Printf('Done.\n')

        self.Printf('将VOA重置为最大衰减 .. ')
        self._voa.SetAttenuation(0xFFFF)
        self.Printf('Done.\n')

        self.Printf('失能OSC输出 ................ ')
        # self._osc.SetOutputEnable(False)
        # if vLane == 0:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 1:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 2:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        self.Printf('Done.\n')

    def verify(self, vLane, vWavelengthID, vWavelength,wb):
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        self.Printf('设置OSC波长(%dnm) ....... ' % vWavelength)
        # self._osc.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('设置VOA波长(%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('设置参考OPM波长(%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('设置待测OPM波长(%dnm) ... ' % vWavelength)
        self._opm_dut.SetWavelength(vWavelength, vLane)
        self.Printf('Done.\n')

        self.Printf('使能OSC输出 ................. ')
        # self._osc.SetOutputEnable(True)
        # if vLane == 0:
        #     self.ctlLightSource(0x000000A2,0x6E,1)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,0)
        # elif vLane == 1:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,0)
        #     self.ctlLightSource(0x000000C2,0x6E,1)
        # elif vLane == 2:
        #     self.ctlLightSource(0x000000A2,0x6E,0)
        #     self.ctlLightSource(0x000000B2,0x6E,1)
        #     self.ctlLightSource(0x000000C2,0x6E,0)

        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('开始测试: \n')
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
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)
                AttList.append(vATT)

                # read OPM-REF power
                self._osw.Activate([0,0])
                time.sleep(0.5)
                vOPM_REF = self._opm_ref.GetPower()
                self.Printf('    OPM(REF): %6.2fdBm' % vOPM_REF)
                OpmRefList.append(vOPM_REF)

                # read OPM-DUT power
                self._osw.Activate([0,1])
                time.sleep(0.5)
                vOPM_DUT = self._opm_dut.GetPower(vLane)
                self.Printf('    OPM(DUT): %6.2fdBm' % vOPM_DUT)
                OpmDutList.append(vOPM_DUT)

                self.EnterPwdSelf(0xFFFFFFFF,PWD.FACTORY)
                mADC = self._getADC(vLane)
                self.Printf('%.4X' % mADC)
                self.Printf('    %s' % mADC)

                # calculate delta value
                vDelta = vOPM_REF - vOPM_DUT
                self.Printf('    Delta: ')
                self.Printf('%6.2fdBm' % vDelta, bHighlight=self._getDeltaColor(vDelta,vOPM_REF))
                DeltaList.append(vDelta)

                self.Printf('\n')
        self.recordVerifyData(wb,'50G_PON_OPM',formattedTime,AttList,OpmRefList,OpmDutList,DeltaList)
        self.Printf('Reset VOA to Maximum Attenuation .. ')
        self._voa.SetAttenuation(0xFFFF)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        # self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def do_calibrate(self, args):
        'calibrate {--verify-only} --- Calibrate OPM'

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
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # check whether VendorPN is supported
        if self._vendorPN not in self._productTable:
            self.Printf(' (Unsupported Vendor PN)\n')
            return False

        # get product information
        self._productInfo  = self._productTable[self._vendorPN]
        sDescription       = self._productInfo['Description']         # 描述
        sOscType           = self._productInfo['OscType']             # OSC(光源)类型
        vMaxLane           = self._productInfo['MaxLane']             # 最大通道数
        aWavelengthTable   = self._productInfo['WavelengthMap']       # 波长表
        self._calibrateMap = self._productInfo['CalibrateMap']        # 校准表
        self._verifyMap    = self._productInfo['VerifyMap']           # 验证表
        self._verifySpec   = self._productInfo['VerifySpec']          # 验证规格

        # start logging
        self.LogStart(fileNameHead='calibrate-')

        # re-connect RDI
        self._rdi.Connect()

        # show information
        self.ShowInfo(bRefresh=True)

        self.Printf(sDescription, bHighlight='cyan')
        # self.Printf('确保连接正常后, 按\'Enter\'继续')
        # self.ReadLine('')
        self.Printf('\n' + '='*79 + '\n')

        vOffset_OpmRef = 0.0
        self.Printf('Input OPM-REF Offset (dBm): ')
        sOpmOffset = self.ReadLine('\n (Input): ', bHighlight=True)
        try:
            vOpmOffset = float(sOpmOffset)
        except:
            vOpmOffset = 0
        self.Printf('%.3f\n' % vOpmOffset)
        vOffset_OpmRef = vOpmOffset

        # self.Printf('Init OSC ....... \n')
        # self._osc = OSC2(self._instrument, sType=sOscType)
        # self.Printf('Done. (DeviceName: %s)\n' % self._osc.GetDeviceName())

        self.Printf('Init OSW ....... ')
        self._osw = OSW2(self._instrument, sType='OSW-6101')
        self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        self.Printf('Init VOA ....... ')
        self._voa = VOA()
        self.Printf('Done. (DeviceName: %s)\n' % self._voa.GetDeviceName())

        self.Printf('Init OPM-REF ... ')
        self._opm_ref = OPM(vPowerOffset=vOffset_OpmRef)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_ref.GetDeviceName())

        workbook = xl.Workbook()
        if 'Sheet' in workbook.sheetnames:
            workbook.remove(workbook['Sheet']) # 删除默认的Sheet
        global formattedTime
        now = datetime.now()
        formattedTime = now.strftime("%Y%m%d-%H%M")
        if not bVerifyOnly:
            self.Printf('\n')
            self.Printf('===============================================================================\n', bHighlight='cyan')
            self.Printf('                             Calibration                                       \n', bHighlight='cyan')
            self.Printf('===============================================================================\n', bHighlight='cyan')
            # lane0 1342nm
            # lane1 1490nm
            # lane2 1577nm
            for (vLane,vWavelengthID,vWavelength,sPromptMsg) in aWavelengthTable:
                # if vLane == 3:
                #     break
                # if vWavelength == 1366:
                #     vWavelength = 1342
                self.Printf('\n')
                # self.Printf(' -> 按下"ESC"跳过该点, 或者按下 "ENTER"继续 ...', bHighlight='WHITE')
                # for i in range(3):
                #     time.sleep(0.1)
                # bContinue = False
                # while True:
                #     vRxKey = self.ReadKey()
                #     if vRxKey == self.KEY_ESC:
                #         bContinue = True
                #         break
                #     elif vRxKey == self.KEY_ENTER:
                #         break
                # if bContinue:
                #     continue
                # if sPromptMsg != '':
                #     while self.ReadKey() != -1:
                #         pass
                #     self.Printf(sPromptMsg + ', Press "ENTER" to Continue: ')
                #     self.ReadLine('')
                self.calibrate(vLane, vWavelengthID, vWavelength,workbook)

            self.Printf('Update EEPROM Checksum ..... ')
            self.eepromSig(LUT_SIZE_MAX*vMaxLane)
            self.Printf('Done.\n')

            self.Printf('Record Calibration Time ... ')
            sTime = self._recordTime()
            self.Printf('Done. (%s) \n' % sTime)

            # backup EEPROM
            self.do_eeprom_backup([])

            self.Printf('\n Reboot DUT  ........................... ')
            self.Reboot()
            self.Printf('Done.\n')

            self.Printf('\n Wait for DUT Connection ............... ')
            while not self.Probe():
                pass
            self.Printf('Done.\n')

        self.Printf('Init OPM-DUT ... ')
        self._opm_dut = OPM2(self._instrument, sType=self._vendorPN)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_dut.GetDeviceName())

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                                Verify                                         \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')

        for (vLane,vWavelengthID,vWavelength,sPromptMsg) in aWavelengthTable:
            self.Printf('\n')
            # self.Printf(' -> 按下"ESC"跳过该点, 或者按下 "ENTER"继续 ...', bHighlight='WHITE')
            # for i in range(3):
            #     time.sleep(0.1)
            # bContinue = False
            # while True:
            #     vRxKey = self.ReadKey()
            #     if vRxKey == self.KEY_ESC:
            #         bContinue = True
            #         break
            #     elif vRxKey == self.KEY_ENTER:
            #         break
            # if bContinue:
            #         continue
            # if sPromptMsg != '':
            #     while self.ReadKey() != -1:
            #         pass
            #     self.Printf(sPromptMsg + ', Press "ENTER" to Continue: ')
            #     self.ReadLine('')
            self.verify(vLane, vWavelengthID, vWavelength,workbook)

        self.Printf(' Upload Calibration Data ...............\n')
        self.upload_caldata()

        # end logging
        self.LogEnd()

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                                 DONE                                          \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')

        return False

    def switchPageSelf(self,i2cAddr,page):
        self.write(i2cAddr,0x7F,page)
        time.sleep(0.02)
    
    def EnterPwdSelf(self,i2cAddr,pwd):
        # self.write(i2cAddr,0x7B,pwd)
        self.write(i2cAddr,0x7B,UintToList(pwd,32,8))
        time.sleep(0.02)
    

    def do_debug(self,args):
        'debug --- debug'
        print('程序调试指令')

        # 创建excel文件
        workbook = xl.Workbook()
        if 'Sheet' in workbook.sheetnames:
            workbook.remove(workbook['Sheet']) # 删除默认的Sheet
        Reporting = report.REPORT()
        Reporting.reportFile(workbook, 'test')
        

        # self.ctlLightSource(0x00A2,0x6E,1)
        # self.ctlLightSource(0x00B2,0x6E,1)
        # self.ctlLightSource(0x00C2,0x6E,1)