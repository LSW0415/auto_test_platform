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
        _RDI_CMD.preloop(self, sName='CFP-HOST')

    def do_pla_w(self, args):
        '''pla_w <bit> <val> --- PLA Write Bit
        <bit>:
          =2,  RXLOS Output Enable; (active high)
          =3,  SW_TXDIS Output;     (active high)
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
