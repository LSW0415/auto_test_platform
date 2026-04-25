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

    def do_monitor(self, args):
        'monitor --- Monitor Run-Time TEC-Oven Status'

        self._rdi.Connect()

        # self.Printf(' EVB_TEMP  EVB_24V            TEC_TEMP (DegC)          \n', bHighlight='cyan')
        # self.Printf('  (DegC)     (V)     SetPoint / Current / RT_L / RT_R  \n', bHighlight='cyan')
        # self.Printf(' --------  -------  ---------------------------------  \n', bHighlight='cyan')

        sReadyColor = ('RED', 'NORMAL')

        self.Printf('\n')
        self.Printf('============================================================\n', bHighlight='cyan')
        self.Printf('=                         GLOBAL                           =\n', bHighlight='cyan')
        self.Printf('============================================================\n', bHighlight='cyan')

        # EVB_STAT
        self.Printf(' EVB_STAT       : ')
        bRDY_EvbGlobal = self.CFG_GET('RT_EVB_STAT_Global_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY_EvbGlobal], bHighlight=('RED','GREEN')[bRDY_EvbGlobal])
        self.Printf('    \n')

        # CoCPU_STAT
        self.Printf(' CoCPU_STAT     : ')
        bRDY_CoCPU = self.CFG_GET('RT_EVB_STAT_CoCPU0_Ready') and self.CFG_GET('RT_EVB_STAT_CoCPU1_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY_CoCPU], bHighlight=('RED','GREEN')[bRDY_CoCPU])
        self.Printf('    \n')

        # TEC_STAT
        self.Printf(' TEC_STAT       : ')
        bRDY_TecGlobal = self.CFG_GET('RT_EVB_STAT_TEC_Ready')
        self.Printf(' %s ' % ('NOT-READY','READY')[bRDY_TecGlobal], bHighlight=('RED','GREEN')[bRDY_TecGlobal])
        self.Printf('    \n')

        # EVB_TEMP
        self.Printf(' EVB_TEMP       : ')
        vDDM_EvbTEMP = ToTemperature(self.CFG_GET('DDM_EVB_TEMP'))
        bRDY_EvbTEMP = self.CFG_GET('RT_EVB_STAT_EVB_TEMP_Ready')
        self.Printf('%6.2f (C)' % vDDM_EvbTEMP, bHighlight=sReadyColor[bRDY_EvbTEMP])
        self.Printf(' \n')

        # EVB_VCC24V
        self.Printf(' EVB_24V0       : ')
        vDDM_EvbVCC24V = ToVCC(self.CFG_GET('DDM_EVB_VCC24V0'), lsb=0.001)
        bRDY_EvbVCC24V = self.CFG_GET('RT_EVB_STAT_EVB_VCC24V0_Ready')
        self.Printf('%6.2f (V)' % vDDM_EvbVCC24V, bHighlight=sReadyColor[bRDY_EvbVCC24V])
        self.Printf(' \n')

        # EVB_VCC12V_TEC
        self.Printf(' EVB_VCC12V_TEC : ')
        vDDM_EvbVCC12V_TEC = ToVCC(self.CFG_GET('DDM_EVB_VCC12V0a'), lsb=0.001)
        vRDY_EvbVCC12V_TEC = self.CFG_GET('RT_EVB_STAT_EVB_VCC12V0a_Ready')
        self.Printf('%6.2f (V)' % vDDM_EvbVCC12V_TEC, bHighlight=sReadyColor[vRDY_EvbVCC12V_TEC])
        self.Printf(' \n')

        # EVB_VCC12V_BACK
        self.Printf(' EVB_VCC12V_BACK: ')
        vDDM_EvbVCC12V_BACK = ToVCC(self.CFG_GET('DDM_EVB_VCC12V0b'), lsb=0.001)
        vRDY_EvbVCC12V_BACK = self.CFG_GET('RT_EVB_STAT_EVB_VCC12V0b_Ready')
        self.Printf('%6.2f (V)' % vDDM_EvbVCC12V_BACK, bHighlight=sReadyColor[vRDY_EvbVCC12V_BACK])
        self.Printf(' \n')

        # EVB_VCC5V0
        self.Printf(' EVB_5V0        : ')
        vDDM_EvbVCC5V0 = ToVCC(self.CFG_GET('DDM_EVB_VCC5V0'), lsb=0.001)
        bRDY_EvbVCC5V0 = self.CFG_GET('RT_EVB_STAT_EVB_VCC5V0_Ready')
        self.Printf('%6.2f (V)' % vDDM_EvbVCC5V0, bHighlight=sReadyColor[bRDY_EvbVCC5V0])
        self.Printf(' \n')

        # EVB_VCC3V3
        self.Printf(' EVB_3V3        : ')
        vDDM_EvbVCC3V3 = ToVCC(self.CFG_GET('DDM_EVB_VCC3V3'))
        bRDY_EvbVCC3V3 = self.CFG_GET('RT_EVB_STAT_EVB_VCC3V3_Ready')
        self.Printf('%6.2f (V)' % vDDM_EvbVCC3V3, bHighlight=sReadyColor[bRDY_EvbVCC3V3])
        self.Printf(' \n')

        self.Printf('\n')
        self.Printf('============================================================\n', bHighlight='cyan')
        self.Printf('=                          TEC                             =\n', bHighlight='cyan')
        self.Printf('============================================================\n', bHighlight='cyan')

        # TEC_TEMP: SetPoint
        vTecTEMP_SetPoint = ToTemperature(self.CFG_GET('RT_TEC_TEMPSET'))
        self.Printf(' TEC_TEMP : SetPoint=%.2f(C)    \n' % vTecTEMP_SetPoint)

        # TEC_TEMP: Current
        vTecTEMP_Min  = -65.0  # DegC
        vTecTEMP_Max  = 105.0  # DegC
        self.Printf(' TEC_TEMP : ')
        vTecTEMP_RT   = ToTemperature(self.CFG_GET('DDM_TEC_TEMP'))
        vTecTEMP_RT_L = ToTemperature(self.CFG_GET('DDM_TEC_TEMP1'))
        vTecTEMP_RT_R = ToTemperature(self.CFG_GET('DDM_TEC_TEMP0'))
        self.Printf('RT=')
        self.Printf('%.2f(C)' % vTecTEMP_RT,   bHighlight=sReadyColor[(vTecTEMP_RT>=vTecTEMP_Min)   and (vTecTEMP_RT<=vTecTEMP_Max)])
        self.Printf('   L=')
        self.Printf('%.2f(C)' % vTecTEMP_RT_L, bHighlight=sReadyColor[(vTecTEMP_RT_L>=vTecTEMP_Min) and (vTecTEMP_RT_L<=vTecTEMP_Max)])
        self.Printf('   R=')
        self.Printf('%.2f(C)' % vTecTEMP_RT_R, bHighlight=sReadyColor[(vTecTEMP_RT_R>=vTecTEMP_Min) and (vTecTEMP_RT_R<=vTecTEMP_Max)])
        self.Printf('       \n')

        # TEC Global State
        sTecEnable   = ('关闭','启动')
        vTecEnable_RightUp   = self.CFG_GET('RT_TEC_CTRL_EN_CH0')
        vTecEnable_RightDown = self.CFG_GET('RT_TEC_CTRL_EN_CH1')
        vTecEnable_LeftUp    = self.CFG_GET('RT_TEC_CTRL_EN_CH2')
        vTecEnable_LeftDown  = self.CFG_GET('RT_TEC_CTRL_EN_CH3')
        self.Printf('\n')
        self.Printf(' 左上: %s     ' % sTecEnable[vTecEnable_LeftUp])
        self.Printf(' 右上: %s   \n' % sTecEnable[vTecEnable_RightUp])
        self.Printf(' 左下: %s     ' % sTecEnable[vTecEnable_LeftDown])
        self.Printf(' 右下: %s   \n' % sTecEnable[vTecEnable_RightDown])

        # TEC State
        self.Printf('\n')
        sTecDir      = ('关闭','制冷','加热')
        sTecState    = ('连续加热','间歇加热','间歇制冷','连续制冷')
        vTecDir      = self.CFG_GET('RT_TEC_DIR')
        vTecState    = self.CFG_GET('RT_TEC_STAT')
        self.Printf(' TEC状态 : %s - %s \n' % (sTecDir[vTecDir], sTecState[vTecState]))

        # TEC Chip Status
        #  TEC连接图:
        #   B21: 左上1      T11: 右上1
        #   B22: 左上2      T12: 右上2
        #   B11: 左下1      T21: 右下1
        #   B12: 左下2      T22: 右下2
        vTecVCC_LeftUp1     = ToVCC (self.CFG_GET('DDM_TEC_VCC_B21'), lsb=0.001)
        vTecVCC_LeftUp2     = ToVCC (self.CFG_GET('DDM_TEC_VCC_B22'), lsb=0.001)
        vTecVCC_LeftDown1   = ToVCC (self.CFG_GET('DDM_TEC_VCC_B11'), lsb=0.001)
        vTecVCC_LeftDown2   = ToVCC (self.CFG_GET('DDM_TEC_VCC_B12'), lsb=0.001)
        vTecVCC_RightUp1    = ToVCC (self.CFG_GET('DDM_TEC_VCC_T11'), lsb=0.001)
        vTecVCC_RightUp2    = ToVCC (self.CFG_GET('DDM_TEC_VCC_T12'), lsb=0.001)
        vTecVCC_RightDown1  = ToVCC (self.CFG_GET('DDM_TEC_VCC_T21'), lsb=0.001)
        vTecVCC_RightDown2  = ToVCC (self.CFG_GET('DDM_TEC_VCC_T22'), lsb=0.001)
        vTecICC_LeftUp1     = ToBias(self.CFG_GET('DDM_TEC_ICC_B21'), lsb=0.001)
        vTecICC_LeftUp2     = ToBias(self.CFG_GET('DDM_TEC_ICC_B22'), lsb=0.001)
        vTecICC_LeftDown1   = ToBias(self.CFG_GET('DDM_TEC_ICC_B11'), lsb=0.001)
        vTecICC_LeftDown2   = ToBias(self.CFG_GET('DDM_TEC_ICC_B12'), lsb=0.001)
        vTecICC_RightUp1    = ToBias(self.CFG_GET('DDM_TEC_ICC_T11'), lsb=0.001)
        vTecICC_RightUp2    = ToBias(self.CFG_GET('DDM_TEC_ICC_T12'), lsb=0.001)
        vTecICC_RightDown1  = ToBias(self.CFG_GET('DDM_TEC_ICC_T21'), lsb=0.001)
        vTecICC_RightDown2  = ToBias(self.CFG_GET('DDM_TEC_ICC_T22'), lsb=0.001)
        vTecWatt_LeftUp1    = vTecVCC_LeftUp1    * vTecICC_LeftUp1
        vTecWatt_LeftUp2    = vTecVCC_LeftUp2    * vTecICC_LeftUp2
        vTecWatt_LeftDown1  = vTecVCC_LeftDown1  * vTecICC_LeftDown1
        vTecWatt_LeftDown2  = vTecVCC_LeftDown2  * vTecICC_LeftDown2
        vTecWatt_RightUp1   = vTecVCC_RightUp1   * vTecICC_RightUp1
        vTecWatt_RightUp2   = vTecVCC_RightUp2   * vTecICC_RightUp2
        vTecWatt_RightDown1 = vTecVCC_RightDown1 * vTecICC_RightDown1
        vTecWatt_RightDown2 = vTecVCC_RightDown2 * vTecICC_RightDown2
        vTecWatt_Total      = (vTecWatt_LeftUp1  + vTecWatt_LeftUp2  + vTecWatt_LeftDown1 + vTecWatt_LeftDown2 +
                               vTecWatt_RightUp1 + vTecWatt_RightUp2 + vTecWatt_RightDown1 + vTecWatt_RightDown2)
        self.Printf('\n')
        self.Printf(' 左上(里): %5.2f(V) * %5.3f(A) = %5.1f(W)     ' % (vTecVCC_LeftUp1,    vTecICC_LeftUp1,    vTecWatt_LeftUp1))
        self.Printf(' 右上(里): %5.2f(V) * %5.3f(A) = %5.1f(W)   \n' % (vTecVCC_RightUp1,   vTecICC_RightUp1,   vTecWatt_RightUp1))
        self.Printf('     (外): %5.2f(V) * %5.3f(A) = %5.1f(W)     ' % (vTecVCC_LeftUp2,    vTecICC_LeftUp2,    vTecWatt_LeftUp2))
        self.Printf('     (外): %5.2f(V) * %5.3f(A) = %5.1f(W)   \n' % (vTecVCC_RightUp2,   vTecICC_RightUp2,   vTecWatt_RightUp2))
        self.Printf(' 左下(里): %5.2f(V) * %5.3f(A) = %5.1f(W)     ' % (vTecVCC_LeftDown1,  vTecICC_LeftDown1,  vTecWatt_LeftDown1))
        self.Printf(' 右下(里): %5.2f(V) * %5.3f(A) = %5.1f(W)   \n' % (vTecVCC_RightDown1, vTecICC_RightDown1, vTecWatt_RightDown1))
        self.Printf('     (外): %5.2f(V) * %5.3f(A) = %5.1f(W)     ' % (vTecVCC_LeftDown2,  vTecICC_LeftDown2,  vTecWatt_LeftDown2))
        self.Printf('     (外): %5.2f(V) * %5.3f(A) = %5.1f(W)   \n' % (vTecVCC_RightDown2, vTecICC_RightDown2, vTecWatt_RightDown2))

        self.Printf('\n')
        self.Printf('总功耗: %5.1f (W)  \n' % vTecWatt_Total)

        self.Printf('\n')

    def serialRead(self, vReadLen):
        aRXD = []
        while len(aRXD) < vReadLen:
            aRead = self._serial.read(1)
            if len(aRead) == 1:
                aRXD.append(aRead[0])

        return aRXD

    def do_lcd_test(self, args):
        'lcd_test <port> --- Do USART-LCD Test'

        # argument check
        try:
            if len(args) == 1:
                vComPort = args[0]
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self._serial = serial.Serial(vComPort, 115200, timeout=0.2)

        try:
            if self._serial.isOpen():
                self._serial.close()
            self._serial.open()
        except serial.SerialException:
            self._printf(' Open UART %s ... FAIL\n' % self._port)
            return False

        while True:
            self.printf('\nWait for SetTEMP Command ...')
            cmd = self.serialRead(7)
            self.printf('\nCMD  : %s' % ToStr(cmd,'%.2X'))
            if cmd == [0x65,0x02,0x01,0x00,0xFF,0xFF,0xFF]:
                self.printf('\nGet SetTEMP ...')
                self._serial.write(ToList('get gSetTemp\xFF\xFF\xFF'))
                reply = self.serialRead(8)
                self.printf('\nREPLY: %s' % ToStr(reply,'%.2X'))

        return False
