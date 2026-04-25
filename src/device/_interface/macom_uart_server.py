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
 *    Device-Interface library.
 * HISTORY:
 *   2019.06.12        Panda.Xiong          Create
 *
******************************************************************************
"""

import sys
import os
import time
import serial
import serial.tools.list_ports as port_list
from common import logger
from common.converter import *


class MACOM_UART_SERVER(object):
    'creating an UART server that MACOM-GUI can connect to'

    def __init__(self, vInterface, fPrint, fReadKey, vPort='COM1', vBandrate=57600, sName='MACOM'):
        self._if       = vInterface
        self._port     = vPort
        self._bandrate = vBandrate
        self._name     = sName
        self._printf   = fPrint
        self._readKey  = fReadKey

        # MACOM Return Codes
        self.MACOM_OK    = 0x20
        self.MACOM_ERROR = 0x22

        self._serial  = serial.Serial(self._port, self._bandrate, timeout=0.2)

        self._log = logger.Logger(sName, logger.WARN)

    def Read(self, vAddr, vRegNo, vReadLen=1):
        try:
            vRegVal = self._if.Read(vAddr, vRegNo, vReadLen)
            self._log.Info('I2CM_R: %.2X.%.2X=%s' % (vAddr, vRegNo, ToStr(vRegVal,'%.2X')))
            if vReadLen == 1:
                return [self.MACOM_OK, vRegVal]
            else:
                return [self.MACOM_OK] + vRegVal
        except:
            self._log.Warn('I2CM_R: %.2X.%.2X=[FAIL]' % (vAddr, vRegNo))
            return [self.MACOM_ERROR]

    def Write(self, vAddr, vRegNo, aWriteBuf):
        try:
            self._if.Write(vAddr, vRegNo, aWriteBuf)
            self._log.Info('I2CM_W: %.2X.%.2X=%s' % (vAddr, vRegNo, ToStr(aWriteBuf,'%.2X')))
            return [self.MACOM_OK]
        except:
            self._log.Warn('I2CM_W: %.2X.%.2X=[FAIL]' % (vAddr, vRegNo))
            return [self.MACOM_ERROR]

    def serialRead(self, vReadLen):
        aRXD = []
        while len(aRXD) < vReadLen:
            aRead = self._serial.read(1)
            if len(aRead) == 1:
                aRXD.append(aRead[0])

            # if CTRL+C pressed, force quit
            if self._readKey() == '\x03':
                raise KeyboardInterrupt

        return aRXD

    def serve_forever(self):
        while True:
            # RX data
            aRXD    = self.serialRead(1)
            vRxHead = ((aRXD[0]>>4) & 0xF)
            vRxLen  = (aRXD[0] & 0xF)
            if (vRxHead != 0xF) or (vRxLen == 0):
                continue
            aRXD += self.serialRead(vRxLen)
            vCmd = aRXD[1]
            self._log.Debug('UART-RXD: %s' % ToStr(aRXD,'%.2X'))

            # processing data
            if vCmd == 0x2F:  # GetControllerStatus
                aTXD = [self.MACOM_OK,0x37]  # firmware version: 55
            elif vCmd == 0x28:  # ReadI2C (Byte)
                vAddr   = aRXD[2]
                vRegNo  = aRXD[3]
                aTXD = self.Read(vAddr,vRegNo)
            elif vCmd == 0x29:  # WriteI2C (Byte)
                vAddr   = aRXD[2]
                vRegNo  = aRXD[3]
                vRegVal = aRXD[4]
                aTXD = self.Write(vAddr,vRegNo, vRegVal)
            elif vCmd == 0x2B:  # GetPortValue
                vPort = aRXD[2]
                # TODO: Get Port Value
                aTXD  = [self.MACOM_OK,0xFF]
            else:
                aTXD = [self.MACOM_ERROR]

            # TX data
            vTxHead = 0xF0 | (len(aTXD)&0xF)
            aTXD = [vTxHead] + aTXD
            self._log.Debug('UART-TXD: %s' % ToStr(aTXD,'%.2X'))
            self._serial.write(aTXD)

    def start(self):
        'Start the UART sever, listening for requests from MACOM-GUI'

        self._printf(' All Available COM Ports:\n')
        allPorts = list(port_list.comports())
        for i in allPorts:
            self._printf('  -> %s\n' % i.device)
        self._printf('\n')

        try:
            if self._serial.isOpen():
                self._serial.close()
            self._serial.open()
        except serial.SerialException:
            self._printf(' Open MACOM UART-Server at %s ... Fail.\n' % self._port)
            return

        try:
            self._printf(' MACOM UART-Server is listening at %s ...\n' % self._port)
            self.serve_forever()
        except KeyboardInterrupt:
            self._printf(' Shutting down the Server ... ')
            self._serial.close()
            self._printf('Done.\n')
