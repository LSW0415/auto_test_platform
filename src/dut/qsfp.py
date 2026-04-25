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
 *    DUT-QSFPx library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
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
                sName='DUT-QSFP', sMemmap=None,
                vTotalHostLane=4, vTotalLineLane=4):
        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen,
                     sName, sMemmap,
                     vTotalHostLane, vTotalLineLane,
                     bSFP=False)

    def GetVendorName(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorName(self,0x94)

    def GetVendorPN(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorPN(self,0xA8)

    def GetVendorSN(self):
        self.SwitchPage(0x00)
        return _DUT.GetVendorSN(self,0xC4)

    def GetDateCode(self):
        self.SwitchPage(0x00)
        return _DUT.GetDateCode(self,0xD4)

    def SetVendorName(self, sVN):
        self.SwitchPage(0x00)
        _DUT.SetVendorName(self,sVN,0x94)

    def SetVendorPN(self, sPN):
        self.SwitchPage(0x00)
        _DUT.SetVendorPN(self,sPN,0xA8)

    def SetVendorSN(self, sSN):
        self.SwitchPage(0x00)
        _DUT.SetVendorSN(self,sSN,0xC4)

    def SetDateCode(self, sDate):
        self.SwitchPage(0x00)
        _DUT.SetDateCode(self,sDate,0xD4)

    def GetDDM(self):
        vDDM = {}
        vDDM['CaseTEMP'] = ToTemperature(ListToUint(self.Read(0x16,2)))
        vDDM['VCC']      = ToVCC(ListToUint(self.Read(0x1A,2)))
        vDDM['TXBIAS']   = []
        vDDM['TXPWR']    = []
        vDDM['RXPWR']    = []
        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            vDDM['TXBIAS'].append(ToBias(ListToUint(self.Read(0x2A+vLane*2,2))))
            vDDM['TXPWR'].append(ToPower(ListToUint(self.Read(0x32+vLane*2,2)), dBm=True))
            vDDM['RXPWR'].append(ToPower(ListToUint(self.Read(0x22+vLane*2,2)), dBm=True))
        return vDDM

    def GetStatus(self):
        vRT_STAT = self.Read(0x02)
        vRT_INT  = self.Read(0x03, 3)
        vRT_AW   = self.Read(0x06, 2) + self.Read(0x09, 6)

        vStat = {}
        vStat['DataReady']   = not ReadBit(vRT_STAT, 0)
        vStat['IntL']        = not ReadBit(vRT_STAT, 1)
        vStat['InitDone']    = ReadBit(vRT_AW[0], 0)
        vStat['CaseTEMP_WL'] = ReadBit(vRT_AW[0], 4)
        vStat['CaseTEMP_WH'] = ReadBit(vRT_AW[0], 5)
        vStat['CaseTEMP_AL'] = ReadBit(vRT_AW[0], 6)
        vStat['CaseTEMP_AH'] = ReadBit(vRT_AW[0], 7)
        vStat['VCC_WL']      = ReadBit(vRT_AW[1], 4)
        vStat['VCC_WH']      = ReadBit(vRT_AW[1], 5)
        vStat['VCC_AL']      = ReadBit(vRT_AW[1], 6)
        vStat['VCC_AH']      = ReadBit(vRT_AW[1], 7)
        vStat['RXLOS']       = []
        vStat['TXLOS']       = []
        vStat['RXLOL']       = []
        vStat['TXLOL']       = []
        vStat['TXFLT']       = []
        vStat['EQFLT']       = []
        vStat['TXBIAS_WL']   = []
        vStat['TXBIAS_WH']   = []
        vStat['TXBIAS_AL']   = []
        vStat['TXBIAS_AH']   = []
        vStat['TXPWR_WL']    = []
        vStat['TXPWR_WH']    = []
        vStat['TXPWR_AL']    = []
        vStat['TXPWR_AH']    = []
        vStat['RXPWR_WL']    = []
        vStat['RXPWR_WH']    = []
        vStat['RXPWR_AL']    = []
        vStat['RXPWR_AH']    = []
        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            vStat['RXLOS'].append(    ReadBit(vRT_INT[0], 0+vLane))
            vStat['TXLOS'].append(    ReadBit(vRT_INT[0], 4+vLane))
            vStat['RXLOL'].append(    ReadBit(vRT_INT[2], 0+vLane))
            vStat['TXLOL'].append(    ReadBit(vRT_INT[2], 4+vLane))
            vStat['TXFLT'].append(    ReadBit(vRT_INT[1], 0+vLane))
            vStat['EQFLT'].append(    ReadBit(vRT_INT[1], 4+vLane))
            vStat['TXBIAS_WL'].append(ReadBit(vRT_AW[4+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+0))
            vStat['TXBIAS_WH'].append(ReadBit(vRT_AW[4+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+1))
            vStat['TXBIAS_AL'].append(ReadBit(vRT_AW[4+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+2))
            vStat['TXBIAS_AH'].append(ReadBit(vRT_AW[4+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+3))
            vStat['TXPWR_WL'].append( ReadBit(vRT_AW[6+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+0))
            vStat['TXPWR_WH'].append( ReadBit(vRT_AW[6+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+1))
            vStat['TXPWR_AL'].append( ReadBit(vRT_AW[6+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+2))
            vStat['TXPWR_AH'].append( ReadBit(vRT_AW[6+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+3))
            vStat['RXPWR_WL'].append( ReadBit(vRT_AW[2+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+0))
            vStat['RXPWR_WH'].append( ReadBit(vRT_AW[2+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+1))
            vStat['RXPWR_AL'].append( ReadBit(vRT_AW[2+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+2))
            vStat['RXPWR_AH'].append( ReadBit(vRT_AW[2+ReadBit(vLane,1)], ((1-ReadBit(vLane,0))<<2)+3))

        return vStat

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
        self.Printf('                     DDM (Digital Diagnostic Monitor)                                           \n', bHighlight='cyan')
        self.Printf('          -------------------------------------------------                                     \n', bHighlight='cyan')
        self.Printf(' Channel  CaseTEMP   VCC     TXBIAS     TXPWR      RXPWR                Status/Flag             \n', bHighlight='cyan')
        self.Printf(' =======  ======== ======== ========= ========== ==========  ===================================\n', bHighlight='cyan')

        # Global: DDM & Related Alarm/Warning
        aDDM = OrderedDict([
            # Name      bDisplay
            ('CaseTEMP', True ),
            ('VCC'     , True ),
            ('TXBIAS'  , False),
            ('TXPWR'   , False),
            ('RXPWR'   , False),
        ])
        self.Printf(' GLOBAL   ')
        for sDDM in aDDM:
            if aDDM[sDDM]:
                self.Printf('%6.2f %s' % (vDDM[sDDM], self.aDdmUnitTable[sDDM]),
                            bHighlight=self.getDdmColor(vSTAT,sDDM))
            else:
                self.Printf('-------%s' % ('-'*len(self.aDdmUnitTable[sDDM])))
            self.Printf(' ')
        self.Printf(' ')

        # Global: Status/Flag
        aSTAT = OrderedDict({
            'IntL'    : 'white|lightred',
            'InitDone': 'white|lightgreen',
        })
        for sSTAT in aSTAT:
            if sSTAT != GetFirstKey(aSTAT):
                self.Printf('/')
            if vSTAT[sSTAT]:
                self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
            else:
                self.Printf('-'*len(sSTAT))
        self.Printf('  \n')

        for vLane in range(max(self._totalLineLane,self._totalHostLane)):
            self.Printf('   CH%d    ' % vLane)

            # Channel: DDM & Related Alarm/Warning
            aDDM = OrderedDict([
                # Name      bDisplay
                ('CaseTEMP', False),
                ('VCC'     , False),
                ('TXBIAS'  , True ),
                ('TXPWR'   , True ),
                ('RXPWR'   , True ),
            ])
            for sDDM in aDDM:
                if aDDM[sDDM]:
                    self.Printf('%6.2f %s' % (vDDM[sDDM][vLane], self.aDdmUnitTable[sDDM]),
                                bHighlight=self.getDdmColor(vSTAT,sDDM,vLane))
                else:
                    self.Printf('-------%s' % ('-'*len(self.aDdmUnitTable[sDDM])))
                self.Printf(' ')
            self.Printf(' ')

            # Channel: Status/Flag
            aSTAT = OrderedDict([
                # Name     Highlight Color
                ('TXLOS' , 'white|lightred'),
                ('TXLOL' , 'white|lightred'),
                ('RXLOS' , 'white|lightred'),
                ('RXLOL' , 'white|lightred'),
                ('TXFLT' , 'white|lightred'),
                ('EQFLT' , 'white|lightred'),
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
