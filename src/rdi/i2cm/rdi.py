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
 *    RDI(Remote Debug Interface) related. (for I2C Interface)
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import math
from common.vt        import VT
from common.utility   import *
from common.converter import *
from dut._interface   import *

RDI_TIMEOUT = 0.5  # seconds


class DUT_OPT(object):
    'DUT options related'

    def __init__(self, vOption):
        # DUT Option Definition:
        #  bit[0]   : =0, GPIO   is unsupported;
        #             =1, GPIO   is supported;
        #  bit[1]   : =0, ADC    is unsupported;
        #             =1, ADC    is supported;
        #  bit[2]   : =0, VDAC   is unsupported;
        #             =1, VDAC   is supported;
        #  bit[3]   : =0, IDAC   is unsupported;
        #             =1, IDAC   is supported;
        #  bit[4]   : =0, I2CM   is unsupported;
        #             =1, I2CM   is supported;
        #  bit[5]   : =0, MDIOM  is unsupported;
        #             =1, MDIOM  is supported;
        #  bit[6]   : =0, SPIM   is unsupported;
        #             =1, SPIM   is supported;
        #  bit[7]   : =0, MEMORY is unsupported;
        #             =1, MEMORY is supported;
        #  bit[8]   : =0, EEPROM is unsupported;
        #             =1, EEPROM is supported;
        #  bit[29-7]: Reserved;
        #  bit[30]  : =0, stderr log is unsupported;
        #             =1, stderr log is supported;
        #  bit[31]  : =0, maximum buffer length: 0x20;
        #             =1, maximum buffer length: 0x80;
        stat = [False, True]
        self.gpio   = stat[ReadBit(vOption,  0)]
        self.adc    = stat[ReadBit(vOption,  1)]
        self.vdac   = stat[ReadBit(vOption,  2)]
        self.idac   = stat[ReadBit(vOption,  3)]
        self.i2cm   = stat[ReadBit(vOption,  4)]
        self.mdiom  = stat[ReadBit(vOption,  5)]
        self.spim   = stat[ReadBit(vOption,  6)]
        self.mem    = stat[ReadBit(vOption,  7)]
        self.eeprom = stat[ReadBit(vOption,  8)]
        self.stderr = stat[ReadBit(vOption, 30)]
        self.bufLen = (0x20,0x80)[ReadBit(vOption, 31)]


class RDI(object):
    'RDI related API'

    def __init__(self, vInterface, vDutAddr=0xA0, vCellBitWidth=8, bCMIS=False):
        'RDI Init'

        self._if           = vInterface
        self._dutAddr      = vDutAddr
        self._cellBitWidth = vCellBitWidth
        self._cmis         = bCMIS

        if not self._if.Probe(self._dutAddr):
            raise Exception('DUT [%X] can\'t be probed!' % self._dutAddr)

        self.Connect()

    def calcDataLen(self, vBitWidth):
        'Calculate Data Length, in current RDI environment'

        return math.ceil(vBitWidth/self._cellBitWidth)

    def listToUint(self, vList):
        return ListToUint(vList, self._cellBitWidth)

    def uintToList(self, vData, vDataWidth):
        return UintToList(vData, vDataWidth, self._cellBitWidth)

    def Read(self, vOffset, vLen=1):
        'RDI Read'
        return self._if.Read(self._dutAddr, vOffset, vLen)

    def Write(self, vOffset, aBuf):
        'RDI Write'

        self._if.Write(self._dutAddr, vOffset, aBuf)

    def EnterPwd(self, vPwd):
        'RDI Enter Password'

        vOffset = (0x7B,0x7A)[self._cmis]
        self.Write(vOffset, UintToList(vPwd))
        time.sleep(0.01)

    def GetPwdLevel(self):
        'RDI Get Password Level'

        vOffset = (0x7E,0x7D)[self._cmis]
        vPwdLevel = self.Read(vOffset)
        if vPwdLevel == PWD_LVL.INVALID:
            # non-vendor mode, switch to vendor mode
            self.EnterPwd(PWD.VENDOR)
            vPwdLevel = self.Read(vOffset)
        return vPwdLevel

    def SwitchPage(self, vPage):
        'RDI Switch Page'

        if self._cmis:
            if ListToUint(self.Read(0x7E,2)) != vPage:
                self.Write(0x7E, UintToList(vPage,16))
                time.sleep(0.01)
        else:
            if self.Read(0x7F) != vPage:
                self.Write(0x7F, [vPage])
            time.sleep(0.01)

    def Connect(self):
        'Connect to RDI'

        if self.GetPwdLevel() != PWD_LVL.DIAG:
            # Enter diagnostic level
            self.EnterPwd(PWD.FACTORY)
            self.EnterPwd(PWD.DIAG)
            if self.GetPwdLevel() != 0x10:
                vt = VT()
                vt.Write('\n ')
                vt.Write(' [WARNING] Connect to RDI Failed! ', bHighlight='RED')
                vt.Write('\n')

                self._dutOption = DUT_OPT(0)
                return

        # get DUT reported options
        self._dutOption = self.SYS_GetDutOption()

    def Disconnect(self):
        'Disconnect from RDI'

        # enter factory level
        self.EnterPwd(PWD.FACTORY)

    def execCmd(self, vCmd, aInBuf, vOutBufLen):
        # switch page
        self.SwitchPage(0xFE)

        # set input parameters
        self.Write(0x81, aInBuf)

        # set command
        self.Write(0x80, vCmd)

        # make sure command is done
        vTimeStart = time.time()
        while True:
            vReply = self.Read(0x80)
            if (vReply&0xFF) == 0xAA:
                # RDI connection lost, re-connect
                self.Connect()
                self.Write(0x81, aInBuf)
                self.Write(0x80, vCmd)
            elif vReply == vCmd:
                # command is not started to execute
                if time.time() - vTimeStart >= RDI_TIMEOUT:
                    self.Write(0x80, 0xFF)
                    raise AssertionError('Command [%.2X] Execute Timeout!' % vCmd)
            elif vReply == 0xFE:
                # command executing
                continue
            elif vReply == 0xFD:
                if vOutBufLen <= 0:
                    return None
                elif vOutBufLen == 1:
                    return [self.Read(0x81)]
                else:
                    return self.Read(0x81, vOutBufLen)
            elif vReply == 0xFB:
                raise AssertionError('Invalid Command [%.2X]!' % vCmd)
            elif vReply == 0xFC:
                raise AssertionError('Command [%.2X] Execute Failed!' % vCmd)
            elif vReply == 0xFF:
                raise AssertionError('Invalid Reply-Idle for Command [%.2X]!' % vCmd)
            else:
                raise AssertionError('Invalid Reply [%.2X] for Command [%.2X]!' % (vReply,vCmd))

    def MEM_Read(self, vAddr, vBitWidth):
        'Read Memory'

        aCmdTable = {
             8: 0x40,
            16: 0x41,
            32: 0x42,
        }

        vDataLen = self.calcDataLen(vBitWidth)
        vCmd     = aCmdTable[vBitWidth]
        aInBuf   = self.uintToList(vAddr,32)
        aOutBuf = self.execCmd(vCmd, aInBuf, len(aInBuf)+vDataLen)
        return self.listToUint(aOutBuf[len(aInBuf):])

    def MEM_Write(self, vAddr, vData, vBitWidth):
        'Write Memory'

        aCmdTable = {
             8: 0x43,
            16: 0x44,
            32: 0x45,
        }

        vDataLen = self.calcDataLen(vBitWidth)
        vCmd     = aCmdTable[vBitWidth]
        aInBuf   = (self.uintToList(vAddr,32) +
                    self.uintToList(vData,vBitWidth))
        self.execCmd(vCmd, aInBuf, 0)

    def GPIO_GetCfg(self):
        'GPIO Get Config'

        aInBuf = [0,0,0]
        aOutBuf = self.execCmd(0x00, aInBuf, 3)
        return aOutBuf

    def GPIO_Read(self, vPort):
        'GPIO Read (Port) Value'

        (vPortMax,vBitMax,vPortAbbr) = self.GPIO_GetCfg()
        vDataLen = self.calcDataLen(vBitMax)

        aInBuf = [vPort]
        aOutBuf = self.execCmd(0x01, aInBuf, 1+vDataLen)

        return self.listToUint(aOutBuf[1:])

    def GPIO_Write(self, vPort, vData, vMask):
        'GPIO Write (Port) Value'

        (vMaxPort,vPortWidth,vPortAbbr) = self.GPIO_GetCfg()
        vDataLen = self.calcDataLen(vPortWidth)

        aInBuf = [vPort] + self.uintToList(vData,vPortWidth) + self.uintToList(vMask,vPortWidth)
        self.execCmd(0x02, aInBuf, 0)

    def ADC_GetCfg(self):
        'ADC Get Config'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [0,0] + [0 for i in range(vDataLen)]
        aOutBuf = self.execCmd(0x10, aInBuf, 2+vDataLen)

        return aOutBuf[:2] + [self.listToUint(aOutBuf[2:])]

    def ADC_Read(self, vChannel):
        'ADC Read (Channel) Channel Value'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [vChannel]
        aOutBuf = self.execCmd(0x11, aInBuf, 1+vDataLen)

        return self.listToUint(aOutBuf[1:])

    def VDAC_GetCfg(self):
        'VDAC Get Config'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [0,0] + [0 for i in range(vDataLen)]
        aOutBuf = self.execCmd(0x20, aInBuf, 2+vDataLen)

        return aOutBuf[:2] + [self.listToUint(aOutBuf[2:])]

    def VDAC_Read(self, vChannel):
        'VDAC Read (Channel) Value'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [vChannel]
        aOutBuf = self.execCmd(0x21, aInBuf, 1+vDataLen)

        return self.listToUint(aOutBuf[1:])

    def VDAC_Write(self, vChannel, vData):
        'VDAC Write (Channel) Value'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [vChannel] + self.uintToList(vData,vDataWidth)
        self.execCmd(0x22, aInBuf, 0)

    def IDAC_GetCfg(self):
        'IDAC Get Config'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [0,0] + [0 for i in range(vDataLen)]
        aOutBuf = self.execCmd(0x30, aInBuf, 2+vDataLen)

        return aOutBuf[:2] + [self.listToUint(aOutBuf[2:])]

    def IDAC_Read(self, vChannel):
        'IDAC Read (Channel) Value'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [vChannel]
        aOutBuf = self.execCmd(0x31, aInBuf, 1+vDataLen)

        return self.listToUint(aOutBuf[1:])

    def IDAC_Write(self, vChannel, vData):
        'IDAC Write (Channel) Value'

        vDataWidth = 16
        vDataLen   = self.calcDataLen(vDataWidth)

        aInBuf = [vChannel] + self.uintToList(vData,vDataWidth)
        self.execCmd(0x32, aInBuf, 0)

    def I2CM_GetCfg(self):
        'I2CM Get Config'

        aInBuf = [0]
        aOutBuf = self.execCmd(0x80, aInBuf, 1)

        return aOutBuf

    def I2CM_Stream(self, vAddr, aWriteBuf, vReadLen, vAddrWidth=16):
        'I2CM Send Write/Read Stream'
        if ((len(aWriteBuf) >= self._dutOption.bufLen)
                or (vReadLen >= self._dutOption.bufLen)
                or (len(aWriteBuf)+vReadLen > self._dutOption.bufLen-4)):
            raise Exception('I2CM Stream Length Overflow!')

        aInBuf   = self.uintToList(vAddr, vAddrWidth)
        aInBuf  += [len(aWriteBuf), vReadLen]
        vHeadLen = len(aInBuf)
        aInBuf  += aWriteBuf
        aOutBuf  = self.execCmd(0x81, aInBuf, vHeadLen+len(aWriteBuf)+vReadLen)
        return aOutBuf[vHeadLen+len(aWriteBuf):]

    def MDIOM_Read(self, vAddr, vOffset, vReadLen):
        'MDIOM Read Word(s)'

        # cmd/reply: 1cell
        # address  : 16bit
        # offset   : 16bit
        # length   : 8bit
        vDataBitWidth  = 16
        vDataCellWidth = math.ceil(vDataBitWidth/self._cellBitWidth)
        vDataBufMax    = math.ceil((self._dutOption.bufLen-(1+self.calcDataLen(16)+self.calcDataLen(16)+self.calcDataLen(8))) / vDataCellWidth)
        if vReadLen > vDataBufMax:
            raise Exception('MDIOM Read Length Overflow!')

        aInBuf = (self.uintToList(vAddr,16) +
                  self.uintToList(vOffset,16) +
                  self.uintToList(vReadLen,8))
        aDataBuf = self.execCmd(0x91, aInBuf, len(aInBuf)+vReadLen*vDataCellWidth)[len(aInBuf):]

        # convert raw data format to 16bit MDIO data format
        aOutBuf = []
        for i in range(vReadLen):
            aOutBuf.append(self.listToUint(aDataBuf[(i+0)*vDataCellWidth : (i+1)*vDataCellWidth]))

        return aOutBuf

    def MDIOM_Write(self, vAddr, vOffset, aWriteBuf):
        'MDIOM Write Word(s)'

        # cmd/reply: 1cell
        # address  : 16bit
        # offset   : 16bit
        # length   : 8bit
        vDataBitWidth  = 16
        vDataCellWidth = math.ceil(vDataBitWidth/self._cellBitWidth)
        vDataBufMax    = math.ceil((self._dutOption.bufLen-(1+self.calcDataLen(16)+self.calcDataLen(16)+self.calcDataLen(8))) / vDataCellWidth)
        if len(aWriteBuf) > vDataBufMax:
            raise Exception('MDIOM Write Length Overflow!')

        aInBuf = (self.uintToList(vAddr,16) +
                  self.uintToList(vOffset,16) +
                  self.uintToList(len(aWriteBuf),8))

        # convert 16bit MDIO data format to raw data format
        for i in range(len(aWriteBuf)):
            aInBuf += self.uintToList(aWriteBuf[i],vDataBitWidth)

        self.execCmd(0x92, aInBuf, 0)

    def SPIM_GetCfg(self):
        'SPIM Get Config'

        aInBuf = [0]
        aOutBuf = self.execCmd(0xA1, aInBuf, 1)

        return aOutBuf[0]

    def SPIM_Stream(self, vBusId, aWriteBuf, vReadLen):
        'SPIM Send Write/Read Stream'

        if ((len(aWriteBuf) >= self._dutOption.bufLen)
                or (vReadLen >= self._dutOption.bufLen)
                or (len(aWriteBuf)+vReadLen > self._dutOption.bufLen-3)):
            raise Exception('SPIM Stream Length Overflow!')

        aInBuf   = [vBusId, len(aWriteBuf), vReadLen]
        vHeadLen = len(aInBuf)
        aInBuf  += aWriteBuf
        aOutBuf  = self.execCmd(0xA1, aInBuf, vHeadLen+len(aWriteBuf)+vReadLen)
        return aOutBuf[vHeadLen+len(aWriteBuf):]

    def EEPROM_GetCfg(self):
        'EEPROM Get Config'

        # maximum support 4 EEPROM
        vEepromCountMax = 4
        aOutBuf = self.execCmd(0xB1, [], 1+self.calcDataLen(32)*vEepromCountMax)

        vEepromCount = aOutBuf[0]
        aEepromSize  = []
        for i in range(vEepromCount):
            aTmpBuf = aOutBuf[1+(i+0)*self.calcDataLen(32) : 1+(i+1)*self.calcDataLen(32)]
            aEepromSize.append(self.listToUint(aTmpBuf))

        return (vEepromCount, aEepromSize)

    def EEPROM_Open(self, vId):
        'Open Path for EEPROM Accessing'

        aInBuf = [vId]
        self.execCmd(0xB2, aInBuf, 0)

    def EEPROM_Close(self, vId):
        'Close Path for EEPROM Accessing'

        aInBuf = [vId]
        self.execCmd(0xB3, aInBuf, 0)

    def EEPROM_Read(self, vAddr, vReadLen):
        'EEPROM Read Byte(s)'

        # cmd/reply: 1cell
        # address  : 32bit
        # length   : 8bit
        vDataBitWidth  = 8
        vDataCellWidth = math.ceil(vDataBitWidth/self._cellBitWidth)
        vDataBufMax    = math.ceil((self._dutOption.bufLen-(1+self.calcDataLen(32)+self.calcDataLen(8))) / vDataCellWidth)
        if vReadLen > vDataBufMax:
            raise Exception('EEPROM Read Length Overflow!')

        aInBuf = self.uintToList(vAddr,32) + self.uintToList(vReadLen,8)
        aDataBuf = self.execCmd(0xB4, aInBuf, len(aInBuf)+vReadLen*vDataCellWidth)[len(aInBuf):]

        return aDataBuf

    def EEPROM_Write(self, vAddr, aWriteBuf):
        'EEPROM Write Byte(s)'

        # cmd/reply: 1cell
        # address  : 32bit
        # length   : 8bit
        vDataBitWidth  = 8
        vDataCellWidth = math.ceil(vDataBitWidth/self._cellBitWidth)
        vDataBufMax    = math.ceil((self._dutOption.bufLen-(1+self.calcDataLen(32)+self.calcDataLen(8))) / vDataCellWidth)
        if len(aWriteBuf) > vDataBufMax:
            raise Exception('EEPROM Write Length Overflow!')

        aInBuf = self.uintToList(vAddr,32) + [len(aWriteBuf)&0xFF] + aWriteBuf
        self.execCmd(0xB5, aInBuf, 0)

    def UDF_Cmd(self, vUdfId, aWriteBuf, vReadLen):   # 用户自定义指令
        'User-Defined Command(s)'

        if ((len(aWriteBuf) >= self._dutOption.bufLen)
                or (vReadLen >= self._dutOption.bufLen)):
            raise Exception('UDF Command ID [%.2X] Length Overflow!' % vUdfId)

        return self.execCmd(0xE0+vUdfId, aWriteBuf, vReadLen)

    def SYS_StderrPop(self):
        'System Stderr Pop'

        if not self._dutOption.stderr:
            return ''

        aInBuf = []
        try:
            aOutBuf = self.execCmd(0xF0, aInBuf, self._dutOption.bufLen-1)
        except:
            self._dutOption.stderr = False
            return ''

        if (aOutBuf[0]>>8) == 0x00:
            # legacy log format
            return ToAscii(aOutBuf)
        else:
            # new log format
            return ToAscii(aOutBuf, vWidth=self._cellBitWidth)

    def SYS_GetCocpuList(self):
        'System Get CoCPU List'

        try:
            aInBuf = [0x00]
            aOutBuf = self.execCmd(0xF2, aInBuf, self._dutOption.bufLen-1)
            vCocpuAddrMode = ReadBit(aOutBuf[0], 7)
            vCocpuCount    = aOutBuf[0] & 0x7F
            if vCocpuCount == 0:
                return []

            if vCocpuAddrMode == 0:
                # 8bit CoCPU address mode (legacy)
                return aOutBuf[1:1+vCocpuCount]
            else:
                # 16bit CoCPU address mode
                if self._cellBitWidth == 8:
                    aCoCPU = []
                    for i in range(vCocpuCount):
                        vAddr = ((aOutBuf[1+i*2+0])<<8) | ((aOutBuf[1+i*2+1])<<0)
                        aCoCPU.append(vAddr)
                    return aCoCPU
                else:
                    return aOutBuf[1:1+vCocpuCount]
        except:
            return []

    def SYS_GetDutOption(self):
        'System Get DUT Reported Option'

        # get DUT reported option
        try:
            aInBuf = [0x00,0x00,0x00,0x00]
            vOption = self.listToUint(self.execCmd(0xF8, aInBuf, self.calcDataLen(32)))
        except:
            # legacy products

            # DUT option is unavailable,
            #  assume GPIO/ADC/VDAC/IDAC/I2CM/MDIOM/stderr are all supported.
            vOption = 0x4000003F

            # try to read DUT reported maximum buffer length
            try:
                aOutBuf = self.execCmd(0xF1, [], 1)
                if aOutBuf[0] == 0x80:
                    vOption = WriteBit(vOption, 31, 1)
            except:
                pass

        return DUT_OPT(vOption)


class MEM(object):
    'RDI-MEM related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.mem

    def Read(self, vAddr, vBitWidth=8):
        'Memory: Read Register Value'

        return self._rdi.MEM_Read(vAddr, vBitWidth)

    def Write(self, vAddr, vVal, vBitWidth=8):
        'Memory: Write Register Value'

        self._rdi.MEM_Write(vAddr, vVal, vBitWidth)


class GPIO(object):
    'RDI-GPIO related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.gpio

    def GetConfig(self):
        'GPIO: Get Config'

        return self._rdi.GPIO_GetCfg()

    def ReadPort(self, vPort):
        'GPIO: Read IO Port Value'

        return self._rdi.GPIO_Read(vPort)

    def WritePort(self, vPort, vVal, vMask=0xFFFFFFFF):
        'GPIO: Write IO Port Value'

        self._rdi.GPIO_Write(vPort, vVal, vMask)

    def ReadPin(self, vPort, vBit):
        'GPIO: Read IO Pin Value'

        return (self.ReadPort(vPort) >> vBit) & 0x1

    def WritePin(self, vPort, vBit, vVal):
        'GPIO: Write IO Pin Value'

        vPortVal = self.ReadPort(vPort)
        vNewPortVal = (vPortVal&~(1<<vBit)) | (vVal<<vBit)
        self.WritePort(vPort, vNewPortVal, (1<<vBit))


class ADC(object):
    'RDI-ADC related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def IsAvailable(self):   #
        'Memory: Check whether this feature is supported by DUT'
        # 内存：检查DUT是否支持此功能

        return self._rdi._dutOption.adc

    def GetConfig(self):
        'ADC: Get Config'

        return self._rdi.ADC_GetCfg()

    def Read(self, vChannel):
        'ADC: Read Channel Value'

        return self._rdi.ADC_Read(vChannel)


class VDAC(object):
    'RDI-VDAC related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.vdac

    def GetConfig(self):
        'VDAC: Get Config'

        return self._rdi.VDAC_GetCfg()

    def Read(self, vChannel):
        'VDAC: Read Channel Value'
        
        return self._rdi.VDAC_Read(vChannel)

    def Write(self, vChannel, vVal):
        'VDAC: Write Channel Value'

        self._rdi.VDAC_Write(vChannel, vVal)


class IDAC(object):
    'RDI-IDAC related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.idac

    def GetConfig(self):
        'IDAC: Get Config'

        return self._rdi.IDAC_GetCfg()

    def Read(self, vChannel):
        'IDAC: Read Channel Value'

        return self._rdi.IDAC_Read(vChannel)

    def Write(self, vChannel, vVal):
        'IDAC: Write Channel Value'

        self._rdi.IDAC_Write(vChannel, vVal)


class I2CM(object):
    'RDI-I2CM related API'

    def __init__(self, vRDI):
        # Instrument Key
        self.InstrumentKey = 'I2CM-RDI-I2CM'

        self._rdi = vRDI

        self._data_BufLenMax = self._rdi._dutOption.bufLen-5

        self._addr_16bitMode = True
        try:
            self.IsAvailable()
        except:
            pass

    def IsAvailable(self):
        'I2CM: Check whether this feature is supported by DUT'

        if self._rdi._dutOption.i2cm:
            self.GetConfig()
            return True
        else:
            return False

    def GetConfig(self):
        'I2CM: Get Config'

        try:
            self._maxCH = self._rdi.I2CM_GetCfg()[0]
        except AssertionError:
            # legacy mode, support maximum 2 channel
            self._maxCH = 2
            self._addr_16bitMode = False

        return self._maxCH

    def Stream(self, vAddr, aWriteBuf, vReadLen):
        'I2CM: Send Write/Read Stream'

        if self._addr_16bitMode:
            # address width: 16bit
            vAddrWidth = 16
        else:
            # address width: 8bit
            vAddr = ((vAddr>>8)&0xFF) | ((vAddr>>0)&0xFF)
            vAddrWidth = 8

        return self._rdi.I2CM_Stream(vAddr, aWriteBuf, vReadLen, vAddrWidth)

    def Probe(self, vAddr):
        'I2CM: Probe Slave'

        try:
            self.Stream(vAddr, [], 0)
            return True
        except AssertionError:
            return False

    def Read(self, vAddr, vOffset, vReadLen=1):
        'I2CM: Read Byte(s)'

        vReadCount = vReadLen

        readBuf = []
        if vOffset is None:
            while vReadLen != 0:
                readLen   = min(vReadLen, self._data_BufLenMax)
                readBuf  += self.Stream(vAddr, [], readLen)
                vReadLen -= readLen
        elif isinstance(vOffset, int):
            while vReadLen != 0:
                readLen   = min(vReadLen, self._data_BufLenMax-1)
                readBuf  += self.Stream(vAddr, [vOffset&0xFF], readLen)
                vReadLen -= readLen
                vOffset  += readLen
        elif isinstance(vOffset, list):
            offset = 0
            for i in vOffset:
                offset = (offset<<8) | (i&0xFF)
            while vReadLen != 0:
                aOffset = []
                for i in range(len(vOffset)):
                    aOffset.append((offset>>((len(vOffset)-1-i)*8))&0xFF)
                readLen   = min(vReadLen, self._data_BufLenMax-len(vOffset))
                readBuf += self.Stream(vAddr, aOffset, readLen)
                vReadLen -= readLen
                offset   += readLen
        else:
            raise Exception('Unsupported I2CM Parameters!')

        if vReadCount == 1:
            return int(readBuf[0])
        else:
            return readBuf

    def Write(self, vAddr, vOffset, aWriteBuf, bAckpolling=False):
        'I2CM: Write Byte(s)'

        aWriteBuf = ToList(aWriteBuf)

        if vOffset is None:
            while aWriteBuf != []:
                writeLen  = min(len(aWriteBuf), self._data_BufLenMax)
                writeBuf  = aWriteBuf[:writeLen]
                self.Stream(vAddr, writeBuf, 0)
                if bAckpolling:
                    while not self.Probe(vAddr):
                        pass
                aWriteBuf = aWriteBuf[writeLen:]
        elif isinstance(vOffset, int):
            while aWriteBuf != []:
                writeLen  = min(len(aWriteBuf), self._data_BufLenMax-1)
                writeBuf  = [vOffset&0xFF] + aWriteBuf[:writeLen]
                self.Stream(vAddr, writeBuf, 0)
                if bAckpolling:
                    while not self.Probe(vAddr):
                        pass
                aWriteBuf = aWriteBuf[writeLen:]
                vOffset  += writeLen
        elif isinstance(vOffset, list):
            offset = 0
            for i in vOffset:
                offset = (offset<<8) | (i&0xFF)
            while aWriteBuf != []:
                aOffset = []
                for i in range(len(vOffset)):
                    aOffset.append((offset>>((len(vOffset)-1-i)*8))&0xFF)
                writeLen  = min(len(aWriteBuf), self._data_BufLenMax-len(vOffset))
                writeBuf  = aOffset + aWriteBuf[:writeLen]
                self.Stream(vAddr, writeBuf, 0)
                if bAckpolling:
                    while not self.Probe(vAddr):
                        pass
                aWriteBuf = aWriteBuf[writeLen:]
                offset   += writeLen
        else:
            raise Exception('Unsupported I2CM Parameters!')

    def ReadBit(self, vAddr, vOffset, vBit, vBitLen=1):
        'I2CM Read Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        'I2CM Write Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vAddr, vOffset, vTmpData)


class MDIOM(object):
    'RDI-MDIOM related API'

    def __init__(self, vRDI, vCellWidth=2):
        # Instrument Key
        self.InstrumentKey = 'I2CM-RDI-MDIOM'

        self._rdi = vRDI

        self._cellWidth      = vCellWidth
        self._data_BufLenMax = self._rdi._dutOption.bufLen-(1+vCellWidth*2+1)

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.mdiom

    def Probe(self, vAddr):
        'MDIOM: Probe Slave'

        try:
            self._rdi.MDIOM_Read(vAddr, 0x8000, 1)
            return True
        except AssertionError:
            return False

    def Read(self, vAddr, vOffset, vReadLen=1):
        'MDIOM: Read Word(s)'

        vReadCount = vReadLen

        readBuf = []
        while vReadLen != 0:
            readLen   = min(vReadLen, self._data_BufLenMax/self._cellWidth)
            readBuf  += self._rdi.MDIOM_Read(vAddr, vOffset, readLen)
            vReadLen -= readLen
            vOffset  += readLen

        if vReadCount == 1:
            return int(readBuf[0])
        else:
            return readBuf

    def Write(self, vAddr, vOffset, aWriteBuf=[]):
        'MDIOM: Write Word(s)'

        aWriteBuf = ToList(aWriteBuf)

        while aWriteBuf != []:
            writeLen  = min(len(aWriteBuf), self._data_BufLenMax/self._cellWidth)
            writeBuf  = aWriteBuf[:writeLen]
            self._rdi.MDIOM_Write(vAddr, vOffset, writeBuf)
            aWriteBuf = aWriteBuf[writeLen:]
            vOffset  += writeLen

    def ReadBit(self, vAddr, vOffset, vBit, vBitLen=1):
        'MDIOM Read Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        'MDIOM Write Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vAddr, vOffset, vTmpData)


class SPIM(object):
    'RDI-SPIM related API'

    def __init__(self, vRDI):
        # Instrument Key
        self.InstrumentKey = 'I2CM-RDI-SPIM'

        self._rdi = vRDI

        self._data_BufLenMax = self._rdi._dutOption.bufLen-2

    def IsAvailable(self):
        'Memory: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.spim

    def GetConfig(self):
        'SPIM: Get Config'

        return self._rdi.SPIM_GetCfg()

    def Stream(self, vBusId, aWriteBuf, vReadLen):
        'SPIM: Send Write/Read Stream'

        return self._rdi.SPIM_Stream(vBusId, aWriteBuf, vReadLen)


class EEPROM(object):
    'RDI-EEPROM related API'

    def __init__(self, vRDI):
        # Instrument Key
        self.InstrumentKey = 'I2CM-RDI-EEPROM'

        self._rdi = vRDI

        if self._rdi._dutOption.bufLen == 0x20:
            self._data_BufLenMax = 0x10
        else:
            self._data_BufLenMax = 0x40

    def IsAvailable(self):
        'EEPROM: Check whether this feature is supported by DUT'

        return self._rdi._dutOption.eeprom

    def GetConfig(self):
        'EEPROM: Get Config'

        return self._rdi.EEPROM_GetCfg()

    def Open(self, vId):
        'EEPROM: Open Path for Accessing'

        self._rdi.EEPROM_Open(vId)

    def Close(self, vId):
        'EEPROM: Close Path for Accessing'

        self._rdi.EEPROM_Close(vId)

    def Read(self, vAddr, vReadLen=1, fCallback=None):
        'EEPROM: Read Byte(s)'

        vTotalLen = vReadLen

        aBuf = []
        while vReadLen != 0:
            # calculate data content length
            vDataLen = min(vReadLen, self._data_BufLenMax)

            # read data content
            aBuf  += self._rdi.EEPROM_Read(vAddr, vDataLen)

            # handle callback
            if fCallback:
                fCallback(len(aBuf)*100/vTotalLen)

            # prepare for next accessing
            vAddr    += vDataLen
            vReadLen -= vDataLen

        if vTotalLen == 1:
            return int(aBuf[0])
        else:
            return aBuf

    def Write(self, vAddr, aBuf, fCallback=None):
        'EEPROM: Write Byte(s)'

        aBuf = ToList(aBuf)
        vTotalLen = len(aBuf)

        while aBuf != []:
            # calculate data content length
            vDataLen = min(len(aBuf), self._data_BufLenMax)

            # prepare data content
            aWriteBuf = aBuf[:vDataLen]

            # write data content
            self._rdi.EEPROM_Write(vAddr, aWriteBuf)

            # handle callback
            if fCallback:
                fCallback((vTotalLen-len(aBuf))*100/vTotalLen)

            # prepare for next accessing
            vAddr += vDataLen
            aBuf   = aBuf[vDataLen:]


class UDF(object):
    'RDI-UDF related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

        self._data_BufLenMax = self._rdi._dutOption.bufLen-1

    

    def UDF(self, vUdfId, aWriteBuf, vReadLen):   # 用户定义函数
        'UDF: Execute UDF Command'

        try:
            aReadBuf = self._rdi.UDF_Cmd(vUdfId, aWriteBuf, vReadLen)
            bSuccess = True
        except AssertionError:
            bSuccess = False
            aReadBuf = []

        return (bSuccess, aReadBuf)


class SYS(object):
    'RDI-SYS related API'

    def __init__(self, vRDI):
        self._rdi = vRDI

    def StderrPop(self):
        'Pop Stderr Log'

        sStderr = ''
        while True:
            sPop = self._rdi.SYS_StderrPop()
            if sPop == '':
                break
            sStderr += sPop

        return sStderr

    def GetCocpuList(self):
        'Get CoCPU List'

        return self._rdi.SYS_GetCocpuList()
