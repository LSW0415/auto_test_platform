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
 *   CLI(Command Line Interface) for Instrument: MDIOM
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
import re
from instrument.i2cm.cmd import CLI as _CLI
from common.converter import *
import instrument
from instrument import mdiom


class CLI(_CLI):
    def preloop(self, vWriteDelayMs=0, vWriteMaxLen=128):
        self._instrument = instrument.Instrument()
        self._mdiom      = mdiom.MDIOM(self._instrument, vWriteDelayMs, vWriteMaxLen)

    def do_mdiom_s(self, args):
        'mdiom_s --- MDIOM Scan Slaves'

        self.Printf('All MDIOM Slave(s):\n', bHighlight='cyan')
        vBusCount = self._mdiom.GetActiveMaster(False)[1]
        for vBusMajor in range(0x00, (vBusCount>>8)&0xFF, 1):
            for vBusMinor in range(0x00, (vBusCount>>0)&0xFF, 1):
                for vPortAddr in range(0x00, 0x20):
                    for vDevAddr in range(0x00, 0x20):
                        vAddr = (vBusMajor<<24) | (vBusMinor<<16) | (vPortAddr<<8) | (vDevAddr<<0)
                        if self._mdiom.Probe(vAddr):
                            self.Printf(' -> %.8X\n' % vAddr)

        # search for MDIOM internal address
        vAddr = 0xFFFFFFFF
        if self._mdiom.Probe(vAddr):
            self.Printf(' -> %.8X\n' % vAddr)

        return self.CMD_RESULT_DONE

    def do_mdiom_r(self, args):
        'mdiom_r <addr> <off> {<len>} --- MDIOM Read'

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

        self.Printf(' MDIOM Read: %.4X.%.4X-%.4X:' % (vAddr, vOffset, vOffset+vLen-1))
        try:
            aDataBuf = self._mdiom.Read(vAddr, vOffset, vLen)
            if vLen == 1:
                self.Printf(' %.4X' % aDataBuf)
            else:
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.4X:' % (vOffset+i))
                    elif i%8 == 0:
                        self.Printf(' -')
                    self.Printf(' %.4X' % aDataBuf[i])

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_mdiom_w(self, args):
        'mdiom_w <addr> <off> <dat> {...} --- MDIOM Write'

        # argument check
        try:
            if len(args) == 3:
                vLen = 1
            elif len(args) >= 4:
                vLen = len(args)-3
            else:
                raise Exception()

            vAddr   = ToInt(args[0])
            vOffset = ToInt(args[1])
            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[2+i]))
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' MDIOM Write: %.4X.%.4X-%.4X ... %s\n' %
                    (vAddr, vOffset, vOffset+vLen-1, ToStr(aWriteBuf,'%.4X')))
        try:
            self._mdiom.Write(vAddr, vOffset, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_mdiom_rmw(self, args):
        'mdiom_rmw <addr> <off> <dat> <msk> --- MDIOM Read-Modify-Write'

        # argument check
        try:
            if len(args) != 4:
                raise Exception()

            vAddr   = ToInt(args[0])
            vOffset = ToInt(args[1])
            vData   = ToInt(args[2])
            vMask   = ToInt(args[3])
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' MDIOM Read-Modify-Write:')
        self.Printf('\n  -> Addr : %.4X.%.4X' % (vAddr, vOffset))
        vRead = self._mdiom.Read(vAddr, vOffset)
        self.Printf('\n  -> Read : %.4X' % vRead)
        self.Printf('\n  -> Mask : %.4X' % vMask)
        vWrite = (vRead & ~vMask) | (vData & vMask)
        self.Printf('\n  -> Write: %.4X' % vWrite)
        try:
            self._mdiom.Write(vAddr, vOffset, [vWrite])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
