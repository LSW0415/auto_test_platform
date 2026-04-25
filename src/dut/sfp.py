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
 *    DUT-SFPx library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import sys
import tempfile
from collections       import *
from common.converter  import *
from common.utility    import *
from common.httpclient import *
from common.memmap.accesser import ACCESSER as _ACCESS
from rdi.i2cm.cmd import RDI_CMD     as _RDI
from ._interface  import PROJECT_CMD as _DUT
import instrument
from instrument import i2cm


AUTO_MEMMAP_FILE_SUFFIX = '.rdi~'
_target_i2cm = None

class PROJECT_CMD(_DUT,_RDI,_ACCESS):
    def preloop(self,
                vDutAddr=0xA2, vWriteDelayMs=0, vWriteMaxLen=8,
                sName='DUT-SFP', sMemmap=None,
                vTotalHostLane=1, vTotalLineLane=1, bSFP=True, isReleaseVersion='Yes',memmapPath=None,memmapName=None):
        
        if self._bridgeName is not None:
            sName = self._bridgeName
        self._instrument = instrument.Instrument()
        self._i2cm       = i2cm.I2CM(self._instrument, vWriteDelayMs, vWriteMaxLen, sName)

        global _target_i2cm
        _target_i2cm = self._i2cm  
        

        # check whether DUT is CMIS-Compatible
        vAddr = vDutAddr
        if bSFP:
            vAddr &= 0xFFFFFFFC   # select 0xA0
        if self.read(vAddr,0x00) in [0x18,0x19,0x1A,0x1B,0x1E]:
            self._bCMIS = True
        else:
            self._bCMIS = False
        
        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen, sName, bSFP)
        _RDI.preloop(self, self._i2cm, vDutAddr, self._bCMIS)

        self_vDutAddr = vDutAddr
        self_vWriteDelayMs = vWriteDelayMs
        self_vWriteMaxLen = vWriteMaxLen
        self_sName = sName
        self_bSFP = bSFP
        self_i2cm = self._i2cm
        self_bCMIS = self._bCMIS
        device_thisdict = {
            "vDutAddr" : self_vDutAddr,
            "vWriteDelayMs" : self_vWriteDelayMs,
            "vWriteMaxLen" : self_vWriteMaxLen,
            "sName" : self_sName,
            "bSFP" : self_bSFP,
            "i2cm" : self_i2cm,
            "_bCMIS" : self_bCMIS,
        }

        # auto download the corresponding memmap into temp file,
		#  will be auto deleted after parsed.
        if sMemmap == None:
            with HttpClient() as httpClient:
                sLocalFile  = tempfile.mkdtemp()+AUTO_MEMMAP_FILE_SUFFIX   #生成一个临时文件
                if isReleaseVersion == 'No':
                    # print('测试版本自动化脚本')
                    getScriptDir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    memmapFilePath_str =  memmapPath + '/' + memmapName + '.xls'
                    # 路径拼接
                    localMemmapFilePath = os.path.join(getScriptDir,memmapFilePath_str)
                    sRemoteFile = localMemmapFilePath
                    sMemmap = sRemoteFile
                    # print(sRemoteFile)
                else:
                    # print('发行版本自动化脚本')
                    sRemoteFile = '/release/firmware/%s/%s/%s_Memmap.xls' % (self._fwId, self._fwVersion[12:], self._fwVersion)

                    if httpClient.Download(sRemoteFile, sLocalFile):
                        sMemmap = sLocalFile
        

        _ACCESS.__init__(self, self._i2cm, sMemmap)
        if sMemmap:
            if sMemmap.endswith(AUTO_MEMMAP_FILE_SUFFIX):
                os.remove(sMemmap)

        self._totalHostLane  = vTotalHostLane
        self._totalLineLane  = vTotalLineLane

        self.aDdmUnitTable = {
            'CaseTEMP': 'C',
            'VCC'     : 'V',
            'TXBIAS'  : 'mA',
            'TXPWR'   : 'dBm',
            'RXPWR'   : 'dBm',
            'LDTEMP'  : 'C',
            'ITEC'    : 'mA',
        }
        return (self._i2cm,device_thisdict)
    
    def get_ui_memmap(self,sMemmap,isReleaseVersion,memmapPath,memmapName):
        if sMemmap == None:
            with HttpClient() as httpClient:
                sLocalFile  = tempfile.mkdtemp()+AUTO_MEMMAP_FILE_SUFFIX   #生成一个临时文件
                if isReleaseVersion == 'No':
                    print('自动化脚本')
                    getScriptDir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    memmapFilePath_str =  memmapPath + '/' + memmapName + '.xls'
                    # 路径拼接
                    localMemmapFilePath = os.path.join(getScriptDir,memmapFilePath_str)
                    sRemoteFile = localMemmapFilePath
                    sMemmap = sRemoteFile
                    # print(sRemoteFile)
                else:
                    print('发行版本自动化脚本')
                    sRemoteFile = '/release/firmware/%s/%s/%s_Memmap.xls' % (self._fwId, self._fwVersion[12:], self._fwVersion)

                    if httpClient.Download(sRemoteFile, sLocalFile):
                        sMemmap = sLocalFile
        
        self._i2cm = _target_i2cm
        _ACCESS.__init__(self, _target_i2cm, sMemmap)
        if sMemmap:
            if sMemmap.endswith(AUTO_MEMMAP_FILE_SUFFIX):
                os.remove(sMemmap)

    def Printf(self, sMsg, bHighlight=False):
        _RDI.Printf(self, sMsg, bHighlight)
        _DUT.LogRecord(self, sMsg)

    def probe(self, vAddr):
        return self._i2cm.Probe(vAddr)

    def read(self, vAddr, vOffset, vLen=1):
        self._i2cm = _target_i2cm
        return self._i2cm.Read(vAddr, vOffset, vLen)

    def write(self, vAddr, vOffset, aBuf=[]):
        self._i2cm = _target_i2cm
        self._i2cm.Write(vAddr, vOffset, aBuf)

    def EnterPwd(self, vPwd, vOffset=0x7B):
        _DUT.EnterPwd(self, vOffset, UintToList(vPwd))

    def GetPwdLevel(self, vOffset=0x7E):
        return _DUT.GetPwdLevel(self, vOffset)

    def SwitchPage(self, vPage, vOffset=0x7F):
        _DUT.SwitchPage(self, vOffset, ToList(vPage))

    def Reboot(self, vPwd=0xE37A97A1):
        _DUT.Reboot(self, vPwd)

    def GetUID(self):
        self.SwitchPage(0x02)
        return self.read(0xFFFFFFFF,0xF0,15)

    def GetStateMachine(self, vOffset=0x7D):  #默认是0x7D
        return _DUT.GetStateMachine(self, vOffset)

    def GetVendorName(self, vOffset=0x14):
        return _DUT.GetVendorName(self, vOffset)

    def GetVendorPN(self, vOffset=0x28):
        return _DUT.GetVendorPN(self, vOffset)

    def GetVendorSN(self, vOffset=0x44):
        return _DUT.GetVendorSN(self, vOffset)

    def GetDateCode(self, vOffset=0x54):
        return _DUT.GetDateCode(self, vOffset)

    def SetVendorName(self, sVN, vOffset=0x14):
        writeDelayBak = self._i2cm.GetWriteDelay()
        self._i2cm.SetWriteDelay(40)
        _DUT.SetVendorName(self, vOffset, sVN)
        self._i2cm.SetWriteDelay(writeDelayBak)

    def SetVendorPN(self, sPN, vOffset=0x28):
        writeDelayBak = self._i2cm.GetWriteDelay()
        self._i2cm.SetWriteDelay(40)
        _DUT.SetVendorPN(self, vOffset, sPN)
        self._i2cm.SetWriteDelay(writeDelayBak)

    def SetVendorSN(self, sSN, vOffset=0x44):
        writeDelayBak = self._i2cm.GetWriteDelay()
        self._i2cm.SetWriteDelay(40)
        _DUT.SetVendorSN(self, vOffset, sSN)
        self._i2cm.SetWriteDelay(writeDelayBak)

    def SetDateCode(self, sDate, vOffset=0x54):
        writeDelayBak = self._i2cm.GetWriteDelay()
        self._i2cm.SetWriteDelay(40)
        _DUT.SetDateCode(self, vOffset, sDate)
        self._i2cm.SetWriteDelay(writeDelayBak)

    def GetDDM(self):
        vDDM = {}
        vDDM['CaseTEMP'] = ToTemperature(ListToUint(self.Read(0x60,2)))
        vDDM['VCC']      = ToVCC(ListToUint(self.Read(0x62,2)))
        vDDM['TXBIAS']   = ToBias(ListToUint(self.Read(0x64,2)))
        vDDM['TXPWR']    = ToPower(ListToUint(self.Read(0x66,2)), dBm=True)
        vDDM['RXPWR']    = ToPower(ListToUint(self.Read(0x68,2)), dBm=True)
        vDDM['LDTEMP']   = ToTemperature(ListToUint(self.Read(0x6A,2)))
        vDDM['ITEC']     = ToBias(ListToUint(self.Read(0x6C,2)), lsb=0.1, bSigned=True)
        return vDDM

    def GetStatus(self):
        vRT_STAT = [self.Read(0x6E)] + self.Read(0x76,2)
        vRT_AW   = self.Read(0x70,2) + self.Read(0x74,2)

        vStat = {}
        vStat['DataReady']   = not ReadBit(vRT_STAT[0], 0)
        vStat['RXLOS']       = ReadBit(vRT_STAT[0], 1)
        vStat['TXFLT']       = ReadBit(vRT_STAT[0], 2)
        vStat['TXDIS']       = ReadBit(vRT_STAT[0], 7)
        vStat['TXLOS']       = False    # unsupported by MSA
        vStat['RXLOL']       = ReadBit(vRT_STAT[2], 0)
        vStat['TXLOL']       = ReadBit(vRT_STAT[2], 1)
        vStat['PWR_LVL']     = ReadBit(vRT_STAT[1], 1)

        vStat['CaseTEMP_WL'] = ReadBit(vRT_AW[2], 6)
        vStat['CaseTEMP_WH'] = ReadBit(vRT_AW[2], 7)
        vStat['CaseTEMP_AL'] = ReadBit(vRT_AW[0], 6)
        vStat['CaseTEMP_AH'] = ReadBit(vRT_AW[0], 7)
        vStat['VCC_WL']      = ReadBit(vRT_AW[2], 4)
        vStat['VCC_WH']      = ReadBit(vRT_AW[2], 5)
        vStat['VCC_AL']      = ReadBit(vRT_AW[0], 4)
        vStat['VCC_AH']      = ReadBit(vRT_AW[0], 5)
        vStat['TXBIAS_WL']   = ReadBit(vRT_AW[2], 2)
        vStat['TXBIAS_WH']   = ReadBit(vRT_AW[2], 3)
        vStat['TXBIAS_AL']   = ReadBit(vRT_AW[0], 2)
        vStat['TXBIAS_AH']   = ReadBit(vRT_AW[0], 3)
        vStat['TXPWR_WL']    = ReadBit(vRT_AW[2], 0)
        vStat['TXPWR_WH']    = ReadBit(vRT_AW[2], 1)
        vStat['TXPWR_AL']    = ReadBit(vRT_AW[0], 0)
        vStat['TXPWR_AH']    = ReadBit(vRT_AW[0], 1)
        vStat['RXPWR_WL']    = ReadBit(vRT_AW[3], 6)
        vStat['RXPWR_WH']    = ReadBit(vRT_AW[3], 7)
        vStat['RXPWR_AL']    = ReadBit(vRT_AW[1], 6)
        vStat['RXPWR_AH']    = ReadBit(vRT_AW[1], 7)
        vStat['LDTEMP_WL']   = ReadBit(vRT_AW[3], 4)
        vStat['LDTEMP_WH']   = ReadBit(vRT_AW[3], 5)
        vStat['LDTEMP_AL']   = ReadBit(vRT_AW[1], 4)
        vStat['LDTEMP_AH']   = ReadBit(vRT_AW[1], 5)
        vStat['ITEC_WL']     = ReadBit(vRT_AW[3], 2)
        vStat['ITEC_WH']     = ReadBit(vRT_AW[3], 3)
        vStat['ITEC_AL']     = ReadBit(vRT_AW[1], 2)
        vStat['ITEC_AH']     = ReadBit(vRT_AW[1], 3)

        return vStat

    def getDdmColor(self, vSTAT, sName, vLane=-1):
        aColorTable = {
            -1 : 'lightred|yellow', # Error State
            0x0: False,             # No Alarm/Warning
            0x2: 'white|cyan',      # Warning Low
            0x3: 'white|lightblue', # Alarm   Low
            0x4: 'white|magenta',   # Warning High
            0xC: 'white|lightred',  # Alarm   High
        }

        if vLane < 0:
            vState = ((int(vSTAT[sName+'_AH']) << 3) |
                      (int(vSTAT[sName+'_WH']) << 2) |
                      (int(vSTAT[sName+'_WL']) << 1) |
                      (int(vSTAT[sName+'_AL']) << 0))
        else:
            vState = ((int(vSTAT[sName+'_AH'][vLane]) << 3) |
                      (int(vSTAT[sName+'_WH'][vLane]) << 2) |
                      (int(vSTAT[sName+'_WL'][vLane]) << 1) |
                      (int(vSTAT[sName+'_AL'][vLane]) << 0))
        if not vState in aColorTable:
            vState = -1
        return aColorTable[vState]

    def do_info(self, args):
        'info --- Show DUT Information'

        # argument check
        if len(args) != 0:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # show DUT information
        self.ShowInfo()

        # return True  : exit
        # return Others: don't exit
        return False

    def do_m(self, args):
        'm --- Monitor DUT Run-Time Information'

        vStateMachine = self.GetStateMachine()
        vDDM          = self.GetDDM()
        vSTAT         = self.GetStatus()

        self.Printf('\n')
        self.Printf('State Machine: %s-State\n' % vStateMachine, bHighlight=True)
        if not vSTAT['DataReady']:
            self.Printf('--- Data-Not-Ready ---\n', bHighlight='RED')

        self.Printf('\n')
        self.Printf('            DDM (Digital Diagnostic Monitor)                                                        \n', bHighlight='cyan')
        self.Printf('  ------------------------------------------------------------------                                \n', bHighlight='cyan')
        self.Printf(' CaseTEMP    VCC     TXBIAS     TXPWR      RXPWR    LDTEMP    ITEC             Status/Flag          \n', bHighlight='cyan')
        self.Printf(' ======== ======== ========= ========== ========== ======== =========  =============================\n', bHighlight='cyan')

        # DDM & Related Alarm/Warning
        self.Printf(' ')
        aDDM = ['CaseTEMP', 'VCC', 'TXBIAS', 'TXPWR', 'RXPWR', 'LDTEMP', 'ITEC']
        for sDDM in aDDM:
            self.Printf('%6.2f %s' % (vDDM[sDDM], self.aDdmUnitTable[sDDM]),
                        bHighlight=self.getDdmColor(vSTAT,sDDM))
            self.Printf(' ')
        self.Printf(' ')

        # Status/Flag
        aSTAT = OrderedDict([
            # Name     Highlight Color
            ('TXDIS' , 'white|lightred'),
            ('TXFLT' , 'white|lightred'),
            ('TXLOL' , 'white|lightred'),
            ('RXLOS' , 'white|lightred'),
            ('RXLOL' , 'white|lightred'),
        ])
        for sSTAT in aSTAT:
            if sSTAT != GetFirstKey(aSTAT):
                self.Printf('/')
            if vSTAT[sSTAT]:
                self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
            else:
                self.Printf('-'*len(sSTAT))
        self.Printf('  \n')

        return self.CMD_RESULT_DONE
