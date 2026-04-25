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
 *    Device-Gearbox library: Sitrus-PAM4-DSP Related.
 * HISTORY:
 *   2019.01.31        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
from ctypes import *
from common import logger
from common.converter import *


class SITRUS_API_CALLBACK(object):
    'Sitrus API Callback Related'

    def __init__(self, vDie, vInterface, fPrint, vUDF, sName='sitrus'):
        self._die    = vDie
        self._if     = vInterface
        self._printf = fPrint
        self._udf    = vUDF

        self._log = logger.Logger(sName, logger.WARN)

    def printf(self, sMsg, bHighlight):
        sMsg = sMsg.decode()
        if bHighlight == 1:
            self._printf(sMsg, bHighlight=True)
        elif bHighlight == 2:
            self._printf(sMsg, bHighlight='white|lightred')
        else:
            self._printf(sMsg)

        return len(sMsg)

    def siapi_read(self, vDieId, vRegAddr, aRegVal, vLen):
        try:
            aOffsetBuf = UintToList(vRegAddr,16)
            aReadBuf   = self._if.Read(self._die[vDieId], aOffsetBuf, vLen)
            if vLen == 1:
                aReadBuf = [aReadBuf]
            self._log.Info('I2CM_R: %.2X.%.4X=%s' % (self._die[vDieId], vRegAddr, ToStr(aReadBuf,'%.2X')))
            for i in range(vLen):
                aRegVal[i] = c_ubyte(aReadBuf[i])
            vResult = 1
        except AssertionError:
            self._log.Warn('I2CM_R: %.2X.%.4X=[FAIL]' % (self._die[vDieId], vRegAddr))
            vResult = 0

        return vResult

    def siapi_write(self, vDieId, vRegAddr, aRegVal, vLen):
        try:
            aOffsetBuf = UintToList(vRegAddr,16)
            aWriteBuf  = []
            for i in range(vLen):
                aWriteBuf.append(aRegVal[i])
            self._if.Write(self._die[vDieId], aOffsetBuf, aWriteBuf)
            self._log.Info('I2CM_W: %.2X.%.4X=%s' % (self._die[vDieId], vRegAddr, ToStr(aWriteBuf,'%.2X')))
            vResult = 1
        except AssertionError:
            self._log.Warn('I2CM_W: %.2X.%.4X=[FAIL]' % (self._die[vDieId], vRegAddr))
            vResult = 0

        return vResult

    def siapi_cmd(self, vDieId, aTxBuf, vTxLen, aRxBuf, vRxLen):
        vUdfId    = 4
        vResult   = 0
        aWriteBuf = [self._die[vDieId], vTxLen, vRxLen, vResult]
        for i in range(vTxLen):
            aWriteBuf.append(aTxBuf[i])
        vReadLen  = len(aWriteBuf) + vRxLen + 1
        (bSuccess,aReadBuf) = self._udf.UDF(vUdfId, aWriteBuf, vReadLen)
        if bSuccess:
            for i in range(vRxLen):
                aRxBuf[i] = c_ubyte(aReadBuf[len(aWriteBuf)+i])
        else:
            self._log.Warn('SIAPI: %.2X.CMD=[FAIL]' % (self._die[vDieId]))

        return aReadBuf[3]


class Sitrus(object):
    'Sitrus-PAM4-DSP Related'

    def preloop(self, vHwMap):
        self._hwMap = vHwMap
        self._die   = self._hwMap['die']
        self._line  = self._hwMap['line']
        self._host  = self._hwMap['host']

        # get DUT supported API version
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(1, [], self._rdi.calcDataLen(32))
        if not bSuccess:
            raise Exception('Get DUT Supported API Version Failed!')
        vApiRev = ListToUint(aReadBuf[:self._rdi.calcDataLen(32)], vWidth=self._rdi._cellBitWidth)
        sApiRev = 'v%d.%d.%d' % ((vApiRev>>16)&0xFF, (vApiRev>>8)&0xFF, (vApiRev>>0)&0xFF)
        self.Printf(' ')
        self.Printf(' DSP API Version: %s ' % sApiRev, bHighlight='black|lightgreen')
        self.Printf('\n')

        # init callback
        self._api_callback = SITRUS_API_CALLBACK(self._die, self._rdi_I2CM, self.Printf, self._rdi_UDF)
        PRINTF_FUNC = CFUNCTYPE(c_int, c_char_p, c_int)
        self._printf_callback = PRINTF_FUNC(self._api_callback.printf)
        SIAPI_READ_FUNC = CFUNCTYPE(c_int, c_int, c_ushort, POINTER(c_ubyte), c_ubyte)
        self._siapi_read_callback  = SIAPI_READ_FUNC(self._api_callback.siapi_read)
        SIAPI_WRITE_FUNC = CFUNCTYPE(c_int, c_int, c_ushort, POINTER(c_ubyte), c_ubyte)
        self._siapi_write_callback = SIAPI_WRITE_FUNC(self._api_callback.siapi_write)
        SIAPI_CMD_FUNC = CFUNCTYPE(c_int, c_int, POINTER(c_ubyte), c_ubyte, POINTER(c_ubyte), c_ubyte)
        self._siapi_cmd_callback   = SIAPI_CMD_FUNC(self._api_callback.siapi_cmd)

        # register callback
        sDllName = 'sitrus_%s.dll' % sApiRev
        try:
            self._sitrus = CDLL(sDllName)
        except:
            raise Exception('Load DLL "%s" Failed!' % sDllName)
        self._sitrus.siapi_register(self._printf_callback,
                                    self._siapi_read_callback,
                                    self._siapi_write_callback,
                                    self._siapi_cmd_callback)

    def do_sitrus_download_fw(self, args):
        'sitrus_download_fw {<die>} --- Sitrus Download Firmware'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_download_fw(dieList[die]):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_config_ltx(self, args):
        '''sitrus_config_ltx <ch> <preTap> <mainTap> <postTap> <innerEye1> <innerEye2> <swing> <bias> --- Sitrus Config LTX
        <ch>       : Lane Id; (start from 0)
        <preTap>   : Coefficient PreTap;
        <mainTap>  : Coefficient MainTap;
        <postTap>  : Coefficient PostTap;
        <innerEye1>: Scale PAM lower InnerEye;
        <innerEye2>: Scale PAM upper InnerEye;
        <swing>    : Tx Swing Adjustment, Range: 0~127, 1LSB=20mV;
        <bias>     : Tx Bias  Adjustment, Range: 0~511(source), or -511~0(sink);
        '''

        vSwingUnit = 20  # mV

        # argument check
        aTaps = [0 for i in range(3)]
        try:
            if len(args) == 8:
                vLane      = ToInt(args[0])
                aTaps[0]   = ToInt(args[1])
                aTaps[1]   = ToInt(args[2])
                aTaps[2]   = ToInt(args[3])
                vInnerEye1 = ToInt(args[4])
                vInnerEye2 = ToInt(args[5])
                vSwing     = ToInt(args[6])
                vBias      = ToInt(args[7])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Config LTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %d(mV)\n' % (vSwing*vSwingUnit))
        self.Printf('  -> bias       : %d\n' % vBias)

        # get physical die & lane
        if vLane not in self._line:
            return self.CMD_RESULT_INVALID_ARGUMENT
        (vDie,vPhyLane) = self._line[vLane]

        bSuccess = self._sitrus.example_config_ltx(self._die[vDie], vPhyLane,
                                                   aTaps[0], aTaps[1], aTaps[2],
                                                   vInnerEye1, vInnerEye2,
                                                   vSwing, vBias)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_config_htx(self, args):
        '''sitrus_config_htx <ch> <preTap> <mainTap> <postTap> <innerEye1> <innerEye2> <swing> --- Sitrus Config HTX
        <ch>       : Lane Id; (start from 0)
        <preTap>   : Coefficient PreTap;
        <mainTap>  : Coefficient MainTap;
        <postTap>  : Coefficient PostTap;
        <innerEye1>: Scale PAM lower InnerEye;
        <innerEye2>: Scale PAM upper InnerEye;
        <swing>    : Tx Swing Adjustment, Range: 0~127, 1LSB=10mV;
        '''

        vSwingUnit = 10  # mV

        # argument check
        aTaps = [0 for i in range(3)]
        try:
            if len(args) == 7:
                vLane      = ToInt(args[0])
                aTaps[0]   = ToInt(args[1])
                aTaps[1]   = ToInt(args[2])
                aTaps[2]   = ToInt(args[3])
                vInnerEye1 = ToInt(args[4])
                vInnerEye2 = ToInt(args[5])
                vSwing     = ToInt(args[6])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Config HTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %d(mV)\n' % (vSwing*vSwingUnit))

        # get physical die & lane
        if vLane not in self._host:
            return self.CMD_RESULT_INVALID_ARGUMENT
        (vDie,vPhyLane) = self._host[vLane]

        bSuccess = self._sitrus.example_config_htx(self._die[vDie], vPhyLane,
                                                   aTaps[0], aTaps[1], aTaps[2],
                                                   vInnerEye1, vInnerEye2,
                                                   vSwing)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_config_lrx(self, args):
        '''sitrus_config_lrx <ch> <losA> <losD> --- Sitrus Config LRX
        <ch>       : Lane Id; (start from 0)
        <losA>     : LOS Assert    Threshold;
        <losD>     : LOS De-Assert Threshold;
        '''

        # argument check
        try:
            if len(args) == 3:
                vLane = ToInt(args[0])
                vLosA = ToInt(args[1])
                vLosD = ToInt(args[2])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Config LRX [%d]:\n' % vLane)
        self.Printf('  -> losA : %d\n' % vLosA)
        self.Printf('  -> losD : %d\n' % vLosD)

        # get physical die & lane
        if vLane not in self._line:
            return self.CMD_RESULT_INVALID_ARGUMENT
        (vDie,vPhyLane) = self._line[vLane]

        bSuccess = self._sitrus.example_config_lrx(self._die[vDie], vPhyLane, vLosA, vLosD)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_config_hrx(self, args):
        '''sitrus_config_hrx <ch> <losA> <losD> --- Sitrus Config HRX
        <ch>       : Lane Id; (start from 0)
        <losA>     : LOS Assert    Threshold;
        <losD>     : LOS De-Assert Threshold;
        '''

        # argument check
        try:
            if len(args) == 3:
                vLane = ToInt(args[0])
                vLosA = ToInt(args[1])
                vLosD = ToInt(args[2])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Config HRX [%d]:\n' % vLane)
        self.Printf('  -> losA : %d\n' % vLosA)
        self.Printf('  -> losD : %d\n' % vLosD)

        # get physical die & lane
        if vLane not in self._host:
            return self.CMD_RESULT_INVALID_ARGUMENT
        (vDie,vPhyLane) = self._host[vLane]

        bSuccess = self._sitrus.example_config_hrx(self._die[vDie], vPhyLane, vLosA, vLosD)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_config_loopback(self, args):
        'sitrus_config_loopback [enable|disable] {<die>} --- Sitrus Config Loopback'

        # argument check
        try:
            if len(args) == 1:
                dieList = self._die
            elif len(args) == 2:
                dieId   = ToInt(args[1])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()

            sStat = args[0]
            if sStat not in ['enable','disable']:
                raise Exception()

            if sStat == 'enable':
                bEnable = 1
            else:
                bEnable = 0
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Set Loopback ... [%s] \n' % sStat.upper())
        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_config_loopback(dieList[die], bEnable):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_config_prbs_generator(self, args):
        '''sitrus_config_prbs_generator <interface> <pattern> [enable|disable] {<die>} --- Sitrus Config PRBS Generator
        <interface> : =0,  Host Side;
                      =1,  Line Side;
        <pattern>   : =0x00, PRBS7;
                      =0x01, PRBS9;
                      =0x04, PRBS15;
                      =0x06, PRBS23;
                      =0x07, PRBS31;
                      =0x0B, SquareWave;
                      =0x0F, SSPRQ;
                      =0x10, PRBS7      (Inverted);
                      =0x11, PRBS9      (Inverted);
                      =0x14, PRBS15     (Inverted);
                      =0x16, PRBS23     (Inverted);
                      =0x17, PRBS31     (Inverted);
                      =0x1B, SquareWave (Inverted);
                      =0x1F, SSPRQ      (Inverted);
        '''

        aInterface = {
            0: 'HostSide',
            1: 'LineSide',
        }
        aPattern = {
            0x00: 'PRBS7',
            0x01: 'PRBS9',
            0x04: 'PRBS15',
            0x06: 'PRBS23',
            0x07: 'PRBS31',
            0x0B: 'SquareWave',
            0x0F: 'SSPRQ',
            0x10: 'PRBS7      (Inverted)',
            0x11: 'PRBS9      (Inverted)',
            0x14: 'PRBS15     (Inverted)',
            0x16: 'PRBS23     (Inverted)',
            0x17: 'PRBS31     (Inverted)',
            0x1B: 'SquareWave (Inverted)',
            0x1F: 'SSPRQ      (Inverted)',
        }

        # argument check
        try:
            if len(args) == 3:
                dieList = self._die
            elif len(args) == 4:
                dieId   = ToInt(args[3])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()

            vInterface = ToInt(args[0])
            if vInterface not in aInterface:
                raise Exception()

            vPattern = ToInt(args[1])
            if vPattern not in aPattern:
                raise Exception()

            sStat = args[2]
            if sStat not in ['enable','disable']:
                raise Exception()
            if sStat == 'enable':
                bEnable = 1
            else:
                bEnable = 0
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Set PRBS Generator ... Interface[%s], Pattern[%s], State[%s] \n' %
                    (aInterface[vInterface], aPattern[vPattern], sStat.upper()))
        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_config_prbs_generator(dieList[die], vInterface, vPattern, bEnable):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_config_prbs_checker(self, args):
        '''sitrus_config_prbs_checker <ch> <pattern> [enable|disable] {<die>} --- Sitrus Config PRBS Checker
        <ch>     : =0,  HRX0;
                   =1,  HRX1;
                   =2,  LRX0;
        <pattern>: =0x00, PRBS7;
                   =0x01, PRBS9;
                   =0x04, PRBS15;
                   =0x06, PRBS23;
                   =0x07, PRBS31;
                   =0x0F, SSPRQ;
                   =0x10, PRBS7  (Inverted);
                   =0x11, PRBS9  (Inverted);
                   =0x14, PRBS15 (Inverted);
                   =0x16, PRBS23 (Inverted);
                   =0x17, PRBS31 (Inverted);
                   =0x1F, SSPRQ  (Inverted);
        '''

        aLane = {
            0: 'HRX0',
            1: 'HRX1',
            2: 'LRX0',
        }
        aPattern = {
            0x00: 'PRBS7',
            0x01: 'PRBS9',
            0x04: 'PRBS15',
            0x06: 'PRBS23',
            0x07: 'PRBS31',
            0x0F: 'SSPRQ',
            0x10: 'PRBS7  (Inverted)',
            0x11: 'PRBS9  (Inverted)',
            0x14: 'PRBS15 (Inverted)',
            0x16: 'PRBS23 (Inverted)',
            0x17: 'PRBS31 (Inverted)',
            0x1F: 'SSPRQ  (Inverted)',
        }

        # argument check
        try:
            if len(args) == 3:
                dieList = self._die
            elif len(args) == 4:
                dieId   = ToInt(args[3])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()

            vLane = ToInt(args[0])
            if vLane not in aLane:
                raise Exception()

            vPattern = ToInt(args[1])
            if vPattern not in aPattern:
                raise Exception()

            sStat = args[2]
            if sStat not in ['enable','disable']:
                raise Exception()
            if sStat == 'enable':
                bEnable = 1
            else:
                bEnable = 0
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Set PRBS Checker ... Lane[%s], Pattern[%s], State[%s] \n' %
                    (aLane[vLane], aPattern[vPattern], sStat.upper()))
        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_config_prbs_checker(dieList[die], vLane, vPattern, bEnable):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_dump_prbs_ber(self, args):
        'sitrus_dump_prbs_ber {<die>} --- Sitrus Dump PRBS BER Result'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            vTotalCount = c_uint64(0)
            vErrorCount = c_uint64(0)
            self._sitrus.example_dump_prbs_ber(dieList[die], byref(vTotalCount), byref(vErrorCount))

            self.Printf(' Total Count           : %.6E \n' % vTotalCount.value)
            self.Printf(' Error Count           : %.6E \n' % vErrorCount.value)
            self.Printf(' Bit Error Ratio (BER) : %.6E \n' % (vErrorCount.value/vTotalCount.value))

        return self.CMD_RESULT_DONE

    def do_sitrus_dump_link_status(self, args):
        'sitrus_dump_link_status {<die>} --- Sitrus Dump Link Status'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._sitrus.example_dump_link_status(dieList[die], len(self._host), len(self._line))

        return self.CMD_RESULT_DONE

    def do_sitrus_dump_rule(self, args):
        'sitrus_dump_rule {<die>} --- Sitrus Dump Rule'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._sitrus.example_dump_rules(dieList[die], len(self._host), len(self._line))

        return self.CMD_RESULT_DONE

    def do_sitrus_dump_data(self, args):
        'sitrus_dump_data {<die>} --- Sitrus Dump DSP Raw Data'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_dump_data(dieList[die]):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_dump_snr(self, args):
        '''sitrus_dump_snr <lane> {<die>} --- Sitrus Dump DSP SNR Result
        <ch>  : =0,  HRX0;
                =1,  HRX1;
                =2,  LRX0;
        '''

        # argument check
        try:
            if len(args) == 1:
                dieList = self._die
            elif len(args) == 2:
                dieId   = ToInt(args[1])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()

            vLane = ToInt(args[0])
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.example_dump_snr(dieList[die], vLane):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_demo_cfg_loopback(self, args):
        'sitrus_demo_cfg_loopback {<die>} --- Sitrus Demo'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            if not self._sitrus.demo_cfg_loopback(dieList[die]):
                return self.CMD_RESULT_FAIL

        return self.CMD_RESULT_DONE

    def do_sitrus_set_mode(self, args):
        '''sitrus_set_mode <mode> {<die>} --- Sitrus Set Mode
        <mode>: =0,  GEARBOX;      (25.78125 Gbd/s, KR4)
                =1,  GEARBOX;      (26.56250 Gbd/s, KP4)
                =2,  NRZ_RETIMER;  (10.31250 Gbd/s, KR )
                =3,  NRZ_RETIMER;  (25.78125 Gbd/s, KR4)
                =4,  NRZ_RETIMER;  (26.56250 Gbd/s, KP4)
                =5,  PAM_RETIMER;  (25.78125 Gbd/s, KR4)
                =6,  PAM_RETIMER;  (26.56250 Gbd/s, KP4)
        '''

        # argument check
        try:
            if len(args) == 1:
                dieList = self._die
            elif len(args) == 2:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()

            vMode = ToInt(args[0])
            if vMode not in range(7):
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus: Mode[%d] ... \n' % vMode)
        vUdfId    = 3
        aWriteBuf = [vMode]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_i(self, args):
        'sitrus_i --- Sitrus Init'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Sitrus Init ... \n')
        vUdfId    = 2
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_sitrus_cmd_protocol(self, args):
        'sitrus_cmd_protocol {<die>} --- Sitrus Execute Command Protocol'

        # argument check
        try:
            if len(args) == 0:
                dieList = self._die
            elif len(args) == 1:
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        # user input
        while True:
            # try:
            self.Printf('========================================================\n', bHighlight='cyan')
            self.Printf('               Sitrus Command Protocol                  \n', bHighlight='cyan')
            self.Printf('========================================================\n', bHighlight='cyan')
            aTxBuf = ToList(self.ReadLine(' TX Data   : '), sep=' ')
            vRxLen = ToInt (self.ReadLine(' Rx Length : '))

            break
            # except:
            #    pass

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')

            vUdfId    = 4
            vResult   = 0
            vTxLen    = len(aTxBuf)
            aWriteBuf = [self._die[die], vTxLen, vRxLen, vResult] + aTxBuf
            vReadLen  = len(aWriteBuf) + vRxLen
            (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
            if bSuccess:
                vResult = aReadBuf[3]
                if vResult == 0:
                    aReadBuf = aReadBuf[len(aWriteBuf):]
                    self.Printf(' Rx Data   :')
                    for i in aReadBuf:
                        self.Printf(' 0x%.2X' % i)
                    self.Printf('\n')
                    return self.CMD_RESULT_DONE
                else:
                    self.Printf(' CMD Result: 0x%.2X' % vResult)

            self.Printf('\n')
            return self.CMD_RESULT_FAIL
