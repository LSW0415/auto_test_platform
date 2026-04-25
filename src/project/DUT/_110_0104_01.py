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
 *   2017.12.15         Jack.Yao          Create
 *
******************************************************************************
"""
import os
import sys
import time
import random
import collections
from common.converter import *
from common.downloader import efm8xxx
from dut.sfp import PROJECT_CMD as _RDI_CMD

COCPU_ADDR     = 0xB0


aSendCounter    = 0
aReceiveCounter = 0
class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self)

    def do_test_tec(self, args):
        'test_tec --- test tec'

        self.SwitchPage(0xC0)

        self.Printf(' TxBias   TecSetDAC  Delta  calculateDAC \n')
        while True:
            # read tx bias
            vTmp    = self.Read(0x84, 2)
            vTxBias = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            # read TEC DAC vaule
            vTmp    = self.Read(0x99, 2)
            vTecDAC = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            # read delta
            vTmp    = self.Read(0x9B, 2)
            vDelta  = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            #read  Raw DAC
            vTmp    = self.Read(0x8E, 2)
            vRawDAC = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
            #vDacVal = self._rdi_VDAC.Read(0)
            self.Printf(' %.4X   %.4X  %.4X  %.4X \n' % (vTxBias, vTecDAC, vDelta, vRawDAC))

        return False

    def do_download_cocpu_fw(self, args):
        'download_cocpu_fw <addr> <fw_path> --- Download Firmware for Specific CoCPU'

        # argument check
        try:
            if len(args) == 2:
                vAddr = ToInt(args[0])
                sFw   = args[1]
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # open & load firmware
        aFwBuf = []
        try:
            vFw = open(sFw, 'rb')
            for i in range(os.path.getsize(sFw)):
                aFwBuf.append(int(vFw.read(1).encode('hex'), 16))
            vFw.close()
        except:
            raise StandardError('Open/Load Firmware Failed: "%s"' % sFw)

        self.Printf('Force DUT into Fault-State ... ')
        self.EnterPwd(0xD1E95B93)
        self.SwitchPage(0xC0)
        self.Write(0x93, 0x01)
        time.sleep(0.5)
        if self.Read(0x7D) != 0x40:
            raise Exception('Force DUT into Enter Fault-State Failed!')
        self.Printf('Done.\n')

        # download firmware
        vSmb = efm8xxx.SMB(self._rdi_I2CM, vAddr)
        vSmb.Download(aFwBuf)

        self.Printf('Reboot DUT ... ')
        self.Reboot()
        time.sleep(0.5)
        self.Printf('Done.\n')

        # return True  : exit
        # return Others: don't exit
        return False

    def do_gmetro_init(self, args):
        'gmetro_init  --- gmetro_init'

        global  aSendCounter
        global  aReceiveCounter

        aSendCounter    = 0
        aReceiveCounter = 0
        #DAC TX1  52mV m = %8
        aDataBuf = [0x00,0x58]
        self._rdi_I2CM.Write(COCPU_ADDR, 0x01, aDataBuf)
        #DAC RX
        aDataBuf = [0x09,0x49]
        self._rdi_I2CM.Write(COCPU_ADDR, 0x05, aDataBuf)
        # enable UART TX
        self._rdi_I2CM.Write(COCPU_ADDR, 0x0F, 0x01)

        # return True  : exit
        # return Others: don't exit
        return False

    def do_gmetro_test(self, args):
        'gmetro_test  --- gmetro_test'

        global aSendCounter
        global aReceiveCounter
        # write data to buffer
        aSendDataBuf = [0x05, 0x1F, 0x2A, 0xB3, 0x64, 0x79]
        aSendDataBuf[1] = random.randint(1,0xFF)
        aSendDataBuf[2] = random.randint(1,0xFF)
        aSendDataBuf[3] = random.randint(1,0xFF)
        aSendDataBuf[4] = random.randint(1,0xFF)
        aSendDataBuf[5] = random.randint(1,0xFF)
        self.Printf('TX: %s\n' % ToStr(aSendDataBuf,'%.2X'))
        self._rdi_I2CM.Write(COCPU_ADDR, 0x17, aSendDataBuf)
        #enable send data
        self._rdi_I2CM.Write(COCPU_ADDR, 0x16, 0x01)
        while self._rdi_I2CM.Read(COCPU_ADDR, 0x16) != 0xFD :
            pass
        aSendCounter = aSendCounter + 1
        # Receive data from buffer
        '''
        while not self._rdi_I2CM.ReadBit(COCPU_ADDR, 0x10, 0):
            pass
        '''
        time.sleep(500/1000.0)
        self._rdi_I2CM.Write(COCPU_ADDR, 0x16, 0x02)
        while self._rdi_I2CM.Read(COCPU_ADDR, 0x16) != 0xFD :
            pass
        aReceiveDataBuf = self._rdi_I2CM.Read(COCPU_ADDR, 0x17, 6)
        self.Printf('RX: %s\n' % ToStr(aReceiveDataBuf,'%.2X'))
        aSendDataBuf[0] = aSendDataBuf[0] + 1
        if aSendDataBuf == aReceiveDataBuf:
            aReceiveCounter = aReceiveCounter + 1

        self.Printf('TX Counter: %d, RX Counter: %d\n' % (aSendCounter, aReceiveCounter))

        # return True  : exit
        # return Others: don't exit
        return False

    def do_gmetro_switch(self, args):
        'gmetro_switch  --- gmetro_switch'

        global aSendCounter
        global aReceiveCounter

        #switch page
        self._i2cm.Write(self._dutAddr, 0x7F, 0x02)
        #channel nummber list
        vChNumList = [27,28,29,30,31,32,33,34,35,36,37,38]

        for i in range(len(vChNumList)):
            self.Printf('switch channel %d ' % vChNumList[i])
            self._i2cm.Write(self._dutAddr, 0x95, vChNumList[i])
            self.Printf('... ')
            aSendCounter = aSendCounter + 1
            time.sleep(20)
            '''
            if self.Read(0x9D) == vChNumList[i] :
                aReceiveCounter = aReceiveCounter + 1

            while self.Read(0x7D) != 0x20 :
                time.sleep(1)
            '''
            self.Printf('Done.\n')

        self.Printf('TX Counter: %d, RX Counter: %d' % (aSendCounter, aReceiveCounter))

        # return True  : exit
        # return Others: don't exit
        return False

    def do_gmetro_test2(self, args):
        'gmetro_test2  --- gmetro_test2'

        while not self._rdi_I2CM.ReadBit(COCPU_ADDR, 0x10, 0):
            pass

        self._rdi_I2CM.Write(COCPU_ADDR, 0x16, 0x02)
        while self._rdi_I2CM.Read(COCPU_ADDR, 0x16) != 0xFD :
            pass
        aReceiveDataBuf = self._rdi_I2CM.Read(COCPU_ADDR, 0x17, 6)
        self.Printf('RX: %s\n' % ToStr(aReceiveDataBuf,'%.2X'))

        # return True  : exit
        # return Others: don't exit
        return False