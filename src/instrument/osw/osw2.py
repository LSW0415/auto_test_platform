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
 *    Instrument-OSW library. (Self-Made OSW)
 * HISTORY:
 *   2018.09.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common import converter
from instrument._interface.ins_nin1 import Instrument as _Instrument


class OSW2(_Instrument):
    'Instrument-OSW Driver'

    def __init__(self, vInstrument, sType='OSW', sName='OSW'):
        'OSW Init Driver'

        _Instrument.__init__(self, vInstrument, "ZOSW", "ZOSW-6102C")

        # Instrument Key
        self.InstrumentKey = 'OSW'

        # maximum supported lane table
        self.aMaxLaneTable = {
            # Hardware Version: RevA
            'OSW-6101A': (1,2),  # 1x2 OSW
            'OSW-6102A': (2,2),  # 2x2 OSW
            'OSW-6103A': (1,4),  # 1x4 OSW

            # Hardware Version: RevB
            'OSW-6101B': (1,2),  # 1x2 OSW
            'OSW-6102B': (2,2),  # 2x2 OSW
            'OSW-6103B': (1,4),  # 1x4 OSW

            # Hardware Version: RevC
            'OSW-1201C': (1,2),  # 1x2 OSW
            'OSW-1202C': (2,2),  # 2x2 OSW
            'OSW-1203C': (1,4),  # 1x4 OSW
            'OSW-1204C': (2,4),  # 2x4 OSW
            'OSW-1205C': (2,4),  # 4x4 OSW
            'OSW-1208C': (1,8),  # 1x8 OSW
            'OSW-1301C': (1,2),  # 1x2 OSW
            'OSW-1302C': (2,2),  # 2x2 OSW
            'OSW-1303C': (1,4),  # 1x4 OSW
            'OSW-1304C': (2,4),  # 2x4 OSW
            'OSW-1305C': (2,4),  # 4x4 OSW
            'OSW-1308C': (1,8),  # 1x8 OSW
            'OSW-6101C': (1,2),  # 1x2 OSW
            'OSW-6102C': (2,2),  # 2x2 OSW
            'zOSW-6102C': (2,2),  # 2x2 OSW
            'OSW-6103C': (1,4),  # 1x4 OSW
            'OSW-6104C': (2,4),  # 2x4 OSW
            'OSW-6105C': (2,4),  # 4x4 OSW
            'OSW-6108C': (1,8),  # 1x8 OSW
        }
        # print("self._type111: %s\n" % self._type,end='')
        if self._type not in self.aMaxLaneTable:
            raise Exception('Unsupported %s Type: %s' %
                            (self.InstrumentKey, self._type))

    def GetMaxChannel(self):
        'OSW Get Maximum Channel, return format: (maxInLane,maxOutLane)'

        return self.aMaxLaneTable[self._type]

    def CloseAllChannel(self):
        '(Deprecated API) OSW Close All Channel'

        pass

    def SelectChannel(self, outLane, inLane=0):
        '(Deprecated API) OSW Select Channel (start from 0)'

        self.Activate([inLane,outLane])

    def GetCurrentChannel(self, inLane=0):
        '(Deprecated API) OSW Get Current Selected Channel (start from 0)'

        (maxInLane,MaxOutLane) = self.GetMaxChannel()

        if inLane >= maxInLane:
            raise Exception('Invalid Input Lane[%d] Detected!' % inLane)

        if (self._ifRev == 0) and (self._ifRev == 1):
            if inLane == 0:
                return (self.Read(0x40)>>4)
            else:
                raise Exception('Only Support Input Lane[0]!')
        elif self._ifRev == 2:
            return self.Read(0x50+inLane)
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

    def Activate(self, channel):
        'OSW Activate Channel: [in,out]'

        if (isinstance(channel,tuple)) and (len(channel) == 2):
            (inLane,outLane) = channel
        elif (isinstance(channel,list)) and (len(channel) == 2):
            (inLane,outLane) = (channel[0],channel[1])
        else:
            raise Exception('Unsupported Channel Detected!')

        (maxInLane,MaxOutLane) = self.GetMaxChannel()

        if inLane >= maxInLane:
            raise Exception('Invalid Input Lane[%d] Detected!' % inLane)
        if outLane >= MaxOutLane:
            raise Exception('Invalid Output Lane[%d] Detected!' % outLane)
        # print("self._type222: %s\n" % self._type,end='')
        if self._ifRev == 0:
            if inLane != 0:
                raise Exception('Only Support Input Lane[0]!')
            if self._type[7] in ['1','2']:
                # OSW-xxx1x / OSW-xxx2x
                outLane += 1
        elif self._ifRev == 1:
            if inLane != 0:
                raise Exception('Only Support Input Lane[0]!')
        elif self._ifRev == 2:
            if self._type[7] == '2':
                # OSW-xxx2x
                self.Write(0x40, [outLane,(outLane+1)&0x1])
                time.sleep(0.05)
                return
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        self.Write(0x40+inLane, [outLane])
        time.sleep(0.05)

    def Activate_osw_6102c(self, channel):
        'OSW Activate Channel: [in,out]'

        if (isinstance(channel,tuple)) and (len(channel) == 2):
            (inLane,outLane) = channel
        elif (isinstance(channel,list)) and (len(channel) == 2):
            (inLane,outLane) = (channel[0],channel[1])
        else:
            raise Exception('Unsupported Channel Detected!')

        (maxInLane,MaxOutLane) = self.GetMaxChannel()

        if inLane >= maxInLane:
            raise Exception('Invalid Input Lane[%d] Detected!' % inLane)
        if outLane >= MaxOutLane:
            raise Exception('Invalid Output Lane[%d] Detected!' % outLane)
        # print("self._type222: %s\n" % self._type[7],end='')
        # print("self._type222: %s\n" % self._type[8],end='')
        if self._ifRev == 0:
            if inLane != 0:
                raise Exception('Only Support Input Lane[0]!')
            if self._type[8] in ['1','2']:
                # OSW-xxx1x / OSW-xxx2x
                outLane += 1
        elif self._ifRev == 1:
            if inLane != 0:
                raise Exception('Only Support Input Lane[0]!')
        elif self._ifRev == 2:
            if self._type[8] == '2':
                # OSW-xxx2x
                self.Write(0x40, [outLane,(outLane+1)&0x1])
                time.sleep(0.05)
                return
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        self.Write(0x40+inLane, [outLane])
        time.sleep(0.05)


    def GetStatus(self):
        'OSW Get Current Status: tuple'

        (maxInLane,MaxOutLane) = self.GetMaxChannel()

        if self._ifRev == 0:
            vStatus = (self.Read(0x40)>>4)
            aStatusTable = {
                0x1: 0,
                0x2: 1,
                0x4: 2,
                0x8: 3,
            }
            if vStatus not in aStatusTable:
                raise Exception('Unsupported OSW Status Detected!')
            return (aStatusTable[vStatus],)
        elif self._ifRev == 1:
            return (self.Read(0x40)>>4,)
        elif self._ifRev == 2:
            return tuple(self.Read(0x50,maxInLane))
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')
