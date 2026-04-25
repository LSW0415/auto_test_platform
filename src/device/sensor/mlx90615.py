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
 *    Device-Sensor library: MLX90615 (Temperature Sensor) Related.
 * HISTORY:
 *   2019.01.31        Panda.Xiong          Create
 *
******************************************************************************
"""

from common import logger
from common.utility import *
from common.converter import *


# register list (RAM)
RAM_REG_RawIrData     = 0x20 + 0x05  # RAW IR Data
RAM_REG_Ta            = 0x20 + 0x06  # Ambient Temperature: 1LSB = 0.02K
RAM_REG_To            = 0x20 + 0x07  # Object  Temperature: 1LSB = 0.02K

# register list (EEPROM)
EEPROM_REG_SA         = 0x10 + 0x00  # SMBus Slave Address
EEPROM_REG_PWM_Tmin   = 0x10 + 0x00  # PWM T min
EEPROM_REG_PWM_Trange = 0x10 + 0x01  # PWM T range
EEPROM_REG_Config     = 0x10 + 0x02  # Config
EEPROM_REG_Emissivity = 0x10 + 0x03  # Emissivity
EEPROM_REG_ID0        = 0x10 + 0x0E  # ID number
EEPROM_REG_ID1        = 0x10 + 0x0F  # ID number


class MLX90615(object):
    def __init__(self, vInterface, vAddr=0xB6, sChip='MLX90615'):
        self._if   = vInterface
        self._addr = vAddr
        self._chip = sChip

        self._log = logger.Logger(self._chip, logger.WARN)

    def read(self, vRegNo):
        'read register data'

        while True:
            aBuf = self._if.Read(self._addr, vRegNo, 3)
            vPEC = aBuf[2]
            vCRC = CRC8([self._addr&0xFE,vRegNo,self._addr|0x01]+aBuf[:2])
            if vCRC == vPEC:
                return ListToUint(aBuf[:2], bBigEndian=False)
            else:
                self._log.Warn('read: Reg[%.2X] PEC[%.2X] CRC[%.2X] aBuf%s' % (vRegNo,vPEC,vCRC,ToStr(aBuf,'%.2X')))

    def write(self, vRegNo, vRegVal):
        'write register data'

        aBuf = [(vRegVal>>8)&0xFF, (vRegVal>>0)&0xFF]
        aBuf.append(CRC8([self._addr&0xFE,vRegNo]+aBuf))
        self._if.write(self._addr, vRegNo, aBuf, bAckpolling=True)

    def ReadTEMP(self, vSource='To'):
        'read temperature (DegC): To(object) / Ta(ambient)'

        aRegTable = {
            'To': RAM_REG_To,
            'Ta': RAM_REG_Ta,
        }
        if vSource not in aRegTable:
            raise Exception('Invalid Temperature Source!')

        vRegVal = self.read(aRegTable[vSource])
        return (vRegVal*0.02 - 273.15)

    def ReadChipID(self):
        'read chip id'

        return (self.read(EEPROM_REG_ID0)<<16) | (self.read(EEPROM_REG_ID1)<<0)

    def SetAddr(self, vAddr):
        'set chip I2C slave address'

        self.write(EEPROM_REG_SA, vAddr)
        self._addr = vAddr
