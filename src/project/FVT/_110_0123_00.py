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
from dut.cfp import PROJECT_CMD as _RDI_CMD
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
                     sInterface='CFP2',   sName='400G-BERT')
        _RSSI.preloop(self, sName='400G-BERT')
        _LOS.preloop(self, sName='400G-BERT')

        # init for DUT-EVB
        self._evb_dut = _DUT_EVB(self._mdiom, vAddr=0xFFFF)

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
