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
 *   2017.10.24        Panda.Xiong          Create
 *
******************************************************************************
"""

from common.converter import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr=0x70)

    def do_si5338_i(self, args):
        'si5338_i --- SI5338 Init'

        self.Printf(' SI5338 Init ... \n')
        vUdfId    = 0
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_si5338_rate(self, args):
        '''si5338_rate <rate> --- SI5338 Set Rate
         <rate>:
           =0, Output disabled;
           =1, 155.52     MHz (9.95328GHz);
           =2, 161.132813 MHz (10.3125GHz);
           =3, 167.33165  MHz (10.709225GHz);
           =4, 173.37075  MHz (11.095727GHz);
        '''

        # argument check
        try:
            if len(args) == 1:
                vRate = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' SI5338 Set Rate (rate=%d) ... \n' % vRate)
        vUdfId    = 1
        aWriteBuf = [vRate]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_si5326_i(self, args):
        'si5326_i --- SI5326 Init'

        self.Printf(' SI5326 Init ... \n')
        vUdfId    = 2
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_si5040_i(self, args):
        'si5040_i --- SI5040 Init'

        self.Printf(' SI5040 Init ... \n')
        vUdfId    = 3
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_si5340_i(self, args):
        'si5340_i --- SI5340 Init'

        self.Printf(' SI5340 Init ... \n')
        vUdfId    = 4
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL
