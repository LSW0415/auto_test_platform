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
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD

from instrument.sourcemeter import *


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr=0xA2, vWriteDelayMs=40, sName='USB-BRIDGE')

    def getADC(self, lane):
        self.SwitchPage(0xC0)

        aAdcBuf = [0xFFFF for i in range(8)]
        for i in range(10000//200):
            time.sleep(0.2)
            vADC = ListToUint(self.Read(0x88+lane*2,2))

            for j in range(len(aAdcBuf)-1):
                aAdcBuf[j] = aAdcBuf[j+1]
            aAdcBuf[len(aAdcBuf)-1] = vADC

            if max(aAdcBuf) - min(aAdcBuf) <= 0x3:
                # ADC stable
                vADC = (max(aAdcBuf)+min(aAdcBuf))/2
                return vADC

        vAdcSum = 0.0
        for i in range(16):
            time.sleep(0.2)
            vAdcSum += ListToUint(self.Read(0x88+lane*2,2))
        return vAdcSum / 8.0

    def do_calibrate(self, args):
        'calibrate --- Auto-Calibrate'

        self.LogStart()
        self._rdi.Connect()

        self.Printf('SourceMeter Init ... ')
        self._sourceMeter = SourceMeter(self._instrument)
        self.Printf('Done.\n')

        for lane in range(4):
            self.Printf('------------------- RSSI[%d] -----------------------\n' % lane)

            # disable VCC_TIA
            self.WriteBit(0x42,0,0)
            time.sleep(0.5)

            self.Printf(' Connect SourceMeter Input/Output to EVB-RSSI%d,\n' % lane)
            self.Printf('  and Make Sure SourceMeter is in "Isrc" Mode,\n')
            self.Printf('  then, press "ENTER" to continue ...\n')
            self.ReadLine('')

            # enable VCC_TIA
            self.WriteBit(0x42,0,1)
            time.sleep(0.5)

            self.Printf('Start Calibration:\n')

            # point 0: (10uA, ADC)
            Isource0 = 10  # uA
            self.Printf('  -> Isource: %3d (uA) ' % Isource0)
            self._sourceMeter.SetIsource(Isource0)
            self._sourceMeter.SetOutputEnable(True)
            vADC0 = self.getADC(lane)
            self.Printf('  ADC: %.2f \n' % vADC0)

            # point 1: (100uA, ADC)
            Isource1 = 100  # uA
            self.Printf('  -> Isource: %3d (uA) ' % Isource1)
            self._sourceMeter.SetIsource(Isource1)
            vADC1 = self.getADC(lane)
            self.Printf('  ADC: %.2f \n' % vADC1)

            vSlope     = (Isource1-Isource0)*10.0 / (vADC1-vADC0)
            vOffset    = Isource0*10.0 - vADC0*vSlope
            vSlopeDUT  = int(round(vSlope*256))
            vOffsetDUT = int(round(vOffset*1))
            self.Printf(' Slope : %7.3f  (%.8X) \n' % (vSlope,vSlopeDUT))
            self.Printf(' Offset: %7.3f  (%.8X) \n' % (vOffset,vOffsetDUT))
            self.SwitchPage(0x80)
            self.Write(0xA0+lane*8+0, [(vSlopeDUT>>24)&0xFF,
                                       (vSlopeDUT>>16)&0xFF,
                                       (vSlopeDUT>>8)&0xFF,
                                       (vSlopeDUT>>0)&0xFF])
            self.Write(0xA0+lane*8+4, [(vOffsetDUT>>24)&0xFF,
                                       (vOffsetDUT>>16)&0xFF,
                                       (vOffsetDUT>>8)&0xFF,
                                       (vOffsetDUT>>0)&0xFF])
            time.sleep(1)

            self.Printf('Start Measure:\n')
            for Isource in range(0,106,1):
                self.Printf('  -> Isource: %3d (uA) ' % Isource)
                self._sourceMeter.SetIsource(Isource)
                time.sleep(0.2)
                vRSSI = ListToUint(self.Read(0x68+lane*2,2)) / 10.0
                self.Printf('  RSSI: %5.1f (uA) ' % vRSSI)
                vDelta = vRSSI - Isource
                self.Printf('  Delta: %5.1f (uA) \n' % vDelta)

            self._sourceMeter.SetIsource(0)
            self._sourceMeter.SetOutputEnable(False)

        self.Printf('-------------------------------------------------------\n')
        self.Printf('-                    DONE                             -\n')
        self.Printf('-------------------------------------------------------\n')
