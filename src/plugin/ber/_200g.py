"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2020       TAC-GENRAY INC.       All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Plugin library: 2CH-QSFP28-BERT (BER Scanning)
 * HISTORY:
 *   2020.04.23        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
from common import logger
from common.converter import *
from common.utility   import *
import matplotlib.pyplot as plt

from instrument.bert._200g import *
from instrument.voa.voa2   import *
from instrument.opm.opm    import *
from instrument.opm.opm2   import *


class BER(object):
    def preloop(self,
                vLineLaneBitmap=0xF, vHostLaneBitmap=0xF,
                vDutMaxReadyTime=3,  vEdMaxReadyTime=3,
                vDutER=6.0,          vBathtubCurve=[(-8.4,2.4E-5), (-6.0,1.0E-7), (1.8,1.0E-7), (4.2,2.4E-5)],
                sName='100G-BERT'):
        self._name = sName
        self._lineLaneBitmap  = vLineLaneBitmap
        self._hostLaneBitmap  = vHostLaneBitmap
        self._dutMaxReadyTime = vDutMaxReadyTime
        self._edMaxReadyTime  = vEdMaxReadyTime
        self._dutER           = vDutER

        # Bathtub Curve point convertion
        self._bathtubCurve = {}
        self._bathtubCurve['X'] = []
        self._bathtubCurve['Y'] = []
        for (x,y) in vBathtubCurve:
            self._bathtubCurve['X'].append(x)
            self._bathtubCurve['Y'].append(y)

        self._log = logger.Logger(sName, logger.WARN)

    def _berFigureInit(self):
        # reset figure buffer
        self._aRXPWR = [[] for vLane in range(self._totalHostLane)]
        self._aBER   = [[] for vLane in range(self._totalHostLane)]

        # create a new figure, and turn on interactive mode
        plt.figure(figsize=(8,5.5))
        plt.ion()

        # toggle full-screen
        # mng = plt.get_current_fig_manager()
        # mng.full_screen_toggle()

        # display title & X/Y label
        plt.title('BER  vs  Received Power (OMA)\n(PN=%s, SN=%s)' % (self._vendorPN, self._vendorSN))
        plt.xlabel('Received Power (OMA), dBm')
        plt.ylabel('BER (Bit Error Ratio)')
        plt.yscale('log')   # Y scale uses log format
        plt.minorticks_on()
        plt.grid(True, color='#DDDDDD', linewidth=0.2) # turn-on grid display

        # dynamic change X/Y display range
        x_min = math.floor(min(self._bathtubCurve['X'])) + 0
        x_max = math.floor(max(self._bathtubCurve['X'])) + 1
        y_min = min(self._bathtubCurve['Y']) / 2
        y_max = max(self._bathtubCurve['Y']) * 2
        vXticks = GetList(x_min, x_max, vNumPoint=50)
        plt.xticks(vXticks, rotation='vertical')
        plt.axis([x_min, x_max, y_min, y_max])

        # draw BER limit line
        y_limit = max(self._bathtubCurve['Y'])
        X = [x_min,   x_max]
        Y = [y_limit, y_limit]
        plt.plot(X, Y, linestyle='--', color='blue', linewidth=2)

        # draw bathtub curve
        plt.plot(self._bathtubCurve['X'],
                 self._bathtubCurve['Y'],
                 linestyle='-',
                 color='red',
                 linewidth=2)

        # force draw the figure
        self._berFigureSleep(0.1)

    def _berFigureDraw(self, aRXPWR, aBER):
        # parse input data:
        #  *) Convert RXPWR to OMA;
        #  *) ignore LOS/LOL lanes;
        #  *) ignore BER=0 lanes;
        aOMA = [AOP2OMA(i, self._dutER) for i in aRXPWR]
        for vLane in range(self._totalHostLane):
            if isinstance(aBER[vLane],float) and (aBER[vLane]>0.0):
                self._aRXPWR[vLane].append(aOMA[vLane])
                self._aBER[vLane].append(aBER[vLane])

        # dymanic calculate figure display range
        aRXPWR_Min = [100.0  for vLane in range(self._totalHostLane)]
        aRXPWR_Max = [-100.0 for vLane in range(self._totalHostLane)]
        aBER_Min   = [1E-4   for vLane in range(self._totalHostLane)]
        aBER_Max   = [1E-100 for vLane in range(self._totalHostLane)]
        for vLane in range(self._totalHostLane):
            if len(self._aRXPWR[vLane]) > 0:
                aRXPWR_Min[vLane] = min(self._aRXPWR[vLane])
                aRXPWR_Max[vLane] = max(self._aRXPWR[vLane])
            if len(self._aBER[vLane]) > 0:
                aBER_Min[vLane]   = min(self._aBER[vLane])
                aBER_Max[vLane]   = max(self._aBER[vLane])
        vRXPWR_Min = min(aRXPWR_Min)
        vRXPWR_Max = max(aRXPWR_Max)
        vBER_Min   = min(aBER_Min)
        vBER_Max   = max(aBER_Max)
        if vRXPWR_Min > vRXPWR_Max:
            vRXPWR_Min = -40.0
            vRXPWR_Max = 0.0
        if vBER_Min > vBER_Max:
            vBER_Min = 1E-15
            vBER_Max = 1E-3

        # for diagnostic usage
        self._log.Info('aRXPWR    : %s' % ToStr(aRXPWR,'%.2f'))
        # self._log.Info('aBER      : %s' % ToStr(aBER,'%.2E'))
        self._log.Info('aOMA      : %s' % ToStr(aOMA,'%.2f'))
        self._log.Info('aRXPWR_Min: %s' % ToStr(aRXPWR_Min,'%.2f'))
        self._log.Info('aRXPWR_Max: %s' % ToStr(aRXPWR_Max,'%.2f'))
        self._log.Info('aBER_Min  : %s' % ToStr(aBER_Min,'%.2E'))
        self._log.Info('aBER_Max  : %s' % ToStr(aBER_Max,'%.2E'))
        self._log.Info('Range     : [%.2f,%.2f,%.6E,%.6E] ' % (vRXPWR_Min,vRXPWR_Max,vBER_Min,vBER_Max))

        # clear figure
        plt.cla()

        # display title & X/Y label
        plt.title('BER  vs  Received Power (OMA)\n(PN=%s, SN=%s)' % (self._vendorPN, self._vendorSN))
        plt.xlabel('Received Power (OMA), dBm')
        plt.ylabel('BER (Bit Error Ratio)')
        plt.yscale('log')   # Y scale uses log format
        plt.minorticks_on()
        plt.grid(True, color='#DDDDDD', linewidth=0.2) # turn-on grid display

        # dynamic change X/Y display range
        vRXPWR_Min = min(math.floor(vRXPWR_Min+0), math.floor(min(self._bathtubCurve['X']))+0)
        vRXPWR_Max = max(math.floor(vRXPWR_Max+1), math.floor(max(self._bathtubCurve['X']))+1)
        vBER_Min   = min(vBER_Min/2, min(self._bathtubCurve['Y'])/2)
        vBER_Max   = max(vBER_Max*2, max(self._bathtubCurve['Y'])*2)
        self._log.Info('Range: [%.2f,%.2f,%.2E,%.2E] ' % (vRXPWR_Min,vRXPWR_Max,vBER_Min,vBER_Max))
        vXticks = GetList(vRXPWR_Min, vRXPWR_Max, vNumPoint=50)
        plt.xticks(vXticks, rotation='vertical')
        plt.axis([vRXPWR_Min, vRXPWR_Max, vBER_Min, vBER_Max])

        # draw BER limit line
        X = [vRXPWR_Min, vRXPWR_Max]
        Y = [max(self._bathtubCurve['Y']),   max(self._bathtubCurve['Y'])]
        plt.plot(X, Y, linestyle='--', color='blue', linewidth=2)

        # draw bathtub curve
        plt.plot(self._bathtubCurve['X'],
                 self._bathtubCurve['Y'],
                 linestyle='-',
                 color='red',
                 linewidth=2)

        # draw BER line, for all lanes
        for vLane in range(len(self._aRXPWR)):
            plt.plot(self._aRXPWR[vLane][:len(self._aBER[vLane])],
                     self._aBER[vLane],
                     'o--',
                     label='CH%d'%vLane)

        # display legend of BER line
        plt.legend(loc="lower right")

        # force draw the figure
        self._berFigureSleep(0.1)

    def _berFigureSleep(self, vSecond):
        # fix label incorrect issue
        plt.tight_layout()

        # delay, to give CPU to matplotlib to refresh figure
        plt.pause(vSecond)

    def _berFigureEnd(self):
        vDDM = self.GetDDM()

        # create log directory
        sBerDir = self._logDir + 'BER/'
        if not os.path.exists(sBerDir):
            os.makedirs(sBerDir)

        # add figure description
        sTime = time.strftime("%Y/%m/%d %H:%M:%S", time.localtime())
        plt.title('BER  vs  Received Power (OMA)\n(PN=%s, SN=%s)\nCaseTEMP=%.2f(C), VCC=%.2f(V), TestTime=%s' %
                  (self._vendorPN, self._vendorSN, vDDM['CaseTEMP'], vDDM['VCC'], sTime))
        self._berFigureSleep(0.1)

        # save figure
        sTime = sTime.replace('/','').replace(' ','-').replace(':','')
        sFigureFile = sBerDir + sTime + '.png'
        plt.savefig(sFigureFile, dpi=300)

    def do_BER(self, args):
        'BER --- Scan BER'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('          BER Scan Parameter Configuration              \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('DUT Parameters:\n')
                sDutHostSignalType =       self.ReadLine(' Signal Type               (Host Side)   [NRZ|PAM4] : ')
                sDutLineSignalType =       self.ReadLine(' Signal Type               (Line Side)   [NRZ|PAM4] : ')
                vDutRXPWR_Offset   = float(self.ReadLine(' DDM RXPWR Offset          (dBm)                    : '))
                vDutMaxReadyTime   =   int(self.ReadLine(' DUT RX Maximum Ready Time (Second)                 : '))
                vDutER             = float(self.ReadLine(' DUT ER                    (dB)                     : '))
                aSignalTypeTable = ['NRZ', 'PAM4']
                if sDutHostSignalType not in aSignalTypeTable:
                    raise Exception()
                if sDutLineSignalType not in aSignalTypeTable:
                    raise Exception()
                if vDutMaxReadyTime == 0:
                    vDutMaxReadyTime = self._dutMaxReadyTime
                if vDutER > 0:
                    self._dutER = vDutER

                self.Printf('BERT Parameters:\n')
                sBertDataRate   =     self.ReadLine(' Data Rate    [40GE|100GE|OUT4|KR4|KP4]          : ')
                sBertPattern    =     self.ReadLine(' PRBS Pattern [PRBS7|PRBS9|PRBS15|PRBS23|PRBS31] : ')
                vEdMaxReadyTime = int(self.ReadLine(' ED Maximum Ready Time   (Second)                : '))
                if vEdMaxReadyTime == 0:
                    vEdMaxReadyTime = self._edMaxReadyTime

                self.Printf('BER Scan Parameters:\n')
                vAttStart     = float(self.ReadLine(' VOA Attenuation Start (dB)    : '))
                vAttStop      = float(self.ReadLine(' VOA Attenuation Stop  (dB)    : '))
                vAttStep      = float(self.ReadLine(' VOA Attenuation Step  (dB)    : '))
                vBerPointTime =   int(self.ReadLine(' Point Test Time       (second): '))
                if vBerPointTime == 0:
                    vBerPointTime = 5
                if (vAttStart < 0) or (vAttStop < 0):
                    raise Exception()
                if (vAttStop >= vAttStart) and (vAttStep <= 0):
                    raise Exception()
                if (vAttStart >= vAttStop) and (vAttStep >= 0):
                    raise Exception()

                break
            except:
               pass

        self.LogStart()

        # calculate line lane shift bits, for PAM4 signal
        vLineLaneShiftBit_PAM4 = 0
        if (sDutHostSignalType == 'NRZ') and (sDutLineSignalType == 'PAM4'):
            if self._lineLaneBitmap == 0x01:
                if self._hostLaneBitmap == 0x03:
                    vLineLaneShiftBit_PAM4 = 1
                elif self._hostLaneBitmap == 0x0F:
                    vLineLaneShiftBit_PAM4 = 2
                elif self._hostLaneBitmap == 0xFF:
                    vLineLaneShiftBit_PAM4 = 3
                else:
                    raise Exception('Unsupported Host/Line Lane Ratio!')

        self.Printf('\n')
        self.Printf('DUT Parameters:\n')
        self.Printf(' Total Lane Count  (Host Side): %d\n'             % self._totalHostLane)
        self.Printf(' Total Lane Count  (Line Side): %d\n'             % self._totalLineLane)
        self.Printf(' Total Lane Bitmap (Host Side): 0x%.4X\n'         % self._hostLaneBitmap)
        self.Printf(' Total Lane Bitmap (Line Side): 0x%.4X\n'         % self._lineLaneBitmap)
        self.Printf(' Signal Type       (Host Side): %s\n'             % sDutHostSignalType)
        self.Printf(' Signal Type       (Line Side): %s\n'             % sDutLineSignalType)
        self.Printf(' DDM RXPWR Offset             : %5.2f (dBm)\n'    % vDutRXPWR_Offset)
        self.Printf(' DUT RX Maximum Ready Time    : %-4d  (Second)\n' % vDutMaxReadyTime)
        self.Printf('BERT Parameters:\n')
        self.Printf(' Data Rate                    : %s\n'             % sBertDataRate)
        self.Printf(' Test Pattern                 : %s\n'             % sBertPattern)
        self.Printf(' ED Maximum Ready Time        : %-4d  (Second)\n' % vEdMaxReadyTime)
        self.Printf('BER Scan Parameters:\n')
        self.Printf(' VOA Attenuation (Start)      : %5.2f (dB)\n'     % vAttStart)
        self.Printf(' VOA Attenuation (Stop)       : %5.2f (dB)\n'     % vAttStop)
        self.Printf(' VOA Attenuation (Step)       : %5.2f (dB)\n'     % vAttStep)
        self.Printf(' Point Test Time              : %-4d  (Second)\n' % vBerPointTime)
        self.Printf('\n')

        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                         Connection (BER Scanning)                                       \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('                                                          50%   --------                 \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |                \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | DUT-TX | -> | VOA | -> | Spliter | --        --------      ---------  \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX | -> | BERT-ED | \n', bHighlight='cyan')
        self.Printf('                                                          50%    -------      ---------  \n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init OPM ................. ')
        if self._totalLineLane == 1:
            self._opm = OPM('OPM')
        else:
            self._opm = OPM2(self._instrument, sType='OPM')
        self.Printf('Done.\n')

        self.Printf('Init VOA ................. ')
        self._voa = VOA2(self._instrument, sType='VOA')
        self.Printf('Done.\n')

        self.Printf('Init BERT-PPG ............ ')
        self._bert_ppg = PPG(self._instrument, vDutId=(self._dutAddr>>8)&0xFF, sName=self._name)
        self._bert_ppg.GlobalConfig(sDateRate=sBertDataRate)
        self._bert_ppg.Config(vLane=-1, sSignalType=sDutHostSignalType, sPattern=sBertPattern)
        self.Printf('Done.\n')

        self.Printf('Init BERT-ED ............. ')
        self._bert_ed = ED(self._instrument, vDutId=(self._dutAddr>>8)&0xFF, sName=self._name)
        self._bert_ed.GlobalConfig(sDateRate=sBertDataRate)
        self._bert_ed.Config(vLane=-1, sSignalType=sDutHostSignalType, sPattern=sBertPattern)
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('Enable BERT-PPG .......... ')
        self._bert_ppg.Enable()
        self.Printf('Done.\n')
        self.Printf('Wait DUT Ready ........... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')
        self.Printf('Init BER Figure .......... ')
        self._berFigureInit()
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('BER Scanning:\n')
        self.Printf('  VOA              OPM (dBm)                         BERT-ED (BER)                       \n', bHighlight='cyan')
        self.Printf('-------   -------------------------    ------------------------------------------------- \n', bHighlight='cyan')
        self.Printf('ATT(dB)    CH0    CH1    CH2    CH3       CH0          CH1          CH2          CH3     \n', bHighlight='cyan')
        self.Printf('=======  ====== ====== ====== ======  ============ ============ ============ ============\n', bHighlight='cyan')
        for vATT in GetList(vAttStart,vAttStop,vAttStep):
            # set attenuation
            self.Printf(' %5.2f   ' % vATT)
            self._voa.SetAttenuation(vATT)
            self._berFigureSleep(1)

            # read OPM power
            aRXPWR = []
            if self._totalLineLane == 1:
                # single lane, always read the channel (wavelength=1310nm)
                self.Printf('------ ------ ------ ')
                vOPM = self._opm.GetPower(vLane=-1,vWavelength=1310) + vDutRXPWR_Offset
                aRXPWR.append(vOPM)
                self.Printf('%6.2f ' % vOPM)
            else:
                for vLane in range(self._totalLineLane):
                    if ReadBit(self._lineLaneBitmap,vLane) == 0:
                        self.Printf('------ ')
                    else:
                        self._berFigureSleep(0.1)
                        vOPM = self._opm.GetPower(vLane) + vDutRXPWR_Offset
                        aRXPWR.append(vOPM)
                        self.Printf('%6.2f ' % vOPM)
            self.Printf(' ')

            # enable BERT-ED
            self._bert_ed.Enable()

            # wait for DUT RX ready
            bExit = True
            self._vt.SaveCursorPosition()
            for vTime in range(vDutMaxReadyTime):
                bReady = True
                vSTAT_DUT = self.GetStatus()
                for vLane in range(self._totalLineLane):
                    if ReadBit(self._lineLaneBitmap,vLane) == 0:
                        continue
                    bRXLOS_DUT = vSTAT_DUT['RXLOS'][vLane]
                    bRXLOL_DUT = vSTAT_DUT['RXLOL'][vLane]
                    if not (bRXLOS_DUT or bRXLOL_DUT):
                        bExit = False
                    if bRXLOS_DUT or bRXLOL_DUT:
                        bReady = False
                        break
                if bReady:
                    break
                self._berFigureSleep(1)
                self._vt.RestoreCursorPosition()
                self.Printf('         Wait for DUT RX Ready ....... %d/%d         ' % (vTime,vDutMaxReadyTime), bHighlight='lightcyan|darkgray')
            self._vt.RestoreCursorPosition()
            self._vt.Clear(1)

            if not bExit:
                # wait for BERT-ED ready
                bExit = True
                self._vt.SaveCursorPosition()
                for vTime in range(vEdMaxReadyTime):
                    bReady = True
                    vSTAT_ED = self._bert_ed.GetState()
                    for vLane in range(self._totalHostLane):
                        if ReadBit(self._hostLaneBitmap,vLane) == 0:
                            continue
                        vRXLOS = vSTAT_ED['RXLOS'][vLane]
                        vRXLOL = vSTAT_ED['RXLOL'][vLane]
                        if not (vRXLOS or vRXLOL):
                            bExit = False
                        if vRXLOS or vRXLOL:
                            bReady = False
                            break
                    if bReady:
                        break
                    self._berFigureSleep(1)
                    self._vt.RestoreCursorPosition()
                    self.Printf('         Wait for BERT-ED Ready ...... %d/%d         ' % (vTime,vEdMaxReadyTime), bHighlight='lightcyan|darkgray')
                self._vt.RestoreCursorPosition()
                self._vt.Clear(1)

            if not bExit:
                # wait for BERT-ED BER point test done
                self._vt.SaveCursorPosition()
                for vTime in range(0,vBerPointTime,1):
                    self._berFigureSleep(1)
                    self._vt.RestoreCursorPosition()
                    self.Printf('         BERT-ED BER Testing ......... %d/%d         ' % (vTime,vBerPointTime), bHighlight='lightcyan|darkgray')
                self._vt.RestoreCursorPosition()
                self._vt.Clear(1)

            # BERT-ED: Get BER Result
            bExit = True
            aBER  = []
            vSTAT_DUT = self.GetStatus()
            vSTAT_ED  = self._bert_ed.GetState()
            for vLane in range(self._totalHostLane):
                if ReadBit(self._hostLaneBitmap,vLane) == 0:
                    self.Printf('-'*12)
                else:
                    bRXLOS_DUT = False
                    bRXLOL_DUT = False
                    if sDutLineSignalType == 'NRZ':
                        if vLane < len(vSTAT_DUT['RXLOS']):
                            bRXLOS_DUT = vSTAT_DUT['RXLOS'][vLane]
                            bRXLOL_DUT = vSTAT_DUT['RXLOL'][vLane]
                    elif sDutLineSignalType == 'PAM4':
                        bRXLOS_DUT = vSTAT_DUT['RXLOS'][vLane>>vLineLaneShiftBit_PAM4]
                        bRXLOL_DUT = vSTAT_DUT['RXLOL'][vLane>>vLineLaneShiftBit_PAM4]
                    bRXLOS_ED  = vSTAT_ED['RXLOS'][vLane]
                    bRXLOL_ED  = vSTAT_ED['RXLOL'][vLane]
                    vBER_RT    = vSTAT_ED['BER_RT'][vLane]
                    if bRXLOS_DUT:
                        self.Printf('  DUT-RXLOS ', bHighlight='white|lightred')
                        aBER.append('DUT-RXLOS')
                    elif bRXLOL_DUT:
                        self.Printf('  DUT-RXLOL ', bHighlight='white|lightred')
                        aBER.append('DUT-RXLOL')
                    elif bRXLOS_ED:
                        self.Printf(' BERT-RXLOS ', bHighlight='white|lightred')
                        aBER.append('BERT-RXLOS')
                    elif bRXLOL_ED:
                        self.Printf(' BERT-RXLOL ', bHighlight='white|lightred')
                        aBER.append('BERT-RXLOL')
                    else:
                        self.Printf('%-12.6E' % vBER_RT)
                        aBER.append(vBER_RT)
                    if not (bRXLOS_DUT or bRXLOL_DUT):
                        bExit = False
                self.Printf(' ')

            # dynamic draw BER figure
            if (sDutHostSignalType == 'NRZ') and (sDutLineSignalType == 'PAM4'):
                aRXPWR = [aRXPWR[vLane>>vLineLaneShiftBit_PAM4] for vLane in range(self._totalHostLane)]
            self._berFigureDraw(aRXPWR, aBER)

            # disable BERT-ED
            self._bert_ed.Disable()

            self.Printf('\n')

            if bExit:
                break

        self.Printf('\n')
        self.Printf('Disable BERT-PPG ......... ')
        self._bert_ppg.Disable()
        self.Printf('Done.\n')
        self.Printf('Save BER Figure .......... ')
        self._berFigureEnd()
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('================\n', bHighlight='lightgreen')
        self.Printf('      DONE      \n', bHighlight='lightgreen')
        self.Printf('================\n', bHighlight='lightgreen')

        self.LogEnd()
