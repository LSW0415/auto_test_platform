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
 *   2018.03.21         Panda.Xiong         Create
 *
******************************************************************************
"""

from common.converter import *
from device.dsp.inphi.porrima import Porrima as _DSP
from dut.qdd import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,1],
             1:[0,2],
             2:[0,3],
             3:[0,4]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': {0:[0,1],
             1:[0,2],
             2:[0,3],
             3:[0,4],
             4:[0,5],
             5:[0,6],
             6:[0,7],
             7:[0,8],},
}


# TEC related parameters
ADN8834_Vref        = 2.5       # NTC High-Side Power Supply (V)
ADN8834_R           = 6.8       # NTC High-Side Resistor     (K ohm)
ADN8834_Rx          = 2.0       # NTC Low-Side Resistor      (K ohm)
ADN8834_Rfb         = 10.0      # NTC Feed-Back Resistor     (K ohm)
NTC_R25             = 10.0      # NTC Resistance Value @25C  (K ohm)
NTC_Bval            = 3980      # NTC Resistor B Value       (K)
ADC_Vref            = 2.5       # ADC Voltage Reference      (V)
ADC_Resolution      = 15        # ADC Resolution             (bits)
VDAC_Vref           = 2.5       # VDAC Voltage Reference     (V)
VDAC_Resolution     = 12        # VDAC Resolution            (bits)


class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=4, sName=' ')
        _DSP.preloop(self, PROJECT_HW_MAP)

    def ToTTEC(self, vADC):
        vVOUT1 = vADC*ADC_Vref/pow(2,ADC_Resolution)
        vRTH   = ADN8834_Rfb/(2*vVOUT1/ADN8834_Vref+ADN8834_Rfb/ADN8834_R-1)-ADN8834_Rx
        vTEMP  = NTC_Bval*(25+273.15)/((25+273.15)*math.log(vRTH/NTC_R25)+NTC_Bval)-273.15

        return vTEMP

    def ToVTEC(self, vADC):
        return (vADC*ADC_Vref/pow(2,ADC_Resolution) - 1.25)/0.25

    def ToITEC(self, vADC):
        return (vADC*ADC_Vref/pow(2,ADC_Resolution) - 1.25)/0.525

    def do_tec(self, args):
        'tec [enable|disable] --- Set TEC State'

        # argument check
        try:
            if len(args) != 1:
                raise Exception()

            if args[0].startswith('en'):
                bEnable = True
            elif args[0].startswith('dis'):
                bEnable = False
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' TEC ... %s \n' % ('DISABLE','ENABLE')[bEnable])
        vUdfId    = 8
        aWriteBuf = [bEnable]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_m(self, args):
        'm --- Monitor Run-Time Status'

        # perform MSA standard monitor
        _RDI_CMD.do_m(self,[])

        self.Printf('\n ===========================        TEC          =============================\n', bHighlight='black|darkgray')

        self.Printf('  State     SET_TEMP       RT_TEMP        RT_VTEC        RT_ITEC       RT_PTEC  \n', bHighlight='cyan')
        self.Printf(' ======= ============== ============== ============== ============== ===========\n', bHighlight='cyan')

        bEnable = self._rdi_GPIO.ReadPin(1,6)
        self.Printf(' %-7s' % (('DISABLE','ENABLE')[bEnable]))

        # Target Temperature
        vDAC = self.CFG_GET('ENV_TEC_PID_SetPoint')
        vDDM = self.ToTTEC(vDAC)
        self.Printf(' %.4X/%6.2f(C)' % (vDAC,vDDM))

        # DDM: Temperature
        vADC  = self.CFG_GET('DDM_ADC_TosaTEMP')
        vTTEC = self.ToTTEC(vADC)
        bRDY  = self.CFG_GET('ENV_STAT_TosaTEMP_Lock')
        self.Printf(' ')
        self.Printf('%.4X/%6.2f(C)' % (vADC,vTTEC), bHighlight=('YELLOW','GREEN')[bRDY])

        # DDM: VTEC
        vADC  = self._rdi_ADC.Read(13)
        vVTEC = self.ToVTEC(vADC)
        self.Printf(' %.4X/%6.3f(V)' % (vADC,vVTEC))

        # DDM: ITEC
        vADC  = self._rdi_ADC.Read(12)
        vITEC = self.ToITEC(vADC)
        self.Printf(' %.4X/%6.3f(A)' % (vADC,vITEC))

        # DDM: PTEC
        self.Printf('  %6.3f(W) ' % (vVTEC*vITEC))

        self.Printf('\n')
        self.Printf('\n ===========================        LDD          ============================= \n', bHighlight='black|darkgray')

        self._rdi.Connect()

        aStatColor = ('RED', 'GREEN')
        aDdmColor  = ('RED', 'NORMAL')

        self.Printf('              CH0           CH1            CH2            CH3            Common     \n', bHighlight='cyan')
        self.Printf(' ======= ============== ============== ============== ============== ============== \n', bHighlight='cyan')

        self.Printf(' IBIAS   ')
        vResolution = 14   # bits
        vVREFmA     = 150  # mA
        vDAC = self._rdi_IDAC.Read(0)
        self.Printf('%.4X/%05.1f(mA) ' % (vDAC, vDAC*vVREFmA/pow(2,vResolution)))
        vDAC = self._rdi_IDAC.Read(2)
        self.Printf('%.4X/%05.1f(mA) ' % (vDAC, vDAC*vVREFmA/pow(2,vResolution)))
        vDAC = self._rdi_IDAC.Read(3)
        self.Printf('%.4X/%05.1f(mA) ' % (vDAC, vDAC*vVREFmA/pow(2,vResolution)))
        vDAC = self._rdi_IDAC.Read(1)
        self.Printf('%.4X/%05.1f(mA) ' % (vDAC, vDAC*vVREFmA/pow(2,vResolution)))
        vResolution = 12   # bits
        vVREFmV     = 2510 # mA
        vDAC = self._rdi_VDAC.Read(4)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')

        self.Printf(' RSSI    ')
        vResolution = 15   # bits
        vVREFmV     = 2510 # mA
        vADC = self._rdi_ADC.Read(0)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(2)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(14)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(7)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')

        self.Printf(' HEATER+ ')
        vResolution = 12   # bits
        vVREFmV     = 2510 # mA
        vDAC = self._rdi_VDAC.Read(5)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        vDAC = self._rdi_VDAC.Read(2)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        vDAC = self._rdi_VDAC.Read(7)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        vDAC = self._rdi_VDAC.Read(6)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')

        self.Printf(' HEATER- ')
        vResolution = 12   # bits
        vVREFmV     = 2510 # mA
        vDAC = self._rdi_VDAC.Read(3)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        vDAC = self._rdi_VDAC.Read(1)
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('%.4X/%05.4f(V) ' % (vDAC, vDAC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')

        self.Printf(' MZ+     ')
        vResolution = 15   # bits
        vVREFmV     = 2510 # mA
        vADC = self._rdi_ADC.Read(1)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(4)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(8)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(9)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')

        self.Printf(' MZ-     ')
        vResolution = 15   # bits
        vVREFmV     = 2510 # mA
        vADC = self._rdi_ADC.Read(3)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(5)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(10)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        vADC = self._rdi_ADC.Read(6)
        self.Printf('%.4X/%05.4f(V) ' % (vADC, vADC*vVREFmV/pow(2,vResolution)/1000.0))
        self.Printf('\n')
