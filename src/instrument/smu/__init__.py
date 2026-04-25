"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2022      TAC-GENRAY INC.      All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Instrument-SMU (SourceMeter) library.
 * HISTORY:
 *   2022.10.24        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import serial
import statistics
from common.converter import *


class SMU():
    'SMU Instrument Driver'

    def __init__(self, vInstrument, sComPort='COM1', vBaudRate=9600, sName='SMU'):
        'SMU Init Driver'

        # Instrument Key
        self.InstrumentKey = 'SMU'

        self._name           = sName
        self._supportedModes = ('V','I')
        self._sourceMode     = None
        self._measureMode    = None
        self._sourceRT       = 0.0

        try:
            self._smu = serial.Serial(port=sComPort,
                                      baudrate=vBaudRate,
                                      bytesize=8,
                                      stopbits=1,
                                      parity=serial.PARITY_NONE,
                                      timeout=0.5)
        except:
            raise Exception('Open SMU at "%s" Failed!' % sComPort)

        # default, enable beeper
        self.execCmd(':SYST:BEEP:STAT ON')

        # make sure output off
        self.SetOutputState(False)

    # 断开COM口连接
    def disconnect_com(self):
       if self._smu and self._smu.is_open:
            self._smu.close()  # 关闭串口
            print(f"已断开 {self._smu.port} 的连接")
       else:
            print("串口未打开，无需断开") 
        

    def execCmd(self, sCmd, bRxData=False):
        # tx command
        if sCmd != '':
            sCmd += '\n'
            self._smu.write(sCmd.encode('utf8'))
            time.sleep(0.01)  # wait for instrument responding

        # rx data
        if bRxData:
            return self._smu.readline().decode('utf8')
        
    def execCmd_test(self, sCmd, bRxData=False):
        # tx command
        if sCmd != '':
            sCmd += '\n'
            self._smu.write(sCmd.encode('utf8'))
            # time.sleep(0.01)  # wait for instrument responding

        # rx data
        if bRxData:
            return self._smu.readline().decode('utf8')

    def getMeasure(self):
        '''
            SMU Get Measure Result.
             Return: Voltage Value, unit of Volt; (MeasureMode='V')
                     Current Value, unit of Amp;  (MeasureMode='I')
        '''

        # trigger to acquire reading data
        try:
            float(self.execCmd_test(':READ?',True).split('\n')[0])
        except Exception as e:
            print(e)
            
        return float(self.execCmd_test(':READ?',True).split('\n')[0])
    
    def getMeasure_test(self):
        '''
            SMU Get Measure Result.
             Return: Voltage Value, unit of Volt; (MeasureMode='V')
                     Current Value, unit of Amp;  (MeasureMode='I')
        '''

        # trigger to acquire reading data
        return float(self.execCmd(':READ?',True).split('\n')[0])

    def SetMode(self, sSrcMode, sMeasureMode, vMaxLimit, vRange='AUTO'):
        '''
            SMU Set Working-Mode.   
             <sSrcMode>     : Source  Mode; ('V' | 'I')
             <sMeasureMode> : Measure Mode; ('V' | 'I')
             <vMaxLimit>    : Measure Maximum Limit Value;
                               Voltage Value, unit of Volt; (MeasureMode='V')
                               Current Value, unit of Amp;  (MeasureMode='I')
             <vRange>       : Measure Range Value; (Valid for Voltage Measure Only)
                               Voltage Value, unit of Volt; (MeasureMode='V')
                               Current Value, unit of Amp;  (MeasureMode='I')
        '''

        if sSrcMode not in self._supportedModes:
            raise Exception('Unsupported Source Mode!')
        if sMeasureMode not in self._supportedModes:
            raise Exception('Unsupported Measure Mode!')

        # make sure output off
        self.SetOutputState(False)

        # reset SMU to default
        self.execCmd('*RST')

        # config source
        if sSrcMode == 'V':
            # source: Voltage
            self.execCmd(':SOUR:FUNC VOLT')             # select voltage source
            self.execCmd(':SOUR:VOLT:MODE FIXED')       # select fixed voltage source mode
            self.execCmd(':SOUR:VOLT:RANG:AUTO ON')     # set source output auto-range
            self.execCmd(':SOUR:VOLT:LEV 0')            # set default source output level
        elif sSrcMode == 'I':
            # source: Current
            self.execCmd(':SOUR:FUNC CURR')             # select current source
            self.execCmd(':SOUR:CURR:MODE FIXED')       # select fixed current source mode
            self.execCmd(':SOUR:CURR:RANG:AUTO ON')     # set source output auto-range
            self.execCmd(':SOUR:CURR:LEV 0')            # set default source output level

        # config measure
        if sMeasureMode == 'V':
            # measure: Voltage
            self.execCmd(':SENS:FUNC "VOLT"')               # voltage measure function
            self.execCmd(':SENS:VOLT:PROT %f' % vMaxLimit)  # voltage measure compliance
            self.execCmd(':SENS:VOLT:RANG %f' % vRange)     # voltage measure range
            self.execCmd(':FORM:ELEM VOLT')                 # voltage only
        elif sMeasureMode == 'I':
            # measure: Current
            self.execCmd(':SENS:FUNC "CURR"')               # current measure function
            self.execCmd(':SENS:CURR:PROT %f' % vMaxLimit)  # current measure compliance
            self.execCmd(':SENS:CURR:RANG:AUTO ON')         # current measure auto-range
            self.execCmd(':FORM:ELEM CURR')                 # current only

        # record current mode
        self._sourceMode  = sSrcMode
        self._measureMode = sMeasureMode

    def SetSource(self, vData):
        '''
            SMU Set Source Value.
             <vData>: Voltage Value, unit of Volt; (SourceMode='V')
                      Current Value, unit of Amp;  (SourceMode='I')
        '''

        if self._sourceMode == 'V':
            self.execCmd(':SOUR:VOLT:LEV %f' % vData)
        elif self._sourceMode == 'I':
            self.execCmd(':SOUR:CURR:LEV %.8f' % vData)
        self._sourceRT = vData

    def GetMeasure(self, vTolerance=0.01):
        '''
            SMU Get Measure Result.
             Return: Voltage Value, unit of Volt; (MeasureMode='V')
                     Current Value, unit of Amp;  (MeasureMode='I')
        '''

        aDataBuf = [0 for i in range(5)]
        for i in range(5):
            aDataBuf[i] = self.getMeasure()

        if abs(max(aDataBuf)-min(aDataBuf)) > vTolerance:
            # assume maximum measure data ready time: 1000ms
            for i in range(100):
                for j in range(len(aDataBuf)-1):
                    aDataBuf[j] = aDataBuf[j+1]
                aDataBuf[len(aDataBuf)-1] = self.getMeasure()
                if abs(max(aDataBuf)-min(aDataBuf)) <= vTolerance:
                    # measure data stable
                    break
                time.sleep(0.01)
        return statistics.mean(aDataBuf)
    
    def GetMeasure_test(self, vTolerance=0.01):
        '''
            SMU Get Measure Result.
             Return: Voltage Value, unit of Volt; (MeasureMode='V')
                     Current Value, unit of Amp;  (MeasureMode='I')
        '''

        aDataBuf = [0 for i in range(1)]
        for i in range(1):
            aDataBuf[i] = self.getMeasure()

        # if abs(max(aDataBuf)-min(aDataBuf)) > vTolerance:
        #     # assume maximum measure data ready time: 1000ms
        #     for i in range(1):
        #         for j in range(len(aDataBuf)-1):
        #             aDataBuf[j] = aDataBuf[j+1]
        #         aDataBuf[len(aDataBuf)-1] = self.getMeasure()
        #         if abs(max(aDataBuf)-min(aDataBuf)) <= vTolerance:
        #             # measure data stable
        #             break
                # time.sleep(0.005)
        return statistics.mean(aDataBuf)

    def SetOutputState(self, enable):
        'SMU Set Output State'

        if enable:
            # make sure there is no source output, during output enabling
            sourceBak = self._sourceRT
            self.SetSource(0)
            time.sleep(0.2)     # wait for instrument responding
            self.execCmd(':OUTP ON')
            time.sleep(0.2)     # wait for instrument responding
            self.SetSource(sourceBak)
            time.sleep(0.2)     # wait for instrument responding
        else:
            self.execCmd(':OUTP OFF')
            time.sleep(0.2)     # wait for instrument responding

    def Beep(self, vFreqStart=2500, vFreqEnd=2500, vTime=0.5):
        'SMU Beeper Control'

        if abs(vFreqEnd-vFreqStart) <= 100:
            self.execCmd(':SYST:BEEP %d,%f' % (vFreqStart,vTime))
            time.sleep(vTime)
        elif vFreqEnd > vFreqStart:
            vTimeDelay = vTime*100.0/(vFreqEnd-vFreqStart)
            for vFreq in range(vFreqStart, vFreqEnd, 100):
                self.execCmd(':SYST:BEEP %d,%f' % (vFreq,vTimeDelay))
                time.sleep(vTimeDelay)
        elif vFreqEnd < vFreqStart:
            vTimeDelay = vTime*100.0/(vFreqStart-vFreqEnd)
            for vFreq in range(vFreqStart, vFreqEnd, -100):
                self.execCmd(':SYST:BEEP %d,%f' % (vFreq,vTimeDelay))
                time.sleep(vTimeDelay)
