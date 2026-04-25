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
 *   CLI(Command Line Interface) for Instrument: I2CM
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
import time
from common.cli import CLI as _CLI
from common.converter import *
import instrument
from instrument import i2cm


class CLI(_CLI):
    def preloop(self, vWriteDelayMs=0, vWriteMaxLen=8, sName='I2CM'):
        self._instrument = instrument.Instrument()
        self._i2cm       = i2cm.I2CM(self._instrument, vWriteDelayMs, vWriteMaxLen, sName)

    def do_cls(self, args):
        'cls --- Clear Screen'

        os.system('cls')

        return self.CMD_RESULT_EMPTY

    def do_delay(self, args):
        'delay <ms> --- Delay Milliseconds'

        # argument check
        try:
            if len(args) == 1:
                vMs = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Delay (%dms) ... ' % vMs)
        time.sleep(vMs/1000.0)
        self.Printf('Done.')

        return self.CMD_RESULT_DONE

    def do_i2cm_s(self, args):
        'i2cm_s --- I2CM Scan Slaves'

        self.Printf('All I2CM Slave(s):\n', bHighlight='cyan')
        for vAddr in self._i2cm.GetSlaveList():
            self.Printf(' -> %.8X\n' % vAddr)

        return self.CMD_RESULT_DONE

    def do_i2cm_r(self, args):
        'i2cm_r -o[0|8|16|24|32] <addr> <off> {<len>} --- I2CM Read'

        # argument check
        try:
            if len(args) == 3:
                vLen = 1
            elif len(args) == 4:
                vLen = ToInt(args[3])
                if vLen == 0:
                    raise Exception()
            else:
                raise Exception()

            vAddr   = ToInt(args[1])
            vOffset = ToInt(args[2])

            if args[0][:2] == '-o':
                vOffsetLen =  ToInt(args[0][2:])//8
            else:
                raise Exception()

            if vOffsetLen == 0:
                aOffsetBuf = []
            elif vOffsetLen == 1:
                aOffsetBuf = [vOffset&0xFF]
            elif vOffsetLen == 2:
                aOffsetBuf = [(vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 3:
                aOffsetBuf = [(vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 4:
                aOffsetBuf = [(vOffset>>24)&0xFF,
                              (vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' I2CM Read: %.2X.%.*X-%.*X:'
               % (vAddr, vOffsetLen*2, vOffset, vOffsetLen*2, vOffset+vLen-1))
        try:
            aDataBuf = self._i2cm.Read(vAddr, aOffsetBuf, vLen)
            if vLen == 1:
                self.Printf(' %.2X' % aDataBuf)
            else:
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.*X:' % (vOffsetLen*2, vOffset+i))
                    elif i%8 == 0:
                        self.Printf(' -')
                    self.Printf(' %.2X' % aDataBuf[i])

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_i2cm_w(self, args):
        'i2cm_w -o[0|8|16|24|32] <addr> <off> <dat> {...} --- I2CM Write'

        # argument check
        try:
            if len(args) == 4:
                vLen = 1
            elif len(args) >= 5:
                vLen = len(args)-3
            else:
                raise Exception()

            vAddr   = ToInt(args[1])
            vOffset = ToInt(args[2])
            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[3+i]))

            if args[0][:2] == '-o':
                vOffsetLen =  ToInt(args[0][2:])//8
            else:
                raise Exception()

            if vOffsetLen == 0:
                aOffsetBuf = []
            elif vOffsetLen == 1:
                aOffsetBuf = [vOffset&0xFF]
            elif vOffsetLen == 2:
                aOffsetBuf = [(vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 3:
                aOffsetBuf = [(vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 4:
                aOffsetBuf = [(vOffset>>24)&0xFF,
                              (vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' I2CM Write: %.2X.%.*X-%.*X ... %s'
               % (vAddr, vOffsetLen*2, vOffset, vOffsetLen*2,
                  vOffset+vLen-1, ToStr(aWriteBuf,'%.2X')))
        try:
            self._i2cm.Write(vAddr, aOffsetBuf, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_i2cm_rmw(self, args):
        'i2cm_rmw -o[0|8|16|24|32] <addr> <off> <dat> <msk> --- I2CM Read-Modify-Write'

        # argument check
        try:
            if len(args) != 5:
                raise Exception()

            vAddr   = ToInt(args[1])
            vOffset = ToInt(args[2])
            vData   = ToInt(args[3])
            vMask   = ToInt(args[4])
            if args[0][:2] == '-o':
                vOffsetLen = ToInt(args[0][2:])//8
            else:
                raise Exception()

            if vOffsetLen == 0:
                aOffsetBuf = []
            elif vOffsetLen == 1:
                aOffsetBuf = [vOffset&0xFF]
            elif vOffsetLen == 2:
                aOffsetBuf = [(vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 3:
                aOffsetBuf = [(vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            elif vOffsetLen == 4:
                aOffsetBuf = [(vOffset>>24)&0xFF,
                              (vOffset>>16)&0xFF,
                              (vOffset>>8)&0xFF,
                              (vOffset>>0)&0xFF]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' I2CM Read-Modify-Write:')
        self.Printf('\n  -> Addr : %.2X.%.*X' % (vAddr, vOffsetLen*2, vOffset))
        vRead = self._i2cm.Read(vAddr, aOffsetBuf)
        self.Printf('\n  -> Read : %.2X' % vRead)
        self.Printf('\n  -> Mask : %.2X' % vMask)
        vWrite = (vRead & ~vMask) | (vData & vMask)
        self.Printf('\n  -> Write: %.2X' % vWrite)
        try:
            self._i2cm.Write(vAddr, aOffsetBuf, [vWrite])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL