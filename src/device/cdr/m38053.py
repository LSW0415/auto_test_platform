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
 *    Device-CDR library: M38053 Related.
 * HISTORY:
 *   2019.06.10        Panda.Xiong          Create
 *
******************************************************************************
"""

import sys
import os
import time
from common.utility import *
from common.converter import *
from device._interface.macom_uart_server import *


class _VIF_M38053(object):
    'Virtual Interface for CDR-M38053'

    def __init__(self, vAddr=0x18):
        self._addr = vAddr

        self._regTable = {
            # RegNo  RegVal  WriteMask
            0x0000 : [ 0x55, 0x00 ],
            0x0001 : [ 0x01, 0x00 ],
            0x0002 : [ 0x00, 0xFF ],
            0x0003 : [ 0x00, 0xFF ],
            0x0010 : [ 0x70, 0xFF ],
            0x001F : [ 0x00, 0x00 ],
            0x0020 : [ 0x00, 0x00 ],
            0x0021 : [ 0x00, 0x00 ],
            0x0022 : [ 0x00, 0x00 ],
            0x00FF : [ 0x00, 0x00 ],
            0x1F08 : [ 0x00, 0xFF ],
            0x1F09 : [ 0x13, 0xFF ],
            0x1F0C : [ 0x00, 0xFF ],
            0x1F10 : [ 0xB0, 0xFF ],
            0x1F11 : [ 0x05, 0xFF ],
            0x1F14 : [ 0x20, 0xFF ],
            0x1F15 : [ 0x7F, 0xFF ],
            0x1F16 : [ 0x00, 0xFF ],
            0x1F17 : [ 0x7F, 0xFF ],
            0x1F18 : [ 0x3F, 0xFF ],
            0x1F19 : [ 0x20, 0xFF ],
            0x1F1A : [ 0x00, 0xFF ],
            0x1F1B : [ 0x00, 0xFF ],
            0x1F1C : [ 0x40, 0xFF ],
            0x1F1D : [ 0x00, 0xFF ],
            0x1F1E : [ 0x1F, 0xFF ],
            0x1F1F : [ 0x3F, 0xFF ],
            0x1F20 : [ 0x3F, 0xFF ],
            0x1F40 : [ 0x00, 0xFF ],
            0x1F41 : [ 0x54, 0xFF ],
            0x1F45 : [ 0x3D, 0xFF ],
            0x1F46 : [ 0x88, 0xFF ],
            0x1F47 : [ 0x88, 0xFF ],
            0x1F48 : [ 0x88, 0xFF ],
            0x1F49 : [ 0x64, 0xFF ],
            0x1F4B : [ 0x18, 0xFF ],
            0x2008 : [ 0x00, 0xFF ],
            0x2009 : [ 0x13, 0xFF ],
            0x200C : [ 0x00, 0xFF ],
            0x2010 : [ 0xB0, 0xFF ],
            0x2011 : [ 0x05, 0xFF ],
            0x2014 : [ 0x20, 0xFF ],
            0x2015 : [ 0x7F, 0xFF ],
            0x2016 : [ 0x00, 0xFF ],
            0x2017 : [ 0x7F, 0xFF ],
            0x2018 : [ 0x3F, 0xFF ],
            0x2019 : [ 0x20, 0xFF ],
            0x201A : [ 0x00, 0xFF ],
            0x201B : [ 0x00, 0xFF ],
            0x201C : [ 0x40, 0xFF ],
            0x201D : [ 0x00, 0xFF ],
            0x201E : [ 0x1F, 0xFF ],
            0x201F : [ 0x3F, 0xFF ],
            0x2020 : [ 0x3F, 0xFF ],
            0x2040 : [ 0x00, 0xFF ],
            0x2041 : [ 0x54, 0xFF ],
            0x2045 : [ 0x3D, 0xFF ],
            0x2046 : [ 0x88, 0xFF ],
            0x2047 : [ 0x88, 0xFF ],
            0x2048 : [ 0x88, 0xFF ],
            0x2049 : [ 0x64, 0xFF ],
            0x204B : [ 0x18, 0xFF ],
            0x2108 : [ 0x00, 0xFF ],
            0x2109 : [ 0x13, 0xFF ],
            0x210C : [ 0x00, 0xFF ],
            0x2110 : [ 0xB0, 0xFF ],
            0x2111 : [ 0x05, 0xFF ],
            0x2114 : [ 0x20, 0xFF ],
            0x2115 : [ 0x7F, 0xFF ],
            0x2116 : [ 0x00, 0xFF ],
            0x2117 : [ 0x7F, 0xFF ],
            0x2118 : [ 0x3F, 0xFF ],
            0x2119 : [ 0x20, 0xFF ],
            0x211A : [ 0x00, 0xFF ],
            0x211B : [ 0x00, 0xFF ],
            0x211C : [ 0x40, 0xFF ],
            0x211D : [ 0x00, 0xFF ],
            0x211E : [ 0x1F, 0xFF ],
            0x211F : [ 0x3F, 0xFF ],
            0x2120 : [ 0x3F, 0xFF ],
            0x2140 : [ 0x00, 0xFF ],
            0x2141 : [ 0x54, 0xFF ],
            0x2145 : [ 0x3D, 0xFF ],
            0x2146 : [ 0x88, 0xFF ],
            0x2147 : [ 0x88, 0xFF ],
            0x2148 : [ 0x88, 0xFF ],
            0x2149 : [ 0x64, 0xFF ],
            0x214B : [ 0x18, 0xFF ],
            0x2208 : [ 0x00, 0xFF ],
            0x2209 : [ 0x13, 0xFF ],
            0x220C : [ 0x00, 0xFF ],
            0x2210 : [ 0xB0, 0xFF ],
            0x2211 : [ 0x05, 0xFF ],
            0x2214 : [ 0x20, 0xFF ],
            0x2215 : [ 0x7F, 0xFF ],
            0x2216 : [ 0x00, 0xFF ],
            0x2217 : [ 0x7F, 0xFF ],
            0x2218 : [ 0x3F, 0xFF ],
            0x2219 : [ 0x20, 0xFF ],
            0x221A : [ 0x00, 0xFF ],
            0x221B : [ 0x00, 0xFF ],
            0x221C : [ 0x40, 0xFF ],
            0x221D : [ 0x00, 0xFF ],
            0x221E : [ 0x1F, 0xFF ],
            0x221F : [ 0x3F, 0xFF ],
            0x2220 : [ 0x3F, 0xFF ],
            0x2240 : [ 0x00, 0xFF ],
            0x2241 : [ 0x54, 0xFF ],
            0x2245 : [ 0x3D, 0xFF ],
            0x2246 : [ 0x88, 0xFF ],
            0x2247 : [ 0x88, 0xFF ],
            0x2248 : [ 0x88, 0xFF ],
            0x2249 : [ 0x64, 0xFF ],
            0x224B : [ 0x18, 0xFF ],
            0x2308 : [ 0x00, 0xFF ],
            0x2309 : [ 0x13, 0xFF ],
            0x230C : [ 0x00, 0xFF ],
            0x2310 : [ 0xB0, 0xFF ],
            0x2311 : [ 0x05, 0xFF ],
            0x2314 : [ 0x20, 0xFF ],
            0x2315 : [ 0x7F, 0xFF ],
            0x2316 : [ 0x00, 0xFF ],
            0x2317 : [ 0x7F, 0xFF ],
            0x2318 : [ 0x3F, 0xFF ],
            0x2319 : [ 0x20, 0xFF ],
            0x231A : [ 0x00, 0xFF ],
            0x231B : [ 0x00, 0xFF ],
            0x231C : [ 0x40, 0xFF ],
            0x231D : [ 0x00, 0xFF ],
            0x231E : [ 0x1F, 0xFF ],
            0x231F : [ 0x3F, 0xFF ],
            0x2320 : [ 0x3F, 0xFF ],
            0x2340 : [ 0x00, 0xFF ],
            0x2341 : [ 0x54, 0xFF ],
            0x2345 : [ 0x3D, 0xFF ],
            0x2346 : [ 0x88, 0xFF ],
            0x2347 : [ 0x88, 0xFF ],
            0x2348 : [ 0x88, 0xFF ],
            0x2349 : [ 0x64, 0xFF ],
            0x234B : [ 0x18, 0xFF ],
        }

    def Probe(self, vAddr):
        'Probe Slave'

        if vAddr != self._addr:
            return False

        return True

    def Read(self, vAddr, vRegNo, vReadLen=1):
        'Read Byte(s) Data'

        if vAddr != self._addr:
            raise AssertionError('VIF-M38053: Read Addr[%.2X] Failed!' % vAddr)

        aReadBuf = []
        for i in range(vReadLen):
            regNo = vRegNo+i
            if regNo in self._regTable:
                (regVal,writeMask) = self._regTable[regNo]
                aReadBuf.append(regVal)
            else:
                aReadBuf.append(0x00)

        if vReadLen == 1:
            return aReadBuf[0]
        else:
            return aReadBuf

    def Write(self, vAddr, vRegNo, aWriteBuf):
        'Write Byte(s) Data'

        if vAddr != self._addr:
            raise AssertionError('VIF-M38053: Read Addr[%.2X] Failed!' % vAddr)

        aWriteBuf = ToList(aWriteBuf)
        vWriteLen = len(aWriteBuf)
        for i in range(vWriteLen):
            regNo = vRegNo+i
            if regNo in self._regTable:
                (regVal,writeMask) = self._regTable[regNo]
                regVal = (regVal&~writeMask) | (aWriteBuf[i] & writeMask)
                self._regTable[regNo] = [regVal,writeMask]

    def ReadBit(self, vAddr, vOffset, vBit, vBitLen=1):
        'Read Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        'Write Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vAddr, vOffset, vTmpData)


class M38053(object):
    def preloop(self, vInterface=None):
        if vInterface is None:
            self.Printf('Using Simulated M38053 ...\n')
            vInterface = _VIF_M38053()

        self._if = vInterface

    def _m38053_read(self, vAddr, vRegNo, vReadLen=1):
        vPage  = (vRegNo>>8)&0xFF
        vRegNo = (vRegNo>>0)&0xFF

        # select page
        self._if.Write(vAddr, 0xFF, [vPage])

        # read register
        return self._if.Read(vAddr, vRegNo, vReadLen)

    def _m38053_write(self, vAddr, vRegNo, aWriteBuf):
        vPage  = (vRegNo>>8)&0xFF
        vRegNo = (vRegNo>>0)&0xFF

        # select page
        self._if.Write(vAddr, 0xFF, [vPage])

        # write register
        self._if.Write(vAddr, vRegNo, aWriteBuf)

    def do_m38053_read(self, args):
        'm38053_read <addr> <reg> {<len>} --- M38053 Read Register(s)'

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

            vAddr  = ToInt(args[0])
            vRegNo = ToInt(args[1])
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' M38053 Read Registers: %.2X.%.4X-%.4X ... '
               % (vAddr, vRegNo, vRegNo+vLen-1))
        try:
            aDataBuf = self._m38053_read(vAddr, vRegNo, vLen)
            if vLen == 1:
                self.Printf('%.2X' % aDataBuf)
            else:
                self.Printf('Done.\n')
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.4X:' % (vRegNo+i))
                    elif i%8 == 0:
                        self.Printf(' -')
                    self.Printf(' %.2X' % aDataBuf[i])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_m38053_write(self, args):
        'm38053_write <addr> <reg> {<dat> ...} --- M38053 Write Register(s)'

        # argument check
        try:
            if len(args) == 3:
                vLen = 1
            elif len(args) == 4:
                vLen = len(args)-2
            else:
                raise Exception()

            vAddr  = ToInt(args[0])
            vRegNo = ToInt(args[1])
            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[2+i]))
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' M38053 Write Registers: %.2X.%.4X-%.4X ... %s' %
                    (vAddr, vRegNo, vRegNo+vLen-1, ToStr(aWriteBuf,'%.2X')))
        try:
            self._m38053_write(vAddr, vRegNo, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_m38053_uart_server(self, args):
        'm38053_uart_server <com_id> --- M38053 Enable UART Server'

        # argument check
        try:
            if len(args) == 1:
                vPort = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # re-connect RDI
        self._rdi.Connect()

        # start the server
        server = MACOM_UART_SERVER(self._if, self.Printf, self.ReadKey, ('COM%d'%vPort))
        server.start()

        return self.CMD_RESULT_DONE
