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
 *    Device-EEPROM library: I2C-Based EEPROM Related.
 * HISTORY:
 *   2019.01.31        Panda.Xiong          Create
 *
******************************************************************************
"""

import math
import sys
from common import logger
from common.converter import *


class _EEPROM_PARAM(object):
    def __init__(self, vTotalSize, vPageSize, vRegWidth):
        self.totalSize = vTotalSize
        self.pageSize  = vPageSize
        self.regWidth  = vRegWidth


class EEPROM(object):
    'I2C-Based EEPROM'

    def __init__(self, vInterface, vAddr=0xA0, sChip='AT24C512'):
        self._if   = vInterface
        self._addr = vAddr
        self._chip = sChip

        self._log = logger.Logger(self._chip, logger.WARN)

        # supported chip table
        self.aChipTable = {
            # Atmel
            'AT24C01'  : _EEPROM_PARAM(   128,   8, 1),
            'AT24C02'  : _EEPROM_PARAM(   256,   8, 1),
            'AT24C04'  : _EEPROM_PARAM(   512,  16, 1),
            'AT24C08'  : _EEPROM_PARAM(  1024,  16, 1),
            'AT24C16'  : _EEPROM_PARAM(  2048,  16, 1),
            'AT24C32'  : _EEPROM_PARAM(  4096,  32, 2),
            'AT24C64'  : _EEPROM_PARAM(  8192,  32, 2),
            'AT24C128' : _EEPROM_PARAM( 16384,  64, 2),
            'AT24C256' : _EEPROM_PARAM( 32768,  64, 2),
            'AT24C512' : _EEPROM_PARAM( 65536, 128, 2),
            'AT24CM01' : _EEPROM_PARAM(131072, 256, 2),
            'AT24CM02' : _EEPROM_PARAM(262144, 256, 2),

            # Shanghai Belling
            'BL24C02'  : _EEPROM_PARAM(   256,   8, 1),
            'BL24C04'  : _EEPROM_PARAM(   512,  16, 1),
            'BL24C08'  : _EEPROM_PARAM(  1024,  16, 1),
            'BL24C16'  : _EEPROM_PARAM(  2048,  16, 1),
            'BL24C32'  : _EEPROM_PARAM(  4096,  32, 2),
            'BL24C64'  : _EEPROM_PARAM(  8192,  32, 2),
            'BL24C128' : _EEPROM_PARAM( 16384,  64, 2),
            'BL24C256' : _EEPROM_PARAM( 32768,  64, 2),
            'BL24C512' : _EEPROM_PARAM( 65536, 128, 2),
            'BL24CM01' : _EEPROM_PARAM(131072, 256, 2),
            'BL24CM02' : _EEPROM_PARAM(262144, 256, 2),
        }

        if not self._chip in self.aChipTable:
            raise Exception('Unsupported Chip [%s]!' % self._chip)
        self._param = self.aChipTable[self._chip]
        self.vEepromSize = self._param.totalSize

    def parseRegNo(self, vRegNo):
        vTotalSize = self._param.totalSize
        vRegWidth  = self._param.regWidth

        vI2cAddr = self._addr
        aWriteBuf = [0x00 for i in range(vRegWidth)]

        if vRegWidth == 1:
            if vTotalSize > 256:
                vI2cAddr |= ((vRegNo>>7)&0xFE)
            aWriteBuf[0] = (vRegNo&0xFF)
        elif vRegWidth == 2:
            if vTotalSize > 65536:
                vI2cAddr |= ((vRegNo>>15)&0xFE)
            aWriteBuf[0] = (vRegNo>>8)&0xFF
            aWriteBuf[1] = (vRegNo>>0)&0xFF
        else:
            raise Exception('Unsupported EEPROM Register Width!')

        return (vI2cAddr,aWriteBuf)

    def Read(self, vRegNo, vReadLen=1, fCallback=None):
        'read data from EEPROM chip'

        vTotalLen  = vReadLen

        vTotalSize = self._param.totalSize
        vPageSize  = self._param.pageSize
        vPageMask  = (~(vPageSize-1)) & 0xFFFFFFFF

        aBuf = []
        while vReadLen != 0:
            # calculate data content length
            vDataLen = ((vRegNo+vPageSize)&vPageMask)-vRegNo
            if vDataLen > vReadLen:
                vDataLen = vReadLen

            # read data content
            (vI2cAddr,vOffset) = self.parseRegNo(vRegNo)
            aBuf += ToList(self._if.Read(vI2cAddr, vOffset, vDataLen))

            # handle callback
            if fCallback:
                fCallback(len(aBuf)*100.0/vTotalLen)

            # prepare for next page writing
            vRegNo   += vDataLen
            vReadLen -= vDataLen

        return aBuf

    def Write(self, vRegNo, aBuf, fCallback=None):
        'write data into EEPROM chip'
        try:
            vTotalLen  = len(aBuf)

            vTotalSize = self._param.totalSize
            vPageSize  = self._param.pageSize
            vPageMask  = (~(vPageSize-1)) & 0xFFFFFFFF

            while len(aBuf) != 0:
                # calculate data content length
                vDataLen = ((vRegNo+vPageSize)&vPageMask)-vRegNo
                if vDataLen > len(aBuf):
                    vDataLen = len(aBuf)

                # prepare data content
                (vI2cAddr,vOffset) = self.parseRegNo(vRegNo)
                aWriteBuf = aBuf[:vDataLen]

                # write data content
                self._if.Write(vI2cAddr, vOffset, aWriteBuf, bAckpolling=True)

                # handle callback
                if fCallback:
                    fCallback((vTotalLen-len(aBuf))*100.0/vTotalLen)

                # prepare for next page writing
                vRegNo += vDataLen
                aBuf    = aBuf[vDataLen:]
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
