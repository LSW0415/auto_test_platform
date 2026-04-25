"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2017      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import serial
from common.converter import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='TEC-OVEN')

    def do_m(self, args):
        'm --- Monitor Run-Time TEC-Oven Status'

        self._rdi.Connect()

        aStatColor = ('RED', 'GREEN')
        aDdmColor  = ('RED', 'NORMAL')

        self.Printf('\n')
        self.Printf('============================================================\n', bHighlight='cyan')
        self.Printf('=                         GLOBAL                           =\n', bHighlight='cyan')
        self.Printf('============================================================\n', bHighlight='cyan')

        # State Machine
        self.Printf(' State Machine: %s' % self.GetStateMachine())
        self.Printf('      \n')

        # EVB_STAT
        self.Printf(' EVB_STAT     : ')
        bRDY = self.CFG_GET('RT_EVB_STAT_Global_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY], bHighlight=aStatColor[bRDY])
        self.Printf('      \n')

        # EVB_TEMP
        self.Printf(' EVB_TEMP     : ')
        vDDM = ToTemperature(self.CFG_GET('DDM_EVB_TEMP'))
        bRDY = self.CFG_GET('RT_EVB_STAT_EVB_TEMP_Ready')
        self.Printf('%7.3f(C)' % vDDM, bHighlight=aDdmColor[bRDY])
        self.Printf('      \n')

        # EVB_VCC12V0
        self.Printf(' EVB_VCC12V0  : ')
        vDDM = ToVCC(self.CFG_GET('DDM_EVB_VCC12V0'), lsb=0.001)
        bRDY = self.CFG_GET('RT_EVB_STAT_EVB_VCC12V0_Ready')
        self.Printf('%7.3f(V)' % vDDM, bHighlight=aDdmColor[bRDY])
        self.Printf('      \n')

        # EVB_VCC5V0
        self.Printf(' EVB_VCC5V0   : ')
        vDDM = ToVCC(self.CFG_GET('DDM_EVB_VCC5V0'), lsb=0.001)
        bRDY = self.CFG_GET('RT_EVB_STAT_EVB_VCC5V0_Ready')
        self.Printf('%7.3f(V)' % vDDM, bHighlight=aDdmColor[bRDY])
        self.Printf('      \n')

        # EVB_VCC3V3
        self.Printf(' EVB_VCC3V3   : ')
        vDDM = ToVCC(self.CFG_GET('DDM_EVB_VCC3V3'), lsb=0.001)
        bRDY = self.CFG_GET('RT_EVB_STAT_EVB_VCC3V3_Ready')
        self.Printf('%7.3f(V)' % vDDM, bHighlight=aDdmColor[bRDY])
        self.Printf('      \n')

        # CoCPU
        self.Printf(' CoCPU        : ')
        bRDY = self.CFG_GET('RT_EVB_STAT_CoCPU_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY], bHighlight=aStatColor[bRDY])
        self.Printf('      \n')

        # INA219
        self.Printf(' INA219       : ')
        bRDY = self.CFG_GET('RT_EVB_STAT_INA219_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY], bHighlight=aStatColor[bRDY])
        self.Printf('      \n')

        # TEC_TEMP
        self.Printf(' TEC_TEMP     : ')
        vDDM = ToTemperature(self.CFG_GET('DDM_TEC_TEMP'))
        bRDY = self.CFG_GET('RT_EVB_STAT_TEC_TEMP_Ready')
        self.Printf('%7.3f(C)' % vDDM, bHighlight=aDdmColor[bRDY])
        self.Printf('      \n')

        self.Printf('\n')
        self.Printf('============================================================\n', bHighlight='cyan')
        self.Printf('=                          TEC                             =\n', bHighlight='cyan')
        self.Printf('============================================================\n', bHighlight='cyan')

        # TEC Global State
        sTecEnable = ('关闭','启动')
        vTecEnable = (self.CFG_GET('RT_CTRL_TecEN') != 0x00)
        self.Printf('\n')
        self.Printf(' TEC全局状态     : ')
        self.Printf('%s' % sTecEnable[vTecEnable], bHighlight=aStatColor[vTecEnable])
        self.Printf('      \n')

        # TEC_TEMP: SetPoint
        vTecTEMP_SetPoint = ToTemperature(self.CFG_GET('RT_CTRL_TecTEMP'))
        self.Printf(' TEC_TEMP (SetP) : %7.3f(C)    \n' % vTecTEMP_SetPoint)

        # TEC_TEMP: Run-Time
        vTecTEMP_Min  = -45.0  # DegC
        vTecTEMP_Max  = 105.0  # DegC
        aTempDict = { 'AVG' : 'DDM_TEC_TEMP',
                      'TL'  : 'DDM_TEC_TEMP_TL',
                      'TR'  : 'DDM_TEC_TEMP_TR',
                      'BL'  : 'DDM_TEC_TEMP_BL',
                      'BR'  : 'DDM_TEC_TEMP_BR', }
        for sName in aTempDict:
            self.Printf(' TEC_TEMP (%-3s)  : ' % sName)
            vTecTEMP = ToTemperature(self.CFG_GET(aTempDict[sName]))
            self.Printf('%7.3f(C)' % vTecTEMP,   bHighlight=aDdmColor[(vTecTEMP>=vTecTEMP_Min) and (vTecTEMP<=vTecTEMP_Max)])
            self.Printf('      \n')

        # TEC State
        self.Printf('\n')
        sTecDir      = ('关闭','制冷','加热')
        sTecState    = ('关闭','连续制冷','间歇制冷','连续加热','间歇加热','关闭中')
        vTecDir      = self.CFG_GET('RT_TEC_DIR')
        vTecState    = self.CFG_GET('RT_TEC_STAT')
        self.Printf(' TEC状态 : %s - %-4s \n' % (sTecDir[vTecDir], sTecState[vTecState]))

        # TEC Chip Status
        aTecDict = { '左上(TL)' : ('DDM_TEC_VCC_TL', 'DDM_TEC_ICC_TL', 'RT_EVB_STAT_TEC_TL_Ready'),
                     '右上(TR)' : ('DDM_TEC_VCC_TR', 'DDM_TEC_ICC_TR', 'RT_EVB_STAT_TEC_TR_Ready'),
                     '左下(BL)' : ('DDM_TEC_VCC_BL', 'DDM_TEC_ICC_BL', 'RT_EVB_STAT_TEC_BL_Ready'),
                     '右下(BR)' : ('DDM_TEC_VCC_BR', 'DDM_TEC_ICC_BR', 'RT_EVB_STAT_TEC_BR_Ready'), }
        self.Printf('\n')
        vTecWatt_Sum = 0.0
        for sName in aTecDict:
            (sVCC,sICC,sRDY) = aTecDict[sName]
            self.Printf(' %s : ' % sName)
            vTecVCC  = ToVCC (self.CFG_GET(sVCC), lsb=0.001)
            vTecICC  = ToBias(self.CFG_GET(sICC), lsb=0.001)
            bTecRDY  = self.CFG_GET(sRDY)
            vTecWatt = vTecVCC * vTecICC
            vTecWatt_Sum += vTecWatt
            self.Printf('%6.3f(V) * %5.3f(A) = %6.2f(W)' % (vTecVCC,vTecICC,vTecWatt), bHighlight=aDdmColor[bTecRDY])
            self.Printf('      \n')
        self.Printf(' 总功耗   : %6.2f (W)  \n' % vTecWatt_Sum)

        # Fan Status
        aFanDict = { '左上(TL)' : ('DDM_FAN_RATE_TL', 'RT_EVB_STAT_FAN_TL_Ready'),
                     '右上(TR)' : ('DDM_FAN_RATE_TR', 'RT_EVB_STAT_FAN_TR_Ready'),
                     '左下(BL)' : ('DDM_FAN_RATE_BL', 'RT_EVB_STAT_FAN_BL_Ready'),
                     '右下(BR)' : ('DDM_FAN_RATE_BR', 'RT_EVB_STAT_FAN_BR_Ready'), }
        self.Printf('\n')
        for sName in aFanDict:
            (sRate,sRDY) = aFanDict[sName]
            self.Printf(' %s : ' % sName)
            vFanRate = self.CFG_GET(sRate)
            bFanRDY  = self.CFG_GET(sRDY)
            self.Printf('%5d(rpm)' % vFanRate, bHighlight=aDdmColor[bFanRDY])
            self.Printf('      \n')

        self.Printf('\n')
