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
 *    DUT-Interface library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys
import time
from common.converter  import *
from common.utility    import *
from common.httpclient import *

# DUT password related
class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

# DUT password level related
class PWD_LVL(object):
    NORMAL  = 0x00
    UserRO  = 0x01
    UserRW  = 0x02
    OEM     = 0x04
    FACTORY = 0x08
    DIAG    = 0x10

    INVALID = 0x00


class PROJECT_CMD(object):
    def preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen, sName, bSFP=False):
        self._name         = sName
        self._dutAddr      = vDutAddr
        self._writeDelayMs = vWriteDelayMs
        self._writeMaxLen  = vWriteMaxLen
        self._bSFP         = bSFP

        global _g_name,_g_dutAddr,_g_writeDelayMs,_g_writeMaxLen,_g_bSFP
        _g_name         = sName
        _g_dutAddr      = vDutAddr
        _g_writeDelayMs = vWriteDelayMs
        _g_writeMaxLen  = vWriteMaxLen
        _g_bSFP         = bSFP

        # refresh DUT information
        self.refreshInfo()
        # init for log related
        self._logDir = '%s/%s/%s_%s/' % (os.environ.get('LOG_DIR'),
                                         self._fwId,
                                         self._vendorPN,
                                         self._vendorSN)
        self._logFile = None

        # show DUT information
        if self._bridgeName is None:
            self.ShowInfo(False)

    def refreshInfo(self):
        # refresh DUT information
        self.EnterPwd(PWD.FACTORY)
        self._vendorName = self.GetVendorName()
        self._vendorPN   = self.GetVendorPN()
        self._vendorSN   = self.GetVendorSN()
        self._dateCode   = self.GetDateCode()
        self._fwId       = self.GetFwId()
        self._fwVersion  = self.GetFwVersion()

    def ShowInfo(self, bRefresh=True):
        if bRefresh:
            # refresh DUT information
            self.refreshInfo()

        # display DUT information
        self.Printf('\n')
        self.Printf(' ============= DUT Information ==============\n'        , bHighlight='cyan')
        self.Printf('  -> Vendor Name     : %-16s\n' % self._vendorName      , bHighlight='cyan')
        self.Printf('  -> Vendor PN       : %-16s\n' % self._vendorPN        , bHighlight='cyan')
        self.Printf('  -> Vendor SN       : %-16s\n' % self._vendorSN        , bHighlight='cyan')
        self.Printf('  -> Date   Code     : %-16s\n' % self._dateCode        , bHighlight='cyan')
        self.Printf('  -> Firmware Version: %-20s\n' % self._fwVersion       , bHighlight='cyan')
        self.Printf('  -> State Machine   : %-20s\n' % self.GetStateMachine(), bHighlight='cyan')
        self.Printf(' ============================================\n'        , bHighlight='cyan')
        self.Printf('\n')

        # check whether there is new firmware available
        with HttpClient() as httpClient:
            fwRevList = httpClient.List('/release/firmware/'+self._fwId)
            if len(fwRevList) != 0:
                fwRevLatest = self._fwId + '-' + fwRevList[-1]
                if fwRevLatest > self._fwVersion:
                    self.Printf(' ')
                    self.Printf(' [WARNING] New Firmware Available: '+fwRevLatest+' \n', bHighlight='RED')
                    self.Printf('\n')

    def ReadKey(self, waitTimeMs=None):
        '''
            Read User Input Key.
             <waitTimeMs>: =0,    wait forever;
                           =None, no wait;               (return -1 for no key input)
                           >0,    wait millisecond time; (return -1 for no key input)
        '''
        return self._vt.ReadKey(waitTimeMs)

    def ReadLine(self, sMsg=None, bHighlight=False):
        return self._vt.ReadLine(sMsg, bHighlight)

    def LogStart(self, fileNameHead=''):
        # make sure last log file is ended
        self.LogEnd()

        # create log directory
        if not os.path.exists(self._logDir):
            os.makedirs(self._logDir)

        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        logFileName = self._logDir + fileNameHead + sTime + '.log'
        self._logFile = open(logFileName, 'w')
        self._logFile.write('=========== Start Time: %s ===========\n' % sTime)
        self._logFile.write('DUT Information:\n')
        self._logFile.write(' -> Vendor Name     : %s\n' % self.GetVendorName())
        self._logFile.write(' -> Vendor PN       : %s\n' % self.GetVendorPN())
        self._logFile.write(' -> Vendor SN       : %s\n' % self.GetVendorSN())
        self._logFile.write(' -> Date   Code     : %s\n' % self.GetDateCode())
        self._logFile.write(' -> Firmware Version: %s\n' % self.GetFwVersion())
        self._logFile.write(' -> State Machine   : %s\n' % self.GetStateMachine())
        self._logFile.flush()

        self._vt.Write('\nLog File: "%s"' % logFileName)
        self._vt.Write('\nLog Started Time: %s.\n' % sTime)

    def LogRecord(self, sMsg):
        try:
            if self._logFile:
                self._logFile.write(sMsg)
                self._logFile.flush()
        except:
            pass

    def LogEnd(self):
        if self._logFile:
            sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
            self._logFile.write('\n=========== End Time: %s ===========\n' % sTime)
            self._logFile.flush()
            self._logFile = None
            self._vt.Write('\nLog End Time: %s\n' % sTime)

    def probe(self, vAddr):
        # empty API, need to be implemented within inherited class
        return False

    def read(self, vAddr, vOffset, vLen=1):
        # empty API, need to be implemented within inherited class
        return 0

    def write(self, vAddr, vOffset, aBuf=[]):
        # empty API, need to be implemented within inherited class
        pass

    def readBit(self, vAddr, vOffset, vBit, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.read(vAddr,vOffset)
        return ((vTmpData>>vBit) & vMask)

    def writeBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.read(vAddr,vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.write(vAddr, vOffset, vTmpData)

    def Read(self, vOffset, vLen=1):
        self._dutAddr =_g_dutAddr
        return self.read(self._dutAddr, vOffset, vLen)

    def Write(self, vOffset, aBuf=[]):
        self._dutAddr =_g_dutAddr
        return self.write(self._dutAddr, vOffset, aBuf)

    def Probe(self):
        return self.probe(self._dutAddr)

    def ReadBit(self, vOffset, vBit, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vOffset, vBit, vVal, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vOffset, vTmpData)

    def EnterPwd(self, vOffset, aPwd):
        self.Write(vOffset, aPwd)
        time.sleep(0.01)

    def GetPwdLevel(self, vOffset):
        vPwdLevel = self.Read(vOffset)
        if vPwdLevel == PWD_LVL.INVALID:
            # non-vendor mode, switch to vendor mode
            self.EnterPwd(PWD.VENDOR)
            vPwdLevel = self.Read(vOffset)
        return vPwdLevel

    def SwitchPage(self, vOffset, aPage):
        if isinstance(aPage, int):
            if self.Read(vOffset) == aPage:
                return
        else:
            if self.Read(vOffset,len(aPage)) == aPage:
                return
        self.Write(vOffset, aPage)
        time.sleep(0.01)

    def Reboot(self, vPwd):
        self.EnterPwd(vPwd)

    def GetFwVersion(self):
        self.SwitchPage(0xFF)
        return ToFwVersion(self.Read(0xF8,8))

    def GetFwId(self):
        return self.GetFwVersion()[:11]

    def GetStateMachine(self, vOffset):
        return ToStateMachine(self.Read(vOffset))

    def GetVendorName(self, vOffset):
        if self._bSFP:
            aBuf = self.read(self._dutAddr&0xFFFFFFFC,vOffset,0x10)
        else:
            aBuf = self.Read(vOffset,0x10)
        return ToAscii(aBuf).strip()

    def GetVendorPN(self, vOffset):
        if self._bSFP:
            aBuf = self.read(self._dutAddr&0xFFFFFFFC,vOffset,0x10)
        else:
            aBuf = self.Read(vOffset,0x10)
        return ToAscii(aBuf).strip()

    def GetVendorSN(self, vOffset):
        if self._bSFP:
            aBuf = self.read(self._dutAddr&0xFFFFFFFC,vOffset,0x10)
        else:
            aBuf = self.Read(vOffset,0x10)
        return ToAscii(aBuf).strip()

    def GetDateCode(self, vOffset):
        if self._bSFP:
            aBuf = self.read(self._dutAddr&0xFFFFFFFC,vOffset,0x8)
        else:
            aBuf = self.Read(vOffset,0x8)
        return ToAscii(aBuf).strip()

    def _strToList(self, sStr, vLen, vPadding=0x00):
        aBuf = [vPadding for i in range(vLen)]
        aTmp = ToList(sStr)
        for i in range(len(aTmp)):
            aBuf[i] = aTmp[i]
        return aBuf

    def SetVendorName(self, vOffset, sVN):
        aBuf = self._strToList(sVN,0x10)
        if self._bSFP:
            self.write(self._dutAddr&0xFFFFFFFC,vOffset,aBuf)
        else:
            self.Write(vOffset,aBuf)

    def SetVendorPN(self, vOffset, sPN):
        aBuf = self._strToList(sPN,0x10)
        if self._bSFP:
            self.write(self._dutAddr&0xFFFFFFFC,vOffset,aBuf)
        else:
            self.Write(vOffset,aBuf)

    def SetVendorSN(self, vOffset, sSN):
        # print("需要修改的SN长度 %s \n" % len(sSN), end="")
        # print("设定最大SN长度 %s \n" % 0x10, end="")
        aBuf = self._strToList(sSN,0x10)
        if self._bSFP:
            self.write(self._dutAddr&0xFFFFFFFC,vOffset,aBuf)
        else:
            self.Write(vOffset,aBuf)

    def SetDateCode(self, vOffset, sDate):
        aBuf = self._strToList(sDate,0x8)
        if self._bSFP:
            self.write(self._dutAddr&0xFFFFFFFC,vOffset,aBuf)
        else:
            self.Write(vOffset,aBuf)

    def do_reboot(self, args):
        'reboot --- Reboot DUT'

        self.Printf(' DUT Rebooting ... ')
        self.Reboot()
        self.Printf('Done.\n')

        # return True  : exit
        # return Others: don't exit
        return False
