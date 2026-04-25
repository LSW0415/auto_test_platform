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
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

from collections import OrderedDict
from common.converter import *
from common.utility   import *
from device.sensor.mlx90615 import MLX90615 as _TEMP_SENSOR
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='SFP28QLB')

        self._dutMaxCount = 4
        self._tempSensorTable = [0x10,0x12,0x14,0x16]
        self._tempSensor = _TEMP_SENSOR(self._rdi_I2CM)

        self._ledLoop = 0

    def GetDDM(self):
        vDDM = {}
        vDDM['EVB_TEMP']   = ToTemperature(ListToUint(self.Read(0x60,2)))
        vDDM['EVB_VCC']    = ToVCC(ListToUint(self.Read(0x62,2)))
        vDDM['DUT_VCCSET'] = []
        vDDM['DUT_VCC']    = []
        vDDM['DUT_ICC']    = []
        vDDM['DUT_TEMP']   = []
        for vLane in range(self._dutMaxCount):
            vDDM['DUT_VCCSET'].append(ToVCC(ListToUint(self.Read(0x50+vLane*2,2)), 0.001))
            vDDM['DUT_VCC'].append(ToVCC(ListToUint(self.Read(0x64+vLane*2,2))))
            vDDM['DUT_ICC'].append(ToBias(ListToUint(self.Read(0x6C+vLane*2,2)), 1.0))
            vDDM['DUT_TEMP'].append(ToTemperature(ListToUint(self.Read(0x58+vLane*2,2))))

        return vDDM

    def GetStatus(self):
        vRT_DUT_CTRL = self.Read(0x40, 5)
        vRT_DUT_STAT = self.Read(0x48, 2)

        # clear MODABS_Toggle bit(s)
        self.Write(0x48, 0x00)

        vStat = {}
        vStat['GlobalReady']    = self.ReadBit(0x79,7)
        vStat['DUT_VCCEN']      = []
        vStat['DUT_TXDIS']      = []
        vStat['DUT_RS0']        = []
        vStat['DUT_RS1']        = []
        vStat['DUT_SEL']        = []
        vStat['DUT_LED']        = []
        vStat['DUT_ABS']        = []
        vStat['DUT_ABS_TOGGLE'] = []
        vStat['DUT_RXLOS']      = []
        vStat['DUT_TXFLT']      = []
        for vLane in range(self._dutMaxCount):
            vStat['DUT_VCCEN'].append(     ReadBit(vRT_DUT_CTRL[0], 0+vLane))
            vStat['DUT_TXDIS'].append(     ReadBit(vRT_DUT_CTRL[0], 4+vLane))
            vStat['DUT_RS0'].append(       ReadBit(vRT_DUT_CTRL[1], 0+vLane))
            vStat['DUT_RS1'].append(       ReadBit(vRT_DUT_CTRL[1], 4+vLane))
            vStat['DUT_SEL'].append(       ReadBit(vRT_DUT_CTRL[2], 0+vLane))
            vStat['DUT_LED'].append(       ReadBit(vRT_DUT_CTRL[3+(vLane>>1)], (vLane&0x1)*4, vBitLen=4))
            vStat['DUT_ABS'].append(       ReadBit(vRT_DUT_STAT[0], 0+vLane))
            vStat['DUT_ABS_TOGGLE'].append(ReadBit(vRT_DUT_STAT[0], 4+vLane))
            vStat['DUT_RXLOS'].append(     ReadBit(vRT_DUT_STAT[1], 0+vLane))
            vStat['DUT_TXFLT'].append(     ReadBit(vRT_DUT_STAT[1], 4+vLane))

        return vStat

    def do_sensorSetAddr(self, args):
        'sensorSetAddr <addr> --- Set Temperature Sensor I2C Slave Address'

        # argument check
        try:
            if len(args) == 1:
                vAddr = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf('Temperature Sensor:\n')
        self.Printf(' -> Chip ID    : 0x%.8X\n' % self._tempSensor.ReadChipID())
        self.Printf(' -> New Address: ')
        self._tempSensor.SetAddr(vAddr)
        self.Printf('0x%.2X\n' % vAddr)

        if self._rdi_I2CM.Probe(vAddr):
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sensorMonitor(self, args):
        'sensorMonitor --- Temperature Sensor Monitor'

        self.Printf('===================================================================\n', bHighlight='black|darkgray')
        self.Printf('=                        Temperature Sensor                       =\n', bHighlight='black|darkgray')
        self.Printf('===================================================================\n', bHighlight='black|darkgray')
        self.Printf('    I2C        Chip         Ambient        Object         Delta    \n', bHighlight='cyan')
        self.Printf('  Address       ID        Temperature    Temperature   Temperature \n', bHighlight='cyan')
        self.Printf(' =========  ==========   =============  ============= =============\n', bHighlight='cyan')
        for vAddr in self._tempSensorTable:
            if self._rdi_I2CM.Probe(vAddr):
                vChipID      = self._tempSensor.ReadChipID()
                vTempAmbient = self._tempSensor.ReadTEMP('Ta')
                vTempObject  = self._tempSensor.ReadTEMP('To')
                self.Printf('    %.2X       %.8X   %6.3f (C)   %6.3f (C)   %6.3f (C) \n' %
                            (vAddr, vChipID, vTempAmbient, vTempObject, (vTempObject-vTempAmbient)))
            else:
                self.Printf('    %.2X       --------   ------ (C)  ------ (C)  ------ (C) \n' % vAddr)

        return self.CMD_RESULT_DONE

    def do_m(self, args):
        'm --- Monitor EVB Run-Time Information'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        vDDM  = self.GetDDM()
        vSTAT = self.GetStatus()

        self.Printf('\n')
        self.Printf('           DDM (Digital Diagnostic Monitor)                                                        \n', bHighlight='cyan')
        self.Printf('       -----------------------------------------                                                   \n', bHighlight='cyan')
        self.Printf(' Lane    VCCSET     VCC     Current  Temperature   LED             Ctrl/Status/Flag                \n', bHighlight='cyan')
        self.Printf(' ====  ========= ========= ========= ===========  =====  ========================================= \n', bHighlight='cyan')

        # Global
        self.Printf(' EVB             %6.3f V             %7.3f C           ' % (vDDM['EVB_VCC'], vDDM['EVB_TEMP']))
        self.Printf('READY', bHighlight='black|lightgreen' if vSTAT['GlobalReady'] else 'white|lightred')
        self.Printf('\n')

        # Lane
        self._ledLoop += 1
        for vLane in range(self._dutMaxCount):
            # DDM
            self.Printf(' DUT%d  %6.3f V  %6.3f V  %6.3f A   %7.3f C    ' %
                        (vLane,
                         vDDM['DUT_VCCSET'][vLane],
                         vDDM['DUT_VCC'][vLane],
                         vDDM['DUT_ICC'][vLane]/1000.0,
                         vDDM['DUT_TEMP'][vLane]))

            # LED
            aLedColor = {
                0x0: 'black|black',
                0x1: 'lightred|lightred',
                0x2: 'lightred|lightred',
                0x3: 'magenta|magenta',
                0x4: 'magenta|magenta',
                0x5: 'lightgreen|lightgreen',
                0x6: 'lightgreen|lightgreen',
            }
            vLedStat  = vSTAT['DUT_LED'][vLane]
            if vLedStat in aLedColor:
                vLedColor = aLedColor[vLedStat]
                if (vLedStat&0x1 == 1) and (self._ledLoop&0x1 == 0):
                    vLedColor = 'black|black'
            else:
                vLedColor = 'black|black'
            self.Printf('   ', bHighlight=vLedColor)
            self.Printf('    ')

            # Ctrl/Status/Flag
            aSTAT = OrderedDict([
                # Name     Highlight Color
                ('VCCEN' , 'black|lightgreen'),
                ('TXDIS' , 'white|lightred'),
                ('RS0'   , 'black|lightgreen'),
                ('RS1'   , 'black|lightgreen'),
                ('SEL'   , 'black|lightgreen'),
                ('ABS'   , 'black|lightgreen'),
                ('RXLOS' , 'white|lightred'),
                ('TXFLT' , 'white|lightred'),
            ])
            for sSTAT in aSTAT:
                if sSTAT != aSTAT.keys()[0]:
                    self.Printf('/')
                if vSTAT['DUT_'+sSTAT][vLane]:
                    self.Printf(sSTAT, bHighlight=aSTAT[sSTAT])
                else:
                    self.Printf('-'*len(sSTAT))

            self.Printf(' \n')

        return self.CMD_RESULT_DONE
