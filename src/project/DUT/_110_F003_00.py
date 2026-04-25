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
from dut.cfp import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=10, vTotalLineLane=4, vDutAddr=0x1F1F)

    def do_si5326_i(self, args):
        'si5326_i --- SI5326 Init'

        self.Printf(' SI5326 Init ... \n')
        vUdfId    = 1
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_in112510_i(self, args):
        '''in112510_i <mode> <refclk> --- IN112510 Init
         <mode>:
           =0, 100GBASE_LR4,  w/o FEC;
           =1, 100GBASE_LR4,  w/  FEC;
           =2, 100GBASE_SR10, w/o FEC;
           =3, 10x10GBASE_R,  w/o FEC;
           =4, OTL4.4,   w/o FEC;
           =5, OTL4.10,  w/o FEC;
           =6, 2xOTL3.4, w/o FEC;
           =7, 10xOTU2,  w/o FEC;
         <refclk>:
           =0, 644.53125MHz   / 698.8123348MHz;
           =1, 322.265625MHz  / 349.4061674MHz;
           =2, 161.1328125MHz / 174.7030837MHz;
           =4, 625MHz;
           =5, 312.5MHz;
           =6, 156.25MHz;
        '''

        # argument check
        try:
            if len(args) == 2:
                vMode   = ToInt(args[0])
                vRefclk = ToInt(args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' IN112510 Init (mode=%d, refclk=%d) ... \n' % (vMode, vRefclk))
        vUdfId    = 2
        aWriteBuf = [vMode, vRefclk]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_si5338_i(self, args):
        'si5338_i --- SI5338 Init'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' SI5338 Init ... \n')
        vUdfId    = 3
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
           =1, 161.132813 MHz (40G/100GE/KR4);
           =2, 174.703084 MHz (OTU4);
           =5, 166.015625 MHz (KP4);
           =6, 185.850274 MHz (12G Video);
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
        vUdfId    = 4
        aWriteBuf = [vRate]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL
