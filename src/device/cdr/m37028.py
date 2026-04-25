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
 *    Device-CDR library: M37028 Related.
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


class _VIF_M37028(object):
    'Virtual Interface for CDR-M37028'

    def __init__(self, vAddr=0x98):
        self._addr = vAddr

        self._regTable = {
            # RegNo  RegVal  WriteMask    Description
            0x00 :  [ 0x87,   0x00,    'CHIPID           ' ],
            0x01 :  [ 0x00,   0x00,    'REVID            ' ],
            0x02 :  [ 0x00,   0xFF,    'Reset            ' ],
            0x03 :  [ 0x00,   0xFF,    'LB_MISCL         ' ],
            0x06 :  [ 0x00,   0x00,    'LOS/LOL Status   ' ],
            0x07 :  [ 0x00,   0x00,    'TxFAULT State    ' ],
            0x10 :  [ 0x40,   0xFF,    'RX_MODES         ' ],
            0x11 :  [ 0x05,   0xFF,    'RX_PKNG_LOS_THRS ' ],
            0x12 :  [ 0x1F,   0xFF,    'RX_SLA           ' ],
            0x13 :  [ 0x02,   0xFF,    'RX_CDRLBW        ' ],
            0x14 :  [ 0x00,   0xFF,    'RX_CDR_MISCL     ' ],
            0x15 :  [ 0x1E,   0xFF,    'RX_OP_SWING      ' ],
            0x16 :  [ 0x00,   0xFF,    'RX_OP_DEEMPH     ' ],
            0x20 :  [ 0x40,   0xFF,    'TX_MODES         ' ],
            0x21 :  [ 0x0C,   0x00,    'Reserved         ' ],
            0x22 :  [ 0x31,   0xFF,    'TX_LOS_THRS      ' ],
            0x23 :  [ 0x00,   0x00,    'Reserved         ' ],
            0x24 :  [ 0x02,   0xFF,    'TX_CDRLBW        ' ],
            0x25 :  [ 0x00,   0xFF,    'TX_CDR_MISCL     ' ],
            0x26 :  [ 0x22,   0xFF,    'TX_OP_SWING      ' ],
            0x27 :  [ 0x00,   0xFF,    'TX_OP_DEEMPH     ' ],
            0x28 :  [ 0x00,   0xFF,    'TX_OP_EYESHAPE   ' ],
            0x29 :  [ 0x00,   0xFF,    'TX_OP_IBIAS      ' ],
            0x2A :  [ 0x15,   0xFF,    'TX_OP_PREDRV_SWNG' ],
            0x2B :  [ 0xE7,   0xFF,    'TX_OP_FAULT_FSM  ' ],
            0x50 :  [ 0x00,   0xFF,    'PRBSGEN          ' ],
            0x51 :  [ 0x80,   0xFF,    'PRBSGEN DAC      ' ],
            0x52 :  [ 0x00,   0xFF,    'PRBSCHK_ENBL     ' ],
            0x53 :  [ 0x00,   0xFF,    'PRBSCHK BANK     ' ],
            0x54 :  [ 0x00,   0xFF,    'PRBSCHK MODE     ' ],
            0x55 :  [ 0x00,   0xFF,    'PRBSCHK Eye      ' ],
            0x56 :  [ 0x00,   0xFF,    'PRBSCHK DELAY    ' ],
            0x57 :  [ 0x00,   0x00,    'PRBSCHK ERR-1    ' ],
            0x58 :  [ 0x00,   0x00,    'PRBSCHK ERR-2    ' ],
            0x60 :  [ 0x10,   0xFF,    'ADC_config0      ' ],
            0x61 :  [ 0x00,   0xFF,    'ADC_config2      ' ],
            0x62 :  [ 0x08,   0xFF,    'Reserved         ' ],
        }

    def Probe(self, vAddr):
        'Probe Slave'

        if vAddr != self._addr:
            return False

        return True

    def Read(self, vAddr, vRegNo, vReadLen=1):
        'Read Byte(s) Data'

        if vAddr != self._addr:
            raise AssertionError('VIF-M37028: Read Addr[%.2X] Failed!' % vAddr)

        aReadBuf = []
        for i in range(vReadLen):
            regNo = vRegNo+i
            if regNo in self._regTable:
                (regVal,writeMask,desc) = self._regTable[regNo]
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
            raise AssertionError('VIF-M37028: Read Addr[%.2X] Failed!' % vAddr)

        aWriteBuf = ToList(aWriteBuf)
        vWriteLen = len(aWriteBuf)
        for i in range(vWriteLen):
            regNo = vRegNo+i
            if regNo in self._regTable:
                (regVal,writeMask,desc) = self._regTable[regNo]
                regVal = (regVal&~writeMask) | (aWriteBuf[i] & writeMask)
                self._regTable[regNo] = [regVal,writeMask,desc]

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


class M37028(object):
    def preloop(self, vInterface=None):
        if vInterface is None:
            self.Printf('Using Simulated M37028 ...\n')
            vInterface = _VIF_M37028()

        self._if = vInterface

    def Read(self, vAddr, vRegNo, vReadLen=1):
        return self._if.Read(vAddr, vRegNo, vReadLen)

    def Write(self, vAddr, vRegNo, aWriteBuf):
        self._if.Write(vAddr, vRegNo, aWriteBuf)

    def do_m37028_read(self, args):
        'm37028_read <addr> <reg> {<len>} --- M37028 Read Register(s)'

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

        self.Printf(' M37028 Read Registers: %.2X.%.2X-%.2X ... '
               % (vAddr, vRegNo, vRegNo+vLen-1))
        try:
            aDataBuf = self.Read(vAddr, vRegNo, vLen)
            if vLen == 1:
                self.Printf('%.2X' % aDataBuf)
            else:
                self.Printf('Done.')
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.2X:' % (vRegNo+i))
                    elif i%8 == 0:
                        self.Printf(' -')
                    self.Printf(' %.2X' % aDataBuf[i])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_m37028_write(self, args):
        'm37028_write <addr> <reg> {<dat> ...} --- M37028 Write Register(s)'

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

        self.Printf(' M37028 Write Registers: %.2X.%.2X-%.2X ... %s\n'
               % (vAddr, vRegNo, vRegNo+vLen-1, ToStr(aWriteBuf,'%.2X')))
        try:
            self.Write(vAddr, vRegNo, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_m37028_uart_server(self, args):
        'm37028_uart_server <com_id> --- M37028 Enable UART Server'

        # argument check
        try:
            if len(args) == 1:
                vPort = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # start the server
        server = MACOM_UART_SERVER(self._if, ('COM%d'%vPort))
        server.start()

        return self.CMD_RESULT_DONE
