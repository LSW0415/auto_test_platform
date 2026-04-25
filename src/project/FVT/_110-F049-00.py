"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2024       GenRay Inc.       All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   TOSA DC Coupling Support Board.(FW ID : 110-F049-00)
 * HISTORY:
 *   2024.09.20       Zhicheng.Zhou           Create
 ******************************************************************************
"""

from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD
import time

class _DUT(_RDI_CMD):
    pass

class PROJECT_CMD(_DUT):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr = 0x000000A0, vWriteDelayMs = 20, sName = 'DUT-QSFPx')

    def do_pi10804_reg_r(self, args):
        'pi10804_reg_r <offset><len> --- get PI10804 register value'

        # syntax check
        try:
            if len(args) == 2:
                vRegOffset = int(args[0], 16) & 0xFFFF
                vReadLen   = int(args[1], 16)
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')


        for vLoop in range(0, vReadLen, 1):
            sDesc = '0x%04X' %(vRegOffset + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            bPass, aReadBuf = self._rdi_UDF.UDF(0, UintToList(vRegOffset + vLoop, vDataWidth = 16), 2)

            if bPass:
                vVal = ListToUint(aReadBuf)
                self.Printf("0x%04X\n" % vVal, bHighlight = 'yellow')
            else:
                raise Exception("Read 0x%04X Register fail!!!" % vRegOffset + vLoop)
        self.Printf("\n")

    def do_pi10804_reg_w(self, args):
        'pi10804_reg_w <offset><data * n> --- write PI10804 register value'

        # syntax check
        try:
            if len(args) >= 2:
                vRegOffset = int(args[0], 16) & 0xFFFF
                aWriteList = []
                for vLoop in range(1, len(args), 1):
                    aWriteList.append(int(args[vLoop], 16))
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        for vLoop in range(0, len(aWriteList), 1):
            sDesc = '0x%04X' %(vRegOffset + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            bPass = self._rdi_UDF.UDF(1, UintToList(vRegOffset+vLoop, vDataWidth = 16) + UintToList(aWriteList[vLoop], vDataWidth = 16), 0)

            if bPass:
                vVal = aWriteList[vLoop]
                self.Printf("0x%04X\n" % vVal, bHighlight = 'yellow')
            else:
                raise Exception("Write 0x%04X Register fail!!!" % vRegOffset + vLoop)
        self.Printf("\n")
