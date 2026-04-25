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

import time
from common.converter import *
from dut.cfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._400g import BER as _BER


class PROJECT_CMD(_RDI_CMD,_BER):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=4, sName='400G-BERT')
        _BER.preloop(self,
                     vLineLaneBitmap=0x0F, vHostLaneBitmap=0x66,
                     vDutMaxReadyTime=3,   vEdMaxReadyTime=3,
                     sInterface='CFP2',    sName='400G-BERT')

    def do_casetemp_test(self, args):
        'casetemp_test --- test CaseTEMP'

        self.SwitchPage(0xC0)
        vADC_AVG = self.Read(0x9F80)
        vDDM_AVG = self.Read(0xA02F)
        while True:
            vADC = self.Read(0x9F80)
            vDDM = self.Read(0xA02F)
            vDDM_Temp = ToTemperature(vDDM)
            self.Printf(' ADC_RT=%.4X  ADC_AVG=%.4X     DDM_RT=%.4X(%6.2fC)  DDM_AVG=%.4X(%6.2fC)\n' %
                  (vADC, vADC_AVG, vDDM, ToTemperature(vDDM), vDDM_AVG, ToTemperature(vDDM_AVG)))
            if abs(vADC - vADC_AVG) >= 0x100:
                raise Exception('Invalid ADC Detected!')
            if abs(vDDM - vDDM_AVG) >= 0x300:
                raise Exception('Invalid DDM Detected!')

            vADC_AVG = (vADC_AVG+vADC)/2
            vDDM_AVG = (vDDM_AVG+vDDM)/2

            time.sleep(0.1)
