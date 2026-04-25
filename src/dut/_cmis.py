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
 *    DUT-CMIS library.
 * HISTORY:
 *   2019.12.04        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from collections import OrderedDict
from common.converter import *
from common.utility   import *
from .sfp import PROJECT_CMD as _DUT


class PROJECT_CMD(_DUT):
    def preloop(self,
                vDutAddr=0xA0, vWriteDelayMs=0, vWriteMaxLen=8,
                sName='DUT-CMIS', sMemmap=None,
                vTotalHostLane=8, vTotalLineLane=8):
        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen,
                     sName, sMemmap,
                     vTotalHostLane, vTotalLineLane,
                     bSFP=False)

        self.aDdmUnitTable = {
            'CaseTEMP': 'C',
            'VCC3V3'  : 'V',
            'ITEC'    : 'mA',
            'LDTEMP'  : 'C',
            'VCC2'    : 'V',
            'TXBIAS'  : 'mA',
            'TXPWR'   : 'dBm',
            'RXPWR'   : 'dBm',
        }

    def EnterPwd(self, vPwd):
        _DUT.EnterPwd(self, vPwd, vOffset=0x7A)

    def GetPwdLevel(self):
        return _DUT.GetPwdLevel(self, vOffset=0x7D)

    def SwitchPage(self, vPage):
        _DUT.SwitchPage(self, UintToList(vPage,16,8), vOffset=0x7E)

    def GetStateMachine(self):
        return ToStateMachine(self.ReadBit(0x3,1,3), bCMIS=True)

    def GetVendorName(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorName(self,0x81)

    def GetVendorPN(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorPN(self,0x94)

    def GetVendorSN(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorSN(self,0xA6)

    def GetDateCode(self):
        self.SwitchPage(0x00)
        return _DUT.GetDateCode(self,0xB6)

    def SetVendorName(self, sVN):
        self.SwitchPage(0x00)
        _DUT.SetVendorName(self,sVN,0x81)

    def SetVendorPN(self, sPN):
        self.SwitchPage(0x00)
        _DUT.SetVendorPN(self,sPN,0x94)

    def SetVendorSN(self, sSN):
        self.SwitchPage(0x00)
        _DUT.SetVendorSN(self,sSN,0xA6)

    def SetDateCode(self, sDate):
        self.SwitchPage(0x00)
        _DUT.SetDateCode(self,sDate,0xB6)

    def GetDDM(self):
        # get DDM related options
        self.SwitchPage(0x01)
        vAuxOption  = self.Read(0x91)
        vDdmOption0 = self.Read(0x9F)
        vDdmOption1 = self.Read(0xA0)
        vTxBiasUnit = self.ReadBit(0xA0,3,2)

        vDDM = {}

        # CaseTEMP
        if ReadBit(vDdmOption0,0) == 1:
            vDDM['CaseTEMP'] = ToTemperature(ListToUint(self.Read(0x0E,2)))

        # VCC3V3
        if ReadBit(vDdmOption0,1) == 1:
            vDDM['VCC3V3'] = ToVCC(ListToUint(self.Read(0x10,2)))
            vDDM['VCC']    = vDDM['VCC3V3']

        # AUX1
        if ReadBit(vDdmOption0,2) == 1:
            if ReadBit(vAuxOption,0) == 1:
                vDDM['ITEC'] = ToBias(ListToUint(self.Read(0x12,2)), lsb=1.0/32767)

        # AUX2
        if ReadBit(vDdmOption0,3) == 1:
            if ReadBit(vAuxOption,1) == 1:
                vDDM['ITEC'] = ToBias(ListToUint(self.Read(0x14,2)), lsb=1.0/32767)
            else:
                vDDM['LDTEMP'] = ToTemperature(ListToUint(self.Read(0x14,2)))

        # AUX3
        if ReadBit(vDdmOption0,4) == 1:
            if ReadBit(vAuxOption,2) == 0:
                vDDM['LDTEMP'] = ToTemperature(ListToUint(self.Read(0x16,2)))
            else:
                vDDM['VCC2']   = ToVCC(ListToUint(self.Read(0x16,2)))

        # VDF
        if ReadBit(vDdmOption0,5) == 1:
            vDDM['VDF'] = ListToUint(self.Read(0x18,2))

        # TXBIAS
        if ReadBit(vDdmOption1,0) == 1:
            vDDM['TXBIAS'] = []
            self.SwitchPage(0x11)
            for vLane in range(max(self._totalLineLane,self._totalHostLane)):
                vDDM['TXBIAS'].append(ToBias(ListToUint(self.Read(0xAA+vLane*2,2)), lsb=0.002*pow(2,vTxBiasUnit)))

        # TXPWR
        if ReadBit(vDdmOption1,1) == 1:
            vDDM['TXPWR'] = []
            self.SwitchPage(0x11)
            for vLane in range(max(self._totalLineLane,self._totalHostLane)):
                vDDM['TXPWR'].append(ToPower(ListToUint(self.Read(0x9A+vLane*2,2)), dBm=True))

        # RXPWR
        if ReadBit(vDdmOption1,2) == 1:
            vDDM['RXPWR'] = []
            self.SwitchPage(0x11)
            for vLane in range(max(self._totalLineLane,self._totalHostLane)):
                vDDM['RXPWR'].append(ToPower(ListToUint(self.Read(0xBA+vLane*2,2)), dBm=True))

        return vDDM

    def GetStatus(self):
        # get DDM related options
        self.SwitchPage(0x01)
        vAuxOption  = self.Read(0x91)
        vDdmOption0 = self.Read(0x9F)
        vDdmOption1 = self.Read(0xA0)

        # get DUT status
        self.SwitchPage(0x11)
        vRT_ModuleAW = self.Read(0x09,3)
        vRT_LaneFS   = self.Read(0x86,20)

        vStat = {}
        vStat['CMIS_REV'] = self.Read(0x01) / 16.0
        vStat['I2C_RATE'] = ('400KHz','1MHz','Unknown','Unknown')[self.ReadBit(0x02,2,2)]
        vStat['IntL']     = not self.ReadBit(0x03,0)

        # CaseTEMP
        if ReadBit(vDdmOption0,0) == 1:
            vStat['CaseTEMP_AH'] = ReadBit(vRT_ModuleAW[0], 0)
            vStat['CaseTEMP_AL'] = ReadBit(vRT_ModuleAW[0], 1)
            vStat['CaseTEMP_WH'] = ReadBit(vRT_ModuleAW[0], 2)
            vStat['CaseTEMP_WL'] = ReadBit(vRT_ModuleAW[0], 3)

        # VCC3V3
        if ReadBit(vDdmOption0,1) == 1:
            vStat['VCC3V3_AH']   = ReadBit(vRT_ModuleAW[0], 4)
            vStat['VCC3V3_AL']   = ReadBit(vRT_ModuleAW[0], 5)
            vStat['VCC3V3_WH']   = ReadBit(vRT_ModuleAW[0], 6)
            vStat['VCC3V3_WL']   = ReadBit(vRT_ModuleAW[0], 7)

        # AUX1
        if ReadBit(vDdmOption0,2) == 1:
            if ReadBit(vAuxOption,0) == 1:
                vStat['ITEC_AH']   = ReadBit(vRT_ModuleAW[1], 0)
                vStat['ITEC_AL']   = ReadBit(vRT_ModuleAW[1], 1)
                vStat['ITEC_WH']   = ReadBit(vRT_ModuleAW[1], 2)
                vStat['ITEC_WL']   = ReadBit(vRT_ModuleAW[1], 3)

        # AUX2
        if ReadBit(vDdmOption0,3) == 1:
            if ReadBit(vAuxOption,1) == 1:
                vStat['ITEC_AH']   = ReadBit(vRT_ModuleAW[1], 4)
                vStat['ITEC_AL']   = ReadBit(vRT_ModuleAW[1], 5)
                vStat['ITEC_WH']   = ReadBit(vRT_ModuleAW[1], 6)
                vStat['ITEC_WL']   = ReadBit(vRT_ModuleAW[1], 7)
            else:
                vStat['LDTEMP_AH'] = ReadBit(vRT_ModuleAW[1], 4)
                vStat['LDTEMP_AL'] = ReadBit(vRT_ModuleAW[1], 5)
                vStat['LDTEMP_WH'] = ReadBit(vRT_ModuleAW[1], 6)
                vStat['LDTEMP_WL'] = ReadBit(vRT_ModuleAW[1], 7)

        # AUX3
        if ReadBit(vDdmOption0,4) == 1:
            if ReadBit(vAuxOption,2) == 0:
                vStat['LDTEMP_AH'] = ReadBit(vRT_ModuleAW[2], 0)
                vStat['LDTEMP_AL'] = ReadBit(vRT_ModuleAW[2], 1)
                vStat['LDTEMP_WH'] = ReadBit(vRT_ModuleAW[2], 2)
                vStat['LDTEMP_WL'] = ReadBit(vRT_ModuleAW[2], 3)
            else:
                vStat['VCC2_AH']   = ReadBit(vRT_ModuleAW[2], 0)
                vStat['VCC2_AL']   = ReadBit(vRT_ModuleAW[2], 1)
                vStat['VCC2_WH']   = ReadBit(vRT_ModuleAW[2], 2)
                vStat['VCC2_WL']   = ReadBit(vRT_ModuleAW[2], 3)

        # VDF
        if ReadBit(vDdmOption0,5) == 1:
            vStat['VDF_AH'] = ReadBit(vRT_ModuleAW[2], 4)
            vStat['VDF_AL'] = ReadBit(vRT_ModuleAW[2], 5)
            vStat['VDF_WH'] = ReadBit(vRT_ModuleAW[2], 6)
            vStat['VDF_WL'] = ReadBit(vRT_ModuleAW[2], 7)

        # TX Side
        vStat['TXFLT']     = []
        vStat['TXLOS']     = []
        vStat['TXLOL']     = []
        vStat['TXEQFLT']   = []
        vStat['TXPWR_AH']  = []
        vStat['TXPWR_AL']  = []
        vStat['TXPWR_WH']  = []
        vStat['TXPWR_WL']  = []
        vStat['TXBIAS_AH'] = []
        vStat['TXBIAS_AL'] = []
        vStat['TXBIAS_WH'] = []
        vStat['TXBIAS_WL'] = []
        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            vStat['TXFLT'].append(    ReadBit(vRT_LaneFS[1],  vLane))
            vStat['TXLOS'].append(    ReadBit(vRT_LaneFS[2],  vLane))
            vStat['TXLOL'].append(    ReadBit(vRT_LaneFS[3],  vLane))
            vStat['TXEQFLT'].append(  ReadBit(vRT_LaneFS[4],  vLane))
            vStat['TXPWR_AH'].append( ReadBit(vRT_LaneFS[5],  vLane))
            vStat['TXPWR_AL'].append( ReadBit(vRT_LaneFS[6],  vLane))
            vStat['TXPWR_WH'].append( ReadBit(vRT_LaneFS[7],  vLane))
            vStat['TXPWR_WL'].append( ReadBit(vRT_LaneFS[8],  vLane))
            vStat['TXBIAS_AH'].append(ReadBit(vRT_LaneFS[9],  vLane))
            vStat['TXBIAS_AL'].append(ReadBit(vRT_LaneFS[10], vLane))
            vStat['TXBIAS_WH'].append(ReadBit(vRT_LaneFS[11], vLane))
            vStat['TXBIAS_WL'].append(ReadBit(vRT_LaneFS[12], vLane))

        # RX Side
        vStat['RXLOS']     = []
        vStat['RXLOL']     = []
        vStat['RXPWR_AH']  = []
        vStat['RXPWR_AL']  = []
        vStat['RXPWR_WH']  = []
        vStat['RXPWR_WL']  = []
        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            vStat['RXLOS'].append(    ReadBit(vRT_LaneFS[13], vLane))
            vStat['RXLOL'].append(    ReadBit(vRT_LaneFS[14], vLane))
            vStat['RXPWR_AH'].append( ReadBit(vRT_LaneFS[15], vLane))
            vStat['RXPWR_AL'].append( ReadBit(vRT_LaneFS[16], vLane))
            vStat['RXPWR_WH'].append( ReadBit(vRT_LaneFS[17], vLane))
            vStat['RXPWR_WL'].append( ReadBit(vRT_LaneFS[18], vLane))

        return vStat

    def do_m(self, args):
        'm --- Monitor DUT Run-Time Information'

        vStateMachine = self.GetStateMachine()
        vDDM          = self.GetDDM()
        vSTAT         = self.GetStatus()

        self.Printf('\n')
        self.Printf(' ===========================     Module Side     ============================= \n', bHighlight='black|darkgray')

        # Module: Global Status
        self.Printf(' Global Status:\n', bHighlight='cyan')
        self.Printf('  State Machine : %s-State     \n' % vStateMachine)
        self.Printf('  CMIS Revision : V%.1f        \n' % vSTAT['CMIS_REV'])
        self.Printf('  I2C Max. Rate : %s           \n' % vSTAT['I2C_RATE'])

        # Module: Status Signals
        self.Printf(' Status  Signals: ', bHighlight='cyan')
        aSTAT = OrderedDict({
            'IntL' : 'white|lightred',
        })
        for sSTAT in aSTAT:
            if sSTAT != GetFirstKey(aSTAT):
                self.Printf('/')
            if vSTAT[sSTAT]:
                self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
            else:
                self.Printf('-'*len(sSTAT))
        self.Printf('  \n')

        # Module: DDM & Related Alarm/Warning
        self.Printf(' DDM (Digital Diagnostic Monitor):\n', bHighlight='cyan')
        aDDM = ['CaseTEMP', 'VCC3V3', 'ITEC', 'LDTEMP', 'VCC2']
        for sDDM in aDDM:
            self.Printf('  %-8s: ' % sDDM)
            if sDDM in vDDM:
                self.Printf('%7.3f %s' % (vDDM[sDDM], self.aDdmUnitTable[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT,sDDM))
            else:
                self.Printf('-------')
            self.Printf('  \n')

        self.Printf('\n')
        self.Printf(' ===========================      Lane Side      =============================\n', bHighlight='black|darkgray')
        self.Printf('      DDM (Digital Diagnostic Monitor)                                        \n', bHighlight='cyan')
        self.Printf('      --------------------------------                                        \n', bHighlight='cyan')
        self.Printf(' CH    TXBIAS      TXPWR       RXPWR                Status/Flag               \n', bHighlight='cyan')
        self.Printf(' ==  ========== =========== ===========  =====================================\n', bHighlight='cyan')

        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            self.Printf(' %.2d  ' % vLane)

            # Lane: DDM & Related Alarm/Warning
            aDDM = ['TXBIAS', 'TXPWR', 'RXPWR']
            for sDDM in aDDM:
                self.Printf('%7.3f %s' % (vDDM[sDDM][vLane], self.aDdmUnitTable[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT,sDDM,vLane))
                self.Printf(' ')
            self.Printf(' ')

            # Channel: Status/Flag
            aSTAT = OrderedDict([
                # Name      Highlight Color
                ('TXFLT'  , 'white|lightred'),
                ('TXEQFLT', 'white|lightred'),
                ('TXLOS'  , 'white|lightred'),
                ('TXLOL'  , 'white|lightred'),
                ('RXLOS'  , 'white|lightred'),
                ('RXLOL'  , 'white|lightred'),
            ])
            for sSTAT in aSTAT:
                if sSTAT != GetFirstKey(aSTAT):
                    self.Printf('/')
                if vSTAT[sSTAT][vLane]:
                    self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
                else:
                    self.Printf('-'*len(sSTAT))
            self.Printf('  \n')

        return self.CMD_RESULT_DONE
