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
 *    EVB library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

from . import parser
from common import logger
from common.converter import *


class ACCESSER(object):
    def __init__(self, vInterface, sMemmap=None, fBulkWrite=None, vLogLevel=logger.WARN, sName='Memmap-Accesser'):
        self._if = vInterface
        self._bulkWrite = fBulkWrite
        if self._bulkWrite == None:
            self._bulkWrite = self._if.Write
        if sMemmap != None:
            self._memmap = parser.Parser(sMemmap, vLogLevel)
        else:
            self._memmap = None

    def getMemVMA(self, sName):
        if self._memmap is None:
            raise Exception('No Memmap is Loaded!')

        try:
            memVMA = self._memmap.GetMemoryInformation(sName)['vma']
        except:
            memVMA = self._memmap._parseVMA(sName)

        return memVMA

    def SwitchPage(self, vPage):
        # empty API, need to be implemented within inherited class
        pass

    def MEM_SET(self, sName, vVal):
        'Set Memmap Field'

        memVMA = self.getMemVMA(sName)

        if not self._if.InstrumentKey.startswith(memVMA.label):
            raise Exception('Unsupported Memmap Field Name: "%s"!' % sName)

        if memVMA.page_type == memVMA.PAGE_TYPE_EXTEND:
            # extend memmap field, need to switch page
            self.SwitchPage(memVMA.page)

        i2cAddr = memVMA.addr
        if i2cAddr == 0xFF:
            i2cAddr = 0xFFFFFFFF

        if memVMA.type == memVMA.TYPE_UNIT:
            # memmap type: unit(s)
            if isinstance(vVal,int):
                vVal = UintToList(vVal, memVMA.len*8, self._if._cellBitWidth)
            elif isinstance(vVal,list):
                pass
            else:
                raise Exception('Unsupported Memmap Unit Value: "%s"!' % str(vVal))

            if len(vVal) != memVMA.len:
                raise Exception('Unsupported Memmap Unit Value Length: "%s"!' % str(vVal))

            if self._if.InstrumentKey.find('MDIOM') >= 0:
                self._bulkWrite(memVMA.offset, vVal, bViaCDB=True)
            else:
                self._bulkWrite(i2cAddr, memVMA.offset, vVal)


        else:
            # memmap type: bit(s)
            if isinstance(vVal,int):
                pass
            else:
                raise Exception('Unsupported Memmap Unit Value: "%s"!' % str(vVal))

            self._if.WriteBit(i2cAddr, memVMA.offset, memVMA.bit, vVal, vBitLen=memVMA.len)

    def MEM_GET(self, sName):
        'Get Memmap Field'

        memVMA = self.getMemVMA(sName)

        if not self._if.InstrumentKey.startswith(memVMA.label):
            raise Exception('Unsupported Memmap Field Name: "%s"!' % sName)

        if memVMA.page_type == memVMA.PAGE_TYPE_EXTEND:
            # extend memmap field, need to switch page
            self.SwitchPage(memVMA.page)

        i2cAddr = memVMA.addr
        if i2cAddr == 0xFF:
            i2cAddr = 0xFFFFFFFF

        if memVMA.type == memVMA.TYPE_UNIT:
            # memmap type: unit(s)
            vReadData = self._if.Read(i2cAddr, memVMA.offset, memVMA.len)
            if isinstance(vReadData, list):
                vReadData = ListToUint(vReadData, self._if._cellBitWidth)
            return vReadData
        else:
            # memmap type: bit(s)
            return self._if.ReadBit(i2cAddr, memVMA.offset, memVMA.bit, vBitLen=memVMA.len)

    def CFG_SET(self, sName, vVal):
        self.MEM_SET(sName, vVal)

    def CFG_GET(self, sName):
        return self.MEM_GET(sName)
