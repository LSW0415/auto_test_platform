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
 *    RDI(Remote Debug Interface) Command Shell related. (for I2C Interface)
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import re
import struct
from . import rdi
from common.cli import CLI as _CLI
from common.utility import *
from common.converter import *
from device.cocpu import *
import inspect


class RDI_CMD(_CLI):
    def preloop(self, vInterface, vDutAddr, bCMIS):
        self.get_vInterface(vInterface)
        self._rdi = rdi.RDI(vInterface, vDutAddr, bCMIS=bCMIS)
        get_i2c_m = self.preinit()
        
        return self._rdi,get_i2c_m
    def get_vInterface(self,vInterface):
        global get_current_vInterface
        get_current_vInterface = vInterface
    
    def return_vInterface(self):
        return get_current_vInterface


    def preinit(self):
        self._rdi_MEM    = rdi.MEM(self._rdi)
        self._rdi_GPIO   = rdi.GPIO(self._rdi)
        self._rdi_ADC    = rdi.ADC(self._rdi)
        self._rdi_VDAC   = rdi.VDAC(self._rdi)
        self._rdi_IDAC   = rdi.IDAC(self._rdi)
        self._rdi_I2CM   = rdi.I2CM(self._rdi)
        get_rdi_i2cm = self._rdi_I2CM
        self._rdi_MDIOM  = rdi.MDIOM(self._rdi)
        self._rdi_SPIM   = rdi.SPIM(self._rdi)
        self._rdi_EEPROM = rdi.EEPROM(self._rdi)
        self._rdi_UDF    = rdi.UDF(self._rdi)
        self._rdi_SYS    = rdi.SYS(self._rdi)
        self.stderr_pop()
        self.register_cmd()
        return get_rdi_i2cm
    def stderr_pop(self, bWithLineSep=True, bHighlight='magenta'):
        # dump entire stderr buffer from DUT
        
        # if hasattr(self,'_rdi_SYS'):
        #     sStderr = self._rdi_SYS.StderrPop()
        #     if sStderr != '':
        #         self.Printf(sStderr, bHighlight=bHighlight)
        #         if bWithLineSep:
        #             self.Printf(os.linesep)
        pass

    def register_cmd(self):
        # register all supported RDI commands
        for name in dir(self):
            if name.startswith('cmd_rdi__'):
                self._cmd_dict[name[9:]] = (getattr(self,name), getattr(self,name).__doc__)

    def precmd(self, line):
        self.stderr_pop()
        return _CLI.precmd(self, line)

    def postcmd(self, line):
        if line != 'reboot':
            self.stderr_pop()
        return _CLI.postcmd(self, line)

    def preExecCmd(self, func, args):
        self.stderr_pop()

    def postExecCmd(self, func, args):
        self.stderr_pop()

    def _eeprom_callback(self, percent):
        self.Printf('\b\b\b\b\b\b\b%6.2f%%' % percent)

    def cmd_rdi__m_r(self, args):
        'm_r -o[8|16|32] <addr> {<len>} --- Read Memory'

        # check command is supported by DUT
        if not self._rdi_MEM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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

            vAddr = ToInt(args[1])

            if args[0][:2] == '-o':
                vByteWidth = ToInt(args[0][2:])//8
                if vByteWidth not in [1,2,4]:
                    raise Exception()
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # align count to 16 bytes
        vLen = ((vLen+15)//16)*16 // pow(2,vByteWidth-1)

        self.Printf(' Memory Read:')
        try:
            aLineBuf = []
            for i in range(vLen):
                if i%(16//vByteWidth) == 0:
                    self.Printf('\n  %.8X: ' % vAddr)
                elif i%(8//vByteWidth) == 0:
                    self.Printf('- ')
                vData = self._rdi_MEM.Read(vAddr, vBitWidth=vByteWidth*8)
                aLineBuf.append(vData)
                self.Printf('%.*X ' % (vByteWidth*2, vData))
                vAddr += vByteWidth

                # display ascii value for this memory line
                if (vByteWidth == 1) and ((i%16) == 15):
                    self.Printf('\t')
                    for j in range(16):
                        vCh = aLineBuf[j]
                        if (vCh>=0x20) and (vCh<0x7F):
                            self.Printf('%c' % vCh)
                        else:
                            self.Printf('.')
                    aLineBuf = []

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__m_w(self, args):
        'm_w -o[8|16|32] <addr> <data> {...} --- Write Memory'

        # check command is supported by DUT
        if not self._rdi_MEM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 3:
                vLen = 1
            elif len(args) >= 4:
                vLen = len(args)-2
            else:
                raise Exception()

            vAddr = ToInt(args[1])

            if args[0][:2] == '-o':
                vByteWidth = ToInt(args[0][2:])//8
                if vByteWidth not in [1,2,4]:
                    raise Exception()
            else:
                raise Exception()

            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[2+i]))
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Memory Write:')
        try:
            for i in range(vLen):
                if i%(16//vByteWidth) == 0:
                    self.Printf('\n  %.8X: ' % vAddr)
                elif i%(8//vByteWidth) == 0:
                    self.Printf('- ')
                self._rdi_MEM.Write(vAddr, aWriteBuf[i], vBitWidth=vByteWidth*8)
                self.Printf('%.*X ' % (vByteWidth*2, aWriteBuf[i]))
                vAddr += vByteWidth
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__io_m(self, args):
        'io_m --- GPIO Monitor All Pin Status'

        aDevList = {}
        if self._rdi_GPIO.IsAvailable():
            aDevList['Main'] = self._rdi_GPIO
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_GPIO(self._rdi_I2CM, aCocpuList[i])

        # argument check
        if len(args) != 0:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf('  \r   CPU   PORT  ', bHighlight='cyan')
        for vBit in range(16):
            if vBit < 10:
                self.Printf('  %d ' % vBit, bHighlight='cyan')
            else:
                self.Printf('  %d' % vBit, bHighlight='cyan')
        self.Printf('\n\r ------- ----- ', bHighlight='cyan')
        for vBit in range(16):
            self.Printf(' ---', bHighlight='cyan')

        for sCpuName in aDevList:
            [vPortMax,vBitMax,vPortAbbr] = aDevList[sCpuName].GetConfig()
            for vPort in range(vPortMax+1):
                if vPort == 0:
                    self.Printf('\n %-7s' % sCpuName, bHighlight='magenta')
                else:
                    self.Printf('\n %-7s' % ' ', bHighlight='magenta')
                if chr(vPortAbbr) == 'A':
                    self.Printf(' PORT%c ' % (ord('A')+vPort))
                else:
                    self.Printf(' PORT%d ' % (vPort))
                vPortVal = aDevList[sCpuName].ReadPort(vPort)
                for vBit in range(vBitMax):
                    self.Printf('  %d ' % ReadBit(vPortVal,vBit))

        return self.CMD_RESULT_DONE

    def cmd_rdi__io_w(self, args):
        'io_w <pin> <val> --- GPIO Write Pin Status'

        aDevList = {}
        if self._rdi_GPIO.IsAvailable():
            aDevList['Main'] = self._rdi_GPIO
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_GPIO(self._rdi_I2CM, aCocpuList[i])

        # argument check
        try:
            if len(args) == 3:
                # legacy format
                sDevName = 'Main'
                try:
                    vPort = ToInt(args[0])
                except:
                    vPort = ord(args[0]) - ord('A')
                vBit     = ToInt(args[1])
                vVal     = ToInt(args[2])
            elif len(args) == 2:
                sDevName = None
                sPort    = None
                sBit     = None
                vVal     = ToInt(args[1])

                if sDevName == None:
                    ssPin = re.compile(r'^P([A-Z0-9])[\.]*([0-9]+)').split(args[0])[1:-1]
                    if ssPin:
                        sDevName = 'Main'
                        sPort    = ssPin[0]
                        sBit     = ssPin[1]
                if sDevName == None:
                    ssPin = re.compile(r'^([A-Za-z0-9]+)\.P([A-Z0-9])[\.]*([0-9]+)').split(args[0])[1:-1]
                    if ssPin:
                        sDevName = ssPin[0]
                        sPort    = ssPin[1]
                        sBit     = ssPin[2]
                if sDevName not in aDevList:
                    raise Exception()
                try:
                    vPort = ToInt(sPort)
                except:
                    vPort = ord(sPort) - ord('A')
                vBit = ToInt(sBit)
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # get GPIO configuration
        [vPortMax,vBitMax,vPortAbbr] = aDevList[sDevName].GetConfig()

        self.Printf(' [%s] ' % sDevName, bHighlight='cyan')
        if chr(vPortAbbr) == 'A':
            self.Printf('GPIO Write: P%c%d=%d' % (ord('A')+vPort, vBit, vVal))
        else:
            self.Printf('GPIO Write: P%d.%d=%d' % (vPort, vBit, vVal))
        aDevList[sDevName].WritePin(vPort, vBit, vVal)

        return self.CMD_RESULT_DONE

    def cmd_rdi__adc_m(self, args):
        'adc_m --- ADC Monitor All Channel Value'

        aDevList = {}
        if self._rdi_ADC.IsAvailable():
            aDevList['Main'] = self._rdi_ADC
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_ADC(self._rdi_I2CM, aCocpuList[i])

        for sCpuName in aDevList:
            [vMaxChannel,vResolution,vVREFmV] = aDevList[sCpuName].GetConfig()

            self.Printf(' ')
            self.Printf('======================================  %-7s  ===========================================' % sCpuName, bHighlight='WHITE')
            for vChannel in range(vMaxChannel+1):
                if vChannel%4 == 0:
                    self.Printf('\n')

                vADC = aDevList[sCpuName].Read(vChannel)
                self.Printf('  CH[%.2d]:%.4X/' % (vChannel,vADC))
                if vVREFmV != 0:
                    self.Printf('%.3f(V)' % (vADC*vVREFmV/pow(2,vResolution)/1000.0))
                else:
                    self.Printf('-----(V)')
                self.Printf(' ')
            self.Printf('\n')

        return self.CMD_RESULT_DONE

    def cmd_rdi__vdac_m(self, args):
        'vdac_m --- VDAC Monitor All Channel Value'

        aDevList = {}
        if self._rdi_VDAC.IsAvailable():
            aDevList['Main'] = self._rdi_VDAC
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_VDAC(self._rdi_I2CM, aCocpuList[i])

        for sCpuName in aDevList:
            [vMaxChannel,vResolution,vVREFmV] = aDevList[sCpuName].GetConfig()

            self.Printf(' ')
            self.Printf('======================================  %-7s  ===========================================' % sCpuName, bHighlight='WHITE')
            for vChannel in range(vMaxChannel+1):
                if vChannel%4 == 0:
                    self.Printf('\n')

                vDAC = aDevList[sCpuName].Read(vChannel)
                self.Printf('  CH[%.2d]:%.4X/' % (vChannel,vDAC))
                if vVREFmV != 0:
                    self.Printf('%.3f(V)' % (vDAC*vVREFmV/pow(2,vResolution)/1000.0))
                else:
                    self.Printf('-----(V)')
                self.Printf(' ')
            self.Printf('\n')

        return self.CMD_RESULT_DONE

    def cmd_rdi__vdac_w(self, args):
        'vdac_w <channel> <val> --- VDAC Write Channel Value'

        aDevList = {}
        if self._rdi_VDAC.IsAvailable():
            aDevList['Main'] = self._rdi_VDAC
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_VDAC(self._rdi_I2CM, aCocpuList[i])

        # argument check
        try:
            if len(args) == 2:
                sDevName = None
                vChannel = None
                vVal     = ToInt(args[1])

                if sDevName == None:
                    ssChannel = re.compile(r'^([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = 'Main'
                        vChannel = ToInt(ssChannel[0])
                if sDevName == None:
                    ssChannel = re.compile(r'^([A-Za-z0-9]+)\.([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = ssChannel[0]
                        vChannel = ToInt(ssChannel[1])
                if sDevName == None:
                    ssChannel = re.compile(r'^([A-Za-z0-9]+)\.VDAC([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = ssChannel[0]
                        vChannel = ToInt(ssChannel[1])
                if sDevName not in aDevList:
                    raise Exception()
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' [%s] ' % sDevName, bHighlight='cyan')
        self.Printf('VDAC Write: CH[%.2X]=%.4X' % (vChannel, vVal))
        try:
            aDevList[sDevName].Write(vChannel, vVal)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__idac_m(self, args):
        'idac_m --- IDAC Monitor All Channel Value'

        aDevList = {}
        if self._rdi_IDAC.IsAvailable():
            aDevList['Main'] = self._rdi_IDAC
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_IDAC(self._rdi_I2CM, aCocpuList[i])

        for sCpuName in aDevList:
            [vMaxChannel,vResolution,vVREFmA] = aDevList[sCpuName].GetConfig()

            self.Printf(' ')
            self.Printf('======================================  %-7s  ===========================================' % sCpuName, bHighlight='WHITE')
            for vChannel in range(vMaxChannel+1):
                if vChannel%4 == 0:
                    self.Printf('\n')

                vDAC = aDevList[sCpuName].Read(vChannel)
                self.Printf('  CH[%.2d]:%.4X/' % (vChannel,vDAC))
                if vVREFmA != 0:
                    self.Printf('%05.1f(mA)' % (vDAC*vVREFmA/pow(2,vResolution)))
                else:
                    self.Printf('------(mA)')
            self.Printf(' ')
            self.Printf('\n')

        return self.CMD_RESULT_DONE

    def cmd_rdi__idac_w(self, args):
        'idac_w <channel> <val> --- IDAC Write Channel Value'

        aDevList = {}
        if self._rdi_IDAC.IsAvailable():
            aDevList['Main'] = self._rdi_IDAC
        aCocpuList = self._rdi_SYS.GetCocpuList()
        for i in range(len(aCocpuList)):
            aDevList['CoCPU%d'%i] = CoCPU_IDAC(self._rdi_I2CM, aCocpuList[i])

        # argument check
        try:
            if len(args) == 2:
                sDevName = None
                vChannel = None
                vVal     = ToInt(args[1])

                if sDevName == None:
                    ssChannel = re.compile(r'^([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = 'Main'
                        vChannel = ToInt(ssChannel[0])
                if sDevName == None:
                    ssChannel = re.compile(r'^([A-Za-z0-9]+)\.([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = ssChannel[0]
                        vChannel = ToInt(ssChannel[1])
                if sDevName == None:
                    ssChannel = re.compile(r'^([A-Za-z0-9]+)\.IDAC([0-9]+)').split(args[0])[1:-1]
                    if ssChannel:
                        sDevName = ssChannel[0]
                        vChannel = ToInt(ssChannel[1])
                if sDevName not in aDevList:
                    raise Exception()
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' [%s] ' % sDevName, bHighlight='cyan')
        self.Printf('IDAC Write: CH[%.2X]=%.4X' % (vChannel, vVal))
        try:
            aDevList[sDevName].Write(vChannel, vVal)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__i2cm_s(self, args):
        'i2cm_s --- I2CM Scan Slaves'

        # check command is supported by DUT
        if not self._rdi_I2CM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        vChannelMax = self._rdi_I2CM.GetConfig()
        for vChannel in range(vChannelMax):
            self.Printf(' All I2CM Slave on Bus[%d]:\n' % vChannel, bHighlight='cyan')
            for vAddr in range((vChannel<<8)+0x00, (vChannel<<8)+0x100, 0x2):
                if self._rdi_I2CM.Probe(vAddr):
                    self.Printf('  -> 0x%.4X\n' % vAddr)

        return self.CMD_RESULT_DONE

    def cmd_rdi__i2cm_r(self, args):
        'i2cm_r -o[0|8|16|24|32] <addr> <off> {<len>} --- I2CM Read'

        # check command is supported by DUT
        if not self._rdi_I2CM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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

        self.Printf((' I2CM Read: %.2X.%.*X-%.*X ... '
               % (vAddr, vOffsetLen*2, vOffset, vOffsetLen*2, vOffset+vLen-1)))
        try:
            aDataBuf = self._rdi_I2CM.Read(vAddr, aOffsetBuf, vLen)
            if vLen == 1:
                self.Printf('%.2X' % aDataBuf)
            else:
                self.Printf('Done.')
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.*X: ' % (vOffsetLen*2, vOffset+i))
                    elif i%8 == 0:
                        self.Printf('- ')
                    self.Printf('%.2X ' % aDataBuf[i])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__i2cm_w(self, args):
        'i2cm_w -o[0|8|16|24|32] <addr> <off> <dat> {...} --- I2CM Write'

        # check command is supported by DUT
        if not self._rdi_I2CM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 3:
                vLen = 0
            elif len(args) == 4:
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

        self.Printf((' I2CM Write: %.2X.%.*X-%.*X ... %s'
               % (vAddr, vOffsetLen*2, vOffset, vOffsetLen*2, vOffset+vLen-1, ToStr(aWriteBuf,'%.2X'))))
        try:
            self._rdi_I2CM.Write(vAddr, aOffsetBuf, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__i2cm_rmw(self, args):
        'i2cm_rmw -o[0|8|16|24|32] <addr> <off> <dat> <msk> --- I2CM Read-Modify-Write'

        # check command is supported by DUT
        if not self._rdi_I2CM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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
        vRead = self._rdi_I2CM.Read(vAddr, aOffsetBuf)
        self.Printf('\n  -> Read : %.2X' % vRead)
        self.Printf('\n  -> Mask : %.2X' % vMask)
        vWrite = (vRead & ~vMask) | (vData & vMask)
        self.Printf('\n  -> Write: %.2X' % vWrite)
        try:
            self._rdi_I2CM.Write(vAddr, aOffsetBuf, [vWrite])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__mdiom_p(self, args):
        'mdiom_p --- MDIOM Probe Slave'

        # check command is supported by DUT
        if not self._rdi_MDIOM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 1:
                vAddr = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' MDIOM Probe Slave [%.4X] ... ' % vAddr)
        if self._rdi_MDIOM.Probe(vAddr):
            self.Printf('Done.')
        else:
            self.Printf('Fail.')

        return self.CMD_RESULT_DONE

    def cmd_rdi__mdiom_s(self, args):
        'mdiom_s --- MDIOM Scan Slaves'

        # check command is supported by DUT
        if not self._rdi_MDIOM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        self.Printf(' All MDIOM Slave:\n')
        for vPortAddr in range(0x00,0x20):
            for vDevAddr in range(0x00,0x20):
                vAddr = (vPortAddr<<8) | vDevAddr
                if self._rdi_MDIOM.Probe(vAddr):
                    self.Printf('  -> 0x%.4X\n' % vAddr)

        return self.CMD_RESULT_DONE

    def cmd_rdi__mdiom_r(self, args):
        'mdiom_r <addr> <off> {<len>} --- MDIOM Read'

        # check command is supported by DUT
        if not self._rdi_MDIOM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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

        self.Printf(' MDIOM Read: %.4X.%.4X-%.4X ... ' % (vAddr, vOffset, vOffset+vLen-1))
        try:
            aDataBuf = self._rdi_MDIOM.Read(vAddr, vOffset, vLen)
            if vLen == 1:
                self.Printf('%.4X' % aDataBuf)
            else:
                self.Printf('Done.')
                for i in range(vLen):
                    if i%16 == 0:
                        self.Printf('\n  %.4X: ' % (vOffset+i))
                    elif i%8 == 0:
                        self.Printf('- ')
                    self.Printf('%.4X ' % aDataBuf[i])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__mdiom_w(self, args):
        'mdiom_w <addr> <off> <dat> {...} --- MDIOM Write'

        # check command is supported by DUT
        if not self._rdi_MDIOM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 3:
                vLen = 1
            elif len(args) >= 4:
                vLen = len(args)-2
            else:
                raise Exception()

            vAddr   = ToInt(args[0])
            vOffset = ToInt(args[1])
            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[2+i]))
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' MDIOM Write: %.4X.%.4X-%.4X ... ' % (vAddr, vOffset, vOffset+vLen-1))
        for i in range(vLen):
            if i%8 == 0:
                self.Printf('\n  %.4X: ' % (vOffset+i))
            elif i%4 == 0:
                self.Printf('- ')
            self.Printf('%.4X ' % aWriteBuf[i])
        try:
            self._rdi_MDIOM.Write(vAddr, vOffset, aWriteBuf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__mdiom_rmw(self, args):
        'mdiom_rmw <addr> <off> <dat> <msk> --- MDIOM Read-Modify-Write'

        # check command is supported by DUT
        if not self._rdi_MDIOM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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
        vRead = self._rdi_MDIOM.Read(vAddr, vOffset)
        self.Printf('\n  -> Read : %.4X' % vRead)
        self.Printf('\n  -> Mask : %.4X' % vMask)
        vWrite = (vRead & ~vMask) | (vData & vMask)
        self.Printf('\n  -> Write: %.4X' % vWrite)
        try:
            self._rdi_MDIOM.Write(vAddr, vOffset, [vWrite])
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__spim_rw(self, args):
        'spim_rw <id> {-w <dat> ...} {-r <len>} --- SPIM Write/Read Stream Command'

        # check command is supported by DUT
        if not self._rdi_SPIM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) < 1:
                raise Exception()

            vBusId = ToInt(args[0])

            try:
                writeId = args.index(r'-w')
            except ValueError:
                writeId = -1

            try:
                readId = args.index(r'-r')
            except ValueError:
                readId = -1

            write_args = []
            read_args  = []
            if (writeId == -1) and (readId == -1):
                if len(args) != 1:
                    raise Exception()
            elif (writeId != -1) and (readId != -1):
                if writeId < readId:
                    write_args = args[writeId:readId]
                    read_args  = args[readId:]
                else:
                    read_args  = args[readId:writeId]
                    write_args = args[writeId:]
            elif writeId != -1:
                write_args = args[writeId:]
            elif readId != -1:
                read_args  = args[readId:]
            else:
                pass

            # write parameters
            aWriteBuf = []
            for arg in write_args[1:]:
                aWriteBuf.append(ToInt(arg))

            # read parameters
            if len(read_args) == 0:
                vReadLen = 0
            elif len(read_args) == 2:
                vReadLen = ToInt(read_args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' SPIM[%d]  :\n' % vBusId)
        self.Printf(' Write(%.2X): %s\n' % (len(aWriteBuf), ToStr(aWriteBuf,'%.2X')))
        self.Printf(' Read (%.2X): ' % vReadLen)
        aReadBuf = self._rdi_SPIM.Stream(vBusId, aWriteBuf, vReadLen)
        self.Printf('%s\n' % ToStr(aReadBuf,'%.2X'))
        return self.CMD_RESULT_DONE

    def cmd_rdi__eeprom_download(self, args):
        'eeprom_download <id> {<addr>} <file> --- EEPROM Download'

        # check command is supported by DUT
        if not self._rdi_EEPROM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 2:
                vEepromId   = ToInt(args[0])
                vEepromAddr = None
                sEepromFile = args[1]
            elif len(args) == 3:
                vEepromId   = ToInt(args[0])
                vEepromAddr = ToInt(args[1])
                sEepromFile = args[2]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # record start time
        vStartTime = time.time()

        self.Printf(' Get EEPROM Parameters ..................... ')
        (vEepromCount,aEepromSize) = self._rdi_EEPROM.GetConfig()
        self.Printf('Done.\n')
        self.Printf('  -> EEPROM Count: %d\n' % vEepromCount)
        self.Printf('  -> EEPROM Size : %s\n' % ToStr(aEepromSize,'%.8X'))

        if vEepromId not in range(vEepromCount):
            return self.CMD_RESULT_INVALID_ARGUMENT
        if vEepromAddr is None:
            vEepromAddr = 0

        self.Printf(' EEPROM[%d] Download ........................   0.00%%' % vEepromId)
        aWriteBuf = []
        with open(sEepromFile,'rb') as fEeprom:
            aWriteBuf = fEeprom.read(os.path.getsize(sEepromFile))
        self._rdi_EEPROM.Open(vEepromId)
        self._rdi_EEPROM.Write(vEepromAddr, aWriteBuf, fCallback=self._eeprom_callback)
        self._rdi_EEPROM.Close(vEepromId)
        self.Printf('\b\b\b\b\b\b\bDone.  ')

        vElaspedTime = time.time() - vStartTime
        self.Printf('Elasped Time: %.2f second(s)' % float(vElaspedTime))

        return self.CMD_RESULT_DONE

    def cmd_rdi__eeprom_upload(self, args):
        'eeprom_upload <id> {<addr> <len>} <file> --- EEPROM Upload'

        # check command is supported by DUT
        if not self._rdi_EEPROM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) == 2:
                vEepromId   = ToInt(args[0])
                vEepromAddr = None
                vEepromLen  = None
                sEepromFile = args[1]
            elif len(args) == 4:
                vEepromId   = ToInt(args[0])
                vEepromAddr = ToInt(args[1])
                vEepromLen  = ToInt(args[2])
                sEepromFile = args[3]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # record start time
        vStartTime = time.time()

        self.Printf(' Get EEPROM Parameters ..................... ')
        (vEepromCount,aEepromSize) = self._rdi_EEPROM.GetConfig()
        self.Printf('Done.\n')
        self.Printf('  -> EEPROM Count: %d\n' % vEepromCount)
        self.Printf('  -> EEPROM Size : %s\n' % ToStr(aEepromSize,'%.8X'))

        if vEepromId not in range(vEepromCount):
            return self.CMD_RESULT_INVALID_ARGUMENT
        if vEepromAddr is None:
            vEepromAddr = 0
        if vEepromLen is None:
            vEepromLen = aEepromSize[vEepromId]

        self.Printf(' EEPROM[%d] Upload ..........................   0.00%%' % vEepromId)
        self._rdi_EEPROM.Open(vEepromId)
        aReadBuf = self._rdi_EEPROM.Read(vEepromAddr, vEepromLen, fCallback=self._eeprom_callback)
        self._rdi_EEPROM.Close(vEepromId)
        with open(sEepromFile, 'wb') as fEeprom:
            for i in range(len(aReadBuf)):
                fEeprom.write(struct.pack('=B', aReadBuf[i]))
        self.Printf('\b\b\b\b\b\b\bDone.  ')

        vElaspedTime = time.time() - vStartTime
        self.Printf('Elasped Time: %.2f second(s)' % float(vElaspedTime))

        return self.CMD_RESULT_DONE

    def cmd_rdi__eeprom_r(self, args):
        'eeprom_r <id> <addr> {<len>} --- Read EEPROM'

        # check command is supported by DUT
        if not self._rdi_EEPROM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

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

            vEepromId = ToInt(args[0])
            vAddr     = ToInt(args[1])
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # align count to 16 bytes
        vLen = ((vLen+15)//16)*16

        self.Printf(' EEPROM[%d] Read:' % vEepromId)
        try:
            for vAddrTmp in range(vAddr, vAddr+vLen, 16):
                self.Printf('\n  %.8X: ' % vAddrTmp)

                self._rdi_EEPROM.Open(vEepromId)
                aDataBuf = self._rdi_EEPROM.Read(vAddrTmp, 16)
                self._rdi_EEPROM.Close(vEepromId)

                for i in range(len(aDataBuf)):
                    if i%8 == 0:
                        self.Printf('- ')
                    self.Printf('%.2X ' % aDataBuf[i])

                # display ascii value for this memory line
                self.Printf('\t')
                for j in range(len(aDataBuf)):
                    vCh = aDataBuf[j]
                    if (vCh>=0x20) and (vCh<0x7F):
                        self.Printf('%c' % vCh)
                    else:
                        self.Printf('.')

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__eeprom_w(self, args):
        'eeprom_w <id> <addr> <data> {...} --- Write EEPROM'

        # check command is supported by DUT
        if not self._rdi_EEPROM.IsAvailable():
            return self.CMD_RESULT_UNSUPPORT_CMD

        # argument check
        try:
            if len(args) >= 3:
                vLen = len(args)-2
            else:
                raise Exception()

            vEepromId = ToInt(args[0])
            vAddr     = ToInt(args[1])

            aWriteBuf = []
            for i in range(vLen):
                aWriteBuf.append(ToInt(args[2+i]))
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' EEPROM[%d] Write:' % vEepromId)
        try:
            for vAddrTmp in range(vAddr, vAddr+vLen, 16):
                self.Printf('\n  %.8X: ' % vAddrTmp)

                vWriteLen = min(len(aWriteBuf),16)
                aDataBuf  = aWriteBuf[:vWriteLen]
                for i in range(len(aDataBuf)):
                    if i%8 == 0:
                        self.Printf('- ')
                    self.Printf('%.2X ' % aDataBuf[i])

                self._rdi_EEPROM.Open(vEepromId)
                self._rdi_EEPROM.Write(vAddrTmp, aDataBuf)
                self._rdi_EEPROM.Close(vEepromId)

            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def cmd_rdi__eeprom_backup(self, args):
        'eeprom_backup --- EEPROM Backup'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # create log directory
        if not os.path.exists(self._logDir):
            os.makedirs(self._logDir)

        vEepromContentLen = 65536

        self.Printf(r' EEPROM Backup .........................   0%')
        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        sEepromFile = '%s/eeprom_%s.bin' % (self._logDir, sTime)
        try:
            fEeprom = open(sEepromFile, 'wb')
        except:
            raise Exception('Create file failed: "%s"' % sEepromFile)
        if vEepromContentLen != 0:
            vBlockLen = min(0x100, vEepromContentLen)
            for vOffset in range(0, vEepromContentLen, vBlockLen):
                aReadBuf = self._rdi_EEPROM.Read(vOffset, vBlockLen)
                for i in range(len(aReadBuf)):
                    fEeprom.write(struct.pack('=B', aReadBuf[i]))
                self.Printf('\b\b\b\b\b%3d%% ' % (vOffset*100//vEepromContentLen))
        fEeprom.close()
        self.Printf('\b\b\b\b\bDone.\n')
        self.Printf(' File Name:\n')
        self.Printf('  ' + sEepromFile + '\n')

        self.Printf('\n (Done)\n')
        return False

    def cmd_rdi__udf(self, args):
        'udf <id> {-w <dat> ...} {-r <len>} --- User-Defined Command'

        # argument check
        try:
            if len(args) < 1:
                raise Exception()

            vUdfId = ToInt(args[0])

            try:
                writeId = args.index(r'-w')
            except ValueError:
                writeId = -1

            try:
                readId = args.index(r'-r')
            except ValueError:
                readId = -1

            write_args = []
            read_args  = []
            if (writeId == -1) and (readId == -1):
                if len(args) != 1:
                    raise Exception()
            elif (writeId != -1) and (readId != -1):
                if writeId < readId:
                    write_args = args[writeId:readId]
                    read_args  = args[readId:]
                else:
                    read_args  = args[readId:writeId]
                    write_args = args[writeId:]
            elif writeId != -1:
                write_args = args[writeId:]
            elif readId != -1:
                read_args  = args[readId:]
            else:
                pass

            # write parameters
            aWriteBuf = []
            for arg in write_args[1:]:
                aWriteBuf.append(ToInt(arg))

            # read parameters
            if len(read_args) == 0:
                vReadLen = 0
            elif len(read_args) == 2:
                vReadLen = ToInt(read_args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' UDF      : %.2X\n' % vUdfId)
        self.Printf(' Write(%.2X): %s' % (len(aWriteBuf), ToStr(aWriteBuf,'%.2X')))
        self.Printf('\n Read (%.2X): ' % vReadLen)
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
        if bSuccess:
            self.Printf('%s' % ToStr(aReadBuf,'%.2X'))
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def save_page(self, vPage):
        # 先切换到对应页
        self.SwitchPage(vPage)
    def do_save_page(self, args):
        'save_page <page> --- Save Page'
        print('save page fuction  not ready')