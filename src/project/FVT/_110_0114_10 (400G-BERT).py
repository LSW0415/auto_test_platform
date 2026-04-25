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
 *   2018.03.21         Panda.Xiong         Create
 *
******************************************************************************
"""

import time
from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._400g import BER as _BER
from plugin.rssi import RSSI as _RSSI
from plugin.los import LOS as _LOS


class PROJECT_CMD(_RDI_CMD,_BER,_RSSI,_LOS):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=1, sName='400G-BERT')
        _BER.preloop(self,
                     vLineLaneBitmap=0x01, vHostLaneBitmap=0x06,
                     vDutMaxReadyTime=15,  vEdMaxReadyTime=15,
                     vDutER=6.0,           vBathtubCurve=[(-8.4,2.4E-5), (-6.0,1.0E-7), (1.8,1.0E-7), (4.2,2.4E-5)],
                     sInterface='QDD',     sName='400G-BERT')
        _RSSI.preloop(self, sName='400G-BERT')
        _LOS.preloop(self, sName='400G-BERT')

    def do_casetemp_test(self, args):
        'casetemp_test --- test CaseTEMP'

        self.SwitchPage(0xC0)
        vADC_AVG = ListToUint(self.Read(0x80,2))
        vDDM_AVG = ListToUint(self.Read(0x16,2))
        while True:
            vADC = ListToUint(self.Read(0x80,2))
            vDDM = ListToUint(self.Read(0x16,2))
            vDDM_Temp = ToTemperature(vDDM)
            self.Printf(' ADC_RT=%.4X  ADC_AVG=%.4X     DDM_RT=%.4X(%6.2fC)  DDM_AVG=%.4X(%6.2fC)\n' %
                  (vADC, vADC_AVG, vDDM, ToTemperature(vDDM), vDDM_AVG, ToTemperature(vDDM_AVG)))
            if abs(vADC - vADC_AVG) >= 0x50:
                raise Exception('Invalid ADC Detected!')
            if abs(vDDM - vDDM_AVG) >= 0x200:
                raise Exception('Invalid DDM Detected!')

            vADC_AVG = (vADC_AVG+vADC)/2
            vDDM_AVG = (vDDM_AVG+vDDM)/2

            time.sleep(0.1)
