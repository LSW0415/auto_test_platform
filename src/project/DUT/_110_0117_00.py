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
 *   2018.01.19        Jack.Yao          Create
 *
******************************************************************************
"""

import sys
from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD

DUT_ADDR       = 0xA0
WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 8   # bytes


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self)

    def do_i2cm_read(self, args):
        'i2cm_read <addr> <off> {<len>} --- I2CM Read for WINGCOMM'

        # argument check
        try:
            if len(args) == 2:
                vLen = 1
            elif len(args) == 3:
                vLen = ToInt(args[2])
                if vLen == 0:
                    raise Exception()
            else:
                raise Exception()
            vAddr   = ToInt(args[0])
            vOffset = ToInt(args[1])
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' I2CM Read: %.2X.%.*X-%.*X:'
               % (vAddr, 2, vOffset, 2, vOffset+vLen-1))
        try:
            aDataBuf = []
            for i in range(vLen):
                aDataBuf.append(self._rdi_I2CM.Read(vAddr, vOffset+i))

            if vLen == 1:
                self.Printf(' %.2X' % int(aDataBuf[0]))
            else:
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.*X: ' % (2, vOffset+i))
                    elif i%8 == 0:
                        self.Printf(' -')
                    self.Printf(' %.2X' % aDataBuf[i])

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
