"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2018      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   Auto-Test Script Template.
 * HISTORY:
 *   2018.11.02        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._100g import BER as _BER
from plugin.rssi import RSSI as _RSSI
from plugin.los import LOS as _LOS


class PROJECT_CMD(_RDI_CMD,_BER,_RSSI,_LOS):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=4, vTotalLineLane=4, sName='CFP-HOST')
        _BER.preloop(self,
                     vLineLaneBitmap=0xF, vHostLaneBitmap=0xF,
                     vDutMaxReadyTime=3,  vEdMaxReadyTime=3,
                     vDutER=6.0,          vBathtubCurve=[(-8.4,2.4E-5), (-6.0,1.0E-7), (1.8,1.0E-7), (4.2,2.4E-5)],
                     sName='CFP-HOST')
        _RSSI.preloop(self, sName='CFP-HOST')
        _LOS.preloop(self, sName='CFP-HOST')

    def GetADC(self):
        'Get Raw ADC Value'

        vADC = {}
        self.SwitchPage(0xC0)
        vADC['CaseTEMP'] = ListToUint(self.Read(0x80,2))
        vADC['VCC']      = ListToUint(self.Read(0x82,2))
        vADC['TosaTEMP'] = ListToUint(self.Read(0x84,2))
        vADC['TXBIAS']   = [ListToUint(self.Read(0x86+vLane*2,2)) for vLane in range(self._totalLineLane)]
        vADC['TXPWR']    = [ListToUint(self.Read(0x8E+vLane*2,2)) for vLane in range(self._totalLineLane)]
        vADC['RXPWR']    = [ListToUint(self.Read(0x96+vLane*2,2)) for vLane in range(self._totalLineLane)]
        return vADC

    def WriteRssiCalData(self, aRXPWR_LUT):
        'Write RXPWR Calibration LUT'

        self._i2cm.SetWriteDelay(40)
        for vLane in range(len(aRXPWR_LUT)):
            aLUT = [0x00 for i in range(128)]
            if len(aRXPWR_LUT[vLane]) > len(aLUT):
                raise Exception('LUT Oversize for Lane[%d]!' % vLane)
            for i in range(len(aRXPWR_LUT[vLane])):
                aLUT[i] = aRXPWR_LUT[vLane][i]

            #self.Printf('\n Lane[%d]: %s' % (vLane,ToStr(aLUT,'%.2X')))
            self.SwitchPage(0x95+vLane)
            self.Write(0x80, aLUT)
        self._i2cm.SetWriteDelay(0)
