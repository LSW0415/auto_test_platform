import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import i2cm
import math

class _BERT_25G(object):
    '25G-BERT: Basic'

    def __init__(self,vInstrument,vAddr=0xFFFFFFFF,sName= '25G-BERT', vLogLevel=logger.WARN):
        '25G-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = '25G-BERT'
        self._if    = i2cm.I2CM(vInstrument, sName=sName)
        self._addr  = vAddr
        self._log   = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            '25.78G'    : 0,
        }

        self._prbsModeTable = {
            'PRBS7'    : 0,
            'PRBS9'    : 1,
            'PRBS15'   : 2,
            'PRBS23'   : 3,
            'PRBS31'   : 4,
        }

        self._enableTable = {
            'Disable'    : 0,
            'Enable'    : 1,
        }
        self._polarityTable = {
            'Normal'    : 0,
            'Inverted'    : 1,
        }
        self._PreTapTable = {
            '0.00'    : 0,
            '0.05'    : 1,
            '0.10'    : 2,
            '0.15'    : 3,
        }
        self._PostTapTable = {
            '0.00'    : 0,
            '0.05'    : 1,
            '0.10'    : 2,
            '0.15'    : 3,
            '0.20'    : 4,
            '0.25'    : 5,
            '0.30'    : 6,
            '0.35'    : 7,
        }
        self.slewTable = {
            'Fastest' : 0,
            'Fast'    : 1,
            'Slow'    : 2,
            'Slowest' : 3,
        }
        self._swingTable = {
            '0%'     : 0,
            '25%'    : 1,
            '50%'    : 2,
            '75%'    : 3,
            '100%'   : 4,
        }

        if self.Read(0x7D) != 0x20:
            # BERT is not ready, force aborting
            raise Exception('BERT is Not-Ready!')
    def read_25g(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def write_25g(self, vOffset, aBuf=[]):
        self._if.Write(self._addr, vOffset, aBuf)

    def readBit_25g(self, vOffset, vBit, vBitLen=1):
        return self._if.ReadBit(self._addr, vOffset, vBit, vBitLen)

    def writeBit_25g(self, vOffset, vBit, vVal, vBitLen=1):
        self._if.WriteBit(self._addr, vOffset, vBit, vVal, vBitLen)
    def switchPage_25g(self,i2cAddr,page):
        self.write(i2cAddr,0x7F,page)
        time.sleep(0.02)

    def applyRule_25g(self):
        # force apply rules
        vRegNo = 0x80

        self.switchPage_25g(0x00)
        self.writeBit_25g(vRegNo, 7, 1)

        # wait for rules are really applied (self-clear)
        while self.readBit_25g(vRegNo, 7) != 0:
            pass

    def globalConfig_25g(self, sDateRate='25.78G', sSignalType='PAM4'):
        'BERT Global Configuration'

        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        
        vRegNo = 0x80
        self.switchPage_25g(0x00)

        vRegVal = self.read_25g(vRegNo)
        vRegVal = self.writeBit_25g(vRegVal, 2, self._dateRateTable[sDateRate])
        self.write_25g(vRegNo, [vRegVal])

        self.applyRule_25g()

class _PPG_25G(_BERT_25G):
    '25G-BERT: PPG'

    def __init__(self,vInstrument,vMaxDUT=4,sName= '25G-BERT', vLogLevel=logger.WARN):
        '25G-BERT PPG Init Driver'

        _BERT_25G.__init__(self,vInstrument,sName=sName)
        self._maxDUT = vMaxDUT

        # disable all PPG
        self.disablePPG_25G()

    def enablePPG_25G(self, vDUT=-1,bEnable=True):
        'Enable PPG'
        (vDutStart, vDutEnd) = self.getDUTRange_PPG_25G(vDUT)
        self.switchPage_25g(0x00)
        for vDUT in range(vDutStart, vDutEnd):
            vRegNo = 0x80 + vDUT*0x10
            vRegVal = self.read_25g(vRegNo)
            vRegVal = self.writeBit_25g(vRegVal, 0, bEnable)
            self.write_25g(vRegNo, [vRegVal])

    def disablePPG_25G(self, vDUT=0):
        'Disable PPG'
        self.enablePPG_25G(vDUT, False)
    def resartPPG_25G(self, vDUT=-1):
        'BEART-PPG Restart (vDUt=-1,means all DUT)'
        self.disablePPG_25G(vDUT)
        time.sleep(0.2)
        self.enablePPG_25G(vDUT)
    def getDUTRange_PPG_25G(self,vDut):
        'Get DUT Range'
        if vDut == -1:
            vDutStart = 0
            vDutEnd = self._maxDUT
        else:
            if ( vDut < 0) or (vDut >= self._maxDUT):
                raise Exception('Invalid Parameter:"vDut"!')
            vDutStart = vDut
            vDutEnd = vDut + 1
        return (vDutStart, vDutEnd)
    def config_25g(self, vDUT=-1, sPRBSMode='PRBS31'):  # , sPolarity='Normal', sPreTap='0.00', sPostTap='0.00', sSwing='0%', sSlew='Fastest'
        'BEAT-PPG Configuration (vDut=-1,means all DUT)'

        if not sPRBSMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        
        (vDutStart, vDutEnd) = self.getDUTRange_PPG_25G(vDUT)
        self.switchPage_25g(0x00)

        for vDut in range(vDutStart, vDutEnd, 1):
            vRegNo = 0x80 + vDut*0x10
            vRegVal = self.read_25g(vRegNo)
            vRegVal = self.writeBit_25g(vRegVal, 2, self._prbsModeTable[sPRBSMode])
            self.write_25g(vRegNo, [vRegVal])

        # apply rules
        self.applyRule_25g()
    
class _ED_25G(_BERT_25G):
    '25G-BERT: ED'
    def __init__(self,vInstrument,vMaxDUT=4,sName= '25G-BERT'):
        '25G-BERT ED Init Driver'

        _BERT_25G.__init__(self,vInstrument,sName=sName)
        self._maxDUT = vMaxDUT

        # record Previous ED Status
        self._edStat_Prev = None

        # disable all ED
        self.disableED_25G()
    def getDUTRange_ED_25G(self,vDut):
        'Get DUT Range'
        if vDut == -1:
            vDutStart = 0
            vDutEnd = self._maxDUT
        else:
            if ( vDut < 0) or (vDut >= self._maxDUT):
                raise Exception('Invalid Parameter:"vDut"!')
            vDutStart = vDut
            vDutEnd = vDut + 1
        return (vDutStart, vDutEnd)
    def configED_25G(self, vDUT=-1,sPattern='PRBS31'):
        'BEAT-ED Configuration (vDut=-1,means all DUT)'
        if not sPattern in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        (vDutStart, vDutEnd) = self.getDUTRange_ED_25G(vDUT)
        self.switchPage_25g(0x00)
        for vDUT in range(vDutStart, vDutEnd):
            vRegNo  = 0x8D + vDUT*0x10
            vRegVal = self.read_25g(vRegNo)
            vRegVal = self.writeBit_25g(vRegVal, 1, vDUT)
            vRegVal = self.writeBit_25g(vRegVal, 2, self._prbsModeTable[sPrbsMode])
            self.write_25g(vRegNo, [vRegVal])

        # apply rule
        self.applyRule_25g()
    def disableED_25G(self, vDUT=-1):
        'Disable ED'
        self.enableED_25G(vDUT, False)
    def enableED_25G(self, vDUT=-1,bEnable=True):
        'Enable ED'
        (vDutStart, vDutEnd) = self.getDUTRange_ED_25G(vDUT)
        self.switchPage_25g(0x00)
        for vDUT in range(vDutStart, vDutEnd):
            vRegNo = 0x8D + vDUT*0x10
            vRegVal = self.read_25g(vRegNo)
            vRegVal = self.writeBit_25g(vRegVal, 0, bEnable)
            self.write_25g(vRegNo, [vRegVal])

    def resartED_25G(self, vDUT=-1):
        'BEART-ED Restart (vDUt=-1,means all DUT)'
        self.disableED_25G(vDUT)
        time.sleep(0.2)
        self.enableED_25G(vDUT)

    def clearCountED_25D(self, vDUT=-1):
        'BEART-ED Clear Count (vDUt=-1,means all DUT)'
        (vDutStart, vDutEnd) = self.getDUTRange_ED_25G(vDUT)
        self.switchPage_25g(0x00)
        for vDUT in range(vDutStart, vDutEnd):
            self.writeBit_25g(0x8D + vDUT*0x10, 6, 0x2,vBitLen=2)
            while self.readBit_25g(0x8D+vDUT*0x10, 6,vBitLen=2) != 0:
                time.sleep(0.01)

    def getStateED_25G(self, vDUT=-1):
        'BEART-ED Get State (vDUt=-1,means all DUT)'

        vEdStatED_25G = {}
        vEdStatED_25G['RXLOS']      = [False for i in range(self._maxDUT)]
        vEdStatED_25G['RXLOL']      = [False for i in range(self._maxDUT)]
        vEdStatED_25G['TotalBit']   = [0.0 for i in range(self._maxDUT)]
        vEdStatED_25G['ErrorBit']   = [0.0 for i in range(self._maxDUT)]
        vEdStatED_25G['ErrorBitLSB'] = [0.0 for i in range(self._maxDUT)]
        vEdStatED_25G['BER_RT']      = [0.0 for i in range(self._maxDUT)]
        vEdStatED_25G['BER_AVG']     = [0.0 for i in range(self._maxDUT)]

        (vDutStart, vDutEnd) = self.getDUTRange_ED_25G(vDUT)

        for vDUT in range(vDutStart, vDutEnd, 1):
            print("Get ED State of DUT %d" % vDUT)
            
        
    


