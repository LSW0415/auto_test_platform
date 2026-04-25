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
 *    DUT-CFPx library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import tempfile
from collections       import *
from common.cdb        import *
from common.converter  import *
from common.utility    import *
from common.httpclient import *
from common.memmap.accesser import ACCESSER as _ACCESS
from rdi.mdiom.cmd import RDI_CMD     as _RDI
from ._interface   import PROJECT_CMD as _DUT
import instrument
from instrument import mdiom

AUTO_MEMMAP_FILE_SUFFIX = '.rdi~'


class PROJECT_CMD(_DUT,_RDI,_ACCESS):
    def preloop(self,
                vDutAddr=0x0001, vWriteDelayMs=0, vWriteMaxLen=128,
                sName='DUT-CFP', sMemmap=None,
                vTotalHostLane=10, vTotalLineLane=4):

        if self._bridgeName is not None:
            sName = self._bridgeName
        self._instrument = instrument.Instrument()
        self._mdiom      = mdiom.MDIOM(self._instrument, vWriteDelayMs, vWriteMaxLen, sName)

        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen, sName)
        _RDI.preloop(self, self._mdiom, vDutAddr, False)

        # auto download the corresponding memmap into temp file,
		#  will be auto deleted after parsed.
        if sMemmap == None:
            with HttpClient() as httpClient:
                sLocalFile  = tempfile.mkdtemp()+AUTO_MEMMAP_FILE_SUFFIX
                sRemoteFile = '/release/firmware/%s/%s/%s_Memmap.xls' % (self._fwId, self._fwVersion[12:], self._fwVersion)
                if httpClient.Download(sRemoteFile, sLocalFile):
                    sMemmap = sLocalFile
        
        if sMemmap:
            _ACCESS.__init__(self, self._mdiom, sMemmap, fBulkWrite=self.Write)
            if sMemmap.endswith(AUTO_MEMMAP_FILE_SUFFIX):
                os.remove(sMemmap)

        self._cdb = CDB(self._mdiom, self._dutAddr)

        self._totalHostLane = vTotalHostLane
        self._totalLineLane = vTotalLineLane

        self.aDdmUnitTable = {
            'CaseTEMP': 'C',
            'VCC'     : 'V',
            'SoaBIAS' : 'mA',
            'TXBIAS'  : 'mA',
            'TXPWR'   : 'dBm',
            'RXPWR'   : 'dBm',
            'LDTEMP'  : 'C',
        }

    def Printf(self, sMsg, bHighlight=False):
        _RDI.Printf(self, sMsg, bHighlight)
        _DUT.LogRecord(self, sMsg)

    def probe(self, vAddr):
        return self._mdiom.Probe(vAddr)

    def read(self, vAddr, vOffset, vLen=1):
        return self._mdiom.Read(vAddr, vOffset, vLen)

    def write(self, vAddr, vOffset, aBuf=[]):
        self._mdiom.Write(vAddr, vOffset, aBuf)

    def Write(self, vOffset, aBuf=[], bViaCDB=False):
        aBuf = ToList(aBuf)
        if bViaCDB:
            self._cdb.Write(vOffset, aBuf)
        else:
            self.write(self._dutAddr, vOffset, aBuf)

    def EnterPwd(self, vPwd):
        _DUT.EnterPwd(self, 0x9F7D, UintToList(vPwd,32,16))

    def GetPwdLevel(self, vOffset=0x9F7E):
        return _DUT.GetPwdLevel(self, vOffset)

    def SwitchPage(self, vPage):
        _DUT.SwitchPage(self, 0x9F7F, ToList(vPage))

    def Reboot(self, vPwd=0xE37A97A1):
        _DUT.Reboot(self, vPwd)

    def GetStateMachine(self, vOffset=0xA016):
        return _DUT.GetStateMachine(self, vOffset)

    def GetVendorName(self, vOffset=0x8021):
        return _DUT.GetVendorName(self, vOffset)

    def GetVendorPN(self, vOffset=0x8034):
        return _DUT.GetVendorPN(self, vOffset)

    def GetVendorSN(self, vOffset=0x8044):
        return _DUT.GetVendorSN(self, vOffset)

    def GetDateCode(self, vOffset=0x8054):
        return _DUT.GetDateCode(self, vOffset)

    def SetVendorName(self, sVN, vOffset=0x8021):
        self.Write(vOffset, self._strToList(sVN,0x10), bViaCDB=True)
        time.sleep(0.2)

    def SetVendorPN(self, sPN, vOffset=0x8034):
        self.Write(vOffset, self._strToList(sPN,0x10), bViaCDB=True)
        time.sleep(0.2)

    def SetVendorSN(self, sSN, vOffset=0x8044):
        self.Write(vOffset, self._strToList(sSN,0x10), bViaCDB=True)
        time.sleep(0.2)

    def SetDateCode(self, sDate, vOffset=0x8054):
        self.Write(vOffset, self._strToList(sDate,0x8), bViaCDB=True)
        time.sleep(0.2)

    def GetDDM(self):
        vDDM = {}
        vDDM['CaseTEMP'] = ToTemperature(self.Read(0xA02F))
        vDDM['VCC']      = ToVCC(self.Read(0xA030))
        vDDM['SoaBIAS']  = ToBias(self.Read(0xA031))
        vDDM['AUX1']     = self.Read(0xA032)
        vDDM['AUX2']     = self.Read(0xA033)
        vDDM['TXBIAS']   = [ToBias(i)           for i in self.Read(0xA2A0, self._totalLineLane)]
        vDDM['TXPWR']    = [ToPower(i,dBm=True) for i in self.Read(0xA2B0, self._totalLineLane)]
        vDDM['LDTEMP']   = [ToTemperature(i)    for i in self.Read(0xA2C0, self._totalLineLane)]
        vDDM['RXPWR']    = [ToPower(i,dBm=True) for i in self.Read(0xA2D0, self._totalLineLane)]
        return vDDM

    def GetStatus(self, bLatch=False):
        vStat = {}

        # RT Status
        if not bLatch:
            # Module_GC
            vModule_GC = self.Read(0xA010)
            vStat['PRG_CNTL1']    = ReadBit(vModule_GC, 0x1)
            vStat['PRG_CNTL2']    = ReadBit(vModule_GC, 0x2)
            vStat['PRG_CNTL3']    = ReadBit(vModule_GC, 0x3)
            vStat['LOPWR']        = ReadBit(vModule_GC, 0x4)
            vStat['TXDIS']        = ReadBit(vModule_GC, 0x5)

            # Module_GS
            vModule_GS = self.Read(0xA01D)
            vStat['HIPWR']        = ReadBit(vModule_GS, 0x1)
            vStat['OOA']          = ReadBit(vModule_GS, 0x3)
            vStat['RXLOLs']       = ReadBit(vModule_GS, 0x4)
            vStat['RXLOSs']       = ReadBit(vModule_GS, 0x5)
            vStat['TXLOLs']       = ReadBit(vModule_GS, 0x6)
            vStat['TXLOSs']       = ReadBit(vModule_GS, 0x7)
            vStat['CMU_LOL']      = ReadBit(vModule_GS, 0x8)
            vStat['JF_LOL']       = ReadBit(vModule_GS, 0x9)
            vStat['REFCLK_LOS']   = ReadBit(vModule_GS, 0xA)
            vStat['HW_InterLock'] = ReadBit(vModule_GS, 0xD)

            # Module_AW
            vModule_AW = self.Read(0xA01F,2)
            vStat['CaseTEMP_AH'] = ReadBit(vModule_AW[0], 0xB)
            vStat['CaseTEMP_WH'] = ReadBit(vModule_AW[0], 0xA)
            vStat['CaseTEMP_WL'] = ReadBit(vModule_AW[0], 0x9)
            vStat['CaseTEMP_AL'] = ReadBit(vModule_AW[0], 0x8)
            vStat['VCC_AH']      = ReadBit(vModule_AW[0], 0x7)
            vStat['VCC_WH']      = ReadBit(vModule_AW[0], 0x6)
            vStat['VCC_WL']      = ReadBit(vModule_AW[0], 0x5)
            vStat['VCC_AL']      = ReadBit(vModule_AW[0], 0x4)
            vStat['SoaBIAS_AH']  = ReadBit(vModule_AW[0], 0x3)
            vStat['SoaBIAS_WH']  = ReadBit(vModule_AW[0], 0x2)
            vStat['SoaBIAS_WL']  = ReadBit(vModule_AW[0], 0x1)
            vStat['SoaBIAS_AL']  = ReadBit(vModule_AW[0], 0x0)
            vStat['AUX1_AH']     = ReadBit(vModule_AW[1], 0x7)
            vStat['AUX1_WH']     = ReadBit(vModule_AW[1], 0x6)
            vStat['AUX1_WL']     = ReadBit(vModule_AW[1], 0x5)
            vStat['AUX1_AL']     = ReadBit(vModule_AW[1], 0x4)
            vStat['AUX2_AH']     = ReadBit(vModule_AW[1], 0x3)
            vStat['AUX2_WH']     = ReadBit(vModule_AW[1], 0x2)
            vStat['AUX2_WL']     = ReadBit(vModule_AW[1], 0x1)
            vStat['AUX2_AL']     = ReadBit(vModule_AW[1], 0x0)

            # Line_AW
            vLine_AW = self.Read(0xA200, self._totalLineLane)
            vStat['TXBIAS_AH']    = []
            vStat['TXBIAS_WH']    = []
            vStat['TXBIAS_WL']    = []
            vStat['TXBIAS_AL']    = []
            vStat['TXPWR_AH']     = []
            vStat['TXPWR_WH']     = []
            vStat['TXPWR_WL']     = []
            vStat['TXPWR_AL']     = []
            vStat['LDTEMP_AH']    = []
            vStat['LDTEMP_WH']    = []
            vStat['LDTEMP_WL']    = []
            vStat['LDTEMP_AL']    = []
            vStat['RXPWR_AH']     = []
            vStat['RXPWR_WH']     = []
            vStat['RXPWR_WL']     = []
            vStat['RXPWR_AL']     = []
            for vLane in range(self._totalLineLane):
                vStat['TXBIAS_AH'].append(ReadBit(vLine_AW[vLane], 0xF))
                vStat['TXBIAS_WH'].append(ReadBit(vLine_AW[vLane], 0xE))
                vStat['TXBIAS_WL'].append(ReadBit(vLine_AW[vLane], 0xD))
                vStat['TXBIAS_AL'].append(ReadBit(vLine_AW[vLane], 0xC))
                vStat['TXPWR_AH'].append( ReadBit(vLine_AW[vLane], 0xB))
                vStat['TXPWR_WH'].append( ReadBit(vLine_AW[vLane], 0xA))
                vStat['TXPWR_WL'].append( ReadBit(vLine_AW[vLane], 0x9))
                vStat['TXPWR_AL'].append( ReadBit(vLine_AW[vLane], 0x8))
                vStat['LDTEMP_AH'].append(ReadBit(vLine_AW[vLane], 0x7))
                vStat['LDTEMP_WH'].append(ReadBit(vLine_AW[vLane], 0x6))
                vStat['LDTEMP_WL'].append(ReadBit(vLine_AW[vLane], 0x5))
                vStat['LDTEMP_AL'].append(ReadBit(vLine_AW[vLane], 0x4))
                vStat['RXPWR_AH'].append( ReadBit(vLine_AW[vLane], 0x3))
                vStat['RXPWR_WH'].append( ReadBit(vLine_AW[vLane], 0x2))
                vStat['RXPWR_WL'].append( ReadBit(vLine_AW[vLane], 0x1))
                vStat['RXPWR_AL'].append( ReadBit(vLine_AW[vLane], 0x0))

            # Line_FS
            vLine_FS = self.Read(0xA210, self._totalLineLane)
            vStat['TECFLT'] = []
            vStat['WLFLT']  = []
            vStat['APDFLT'] = []
            vStat['TXLOS']  = []
            vStat['TXLOL']  = []
            vStat['RXLOS']  = []
            vStat['RXLOL']  = []
            vStat['RXFIFO'] = []
            for vLane in range(self._totalLineLane):
                vStat['TECFLT'].append(ReadBit(vLine_FS[vLane], 0xF))
                vStat['WLFLT'].append( ReadBit(vLine_FS[vLane], 0xE))
                vStat['APDFLT'].append(ReadBit(vLine_FS[vLane], 0xD))
                vStat['TXLOS'].append( ReadBit(vLine_FS[vLane], 0x7))
                vStat['TXLOL'].append( ReadBit(vLine_FS[vLane], 0x6))
                vStat['RXLOS'].append( ReadBit(vLine_FS[vLane], 0x4))
                vStat['RXLOL'].append( ReadBit(vLine_FS[vLane], 0x3))
                vStat['RXFIFO'].append(ReadBit(vLine_FS[vLane], 0x2))

            # Host_FS
            vHost_FS = self.Read(0xA400, self._totalHostLane)
            vStat['HOST_TXFIFO'] = []
            vStat['HOST_TXLOL']  = []
            for vLane in range(self._totalHostLane):
                vStat['HOST_TXFIFO'].append(ReadBit(vHost_FS[vLane], 0x1))
                vStat['HOST_TXLOL'].append( ReadBit(vHost_FS[vLane], 0x0))

        # Latch Status
        else:
            # Module_GS
            vModule_GS = self.Read(0xA023)
            vStat['OOA']          = ReadBit(vModule_GS, 0x3)
            vStat['RXLOLs']       = ReadBit(vModule_GS, 0x4)
            vStat['RXLOSs']       = ReadBit(vModule_GS, 0x5)
            vStat['TXLOLs']       = ReadBit(vModule_GS, 0x6)
            vStat['TXLOSs']       = ReadBit(vModule_GS, 0x7)
            vStat['CMU_LOL']      = ReadBit(vModule_GS, 0x8)
            vStat['JF_LOL']       = ReadBit(vModule_GS, 0x9)
            vStat['REFCLK_LOS']   = ReadBit(vModule_GS, 0xA)
            vStat['HW_InterLock'] = ReadBit(vModule_GS, 0xD)

            # Module_AW
            vModule_AW = self.Read(0xA025,2)
            vStat['CaseTEMP_AH'] = ReadBit(vModule_AW[0], 0xB)
            vStat['CaseTEMP_WH'] = ReadBit(vModule_AW[0], 0xA)
            vStat['CaseTEMP_WL'] = ReadBit(vModule_AW[0], 0x9)
            vStat['CaseTEMP_AL'] = ReadBit(vModule_AW[0], 0x8)
            vStat['VCC_AH']      = ReadBit(vModule_AW[0], 0x7)
            vStat['VCC_WH']      = ReadBit(vModule_AW[0], 0x6)
            vStat['VCC_WL']      = ReadBit(vModule_AW[0], 0x5)
            vStat['VCC_AL']      = ReadBit(vModule_AW[0], 0x4)
            vStat['SoaBIAS_AH']  = ReadBit(vModule_AW[0], 0x3)
            vStat['SoaBIAS_WH']  = ReadBit(vModule_AW[0], 0x2)
            vStat['SoaBIAS_WL']  = ReadBit(vModule_AW[0], 0x1)
            vStat['SoaBIAS_AL']  = ReadBit(vModule_AW[0], 0x0)
            vStat['AUX1_AH']     = ReadBit(vModule_AW[1], 0x7)
            vStat['AUX1_WH']     = ReadBit(vModule_AW[1], 0x6)
            vStat['AUX1_WL']     = ReadBit(vModule_AW[1], 0x5)
            vStat['AUX1_AL']     = ReadBit(vModule_AW[1], 0x4)
            vStat['AUX2_AH']     = ReadBit(vModule_AW[1], 0x3)
            vStat['AUX2_WH']     = ReadBit(vModule_AW[1], 0x2)
            vStat['AUX2_WL']     = ReadBit(vModule_AW[1], 0x1)
            vStat['AUX2_AL']     = ReadBit(vModule_AW[1], 0x0)

            # Line_AW
            vLine_AW = self.Read(0xA220, self._totalLineLane)
            vStat['TXBIAS_AH']    = []
            vStat['TXBIAS_WH']    = []
            vStat['TXBIAS_WL']    = []
            vStat['TXBIAS_AL']    = []
            vStat['TXPWR_AH']     = []
            vStat['TXPWR_WH']     = []
            vStat['TXPWR_WL']     = []
            vStat['TXPWR_AL']     = []
            vStat['LDTEMP_AH']    = []
            vStat['LDTEMP_WH']    = []
            vStat['LDTEMP_WL']    = []
            vStat['LDTEMP_AL']    = []
            vStat['RXPWR_AH']     = []
            vStat['RXPWR_WH']     = []
            vStat['RXPWR_WL']     = []
            vStat['RXPWR_AL']     = []
            for vLane in range(self._totalLineLane):
                vStat['TXBIAS_AH'].append(ReadBit(vLine_AW[vLane], 0xF))
                vStat['TXBIAS_WH'].append(ReadBit(vLine_AW[vLane], 0xE))
                vStat['TXBIAS_WL'].append(ReadBit(vLine_AW[vLane], 0xD))
                vStat['TXBIAS_AL'].append(ReadBit(vLine_AW[vLane], 0xC))
                vStat['TXPWR_AH'].append( ReadBit(vLine_AW[vLane], 0xB))
                vStat['TXPWR_WH'].append( ReadBit(vLine_AW[vLane], 0xA))
                vStat['TXPWR_WL'].append( ReadBit(vLine_AW[vLane], 0x9))
                vStat['TXPWR_AL'].append( ReadBit(vLine_AW[vLane], 0x8))
                vStat['LDTEMP_AH'].append(ReadBit(vLine_AW[vLane], 0x7))
                vStat['LDTEMP_WH'].append(ReadBit(vLine_AW[vLane], 0x6))
                vStat['LDTEMP_WL'].append(ReadBit(vLine_AW[vLane], 0x5))
                vStat['LDTEMP_AL'].append(ReadBit(vLine_AW[vLane], 0x4))
                vStat['RXPWR_AH'].append( ReadBit(vLine_AW[vLane], 0x3))
                vStat['RXPWR_WH'].append( ReadBit(vLine_AW[vLane], 0x2))
                vStat['RXPWR_WL'].append( ReadBit(vLine_AW[vLane], 0x1))
                vStat['RXPWR_AL'].append( ReadBit(vLine_AW[vLane], 0x0))

            # Line_FS
            vLine_FS = self.Read(0xA230, self._totalLineLane)
            vStat['TECFLT'] = []
            vStat['WLFLT']  = []
            vStat['APDFLT'] = []
            vStat['TXLOS']  = []
            vStat['TXLOL']  = []
            vStat['RXLOS']  = []
            vStat['RXLOL']  = []
            vStat['RXFIFO'] = []
            for vLane in range(self._totalLineLane):
                vStat['TECFLT'].append(ReadBit(vLine_FS[vLane], 0xF))
                vStat['WLFLT'].append( ReadBit(vLine_FS[vLane], 0xE))
                vStat['APDFLT'].append(ReadBit(vLine_FS[vLane], 0xD))
                vStat['TXLOS'].append( ReadBit(vLine_FS[vLane], 0x7))
                vStat['TXLOL'].append( ReadBit(vLine_FS[vLane], 0x6))
                vStat['RXLOS'].append( ReadBit(vLine_FS[vLane], 0x4))
                vStat['RXLOL'].append( ReadBit(vLine_FS[vLane], 0x3))
                vStat['RXFIFO'].append(ReadBit(vLine_FS[vLane], 0x2))

            # Host_FS
            vHost_FS = self.Read(0xA410, self._totalHostLane)
            vStat['HOST_TXFIFO'] = []
            vStat['HOST_TXLOL']  = []
            for vLane in range(self._totalHostLane):
                vStat['HOST_TXFIFO'].append(ReadBit(vHost_FS[vLane], 0x1))
                vStat['HOST_TXLOL'].append( ReadBit(vHost_FS[vLane], 0x0))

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
        vSTAT_Latch   = self.GetStatus(bLatch=True)

        self.Printf('\n')
        self.Printf('==================================     Module Side     ===========================================\n', bHighlight='black|darkgray')
        self.Printf(' State Machine  : %s-State\n' % vStateMachine)

        # Module: Control Signals
        self.Printf(' Control Signals: ')
        aSTAT = OrderedDict([
            # Name         Highlight Color
            ('LOPWR'     , 'white|lightred'  ),
            ('TXDIS'     , 'white|lightred'  ),
            ('PRG_CNTL1' , 'black|lightgreen'),
            ('PRG_CNTL2' , 'black|lightgreen'),
            ('PRG_CNTL3' , 'black|lightgreen'),
        ])
        for sSTAT in aSTAT:
            if sSTAT != GetFirstKey(aSTAT):
                self.Printf('/')
            if vSTAT[sSTAT]:
                self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
            else:
                self.Printf('-'*len(sSTAT))
        self.Printf('\n')

        # Module: Status Signals
        self.Printf(' Status  Signals: ')
        aSTAT = OrderedDict([
            # Name            Highlight Color
            ('HW_InterLock' , 'white|lightred'  ),
            ('REFCLK_LOS'   , 'white|lightred'  ),
            ('JF_LOL'       , 'white|lightred'  ),
            ('CMU_LOL'      , 'white|lightred'  ),
            ('TXLOSs'       , 'white|lightred'  ),
            ('TXLOLs'       , 'white|lightred'  ),
            ('RXLOSs'       , 'white|lightred'  ),
            ('RXLOLs'       , 'white|lightred'  ),
            ('OOA'          , 'white|lightred'  ),
            ('HIPWR'        , 'black|lightgreen'),
        ])
        for sSTAT in aSTAT:
            if sSTAT != GetFirstKey(aSTAT):
                self.Printf('/')
            bSTAT = vSTAT[sSTAT]
            if sSTAT in vSTAT_Latch:
                bSTAT = (bSTAT or vSTAT_Latch[sSTAT])
            if bSTAT:
                self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
            else:
                self.Printf('-'*len(sSTAT))
        self.Printf('\n')

        # Module: DDM & Related Alarm/Warning
        self.Printf(' DDM (Digital Diagnostic Monitor):\n')
        aDDM = OrderedDict([
            #  Name     RawData
            ('CaseTEMP', False),
            ('VCC'     , False),
            ('SoaBIAS' , False),
            ('AUX1'    , True ),
            ('AUX2'    , True ),
        ])
        for sDDM in aDDM:
            self.Printf('  %-8s: ' % sDDM)
            if not aDDM[sDDM]:
                self.Printf('%7.3f %s' % (vDDM[sDDM], self.aDdmUnitTable[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT, sDDM))
            else:
                self.Printf(' %.4X ' % (vDDM[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT, sDDM))
            self.Printf('  \n')

        self.Printf('\n')
        self.Printf('==================================      Line Side      ==========================================\n', bHighlight='black|darkgray')
        self.Printf('         DDM (Digital Diagnostic Monitor)                                                        \n', bHighlight='cyan')
        self.Printf('      --------------------------------------                                                     \n', bHighlight='cyan')
        self.Printf(' CH   LDTEMP   TXBIAS     TXPWR      RXPWR                    Status/Flag                        \n', bHighlight='cyan')
        self.Printf(' ==  ======== ========= ========== ==========  ==================================================\n', bHighlight='cyan')

        for vLane in range(self._totalLineLane):
            self.Printf(' %.2d  ' % vLane)

            # Line: DDM & Related Alarm/Warning
            aDDM = ['LDTEMP', 'TXBIAS', 'TXPWR', 'RXPWR']
            for sDDM in aDDM:
                self.Printf('%6.2f %s' % (vDDM[sDDM][vLane], self.aDdmUnitTable[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT,sDDM,vLane))
                self.Printf(' ')
            self.Printf(' ')

            # Line: Status/Flag
            aSTAT = OrderedDict([
                #  Name      Highlight Color
                ('TXLOS'  , 'white|lightred'),
                ('TXLOL'  , 'white|lightred'),
                ('RXLOS'  , 'white|lightred'),
                ('RXLOL'  , 'white|lightred'),
                ('RXFIFO' , 'white|lightred'),
                ('TECFLT' , 'white|lightred'),
                ('WLFLT'  , 'white|lightred'),
                ('APDFLT' , 'white|lightred'),
            ])
            for sSTAT in aSTAT:
                if sSTAT != GetFirstKey(aSTAT):
                    self.Printf('/')
                if vSTAT[sSTAT][vLane]:
                    self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
                else:
                    self.Printf('-'*len(sSTAT))
            self.Printf('  \n')

        self.Printf('\n')
        self.Printf('==================================      Host Side      ==========================================\n', bHighlight='black|darkgray')
        self.Printf(' CH   Status/Flag  \n', bHighlight='cyan')
        self.Printf(' ==  ==============\n', bHighlight='cyan')

        for vLane in range(self._totalHostLane):
            self.Printf(' %.2d   ' % vLane)

            # Host: Status/Flag
            aSTAT = OrderedDict([
                #  Name           Highlight Color
                ('HOST_TXLOL'  , 'white|lightred'),
                ('HOST_TXFIFO' , 'white|lightred'),
            ])
            for sSTAT in aSTAT:
                if sSTAT != GetFirstKey(aSTAT):
                    self.Printf('/')
                if vSTAT[sSTAT][vLane]:
                    self.Printf(sSTAT[5:], bHighlight=aSTAT[sSTAT])
                else:
                    self.Printf('-'*len(sSTAT[5:]))
            self.Printf('  \n')

        return self.CMD_RESULT_DONE
