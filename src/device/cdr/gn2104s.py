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
 *    Device-CDR library: GN2104S Related.
 * HISTORY:
 *   2019.04.09        Panda.Xiong          Create
 *
******************************************************************************
"""

import sys
from common.converter import *


class GN2104S(object):
    def preloop(self):
        pass

    def _2104s_macro(self, vAddr, vCmd, aInBuf=[], vOutBufLen=0):
        'GN2104S Execute Macro'

        vUdfId    = 1
        aWriteBuf = [vAddr,vCmd] + aInBuf
        vReadLen  = 2+vOutBufLen
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        return (bSuccess, aReadBuf[2:])

    def do_2104s_read(self, args):
        '2104s_read <addr> <reg> {<len>} --- GN2104S Read Register(s)'

        self.cmd_rdi__i2cm_r(['-o16'] + args)
        self.Printf('\n')

    def do_2104s_write(self, args):
        '2104s_write <addr> <reg> {<dat> ...} --- GN2104S Write Register(s)'

        self.cmd_rdi__i2cm_w(['-o16'] + args)
        self.Printf('\n')

    def do_2104s_loaducode(self, args):
        '2104s_loaducode <addr> --- GN2104S Load UCode'

        # argument check
        try:
            if len(args) == 1:
                vAddr = ToInt(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' GN2104S[%.2X] Load UCode:' % vAddr)
        vUdfId    = 0
        aWriteBuf = [vAddr]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_2104s_macro(self, args):
        '2104s_macro <addr> <cmd> {<in0> ..} --- GN2104S Execute Macro Command'

        # argument check
        try:
            if len(args) >= 2:
                vAddr  = ToInt(args[0])
                vCmd   = ToInt(args[1])
                aInBuf = []
                for i in args[2:]:
                    aInBuf.append(ToInt(i))
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' GN2104S[%.2X] Execute Macro:' % vAddr)
        self.Printf('\n  -> Cmd    : %.2X' % vCmd)
        self.Printf('\n  -> DataIn : %s' % ToStr(aInBuf,'%.2X'))
        (bSuccess,aOutBuf) = self._2104s_macro(vAddr, vCmd, aInBuf, 0x10)
        if bSuccess:
            self.Printf('\n  -> DataOut: %s' % ToStr(aOutBuf,'%.2X'))
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_2104s_eye(self, args):
        '2104s_eye <addr> <channel> --- GN2104S Eye-Scanner on Specific Lane'

        # argument check
        try:
            if len(args) == 2:
                vAddr  = ToInt(args[0])
                vLane  = ToInt(args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        vPhaseStart  = 0    # valid range: 0~127
        vPhaseStop   = 127  # valid range: 0~127
        vPhaseStep   = 1    # valid range: 1~128
        vOffsetStart = 0    # valid range: 1~127
        vOffsetStop  = 127  # valid range: 1~127
        vOffsetStep  = 1    # valid range: 1~127
        resolution   = 0    # 0=1bit, 1=2bit, 2=4bit, 3=8bit, others=invalid
        vResolution  = pow(2, resolution)

        self.Printf('GN2104S[%.2X] Eye-Scan:\n' % vAddr)
        self.Printf(' Get Eye Scan Parameters ... ')
        vCmd    = 0x41
        aInBuf  = []
        vOutLen = 0x04
        (bSuccess,aOutBuf) = self._2104s_macro(vAddr, vCmd, aInBuf, vOutLen)
        if bSuccess:
            self.Printf('Done.\n')

            vImageAddrBase     = (aOutBuf[0]<<8) | (aOutBuf[1]<<0)
            vImageMaxSize      = (aOutBuf[2]<<8) | (aOutBuf[3]<<0)
            vNumOffsetStepsMax = int(float(vImageMaxSize)/(round((vPhaseStop-vPhaseStart+1)/vPhaseStep)*(float(vResolution)/8)))
            vNumOffsetSteps    = int(round((vOffsetStop-vOffsetStart+1)/vOffsetStep))

            self.Printf('  -> Image Base Address: 0xFC%.4X\n' % vImageAddrBase)
            self.Printf('  -> Image Maximum Size: 0x%.4X/%d (Bytes)\n'   % (vImageMaxSize, vImageMaxSize))
            self.Printf('  -> Phase Start       : %d\n'       % vPhaseStart)
            self.Printf('  -> Phase Stop        : %d\n'       % vPhaseStop)
            self.Printf('  -> Phase Step        : %d\n'       % vPhaseStep)
            self.Printf('  -> Offset Start      : %d\n'       % vOffsetStart)
            self.Printf('  -> Offset Stop       : %d\n'       % vOffsetStop)
            self.Printf('  -> Offset Step       : %d\n'       % vOffsetStep)
            self.Printf('  -> Resolution        : %d\n'       % vResolution)
            self.Printf('  -> NumOffsetStepsMax : %d\n'       % vNumOffsetStepsMax)
            self.Printf('  -> NumOffsetSteps    : %d\n'       % vNumOffsetSteps)

            self.Printf(' Get Eye Scan Image:\n')
            vStart = vOffsetStart
            if vNumOffsetSteps > vNumOffsetStepsMax:
                vStop = vOffsetStart + (vNumOffsetStepsMax-1)*vOffsetStep
            else:
                vStop = vOffsetStop
            while vStart <= vOffsetStop:
                self.Printf('\n')

                vCmd    = 0x42
                aInBuf  = [vLane, vPhaseStart, vPhaseStop, vPhaseStep, vStart, vStop, vOffsetStep, resolution]
                vOutLen = 0x02
                (bSuccess,aOutBuf) = self._2104s_macro(vAddr, vCmd, aInBuf, vOutLen)
                if not bSuccess:
                    self.Printf('Failed @[%.4X,%.4X] !\n' % (vStart, vStop))
                    break

                vImageSize = (aOutBuf[0]<<8) | (aOutBuf[1]<<0)

                for ImageAddr in range(vImageAddrBase, vImageAddrBase+vImageSize, math.ceil(vNumOffsetSteps/8)):
                    # read image buffer
                    aOffset = [0xFC, (ImageAddr>>8)&0xFF, (ImageAddr>>0)&0xFF]
                    aImageBuf = self._rdi_I2CM.Read(vAddr, aOffset, math.ceil(vNumOffsetSteps/8))

                    # display it
                    vLineBitCount = 0
                    for vByte in aImageBuf:
                        # self.Printf('%.2X' % vByte)

                        if vLineBitCount == vNumOffsetSteps:
                            vLineBitCount = 0
                            self.Printf('\n')

                        for vBitLoop in range(math.ceil(8/vResolution)-1, -1, -vResolution):
                            vLineBitCount += 1
                            vBit = (vByte >> (vResolution*vBitLoop)) & ((1<<vResolution)-1)
                            if vBit:
                                self.Printf('+')
                            else:
                                self.Printf(' ')

                    self.Printf('\n')

                vStart = vStop + vOffsetStep
                vStop  = vStart + (vNumOffsetStepsMax-1)*vOffsetStep
                if vStop > vOffsetStop:
                    vStop = vOffsetStop

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL