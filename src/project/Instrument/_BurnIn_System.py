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

from common.cli import *
from common.converter import *
from common.vt import *
from rdi.i2cm import rdi

import instrument
from instrument import i2cm

BACK_ADDR      = 0xFF
WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 8   # bytes

# threshold(s) for DUT protection
TEMP_HIGH = 70.0   # DegC
TEMP_LOW  = -5.0   # DegC
VCC_HIGH  = 3.465  # V
VCC_LOW   = 3.135  # V


class PROJECT_CMD(object):
    def __init__(self):
        self._instrument = instrument.Instrument()
        self._i2cm       = i2cm.I2CM(self._instrument, WRITE_DELAY_MS, WRITE_MAX_LEN, sName='BURNIN')
        self._rdi        = None
        self._vt         = VT()

    def cmdloop(self):
        if not self._i2cm.Probe(BACK_ADDR):
            raise Exception('BackBoard [%.2X] can\'t be probed!' % BACK_ADDR)

        self.run()

    def run(self):
        vBoardStat_Prev = 0x00

        self._vt.Clear()
        self._vt.SaveCursorPosition()

        # refresh, at specific interval
        interval = 5  # seconds
        while True:

            self._vt.RestoreCursorPosition()

            # refresh board status
            self._boardStat = self._i2cm.Read(BACK_ADDR, 0x41)
            if self._boardStat != vBoardStat_Prev:
                # board status changed, force clear old data
                self._vt.Clear()
                vBoardStat_Prev = self._boardStat

            # display banner
            self._vt.WriteLine('**********************************************************************************************************************************************', bHighlight='cyan')
            self._vt.WriteLine('*                                                 BurnIn-System              (TAC-GENRAY INC.)                                               *', bHighlight='cyan')
            self._vt.WriteLine('**********************************************************************************************************************************************', bHighlight='cyan')
            self._vt.WriteLine('')
            self._vt.WriteLine('              VCC     ICC                                  State     CaseTEMP   VCC            TXBIAS (mA)                  TXPWR (dBm)       ', bHighlight='lightcyan')
            self._vt.WriteLine('Board  DUT    (V)     (A)     Type          SN            Machine     (DegC)    (V)     L0     L1     L2     L3      L0     L1     L2     L3  ', bHighlight='lightcyan')
            self._vt.WriteLine('----- ----- ------- ------- --------- ---------------- ------------- -------- ------- ---------------------------  ---------------------------', bHighlight='lightcyan')

            self.refresh()
            self._vt.WriteLine('')
            self._vt.WriteLine('')
            self._vt.Write('                                            ')
            self._vt.WriteLine('----------    Press \'ESC\' to Exit    ----------', True)
            for i in range(0,interval*1000,100):
                time.sleep(0.1)
                key = self._vt.ReadKey()
                if key == -1:
                    continue
                elif key == '\x1B':
                    return
                else:
                    break

    def refresh(self):
        'refresh all board/DUT status once'

        # check status, by board
        for vBoardId in range(8):
            if ((self._boardStat>>vBoardId)&1) != 1:
                # board absent, skip this board
                continue

            # board address: 0x10~0x1E
            vBoardAddr = 0x10 + vBoardId*2

            # check board status
            if not self._i2cm.Probe(vBoardAddr):
                self._vt.Clear(1)
                self._vt.WriteLine('%d[%.2X]   (ERROR: NOT-ADDRESSED)' % (vBoardId, vBoardAddr), True)
                continue
            if self._i2cm.ReadBit(vBoardAddr,0x79,7) != 1:
                self._vt.Clear(1)
                self._vt.WriteLine('%d[%.2X]   (ERROR: NOT-READY)' % (vBoardId, vBoardAddr), True)
                self._i2cm.Write(vBoardAddr,0x40,0x00)   # disable all DUT VCC
                continue

            # init RDI
            vBoardRDI       = rdi.RDI(self._i2cm, vBoardAddr)
            vBoardRDI_I2CM  = rdi.I2CM(vBoardRDI)
            vBoardRDI_MDIOM = rdi.MDIOM(vBoardRDI)

            # cache DUT status
            vDutStat = self._i2cm.Read(vBoardAddr,0x44)
            aDutStat = [(vDutStat>>0)&1, (vDutStat>>1)&1, (vDutStat>>2)&1, (vDutStat>>3)&1]
            vDutType = self._i2cm.Read(vBoardAddr,0x45,2)
            aDutType = [(vDutType[0]>>0)&0xF, (vDutType[0]>>4)&0xF, (vDutType[1]>>0)&0xF, (vDutType[1]>>4)&0xF]

            for vDutId in range(4):
                # board
                if vDutId == 0:
                    self._vt.Write('%d[%.2X] ' % (vBoardId, vBoardAddr))
                else:
                    self._vt.Write('      ')

                # DUT
                self._vt.Write('  %d   ' % vDutId)

                # VCC
                aBuf = self._i2cm.Read(vBoardAddr, 0x64+vDutId*2, 2)
                vVCC = (aBuf[0]<<8) | (aBuf[1]<<0)
                self._vt.Write(' %5.3f  ' % ToVCC(vVCC))

                # ICC
                aBuf = self._i2cm.Read(vBoardAddr, 0x6C+vDutId*2, 2)
                vICC = ((aBuf[0]<<8) | (aBuf[1]<<0)) / 1000.0
                self._vt.Write(' %5.3f  ' % vICC)

                # type
                vDutStat = aDutStat[vDutId]
                vDutType = aDutType[vDutId]
                if vDutStat != 1:
                    self._vt.Write(' (EMPTY) ', True)
                    self._vt.Clear(1)
                    self._i2cm.WriteBit(vBoardAddr,0x40,vDutId,0)   # disable DUT VCC
                    self._vt.WriteLine('')
                    continue
                if vDutType == 0x1:
                    self._vt.Write('   SFP28  ')
                elif vDutType == 0x2:
                    self._vt.Write('  QSFP28  ')
                elif vDutType == 0x3:
                    self._vt.Write('   CFP2   ')
                elif vDutType == 0x4:
                    self._vt.Write('   CFP    ')
                else:
                    self._vt.Write(' UNKNOWN ', True)
                    self._vt.Clear(1)
                    self._i2cm.WriteBit(vBoardAddr,0x40,vDutId,0)   # disable DUT VCC
                    self._vt.WriteLine('')
                    continue

                # enable DUT VCC
                if self._i2cm.ReadBit(vBoardAddr,0x40,vDutId) == 0:
                    self._i2cm.WriteBit(vBoardAddr,0x40,vDutId,1)
                    self._vt.Write('  POWER-ON ...  ', True)
                    self._vt.Clear(1)
                    self._vt.WriteLine('')
                    continue  # skip refreshing this DUT, 'cause it may booting at max. 2 seconds

                # select DUT to conmunite
                self._i2cm.Write(vBoardAddr,0x41,(1<<vDutId))
                time.sleep(0.05)  # wait for DUT is really selected

                # check whether DUT address is ready?
                try:
                    if vDutType == 0x1:
                        self.refreshDUT_SFP(vBoardRDI_I2CM)
                    elif vDutType == 0x2:
                        self.refreshDUT_QSFP(vBoardRDI_I2CM)
                    elif vDutType in [0x3,0x4]:
                        self.refreshDUT_CFP(vBoardRDI_MDIOM, vDutId)
                    else:
                        raise Exception('Unsupported DUT Type [%X] !', vDutType)
                except AssertionError:
                    self._vt.Write('(ERROR: COMMUNICATION)', True)

                self._vt.Clear(1)
                self._vt.WriteLine('')

    def refreshDUT_SFP(self, _i2cm):
        'refresh SFPx-DUT'

        # check DUT I2C address
        if not _i2cm.Probe(0xA0) or not _i2cm.Probe(0xA2):
            self._vt.Write('(ERROR: NOT-ADDRESSED)', True)
            self._vt.Clear(1)
            return

        # SN
        self._vt.Write('%-16s ' % ToAscii(_i2cm.Read(0xA0, 0x44, 0x10)))

        # state machine
        aStateDict = {
            0x0001 : ' Initialize  ',
            0x0002 : '   LowPower  ',
            0x0004 : ' HighPowerUp ',
            0x0008 : '    TxOff    ',
            0x0010 : '   TxTurnOn  ',
            0x0020 : '    Ready    ',
            0x0040 : '    Fault    ',
            0x0080 : '  TxTurnOff  ',
            0x0100 : 'HighPowerDown',
            0x0200 : '    Reset    ',
        }
        vState = _i2cm.Read(0xA2,0x7D)
        if vState in aStateDict:
            self._vt.Write('%-13s ' % aStateDict[vState])
        else:
            self._vt.Write('%-13s ' % '   UNKNOWN')

        # CaseTEMP
        aBuf = _i2cm.Read(0xA2,0x60,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        vDDM_TEMP = ToTemperature(vADC)
        if (vDDM_TEMP<TEMP_LOW) or (vDDM_TEMP>TEMP_HIGH):
            self._vt.Write(' %6.2f ' % vDDM_TEMP, True)
        else:
            self._vt.Write(' %6.2f ' % vDDM_TEMP)
        self._vt.Write(' ')

        # VCC
        aBuf = _i2cm.Read(0xA2,0x62,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        vDDM_VCC = ToVCC(vADC)
        if (vDDM_VCC<VCC_LOW) or (vDDM_VCC>VCC_HIGH):
            self._vt.Write(' %5.3f ' % vDDM_VCC, True)
        else:
            self._vt.Write(' %5.3f ' % vDDM_VCC)
        self._vt.Write(' ')

        # TXBIAS
        aBuf = _i2cm.Read(0xA2,0x64,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        self._vt.Write('          %6.2f            ' % ToBias(vADC))

        # TXPWR
        aBuf = _i2cm.Read(0xA2,0x66,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        self._vt.Write('          %6.2f            ' % mW2dBm(ToPower(vADC)))

    def refreshDUT_QSFP(self, _i2cm):
        'refresh SFPx-DUT'

        # check DUT I2C address
        if not _i2cm.Probe(0xA0):
            self._vt.Write('(ERROR: NOT-ADDRESSED)', True)
            self._vt.Clear(1)
            return

        # SN
        self._vt.Write('%-16s ' % ToAscii(_i2cm.Read(0xA0, 0xC4, 0x10)))

        # state machine
        aStateDict = {
            0x0001 : ' Initialize  ',
            0x0002 : '   LowPower  ',
            0x0004 : ' HighPowerUp ',
            0x0008 : '    TxOff    ',
            0x0010 : '   TxTurnOn  ',
            0x0020 : '    Ready    ',
            0x0040 : '    Fault    ',
            0x0080 : '  TxTurnOff  ',
            0x0100 : 'HighPowerDown',
            0x0200 : '    Reset    ',
        }
        vState = _i2cm.Read(0xA0,0x7D)
        if vState in aStateDict:
            self._vt.Write('%-13s ' % aStateDict[vState])
        else:
            self._vt.Write('%-13s ' % '   UNKNOWN')

        # CaseTEMP
        aBuf = _i2cm.Read(0xA0,0x16,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        vDDM_TEMP = ToTemperature(vADC)
        if (vDDM_TEMP<TEMP_LOW) or (vDDM_TEMP>TEMP_HIGH):
            self._vt.Write(' %6.2f ' % vDDM_TEMP, True)
        else:
            self._vt.Write(' %6.2f ' % vDDM_TEMP)
        self._vt.Write(' ')

        # VCC
        aBuf = _i2cm.Read(0xA0,0x1A,2)
        vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
        vDDM_VCC = ToVCC(vADC)
        if (vDDM_VCC<VCC_LOW) or (vDDM_VCC>VCC_HIGH):
            self._vt.Write(' %5.3f ' % vDDM_VCC, True)
        else:
            self._vt.Write(' %5.3f ' % vDDM_VCC)
        self._vt.Write(' ')

        # TXBIAS
        for vLane in range(4):
            aBuf = _i2cm.Read(0xA0,0x2A+vLane*2,2)
            vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
            self._vt.Write('%6.2f ' % ToBias(vADC))

        # TXPWR
        for vLane in range(4):
            aBuf = _i2cm.Read(0xA0,0x32+vLane*2,2)
            vADC = (aBuf[0]<<8) | (aBuf[1]<<0)
            self._vt.Write('%6.2f ' % mW2dBm(ToPower(vADC)))

    def refreshDUT_CFP(self, _mdiom, vPortAddr):
        'refresh CFPx-DUT'

        vDutAddr = (vPortAddr<<8)|0x01

        # check DUT I2C address
        if not _mdiom.Probe(vDutAddr):
            self._vt.Write('(ERROR: NOT-ADDRESSED)', True)
            self._vt.Clear(1)
            return

        # SN
        self._vt.Write('%-16s ' % ToAscii(_mdiom.Read(vDutAddr, 0x8044, 0x10)))

        # state machine
        aStateDict = {
            0x0001 : ' Initialize  ',
            0x0002 : '   LowPower  ',
            0x0004 : ' HighPowerUp ',
            0x0008 : '    TxOff    ',
            0x0010 : '   TxTurnOn  ',
            0x0020 : '    Ready    ',
            0x0040 : '    Fault    ',
            0x0080 : '  TxTurnOff  ',
            0x0100 : 'HighPowerDown',
            0x0200 : '    Reset    ',
        }
        vState = _mdiom.Read(vDutAddr,0xA016)
        if vState in aStateDict:
            self._vt.Write('%-13s ' % aStateDict[vState])
        else:
            self._vt.Write('%-13s ' % '   UNKNOWN')

        # CaseTEMP
        vADC = _mdiom.Read(vDutAddr,0xA02F)
        vDDM_TEMP = ToTemperature(vADC)
        if (vDDM_TEMP<TEMP_LOW) or (vDDM_TEMP>TEMP_HIGH):
            self._vt.Write(' %6.2f ' % vDDM_TEMP, True)
        else:
            self._vt.Write(' %6.2f ' % vDDM_TEMP)
        self._vt.Write(' ')

        # VCC
        vADC = _mdiom.Read(vDutAddr,0xA030)
        vDDM_VCC = ToVCC(vADC)
        if (vDDM_VCC<VCC_LOW) or (vDDM_VCC>VCC_HIGH):
            self._vt.Write(' %5.3f ' % vDDM_VCC, True)
        else:
            self._vt.Write(' %5.3f ' % vDDM_VCC)
        self._vt.Write(' ')

        # TXBIAS
        for vLane in range(4):
            vADC = _mdiom.Read(vDutAddr,0xA2A0+vLane)
            self._vt.Write('%6.2f ' % ToBias(vADC))

        # TXPWR
        for vLane in range(4):
            vADC = _mdiom.Read(vDutAddr,0xA2B0+vLane)
            self._vt.Write('%6.2f ' % mW2dBm(ToPower(vADC)))
