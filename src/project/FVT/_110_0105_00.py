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
 *   CLI(Command Line Interface) for Instrument: MDIOM
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from instrument.mdiom.cmd import CLI as _CLI

WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 128 # bytes


class PROJECT_CMD(_CLI):
    def preloop(self,
                vWriteDelayMs=WRITE_DELAY_MS,
                vWriteMaxLen=WRITE_MAX_LEN):
        _CLI.preloop(self, vWriteDelayMs, vWriteMaxLen)
        self._rdi = None
        self.do_scan('')

    def do_test(self, args):
        'test --- Test for CFP-QSFP28 Adapter'

        self._vt.SaveCursorPosition()

        vCycle = 0
        while True:
            vCycle += 1

            self._vt.RestoreCursorPosition()
            self.Printf('Cycle [%d]:\n' % vCycle)

            self.Printf(' Power-Off DUT ... ')
            self._mdiom.Write(0xFFFF, 0x42, 0x72)
            self.Printf('Done.\n')

            time.sleep(1)

            self.Printf(' Power-On DUT  ... ')
            self._mdiom.Write(0xFFFF, 0x42, 0x73)
            self.Printf('Done.\n')

            time.sleep(1)

            self.Printf(' Check DUT State ... \n')
            vStateMachine_Prev = 0
            while True:
                vStateMachine = self._mdiom.Read(0x1F1F, 0xA016)
                if vStateMachine != vStateMachine_Prev:
                    self.Printf('\r  [%.4X] : ' % vStateMachine)
                    if vStateMachine == 0x01:
                        self.Printf('Initialize-State            ')
                        raise Exception('DUT state machine incorrect!')
                    elif vStateMachine == 0x02:
                        self.Printf('LowPower-State              ')
                        raise Exception('DUT state machine incorrect!')
                    elif vStateMachine == 0x04:
                        self.Printf('HighPowerUp-State           ')
                    elif vStateMachine == 0x08:
                        self.Printf('TxOff-State                 ')
                    elif vStateMachine == 0x10:
                        self.Printf('TxTurnOn-State              ')
                    elif vStateMachine == 0x20:
                        self.Printf('Ready-State                 \n')
                        break
                    elif vStateMachine == 0x40:
                        self.Printf('Fault-State                 ')
                        vFaultCode = self._mdiom.Read(0x1F1F, 0xA021)
                        self.Printf('(ErrCode=%.4X)\n' % vFaultCode)
                        if vFaultCode & (1<<0):
                            self.Printf(' -> CaseTEMP')
                        if vFaultCode & (1<<1):
                            self.Printf(' -> VCC3V3')
                        if vFaultCode & (1<<2):
                            self.Printf(' -> SI5338')
                        if vFaultCode & (1<<3):
                            self.Printf(' -> SI5326')
                        if vFaultCode & (1<<4):
                            self.Printf(' -> IN112510')
                        self.Printf('\n')
                        raise Exception('Incorrect DUT State-Machine!')
                    else:
                        self.Printf('Unknown-State [%.4X]\n' % vStateMachine)
                        raise Exception('Incorrect DUT State-Machine!')

                vStateMachine_Prev = vStateMachine
                time.sleep(0.5)
