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
 *   2019.01.08        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import random
import struct
import shutil
from common.converter import *
from common.ftpclient import *
from device.eeprom.i2c import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from tkinter import messagebox
from common.autoTest.sUI_start.aTs_init_device import INIT_DEVICE


class PROJECT_CMD(_RDI_CMD):
    def preloop(self, sName='INSTRUMENT',isGet_ee = True):

        _RDI_CMD.preloop(self, sName=sName)
        
        self._eeprom = EEPROM(self._rdi_I2CM, 0xA8, 'AT24C512')

    def eepromSig(self, contentLen, forceInvalid=False):
        'signature for EEPROM'

        checksum = 0
        for i in range(0,contentLen,4):
            checksum += ListToUint(self._eeprom.Read(i,4))
        if forceInvalid:
            checksum = ~checksum

        writeDelayBak = self._i2cm.GetWriteDelay()
        self._i2cm.SetWriteDelay(20)
        self.SwitchPage(0x80)
        self.Write(0xE0, [(contentLen>>24)&0xFF,
                          (contentLen>>16)&0xFF,
                          (contentLen>> 8)&0xFF,
                          (contentLen>> 0)&0xFF,
                          (checksum>>24)&0xFF,
                          (checksum>>16)&0xFF,
                          (checksum>> 8)&0xFF,
                          (checksum>> 0)&0xFF])
        self._i2cm.SetWriteDelay(writeDelayBak)

    def initBasicConfig(self):
        'Init Basic Configuration'

        # re-connect RDI
        self._rdi.Connect()

        self.Printf(' Mark EEPROM Invalid  .................. ')
        self.eepromSig(0, forceInvalid=True)
        self.Printf('Done.\n')

        self.Printf(r' EEPROM Init ...........................   0%')
        vBlockLen = 0x100
        aWriteBuf = [0xFF for i in range(vBlockLen)]
        for vOffset in range(0, self._eeprom.vEepromSize, vBlockLen):
            aReadBuf = self._eeprom.Read(vOffset, vBlockLen)
            if aReadBuf != aWriteBuf:
                self._eeprom.Write(vOffset, aWriteBuf)
            self.Printf('\b\b\b\b%3d%%' % (vOffset*100//self._eeprom.vEepromSize))
        self.Printf('\b\b\b\bDone.\n')

        self._i2cm.SetWriteDelay(50)

        self.Printf(' Reset Default Configuration ........... ')
        self.SwitchPage(0x80)
        self.Write(0x98, [0x00,0x00,0x00,0x00])
        self.Write(0xCC, [0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
        self.Write(0xE0, [0x00,0x00,0x00,0x00,0xFF,0xFF,0xFF,0xFF])
        self.Write(0xEE, [0x01,0x00])
        self.Write(0xF0, [0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                          0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
        self.SwitchPage(0x81)
        self.Write(0x80, [0x00 for i in range(0x80)])
        self.SwitchPage(0x83)
        self.Write(0xF9, [0x02,0xFE])
        self.Printf('Done.\n')

        aProductTypeTable = {
            1: 'OSW',
            2: 'VOA',
            3: 'OPM',
        }
        self.Printf('\nInstrument Type:\n')
        for i in aProductTypeTable:
            self.Printf('  %d - %s\n' % (i, aProductTypeTable[i]))
        while True:
            vProductType = int(self.ReadLine(' (Input): '))
            if vProductType in aProductTypeTable:
                break
            self.Printf(' (Invalid Input)\n')
        sProductType = aProductTypeTable[vProductType]
        self.SwitchPage(0x80)
        self.Write(0xEF, [vProductType])

        # 根据实机情况写入初始SN
        self.Printf('\nVendor Name (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorName(), bHighlight='cyan')
        while True:
            sVN = self.ReadLine(' (Input): ')
            try:
                if sVN == '':
                    sVN = self.GetVendorName()
                elif len(sVN) > 16:
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorName: "%s"\n' % sVN)
        self.SetVendorName(sVN)

        self.Printf('\nVendor PN (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorPN(), bHighlight='cyan')
        while True:
            sPN = self.ReadLine(' (Input): ')
            try:
                if sPN == '':
                    sPN = self.GetVendorPN()
                elif (len(sPN) < 3) or (len(sPN) > 16):
                    raise Exception()
                if not sPN.startswith(aProductTypeTable[vProductType]):
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorPN: "%s"\n' % sPN)
        self.SetVendorPN(sPN)

        self.Printf('\nVendor SN (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorSN(), bHighlight='cyan')
        while True:
            sSN = self.ReadLine(' (Input): ')
            try:
                if sSN == '':
                    sSN = self.GetVendorSN()
                elif len(sSN) > 16:
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorSN: "%s"\n' % sSN)
        self.SetVendorSN(sSN)

        if sProductType == 'OSW':
            aRunModeTable = {
                0: 'Raw-Mode',
                1: 'Stack-Mode',
            }
            self.Printf('\n(OSW) Running Mode:\n')
            for i in aRunModeTable:
                self.Printf('  %d - %s\n' % (i, aRunModeTable[i]))
            while True:
                vRunMode = int(self.ReadLine(' (Input): '))
                if vRunMode in aRunModeTable:
                    break
                self.Printf(' (Invalid Input)\n')
            sRunMode = aRunModeTable[vRunMode]
            vOswCfg = (vRunMode<<0)
            self.SwitchPage(0x81)
            self.Write(0x80, [vOswCfg])

            self.Printf('\n')
            while True:
                vLaneIn = int(self.ReadLine('(OSW) Input Lane Count (1~16): '))
                try:
                    if (vLaneIn < 1) or (vLaneIn > 16):
                        raise Exception()
                    break
                except:
                    self.Printf(' (Invalid Input)\n')
            self.SwitchPage(0x81)
            self.Write(0x81, [vLaneIn])

            self.Printf('\n')
            while True:
                vLaneOut = int(self.ReadLine('(OSW) Output Lane Count (1~255): '))   
                try:
                    if (vLaneOut < 1) or (vLaneOut > 255):
                        raise Exception()
                    break
                except:
                    self.Printf(' (Invalid Input)\n')
            self.SwitchPage(0x81)
            self.Write(0x82, [vLaneOut])

            if sRunMode == 'Raw-Mode':
                self.Printf('\n')
                while True:
                    vLatchTime = int(self.ReadLine('(OSW) Latching Time (0~255ms, 0 for Non-Latching): '))  # 闩锁时间填个5
                    try:
                        if (vLatchTime < 0) or (vLatchTime > 255):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0x83, [vLatchTime])

        elif sProductType == 'VOA':

            # Attenuation Mode
            self.Printf('\n')
            if sPN[7] in ['1','2','3','4']:
                vVoaAttMode = 0
                self.Printf('(VOA) Attenuation Mode: Normal-Mode\n')
            else:
                aVoaAttModeTable = {
                    0: 'Normal-Mode',
                    1: 'Extend-Mode',
                }
                self.Printf('(VOA) Attenuation Mode:\n')
                for i in aVoaAttModeTable:
                    self.Printf('  %d - %s\n' % (i, aVoaAttModeTable[i]))
                while True:
                    vVoaAttMode = int(self.ReadLine(' (Input): '))
                    if vVoaAttMode in aVoaAttModeTable:
                        break
                    self.Printf(' (Invalid Input)\n')

            self.Printf('\n')
            aVoaOutputOswTable = {
                0: 'Absent',
                1: 'Present',
            }
            self.Printf('(VOA) Output OSW:\n')
            for i in aVoaOutputOswTable:
                self.Printf('  %d - %s\n' % (i, aVoaOutputOswTable[i]))
            while True:
                vVoaOutputOsw = int(self.ReadLine(' (Input): '))
                if vVoaOutputOsw in aVoaOutputOswTable:
                    break
                self.Printf(' (Invalid Input)\n')

            vVoaCfg1 = (0<<0) | (vVoaAttMode<<1) | (vVoaOutputOsw<<2)
            self.SwitchPage(0x81)
            self.Write(0x81, [vVoaCfg1])

            # Maximum Logical Channel
            if len(sPN) == 9:
                # VOA-xxxxx
                vVoaMaxCH = 1
            elif len(sPN) == 10:
                if sPN[9] == 'D':
                    # VOA-xxxxxD
                    vVoaMaxCH = 2
                elif sPN[9] == 'Q':
                    # VOA-xxxxxQ
                    vVoaMaxCH = 4
                else:
                    raise Exception('Unsupported VOA PN!')
            else:
                raise Exception('Unsupported VOA PN!')
            self.Printf('\n(VOA) Maximum Logical Channel: %d\n' % vVoaMaxCH)
            self.SwitchPage(0x81)
            self.Write(0x80, [vVoaMaxCH])
            if vVoaOutputOsw:
                self.SwitchPage(0x83)
                self.Write(0xF0, [(0x01<<vVoaMaxCH)-1])
            self.SwitchPage(0x80)
            self.Write(0x98, [0x00,0x00,0x03,0xA4,0x00,0x00,0x00,0x00])
            self.Write(0xCC, [0xB9,0x8C,0x88,0xB8])
            if vVoaAttMode==1:
                vVoaMaxCH *= 2
            if vVoaMaxCH > 2:
                self.Write(0xEE, [0x02])                  # enable CoCPU on Extend-Board
                self.Write(0xD0, [0xB9,0x8C,0x88,0xB8])   # enable VOA_VCC check on Extend-Board

            self.Printf('\n')
            aVoaTypeTable = {
                0: 'Bright',
                1: 'Dark',
            }
            self.Printf('(VOA) VOA Type:\n')
            for i in aVoaTypeTable:
                self.Printf('  %d - %s\n' % (i, aVoaTypeTable[i]))
            vVoaCfg2 = 0
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaType = int(self.ReadLine(' CH(%d): ' % vLane))
                    if vVoaType in aVoaTypeTable:
                        break
                    self.Printf(' (Invalid Input)\n')
                vVoaCfg2 |= (vVoaType<<vLane)
            self.SwitchPage(0x81)
            self.Write(0x82, [vVoaCfg2])

            # Maximum Attenuation Range
            vVoaMaxATT = ToInt(sPN[7]) * 10
            self.Printf('\n(VOA) Maximum Attenuation Value: %ddB\n' % vVoaMaxATT)
            vVoaMaxATT *= 100
            for vLane in range(vVoaMaxCH):
                self.SwitchPage(0x81)
                self.Write(0xC0+(vLane<<1), [(vVoaMaxATT>>8)&0xFF, (vVoaMaxATT>>0)&0xFF])
                self.SwitchPage(0x83)
                self.Write(0xC0+(vLane<<1), [(vVoaMaxATT>>8)&0xFF, (vVoaMaxATT>>0)&0xFF])

            self.Printf('\n(VOA) Minimum VDAC Value: (0x0000~0xFFFF)\n')
            vVoaMinVDAC = 0x0000
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaMinVDAC = int(self.ReadLine(' (CH%d): ' % vLane), 16)
                    try:
                        if (vVoaMinVDAC < 0x0000) or (vVoaMinVDAC > 0xFFFF):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0xD0+(vLane<<1), [(vVoaMinVDAC>>8)&0xFF, (vVoaMinVDAC>>0)&0xFF])

            self.Printf('\n(VOA) Maximum VDAC Value: (0x0000~0xFFFF)\n')
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaMaxVDAC = int(self.ReadLine(' (CH%d): ' % vLane), 16)
                    try:
                        if (vVoaMaxVDAC < 0x0000) or (vVoaMaxVDAC > 0xFFFF):
                            raise Exception()
                        if vVoaMaxVDAC <= vVoaMinVDAC:
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0xE0+(vLane<<1), [(vVoaMaxVDAC>>8)&0xFF, (vVoaMaxVDAC>>0)&0xFF])

            self.Printf('\nMEMS VOA Information: (0~27 Bytes)\n')
            for vLane in range(vVoaMaxCH):
                while True:
                    self.Printf(' (CH%d): ' % vLane)
                    self.SwitchPage(0x82)
                    sInfoPrev = ToAscii(self.Read(0x80+vLane*32, 32))
                    sInfoPrev = sInfoPrev[4:]
                    sInfoPrev = sInfoPrev[:-1]
                    self.Printf('%s' % sInfoPrev, bHighlight='cyan')
                    sInfo = self.ReadLine('\n (Input): ')
                    try:
                        if len(sInfo) > 32-5:
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                if sInfo != '':
                    self.SwitchPage(0x82)
                    self.Write(0x80+vLane*32, ToList('CH%d[%s]' % (vLane,sInfo)))

        elif sProductType == 'OPM':
            self.Printf('\n')

            if sPN.startswith('OPM-7100') or sPN.startswith('OPM-8100'):
                vOpmMaxCH = 4
                self.Printf('(OPM) Maximum Channel (1~16): %d' % vOpmMaxCH)  # (OPM) Maximum Channel (1~8)
            else:
                while True:
                    vOpmMaxCH = int(self.ReadLine('(OPM) Maximum Channel (1~16): ')) # (OPM) Maximum Channel (1~8)
                    try:
                        if (vOpmMaxCH < 1) or (vOpmMaxCH > 16):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')

            self.Printf('\n')
            self.SwitchPage(0x81)
            self.Write(0xFF, [vOpmMaxCH])
            if vOpmMaxCH > 4:
                self.SwitchPage(0x80)
                self.Write(0xEE, [0x02])  # enable CoCPU on Extend-Board

        self._i2cm.SetWriteDelay(0)

        return sPN

    # 仿照initBasicConfig 进行适配自动化测试平台的配置
    def init_target_device(self):
        pass

    def initTargetConfig(self):
        'Init Basic Configuration'

        # re-connect RDI
        self._rdi.Connect()

        self.Printf(' Mark EEPROM Invalid  .................. ')
        self.eepromSig(0, forceInvalid=True)
        self.Printf('Done.\n')

        self.Printf(r' EEPROM Init ...........................   0%')
        vBlockLen = 0x100
        aWriteBuf = [0xFF for i in range(vBlockLen)]
        for vOffset in range(0, self._eeprom.vEepromSize, vBlockLen):
            aReadBuf = self._eeprom.Read(vOffset, vBlockLen)
            if aReadBuf != aWriteBuf:
                self._eeprom.Write(vOffset, aWriteBuf)
            self.Printf('\b\b\b\b%3d%%' % (vOffset*100//self._eeprom.vEepromSize))
        self.Printf('\b\b\b\bDone.\n')

        self._i2cm.SetWriteDelay(50)

        self.Printf(' Reset Default Configuration ........... ')
        self.SwitchPage(0x80)
        self.Write(0x98, [0x00,0x00,0x00,0x00])
        self.Write(0xCC, [0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
        self.Write(0xE0, [0x00,0x00,0x00,0x00,0xFF,0xFF,0xFF,0xFF])
        self.Write(0xEE, [0x01,0x00])
        self.Write(0xF0, [0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                          0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
        self.SwitchPage(0x81)
        self.Write(0x80, [0x00 for i in range(0x80)])
        self.SwitchPage(0x83)
        self.Write(0xF9, [0x02,0xFE])
        self.Printf('Done.\n')

        aProductTypeTable = {
            1: 'OSW',
            2: 'VOA',
            3: 'OPM',
        }
        self.Printf('\nInstrument Type:\n')
        for i in aProductTypeTable:
            self.Printf('  %d - %s\n' % (i, aProductTypeTable[i]))
        while True:
            vProductType = int(self.ReadLine(' (Input): '))
            if vProductType in aProductTypeTable:
                break
            self.Printf(' (Invalid Input)\n')
        sProductType = aProductTypeTable[vProductType]
        self.SwitchPage(0x80)
        self.Write(0xEF, [vProductType])

        # 根据实机情况写入初始SN
        self.Printf('\nVendor Name (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorName(), bHighlight='cyan')
        while True:
            sVN = self.ReadLine(' (Input): ')
            try:
                if sVN == '':
                    sVN = self.GetVendorName()
                elif len(sVN) > 16:
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorName: "%s"\n' % sVN)
        self.SetVendorName(sVN)

        self.Printf('\nVendor PN (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorPN(), bHighlight='cyan')
        while True:
            sPN = self.ReadLine(' (Input): ')
            try:
                if sPN == '':
                    sPN = self.GetVendorPN()
                elif (len(sPN) < 3) or (len(sPN) > 16):
                    raise Exception()
                if not sPN.startswith(aProductTypeTable[vProductType]):
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorPN: "%s"\n' % sPN)
        self.SetVendorPN(sPN)

        self.Printf('\nVendor SN (max. 16 bytes): ')
        self.Printf('%s\n' % self.GetVendorSN(), bHighlight='cyan')
        while True:
            sSN = self.ReadLine(' (Input): ')
            try:
                if sSN == '':
                    sSN = self.GetVendorSN()
                elif len(sSN) > 16:
                    raise Exception()
                break
            except:
                self.Printf(' (Invalid Input)\n')
        self.Printf(' -> VendorSN: "%s"\n' % sSN)
        self.SetVendorSN(sSN)

        if sProductType == 'OSW':
            aRunModeTable = {
                0: 'Raw-Mode',
                1: 'Stack-Mode',
            }
            self.Printf('\n(OSW) Running Mode:\n')
            for i in aRunModeTable:
                self.Printf('  %d - %s\n' % (i, aRunModeTable[i]))
            while True:
                vRunMode = int(self.ReadLine(' (Input): '))
                if vRunMode in aRunModeTable:
                    break
                self.Printf(' (Invalid Input)\n')
            sRunMode = aRunModeTable[vRunMode]
            vOswCfg = (vRunMode<<0)
            self.SwitchPage(0x81)
            self.Write(0x80, [vOswCfg])

            self.Printf('\n')
            while True:
                vLaneIn = int(self.ReadLine('(OSW) Input Lane Count (1~16): '))
                try:
                    if (vLaneIn < 1) or (vLaneIn > 16):
                        raise Exception()
                    break
                except:
                    self.Printf(' (Invalid Input)\n')
            self.SwitchPage(0x81)
            self.Write(0x81, [vLaneIn])

            self.Printf('\n')
            while True:
                vLaneOut = int(self.ReadLine('(OSW) Output Lane Count (1~255): '))
                try:
                    if (vLaneOut < 1) or (vLaneOut > 255):
                        raise Exception()
                    break
                except:
                    self.Printf(' (Invalid Input)\n')
            self.SwitchPage(0x81)
            self.Write(0x82, [vLaneOut])

            if sRunMode == 'Raw-Mode':
                self.Printf('\n')
                while True:
                    vLatchTime = int(self.ReadLine('(OSW) Latching Time (0~255ms, 0 for Non-Latching): '))
                    try:
                        if (vLatchTime < 0) or (vLatchTime > 255):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0x83, [vLatchTime])

        elif sProductType == 'VOA':

            # Attenuation Mode
            self.Printf('\n')
            if sPN[7] in ['1','2','3','4']:
                vVoaAttMode = 0
                self.Printf('(VOA) Attenuation Mode: Normal-Mode\n')
            else:
                aVoaAttModeTable = {
                    0: 'Normal-Mode',
                    1: 'Extend-Mode',
                }
                self.Printf('(VOA) Attenuation Mode:\n')
                for i in aVoaAttModeTable:
                    self.Printf('  %d - %s\n' % (i, aVoaAttModeTable[i]))
                while True:
                    vVoaAttMode = int(self.ReadLine(' (Input): '))
                    if vVoaAttMode in aVoaAttModeTable:
                        break
                    self.Printf(' (Invalid Input)\n')

            self.Printf('\n')
            aVoaOutputOswTable = {
                0: 'Absent',
                1: 'Present',
            }
            self.Printf('(VOA) Output OSW:\n')
            for i in aVoaOutputOswTable:
                self.Printf('  %d - %s\n' % (i, aVoaOutputOswTable[i]))
            while True:
                vVoaOutputOsw = int(self.ReadLine(' (Input): '))
                if vVoaOutputOsw in aVoaOutputOswTable:
                    break
                self.Printf(' (Invalid Input)\n')

            vVoaCfg1 = (0<<0) | (vVoaAttMode<<1) | (vVoaOutputOsw<<2)
            self.SwitchPage(0x81)
            self.Write(0x81, [vVoaCfg1])

            # Maximum Logical Channel
            if len(sPN) == 9:
                # VOA-xxxxx
                vVoaMaxCH = 1
            elif len(sPN) == 10:
                if sPN[9] == 'D':
                    # VOA-xxxxxD
                    vVoaMaxCH = 2
                elif sPN[9] == 'Q':
                    # VOA-xxxxxQ
                    vVoaMaxCH = 4
                else:
                    raise Exception('Unsupported VOA PN!')
            else:
                raise Exception('Unsupported VOA PN!')
            self.Printf('\n(VOA) Maximum Logical Channel: %d\n' % vVoaMaxCH)
            self.SwitchPage(0x81)
            self.Write(0x80, [vVoaMaxCH])
            if vVoaOutputOsw:
                self.SwitchPage(0x83)
                self.Write(0xF0, [(0x01<<vVoaMaxCH)-1])
            self.SwitchPage(0x80)
            self.Write(0x98, [0x00,0x00,0x03,0xA4,0x00,0x00,0x00,0x00])
            self.Write(0xCC, [0xB9,0x8C,0x88,0xB8])
            if vVoaAttMode==1:
                vVoaMaxCH *= 2
            if vVoaMaxCH > 2:
                self.Write(0xEE, [0x02])                  # enable CoCPU on Extend-Board
                self.Write(0xD0, [0xB9,0x8C,0x88,0xB8])   # enable VOA_VCC check on Extend-Board

            self.Printf('\n')
            aVoaTypeTable = {
                0: 'Bright',
                1: 'Dark',
            }
            self.Printf('(VOA) VOA Type:\n')
            for i in aVoaTypeTable:
                self.Printf('  %d - %s\n' % (i, aVoaTypeTable[i]))
            vVoaCfg2 = 0
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaType = int(self.ReadLine(' CH(%d): ' % vLane))
                    if vVoaType in aVoaTypeTable:
                        break
                    self.Printf(' (Invalid Input)\n')
                vVoaCfg2 |= (vVoaType<<vLane)
            self.SwitchPage(0x81)
            self.Write(0x82, [vVoaCfg2])

            # Maximum Attenuation Range
            vVoaMaxATT = ToInt(sPN[7]) * 10
            self.Printf('\n(VOA) Maximum Attenuation Value: %ddB\n' % vVoaMaxATT)
            vVoaMaxATT *= 100
            for vLane in range(vVoaMaxCH):
                self.SwitchPage(0x81)
                self.Write(0xC0+(vLane<<1), [(vVoaMaxATT>>8)&0xFF, (vVoaMaxATT>>0)&0xFF])
                self.SwitchPage(0x83)
                self.Write(0xC0+(vLane<<1), [(vVoaMaxATT>>8)&0xFF, (vVoaMaxATT>>0)&0xFF])

            self.Printf('\n(VOA) Minimum VDAC Value: (0x0000~0xFFFF)\n')
            vVoaMinVDAC = 0x0000
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaMinVDAC = int(self.ReadLine(' (CH%d): ' % vLane), 16)
                    try:
                        if (vVoaMinVDAC < 0x0000) or (vVoaMinVDAC > 0xFFFF):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0xD0+(vLane<<1), [(vVoaMinVDAC>>8)&0xFF, (vVoaMinVDAC>>0)&0xFF])

            self.Printf('\n(VOA) Maximum VDAC Value: (0x0000~0xFFFF)\n')
            for vLane in range(vVoaMaxCH):
                while True:
                    vVoaMaxVDAC = int(self.ReadLine(' (CH%d): ' % vLane), 16)
                    try:
                        if (vVoaMaxVDAC < 0x0000) or (vVoaMaxVDAC > 0xFFFF):
                            raise Exception()
                        if vVoaMaxVDAC <= vVoaMinVDAC:
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                self.SwitchPage(0x81)
                self.Write(0xE0+(vLane<<1), [(vVoaMaxVDAC>>8)&0xFF, (vVoaMaxVDAC>>0)&0xFF])

            self.Printf('\nMEMS VOA Information: (0~27 Bytes)\n')
            for vLane in range(vVoaMaxCH):
                while True:
                    self.Printf(' (CH%d): ' % vLane)
                    self.SwitchPage(0x82)
                    sInfoPrev = ToAscii(self.Read(0x80+vLane*32, 32))
                    sInfoPrev = sInfoPrev[4:]
                    sInfoPrev = sInfoPrev[:-1]
                    self.Printf('%s' % sInfoPrev, bHighlight='cyan')
                    sInfo = self.ReadLine('\n (Input): ')
                    try:
                        if len(sInfo) > 32-5:
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')
                if sInfo != '':
                    self.SwitchPage(0x82)
                    self.Write(0x80+vLane*32, ToList('CH%d[%s]' % (vLane,sInfo)))

        elif sProductType == 'OPM':
            self.Printf('\n')

            if sPN.startswith('OPM-7100') or sPN.startswith('OPM-8100'):
                vOpmMaxCH = 4
                self.Printf('(OPM) Maximum Channel (1~16): %d' % vOpmMaxCH)  # (OPM) Maximum Channel (1~8)
            else:
                while True:
                    vOpmMaxCH = int(self.ReadLine('(OPM) Maximum Channel (1~16): ')) # (OPM) Maximum Channel (1~8)
                    try:
                        if (vOpmMaxCH < 1) or (vOpmMaxCH > 8):
                            raise Exception()
                        break
                    except:
                        self.Printf(' (Invalid Input)\n')

            self.Printf('\n')
            self.SwitchPage(0x81)
            self.Write(0xFF, [vOpmMaxCH])
            if vOpmMaxCH > 4:
                self.SwitchPage(0x80)
                self.Write(0xEE, [0x02])  # enable CoCPU on Extend-Board

        self._i2cm.SetWriteDelay(0)

        return sPN

    def do_eeprom_test(self, args):
        'eeprom_test <offset> <len> --- EEPROM Test'

        # argument check
        try:
            if len(args) == 2:
                vOffset = ToInt(args[0])
                vLen    = ToInt(args[1])
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self.Printf('Generate EEPROM Data:')
        aWriteBuf = [random.randrange(0x00,0xFF) for i in range(vLen)]
        for i in range(vLen):
            if i%16 == 0:
                self.Printf('\n %.4X:' % (vOffset+i))
            elif i%8 == 0:
                self.Printf(' -')
            self.Printf(' %.2X' % aWriteBuf[i])

        self.Printf('EEPROM Write (%.4X-%.4X) ... ' % (vOffset, vOffset+vLen-1))
        self._eeprom.Write(vOffset, aWriteBuf)
        self.Printf('Done.\n')

        self.Printf('EEPROM Read (%.4X-%.4X):' % (vOffset, vOffset+vLen-1))
        aReadBuf = self._eeprom.Read(vOffset, vLen)
        for i in range(vLen):
            if i%16 == 0:
                self.Printf('\n %.4X:' % (vOffset+i))
            elif i%8 == 0:
                self.Printf(' -')

            if aReadBuf[i] == aWriteBuf[i]:
                bInvalid = False
            else:
                bInvalid = True
            self.Printf(' ')
            self.Printf('%.2X' % aReadBuf[i], bHighlight=bInvalid)

        self.Printf('\n\n (Done)\n')
        return False

    def do_eeprom_init(self, args):
        'eeprom_init --- EEPROM Init'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self.Printf(' Mark EEPROM Invalid  .................. ')
        self.eepromSig(0, forceInvalid=True)
        self.Printf('Done.\n')

        self.Printf(r' EEPROM Init ...........................   0%')
        vBlockLen = 0x100
        aWriteBuf = [0xFF for i in range(vBlockLen)]
        for vOffset in range(0, self._eeprom.vEepromSize, vBlockLen):
            aReadBuf = self._eeprom.Read(vOffset, vBlockLen)
            if aReadBuf != aWriteBuf:
                self._eeprom.Write(vOffset, aWriteBuf)
            self.Printf('\b\b\b\b%3d%%' % (vOffset*100//self._eeprom.vEepromSize))
        self.Printf('\b\b\b\bDone.\n')

        self.Printf(' Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def do_eeprom_memset(self, args):
        'eeprom_memset <addr> <dat> <len> --- EEPROM Memset'

        # argument check
        try:
            if len(args) == 3:
                vAddr = ToInt(args[0])
                vData = ToInt(args[1])
                vLen  = ToInt(args[2])
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self.Printf(' EEPROM memset(0x%X,0x%.2X,0x%X) ........................... ' % (vAddr,vData,vLen))
        aWriteBuf = [vData for i in range(vLen)]
        self._eeprom.Write(vAddr, aWriteBuf)
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def do_eeprom_backup(self, args):
        'eeprom_backup --- EEPROM Backup'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            print(' (Invalid Input Arguments)\n',end='')
            return False

        # create log directory
        if not os.path.exists(self._logDir):
            os.makedirs(self._logDir)

        # self.SwitchPage(0x80)
        # vEepromContentLen = ListToUint(self.Read(0xE0,4))
        vEepromContentLen = 65536

        print(r' EEPROM Backup .........................   0%')
        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        sEepromFile = '%s/eeprom_%s.bin' % (self._logDir, sTime)
        try:
            fEeprom = open(sEepromFile, 'wb')
        except:
            raise Exception('Create file failed: "%s"' % sEepromFile)
        if vEepromContentLen != 0:
            vBlockLen = min(0x100, vEepromContentLen)
            for vOffset in range(0, vEepromContentLen, vBlockLen):
                aReadBuf = self._eeprom.Read(vOffset, vBlockLen)
                for i in range(len(aReadBuf)):
                    fEeprom.write(struct.pack('=B', aReadBuf[i]))
                print('\b\b\b\b\b%3d%% ' % (vOffset*100//vEepromContentLen), end='')
        fEeprom.close()
        print('\b\b\b\b\bDone.\n', end='')
        print(' File Name:\n', end='')
        print('  ' + sEepromFile + '\n', end='')

        print('\n (Done)\n', end='')
        return False


    def do_eeprom_restore(self, args):
        'eeprom_restore <file> --- EEPROM Restore'


        # argument check
        try:
            if len(args) == 1:
                sEepromFile = args[0]
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False


        self.Printf(r' EEPROM Restore ........................   0%')
        try:
            fEeprom = open(sEepromFile, 'rb')
            vEepromContentLen = os.path.getsize(sEepromFile)
        except:
            raise Exception('Create file failed: "%s"' % sEepromFile)
        vBlockLen = min(0x100, vEepromContentLen)
        for vOffset in range(0, vEepromContentLen, vBlockLen):
            aWriteBuf = [0xFF for i in range(vBlockLen)]
            try:
                for i in range(vBlockLen):
                    aWriteBuf[i] = int(fEeprom.read(1).hex(), 16)
            except:
                break
            self._eeprom.Write(vOffset, aWriteBuf)
            self.Printf('\r EEPROM Restore .......................   %3d%%' % (vOffset*100//vEepromContentLen))
        fEeprom.close()
        self.Printf('\b\b\b\b\bDone.\n')


        # self.Printf(' Mark EEPROM Valid  .................... ')
        # self.eepromSig(256)
        # self.Printf('Done.\n')


        self.Printf(' Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')


        self.Printf('\n (Done)\n')
        return False

    def do_eeprom_sign(self, args):
        'eeprom_sign <len> --- EEPROM Signature'

        # argument check
        try:
            if len(args) == 1:
                vEepromContentLen = ToInt(args[0])
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self.Printf(' Update EEPROM Checksum ................ ')
        self.eepromSig(vEepromContentLen)
        self.Printf('Done.\n')

        self.Printf(' Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def upload_caldata(self):
        'Upload Calibration Data to FTP Server'

        with FtpClient() as ftpClient:
            if ftpClient.Connect():
                sLocalDir  = self._logDir
                sRemoteDir = '/%s/%s_%s/' % (self._fwId, self._vendorPN, self._vendorSN)
                for root,dirs,files in os.walk(sLocalDir):
                    for sFile in files:
                        sLocalFile  = os.path.join(sLocalDir,sFile).replace('/','\\')
                        sRemoteFile = (sRemoteDir+sFile).replace('\\','/')
                        self.Printf('  -> Uploading "%s" ... ' % sFile)
                        if ftpClient.Upload(sRemoteFile, sLocalFile):
                            self.Printf('Done.\n')
                        else:
                            self.Printf('Fail.\n', bHighlight='white|lightred')

class CLEAN_TG_FILES(object):
    def clean_tg(self):
        try:
            self.cleanup_test_files()
            self.clean_log_files()
            messagebox.showinfo("提示", f"清理完成")
        except Exception as e:
            messagebox.showerror("错误", f"清理失败：{str(e)}")

    def cleanup_test_files(self):
        try:
            # 获取系统路径
            tg = os.path.join(os.getcwd(), 'src', 'project', 'TEST')
            # 需要保留的文件
            self.keep_files = ["_auto_Test_UI.py", "_current_device.py"]
            # 需要保留的文件夹
            self.keep_folders = ["Memmap", "HELP"]
            # 遍历目标目录下的所有内容
            for item in os.listdir(tg):
                item_path = os.path.join(tg, item)
                
                # 判断是否为需保留的文件
                if os.path.isfile(item_path):
                    if item not in self.keep_files:
                        os.remove(item_path)
                        # print(f"已删除文件：{item_path}")
                
                # 判断是否为需保留的文件夹
                elif os.path.isdir(item_path):
                    if item not in self.keep_folders:
                        shutil.rmtree(item_path)
                        # print(f"已删除文件夹：{item_path}")
            
            print("清理本地测试文件完成！")
        except Exception as e:
            print(f"清理过程出错：{str(e)}")
            messagebox.showerror("错误", f"清理失败：{str(e)}")

    def clean_log_files(self):
        try:
            # 获取系统路径
            tg = os.path.join(os.getcwd(), 'log', 'TEST')
            # 需要保留的文件
            self.keep_files = []
            # 需要保留的文件夹
            self.keep_folders = ["LOGO"]
            # 遍历目标目录下的所有内容
            for item in os.listdir(tg):
                item_path = os.path.join(tg, item)
                
                # 判断是否为需保留的文件
                if os.path.isfile(item_path):
                    if item not in self.keep_files:
                        os.remove(item_path)
                        # print(f"已删除文件：{item_path}")
                
                # 判断是否为需保留的文件夹
                elif os.path.isdir(item_path):
                    if item not in self.keep_folders:
                        shutil.rmtree(item_path)
                        # print(f"已删除文件夹：{item_path}")
            
            print("清理本地LOG完成！")
        except Exception as e:
            print(f"清理过程出错：{str(e)}")
            messagebox.showerror("错误", f"清理失败：{str(e)}")





