"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2022      TAC-GENRAY INC.      All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    OPM Calibrating Related.
 * HISTORY:
 *   2019.04.30        Panda.Xiong          Create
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

# maximum 8KB, for each lane
LUT_SIZE_MAX = 8192

# OPM minimum value
OPM_MIN_VAL = -65.0


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='OPM')

        self._aRegADC = [0xC0,0xC2,0xC4,0xC6]

        # supported product table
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
                                    (   1,         0,          1300,    ''      ),
                                    (   2,         0,          1305,    ''      ),
                                    (   3,         0,          1309,    ''      ),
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
        }

    def do_init(self, args):
        'init --- Init for OPM'

        # do basic configuration
        self.initBasicConfig()

        self.Printf('\n Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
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
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    return 'YELLOW'
                else:
                    return 'NORMAL'
        return 'NORMAL'

    def calibrate(self, vLane, vWavelengthID, vWavelength):
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) ....... ' % vWavelength)
        self._osc.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set VOA Wavelength (%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-REF Wavelength (%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
        self._osw.Activate([0,1])
        self._voa.SetOutputEnable(False)
        time.sleep(1)   # wait for optical stable
        self.Printf('Done.\n')

        if vWavelengthID == 0:
            self.Printf('Reset Lane Offset ................. ')
            vOffset = self._resetOffset(vLane)
            self.Printf('Done. (%.4X)\n' % vOffset)

        self.Printf('Enable OSC Output ................. ')
        self._osc.SetOutputEnable(True)
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('Locate LUT Start .................. ')
        vLutStart = LUT_SIZE_MAX*vLane
        while vLutStart < LUT_SIZE_MAX*(vLane+1):
            wavelength = ListToUint(self._eeprom.Read(vLutStart+0,2))
            lutSize    = ListToUint(self._eeprom.Read(vLutStart+4,1))*0x80
            if wavelength == 0xFFFF:
                break
            elif vWavelength == wavelength:
                self.Printf('Fail.')
                raise Exception('There is LUT already existed for Wavelength[%d]!' % vWavelength)
            vLutStart += lutSize
        else:
            self.Printf('Fail.')
            raise Exception('LUT Page Full!')
        self.Printf('Done. (LutStart[%.4X]) \n' % vLutStart)

        self.Printf('Start Calibration: \n')
        aCalibrateTable = collections.OrderedDict()
        for (vAttStart,vAttEnd,vAttStep) in self._calibrateMap:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)
                
                # read OPM power
                self.Printf('    OPM: ')
                self._osw.Activate([0,0])
                time.sleep(0.5)
                vOPM = self._opm_ref.GetPower()
                self.Printf('%7.3fdBm' % vOPM)

                if vOPM < OPM_MIN_VAL:
                    self.Printf('                 (ignored)')
                else:
                    # read ADC
                    self.Printf('    ADC: ')
                    self._osw.Activate([0,1])
                    vADC = self._getADC(vLane)
                    self.Printf('%.4X' % vADC)

                    # record this point
                    vOPM = int(round(vOPM*100)) & 0xFFFF
                    self.Printf('    (%.4X / %.4X)' % (vADC, vOPM))
                    aCalibrateTable[vADC] = vOPM

                self.Printf('\n')

        # generate LUT contents
        self.Printf('Generate LUT Contents ............. ')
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

        self.Printf('Write LUT Contents ................ ')
        self._eeprom.Write(vLutStart, aLUTBuf)
        self.Printf('Done.\n')

        self.Printf('Reset VOA to Maximum Attenuation .. ')
        self._voa.SetAttenuation(0xFFFF)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def verify(self, vLane, vWavelengthID, vWavelength):
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) ....... ' % vWavelength)
        self._osc.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set VOA Wavelength (%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-REF Wavelength (%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-DUT Wavelength (%dnm) ... ' % vWavelength)
        self._opm_dut.SetWavelength(vWavelength, vLane)
        self.Printf('Done.\n')

        self.Printf('Enable OSC Output ................. ')
        self._osc.SetOutputEnable(True)
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('Start Verifying: \n')
        for (vAttStart,vAttEnd,vAttStep) in self._verifyMap:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)

                # read OPM-REF power
                self._osw.Activate([0,0])
                vOPM_REF = self._opm_ref.GetPower()
                self.Printf('    OPM(REF): %6.2fdBm' % vOPM_REF)

                # read OPM-DUT power
                self._osw.Activate([0,1])
                vOPM_DUT = self._opm_dut.GetPower(vLane)
                self.Printf('    OPM(DUT): %6.2fdBm' % vOPM_DUT)

                # calculate delta value
                vDelta = vOPM_REF - vOPM_DUT
                self.Printf('    Delta: ')
                self.Printf('%6.2fdBm' % vDelta, bHighlight=self._getDeltaColor(vDelta,vOPM_REF))

                self.Printf('\n')

        self.Printf('Reset VOA to Maximum Attenuation .. ')
        self._voa.SetAttenuation(0xFFFF)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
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
        sDescription       = self._productInfo['Description']
        sOscType           = self._productInfo['OscType']
        vMaxLane           = self._productInfo['MaxLane']
        aWavelengthTable   = self._productInfo['WavelengthMap']
        self._calibrateMap = self._productInfo['CalibrateMap']
        self._verifyMap    = self._productInfo['VerifyMap']
        self._verifySpec   = self._productInfo['VerifySpec']

        # start logging
        self.LogStart(fileNameHead='calibrate-')

        # re-connect RDI
        self._rdi.Connect()

        # show information
        self.ShowInfo(bRefresh=True)

        self.Printf(sDescription, bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: ')
        self.ReadLine('')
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

        self.Printf('Init OSC ....... ')
        self._osc = OSC2(self._instrument, sType=sOscType)
        self.Printf('Done. (DeviceName: %s)\n' % self._osc.GetDeviceName())

        self.Printf('Init OSW ....... ')
        self._osw = OSW2(self._instrument, sType='OSW-6101')
        self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        self.Printf('Init VOA ....... ')
        self._voa = VOA()
        self.Printf('Done. (DeviceName: %s)\n' % self._voa.GetDeviceName())

        self.Printf('Init OPM-REF ... ')
        self._opm_ref = OPM(vPowerOffset=vOffset_OpmRef)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_ref.GetDeviceName())

        if not bVerifyOnly:
            self.Printf('\n')
            self.Printf('===============================================================================\n', bHighlight='cyan')
            self.Printf('                             Calibration                                       \n', bHighlight='cyan')
            self.Printf('===============================================================================\n', bHighlight='cyan')

            for (vLane,vWavelengthID,vWavelength,sPromptMsg) in aWavelengthTable:
                if sPromptMsg != '':
                    while self.ReadKey() != -1:
                        pass
                    self.Printf(sPromptMsg + ', Press "ENTER" to Continue: ')
                    self.ReadLine('')
                self.calibrate(vLane, vWavelengthID, vWavelength)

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
            if sPromptMsg != '':
                while self.ReadKey() != -1:
                    pass
                self.Printf(sPromptMsg + ', Press "ENTER" to Continue: ')
                self.ReadLine('')
            self.verify(vLane, vWavelengthID, vWavelength)

        self.Printf(' Upload Calibration Data ...............\n')
        self.upload_caldata()

        # end logging
        self.LogEnd()

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                                 DONE                                          \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')

        return False
