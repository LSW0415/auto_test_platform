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

import os
import sys
import time
from common.converter import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD

DUT_SAMPLE_ICC = 694 # mA


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr=0x1E, vWriteDelayMs=40)

    def do_auto_test(self, args):
        'auto_test --- Auto test for 701-001700-02 PCBA'

        self.Printf('Waiting all DUT/SubBoard Absent .... ')
        if self.Read(0x44) != 0x00:
            while self.Read(0x44) != 0x00:
                pass
            time.sleep(2)
        self.Printf('Done.\n')

        self.Printf('Enable all DUT VCC ................. ')
        self.Write(0x40, 0x0F)
        time.sleep(1)
        self.Printf('Done.\n')

        self.Printf('Check EVB Status ................... ')
        vEvbStat = self.Read(0x79)
        if ((vEvbStat>>7)&0x1) != 0x1:
            self.Printf('Not-Ready\n')
            raise Exception('EVB is not Ready!')
        self.Printf('Done.\n')

        for vDutId in range(4):
            self.SwitchPage(0xC0)

            self.Printf('Read DUT[%d] ICC RawADC @Idle ....... ' % vDutId)
            vSum = 0
            for i in range(8):
                time.sleep(0.2)
                aBuf = self.Read(0x8C+vDutId*2, 2)
                vRawADC = (aBuf[0]<<8) | aBuf[1]
                self.Printf('%.4X ' % vRawADC)
                vSum += vRawADC
            vRawADC = vSum/8
            vRawADC_Idle = vRawADC
            self.Printf(' -> AVG[%.4X]\n' % vRawADC_Idle)

            self.Printf('Please connect DUT-Sample @DUT[%d] .. ' % vDutId)
            while (self.Read(0x44) >> vDutId) == 0:
                pass
            self.Printf('Done.\n')

            self.Printf('Wait for DUT[%d] Ready .............. ' % vDutId)
            time.sleep(5)
            self.Printf('Done.\n')

            self.Printf('Read DUT[%d] ICC RawADC @Ready ...... ' % vDutId)
            vSum = 0
            for i in range(8):
                time.sleep(0.2)
                aBuf = self.Read(0x8C+vDutId*2, 2)
                vRawADC = (aBuf[0]<<8) | aBuf[1]
                self.Printf('%.4X ' % vRawADC)
                vSum += vRawADC
            vRawADC = vSum/8
            vRawADC_Ready = vRawADC
            self.Printf(' -> AVG[%.4X]\n' % vRawADC_Ready)

            self.Printf('Calibrate ICC for DUT[%d] ........... ' % vDutId)
            vIccOffset = -vRawADC_Idle
            vIccSlope  = ((DUT_SAMPLE_ICC-vIccOffset)*256*10+5)/vRawADC_Ready/10
            vIccOffset &= 0xFFFFFFFF
            vIccSlope  &= 0xFFFFFFFF
            self.Printf('Slope[%.8X],Offset[%.8X]\n' % (vIccSlope, vIccOffset))

            self.SwitchPage(0x80)

            self.Printf('Save DUT[%d] ICC Calibration Value .. ' % vDutId)
            aBuf = [(vIccSlope>>24)&0xFF,  (vIccSlope>>16)&0xFF,  (vIccSlope>>8)&0xFF,  (vIccSlope>>0)&0xFF]
            self.Write(0xA0+vDutId*8, aBuf)
            aBuf = [(vIccOffset>>24)&0xFF, (vIccOffset>>16)&0xFF, (vIccOffset>>8)&0xFF, (vIccOffset>>0)&0xFF]
            self.Write(0xA4+vDutId*8, aBuf)
            self.Printf('Done.\n')

        self.Printf('Check EVB Status ................... ')
        vEvbStat = self.Read(0x79)
        if ((vEvbStat>>7)&0x1) != 0x1:
            self.Printf('Not-Ready\n')
            raise Exception('EVB is not Ready!')
        self.Printf('Done.\n')

        self.Printf('Disable all DUT VCC ................ ')
        self.Write(0x40, 0x00)
        time.sleep(0.2)
        self.Printf('Done.\n')
