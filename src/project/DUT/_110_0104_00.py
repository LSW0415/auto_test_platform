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
 *   2017.12.15         Jack.Yao          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from dut.sfp import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self)

    def do_test_tec(self, args):
        'test_tec --- test tec'

        self.SwitchPage(0xC0)

        self.Printf(' TxBias   TecSetDAC  Delta  calculateDAC \n')
        while True:
            # read tx bias
            vTmp    = self.Read(0x84, 2)
            vTxBias = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            # read TEC DAC vaule
            vTmp    = self.Read(0x99, 2)
            vTecDAC = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            # read delta
            vTmp    = self.Read(0x9B, 2)
            vDelta  = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            #read  Raw DAC
            vTmp    = self.Read(0x9D, 2)
            vRawDAC = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            #vDacVal = self._rdi_VDAC.Read(0)
            self.Printf(' %04X   %04X  %04X  %04X \n' % (vTxBias, vTecDAC, vDelta, vRawDAC))

        return False
