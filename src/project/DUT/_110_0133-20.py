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

from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self)

    def do_pla_w(self, args):
        '''pla_w <bit> <val> --- PLA Write Bit
        <bit>:
          =2,  RXLOS Output Enable; (active high)
        '''

        # argument check
        try:
            if len(args) == 2:
                vBit  = ToInt(args[0])
                vData = ToInt(args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PLA Write PLA_IN.%X=%d \n' % (vBit, vData))
        vUdfId    = 0
        aWriteBuf = [vBit, vData]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL
