"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2024       GenRay Inc.       All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intvEnded
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   tunable XFP (FW ID : 110-1024-01) related.
 * HISTORY:
 *   2025.02.19       Zhicheng.Zhou           Create
 ******************************************************************************
"""

from common.converter import *
from project.UDF._110_F051_00 import PROJECT_CMD as _TUNABLE
from dut.xfp import PROJECT_CMD as _RDI_CMD
import numpy as np
import time
from common.converter import *
from common.utility   import *
import os
import matplotlib.pyplot as plt
from instrument.fastWaveMeter import *
import numpy as np
import openpyxl
from scipy.signal import argrelextrema
from scipy.signal import find_peaks, savgol_filter
from scipy.interpolate import splrep, splev
import pandas as pd

class EVB():
    def EVB_XFP_SetTXDIS(self, bEnable : bool):
        'set DUT TXDIS status'
        """
        PARAMETERS:
            bEnable(bool) : TXDIS status;
        RETURNS:
            N/A
        NOTES:
            N/A
        """


class Params_MCU(object):
    'MCU related params'
    #GD32E501Kx
    dictMCU   =  \
     {
        'ADCRefVoltage'        :    2.5         ,
        'ADCBitsNumber'        :    12          ,
        'DACRefVoltage'        :    2.5         , 
        'DACBitsNumber'        :    12          ,
        'losdacchannal'        :    2           , 

     }
    
class Params_3430(object):
    mcu             = \
    {  
        #R2：对地电阻
        #R1：输出电压链路电阻
        #R3：DAC链路电阻
        'vref'   :  0.8     , 
        'R1'     :  360     ,
        'R2'     :  20      , 
        'R3'     :  10.22   ,

    }

class DUT(_TUNABLE):

    WAVE_CH_NUM = 100

    dictLUT = \
    {
        # name        page offset  bit
        'APD'      : [0x80, 0xC0,  0],
        'MOD'      : [0x80, 0xC0,  1],
        'BIAS'     : [0x80, 0xC0,  2],
        'APC'      : [0x80, 0xC0,  3],
        'SOA'      : [0x80, 0xC0,  4],
        'HEAT1'    : [0x80, 0xC0,  5],
        'HEAT2'    : [0x80, 0xC0,  6],
        'TosaTEMP' : [0x80, 0x90,  1],
    }

    def DUT_HEAT1_VDAC_Write(self, vDAC : int):
        'set HEAT1 VDAC value'
        """
        PARAMETERS:
            vDAC(int) : VDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        HEAT_VDAC_CH = 0

        self._rdi_VDAC.Write(HEAT_VDAC_CH, vDAC)

    def DUT_HEAT2_VDAC_Write(self, vDAC : int):
        'set HEAT2 VDAC value'
        """
        PARAMETERS:
            vDAC(int) : VDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        HEAT_VDAC_CH = 1

        self._rdi_VDAC.Write(HEAT_VDAC_CH, vDAC)

    def DUT_UpdateWaveArmLUT(self, sARM : str, vChannel : int, vVal : int):
        'update wavelength though change ARM current'
        """
        PARAMETERS:
            sARM(str)     : APx/CP;
            vChannel(int) : wavelength channel;
            vVal(int)     : APx/CP VDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        WAVE_CH_START_OFFSET = 0x80
        WAVE_CH_BYTELEN      = 0x02
        WAVE_CH_LUT_SIZE     = 60

        dictLUT = \
        {
        #   ARM     LUT(CH1->CH60)    LUT(CH61->120)
            'AP1' : [0x92,            0x9A,],""
            'AP2' : [0x93,            0x9B,],
            'CP'  : [0x94,            0x9C,],
            'AP4' : [0x95,            0x9D,],
            'AP5' : [0x96,            0x9E,],
            'AP6' : [0x97,            0x9F,],
            'AP7' : [0x98,            0xA0,],
            'AP8' : [0x99,            0xA1,],
        }

        # switch page
        vIndex =  (int((vChannel - 1)/ WAVE_CH_LUT_SIZE))

        vPage  = dictLUT[sARM][vIndex]
        self.SwitchPage(vPage)
        aWriteList = UintToList(vVal, vDataWidth = 16)

        vOffset = WAVE_CH_START_OFFSET + WAVE_CH_BYTELEN * (vChannel - 1 - vIndex * WAVE_CH_LUT_SIZE)
        self.Write(vOffset, aWriteList)
        time.sleep(0.1)

        if aWriteList != self.Read(vOffset, 2):
            raise Exception("Update %s LUT error!!!" % sARM)

    def DUT_UpdateWaveApcLUT(self, vChannel : int, vVal : int):
        'update wavelength though change ARM current'
        """
        PARAMETERS:
            sARM(str)     : APx/CP;
            vChannel(int) : wavelength channel;
            vVal(int)     : APx/CP VDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        WAVE_CH_START_OFFSET = 0x80
        WAVE_CH_BYTELEN      = 0x02
        WAVE_CH_LUT_SIZE     = 60

        dictLUT = \
        {
        #   name    LUT(CH1->CH60)    LUT(CH61->120)
            'APC' : [0xA4,            0xA5,],
        }

        # switch page
        vIndex =  (int((vChannel - 1)/ WAVE_CH_LUT_SIZE))

        vPage  = dictLUT['APC'][vIndex]
        self.SwitchPage(vPage)
        aWriteList = UintToList(vVal, vDataWidth = 16)

        vOffset = WAVE_CH_START_OFFSET + WAVE_CH_BYTELEN * (vChannel - 1 - vIndex * WAVE_CH_LUT_SIZE)
        self.Write(vOffset, aWriteList)
        time.sleep(0.1)

        if aWriteList != self.Read(vOffset, 2):
            raise Exception("Update APC LUT error!!!")

    def DUT_GetCurrentWaveChannel(self):
        'get current wavelength channel'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        OFFSET = 0x70
        LEN    = 2

        return ListToUint(self.Read(OFFSET, LEN))

    def DUT_SwitchWaveChannel(self, vChannel : int):
        'switch wavelength channel'
        """
        PARAMETERS:
            vChannel(int) : wavelength channel;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        OFFSET = 0x70
        LEN    = 2

        self.Write(OFFSET, UintToList(vChannel, 16))

        time.sleep(1)

        if self.Read(OFFSET, LEN) != UintToList(vChannel, 16):
            raise Exception("Switch channel to %d fail!!!" % vChannel)

    def DUT_GetWaveChannelMax(self):
        'get wavelength max channel number'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE   = 0x80
        OFFSET = 0xE6
        LEN    = 1

        self.SwitchPage(PAGE)

        return self.Read(OFFSET, LEN)

    def DUT_GetWaveChannelMin(self):
        'get wavelength max channel number'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE   = 0x80
        OFFSET = 0xE7
        LEN    = 1

        self.SwitchPage(PAGE)

        return self.Read(OFFSET, LEN)

    def DUT_MPD_Read(self, vChannel : int = 2):
        'read MPD ADC value'
        """
        PARAMETERS:
            vChannel(int) : MPD channel(1-4);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE   = 0xC0
        OFFSET = 0x90

        SAMPLE_SIZE = 1
        aReadList   = []

        if vChannel < 1 or vChannel > 4:
            raise Exception("MPD channel just support 1-4!!!")
        self.SwitchPage(PAGE)

        for vLoop in range(SAMPLE_SIZE):
            aReadList.append(ListToUint(self.Read(OFFSET + (vChannel - 1) * 2, 2)))
            time.sleep(0.1)

        if SAMPLE_SIZE != 1:
            return (sum(sorted(aReadList)[1:-1])) // (SAMPLE_SIZE - 2)
        else:
            return aReadList[0]

    def DUT_RXPWR_ADC_Read(self):
        'get RXPWR ADC value'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE   = 0xC0
        OFFSET = 0x86
        LEN    = 2

        self.SwitchPage(PAGE)

        return ListToUint(self.Read(OFFSET, LEN))

    def DUT_GetDDM(self):
        'get DDM'
        """
        PARAMETERS:
            N/A
        RETURNS:
            DDM dict.
        NOTES:
            N/A
        """

        dictDDM = {}
        dictDDM['CaseTEMP'] = ToTemperature(ListToUint(self.Read(0x60,2)))
        self.SwitchPage(0xC0)
        dictDDM['VCC']      = ToVCC(ListToUint(self.Read(0x9A,2)))
        dictDDM['TXBIAS']   = ToBias(ListToUint(self.Read(0x64,2)))
        dictDDM['TXPWR']    = ToPower(ListToUint(self.Read(0x66,2)), dBm=True)
        dictDDM['RXPWR']    = ToPower(ListToUint(self.Read(0x68,2)), dBm=True)
        dictDDM['LDTEMP']   = ToTemperature(ListToUint(self.Read(0x6A,2)))
        dictDDM['ITEC']     = ToBias(ListToUint(self.Read(0x6C,2)), lsb=0.1, bSigned=True)
        return dictDDM

    def DUT_GetStatus(self):
        'get status'
        """
        PARAMETERS:
            N/A
        RETURNS:
            status dict.
        NOTES:
            N/A
        """

        aRT_STAT = self.Read(0x6E,2)
        aRT_INT  = self.Read(0x54,2)
        aRT_AW   = self.Read(0x50,4) + self.Read(0x56, 2)

        # real-time status
        dictStatus = {}
        dictStatus['DataNotReady'] = ReadBit(aRT_STAT[0], 0)
        dictStatus['RT_RXLOS']     = ReadBit(aRT_STAT[0], 1)
        dictStatus['RT_INTL']      = ReadBit(aRT_STAT[0], 2)
        dictStatus['RT_PDown']     = ReadBit(aRT_STAT[0], 4)
        dictStatus['RT_MODNR']     = ReadBit(aRT_STAT[0], 5)
        dictStatus['RT_TXDIS']     = ReadBit(aRT_STAT[0], 7)
        dictStatus['RT_TxTune']    = ReadBit(aRT_STAT[1], 1)
        dictStatus['RT_RXLOL']     = ReadBit(aRT_STAT[1], 3)
        dictStatus['RT_RXNR']      = ReadBit(aRT_STAT[1], 4)
        dictStatus['RT_TXLOL']     = ReadBit(aRT_STAT[1], 5)
        dictStatus['RT_TXFLT']     = ReadBit(aRT_STAT[1], 6)
        dictStatus['RT_TXNR']      = ReadBit(aRT_STAT[1], 7)

        # Alarm and Warning
        dictStatus['CaseTEMP_AL'] = ReadBit(aRT_AW[0], 6)
        dictStatus['CaseTEMP_AH'] = ReadBit(aRT_AW[0], 7)
        dictStatus['CaseTEMP_WL'] = ReadBit(aRT_AW[2], 6)
        dictStatus['CaseTEMP_WH'] = ReadBit(aRT_AW[2], 7)
        dictStatus['TXBIAS_AL']   = ReadBit(aRT_AW[0], 2)
        dictStatus['TXBIAS_AH']   = ReadBit(aRT_AW[0], 3)
        dictStatus['TXBIAS_WL']   = ReadBit(aRT_AW[2], 2)
        dictStatus['TXBIAS_WH']   = ReadBit(aRT_AW[2], 3)
        dictStatus['TXPWR_AL']    = ReadBit(aRT_AW[0], 0)
        dictStatus['TXPWR_AH']    = ReadBit(aRT_AW[0], 1)
        dictStatus['TXPWR_WL']    = ReadBit(aRT_AW[2], 0)
        dictStatus['TXPWR_WH']    = ReadBit(aRT_AW[2], 1)
        dictStatus['RXPWR_AL']    = ReadBit(aRT_AW[1], 6)
        dictStatus['RXPWR_AH']    = ReadBit(aRT_AW[1], 7)
        dictStatus['RXPWR_WL']    = ReadBit(aRT_AW[3], 6)
        dictStatus['RXPWR_WH']    = ReadBit(aRT_AW[3], 7)
        dictStatus['LDTEMP_AL']   = ReadBit(aRT_AW[1], 4)
        dictStatus['LDTEMP_AH']   = ReadBit(aRT_AW[1], 5)
        dictStatus['LDTEMP_WL']   = ReadBit(aRT_AW[3], 4)
        dictStatus['LDTEMP_WH']   = ReadBit(aRT_AW[3], 5)
        dictStatus['ITEC_AL']     = ReadBit(aRT_AW[1], 2)
        dictStatus['ITEC_AH']     = ReadBit(aRT_AW[1], 3)
        dictStatus['ITEC_WL']     = ReadBit(aRT_AW[3], 2)
        dictStatus['ITEC_WH']     = ReadBit(aRT_AW[3], 3)

        # latch and interrupt
        dictStatus['ResetComplete'] = ReadBit(aRT_INT[0], 0)
        dictStatus['MODNR']         = ReadBit(aRT_INT[0], 1)
        dictStatus['RXLOL']         = ReadBit(aRT_INT[0], 2)
        dictStatus['RXLOS']         = ReadBit(aRT_INT[0], 3)
        dictStatus['RXNR']          = ReadBit(aRT_INT[0], 4)
        dictStatus['TXLOL']         = ReadBit(aRT_INT[0], 5)
        dictStatus['TXFLT']         = ReadBit(aRT_INT[0], 6)
        dictStatus['TXNR']          = ReadBit(aRT_INT[0], 7)
        dictStatus['Tx_Dither']     = ReadBit(aRT_INT[1], 2)
        dictStatus['NewChannel']    = ReadBit(aRT_INT[1], 3)
        dictStatus['BadChannel']    = ReadBit(aRT_INT[1], 4)
        dictStatus['WaveUnlock']    = ReadBit(aRT_INT[1], 5)
        dictStatus['TECFLT']        = ReadBit(aRT_INT[1], 6)
        dictStatus['APDFLT']        = ReadBit(aRT_INT[1], 7)

        # check INTL status is normal or fault
        bINTL = False
        for sKey in dictStatus.keys():
            if sKey.endswith('_AL') or sKey.endswith('_AH') or sKey.endswith('_WL') or sKey.endswith('_WH'):
                if dictStatus[sKey] == 1:
                    bINTL = True
            elif sKey in ['ResetComplete', 'MODNR', 'RXLOL', 'RXLOS', 'RXNR', 'TXLOL',
                          'TXFLT', 'TXNR', 'Tx_Dither', 'NewChannel', 'BadChannel',
                          'WaveUnlock', 'TECFLT', 'APDFLT']:
                if dictStatus[sKey] == 1:
                    bINTL = True

            if bINTL and dictStatus['RT_INTL'] != 0:
                raise Exception("INTL status is fault(%s Assert)!!!" % sKey)

        if (not bINTL) and dictStatus['RT_INTL'] == 0:
            raise Exception("INTL status is fault(INTL Assert dut no alarm/waring/latched status assert)!!!")

        return dictStatus

    def DUT_TEC_ADC_Read(self):
        'get TEC ADC value'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE   = 0xC0
        OFFSET = 0x88
        LEN    = 2

        self.SwitchPage(PAGE)

        return ListToUint(self.Read(OFFSET, LEN))

    def DUT_TEC_VDAC_Read(self):
        'read current TEC VDAC value'
        """
        PARAMETERS:
            N/A
        RETURNS:
            VDAC value.
        NOTES:
            N/A
        """

        CHANNEL = 3

        return self._rdi_VDAC.Read(CHANNEL)

    def DUT_TEC_VDAC_Write(self, vDAC : int):
        'write current TEC VDAC value'
        """
        PARAMETERS:
            vDAC(int) : VDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        CHANNEL = 3

        self._rdi_VDAC.Write(CHANNEL, vDAC)
        time.sleep(0.1)

    def DUT_SetTEC(self, vTemp : float):
        'set TEC temperature'
        """
        PARAMETERS:
            vTemp(float) : TEC temperature;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE    = 0x81
        CHANNEL = 3

        self.SwitchPage(PAGE)

        vSlope  = ListToUint(self.Read(0x98, 4))
        vOffset = ListToUint(self.Read(0x9C, 4))
        vSlope  = ToSint32(str(vSlope))
        vOffset = ToSint32(str(vOffset))

        vSlope = vSlope / 256.0

        vDAC = int((vTemp * 256 - vOffset) / vSlope)

        if vDAC < 0:
            vDAC = 0
        elif vDAC > 4095:
            vDAC = 4095

        self.DUT_TEC_VDAC_Write(vDAC)

    def DUT_CalTEC(self, vTemp : float):
        'calculate TEC temperature VDAC'
        """
        PARAMETERS:
            vTemp(float) : TEC temperature;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE    = 0x81
        CHANNEL = 3

        self.SwitchPage(PAGE)

        vSlope  = ListToUint(self.Read(0x98, 4))
        vOffset = ListToUint(self.Read(0x9C, 4))
        vSlope  = ToSint32(str(vSlope))
        vOffset = ToSint32(str(vOffset))
        vTemp   = int(vTemp * 256.0)

        vSlope = (vSlope >> 8)

        vDAC = int(float(vTemp - vOffset) / vSlope)

        if vDAC < 0x1D2:
            vDAC = 0x1D2
        elif vDAC > 4095:
            vDAC = 4095
        else:
            pass

        return vDAC

    def DUT_GetApcPidWaveForm(self, vScanCount : int):
        'get APC PID Waveform'
        """
        PARAMETERS:
            vScanCount(int) : scan count;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        PAGE = 0xC0

        dictExcel = \
        {
            'Count'    : [],
            'SetPoint' : [],
            'Current'  : [],
            'Error'    : [],
        }

        self._writeDelayMs = 0

        # get PID interval
        self.SwitchPage(0x80)
        vInterval = self.Read(0xC9)

        sDesc = 'Count  SetPoint(ADC)    Current(ADC)    Error'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        self.SwitchPage(PAGE)

        for vLoop in range(1, vScanCount + 1, 1):
            self.Printf("%s" % str(vLoop).ljust(7))
            dictExcel['Count'].append(vLoop)

            # get setpoint
            vPidSetpoint = ListToUint(self.Read(0xC2, 2))
            self.Printf("%s" % str(vPidSetpoint).ljust(17))
            dictExcel['SetPoint'].append(vPidSetpoint)

            # get PID current
            vPidCurrent = ListToUint(self.Read(0xC0, 2))
            self.Printf("%s" % str(vPidCurrent).ljust(16))
            dictExcel['Current'].append(vPidCurrent)

            # get PID error
            vPidError = ToSint32(str(ListToUint(self.Read(0xC4, 4))))
            self.Printf("%s\n" % str(vPidError))
            dictExcel['Error'].append(vPidError)

            time.sleep(vInterval / 1000)

        # create Image folder
        sTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        sImageDirPath = self._logDir + 'image/apc' +'/' + sTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)
        sImagePath = sImageDirPath + 'APC_PID_Waveform.png'

        plt.xlabel('Count')
        plt.ylabel('TXPWR ADC')
        plt.grid(True)
        plt.xticks(np.arange(0, vScanCount + int(vScanCount/10), int(vScanCount/10)))
        vYMin = min(min(dictExcel['Current']), min(dictExcel['SetPoint'])) - 1
        vYMax = max(max(dictExcel['Current']), max(dictExcel['SetPoint'])) + 1
        plt.yticks(np.arange(vYMin, vYMax, 1))
        plt.plot(dictExcel['Count'],
                 dictExcel['SetPoint'],
                 'b-',
                 label = 'SetPoint')
        plt.plot(dictExcel['Count'],
                 dictExcel['Current'],
                 'y-',
                 label = 'Current')
        plt.legend()
        plt.savefig(sImagePath, dpi = 480)
        plt.close()

        return dictExcel

    def DUT_SetSWTXDIS(self, bEnable : bool):
        'set TXDIS status'
        """
        PARAMETERS:
            bEnable(bool) : True: enable; False: disable;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        OFFSET     = 0x6E
        BIT        = 6
        BIT_LEN    = 1
        DELAY_TIME = 5  # unit is ms

        vVal = 1 if bEnable else 0
        self.WriteBit(OFFSET, BIT, vVal, BIT_LEN)
        time.sleep(DELAY_TIME / 1000)
        
    def DUT_voltagetoDAC(self,args):
        vVDAC=Params_3430.mcu['vref']-((args-Params_3430.mcu['vref'])/Params_3430.mcu['R1']-Params_3430.mcu['vref']/Params_3430.mcu['R2'])*Params_3430.mcu['R3']
        self.Printf('The {}V  DAC is        :\t{}\n'.format(args,vVDAC))
        vVDACHex =  hex(int(vVDAC/Params_MCU.dictMCU['DACRefVoltage']*2**Params_MCU.dictMCU['DACBitsNumber']))
        self.Printf('The hex value of {}v is:\t{}\n'.format(args,vVDACHex))
        return     vVDACHex

    def DUT_ReadIRSSi(self):
        self.SwitchPage(0xC0)
        vDDM_ADC_TXPWR_Positive = self.Read(0x86,2)   
        self.Printf('RAWRSSI:{}\t{}\n'.format(hex(vDDM_ADC_TXPWR_Positive[0]),hex(vDDM_ADC_TXPWR_Positive[1])))
        vRSSI =  (256*vDDM_ADC_TXPWR_Positive[0]+vDDM_ADC_TXPWR_Positive[1])/2**Params_MCU.dictMCU['ADCBitsNumber' ]*Params_MCU.dictMCU['ADCRefVoltage' ]
        IRSSi = vRSSI*10**3
        return  IRSSi
     
    def DUT_LookForVapd(self,args):
        vCurrent     = np.float_(args[0])  
        vBegin       = np.float_(args[1])  
        vEnd         = np.float_(args[2]) 
        vCurrentMax  =  100
        vVolatageMax =  50
        vDACChannel  =  2

        step  = 0.3
        vVoltage = vBegin

        if  vCurrent >   vCurrentMax:
            self.Printf('Please ensure the current of the APD\n')
        elif vEnd    > vVolatageMax:
            self.Printf('APD volatage is too high that will Breakdown APD\n')
        else:
            while vVoltage<vEnd:
                temp2  = self.DUT_ReadIRSSi()
                self.Printf('The value is ok!\n')
                temp = ToInt(self.DUT_voltagetoDAC(vVoltage))
                self._rdi_VDAC.Write(vDACChannel,temp)
                temp1 = self.DUT_ReadIRSSi()
                self.Printf('RSSI:{}ua\n'.format(temp1))
                if (temp1-temp2)>15 :
                    step = 0.1
                self.Printf('\n')
                if temp1>vCurrent:
                    vVoltage -= step
                    temp4= ToInt(self.DUT_voltagetoDAC(vVoltage))
                    self._rdi_VDAC.Write(vDACChannel,temp4)
                    vRSSI = self.DUT_ReadIRSSi()
                    while vRSSI<vCurrent:
                        vVoltage += 0.02
                        temp4= ToInt(self.DUT_voltagetoDAC(vVoltage))
                        self._rdi_VDAC.Write(vDACChannel,temp4)
                        vRSSI = self.DUT_ReadIRSSi()
                        self.Printf('RSSI:{}ua\n'.format(vRSSI))
                        self.Printf('\n')
                    self.Printf('设置最优的ADP电压值:\n')
                    temp = ToInt(self.DUT_voltagetoDAC(vVoltage-1))
                    self._rdi_VDAC.Write(vDACChannel,temp)
                    break
                if ((vCurrent - temp1)<10):
                    vRSSI = self.DUT_ReadIRSSi()
                    while vRSSI<vCurrent:
                        vVoltage += 0.02
                        temp4= ToInt(self.DUT_voltagetoDAC(vVoltage))
                        self._rdi_VDAC.Write(vDACChannel,temp4)
                        vRSSI = self.DUT_ReadIRSSi()
                        self.Printf('RSSI:{}ua\n'.format(vRSSI))
                        self.Printf('\n')
                    self.Printf('设置最优的ADP电压值:\n')
                    temp = ToInt(self.DUT_voltagetoDAC(vVoltage-1))
                    self._rdi_VDAC.Write(vDACChannel,temp)
                    break
                vVoltage+=step

class APL(DUT):
    _TUNABLE.dictArm = \
    {
        'AP1' : 0,
        'AP2' : 1,
        'CP'  : 2,
        'AP4' : 3,
        'AP5' : 4,
        'AP6' : 5,
        'AP7' : 6,
        'AP8' : 7,
    }

    _TUNABLE.dictArmAdcChannel = \
    {
        'V_AP1' : 0,
        'V_AP2' : 1,
        'V_CP'  : 2,
        'V_AP4' : 3,
        'V_AP5' : 4,
        'V_AP6' : 5,
        'V_AP7' : 6,
        'V_AP8' : 7,
        'I_AP1' : 8,
        'I_AP2' : 9,
        'I_CP'  : 10,
        'I_AP4' : 11,
        'I_AP5' : 12,
        'I_AP6' : 13,
        'I_AP7' : 14,
        'I_AP8' : 15,
    }

    _TUNABLE.dictPI11211IDAC = \
    {
        # name          channel Page    RegAddr
        'IDAC0(AP1)' : [0,      0x04,   0x40],
        'IDAC1(AP2)' : [1,      0x04,   0x41],
        'IDAC2(CP)'  : [2,      0x04,   0x42],
        'IDAC3(AP4)' : [3,      0x04,   0x43],
        'IDAC4(AP5)' : [4,      0x04,   0x44],
        'IDAC5(AP6)' : [5,      0x04,   0x45],
        'IDAC6(AP7)' : [6,      0x04,   0x46],
        'IDAC7(AP8)' : [7,      0x04,   0x47],
    }

    dictPI11211ADC = \
    {
        # name                 channel Page      RegAddr
        'ADC0(IDAC0_V/AP1)'     : [0,     0x00,     0x18],
        'ADC1(IDAC1_V/AP2)'     : [1,     0x00,     0x19],
        'ADC2(IDAC2_V/CP)'      : [2,     0x00,     0x1A],
        'ADC3(IDAC3_V/AP4)'     : [3,     0x00,     0x1B],
        'ADC4(IDAC4_V/AP5)'     : [4,     0x00,     0x1C],
        'ADC5(IDAC5_V/AP6)'     : [5,     0x00,     0x1D],
        'ADC6(IDAC6_V/AP7)'     : [6,     0x00,     0x1E],
        'ADC7(IDAC7_V/AP8)'     : [7,     0x00,     0x1F],
        'ADC8(IDAC0_I/AP1)'     : [8,     0x00,     0x20],
        'ADC9(IDAC1_I/AP2)'     : [9,     0x00,     0x21],
        'ADC10(IDAC2_I/CP)'     : [10,    0x00,     0x22],
        'ADC11(IDAC3_I/AP4)'    : [11,    0x00,     0x23],
        'ADC12(IDAC4_I/AP5)'    : [12,    0x00,     0x24],
        'ADC13(IDAC5_I/AP6)'    : [13,    0x00,     0x25],
        'ADC14(IDAC6_I/AP7)'    : [14,    0x00,     0x26],
        'ADC15(IDAC7_I/AP8)'    : [15,    0x00,     0x27],
        'ADC16(MPIO1)'          : [16,    0x00,     0x28],
        'ADC17(MPIO2)'          : [17,    0x00,     0x29],
        'ADC18(ExtADC0/MPD3)'   : [18,    0x00,     0x2A],
        'ADC19(ExtADC1/MPD4)'   : [19,    0x00,     0x2B],
        'ADC20(ExtADC2/ITEC)'   : [20,    0x00,     0x2C],
        'ADC21(ExtADC3/VTEC)'   : [21,    0x00,     0x2D],
    }

    def APL_RXOPM_CTRL(self, vTarget : float, vDiff : float):
        'Set RXOPM to target value'
        """
        PARAMETERS:
            vTarget(float) : target RXOPM value, unit is dBm;
            vDiff(float)   : RXOPM difference value, unit is dBm;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        VOA_ATTEN_MIN   = 0
        VOA_ATTEN_MAX   = 40
        ERRROR_EXPECTED = 0.1
        FINE_STEP       = 0.1

        # get Voa attenuation value
        vCurrentAtten = self.RXVOA.GetAttenuation()

        # get RXPWR value (unit is dBm)
        vRXPWR = self.RXOPM_GetPower(vDiff)

        vError = vRXPWR - vTarget

        vNewAtten = vCurrentAtten + round(vError, 2)

        # check VOA atten value
        if (vNewAtten < VOA_ATTEN_MIN or vNewAtten > VOA_ATTEN_MAX) :
            raise Exception("VOA atten reach limit!!!\n")

        # set VOA atten value
        self.RXVOA.SetAttenuation(vNewAtten)

        # wait VOA steady
        time.sleep(2)

        # fine control
        while True:
            # read new differnece value
            vCurrentAtten = self.RXVOA.GetAttenuation()
            vRXPWR  = self.RXOPM_GetPower(vDiff)
            vError  = vRXPWR - vTarget

            # check RXOPM is reach target value or not
            if (abs(vError) < ERRROR_EXPECTED):
                break
            else:
                if (vError > 0):
                    vNewAtten = vCurrentAtten + FINE_STEP
                else:
                    vNewAtten = vCurrentAtten - FINE_STEP

                # set VOA atten value
                self.RXVOA.SetAttenuation(vNewAtten)

                # wait VOA steady
                time.sleep(1)

class FVT(DUT):
    def FVT_SWTXDIS(self, vTestCnt : int, vTXOPMDiff : float):
        'Software TXDIS test'
        """
        PARAMETERS:
            vTestCnt(int)   : test count;
            vTXOPMDiff(int) : TXOPM difference value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """
        LOG_LINE_STR_CNT = 100

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sFilePath = sDocDirPath + 'FVT_SWTXDIS.xlsx'

        self.PrintfTitle("Software TXDIS", LOG_LINE_STR_CNT)

        dictExcel = {}

        aStatusList = ['SWTXDIS Assert', 'SWTXDIS Deassert']
        for vLoop in range(1, vTestCnt + 1, 1):
            for sStatus in aStatusList:
                sDesc = " Test Cnt(%s) : %d " % (vLoop, sStatus)
                self.Printf("%s" % str(sDesc).center(LOG_LINE_STR_CNT, '='), bHighlight = 'cyan')

                dictExcel['Test_Cnt'] = [] if 'Test_Cnt' not in dictExcel.keys() else dictExcel['Test_Cnt']
                dictExcel['Test_Cnt'].append(vLoop)

                # TXDIS Assert/Deassert
                bEn = True if sStatus == 'SWTXDIS Assert' else False
                self.DUT_SetSWTXDIS(bEn)
                dictExcel['STAT'] = [] if 'STAT' not in dictExcel.keys() else dictExcel['STAT']
                dictExcel['STAT'].append(sStatus)

                sTitle = 'CaseTEMP(C)  VCC(V)  TXBIAS(mA)  TXPWR(dBm)  RXPWR(dBm)  LDTEMP(C)  ITEC(mA)  TXOPM(dBm)'
                self.Printf("%s\n" % sTitle, bHighlight = 'yellow')

                # get DDM
                dictDDM = self.DUT_GetDDM()

                # CaseTEMP
                vCaseTEMP = round(dictDDM['CaseTEMP'], 2)
                dictExcel['CaseTEMP(C)'] = [] if 'CaseTEMP(C)' not in dictExcel.keys() else dictExcel['CaseTEMP(C)']
                dictExcel['CaseTEMP(C)'].append(vCaseTEMP)
                self.Printf("%s" % str(vCaseTEMP).ljust(13), bHighlight = 'yellow')

                # VCC
                vVCC = round(dictDDM['VCC'], 2)
                dictExcel['VCC(V)'] = [] if 'VCC(V)' not in dictExcel.keys() else dictExcel['VCC(V)']
                dictExcel['VCC(V)'].append(vVCC)
                self.Printf("%s" % str(vVCC).ljust(8), bHighlight = 'yellow')

                # TXBIAS
                vTXBIAS = round(dictDDM['TXBIAS'], 2)
                dictExcel['TXBIAS(mA)'] = [] if 'TXBIAS(mA)' not in dictExcel.keys() else dictExcel['TXBIAS(mA)']
                dictExcel['TXBIAS(mA)'].append(vTXBIAS)
                self.Printf("%s" % str(vTXBIAS).ljust(12), bHighlight = 'yellow')

                # TXPWR
                vTXPWR = round(dictDDM['TXPWR'], 2)
                dictExcel['TXPWR(dBm)'] = [] if 'TXPWR(dBm)' not in dictExcel.keys() else dictExcel['TXPWR(dBm)']
                dictExcel['TXPWR(dBm)'].append(vTXPWR)
                self.Printf("%s" % str(vTXPWR).ljust(12), bHighlight = 'yellow')

                # RXPWR
                vRXPWR = round(dictDDM['RXPWR'], 2)
                dictExcel['RXPWR(dBm)'] = [] if 'RXPWR(dBm)' not in dictExcel.keys() else dictExcel['RXPWR(dBm)']
                dictExcel['RXPWR(dBm)'].append(vRXPWR)
                self.Printf("%s" % str(vRXPWR).ljust(12), bHighlight = 'yellow')

                # LDTEMP
                vLDTEMP = round(dictDDM['LDTEMP'], 2)
                dictExcel['LDTEMP(C)'] = [] if 'LDTEMP(C)' not in dictExcel.keys() else dictExcel['LDTEMP(C)']
                dictExcel['LDTEMP(C)'].append(vLDTEMP)
                self.Printf("%s" % str(vLDTEMP).ljust(11), bHighlight = 'yellow')

                # ITEC
                vITEC = round(dictDDM['ITEC'], 2)
                dictExcel['ITEC(mA)'] = [] if 'ITEC(mA)' not in dictExcel.keys() else dictExcel['ITEC(mA)']
                dictExcel['ITEC(mA)'].append(vITEC)
                self.Printf("%s" % str(vITEC).ljust(10), bHighlight = 'yellow')

                # TXOPM
                vTXOPM = round(self.TXOPM_GetPower(vTXOPMDiff), 2)
                dictExcel['TXOPM(dBm)'] = [] if 'TXOPM(dBm)' not in dictExcel.keys() else dictExcel['TXOPM(dBm)']
                dictExcel['TXOPM(dBm)'].append(vTXOPM)
                self.Printf("%s\n" % str(vTXOPM).ljust(12), bHighlight = 'yellow')

                # get status
                dictStatus = self.DUT_GetStatus()

class PROJECT_CMD(APL, _RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr = 0x000000A0, vWriteDelayMs = 1, sName = 'DUT-XFPx')

    def do_m(self, args):
        'm --- monitor DDM and Status'
        
        LOG_LINE_STR_COUNT = 60
        TITLE              = 'm'
        
        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        

        self.PrintfTitle("Monitor", LOG_LINE_STR_COUNT)

        # get DDM
        dictDDM = self.DUT_GetDDM()

        for sKey in dictDDM.keys():
            vValue = round(dictDDM[sKey], 2)
            self.Printf("%s : " % (sKey.ljust(8)), bHighlight = 'yellow')
            if sKey == 'CaseTEMP' or sKey == 'LDTEMP':
                self.Printf("%s C\n" % str(vValue))
            elif sKey == 'TXPWR' or sKey == 'RXPWR':
                self.Printf("%s dBm\n" % str(vValue))
            elif sKey == 'VCC':
                self.Printf("%s V\n" % str(vValue))
            elif sKey == 'TXBIAS' or sKey == 'ITEC':
                self.Printf("%s mA\n" % str(vValue))

        # get status
        dictStatus = self.DUT_GetStatus()
        # time.sleep(0.2)
        # dictStatus = self.DUT_GetStatus()

        bLineBreak = False
        for sKey in dictStatus.keys():
            if sKey == 'DataNotReady':
                self.PrintfTitle("Real-Time Status", LOG_LINE_STR_COUNT)

            if sKey == 'CaseTEMP_AL':
                self.PrintfTitle("Alarm and Warning", LOG_LINE_STR_COUNT)

            if sKey == 'ResetComplete':
                self.PrintfTitle("Latch and Interrupt", LOG_LINE_STR_COUNT)

            vValue = dictStatus[sKey]
            self.Printf("%s : " % (sKey.ljust(14)), bHighlight = 'yellow')
            if vValue == 1 and sKey != 'RT_INTL':
                self.Printf("H", bHighlight = 'RED')
            elif vValue == 0 and sKey != 'RT_INTL':
                self.Printf("L", bHighlight = 'GREEN')
            else:
                if vValue == 1:
                    self.Printf("H", bHighlight = 'GREEN')
                else:
                    self.Printf("L", bHighlight = 'RED')
            self.Printf("   ")

            if sKey in ['TXNR', 'ITEC_WH']:
                bLineBreak = True

            if bLineBreak:
                self.Printf("\n")
                bLineBreak = False
            else:
                bLineBreak = True

        self.Printf("\n")
        self.LogEnd()

    def do_mzm(self, args):
        'mzm --- MZM'

        LOG_LINE_STR_COUNT    = 80
        TITLE                 = 'mzm'
        HEAT_VDAC_Resoulation = 12
        HEAT_VDAC_VREF        = 2500    # unit is mV
        MPD3_ADC_CH           = 18
        MPD4_ADC_CH           = 19
        HEAT_RES              = 50
        MPD3_RES              = 5100
        MPD4_RES              = 1800

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        aHeatChannelList = [1, 2]

        self.LogStart(TITLE)

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.TXOPM_Init('TXOPM', 1550, LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vCurrentMin  = float(self.ReadLine("HEAT Current Min value(unit is mA)  : ",  bHighlight = 'yellow'))
        vCurrentMax  = float(self.ReadLine("HEAT Current Max value(unit is mA)  : ",  bHighlight = 'yellow'))
        vCurrentStep = float(self.ReadLine("HEAT Current Step value(unit is mA) : ",  bHighlight = 'yellow'))
        vScanChannel = int(self.ReadLine  ("HEAT Channel(1-2)                   : ",  bHighlight = 'yellow'))

        vVDACMin  = (int(vCurrentMin  * HEAT_RES / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))
        vVDACMax  = (int(vCurrentMax  * HEAT_RES / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))
        vVDACStep = (int(vCurrentStep * HEAT_RES / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))

        sDesc = 'DAC_Min     DAC_Max    DAC_Step'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
        self.Printf("%s"   % str(vVDACMin).ljust(12))
        self.Printf("%s"   % str(vVDACMax).ljust(12))
        self.Printf("%s\n\n" % str(vVDACStep).ljust(12))

        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        # create document folder
        sDocFilePath = sDocDirPath + 'mzm.xlsx'
        vExcel       = pd.ExcelWriter(sDocFilePath)

        for vHeatChannel in aHeatChannelList:
            if vHeatChannel != vScanChannel:
                continue
            dictExcel = \
            {
                'HEAT(mA)'   : [],
                'TXPWR(dBm)' : [],
                'IMPD3'      : [],
                'IMPD4'      : [],
            }

            self.PrintfTitle('HEAT' + str(vHeatChannel) + '_MZM', LOG_LINE_STR_COUNT)

            sDesc = 'HEAT(mA)     TXPWR(dBm)    MPD3(mA)    MPD4(mA)'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

            for vVDAC in range(vVDACMin, vVDACMax + vVDACStep, vVDACStep):
                func = eval('self.DUT_HEAT' + str(vHeatChannel) + '_VDAC_Write')
                if vVDAC > vVDACMax:
                    vVDAC = vVDACMax
                func(vVDAC)
                vVCC = self.PI11211_ADC_ADC2Voltage(vVDAC,
                                                    HEAT_VDAC_Resoulation,
                                                    HEAT_VDAC_VREF)
                vCurrent = float(vVCC / HEAT_RES)
                sCurrent = '%.2f' % (vCurrent)
                self.Printf("%s" % sCurrent.ljust(13))
                dictExcel['HEAT(mA)'].append(float(sCurrent))

                # get TXPWR
                vTXPWR = round(self.TXOPM_GetPower(0), 4)
                self.Printf("%s" % str(vTXPWR).ljust(14))
                dictExcel['TXPWR(dBm)'].append(vTXPWR)

                # get MPD3
                vMPD3        = ReadBit(self.PI11211_ADC_Read(MPD3_ADC_CH), 4, 12)
                vMPD3Current = round(vMPD3/2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_VREF/MPD3_RES, 4)
                self.Printf("%s" % str(vMPD3Current).ljust(12))
                dictExcel['IMPD3'].append(vMPD3Current)

                # get MPD4
                #vMPD4 = self._rdi_ADC.Read(1)
                vMPD4        = ReadBit(self.PI11211_ADC_Read(MPD4_ADC_CH), 4, 12)
                vMPD4Current = round(vMPD4/2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_VREF/MPD4_RES, 4)
                self.Printf("%s\n" % str(vMPD4Current).ljust(12))
                dictExcel['IMPD4'].append(vMPD4Current)

            # # set HEAT VDAC to 0
            # self.Printf("Set HEAT%s VDAC to 0.\n" % vHeatChannel, bHighlight = 'yellow')
            # func(0)

            # create Image folder
            sImageDirPath = self._logDir + 'image/HEAT' + str(vHeatChannel) +'/' + sTestStartTime + '/'
            if not os.path.exists(sImageDirPath):
                os.makedirs(sImageDirPath)

            aArray = np.array(dictExcel['HEAT(mA)']) * np.array(dictExcel['HEAT(mA)']) * HEAT_RES / 1000.0
            vFig,vAx1 = plt.subplots(figsize = (10, 8))
            plt.title('HEAT' + str(vHeatChannel))
            vAx1.set_xlabel('Power(mW)')
            vAx2 = vAx1.twinx()
            vAx1.set_ylabel('TXPWR(dBm)')
            vAx2.set_ylabel('IMPD4(mA)')
            vAx1.grid(True)
            vAx2.grid(True)
            plt.xticks(np.arange(float(min(aArray)),
                                 float(max(aArray))+10,
                                 float((max(aArray) - min(aArray))/10.0)))
            vAx1.plot(aArray, dictExcel['TXPWR(dBm)'], label = 'Power-TXPWR', color = 'blue')
            vAx2.plot(aArray, dictExcel['IMPD4'], label = 'Power-IMPD4', color = 'orange')
            #vFig.legvEnd()
            plt.savefig(sImageDirPath + 'HEAT' + str(vHeatChannel) + '.png')
            plt.close()

            vDataFrameExcel = pd.DataFrame(dictExcel)
            vDataFrameExcel.to_excel(vExcel, sheet_name = 'HEAT' + str(vHeatChannel), index=False)

        vExcel.close()
        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_setMod(self, args):
        'setMod<current> --- set Mod current(unit is mA)'
        LOG_LINE_STR_COUNT = 80         
        TITLE              = 'setMod'

        # syntax check   
        try:    
            if len(args) == 1:
                vCurent = float(args[0])                                      
        except:
            self.Printf('(Invalid Input Arguments)\n')      

        self.DUT_MOD_Set(vCurent)
        sDesc = 'Current(mA)    DAC'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')
        self.Printf("%s" % str(round(vCurent, 4)).ljust(15))
        vDAC = self.UX3463S_MOD_Get()
        self.Printf("%s\n" % str(vDAC))

    def do_importWaveLUT(self, args):
        'importWaveLUT --- import wavelength LUT'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'importWaveLUT'
        CHANNEL_START      = 1
        CHANNEL_vEnd        = 96
        WAVE_CHANNEL_NUM   = 96

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        self.PrintfTitle(" Import Wavelength LUT ", LOG_LINE_STR_COUNT)

        dictWave = self.APL_GetWaveLUT('Arm(after calibrate)')
        if WAVE_CHANNEL_NUM == 96:
            vIndex = 1
        elif WAVE_CHANNEL_NUM == 100:
            vIndex = 0
        else:
            raise Exception("wavelength channel number just support 96 or 100!!!")

        for vChannel in range(CHANNEL_START, CHANNEL_vEnd + 1, 1):
            sDesc = ' Wavelength Channel %d ' % vChannel
            self.Printf("%s\n" % sDesc.center(LOG_LINE_STR_COUNT, '='), bHighlight = 'yellow')
            for sArm in self.dictArm.keys():
                vCurrent = dictWave['I_' + sArm][vIndex]
                vVal     = self.PI11211_IDAC_CurrentToDAC(vCurrent)
                sCurrent = '{:03.08f}'.format(vCurrent)
                self.Printf("Update %3s current to %s mA(0x%04X).\n" % (sArm, sCurrent.ljust(11), vVal))
                self.DUT_UpdateWaveArmLUT(sArm, vChannel, vVal)
            vIndex  += 1

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    # def do_getWaveR(self, args):
    #     'getWaveR --- get wavelength R'
        
    #     LOG_LINE_STR_COUNT = 80
    #     TITLE              = 'getWaveR'

    #     # syntax check
    #     try:
    #         if len(args) == 0:
    #             pass
    #     except:
    #         self.Printf('(Invalid Input Arguments)\n')
        
    #     # init for log related
    #     self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
    #                                         self._fwId,
    #                                         self.GetVendorPN(),
    #                                         self.GetVendorSN(),
    #                                         TITLE)

    #     # get test start time
    #     sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

    #     sFilePath = self._logDir + sTestStartTime + '.xlsx'

    #     self.LogStart(TITLE)

    #     sDesc = 'Get Related Configuration Parameter'
    #     self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
    #     vChannelStart = int(self.ReadLine("The start channel : ",  bHighlight = 'yellow'))
    #     vChannelvEnd   = int(self.ReadLine("The vEnd channel   : ",  bHighlight = 'yellow'))
    #     vZoomInVal    = int(self.ReadLine("Zoom In Value     : ",  bHighlight = 'yellow'))

    #     self.PrintfTitle(" Get Wave R ", LOG_LINE_STR_COUNT)

    #     sDesc = 'Channel  Wave    MPD1    MPD2    ZoomIn    R'
    #     self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

    #     dictWave  = self.APL_GetWaveLUT('Arm(after calibrate)')
    #     if self.WAVE_CH_NUM == 96:
    #         aWaveList = dictWave['Wavelength'][1 : 97]
    #     else:
    #         aWaveList = dictWave['Wavelength']

    #     dictExcel = \
    #     {
    #         'Channel' : [],
    #         'Wave'    : [],
    #         'MPD1'    : [],
    #         'MPD2'    : [],
    #         'ZoomIn'  : [],
    #         'R'       : [],
    #     }

    #     for vChannel in range(vChannelStart, vChannelvEnd + 1, 1):
    #         self.DUT_SwitchWaveChannel(vChannel)
    #         self.Printf("%s" % str(vChannel).ljust(9))
    #         dictExcel['Channel'].append(vChannel)

    #         vWave = aWaveList[vChannel - 1]
    #         self.Printf("%s" % str(vWave).ljust(8))
    #         dictExcel['Wave'].append(vWave)

    #         vMPD1 = self.DUT_MPD_Read(1)
    #         self.Printf("%s" % str(vMPD1).ljust(8))
    #         dictExcel['MPD1'].append(vMPD1)

    #         vMPD2 = self.DUT_MPD_Read(2)
    #         self.Printf("%s" % str(vMPD2).ljust(8))
    #         dictExcel['MPD2'].append(vMPD2)

    #         self.Printf("%s" % str(vZoomInVal).ljust(10))
    #         dictExcel['ZoomIn'].append(vZoomInVal)

    #         vR = int(vMPD1/vMPD2*vZoomInVal)
    #         self.Printf("%s\n" % str(vR).ljust(8))
    #         dictExcel['R'].append(vR)

    #     sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
    #     if not os.path.exists(sDocDirPath):
    #         os.makedirs(sDocDirPath)

    #     vDataFrame = pd.DataFrame(dictExcel)
    #     vDataFrame.to_excel(sDocDirPath + 'getWaveR.xlsx')

    #     self.PrintfDone(LOG_LINE_STR_COUNT)

    #     self.LogEnd()

    def do_lockWave(self, args):
        'lockWave --- lock wavelength'
        
        LOG_LINE_STR_COUNT  = 80
        TITLE               = 'lockWave'
        LOCK_CNT            = 8
        TEC_VDAC_CHANGE_MAX = 0xA0

        self._writeDelayMs = 40

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vTargetR       = int(self.ReadLine("Target R        : ", bHighlight = 'yellow'))
        vZoomInVal     = int(self.ReadLine("R Zoom In Value : ", bHighlight = 'yellow'))
        vErrorExpected = int(self.ReadLine("Error Expected  : ", bHighlight = 'yellow'))
        bPositive      = True \
                         if int(self.ReadLine("1 = Positive correlation, 0 = Negative correlation : ", bHighlight = 'yellow')) == 1 \
                         else False

        # init soucre meter
        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        self.PrintfTitle("Lock Wave", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'CaseTEMP(C)'   : [],
            'LDTEMP(C)'     : [],
            'TEC_DAC'       : [],
            'TargetR'       : [],
            'Wavelength(nm)': [],
            'MPD1'          : [],
            'MPD2'          : [],
            'R(MPD1/MPD2)'  : [],
            'Error'         : [],
            'ErrorExpected' : [],
        }

        sDesc = 'CaseTEMP(C)  LDTEMP(C)  TEC_DAC  TargetR  Wavelength(nm)  MPD1   MPD2   R(MPD1/MPD2)  CurrentError  ErrorExpected'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        vRawVDAC = self.DUT_TEC_VDAC_Read()

        while True:
            # get current CaseTEMP
            vCaseTEMP = round(self.DUT_GetDDM()['CaseTEMP'], 2)
            self.Printf("%s" % str(vCaseTEMP).ljust(13))
            dictExcel['CaseTEMP(C)'].append(vCaseTEMP)

            # get current TEC TEMP
            vLDTEMP = round(self.DUT_GetDDM()['LDTEMP'], 2)
            self.Printf("%s" % str(vLDTEMP).ljust(11))
            dictExcel['LDTEMP(C)'].append(vLDTEMP)

            # get TEC current VDAC
            vDAC = self.DUT_TEC_VDAC_Read()
            self.Printf("%s" % str(vDAC).ljust(9))
            dictExcel['TEC_DAC'].append(vDAC)

            self.Printf("%s" % str(vTargetR).ljust(9))
            dictExcel['TargetR'].append(vDAC)

            # get wavelength
            vWave = self.FastWaveMenter.GetWavelength()
            self.Printf("%s" % str(vWave).ljust(16))
            dictExcel['Wavelength(nm)'].append(vWave)

            # get MPD1
            vMPD1 = self.DUT_MPD_Read(1)
            self.Printf("%s" % str(vMPD1).ljust(7))
            dictExcel['MPD1'].append(vMPD1)

            # get MPD2
            vMPD2 = self.DUT_MPD_Read(2)
            self.Printf("%s" % str(vMPD2).ljust(7))
            dictExcel['MPD2'].append(vMPD2)

            # get current R value
            vCurrentR = int(vMPD1/vMPD2*vZoomInVal)
            self.Printf("%s" % str(vCurrentR).ljust(16))
            dictExcel['R(MPD1/MPD2)'].append(vCurrentR)

            # get error
            vError = round(vCurrentR - vTargetR, 4)
            self.Printf("%s" % str(vError).ljust(16))
            dictExcel['Error'].append(vError)

            self.Printf("%s\n" % str(vErrorExpected).ljust(16))
            dictExcel['ErrorExpected'].append(vErrorExpected)

            if abs(vCurrentR - vTargetR) < abs(vErrorExpected):
                pass
            else:
                if (vCurrentR - vTargetR) > 0:
                    vSetDAC = (vDAC - 1) if bPositive else (vDAC + 1)
                else:
                    vSetDAC = (vDAC + 1) if bPositive else (vDAC - 1)

                if abs(vSetDAC - vRawVDAC) > TEC_VDAC_CHANGE_MAX:
                    self.DUT_TEC_VDAC_Write(vRawVDAC)
                    raise Exception("TEC VDAC allow change max value is %d !!!" % TEC_VDAC_CHANGE_MAX)
                self.DUT_TEC_VDAC_Write(vSetDAC)
                time.sleep(0.2)

            if self._vt.ReadKey() == '\x1B':    #ESC
                break

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'lockWave_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_scanEtalon(self, args):
        'scanEtalon --- scan Etahon'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanEathon'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)
        sTestTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vChannel  = int(self.ReadLine("Wavelength Channel : ", bHighlight = 'yellow'))
        vTecStart = float(self.ReadLine("TEC Start Temperature(degree C) : ", bHighlight = 'yellow'))
        vTecvEnd   = float(self.ReadLine("TEC vEnd Temperature(degree C)   : ", bHighlight = 'yellow'))
        vTecStep  = float(self.ReadLine("TEC Step Temperature(degree C)  : ", bHighlight = 'yellow'))
        vScanCnt  = int(self.ReadLine("scan point : ",      bHighlight = 'yellow'))
        vZoomIn   = int(self.ReadLine("R Zoom In Value : ", bHighlight = 'yellow'))

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Scan Eathon ", LOG_LINE_STR_COUNT)
        self.DUT_SwitchWaveChannel(vChannel - 1 if vChannel != 1 else 2)
        self.DUT_SwitchWaveChannel(vChannel)

        dictWave = self.APL_GetWaveLUT('Arm(after calibrate)')

        if self.WAVE_CH_NUM == 96:
            aWaveList = dictWave['Wavelength'][1 : 97]
        else:
            aWaveList = dictWave['Wavelength']

        vTargetWave = aWaveList[vChannel - 1]

        sDesc = 'TEC(C)    TEC_VDAC  Wavelength(nm)    MPD1      MPD2      R(MPD1/MPD2)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        dictExcel = \
        {
            'TEC(C)'         : [],
            'TEC_VDAC'       : [],
            'Wavelength(nm)' : [],
            'MPD1'           : [],
            'MPD2'           : [],
            'R'              : [],
        }

        vTecVal = vTecStart - vTecStep
        while (vTecVal != vTecvEnd):
            vTecVal += vTecStep
            vTecVal  = vTecvEnd if (vTecVal > vTecvEnd) else vTecVal

            # set TEC temperature
            self.DUT_SetTEC(vTecVal)
            time.sleep(5)

            # wait TEC steady
            vPreADC  = self.DUT_TEC_ADC_Read()
            vLockCnt = 0
            while 1:
                time.sleep(0.2)
                vCurrentADC = self.DUT_TEC_ADC_Read()
                if abs(vPreADC - vCurrentADC) < 3:
                    vLockCnt += 1
                vPreADC = vCurrentADC

                if vLockCnt == 8:
                    break

            for vLoop in range(0, vScanCnt, 1):
                self.Printf("%s" % str(round(vTecVal, 2)).ljust(10))
                dictExcel['TEC(C)'].append(round(vTecVal, 2))

                # get TEC VDAC
                vTecVDAC = self.DUT_TEC_VDAC_Read()
                self.Printf("%s" % str(vTecVDAC).ljust(10))
                dictExcel['TEC_VDAC'].append(vTecVDAC)

                # get wavelength
                vWavelength = self.FastWaveMenter.GetWavelength()
                self.Printf("%s" % str(vWavelength).ljust(18))
                dictExcel['Wavelength(nm)'].append(vWavelength)

                # get MPD1
                vMPD1 = self.DUT_MPD_Read(1)
                self.Printf("%s" % str(vMPD1).ljust(10))
                dictExcel['MPD1'].append(vMPD1)

                # get MPD2
                vMPD2 = self.DUT_MPD_Read(2)
                self.Printf("%s" % str(vMPD2).ljust(10))
                dictExcel['MPD2'].append(vMPD2)

                # get R
                vR = float(vMPD1/vMPD2*vZoomIn)
                self.Printf("%s\n" % str(vR).ljust(10))
                dictExcel['R'].append(vR)

        # create Image folder
        sImageDirPath = self._logDir + 'image/eathon/' + sTestTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)

        plt.title(' Eathon ')
        plt.grid(True)
        plt.xlabel('Wavelength(nm)')
        plt.ylabel('R(MPD1/MPD2)')
        plt.plot(dictExcel['Wavelength(nm)'], dictExcel['R'], label = '')
        plt.plot([vTargetWave, vTargetWave],
                 [min(dictExcel['R']), max(dictExcel['R'])],
                 label='Target Wave', color='green')
        plt.legend()
        plt.savefig(sImageDirPath + 'eathon.png')
        plt.close()

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'scanEathon_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_calCP(self, args):
        'calCP --- calibrate CP position'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calCP'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        sTestTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        self.LogStart(TITLE)

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelvEnd   = int(self.ReadLine("Wavelength Channel vEnd   : ", bHighlight = 'yellow'))
        vWavelengthChannelOrder  = int(self.ReadLine("Wavelength Channel Order (0=反序 1=正序) : ", bHighlight = 'red'))

        dictWave = self.APL_GetWaveLUT()

        if self.WAVE_CH_NUM == 96:
            aFreqList = dictWave['Frequency'][1 : 97]
        else:
            aFreqList = dictWave['Frequency']

        dictExcel = \
        {
            'Channel'         : [],
            'TargetWave(nm)'  : [],
            'CurrentWave(nm)' : [],
            'Delta(nm)'       : [],
            'RawIDAC'         : [],
            'CurrentIDAC'     : [],
            'DeltaIDAC'       : [],
        }

        for vWaveChannel in range(vWaveChannelStart, vWaveChannelvEnd + 1 , 1):
            if vWavelengthChannelOrder == 0:
                vWaveChannelor = vWaveChannelvEnd - vWaveChannel + 1
            else:
                vWaveChannelor = vWaveChannel

            if vWaveChannel == vWaveChannelStart:
                self.DUT_SwitchWaveChannel(vWaveChannel - 1 if vWaveChannel != 1 else 2)
            self.DUT_SwitchWaveChannel(vWaveChannel)
            vTargetWave = round(self.LIGHT_SPEED / (aFreqList[vWaveChannel - 1] * 1000), 4)

            self.PrintfTitle(" Calibrate %d Wavelength Channel CP(%.04f nm)"
                            % (vWaveChannel, vTargetWave),
                            LOG_LINE_STR_COUNT)

            vRawIDAC            = self.PI11211_IDAC_Read(self.dictArm['CP'])
            sArea,vCPCalFoldCnt = self.APL_CP_Cal(vWaveChannelor, 0.5, bUpdateLUT = True)
            vCurrentWave        = round(self.FastWaveMenter.GetWavelength(), 4)

            sDesc = 'Channel  TargetWave(nm)  CurrentWave(nm)    Delta(nm)    RawDAC    CurrentDAC    DeltaDAC'
            self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

            dictExcel['Channel'].append(vWaveChannel)
            self.Printf("%s" % str(vWaveChannel).ljust(9))

            # get target wavelength
            dictExcel['TargetWave(nm)'].append(vTargetWave)
            self.Printf("%s" % str(vTargetWave).ljust(16))

            # get current wavelength
            vCurrentWave = round(self.FastWaveMenter.GetWavelength(), 4)
            dictExcel['CurrentWave(nm)'].append(vCurrentWave)
            self.Printf("%s" % str(vCurrentWave).ljust(19))

            # get wavelenth delta
            vDeltaWave = round(vTargetWave - vCurrentWave, 4)
            dictExcel['Delta(nm)'].append(vDeltaWave)
            self.Printf("%s" % str(vDeltaWave).ljust(13))

            # get raw IDAC
            dictExcel['RawIDAC'].append(vRawIDAC)
            self.Printf("%s" % str(vRawIDAC).ljust(10))

            # get current IDAC
            vCurrentIDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
            dictExcel['CurrentIDAC'].append(vCurrentIDAC)
            self.Printf("%s" % str(vCurrentIDAC).ljust(14))

            # get delta
            vDeltaIDAC = vCurrentIDAC - vRawIDAC
            dictExcel['DeltaIDAC'].append(vDeltaIDAC)
            self.Printf("%s\n" % str(vDeltaIDAC))

        # save data to excel
        sFileDocDirPath = self._logDir + 'document/calCP/' + sTestTime + '/'
        if not os.path.exists(sFileDocDirPath):
            os.makedirs(sFileDocDirPath)
        sExcelPath = sFileDocDirPath + 'calCP.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sExcelPath, index = False)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_compensateWave(self, args):
        'compensateWave --- compensate Wavelength though adjust CP'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'compensateWave'
        COMPENSATE_STEP    = 20

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        self.LogStart(TITLE)

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelvEnd   = int(self.ReadLine("Wavelength Channel vEnd   : ", bHighlight = 'yellow'))
        vErrorExpected    = float(self.ReadLine("Wavelenth Error Expeceted(unit is nm) : ", bHighlight = 'yellow'))
        vWavelengthChannelOrder  = int(self.ReadLine("Wavelength Channel Order (0=反序 1=正序) : ", bHighlight = 'red'))

        self.ReadLine("Note : compensate wavelength after calibrate Wavelength done(please press Enter to continue)!!!",
                      bHighlight = 'yellow')

        dictWave = self.APL_GetWaveLUT('Arm(after calibrate)')

        if self.WAVE_CH_NUM == 96:
            aFreqList = dictWave['Frequency'][1 : 97]
        else:
            aFreqList = dictWave['Frequency']

        vCompensateMax        = 0
        vCompensateMaxChannel = 1
        for vWaveChannel in range(vWaveChannelStart, vWaveChannelvEnd + 1 , 1):
            if vWavelengthChannelOrder == 0:
                vWaveChannelor = vWaveChannelvEnd - vWaveChannel + 1
            else:
                vWaveChannelor = vWaveChannel
            
            if vWaveChannel != vWaveChannelStart:
                self.DUT_SwitchWaveChannel(vWaveChannel - 1 if vWaveChannel!= 1 else 2)
            self.DUT_SwitchWaveChannel(vWaveChannel)

            vCurrentCPIDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
            # self.printf("当前CP： %d \n" %vCurrentCPIDAC)
            vRawCPIDAC     = vCurrentCPIDAC
            vTargetWave    = round(self.LIGHT_SPEED / (aFreqList[vWaveChannel - 1] * 1000), 4)
            self.PrintfTitle(" Compensate %d Wavelength Channel(%f nm)"
                            % (vWaveChannel, vTargetWave), LOG_LINE_STR_COUNT)

            sSubTitle = 'WaveChannel    Frequency(THz)    TargetWave(nm)    CurrentWave(nm)  Error    CP_DAC'
            self.Printf("%s\n" % sSubTitle, bHighlight = 'cyan')

            while True:
                self.Printf("%s" % str(vWaveChannel).ljust(15))

                # get frequency
                vFreq = aFreqList[vWaveChannel - 1]
                self.Printf("%s" % str(vFreq).ljust(18))

                # get ideal wavelength
                self.Printf("%s" % str(vTargetWave).ljust(18))

                # get current wavelength
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                self.Printf("%s" % str(vCurrentWave).ljust(17))

                # get wavelength error
                vError = round(vTargetWave - vCurrentWave, 4)
                self.Printf("%s" % str(vError).ljust(9))

                if vError > (5 * self.G_WAVE_VAL):
                    raise Exception("Wavelength error is too big, CP just use for compensate 1-4G error!!!")

                # get current CP DAC
                self.Printf("%s\n" % str(vCurrentCPIDAC))

                if abs(vError) < abs(vErrorExpected):
                    self.DUT_UpdateWaveArmLUT('CP', vWaveChannelor, vCurrentCPIDAC)
                    self.Printf("CP VDAC compensate value : %d\n" % (vCurrentCPIDAC - vRawCPIDAC))
                    if vCompensateMax < abs(vCurrentCPIDAC - vRawCPIDAC):
                        vCompensateMax = abs(vCurrentCPIDAC - vRawCPIDAC)
                        vCompensateMaxChannel = vWaveChannel
                    break
                else:
                    vCurrentCPIDAC = (vCurrentCPIDAC - COMPENSATE_STEP) \
                                     if (vError < 0) \
                                     else (vCurrentCPIDAC + COMPENSATE_STEP)
                    self.PI11211_IDAC_Write(self.dictArm['CP'], 0)
                    self.PI11211_IDAC_Write(self.dictArm['CP'], vCurrentCPIDAC)
                    time.sleep(0.1)

        self.Printf("Compensate MAX channel is %d, compensate value is %d\n"
                    % (vCompensateMaxChannel, vCompensateMax),
                    bHighlight = 'yellow')

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_apc(self, args):
        'apc --- get Software APC PID waveform'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'apc'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        vScanCount = int(self.ReadLine("Scan count : "))

        self.PrintfTitle(TITLE, LOG_LINE_STR_COUNT)

        dictExcel = self.DUT_GetApcPidWaveForm(vScanCount)

        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'apc_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_compensateSOA(self, args):
        'compensateSOA --- compensate SOA'
        
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'compensateSOA'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vChannelStart  = int(  self.ReadLine("The start channel   : ",  bHighlight = 'yellow'))
        vChannelvEnd    = int(  self.ReadLine("The vEnd channel     : ",  bHighlight = 'yellow'))
        vTargetPower   = float(self.ReadLine("Target TXPower(dBm) : ",  bHighlight = 'yellow'))
        vErrorExpected = float(self.ReadLine("Error Expected(dBm) : ",  bHighlight = 'yellow'))
        bUpdateLUT     = True   \
                         if int(self.ReadLine("Update LUT(0=do nothing, 1=Update) : ",  bHighlight = 'yellow')) == 1 \
                         else False

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.TXOPM_Init('TXOPM', 1550, LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Compensate SOA ", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'Channel' : [],
            'SOA'     : [],
            'MPD1'    : [],
            'MPD2'    : [],
            'R'       : [],
            'MPD3'    : [],
            'MPD4'    : [],
            'TXPWR'   : [],
        }

        stepvalue = 3

        for vChannel in range(vChannelStart, vChannelvEnd + 1, 1):
            dictExcel['Channel'].append(vChannel)
            sDesc = ' Compensate SOA for Channel %d ' % vChannel
            self.Printf("%s\n" % sDesc.center(LOG_LINE_STR_COUNT, '='), bHighlight = 'yellow')

            if vChannel == vChannelStart:
                self.DUT_SwitchWaveChannel(vChannel - 1 if vChannel!= 1 else 2)
            self.DUT_SwitchWaveChannel(vChannel)

            sDesc = 'Current_Power  Target_Power  SOA  Error_Expected  Current_Error'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

            vDAC = self.SGM41291_ILD_Get()
            while True:
                print('1')
                vCurrentPower = round(self.TXOPM_GetPower(0), 4)
                print('2')
                self.Printf("%s" % str(vCurrentPower).ljust(15))

                self.Printf("%s" % str(vTargetPower).ljust(14))
                self.Printf("%s" % str(vDAC).ljust(5))
                self.Printf("%s" % str(vErrorExpected).ljust(16))
                self.Printf("%s\n" % str(round(vCurrentPower - vTargetPower, 2)).ljust(16))

                if abs(vCurrentPower - vTargetPower) < abs(vErrorExpected):
                    break

                if vCurrentPower > vTargetPower:
                    vDAC -= stepvalue if (abs(vCurrentPower - vTargetPower) > 2 * vErrorExpected) else 2
                else:
                    vDAC += stepvalue if (abs(vCurrentPower - vTargetPower) > 2 * vErrorExpected) else 2

                if vDAC > 0xFF or vDAC < 0:
                    raise Exception("SOA VDAC reach limit!!!")

                self.SGM41291_REG_Write(0x20, [vDAC])
                time.sleep(0.1)

            sDesc = 'SOA    MPD1    MPD2    R      MPD3    MPD4    TXPWR'
            self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

            self.Printf("%s" % str(vDAC).ljust(7))
            dictExcel['SOA'].append(vDAC)

            vMPD1 = self.DUT_MPD_Read(1)
            self.Printf("%s" % str(vMPD1).ljust(8))
            dictExcel['MPD1'].append(vMPD1)

            vMPD2 = self.DUT_MPD_Read(2)
            self.Printf("%s" % str(vMPD2).ljust(8))
            dictExcel['MPD2'].append(vMPD2)

            vR = round(vMPD1/vMPD2, 4)
            self.Printf("%s" % str(vR).ljust(7))
            dictExcel['R'].append(vR)

            vMPD3 = self.DUT_MPD_Read(3)
            self.Printf("%s" % str(vMPD3).ljust(8))
            dictExcel['MPD3'].append(vMPD3)

            vMPD4 = self.DUT_MPD_Read(4)
            self.Printf("%s" % str(vMPD4).ljust(8))
            dictExcel['MPD4'].append(vMPD4)

            vPower = round(self.TXOPM_GetPower(0), 4)
            self.Printf("%s\n" % str(vPower).ljust(10))
            dictExcel['TXPWR'].append(vPower)

            # update software APC LUT
            if bUpdateLUT:
                self.DUT_UpdateWaveApcLUT(vChannel, vMPD4)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        # create doc folder
        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocDirPath + 'compensateSOA.xlsx')

        self.LogEnd()

    def do_scanWaveByChangeSOA(self, args):
        'scanWaveByChangeSOA --- scan wavelength by change SOA current'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanWaveByChangeSOA'
        
        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        sChannel        =       self.ReadLine("Wavelength channel(eg : 1/50/96)   : ", bHighlight = 'yellow')
        vSoaCurrentMin  = float(self.ReadLine("SOA Current min value(unit is mA)  : ", bHighlight = 'yellow'))
        vSoaCurrentMax  = float(self.ReadLine("SOA Current max value(unit is mA)  : ", bHighlight = 'yellow'))
        vSoaCurrentStep = float(self.ReadLine("SOA Current step value(unit is mA) : ", bHighlight = 'yellow'))
        aChannelList    = sChannel.split('/')

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Scan Wave by change SOA ", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'SOA(mA)'        : [],
            'Channel'        : [],
            'Wavelength(nm)' : [],
        }
        vCurrent = vSoaCurrentMin - vSoaCurrentStep

        bFirst = True
        while True:
            vCurrent += vSoaCurrentStep
            vCurrent  = vSoaCurrentMax if (vCurrent > vSoaCurrentMax) else vCurrent

            self.DUT_SOA_Set(vCurrent)
            if bFirst:
                time.sleep(10)
                bFirst = False
            time.sleep(10)

            sDesc = 'SOA(mA)        Channel        Wavelength(nm)'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

            for vChannel in aChannelList:
                self.DUT_SwitchWaveChannel(int(vChannel) - 1 if int(vChannel) != 1 else 2)
                self.DUT_SwitchWaveChannel(int(vChannel))
                time.sleep(2)

                self.Printf("%s" % str(vCurrent).ljust(15))
                dictExcel['SOA(mA)'].append(vCurrent)

                self.Printf("%s" % str(vChannel).ljust(15))
                dictExcel['Channel'].append(vChannel)

                vWave = self.FastWaveMenter.GetWavelength()
                self.Printf("%s\n" % str(vWave).ljust(15))
                dictExcel['Wavelength(nm)'].append(vWave)

            if vCurrent == vSoaCurrentMax:
                break

        self.PrintfDone(LOG_LINE_STR_COUNT)

        # create document
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'scanWaveByChangeSOA_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.LogEnd()

    def do_scanTXOPM(self, args):
        'scanTXOPM --- scan TXOPM'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanTXOPM'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vChannelStart  = int(  self.ReadLine("The start channel   : ",  bHighlight = 'yellow'))
        vChannelvEnd    = int(  self.ReadLine("The vEnd channel     : ",  bHighlight = 'yellow'))

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.TXOPM_Init('TXOPM', 1550, LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Scan TXOPM ", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'Channel' : [],
            'SOA'     : [],
            'MPD1'    : [],
            'MPD2'    : [],
            'R'       : [],
            'MPD3'    : [],
            'MPD4'    : [],
            'TXPWR'   : [],
            'TXOPM'   : [],
        }

        dictTXOPM = {'MaxTXOPM' : '', 'MinTXOPM' : [], 'MaxChannel' : [], 'MinChannel' : []}

        sTitle = 'Channel    SOA    MPD1    MPD2    R      MPD3    MPD4    TXPWR  TXOPM'
        self.Printf("%s\n" % sTitle, bHighlight = 'cyan')
        for vChannel in range(vChannelStart, vChannelvEnd + 1, 1):
            if vChannel == vChannelStart:
                self.DUT_SwitchWaveChannel(vChannel - 1 if vChannel!= 1 else 2)
            self.DUT_SwitchWaveChannel(vChannel)
            time.sleep(2)
            dictExcel['Channel'].append(vChannel)
            self.Printf("%s" % str(vChannel).ljust(11))

            vSOA = self.SGM41291_ILD_Get()
            self.Printf("%s" % str(vSOA).ljust(7))
            dictExcel['SOA'].append(vSOA)

            vMPD1 = self.DUT_MPD_Read(1)
            self.Printf("%s" % str(vMPD1).ljust(8))
            dictExcel['MPD1'].append(vMPD1)
            
            vMPD2 = 1
            # vMPD2 = self.DUT_MPD_Read(2)
            # self.Printf("%s" % str(vMPD2).ljust(8))
            dictExcel['MPD2'].append(vMPD2)
            
            vR = 1
            # vR = round(vMPD1/vMPD2, 4)
            self.Printf("%s" % str(vR).ljust(7))
            dictExcel['R'].append(vR)

            vMPD3 = self.DUT_MPD_Read(3)
            self.Printf("%s" % str(vMPD3).ljust(8))
            dictExcel['MPD3'].append(vMPD3)

            vMPD4 = self.DUT_MPD_Read(4)
            self.Printf("%s" % str(vMPD4).ljust(8))
            dictExcel['MPD4'].append(vMPD4)

            vTXPWR = round(self.DUT_GetDDM()['TXPWR'], 2)
            self.Printf("%s" % str(vTXPWR).ljust(7))
            dictExcel['TXPWR'].append(vTXPWR)

            vPower = round(self.TXOPM_GetPower(0), 4)
            self.Printf("%s\n" % str(vPower).ljust(10))
            dictExcel['TXOPM'].append(vPower)

            if vChannel == vChannelStart:
                dictTXOPM['MaxTXOPM'] = vPower
                dictTXOPM['MinTXOPM'] = vPower
                dictTXOPM['MaxChannel'] = vChannel
                dictTXOPM['MinChannel'] = vChannel
            else:
                if vPower > dictTXOPM['MaxTXOPM']:
                    dictTXOPM['MaxTXOPM'] = vPower
                    dictTXOPM['MaxChannel'] = vChannel
                if vPower < dictTXOPM['MinTXOPM']:
                    dictTXOPM['MinTXOPM'] = vPower
                    dictTXOPM['MinChannel'] = vChannel

            # over program when press ESC
            if self._vt.ReadKey() == '\x1B':    #ESC
                break

        self.Printf("Max TXOPM channel is %d, TXOPM is %f dBm\n"
                    % (dictTXOPM['MaxChannel'], dictTXOPM['MaxTXOPM'])
                    , bHighlight = 'yellow')
        self.Printf("Min TXOPM channel is %d, TXOPM is %f dBm\n"
                    % (dictTXOPM['MinChannel'], dictTXOPM['MinTXOPM'])
                    , bHighlight = 'yellow')
        self.Printf("TXOPM difference is %f dBm\n" % (dictTXOPM['MaxTXOPM'] - dictTXOPM['MinTXOPM']))
        self.PrintfDone(LOG_LINE_STR_COUNT)

        # create doc folder
        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocDirPath + 'scanTXOPM.xlsx')

        self.LogEnd()

    def do_calRXPWR(self, args):
        'calRXPWR --- calibrate RXPWR'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calRXPWR'
        
        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vRXOPMDifff = float(self.ReadLine("please input RX OPM difference value(Unit = dBm): ",
                                           bHighlight = 'yellow'))
        sTargetList = self.ReadLine("please input target RXPWR(eg : -2/-4/-5, unit is dBm): ",
                                    bHighlight = 'yellow')
        aTargetList = sTargetList.split('/')

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.RXOPM_Init('RXOPM', 1550, LOG_LINE_STR_COUNT)
        self.RXVOA_Init('RXVOA', 1550, LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Calibrate RXPWR ", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'ADC'   : [],
            'RXPWR' : [],
        }

        vIndex = 1
        for vVal in aTargetList:
            self.PrintfTitle(" Point %d " % vIndex, LOG_LINE_STR_COUNT)
            vIndex += 1

            sDesc = 'Setting RXOPM to %.2f dBm ' % float(vVal)
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.APL_RXOPM_CTRL(float(vVal), vRXOPMDifff)
            self.Printf(" Done.\n")

            # get RXPWR ADC
            dictExcel['ADC'].append(self.DUT_RXPWR_ADC_Read())

            # get RXPWR
            dictExcel['RXPWR'].append(dBm2mW(self.RXOPM_GetPower(vRXOPMDifff))*10000)   # dBm -> 0.1uW

        sDesc = 'ADC   RXPWR(1LSB = 0.1 uW)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
        for vIndex in range(len(dictExcel['ADC'])):
            self.Printf("%s"   % str(dictExcel['ADC'][vIndex]).ljust(6))
            self.Printf("%s\n" % str(dictExcel['RXPWR'][vIndex]).ljust(10))

        aResultList = np.polyfit(dictExcel['ADC'], dictExcel['RXPWR'], 1)
        sA = '%E' % aResultList[0]
        sB = (('+%E' % aResultList[1]) if (aResultList[1] >= 0) else ('%E' % aResultList[1]))
        self.Printf("Y = %s*X %s\n"
                    % (sA, sB),
                    bHighlight = 'yellow')

        vSlope      = int(aResultList[0] * 256 + 0.5)
        vOffset     = int(aResultList[1])
        aSlopeList  = UintToList(vSlope)
        aOffsetList = UintToList(vOffset)

        # save calibrate slope and offset
        self.SwitchPage(0x81)
        self.Write(0x90, aSlopeList)
        self.Write(0x94, aOffsetList)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_calCaseTEMP(self, args):
        'calCaseTEMP --- calibrate CaseTEMP'
        
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calCaseTEMP'
        
        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        self.LogStart(TITLE)

        self.PrintfTitle(" Calibrate CaseTEMP ", LOG_LINE_STR_COUNT)

        # get related params
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        sPath = self.ReadLine("Please input the excel file path : ", bHighlight = 'yellow')
        vWorkBook    = openpyxl.load_workbook(sPath)
        vWorkSheetLT = vWorkBook['LT']
        vWorkSheetRT = vWorkBook['RT']
        vWorkSheetHT = vWorkBook['HT']

        aADC = []
        aCaseTEMP = []
        vCell = vWorkSheetLT.cell(6, 2)
        aADC.append(int(vCell.value, 16))
        vCell = vWorkSheetRT.cell(6, 2)
        aADC.append(int(vCell.value, 16))
        vCell = vWorkSheetLT.cell(6, 3)
        aCaseTEMP.append(float(vCell.value) * 256.0)
        vCell = vWorkSheetRT.cell(6, 3)
        aCaseTEMP.append(float(vCell.value) * 256.0)
        aResultList = np.polyfit(aADC, aCaseTEMP, 1)
        vSlope      = int(aResultList[0] * 256.0)
        vOffset     = int(aResultList[1])
        aSlopeList  = UintToList(vSlope)
        aOffsetList = UintToList(vOffset)
        self.SwitchPage(0x89)
        self.Write(0x8A, [0xFF, 0xFF])
        time.sleep(0.1)
        self.Write(0x8C, aSlopeList)
        time.sleep(0.1)
        self.Write(0x90, aOffsetList)
        time.sleep(0.1)
        sA = '%E' % aResultList[0]
        sB = (('+%E' % aResultList[1]) if (aResultList[1] >= 0) else ('%E' % aResultList[1]))
        self.Printf("LT->RT, Y = %s*X %s\n"
                    % (sA, sB),
                    bHighlight = 'yellow')

        # calculate 45 C ADC
        vADC = int((45.0 * 256.0 - aResultList[1]) / aResultList[0])
        self.Printf("45 C ADC is 0x%04X\n" % vADC, bHighlight = 'yellow')

        aADC = []
        aCaseTEMP = []
        vCell = vWorkSheetRT.cell(6, 2)
        aADC.append(int(vCell.value, 16))
        vCell = vWorkSheetHT.cell(6, 2)
        aADC.append(int(vCell.value, 16))
        vCell = vWorkSheetRT.cell(6, 3)
        aCaseTEMP.append(float(vCell.value) * 256.0)
        vCell = vWorkSheetHT.cell(6, 3)
        aCaseTEMP.append(float(vCell.value) * 256.0)
        aResultList = np.polyfit(aADC, aCaseTEMP, 1)
        vSlope      = int(aResultList[0] * 256.0)
        vOffset     = int(aResultList[1])
        aSlopeList  = UintToList(vSlope)
        aOffsetList = UintToList(vOffset)
        self.SwitchPage(0x89)
        self.Write(0x80, UintToList(aADC[0], 16))
        time.sleep(0.1)
        self.Write(0x82, aSlopeList)
        time.sleep(0.1)
        self.Write(0x86, aOffsetList)
        time.sleep(0.1)
        sA = '%E' % aResultList[0]
        sB = (('+%E' % aResultList[1]) if (aResultList[1] >= 0) else ('%E' % aResultList[1]))
        self.Printf("RT->HT, Y = %s*X %s\n"
                    % (sA, sB),
                    bHighlight = 'yellow')

        # calculate 55 C ADC
        vADC = int((50 * 256.0 - aResultList[1]) / aResultList[0])
        self.Printf("55 C ADC is 0x%04X\n" % vADC, bHighlight = 'yellow')

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_updateCompensateLUT(self, args):
        'updateCompensateLUT --- Upadte compensate LUT'

        LUT_TEMP_START_VAL = -40    # unit is C
        LUT_TEMP_STEP      = 3      # unit is C
        LUT_VAL_BYTELEN    = 2
        LUT_START_OFFSET   = 0x80
        LUT_TEMP_vEnd_VAL   = 122    # unit is C
        LUT_vEnd_OFFSET     = 0xEA
        LOG_LINE_STR_COUNT = 80

        # syntax check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                         self._fwId,
                                         self.GetVendorPN(),
                                         self.GetVendorSN())

        # log start
        self.LogStart('LUT-')

        sDesc = 'Please input LUT Page(hex) : '
        vPage = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)

        # init factory password
        self.EnterPwd(0xD1E95B93)
        self.SwitchPage(vPage)
        #
        # # LT
        # sDesc             = 'LT->RT 温度区间进行拟合曲线的‘最小温度点的值(拉平曲线的点)’(unit is C) : '
        # vLT2RTMinCaseTEMP = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        # sDesc             = '进行拟合LT->RT曲线LT温度值 (unit is C) : '
        # vLTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        # sDesc             = '当温度为 %s C(LT), AD/DA值 : ' % str(vLTCaseTEMP)
        # vLTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)

        # # RT
        # sDesc             = '进行拟合LT->RT/RT->HT曲线RT温度值 (unit is C) : '
        # vRTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        # sDesc             = '当温度为 %s C(LT), AD/DA值 : ' % str(vRTCaseTEMP)
        # vRTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)

        # # HT
        # sDesc             = 'RT->HT 温度区间进行拟合曲线的‘最大温度点的值(拉平曲线的点)’(unit is C) : '
        # vRT2HTMaxCaseTEMP = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        # sDesc             = '进行拟RT->HT曲线HT温度值 (unit is C) : '
        # vHTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        # sDesc             = '当温度为 %s C(LT), AD/DA值 : '  % str(vHTCaseTEMP)
        # vHTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)
        #拉平
        sDesc             = 'LT->RT 温度区间进行拟合曲线的‘最小温度点的值(拉平曲线的点)’(unit is C) : '
        vLT2RTMinCaseTEMP = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        sDesc             = 'RT->HT 温度区间进行拟合曲线的‘最大温度点的值(拉平曲线的点)’(unit is C) : '
        vRT2HTMaxCaseTEMP = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        #温度
        sDesc             = '进行拟合LT->RT曲线LT温度值 (unit is C) : '
        vLTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        sDesc             = '进行拟合LT->RT/RT->HT曲线RT温度值 (unit is C) : '
        vRTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        sDesc             = '进行拟RT->HT曲线HT温度值 (unit is C) : '
        vHTCaseTEMP       = float(self.ReadLine(sDesc, bHighlight = 'yellow'))
        #DAC
        sDesc             = '当温度为 %s C(LT), AD/DA值 : ' % str(vLTCaseTEMP)
        vLTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)
        sDesc             = '当温度为 %s C(LT), AD/DA值 : ' % str(vRTCaseTEMP)
        vRTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)
        sDesc             = '当温度为 %s C(LT), AD/DA值 : '  % str(vHTCaseTEMP)
        vHTADC            = int(self.ReadLine(sDesc, bHighlight = 'yellow'), 16)


        # print title
        self.PrintfTitle(" Update LUT ", LOG_LINE_STR_COUNT)

        vLTOffset       = self._DUT_GetCompensateLUTOffset(vLTCaseTEMP)
        vRTOffset       = self._DUT_GetCompensateLUTOffset(vRTCaseTEMP)
        vHTOffset       = self._DUT_GetCompensateLUTOffset(vHTCaseTEMP)
        vLT2RTMinOffset = self._DUT_GetCompensateLUTOffset(vLT2RTMinCaseTEMP)
        vRT2HTMaxOffset = self._DUT_GetCompensateLUTOffset(vRT2HTMaxCaseTEMP)

        # fitted curve(LT->RT)
        vCount = int((vRTOffset - vLTOffset) / LUT_VAL_BYTELEN)
        vSlope = (vRTADC - vLTADC) / vCount
        self._DUT_UpdateCompensateLUT(vLTCaseTEMP, vRTCaseTEMP, vLTOffset, vCount, vSlope, vLTADC)
        vSlope = (vRTADC - vLTADC) / vCount
        vCount = int((vLTOffset - vLT2RTMinOffset) / LUT_VAL_BYTELEN)
        vADC   = (vLTADC - vSlope * vCount)
        self._DUT_UpdateCompensateLUT(vLT2RTMinCaseTEMP,
                                      vLTCaseTEMP,
                                      vLT2RTMinOffset,
                                      vCount,
                                      vSlope,
                                      vADC)

        # fitted curve(MinCaseTEMP->LT, use same AD/DA value)
        vCount = int((vLTOffset - vLT2RTMinOffset) / LUT_VAL_BYTELEN)
        vADC   = (vLTADC - vSlope * vCount)
        vCount = int((vLT2RTMinOffset - LUT_START_OFFSET) / LUT_VAL_BYTELEN)
        vSlope = 0
        self._DUT_UpdateCompensateLUT(LUT_TEMP_START_VAL,
                                      vLT2RTMinCaseTEMP,
                                      LUT_START_OFFSET,
                                      vCount,
                                      vSlope,
                                      vADC)

        # fitted curve(RT->HT)
        vCount = int((vHTOffset - vRTOffset) / LUT_VAL_BYTELEN)
        vSlope = (vHTADC - vRTADC) / vCount
        self._DUT_UpdateCompensateLUT(vRTCaseTEMP, vHTCaseTEMP, vRTOffset, vCount, vSlope, vRTADC)
        vADC   = vHTADC
        vCount = int((vRT2HTMaxOffset - vHTOffset) / LUT_VAL_BYTELEN)
        self._DUT_UpdateCompensateLUT(vHTCaseTEMP,
                                      vRT2HTMaxCaseTEMP,
                                      vHTOffset,
                                      vCount,
                                      vSlope,
                                      vADC)

        # fitted curve(HT->maxCaseTEMP, use same AD/DA value)
        vCount = int((vRT2HTMaxOffset - vHTOffset) / LUT_VAL_BYTELEN)
        vADC   = (vHTADC + vSlope * vCount)
        vCount = int((LUT_vEnd_OFFSET - vRT2HTMaxOffset) / LUT_VAL_BYTELEN)
        vSlope = 0
        self._DUT_UpdateCompensateLUT(vRT2HTMaxCaseTEMP,
                                      LUT_TEMP_vEnd_VAL,
                                      vRT2HTMaxOffset,
                                      vCount,
                                      vSlope,
                                      vADC)

        self.LogEnd()

    def do_compensatePreTosaTEMP(self, args):
        'compensatePreTosaTEMP --- compensate Pre TosaTEMP'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'compensatePreTosaTEMP'
        LUT_TEMP_START_VAL = -40    # unit is C
        LUT_TEMP_STEP      = 3      # unit is C
        LUT_VAL_BYTELEN    = 2
        LUT_START_OFFSET   = 0x80
        LUT_TEMP_vEnd_VAL   = 122    # unit is C
        LUT_vEnd_OFFSET     = 0xEA
        PAGE               = 0x8F
        TEC_TEMP_MAX       = 60
        TEC_TEMP_MIN       = 30

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vTargetTEMP = float(self.ReadLine("Please input TEC TEMP(Unit = C) : ", bHighlight = 'yellow'))

        self.PrintfTitle(" Compensate Pre TosaTEMP ", LOG_LINE_STR_COUNT)

        vTargetOffset = self._DUT_GetCompensateLUTOffset(vTargetTEMP)

        vTEMP = LUT_TEMP_START_VAL

        sDesc = "Offset     DAC"
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
        while True:
            vOffset = self._DUT_GetCompensateLUTOffset(vTEMP)
            self.Printf("%s" % hex(vOffset).upper().ljust(11))

            if 45 < vTEMP < 55:
                vDAC = self.DUT_CalTEC(vTargetTEMP)
            else:
                if vTEMP < 45:
                    vDAC = self.DUT_CalTEC(vTEMP + 15)
                else:
                    vDAC = self.DUT_CalTEC(vTEMP - 5)

            if vTEMP < TEC_TEMP_MIN:
                vDAC = self.DUT_CalTEC(TEC_TEMP_MIN)
            elif vTEMP > TEC_TEMP_MAX:
                vDAC = self.DUT_CalTEC(vTargetTEMP)

            self.Printf("%s\n" % hex(vDAC).upper())
            self.SwitchPage(PAGE)
            self.Write(vOffset, UintToList(vDAC, 16))
            time.sleep(0.1)

            vTEMP += LUT_TEMP_STEP

            if vTEMP == (LUT_TEMP_vEnd_VAL - LUT_TEMP_STEP) or vOffset > LUT_vEnd_OFFSET:
                break

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_monitor(self, args):
        'monitor --- monitor DUT wavelength and DDMI'
        
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'monitor'
        
        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        # get related params
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vChannelStart  = int(self.ReadLine  ("Please input the start channel  : ", bHighlight = 'yellow'))
        vChannelvEnd    = int(self.ReadLine  ("Please input the vEnd channel    : ", bHighlight = 'yellow'))
        vErrorExpected = float(self.ReadLine("Please input the error expected : ", bHighlight = 'yellow'))

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # create document
        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)
        slogPath = sDocDirPath + 'monitor.txt'
        fileLog  = open(slogPath, 'w')

        dictWave = self.APL_GetWaveLUT()

        dictNoteExcel = \
        {
            'CaseTEMP'          : [],
            'WaveChannel'       : [],
            'Frequency(THz)'    : [],
            'TXPWR'             : [],
            'IdealWave(nm)'     : [],
            'CurrentWave(nm)'   : [],
            'Error'             : [],
            'Result(Pass/Fail)' : [],
        }

        bFirst = True
        while True:
            dictExcel = {}

            # get DUT DDM
            dictDDM = self.DUT_GetDDM()

            for sKey in dictDDM.keys():
                vValue = round(dictDDM[sKey], 2)
                dictExcel[sKey] = vValue
                self.Printf("%s : " % (sKey.ljust(8)), bHighlight = 'yellow')
                if sKey == 'CaseTEMP' or sKey == 'LDTEMP':
                    self.Printf("%s C\n" % str(vValue))
                elif sKey == 'TXPWR' or sKey == 'RXPWR':
                    self.Printf("%s dBm\n" % str(vValue))
                elif sKey == 'VCC':
                    self.Printf("%s V\n" % str(vValue))
                elif sKey == 'TXBIAS' or sKey == 'ITEC':
                    self.Printf("%s mA\n" % str(vValue))

            # get status
            dictStatus = self.DUT_GetStatus()
            time.sleep(0.2)
            dictStatus = self.DUT_GetStatus()

            bLineBreak = False
            sStatus = ''
            for sKey in dictStatus.keys():
                if sKey.endswith('_AL') or sKey.endswith('_AH'):
                    if dictStatus[sKey] == 1:
                        sStatus += sKey + '/'
                elif sKey in ['ResetComplete', 'MODNR', 'RXLOL', 'RXLOS', 'RXNR', 'TXLOL',
                            'TXFLT', 'TXNR', 'Tx_Dither', 'NewChannel', 'BadChannel',
                            'WaveUnlock', 'TECFLT', 'APDFLT']:
                    if dictStatus[sKey] == 1:
                        sStatus += sKey + '/'
                else:
                    dictExcel[sKey] = "HIGH" if dictStatus[sKey] == 1 else "LOW"

                if sKey == 'DataNotReady':
                    self.PrintfTitle("Real-Time Status", LOG_LINE_STR_COUNT)

                if sKey == 'CaseTEMP_AL':
                    self.PrintfTitle("Alarm and Warning", LOG_LINE_STR_COUNT)

                if sKey == 'ResetComplete':
                    self.PrintfTitle("Latch and Interrupt", LOG_LINE_STR_COUNT)

                vValue = dictStatus[sKey]
                self.Printf("%s : " % (sKey.ljust(14)), bHighlight = 'yellow')
                if vValue == 1 and sKey != 'RT_INTL':
                    self.Printf("H", bHighlight = 'RED')
                elif vValue == 0 and sKey != 'RT_INTL':
                    self.Printf("L", bHighlight = 'GREEN')
                else:
                    if vValue == 1:
                        self.Printf("H", bHighlight = 'GREEN')
                    else:
                        self.Printf("L", bHighlight = 'RED')
                self.Printf("   ")

                if sKey in ['TXNR', 'ITEC_WH']:
                    bLineBreak = True

                if bLineBreak:
                    self.Printf("\n")
                    bLineBreak = False
                else:
                    bLineBreak = True

            if sStatus != '':
                dictExcel["Interrupt/Alarm/Warning"] = sStatus[0 : -1]
            else:
                dictExcel['Interrupt/Alarm/Warning'] = 'No Alarm/Warning'
            self.Printf("\n")

            if bFirst:
                for sKey in dictExcel.keys():
                    sDesc = sKey + '    '
                    fileLog.write(sDesc)
                    bFirst = False
            else:
                for sKey in dictExcel.keys():
                    sDesc = str(dictExcel[sKey]) + '    '
                    fileLog.write(sDesc)
            fileLog.write('\n')
            fileLog.flush()

            dictWaveExcel = \
            {
                'WaveChannel'       : [],
                'Frequency(THz)'    : [],
                'TXPWR'             : [],
                'CaseTEMP'          : [],
                'LDTEMP'            : [],
                'TEC_VDAC'          : [],
                'IdealWave(nm)'     : [],
                'CurrentWave(nm)'   : [],
                'Error'             : [],
                'Result(Pass/Fail)' : [],
            }

            sSubTitle = 'WaveChannel    Frequency(THz)    TXPWR    CaseTEMP  LDTEMP  TEC_VDAC  IdealWave(nm)    CurrentWave(nm)    Error    Result(Pass/Fail)'
            self.Printf("%s\n" % sSubTitle, bHighlight = 'cyan')

            for vWaveChannel in range(vChannelStart, vChannelvEnd+1 , 1):

                time.sleep(2)

                
                self.DUT_SwitchWaveChannel(vWaveChannel)

                dictWaveExcel['WaveChannel'].append(vWaveChannel)
                self.Printf("%s" % str(vWaveChannel).ljust(15))

                # get frequency
                if self.WAVE_CH_NUM == 100:
                    vFreq = dictWave['Frequency'][vWaveChannel - 1]
                else:
                    vFreq = dictWave['Frequency'][1 : 96 + 1][vWaveChannel - 1]
                dictWaveExcel['Frequency(THz)'].append(vFreq)
                self.Printf("%s" % str(vFreq).ljust(18))

                # get TXPWR
                vTXPWR = round(self.FastWaveMenter.GetPower(), 2)
                dictWaveExcel['TXPWR'].append(vTXPWR)
                self.Printf("%s" % str(vTXPWR).ljust(9))

                # get CaseTEMP
                vCaseTEMP = round(self.DUT_GetDDM()['CaseTEMP'], 2)
                dictWaveExcel['CaseTEMP'].append(vCaseTEMP)
                self.Printf("%s" % str(vCaseTEMP).ljust(10))

                # get LDTEMP
                vLDTEMP = round(self.DUT_GetDDM()['LDTEMP'], 2)
                dictWaveExcel['LDTEMP'].append(vLDTEMP)
                self.Printf("%s" % str(vLDTEMP).ljust(8))

                # get TEC_VDAC
                vVDAC = self.DUT_TEC_VDAC_Read()
                dictWaveExcel['TEC_VDAC'].append(vVDAC)
                self.Printf("%s" % str(vVDAC).ljust(10))

                # get ideal wavelength
                if self.WAVE_CH_NUM == 100:
                    vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]
                else:
                    vIdealWave = dictWave['Wavelength'][1 : 96 + 1][vWaveChannel - 1]

                vIdealWave = round(self.LIGHT_SPEED / (vFreq * 1000), 4)
                dictWaveExcel['IdealWave(nm)'].append(vIdealWave)
                self.Printf("%s" % str(vIdealWave).ljust(17))

                # get current wavelength
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                dictWaveExcel['CurrentWave(nm)'].append(vCurrentWave)
                self.Printf("%s" % str(vCurrentWave).ljust(19))

                # get wavelength error
                vError = round(vIdealWave - vCurrentWave, 3)
                dictWaveExcel['Error'].append(vError)
                self.Printf("%s" % str(vError).ljust(9))

                if abs(vError) >= abs(vErrorExpected):
                    self.Printf("Fail", bHighlight = 'red')

                    dictWaveExcel['Result(Pass/Fail)'].append('Fail')

                    dictNoteExcel['CaseTEMP'].append(dictExcel['CaseTEMP'])
                    dictNoteExcel['WaveChannel'].append(vWaveChannel)
                    dictNoteExcel['Frequency(THz)'].append(vFreq)
                    dictNoteExcel['TXPWR'].append(vTXPWR)
                    dictNoteExcel['IdealWave(nm)'].append(vIdealWave)
                    dictNoteExcel['CurrentWave(nm)'].append(vCurrentWave)
                    dictNoteExcel['Error'].append(vError)
                    dictNoteExcel['Result(Pass/Fail)'].append('Fail')
                else:
                    self.Printf("Pass", bHighlight = 'green')
                    dictWaveExcel['Result(Pass/Fail)'].append('Pass')
                self.Printf("\n")

                # over program when press ESC
                if self._vt.ReadKey() == '\x1B':    #ESC
                    break

            # over program when press ESC
            if self._vt.ReadKey() == '\x1B':    #ESC
                break

            # create document
            vCaseTEMP = dictExcel['CaseTEMP']

            sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'+ str(vCaseTEMP) + ' C/'
            if not os.path.exists(sDocDirPath):
                os.makedirs(sDocDirPath)

            vDataFrame = pd.DataFrame(dictWaveExcel)
            vDataFrame.to_excel(sDocDirPath + 'checkWave.xlsx')

            vDataFrame = pd.DataFrame(dictNoteExcel)
            vDataFrame.to_excel(self._logDir + 'document/' + sTestStartTime + '/' + 'checkWave(Error Channel).xlsx')

        self.LogEnd()
        fileLog.close()

    def do_checkSum(self, args):
        'checkSum --- checkSum(A0[01].C0-A0[01].DE)'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'checkSum'
        PAGE               = 0x01
        OFFSET             = 0xC0
        LEN                = 0x1F

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        self.PrintfTitle("Check Sum", LOG_LINE_STR_COUNT)

        self.SwitchPage(PAGE)
        aDataList = self.Read(OFFSET, LEN)

        sDesc     = 'Offset   Data'
        vCheckSum = 0
        self.Printf("%s\n" % sDesc, bHighlight = "yellow")
        for vOffset in range(OFFSET, OFFSET + LEN, 1):
            sOffset = "0x%02X" % vOffset
            self.Printf("%s" % sOffset.ljust(9))

            vData = aDataList[vOffset - OFFSET]
            sData = "0x%02X" % vData
            self.Printf("%s\n" % sData)

            vCheckSum += vData

        # get current checksum
        vCurrentCheckSum = self.Read(0xDF, 1)
        self.Printf("Current   Check Sum is 0x%02X.\n" % vCurrentCheckSum, bHighlight = 'yellow')

        # calculate checksum
        vCheckSum = vCheckSum & 0xFF
        self.Printf("Calculate Check Sum is 0x%02X.\n" % vCheckSum, bHighlight = 'yellow')

        if vCurrentCheckSum != vCheckSum:
            self.Printf("Check Sum is not correct, update checkSum to 0x%02X.\n"
                        % vCheckSum,
                        bHighlight = 'yellow')
            self.Write(0xDF, [vCheckSum])
            time.sleep(0.1)
            if self.Read(0xDF, 1) != vCheckSum:
                raise Exception("Check Sum update failed!!!")
        else:
            self.Printf("Check Sum is correct.\n", bHighlight = 'green')

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_checkCode(self, args):
        'checkCode --- checkCode(A0[01].80-A0[01].BE)'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'checkCode'
        PAGE               = 0x01
        OFFSET             = 0x80
        LEN                = 0x3F

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        self.PrintfTitle("Check Code", LOG_LINE_STR_COUNT)

        self.SwitchPage(PAGE)
        aDataList = self.Read(OFFSET, LEN)

        sDesc      = 'Offset   Data'
        vCheckCode = 0
        self.Printf("%s\n" % sDesc, bHighlight = "yellow")
        for vOffset in range(OFFSET, OFFSET + LEN, 1):
            sOffset = "0x%02X" % vOffset
            self.Printf("%s" % sOffset.ljust(9))

            vData = aDataList[vOffset - OFFSET]
            sData = "0x%02X" % vData
            self.Printf("%s\n" % sData)

            vCheckCode += vData

        # get current checksum
        vCurrentCheckCode = self.Read(0xBF, 1)
        self.Printf("Current   Check Code is 0x%02X.\n" % vCurrentCheckCode, bHighlight = 'yellow')

        # calculate checksum
        vCheckCode = vCheckCode & 0xFF
        self.Printf("Calculate Check Code is 0x%02X.\n" % vCheckCode, bHighlight = 'yellow')

        if vCurrentCheckCode != vCheckCode:
            self.Printf("Check Code is not correct, update checkCode to 0x%02X.\n"
                        % vCheckCode,
                        bHighlight = 'yellow')
            self.Write(0xBF, [vCheckCode])
            time.sleep(0.1)
            if self.Read(0xBF, 1) != vCheckCode:
                raise Exception("Check Code update failed!!!")
        else:
            self.Printf("Check Code is correct.\n", bHighlight = 'green')

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_debug(self, args):
        'debug --- debug'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'debug'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

     
        dictExcel = \
        {
        
          "channel"       : [],
          "WavelengthMSB" : [],
          "WavelengthLSB" : [],
        }
        
        for vWaveChannel in range(1, 96 + 1 , 1):
            self.DUT_SwitchWaveChannel(vWaveChannel)
            self.Printf("Current Channel: {}\t".format(vWaveChannel))
            dictExcel['channel'].append(vWaveChannel)
            vWavelengthMSB =  self.Read(0x48,1)
            vWavelengthLSB =  self.Read(0x49,1)
            self.Printf("WavelengthMSB: {}\t".format(str(vWavelengthMSB)))
            self.Printf("WavelengthLSB: {}\n".format(str(vWavelengthLSB)))
            dictExcel['WavelengthMSB'].append(str(vWavelengthMSB))
            dictExcel['WavelengthLSB'].append(str(vWavelengthLSB))
        sDocDirPath = self._logDir + 'document/' 
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)
        sDocFilePath = sDocDirPath   + '.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocFilePath)

    def do_LookforVAPD(self,args):
        'LookforVAPD <ua target> <vBegin> <vEnd>---  Look for the volatage of APD'
        try:
            if len(args) == 3: 
              pass
            else:
              raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')
            return False
        self.DUT_LookForVapd(args)

    def do_ADCIRSSI(self,args):
        'ADCIRSSI  ---  read the current of RSSI'
        try:
           if len(args) == 0:
              pass
           else:
              raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')
            return False
        temp  = self.DUT_ReadIRSSi()
        self.Printf('{}ua\n'.format(temp))

    def do_setVAPD(self,args):
        'setVAPD <target> ---  set the volatage of APD'
        try:
            if len(args) == 1:
              argsss  = np.float_(args[0])  
              pass
            else:
              raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')
            return False
        if argsss<50:
            self.Printf('设置ADP电压:\n')
            temp = ToInt(self.DUT_voltagetoDAC(argsss))
            self._rdi_VDAC.Write(1,temp)
            temp1 = self.DUT_ReadIRSSi()
            self.Printf('RSSI:{}ua\n'.format(temp1))
        else:
            self.Printf('此时的APD电压过大')
    def do_checkCP(self, args):
        'checkCP --- check CP position'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calCP'

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        sTestTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        self.LogStart(TITLE)

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelvEnd   = int(self.ReadLine("Wavelength Channel vEnd   : ", bHighlight = 'yellow'))
        vWavelengthChannelOrder  = int(self.ReadLine("Wavelength Channel Order (0=反序 1=正序) : ", bHighlight = 'red'))

        dictWave = self.APL_GetWaveLUT()

        if self.WAVE_CH_NUM == 96:
            aFreqList = dictWave['Frequency'][1 : 97]
        else:
            aFreqList = dictWave['Frequency']

        dictExcel = \
        {
            'Channel'         : [],
            'TargetWave(nm)'  : [],
            'CurrentWave(nm)' : [],
            'Delta(nm)'       : [],
            'RawIDAC'         : [],
            'CurrentIDAC'     : [],
            'DeltaIDAC'       : [],
        }

        my_array1 = []
        my_array2 = []
        my_array3 = []
        my_array4 = []
        my_array5 = []

        for vWaveChannel in range(vWaveChannelStart, vWaveChannelvEnd + 1 , 1):
            if vWavelengthChannelOrder == 0:
                vWaveChannelor = vWaveChannelvEnd - vWaveChannel + 1
            else:
                vWaveChannelor = vWaveChannel

            if vWaveChannel == vWaveChannelStart:
                self.DUT_SwitchWaveChannel(vWaveChannel - 1 if vWaveChannel != 1 else 2)
            self.DUT_SwitchWaveChannel(vWaveChannel)
            vTargetWave = round(self.LIGHT_SPEED / (aFreqList[vWaveChannel - 1] * 1000), 4)

            self.PrintfTitle(" Calibrate %d Wavelength Channel CP(%.04f nm)"
                            % (vWaveChannel, vTargetWave),
                            LOG_LINE_STR_COUNT)

            vRawIDAC            = self.PI11211_IDAC_Read(self.dictArm['CP'])
            sArea,vCPCalFoldCnt,channel_save,percentage_save,Suggestion_CP,Wave_error_change,Wave_error_raw = self.APL_CP_Check(vWaveChannelor, 0.5, bUpdateLUT = True)

            if channel_save > 0:
                my_array1.append(channel_save)
                my_array2.append(percentage_save)
                my_array3.append(Suggestion_CP)
                my_array4.append(Wave_error_change)
                my_array5.append(Wave_error_raw)


            vCurrentWave        = round(self.FastWaveMenter.GetWavelength(), 4)

            sDesc = 'Channel  TargetWave(nm)  CurrentWave(nm)    Delta(nm)    RawDAC    CurrentDAC    DeltaDAC'
            self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

            dictExcel['Channel'].append(vWaveChannel)
            self.Printf("%s" % str(vWaveChannel).ljust(9))

            # get target wavelength
            dictExcel['TargetWave(nm)'].append(vTargetWave)
            self.Printf("%s" % str(vTargetWave).ljust(16))

            # get current wavelength
            vCurrentWave = round(self.FastWaveMenter.GetWavelength(), 4)
            dictExcel['CurrentWave(nm)'].append(vCurrentWave)
            self.Printf("%s" % str(vCurrentWave).ljust(19))

            # get wavelenth delta
            vDeltaWave = round(vTargetWave - vCurrentWave, 4)
            dictExcel['Delta(nm)'].append(vDeltaWave)
            self.Printf("%s" % str(vDeltaWave).ljust(13))

            # get raw IDAC
            dictExcel['RawIDAC'].append(vRawIDAC)
            self.Printf("%s" % str(vRawIDAC).ljust(10))

            # get current IDAC
            vCurrentIDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
            dictExcel['CurrentIDAC'].append(vCurrentIDAC)
            self.Printf("%s" % str(vCurrentIDAC).ljust(14))

            # get delta
            vDeltaIDAC = vCurrentIDAC - vRawIDAC
            dictExcel['DeltaIDAC'].append(vDeltaIDAC)
            self.Printf("%s\n" % str(vDeltaIDAC))

        # save data to excel
        sFileDocDirPath = self._logDir + 'document/calCP/' + sTestTime + '/'
        if not os.path.exists(sFileDocDirPath):
            os.makedirs(sFileDocDirPath)
        sExcelPath = sFileDocDirPath + 'calCP.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sExcelPath, index = False)
        i = 0
        if my_array1 == []:
            print("恭喜，所有通道均处于重叠区域！")

        else:
            length_array = len (my_array1)
            print("以下通道已跳模或存在风险：")
            for i in range(0, length_array  , 1):
                print("请检查通道号：%d ,所处重叠区位置为：%.2f ,建议修改的CP的IDAC值为: %d ,修改后的波长误差为：%.3f ，原误差为： %.3f" %(my_array1[i], my_array2[i], my_array3[i], my_array4[i], my_array5[i]))

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()


    def do_getWaveR(self, args):
        'getWaveR --- get wavelength R'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'getWaveR'
        vErrorExpected     = 0.002
        COMPENSATE_STEP    = 1
        vDelayTime1        = 1 #步进时延
        vDelayTime2        = 0.5 #如果5步进之内未达到目标，时延等待温度稳定
        vDelayTime3        = 2 #恢复vDAC延时
        STEP               = 0


        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        sFilePath = self._logDir + sTestStartTime + '.xlsx'
        
        
        self.write(0xA0,0x7F,0x80)
        time.sleep(1)

        # self.write(0xA2,0x90,0x07)
        # time.sleep(1)
        # VTecContor1 = self.read(0xA2,0x90,1)
        # self.Printf("vTECContorByte: {}\n".format(VTecContor1))
        vDACsave = self._rdi_VDAC.Read(3)
        self.Printf('保存当前DAC值为：%s\n'% str(vDACsave))
    
        self.write(0xA0,0x90,0x00)
        time.sleep(1)
        VTecContor2 = self.read(0xA0,0x90,1)
        self.Printf("vTECContorByte: {}\n".format(VTecContor2))

        self.write(0xA0,0xC1,0x00)
        time.sleep(1)
        vPIDControl = self.read(0xA0,0xC1,1)
        self.Printf("vPIDContorByte: {}\n".format(vPIDControl))
        self.LogStart(TITLE)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Printf('关闭TOSATEMP LUT和锁波\n')
        vChannelStart = int(self.ReadLine("The start channel : ",  bHighlight = 'yellow'))
        vChannelEnd   = int(self.ReadLine("The end channel   : ",  bHighlight = 'yellow'))
        vZoomInVal    = int(self.ReadLine("Zoom In Value     : ",  bHighlight = 'yellow'))

        self.PrintfTitle(" Get Wave R ", LOG_LINE_STR_COUNT)

        sDesc = 'Channel  Wave        RealWave    MPD1    MPD2    ZoomIn    R'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        dictWave  = self.APL_GetWaveLUT('Arm(after calibrate)')
        # if self.WAVE_CH_NUM == 96:
        #     aWaveList = dictWave['Wavelength'][1 : 97]
        # else:
        #     aWaveList = dictWave['Wavelength']
        # aWaveList = dictWave['Wavelength']
        dictExcel = \
        {
            'Channel' : [],
            'Wave'    : [],
            'RealWave': [],
            'MPD1'    : [],
            'MPD2'    : [],
            'ZoomIn'  : [],
            'R'       : [],
        }

        

        for vChannel in range(vChannelStart, vChannelEnd + 1, 1):
            self.DUT_SwitchWaveChannel(vChannel)
            self.Printf("%s" % str(vChannel).ljust(9))
            dictExcel['Channel'].append(vChannel)

            # vWave = aWaveList[vChannel - 1]
            # get ideal wavelength
            vFreq = dictWave['Frequency'][vChannel - 1]
            # vIdealWave = dictWave['Wavelength'][vChannel - 1]
            vWave = round(self.LIGHT_SPEED / (vFreq * 1000), 4)
            # self.Printf("%s" % str(vIdealWave).ljust(17))
            self.Printf("%s" % str(vWave).ljust(12))
            dictExcel['Wave'].append(vWave)
            
            # get current wavelength
        
            vCurrentWave = self.FastWaveMenter.GetWavelength()
                            # get wavelength error
            vError = round(vWave - vCurrentWave, 4)
            vCurrentTECVDAC = self._rdi_VDAC.Read(3)
            
            # vCurrentCPIDAC = self.PI11211_IDAC_Read(2)
            while abs(vError) > abs(vErrorExpected):
                # vCurrentCPIDAC = (vCurrentCPIDAC - COMPENSATE_STEP) \
                #                     if (vError < 0) \
                #                     else (vCurrentCPIDAC + COMPENSATE_STEP)

                if (abs(vError) > 8):
                    self._rdi_VDAC.Write(3,vDACsave)
                    time.sleep(vDelayTime3)
                    vCurrentWave = self.FastWaveMenter.GetWavelength()
                    vError = round(vWave - vCurrentWave, 4)

                
                vCurrentTECVDAC = ( vCurrentTECVDAC- COMPENSATE_STEP) \
                    if (vError < 0) \
                    else (vCurrentTECVDAC + COMPENSATE_STEP)
                # self.PI11211_IDAC_Write(2, 0)
                # self.PI11211_IDAC_Write(2, vCurrentCPIDAC)
                self._rdi_VDAC.Write(3,vCurrentTECVDAC)
                time.sleep(vDelayTime1)
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                
                STEP = STEP + 1
                
                            # get wavelength error
                vError = round(vWave - vCurrentWave, 4)
                #if(STEP > 5):
                    #time.sleep(vDelayTime2)
                    #vCurrentWave = self.FastWaveMenter.GetWavelength()
                    #vError = round(vWave - vCurrentWave, 4)

                # vCurrentCPIDAC = self.PI11211_IDAC_Read(2)
                # self.Printf("%s" % str(vCurrentTECVDAC).ljust(12))

                # self.Printf("%s\n" % str(vCurrentWave).ljust(12))

            

            dictExcel['RealWave'].append(vCurrentWave)
            self.Printf("%s" % str(vCurrentWave).ljust(12))

            vMPD1 = self.DUT_MPD_Read(1)
            self.Printf("%s" % str(vMPD1).ljust(8))
            dictExcel['MPD1'].append(vMPD1)

            vMPD2 = self.DUT_MPD_Read(2)
            self.Printf("%s" % str(vMPD2).ljust(8))
            dictExcel['MPD2'].append(vMPD2)

            self.Printf("%s" % str(vZoomInVal).ljust(10))
            dictExcel['ZoomIn'].append(vZoomInVal)

            vR = int(vMPD1/vMPD2*vZoomInVal)
            self.Printf("%s" % str(vR).ljust(8))
            dictExcel['R'].append(vR)

            self.Printf("            ---%s\n" %STEP)
            STEP = 0

            
            

            

        self._rdi_VDAC.Write(3,vCurrentTECVDAC)

        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocDirPath + 'getWaveR.xlsx')

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()
        # self.write(0xA2,0x90,0x07)

# def do_monitor2(self, args):
#         'monitor --- monitor DUT wavelength and DDMI'
        
#         LOG_LINE_STR_COUNT = 80
#         TITLE              = 'monitor'
#         vZoomInVal         =  1000
#         vDelayTime         =  2

#         # syntax check
#         try:
#             if len(args) == 0:
#                 pass
#         except:
#             self.Printf('(Invalid Input Arguments)\n')
        
#         # init for log related
#         self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
#                                             self._fwId,
#                                             self.GetVendorPN(),
#                                             self.GetVendorSN(),
#                                             TITLE)
        
#         # get test start time
#         sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())
        
#         sFilePath = self._logDir + sTestStartTime + '.xlsx'

#         self.LogStart(TITLE)

#         # get related params
#         sDesc = 'Get Related Configuration Parameter'
#         self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
#         vChannelStart  = int(self.ReadLine  ("Please input the start channel  : ", bHighlight = 'yellow'))
#         vChannelvEnd    = int(self.ReadLine  ("Please input the vEnd channel    : ", bHighlight = 'yellow'))
#         vErrorExpected = float(self.ReadLine("Please input the error expected : ", bHighlight = 'yellow'))

#         sDesc = 'Config Related Instrument'
#         self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
#         self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

#         # create document
#         sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
#         if not os.path.exists(sDocDirPath):
#             os.makedirs(sDocDirPath)
#         slogPath = sDocDirPath + 'monitor.txt'
#         fileLog  = open(slogPath, 'w')

#         dictWave = self.APL_GetWaveLUT()

#         dictNoteExcel = \
#         {   
#             'LockTime'          : [],  
#             'Status'            : [],
#             'CaseTEMP'          : [],
#             'WaveChannel'       : [],
#             'Frequency(THz)'    : [],
#             'TXPWR'             : [],
#             'IdealWave(nm)'     : [],
#             'CurrentWave(nm)'   : [],
#             'Error'             : [],
#             'Result(Pass/Fail)' : [],
#             'R'                 : [],  
#         }

#         bFirst = True
#         while True:
#             dictExcel = {}

#             # get DUT DDM
#             dictDDM = self.DUT_GetDDM()

#             # for sKey in dictDDM.keys():
#             #     vValue = round(dictDDM[sKey], 2)
#             #     dictExcel[sKey] = vValue
#             #     self.Printf("%s : " % (sKey.ljust(8)), bHighlight = 'yellow')
#             #     if sKey == 'CaseTEMP' or sKey == 'LDTEMP':
#             #         self.Printf("%s C\n" % str(vValue))
#             #     elif sKey == 'TXPWR' or sKey == 'RXPWR':
#             #         self.Printf("%s dBm\n" % str(vValue))
#             #     elif sKey == 'VCC':
#             #         self.Printf("%s V\n" % str(vValue))
#             #     elif sKey == 'TXBIAS' or sKey == 'ITEC':
#             #         self.Printf("%s mA\n" % str(vValue))


#             dictWaveExcel = \
#             {
#                 'LockTime'          : [],  
#                 'Status'            : [],
#                 'WaveChannel'       : [],
#                 'Frequency(THz)'    : [],
#                 'TXPWR'             : [],
#                 'CaseTEMP'          : [],
#                 'LDTEMP'            : [],
#                 'TEC_VDAC'          : [],
#                 'IdealWave(nm)'     : [],
#                 'CurrentWave(nm)'   : [],
#                 'Error'             : [],
#                 'Result(Pass/Fail)' : [],
#                 'R'                 : [],
#             }

#             sSubTitle = 'LockTime    Status    WaveChannel    Frequency(THz)    TXPWR    CaseTEMP  LDTEMP  TEC_VDAC  IdealWave(nm)    CurrentWave(nm)    Error    R       Result(Pass/Fail)'
#             self.Printf("%s\n" % sSubTitle, bHighlight = 'cyan')

#             for vWaveChannel in range(vChannelStart, vChannelvEnd+1 , 1):
#                 time.sleep(vDelayTime)
#                 # self.DUT_SwitchWaveChannel(vWaveChannel)#取消切换通道
                 
#                 vTime = 0 
#                 self.SwitchPage(0xC0)
#                 # CaseTempADC= self.Read(0x80,1) #读取壳温ADC
#                 # vDelayTime(0.2) 
#                 vLockStatus = self.Read(0xD8,1)
#                 while  (vLockStatus == 2):
#                     vLockStatus = self.Read(0xD8,1)
#                     time.sleep(1)
#                     vTime = vTime + 1
                
#                 dictWaveExcel['LockTime'].append(vTime)
#                 self.Printf("%s" % str(vTime).ljust(12))
                
#                 if   vLockStatus  == 1 :
#                     sLockStatus = "Lock"
#                     dictWaveExcel['Status'].append(sLockStatus)
#                     self.Printf("%s" % sLockStatus.ljust(10))
#                 else:
#                     sLockStatus = "UnLock"
#                     dictWaveExcel['Status'].append(sLockStatus)
#                     self.Printf("%s" % sLockStatus.ljust(10),bHighlight = 'red')


#                 dictWaveExcel['WaveChannel'].append(vWaveChannel)
#                 self.Printf("%s" % str(vWaveChannel).ljust(15))
                 
#                 # get frequency
#                 if self.WAVE_CH_NUM == 100:
#                     vFreq = dictWave['Frequency'][vWaveChannel - 1]
#                 else:
#                     vFreq = dictWave['Frequency'][vWaveChannel - 1]
#                 dictWaveExcel['Frequency(THz)'].append(vFreq)
#                 self.Printf("%s" % str(vFreq).ljust(18))

#                 # get TXPWR
#                 vTXPWR = round(self.FastWaveMenter.GetPower(), 2)
#                 dictWaveExcel['TXPWR'].append(vTXPWR)
#                 self.Printf("%s" % str(vTXPWR).ljust(9))

#                 # get CaseTEMP
#                 vCaseTEMP = round(self.DUT_GetDDM()['CaseTEMP'], 2)
#                 dictWaveExcel['CaseTEMP'].append(vCaseTEMP)
#                 self.Printf("%s" % str(vCaseTEMP).ljust(10))

#                 # get LDTEMP
#                 vLDTEMP = round(self.DUT_GetDDM()['LDTEMP'], 2)
#                 dictWaveExcel['LDTEMP'].append(vLDTEMP)
#                 self.Printf("%s" % str(vLDTEMP).ljust(8))

#                 # get TEC_VDAC
#                 vVDAC = self.DUT_TEC_VDAC_Read()
#                 dictWaveExcel['TEC_VDAC'].append(vVDAC)
#                 self.Printf("%s" % str(vVDAC).ljust(10))

#                 # get ideal wavelength
#                 if self.WAVE_CH_NUM == 100:
#                     vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]
#                 else:
#                     vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]

#                 vIdealWave = round(self.LIGHT_SPEED / (vFreq * 1000), 4)
#                 dictWaveExcel['IdealWave(nm)'].append(vIdealWave)
#                 self.Printf("%s" % str(vIdealWave).ljust(17))
               

#                 # get current wavelength
#                 vCurrentWave = self.FastWaveMenter.GetWavelength()
#                 dictWaveExcel['CurrentWave(nm)'].append(vCurrentWave)
#                 self.Printf("%s" % str(vCurrentWave).ljust(19))

#                 # get wavelength error
#                 vError = round(vIdealWave - vCurrentWave, 3)
#                 dictWaveExcel['Error'].append(vError)
#                 self.Printf("%s" % str(vError).ljust(9))

#                 vMPD1 = self.DUT_MPD_Read(1)
#                 vMPD2 = self.DUT_MPD_Read(2)
#                 vR = int(vMPD1/vMPD2*vZoomInVal)
#                 self.Printf("%s" % str(vR).ljust(8))
#                 dictWaveExcel['R'].append(vR)


#                 if abs(vError) >= abs(vErrorExpected):
#                     self.Printf("Fail", bHighlight = 'red')
                  
#                     dictWaveExcel['Result(Pass/Fail)'].append('Fail')
#                     dictNoteExcel['R'].append(vR)
#                     dictNoteExcel['LockTime'].append(vTime)
#                     dictNoteExcel['Status'].append(sLockStatus)
#                     dictNoteExcel['CaseTEMP'].append(vCaseTEMP)
#                     dictNoteExcel['WaveChannel'].append(vWaveChannel)
#                     dictNoteExcel['Frequency(THz)'].append(vFreq)
#                     dictNoteExcel['TXPWR'].append(vTXPWR)
#                     dictNoteExcel['IdealWave(nm)'].append(vIdealWave)
#                     dictNoteExcel['CurrentWave(nm)'].append(vCurrentWave)
#                     dictNoteExcel['Error'].append(vError)
#                     dictNoteExcel['Result(Pass/Fail)'].append('Fail')
#                 else:
#                     self.Printf("Pass", bHighlight = 'green')
#                     dictWaveExcel['Result(Pass/Fail)'].append('Pass')
#                 self.Printf("\n")
                


#                 # over program when press ESC
#                 if self._vt.ReadKey() == '\x1B':    #ESC
#                     break

#             # over program when press ESC
#             if self._vt.ReadKey() == '\x1B':    #ESC
#                 break

#             # create document
#             # vCaseTEMP = dictExcel['CaseTEMP']

#             sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'+ str(vCaseTEMP) + ' C/'
#             if not os.path.exists(sDocDirPath):
#                 os.makedirs(sDocDirPath)

#             vDataFrame = pd.DataFrame(dictWaveExcel)
#             vDataFrame.to_excel(sDocDirPath + 'checkWave.xlsx')

#             vDataFrame = pd.DataFrame(dictNoteExcel)
#             vDataFrame.to_excel(self._logDir + 'document/' + sTestStartTime + '/' + 'checkWave(Error Channel).xlsx')

#         self.LogEnd()
#         fileLog.close()       

