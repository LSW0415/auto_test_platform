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

import time
import datetime
from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._100g import BER as _BER


class PROJECT_CMD(_RDI_CMD,_BER):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=2, vTotalLineLane=1, sName='CFP-HOST')
        _BER.preloop(self,
                     vLineLaneBitmap=0x01, vHostLaneBitmap=0x03,
                     vDutMaxReadyTime=15,  vEdMaxReadyTime=15,
                     vDutER=6.0,           vBathtubCurve=[(-8.4,2.4E-5), (-6.0,1.0E-7), (1.8,1.0E-7), (4.2,2.4E-5)],
                     sName='CFP-HOST')

    def do_test_startup(self, args):
        'test_startup  --- test startup Initialization time'
        #set power off
        self._i2cm.Write(0xFF, 0x42, 0x72)
        #delay some time, to make sure power off
        time.sleep(1)
        #set power on
        self._i2cm.Write(0xFF, 0x42, 0x73)
        start_time = datetime.datetime.today()
        while not self._i2cm.Probe(self._dutAddr):
            pass
        while True:
            vIntL = self._i2cm.ReadBit(self._dutAddr,0x02,1)
            self.Printf('%d  ' % vIntL)
            if vIntL == 0x00:
                break
        self.Printf('.\n')
        end_time = datetime.datetime.today()
        elaps_time = (end_time - start_time).microseconds

        self.Printf('startup time: %-3.3f(ms) \n' % (1.0*elaps_time)/1000)

        # return True  : exit
        # return Others: don't exit
        return False

    def do_test_resetL(self, args):
        'test_resetL --- test resetL time'
        # set reset
        self._i2cm.Write(0xFF, 0x42, 0x71)
        time.sleep(0.04)
        self._i2cm.Write(0xFF, 0x42, 0x73)
        # return True  : exit
        # return Others: don't exit
        return False

    def do_test_lowpower(self, args):
        'test_lowpower --- test lowpower time'
        # entry lowpower mode
        self._i2cm.Write(0xFF, 0x42, 0x77)
        time.sleep(0.04)
        # disable lowpower
        self._i2cm.Write(0xFF, 0x42, 0x73)
        # return True  : exit
        # return Others: don't exit
        return False

    def do_test_modsel(self, args):
        'test_modsel  --- test modsel Disable/Enable time'

        #set VND_IO_F Mode: PushPull
        self._i2cm.WriteBit(0xFF, 0x70, 0x03, 1)
        time.sleep(0.04)

        self._i2cm.WriteBit(0xFF, 0x44, 0x05, 1)
        start_time = datetime.datetime.today()
        while self._i2cm.Probe(self._dutAddr):
            pass
        end_time = datetime.datetime.today()
        elaps_time = (end_time - start_time).microseconds
        self.Printf('modsel Disable: %-3.3f(ms),  ' % (1.0*elaps_time)/1000)

        self._i2cm.WriteBit(0xFF, 0x44, 0x05, 0)
        start_time = datetime.datetime.today()
        while not self._i2cm.Probe(self._dutAddr):
            pass
        end_time = datetime.datetime.today()
        elaps_time = (end_time - start_time).microseconds
        self.Printf('Enable: %-3.3f(ms)\n' % (1.0*elaps_time)/1000)

        # return True  : exit
        # return Others: don't exit
        return False

    def do_test_intL(self, args):
        'test_intL --- test_intL'

        # set lowpower
        self._i2cm.Write(0xFF, 0x42, 0x77)
        time.sleep(0.04)

        self.SwitchPage(0x99)

        #IntL pin ouput LOW level
        self.Write(0x88, 0xFF)
        time.sleep(0.04)
        self.Read(0x06)

        #IntL pin ouput high level
        self.Write(0x88, 0x02)
        time.sleep(0.04)
        self.Read(0x06)

        # return True  : exit
        # return Others: don't exit
        return False
