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
import random
from common.converter import *
from dut.qdd import PROJECT_CMD as _RDI_CMD
from evb._110_F012_00 import EVB as _DUT_EVB
from plugin.ber._400g import BER as _BER
from plugin.rssi import RSSI as _RSSI
from plugin.los import LOS as _LOS


class PROJECT_CMD(_RDI_CMD,_BER,_RSSI,_LOS):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=4, sName='400G-BERT')
        _BER.preloop(self,
                     vLineLaneBitmap=0xF, vHostLaneBitmap=0xFF,
                     vDutMaxReadyTime=30, vEdMaxReadyTime=30,
                     vDutER=6.0,          vBathtubCurve=[(-8.4,2.4E-5), (-6.0,1.0E-7), (1.8,1.0E-7), (4.2,2.4E-5)],
                     sInterface='QDD',    sName='400G-BERT')
        _RSSI.preloop(self, sName='400G-BERT')
        _LOS.preloop(self,  sName='400G-BERT')

        # init for DUT-EVB
        self._evb_dut = _DUT_EVB(self._i2cm, vAddr=0xFFFFFFFF)

    def do_TDP(self, args):
        'TDP --- Scan TDP (Power Consumption)'

        # Power-Cycle DUT, and Put-DUT into LowPower-State
        self.Printf(' LowPower-State : \n')
        self._evb_dut.WriteBit(0x42, 0, 0)
        self._evb_dut.WriteBit(0x42, 1, 1)
        self._evb_dut.WriteBit(0x42, 2, 1)
        self._evb_dut.WriteBit(0x42, 3, 0)
        time.sleep(1)
        self._evb_dut.WriteBit(0x42, 0, 1)
        time.sleep(1)
        for vTime in range(0,2000,100):
            if self.GetStateMachine() == 'LowPower':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not LowPower-State!')
        vDDM_DUT_VCC3V3 = ToVCC(ListToUint(self._evb_dut.Read(0x66,2)))
        vDDM_DUT_ICC3V3 = ToBias(ListToUint(self._evb_dut.Read(0x68,2)), lsb=1.0)
        self.Printf('  -> VCC : %5.3f (V)\n' % vDDM_DUT_VCC3V3)
        self.Printf('  -> ICC : %5.3f (A)\n' % (vDDM_DUT_ICC3V3/1000.0))
        self.Printf('  -> TDP : %5.3f (W)\n' % (vDDM_DUT_VCC3V3*vDDM_DUT_ICC3V3/1000.0))

        # Put-DUT into Ready-State
        self.Printf(' Ready-State    : \n')
        self._evb_dut.WriteBit(0x42, 2, 0)
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        vDDM_DUT_VCC3V3 = ToVCC(ListToUint(self._evb_dut.Read(0x66,2)))
        vDDM_DUT_ICC3V3 = ToBias(ListToUint(self._evb_dut.Read(0x68,2)), lsb=1.0)
        self.Printf('  -> VCC : %5.3f (V)\n' % vDDM_DUT_VCC3V3)
        self.Printf('  -> ICC : %5.3f (A)\n' % (vDDM_DUT_ICC3V3/1000.0))
        self.Printf('  -> TDP : %5.3f (W)\n' % (vDDM_DUT_VCC3V3*vDDM_DUT_ICC3V3/1000.0))

    def GetADC(self):
        'Get Raw ADC Value'

        vADC = {}
        self.SwitchPage(0xF0)
        vADC['CaseTEMP'] = ListToUint(self.Read(0x80,2))
        vADC['VCC']      = ListToUint(self.Read(0x82,2))
        vADC['TosaTEMP'] = ListToUint(self.Read(0x86,2))
        vADC['TXBIAS']   = [ListToUint(self.Read(0x88+vLane*2,2)) for vLane in range(self._totalLineLane)]
        vADC['TXPWR']    = [ListToUint(self.Read(0x90+vLane*2,2)) for vLane in range(self._totalLineLane)]
        vADC['RXPWR']    = [ListToUint(self.Read(0x98+vLane*2,2)) for vLane in range(self._totalLineLane)]
        return vADC

    def WriteRssiCalData(self, aRXPWR_LUT):
        'Write RXPWR Calibration LUT'

        for vLane in range(len(aRXPWR_LUT)):
            aLUT = [0x00 for i in range(128)]
            if len(aRXPWR_LUT[vLane]) > len(aLUT):
                raise Exception('LUT Oversize for Lane[%d]!' % vLane)
            for i in range(len(aRXPWR_LUT[vLane])):
                aLUT[i] = aRXPWR_LUT[vLane][i]

            # self.Printf('\n Lane[%d]: %s' % (vLane,ToStr(aLUT,'%.4X')))
            self.SwitchPage(0xD5+vLane)
            self.Write(0x80, aLUT)

    def do_LOPWR_Robust(self, args):
        'LOPWR_Robust --- Do Low-Power Robustness Test'

        vCircle = 0
        while True:
            vCircle += 1
            self.Printf('Circle[%d]:\n' % vCircle)

            self.Printf('  State Transition: LowPower -> Ready        ')
            self.write(0xFFFFFFFF, 0x42, 0x73)
            vStartTime = time.time()
            while self.GetStateMachine() != 'Ready':
                pass
            vDeltaTime = time.time() - vStartTime
            self.Printf('(Elasped Time: %7.3f Second)\n' % float(vDeltaTime))
            time.sleep(random.random())

            self.Printf('  State Transition: Ready -> LowPower        ')
            self.write(0xFFFFFFFF, 0x42, 0x77)
            vStartTime = time.time()
            while self.GetStateMachine() != 'LowPower':
                pass
            vDeltaTime = time.time() - vStartTime
            self.Printf('(Elasped Time: %7.3f Second)\n' % float(vDeltaTime))
            time.sleep(random.random())

    def do_PowerOn_Test(self, args):
        'PowerOn_Test --- Do Power-On Test'

        self._vt.SaveCursorPosition()
        for vCycle in range(10000):
            self._vt.RestoreCursorPosition()

            self.printf('\n Cycle %d: ' % vCycle)

            self.Printf('\n  -> Power-Off DUT ............ ')
            self.writeBit(0xFFFFFFFF, 0x42, 0, 0)
            while self.Probe():
                time.sleep(0.1)
            time.sleep(0.5)
            self.Printf('Done.')

            self.Printf('\n  -> Power-On  DUT ............ ')
            self.writeBit(0xFFFFFFFF, 0x42, 0, 1)
            while not self.Probe():
                time.sleep(0.1)
            time.sleep(0.2)
            self.Printf('Done.')

            self.Printf('\n  -> Wait for DUT Ready ....... ')
            while not self.Probe():
                pass
            for vElaspedTime in range(0,15000,100):
                vStateMachine = self.GetStateMachine()
                if vStateMachine == 'Fault':
                    self.Printf('Fail.')
                    raise Exception('DUT is Fault-State!')
                elif vStateMachine == 'Ready':
                    self.Printf('Done.')
                    break
                time.sleep(0.1)
            else:
                raise Exception('Wait for DUT Ready ....... Timeout!')

            vDelayMs = random.randrange(0,9999)
            self.Printf('\n  -> Random Delay (%4dms) .... ' % vDelayMs)
            time.sleep(vDelayMs/1000.0)
            self.Printf('Done.')
