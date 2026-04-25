"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2024       GenRay Inc.       All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   Tunable Coupling Board(FW ID : 110-F051-00) related.
 * HISTORY:
 *   2024.11.25       Zhicheng.Zhou           Create
 ******************************************************************************
"""

from common.converter import *
from common.utility import *
from dut.sfp import PROJECT_CMD as _RDI_CMD
import numpy as np
import os
from instrument import i2cm
import time
import pandas as pd
from project.UDF.common import Common as _Common
import matplotlib.pyplot as plt
from instrument.fastWaveMeter import *
from instrument.sourcemeter import *
import numpy as np
import openpyxl
from scipy.signal import argrelextrema
from scipy.signal import find_peaks, savgol_filter
from scipy.interpolate import splrep, splev
import statistics

class Instrument(_Common):
    def Instrument_FastWaveMeter_Init(self, sDeviceKey : str, vLogLineStrCount : int = 60):
        'N/A'
        """
        PARAMETERS:
            sDeviceKey(str)       : Fast wavelength meter key;
            vLogLineStrCount(int) : one line string count in RDI run window use for align log info;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDesc = 'Init Fast Wavelength Meter '.ljust(vLogLineStrCount - 6, '.')
        self.Printf("%s" % sDesc)

        self.FastWaveMenter = FastWaveMenter(sDeviceKey)

        self.FastWaveMenter.Reset()

        self.Printf(" Done.\n")

    def Instrument_FastWaveMeter_GetWave(self):
        'get wavelength'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        return self.FastWaveMenter.GetWavelength()

    def Instrument_SourceMeterMPD1_Init(self, sDeviceKey : str, vLogLineStrCount : int = 100):
        'source Meter Init'
        """
        PARAMETERS:
            sDeviceKey(str)       : device key;
            vLogLineStrCount(int) : one line string count in RDI run window use for align log info;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDesc = 'Init Source Meter MPD1 '.ljust(vLogLineStrCount - 6, '.')
        self.Printf("%s" % sDesc)

        self.SourceMeterMPD1 = SourceMeter(sDeviceKey)

        self.Printf(" Done.\n")

    def Instrument_SourceMeterMPD2_Init(self, sDeviceKey : str, vLogLineStrCount : int = 100):
        'source Meter Init'
        """
        PARAMETERS:
            sDeviceKey(str)       : device key;
            vLogLineStrCount(int) : one line string count in RDI run window use for align log info;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDesc = 'Init Source Meter '.ljust(vLogLineStrCount - 6, '.')
        self.Printf("%s" % sDesc)

        self.SourceMeterMPD2 = SourceMeter(sDeviceKey)

        self.Printf(" Done.\n")

class PSO():
    dictPSO =   \
    {
        'FunGet'             : 'NA',    # function for get value
        'FunSet'             : 'NA',    # function for set value
        'ParticleNum'        : 'NA',
        'LowBound'           : [],      # particle low bound
        'UpBound'            : [],      # particle up bound
        'Position'           : [],      # position for each dimension
        'MaxIter'            : [],      # maximum number of iterations
        'Dimensionality'     : 'NA',    # Number of dimensions/variables
        'w'                  : [],      # oumega for each position
        'c1'                 : 'NA',
        'c2'                 : 'NA',
        'Velocity'           : [],
        'VelocityMax'        : [],      # max velocity for each dimension
        'ParticleBestPos'    : [],      # best position in Particle optimization process
        'GlobalBestPos'      : 'NA',    # best position in global optimization process
        'ParticleBestResult' : [],
        'GlobalBestResult'   : 'NA',
    }

    def _PSO_Init(self, funGet, funSet, vParticleNum : int,
                  aLowBoundList : list, aUpBoundList : list,
                  vMaxIter : int, vDimen : int, aForcePosList : list, bForcePostion : bool):

        self.dictPSO['FunGet']         = funGet
        self.dictPSO['FunSet']         = funSet
        self.dictPSO['ParticleNum']    = vParticleNum
        self.dictPSO['LowBound']       = aLowBoundList
        self.dictPSO['UpBound']        = aUpBoundList
        self.dictPSO['MaxIter']        = vMaxIter
        self.dictPSO['Dimensionality'] = vDimen
        self.dictPSO['w']              = np.arange(0, 1, float(1/vParticleNum))*(0.4-0.9)+0.9
        self.dictPSO['c1']             = 2
        self.dictPSO['c2']             = 2

        for vLoop in range(0, vParticleNum, 1):
            self.dictPSO['ParticleBestPos'].append('NA')
            self.dictPSO['ParticleBestResult'].append('NA')

        # get Dimensionality velocity max value
        for vLoop in range(0, vDimen, 1):
            vVelocityMax = (self.dictPSO['UpBound'][vLoop] - self.dictPSO['LowBound'][vLoop]) / 4
            self.dictPSO['VelocityMax'].append(vVelocityMax)

        # init particle position and velocity
        self.dictPSO['Position'] = np.random.rand(vParticleNum, vDimen)
        self.dictPSO['Velocity'] = np.random.rand(vParticleNum, vDimen)
        for vLoop in range(0, vParticleNum, 1):
            for vSubLoop in range(0, vDimen, 1):
                self.dictPSO['Position'][vLoop][vSubLoop] = self.dictPSO['Position'][vLoop][vSubLoop] * \
                                                            (self.dictPSO['UpBound'][vSubLoop] - \
                                                            self.dictPSO['LowBound'][vSubLoop]) +          \
                                                            self.dictPSO['LowBound'][vSubLoop]
                self.dictPSO['Velocity'][vLoop][vSubLoop] = ((self.dictPSO['Velocity'][vLoop][vSubLoop] - \
                                                              0.5) / 0.5) * \
                                                              self.dictPSO['VelocityMax'][vSubLoop]
        # force set one particle value
        if bForcePostion:
            for vLoop in range(0, vDimen, 1):
                self.dictPSO['Position'][0][vLoop] = aForcePosList[vLoop]

    def _PSO_UpdateVelocity(self):
        'update Particle velocity'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        # v = v * w + c1 * r1 * (particle Best position - postion) + c2* r2 * (golbal Best position - position)
        vR1 = np.random.rand()
        vR2 = np.random.rand()

        for vLoop in range(0, len(self.dictPSO['Velocity']), 1):
            for vSubLoop in range(0, self.dictPSO['Dimensionality'], 1):
                vInertiaPart   = self.dictPSO['Velocity'][vLoop][vSubLoop] * self.dictPSO['w'][vLoop]
                vCognitivePart = self.dictPSO['c1'] * vR1 * \
                                 (float(self.dictPSO['ParticleBestPos'][vLoop][vSubLoop]) -
                                  float(self.dictPSO['Position'][vLoop][vSubLoop]))
                vSocialPart    = self.dictPSO['c2'] * vR2 * \
                                 (float(self.dictPSO['GlobalBestPos'][vSubLoop]) -
                                  float(self.dictPSO['Position'][vLoop][vSubLoop]))
                vNewVelocity    = vInertiaPart + vCognitivePart + vSocialPart

                if abs(vNewVelocity) > abs(self.dictPSO['VelocityMax'][vSubLoop]):
                    vNewVelocity = abs(self.dictPSO['VelocityMax'][vSubLoop]) if vNewVelocity > 0 \
                                   else (0 - abs(self.dictPSO['VelocityMax'][vSubLoop]))

                # update particle new position
                self.dictPSO['Velocity'][vLoop][vSubLoop] = vNewVelocity

    def _PSO_UpdatePosition(self):
        'update Particle position'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        for vLoop in range(0, self.dictPSO['ParticleNum'], 1):
            for vSubLoop in range(0, self.dictPSO['Dimensionality'], 1):
                if (self.dictPSO['Position'][vLoop][vSubLoop] + self.dictPSO['Velocity'][vLoop][vSubLoop]) < \
                    self.dictPSO['LowBound'][vSubLoop]:
                    self.dictPSO['Position'][vLoop][vSubLoop] = self.dictPSO['LowBound'][vSubLoop]
                elif (self.dictPSO['Position'][vLoop][vSubLoop] + self.dictPSO['Velocity'][vLoop][vSubLoop]) > \
                      self.dictPSO['UpBound'][vSubLoop]:
                    self.dictPSO['Position'][vLoop][vSubLoop] = self.dictPSO['UpBound'][vSubLoop]
                else:
                    self.dictPSO['Position'][vLoop][vSubLoop] = self.dictPSO['Position'][vLoop][vSubLoop] + \
                                                                self.dictPSO['Velocity'][vLoop][vSubLoop]

    def _PSO_Optimization(self, vTarget : float, vErrorExcepted : float):
        'PSO optimization'
        """
        PARAMETERS:
            vTarget(float) : target value;
            vErrorExcepted : error excepted;
        RETURNS:
           True = Optimization success, False = Optimization fail;
        NOTES:
            N/A
        """

        dictExcel = \
        {
        }

        sTitle = 'Particle  Iteration  '
        for vDiem in range(1, self.dictPSO['Dimensionality'] + 1, 1):
            sTitle += 'D%d_Positon    ' % vDiem

        sTitle += 'Result'

        bDone = False
        for vCount in range(1, self.dictPSO['MaxIter'] + 1, 1):
            self.Printf("%s\n" % sTitle, 'yellow')
            for vLoop in range(0, self.dictPSO['ParticleNum'], 1):
                self.Printf("%s" % str(vLoop).ljust(10))
                self.Printf("%s" % str(vCount).ljust(11))

                if ('Particle_' + str(vLoop)) not in dictExcel.keys():
                    dictExcel['Particle_' + str(vLoop)] = {}

                if 'IterCount' not in dictExcel['Particle_' + str(vLoop)].keys():
                    dictExcel['Particle_' + str(vLoop)]['IterCount'] = []

                dictExcel['Particle_' + str(vLoop)]['IterCount'].append(vCount)

                # set particle position
                self.dictPSO['FunSet'](self.dictPSO['Position'][vLoop])

                vDiem = 1
                for vPosition in self.dictPSO['Position'][vLoop]:
                    sPosition = '%.08f' % vPosition
                    self.Printf("%s" % sPosition.ljust(14))

                    if ('Dimensionality_' + str(vDiem)) not in dictExcel['Particle_' + str(vLoop)].keys():
                      dictExcel['Particle_' + str(vLoop)]['Dimensionality_' + str(vDiem)] = []

                    dictExcel['Particle_' + str(vLoop)]['Dimensionality_' + str(vDiem)].append(vPosition)
                    vDiem += 1

                # calculate result
                vVal = self.dictPSO['FunGet']()

                self.Printf("%.4f\n" % vVal)
                if 'Result' not in dictExcel['Particle_' + str(vLoop)].keys():
                    dictExcel['Particle_' + str(vLoop)]['Result'] = []
                dictExcel['Particle_' + str(vLoop)]['Result'].append(vVal)

                if vCount == 1:
                    self.dictPSO['ParticleBestPos'][vLoop]    = self.dictPSO['Position'][vLoop]
                    self.dictPSO['ParticleBestResult'][vLoop] = vVal
                else:
                    if abs(vVal - vTarget) < abs(self.dictPSO['ParticleBestResult'][vLoop] - vTarget):
                        self.dictPSO['ParticleBestPos'][vLoop]    = self.dictPSO['Position'][vLoop]
                        self.dictPSO['ParticleBestResult'][vLoop] = vVal

                # get golbal best postion
                if vCount == 1 and vLoop == 0:
                    self.dictPSO['GlobalBestPos']    = self.dictPSO['Position'][0]
                    self.dictPSO['GlobalBestResult'] = self.dictPSO['ParticleBestResult'][0]
                else:
                    if abs(vVal - vTarget) < abs(self.dictPSO['GlobalBestResult'] - vTarget):
                        self.dictPSO['GlobalBestPos']    = self.dictPSO['Position'][vLoop]
                        self.dictPSO['GlobalBestResult'] = vVal

                if abs(vVal - vTarget) < vErrorExcepted:
                    bDone = True
                    break

            if not bDone:
                self._PSO_UpdateVelocity()
                self._PSO_UpdatePosition()
            else:
                break

        # set position to global best position
        self.dictPSO['FunSet'](self.dictPSO['GlobalBestPos'])

        return dictExcel

class PI11211(_RDI_CMD):
    PI11211_IDAC_CH_NUM     = 8
    PI11211_ADC_CH_NUM      = 22
    PI11211_IDAC_Resoultion = 16
    PI11211_IDAC_IREF       = 75      # unit is mA
    PI11211_ADC_Resoultion  = 12
    PI11211_ADC_IDAC_VREF   = 5000.0  # unit is mV
    PI11211_ADC_IDAC_IREF   = 100.0   # unit is mA
    PI11211_ADC_VREF        = 2500.0  # unit is mV
    PI11211_IDAC_OUT_LIMIT  = 0x338B  # ~15.1 mA

    dictPI11211IDAC = \
    {
        # name          channel Page    RegAddr
        'IDAC0(AP4)' : [0,      0x04,   0x40],
        'IDAC1(AP2)' : [1,      0x04,   0x41],
        'IDAC2(AP6)' : [2,      0x04,   0x42],
        'IDAC3(AP5)' : [3,      0x04,   0x43],
        'IDAC4(CP)'  : [4,      0x04,   0x44],
        'IDAC5(AP1)' : [5,      0x04,   0x45],
        'IDAC6(AP7)' : [6,      0x04,   0x46],
        'IDAC7(AP8)' : [7,      0x04,   0x47],
    }

    dictPI11211ADC = \
    {
        # name                 channel Page      RegAddr
        'ADC0(IDAC0_V/AP4)'     : [0,     0x00,     0x18],
        'ADC1(IDAC1_V/AP2)'     : [1,     0x00,     0x19],
        'ADC2(IDAC2_V/AP6)'     : [2,     0x00,     0x1A],
        'ADC3(IDAC3_V/AP5)'     : [3,     0x00,     0x1B],
        'ADC4(IDAC4_V/CP)'      : [4,     0x00,     0x1C],
        'ADC5(IDAC5_V/AP1)'     : [5,     0x00,     0x1D],
        'ADC6(IDAC6_V/AP7)'     : [6,     0x00,     0x1E],
        'ADC7(IDAC7_V/AP8)'     : [7,     0x00,     0x1F],
        'ADC8(IDAC0_I/AP4)'     : [8,     0x00,     0x20],
        'ADC9(IDAC1_I/AP2)'     : [9,     0x00,     0x21],
        'ADC10(IDAC2_I/AP6)'    : [10,    0x00,     0x22],
        'ADC11(IDAC3_I/AP5)'    : [11,    0x00,     0x23],
        'ADC12(IDAC4_I/CP)'     : [12,    0x00,     0x24],
        'ADC13(IDAC5_I/AP1)'    : [13,    0x00,     0x25],
        'ADC14(IDAC6_I/AP7)'    : [14,    0x00,     0x26],
        'ADC15(IDAC7_I/AP8)'    : [15,    0x00,     0x27],
        'ADC16(MPIO1)'          : [16,    0x00,     0x28],
        'ADC17(MPIO2)'          : [17,    0x00,     0x29],
        'ADC18(ExtADC0/MPD3)'   : [18,    0x00,     0x2A],
        'ADC19(ExtADC1/MPD4)'   : [19,    0x00,     0x2B],
        'ADC20(ExtADC2/Etalon)' : [20,    0x00,     0x2C],
        'ADC21(ExtADC3/RSSI)'   : [21,    0x00,     0x2D],
    }

    def PI11211_REG_Read(self, vPage : int, vRegAddr : int, vLen : int):
        'get PI11211 register value'
        """
        PARAMETERS:
            vPage(int)    : register page;
            vRegAddr(int) : register address;
            vLen(int)     : read len;
        RETURNS:
            register value(list/unit).
        NOTES:
            N/A
        """

        aReadList = []

        if True:
            PI11211_REG_READ_UDF_ID = 0
            for vLoop in range(0, vLen, 1):
                bPass,aValList = self._rdi_UDF.UDF(PI11211_REG_READ_UDF_ID,
                                                    [vPage, vRegAddr + vLoop],
                                                    2)

                if bPass:
                    aReadList.append(ListToUint(aValList))
                else:
                    raise Exception("Read PI11211 register(page : 0x%02X, addr : 0x%02X) fail!!!"
                                    % (vPage, vRegAddr))
        else:
            self.SwitchPage(0x02)
            for vLoop in range(0, vLen, 1):
                self.Write(0xAD, [vPage & 0xFF, (vRegAddr + vLoop) & 0xFF, 0x00, 0x00, 0x00, 0x02])

                while self.ReadBit(0xB3, 1, 1) != 0:
                    time.sleep(0.003)
                aReadList.append(ListToUint(self.Read(0xB1, 2)))

        return aReadList

    def PI11211_REG_Write(self, vPage : int, vRegAddr : int, aWriteList : list):
        'get PI11211 register value'
        """
        PARAMETERS:
            vPage(int)      : register page;
            vRegAddr(int)   : register address;
            aWriteList(int) : write list;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if True:
            PI11211_REG_WRITE_UDF_ID = 1

            for vLoop in range(0, len(aWriteList), 1):
                bPass,aValList = self._rdi_UDF.UDF(PI11211_REG_WRITE_UDF_ID,
                                                [vPage, vRegAddr + vLoop] + UintToList(aWriteList[vLoop], 16),
                                                0)
                if not bPass:
                    raise Exception("Write PI11211 register to 0x%04X(page : 0x%02X, addr : 0x%02X) fail!!!"
                                    % (aWriteList[vLoop], vPage, vRegAddr))
        else:
            self.SwitchPage(0x02)
            for vLoop in range(0, len(aWriteList), 1):
                self.Write(0xAD, [vPage & 0xFF, (vRegAddr + vLoop) & 0xFF] +
                                 UintToList(aWriteList[vLoop], 16) +
                                 [0x00, 0x00, 0x03])

                while self.ReadBit(0xB3, 1, 1) != 0:
                    time.sleep(0.003)

    def PI11211_IDAC_Read(self, vChannel : int):
        'read PI11211 channel x IDAC value'
        """
        PARAMETERS:
            vChannel(int) : IDAC channel(0-7);
        RETURNS:
            IDAC buffer data.
        NOTES:
            N/A
        """

        if vChannel < 0 or vChannel >= self.PI11211_ADC_CH_NUM:
                raise Exception("PI11211 IDAC channel range is 0-7!!!")

        return ListToUint(self.PI11211_REG_Read(0x04, 0x40 + vChannel, 1))

    def PI11211_IDAC_Write(self, vChannel : int, vVal : int):
        'write PI11211 channel x IDAC value'
        """
        PARAMETERS:
            vChannel(int) : IDAC channel(0-7);
            vVal(int)     : IDAC set value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if vChannel < 0 or vChannel >= self.PI11211_IDAC_CH_NUM :
                raise Exception("PI11211 IDAC channel range is 0-7!!!")

        # limit value
        if vVal < 0 or vVal > self.PI11211_IDAC_OUT_LIMIT:
            raise Exception("PI11211 IDAC value is too big/small!!!")

        self.PI11211_REG_Write(0x04, 0x40 + vChannel, [vVal])

    def PI11211_IDAC_CurrentToDAC(self, vCurrent : float):
        'convert Current to DAC value'
        """
        PARAMETERS:
            vCurrent(float) : current value(unit is mA);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        return int(round(vCurrent / self.PI11211_IDAC_IREF * 2 ** self.PI11211_IDAC_Resoultion, 0))

    def PI11211_IDAC_DACToCurrent(self, vIDAC : int):
        'convert IDAC to Current value'
        """
        PARAMETERS:
            vIDAC(int) : IDAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        return float(vIDAC / 2 ** self.PI11211_IDAC_Resoultion * self.PI11211_IDAC_IREF)

    def PI11211_ADC_Read(self, vChannel : int):
        'read PI11211 channel x ADC value'
        """
        PARAMETERS:
            vChannel(int) : ADC channel(0-21);
        RETURNS:
            ADC buffer data.
        NOTES:
            N/A
        """

        if vChannel < 0 or vChannel >= self.PI11211_ADC_CH_NUM :
                raise Exception("PI11211 IDAC channel range is 0-21!!!")

        return ListToUint(self.PI11211_REG_Read(0x00, 0x18 + vChannel, 1))

    def PI11211_ADC_ADC2Voltage(self, vADC : int, vResoulation : int, vREF : int):
        'DAC to VCC value'
        """
        PARAMETERS:
            vADC(int)         : ADC value;
            vResoulation(int) : ADC Resoulation(eg : 12-bit);
            vREF(int)         : unit is mV;
        RETURNS:
            VCC value(unit is mV).
        NOTES:
            N/A
        """

        return float(vADC / 2**vResoulation * vREF)

class UX3463S(_RDI_CMD):
    UX3463S_I2C_ADDR  = 0x48
    UX3463S_BIAS_VDAC = 'NA'
    UX3463S_APC_VDAC  = 'NA'

    def UX3463S_REG_Read(self, vRegAddr : int, vLen : int):
        'read UX3463S register value'
        """
        PARAMETERS:
            vRegAddr(int) : register address;
            vLen(int)     : read len;
        RETURNS:
            register value list.
        NOTES:
            N/A
        """


        if vLen == 1:
            return UintToList(self._rdi_I2CM.Read(self.UX3463S_I2C_ADDR, vRegAddr, vLen),
                              vDataWidth = 1)
        else:
            return (self._rdi_I2CM.Read(self.UX3463S_I2C_ADDR, vRegAddr, vLen))

    def UX3463S_REG_Write(self, vRegAddr : int, aWriteList : list):
        'write UX3463S register value'
        """
        PARAMETERS:
            vRegAddr(int)   : register address;
            aWriteList(int) : write list;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        self._rdi_I2CM.Write(self.UX3463S_I2C_ADDR, vRegAddr, aWriteList)

    def UX3463S_BIAS_Get(self):
        'get UX3463S BIAS DAC value'
        """
        PARAMETERS:
            vDAC(int) : BIAS DAC value;
        RETURNS:
            BIAS DAC value.
        NOTES:
            BIAS DAC is 10-bit.
        """

        OFFSET = 0x08

        vDAC = ReadBit(ListToUint(self.UX3463S_REG_Read(OFFSET, 2)), 6, 10)

        return vDAC

    def UX3463S_BIAS_Set(self, vDAC : int):
        'set UX3463S BIAS DAC value'
        """
        PARAMETERS:
            vDAC(int) : BIAS DAC value;
        RETURNS:
            N/A
        NOTES:
            BIAS DAC is 10-bit.
        """

        OFFSET = 0x08

        vDAC &= 0x03FF
        vDAC  = (vDAC << 6) & 0xFFC0

        aWriteList = UintToList(vDAC, 16)

        if self.UX3463S_BIAS_VDAC == 'NA':
            self.UX3463S_BIAS_VDAC = vDAC
        else:
            if self.UX3463S_BIAS_VDAC == vDAC:
                return

        self.UX3463S_REG_Write(OFFSET, aWriteList)
        self.UX3463S_BIAS_VDAC = vDAC
        time.sleep(0.5)

    def UX3463S_MOD_Get(self):
        'get UX3463S MOD DAC value'
        """
        PARAMETERS:
            vDAC(int) : MOD DAC value;
        RETURNS:
            MOD DAC value.
        NOTES:
            MOD DAC is 10-bit.
        """

        OFFSET = 0x06

        vDAC = ReadBit(ListToUint(self.UX3463S_REG_Read(OFFSET, 2)), 6, 10)

        return vDAC

    def UX3463S_MOD_Set(self, vDAC : int):
        'set UX3463S MOD DAC value'
        """
        PARAMETERS:
            vDAC(int) : MOD DAC value;
        RETURNS:
            N/A
        NOTES:
            MOD DAC is 10-bit.
        """

        OFFSET = 0x06

        vDAC &= 0x03FF
        vDAC  = (vDAC << 6) & 0xFFC0

        aWriteList = UintToList(vDAC, 16)
        self.UX3463S_REG_Write(OFFSET, aWriteList)

    def UX3463S_APC_Get(self):
        'get UX3463S APC DAC value'
        """
        PARAMETERS:
            vDAC(int) : APC DAC value;
        RETURNS:
            APC DAC value.
        NOTES:
            APC DAC is 10-bit.
        """

        OFFSET = 0x0B

        vDAC = ReadBit(ListToUint(self.UX3463S_REG_Read(OFFSET, 2)), 6, 10)

        return vDAC

    def UX3463S_APC_Set(self, vDAC : int):
        'set UX3463S APC DAC value'
        """
        PARAMETERS:
            vDAC(int) : APC DAC value;
        RETURNS:
            N/A
        NOTES:
            APC DAC is 10-bit.
        """

        OFFSET = 0x0B

        vDAC &= 0x03FF
        vDAC  = (vDAC << 6) & 0xFFC0

        aWriteList = UintToList(vDAC, 16)

        if self.UX3463S_APC_VDAC == 'NA':
            self.UX3463S_APC_VDAC = vDAC
        else:
            if self.UX3463S_APC_VDAC == vDAC:
                return

        self.UX3463S_REG_Write(OFFSET, aWriteList)
        self.UX3463S_APC_VDAC = vDAC
        time.sleep(0.5)

class SGM41291(_RDI_CMD):
    SGM41291_I2C_ADDR  = 0x60

    SGM41291_ILD_VDAC = 'NA'

    def SGM41291_REG_Read(self, vRegAddr : int, vLen : int):
        'read SGM41291 register value'
        """
        PARAMETERS:
            vRegAddr(int) : register address;
            vLen(int)     : read len;
        RETURNS:
            register value list.
        NOTES:
            N/A
        """

        if vLen == 1:
            return UintToList(self._rdi_I2CM.Read(self.SGM41291_I2C_ADDR, vRegAddr, vLen),
                              vDataWidth = 1)
        else:
            return (self._rdi_I2CM.Read(self.SGM41291_I2C_ADDR, vRegAddr, vLen))

    def SGM41291_REG_Write(self, vRegAddr : int, aWriteList : list):
        'write SGM41291 register value'
        """
        PARAMETERS:
            vRegAddr(int)   : register address;
            aWriteList(int) : write list;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        self._rdi_I2CM.Write(self.SGM41291_I2C_ADDR, vRegAddr, aWriteList)

    def SGM41291_ILD_Get(self):
        'get ILD DAC value'
        """
        PARAMETERS:
            N/A
        RETURNS:
            ILD DAC value.
        NOTES:
            ILD DAC is 8-bit.
        """

        OFFSET = 0x20

        return ListToUint(self.SGM41291_REG_Read(OFFSET, 1))

    def SGM41291_ILD_Set(self, vDAC : int):
        'set ILD DAC value'
        """
        PARAMETERS:
            vDAC(int) : ILD DAC value;
        RETURNS:
            N/A
        NOTES:
            ILD DAC is 8-bit.
        """

        OFFSET = 0x20

        vDAC &= 0xFF

        if self.SGM41291_ILD_VDAC == 'NA':
            self.SGM41291_ILD_VDAC = vDAC
        else:
            if self.SGM41291_ILD_VDAC == vDAC:
                return

        self.SGM41291_REG_Write(OFFSET, [vDAC])
        self.SGM41291_ILD_VDAC = vDAC
        time.sleep(10)

class ARM(PI11211):
    dictArm = \
    {
        'AP4' : 0,
        'AP2' : 1,
        'AP6' : 2,
        'AP5' : 3,
        'CP'  : 4,
        'AP1' : 5,
        'AP7' : 6,
        'AP8' : 7,
    }

    dictArmAdcChannel = \
    {
        'V_AP4' : 0,
        'V_AP2' : 1,
        'V_AP6' : 2,
        'V_AP5' : 3,
        'V_CP'  : 4,
        'V_AP1' : 5,
        'V_AP7' : 6,
        'V_AP8' : 7,
        'I_AP4' : 8,
        'I_AP2' : 9,
        'I_AP6' : 10,
        'I_AP5' : 11,
        'I_CP'  : 12,
        'I_AP1' : 13,
        'I_AP7' : 14,
        'I_AP8' : 15,
    }

    dictPhasePeriod  = {}
    aArmCurrentList  = []
    dictArmPower     = {}

    ARM_CURRENT_MIN = 0.0   # unit is mA
    ARM_CURRENT_MAX = 15.0  # unit is mA

    def ARM_APx_Set(self, aAPxCurrentList : list):
        'update wavelength base on change APx current'
        """
        PARAMETERS:
            aAPxCurrentList(list) : APx current list(AP1, AP2, AP4, AP5, AP6, AP7, AP8);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        aAPxChannelList = [5, 1, 0, 3, 2, 6, 7]

        if len(aAPxCurrentList) != self.PI11211_IDAC_CH_NUM - 1:
            raise Exception("APx count error!!!")

        for vLoop in range(0, len(aAPxCurrentList), 1):
            vChannel = aAPxChannelList[vLoop]
            vCurrent = aAPxCurrentList[vLoop]
            vDAC     = self.PI11211_IDAC_CurrentToDAC(vCurrent)
            self.PI11211_IDAC_Write(vChannel, vDAC)

    def ARM_CalCurrentBaseOnPower(self, sArm : str, vTargetPower : float):
        'Interpolation method to obtain current value base on Power'
        """
        PARAMETERS:
            sArm(str)        : arm name;
            aPowerList(list) : power list;
        RETURNS:
            current value.
        NOTES:
            N/A
        """

        if self.aArmCurrentList == [] and self.dictArmPower == {}:
            sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                               self._fwId,
                                               self.GetVendorPN(),
                                               self.GetVendorSN(),
                                               'document')

            sDocFilePath = sDocDirPath + 'I-V-P.xlsx'
            vDataFrame           = pd.read_excel(sDocFilePath, sheet_name = 'IP')
            dictExcel            = vDataFrame.to_dict()
            self.aArmCurrentList = list(dictExcel['Current(mA)'].values())
            for sKey in self.dictArm.keys():
                self.dictArmPower[sKey] = list(dictExcel[sKey + '_Power(uW)'].values())

        vIndex = 0
        for vPower in self.dictArmPower[sArm]:
            if vPower < vTargetPower:
                vIndex += 1
            else:
                break

        if vIndex == 0:
            return self.aArmCurrentList[0]
        if vIndex >= len(self.dictArmPower[sArm]) - 1:
            return self.aArmCurrentList[-1]

        aNewCurrentList = self.aArmCurrentList[(vIndex - 1) : (vIndex + 1)]
        aNewPowerList   = self.dictArmPower[sArm][(vIndex - 1) : (vIndex + 1)]

        aResultList = np.polyfit(aNewPowerList, aNewCurrentList, 1)

        vCurrent = vTargetPower * aResultList[0] + aResultList[1]

        return vCurrent

    def ARM_CalPowerBaseOnCurrent(self, sArm : str, vTargetCurrent : float):
        'Interpolation method to obtain Power value base on current'
        """
        PARAMETERS:
            sArm(str)             : arm name;
            vTargetCurrent(float) : target current;
        RETURNS:
            current value.
        NOTES:
            N/A
        """

        if self.aArmCurrentList == [] and self.dictArmPower == {}:
            sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                               self._fwId,
                                               self.GetVendorPN(),
                                               self.GetVendorSN(),
                                               'document')

            sDocFilePath = sDocDirPath + 'I-V-P.xlsx'
            vDataFrame           = pd.read_excel(sDocFilePath, sheet_name = 'IP')
            dictExcel            = vDataFrame.to_dict()
            self.aArmCurrentList = list(dictExcel['Current(mA)'].values())
            for sKey in self.dictArm.keys():
                self.dictArmPower[sKey] = list(dictExcel[sKey + '_Power(uW)'].values())

        vIndex = 0
        for vCurrent in self.aArmCurrentList:
            if vCurrent < vTargetCurrent:
                vIndex += 1
            else:
                break

        if vIndex == 0:
            return self.dictArmPower[sArm][0]
        if vIndex >= len(self.dictArmPower[sArm]) - 1:
            return self.dictArmPower[sArm][-1]

        aNewCurrentList = self.aArmCurrentList[(vIndex - 1) : (vIndex + 1)]
        aNewPowerList   = self.dictArmPower[sArm][(vIndex - 1) : (vIndex + 1)]

        aResultList = np.polyfit(aNewCurrentList, aNewPowerList, 1)

        vPower = vTargetCurrent * aResultList[0] + aResultList[1]

        return vPower

    def ARM_GetCurrent(self, sArm : str):
        'get arm current vlaue(unit is mA)'
        """
        PARAMETERS:
            sArm(str) : APx/CP arm name;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if sArm not in self.dictArm.keys():
            raise Exception("Arm name error!!!")

        vDAC     = self.PI11211_IDAC_Read(self.dictArm[sArm])
        vCurrent = self.PI11211_IDAC_DACToCurrent(vDAC)

        return vCurrent

    def ARM_GetVoltage(self, sArm : str):
        'get arm voltage vlaue(unit is mV)'
        """
        PARAMETERS:
            sArm(str) : APx/CP arm name;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if sArm not in self.dictArm.keys():
            raise Exception("Arm name error!!!")

        vADC     = ReadBit(self.PI11211_ADC_Read(self.dictArm[sArm]), 4, 12)
        vVoltage = self.PI11211_ADC_ADC2Voltage(vADC,
                                                self.PI11211_ADC_Resoultion,
                                                self.PI11211_ADC_IDAC_VREF)
        return vVoltage

    def ARM_GetPower(self, sArm : str):
        'get arm power vlaue(unit is uW), this power is no heat effect'
        """
        PARAMETERS:
            sArm(str) : APx/CP arm name;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        vCurrent = self.ARM_GetCurrent(sArm)
        vPower   = self.ARM_CalPowerBaseOnCurrent(sArm, vCurrent)
        return vPower

    def ARM_SetCurrent(self, sArm : str, vCurrent : float):
        'set arm current vlaue(unit is mA)'
        """
        PARAMETERS:
            sArm(str)       : APx/CP arm name;
            vCurrent(float) : Arm current(unit is mA);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if sArm not in self.dictArm.keys():
            raise Exception("Arm name error!!!")

        if vCurrent > self.ARM_CURRENT_MAX:
            raise Exception("Arm current is too big!!!")

        vDAC = self.PI11211_IDAC_CurrentToDAC(vCurrent)
        self.PI11211_IDAC_Write(self.dictArm[sArm], vDAC)

    def ARM_SetPower(self, sArm : str, vPower : float):
        'set arm current vlaue(unit is uW)'
        """
        PARAMETERS:
            sArm(str)     : APx/CP arm name;
            vPower(float) : Arm Power(unit is uW);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        if sArm not in self.dictArm.keys():
            raise Exception("Arm name error!!!")

        vCurrent = self.ARM_CalCurrentBaseOnPower(sArm, vPower)
        self.ARM_SetCurrent(sArm, vCurrent)

    def ARM_GetPhasePeriod(self, sArm : str):
        'get arm Phase period'
        """
        PARAMETERS:
            sArm(str) : arm name;
        RETURNS:
            Number of folds.
        NOTES:
            N/A
        """

        if self.dictPhasePeriod == {}:
            sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                               self._fwId,
                                               self.GetVendorPN(),
                                               self.GetVendorSN(),
                                               'document')
            sDocFilePath = sDocDirPath + 'PhasePeriod.xlsx'
            vDataFrame      = pd.read_excel(sDocFilePath)
            dictPhasePeriod = vDataFrame.to_dict(orient='list')
            for sArm in self.dictArm.keys():
                self.dictPhasePeriod[sArm] = dictPhasePeriod[sArm + '(mW)'][0] * 1000.0 # mW -> uW
        else:
            pass

        return self.dictPhasePeriod[sArm]

    def ARM_FlodPhasePeriod(self, sArm : str, vPower : float, bForceRefersh : bool = False):
        'flod Phase period'
        """
        PARAMETERS:
            sArm(str)     : arm name;
            vPower(float) : power value(uW);
        RETURNS:
            Number of folds.
        NOTES:
            N/A
        """

        POWER_MIN    = 4000   # unit is uW

        vPhasePeriod = self.ARM_GetPhasePeriod(sArm)

        bUpdate  = False
        vFoldCnt = 0
        while True:
            if vPower < POWER_MIN:
                bUpdate   = True
                vFoldCnt += 1
                vPower   += vPhasePeriod
            elif vPower > (POWER_MIN + vPhasePeriod):
                vFoldCnt -= 1
                bUpdate   = True
                vPower   -= vPhasePeriod
            else:
                break

        if bUpdate or bForceRefersh:
            vCurrent = self.ARM_CalCurrentBaseOnPower(sArm, vPower)
            self.ARM_SetCurrent(sArm, vCurrent)

        return vFoldCnt

class DUT(UX3463S, SGM41291, ARM):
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

    GAIN_SMALL_CURRENT = 40   # unit is mA
    SOA_SMALL_CURRENT  = 40   # unit is mA
    GAIN_BIG_CURRENT   = 80   # unit is mA
    SOA_BIG_CURRENT    = 80   # unit is mA

    WAVE_CH_NUM = 96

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

        HEAT_VDAC_CH = 1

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

        HEAT_VDAC_CH = 0

        self._rdi_VDAC.Write(HEAT_VDAC_CH, vDAC)

    def DUT_GAIN_Set(self, vCurrent : float = 40):
        'set Gain current'
        """
        PARAMETERS:
            vCurrent(float) : current value(unit is mA);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        DAC_LSB = 0.15     # 1 LSB = 0.15 mA

        vDAC = int(round(vCurrent / DAC_LSB))
        self.UX3463S_APC_Set(vDAC)
        self.UX3463S_BIAS_Set(vDAC)

    def DUT_MOD_Set(self, vCurrent : float = 40):
        'set MOD current'
        """
        PARAMETERS:
            vCurrent(float) : current value(unit is mA);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        DAC_LSB = 0.132     # 1 LSB = 0.132 mA

        vDAC = int(round(vCurrent / DAC_LSB))
        self.UX3463S_MOD_Set(vDAC)

    def DUT_SOA_Set(self, vCurrent : float = 40):
        'set SOA current'
        """
        PARAMETERS:
            vCurrent(float) : current value(unit is mA);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        DAC_LSB = 0.5     # 1 LSB = 0.5 mA

        # get SOA Gain value
        vGain   = 1 if ReadBit(ListToUint(self.SGM41291_REG_Read(0x05, 1)), 3, 1) == 0 else 0.5

        vOffset = ReadBit(ListToUint(self.SGM41291_REG_Read(0x05, 1)), 0, 3) * 16

        vNewCurrent = vCurrent - vOffset * vGain
        if vCurrent == 0:
            self.SGM41291_REG_Write(0x05, [0x00])
            self.SGM41291_ILD_Set(0)
            return

        if vNewCurrent < 0:
            raise Exception("SOA offset value is too big!!!")

        vDAC = int(round(vNewCurrent / DAC_LSB))

        self.SGM41291_ILD_Set(vDAC)

    def DUT_LUT_GetStatus(self, sLUT : str):
        'set LUT'
        """
        PARAMETERS:
            sLUT(str) : LUT name;
        RETURNS:
            True  = Enable;
            False = Disable;
        NOTES:
            N/A
        """

        self.SwitchPage(self.dictLUT[sLUT][0])

        return True if self.ReadBit(self.dictLUT[sLUT][1], self.dictLUT[sLUT][1], 1) else False

    def DUT_LUT_SetEN(self, sLUT : str, bEN : bool):
        'set LUT'
        """
        PARAMETERS:
            sLUT(str) : LUT name;
            bEN(bool) : True = Enable, False = Disable;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        self._writeDelayMs = 40

        self.SwitchPage(self.dictLUT[sLUT][0])

        self.WriteBit(self.dictLUT[sLUT][1], self.dictLUT[sLUT][1], 1 if bEN else 0)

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
            'AP1' : [0x8B,            0x9B,],
            'AP2' : [0x8C,            0x9C,],
            'CP'  : [0x8D,            0x9D,],
            'AP4' : [0x8E,            0x9E,],
            'AP5' : [0x8F,            0x9F,],
            'AP6' : [0x90,            0xA0,],
            'AP7' : [0x91,            0xA1,],
            'AP8' : [0x92,            0xA2,],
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
        OFFSET = 0x8E

        if vChannel < 1 or vChannel > 4:
            raise Exception("MPD channel just support 1-4!!!")
        self.SwitchPage(PAGE)

        return ListToUint(self.Read(OFFSET + (vChannel - 1) * 2, 2))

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

        PAGE   = 0x02
        OFFSET = 0x90
        LEN    = 2

        self.SwitchPage(PAGE)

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

        PAGE   = 0x02
        OFFSET = 0x90
        LEN    = 2

        self.SwitchPage(PAGE)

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

    def DUT_Align(self, sArm : str, vIDACMax : int, vIDACMin : int, vScanPoint : int):
        'align AP'
        """
        PARAMETERS:
            sArm(str)       : APx name;
            vIDACMax(int)   : IDAC Max value;
            vIDACMin(int)   : IDAC Min value;
            vScanPoint(int) : scan point;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        ALIGN_UDF_ID = 2

        aWriteList = []

        vChannel = self.dictArm[sArm]
        aWriteList += UintToList(vChannel,  8)
        aWriteList += UintToList(vIDACMin,  16)
        aWriteList += UintToList(vIDACMax,  16)
        aWriteList += UintToList(vScanPoint,8)
        vIDACStep   = int((vIDACMax - vIDACMin) / vScanPoint)

        vCount = 0
        for vIDAC in range(vIDACMin, vIDACMax + vIDACStep, vIDACStep):
            vCount += 1

        bPass,aReadList = self._rdi_UDF.UDF(ALIGN_UDF_ID, aWriteList, vCount * 2)

        if bPass:
            return aReadList
        else:
            raise Exception("Align AP fail!!!")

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
        OFFSET = 0x8A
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

        vSlope  = ListToUint(self.Read(0xA0, 4))
        vOffset = ListToUint(self.Read(0xA4, 4))
        vSlope  = ToSint32(str(vSlope))
        vOffset = ToSint32(str(vOffset))

        vSlope = vSlope / 256.0

        vDAC = int((vTemp * 256 - vOffset) / vSlope)

        self._rdi_VDAC.Write(CHANNEL, vDAC)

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

        return self.GetDDM()

class APL(DUT, Instrument):
    G_WAVE_VAL = 0.008   # 1G wavelength value, unit is nm

    LIGHT_SPEED = 299792458.0   # unit is m/s

    def APL_APx_Align(self,
                      vErrorExpected : float = 0.3,
                      vMaxIter       : int = 25,
                      vLogLineStrCount = 100):
        'APx align to MPD ADC to max position'
        """
        PARAMETERS:
            vErrorExpected(float)   : MPD ADC expected error;
            vScanPoint(int)       : scan point;
            vMaxIter(int)         : max iterations;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        FIRMWARE_ALIGN     = False
        SCAN_POINT         = 9
        RANGE              = 2  # unit is mA

        aDeltaPowerList    = [-1.0, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1.0]

        sTestTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        dictPreCurrent2 = {}
        dictCureent2    = {}

        sDesc = 'Setting SOA and Gain Current is small current '
        self.Printf("%s" % sDesc.ljust(vLogLineStrCount -6, '.'))
        self.DUT_GAIN_Set(self.GAIN_SMALL_CURRENT)
        self.DUT_SOA_Set(self.SOA_SMALL_CURRENT)
        self.Printf(" Done.\n")

        if FIRMWARE_ALIGN:
            sDesc = 'Aligning '
            self.Printf("%s" % sDesc.ljust(vLogLineStrCount -6, '.'))
            bPass,aResultList = self._rdi_UDF.UDF(3, [], 0)
            while not bPass:
                bPass,aResultList = self._rdi_UDF.UDF(3, [], 0)
                time.sleep(0.2)
            self.Printf(" Done.\n")
        else:
            for vCount in range(1, vMaxIter + 1, 1):
                dictExcel = {}
                for sArm in self.dictArm.keys():
                    if sArm == 'CP':
                        continue
                    else:
                        dictExcel[sArm] = {} if sArm not in dictExcel.keys() else dictExcel[sArm]

                    vRawCurrent = round(self.ARM_GetCurrent(sArm), 8)

                    aCurrentList = []
                    for vLoop in range(0, SCAN_POINT, 1):
                        vCurrent2 = math.pow(vRawCurrent, 2) + aDeltaPowerList[vLoop] * RANGE
                        aCurrentList.append(math.sqrt(vCurrent2))

                    sTitle = ' %s(Iter=%d) ' % (sArm, vCount)
                    self.PrintfTitle(sTitle, vLogLineStrCount)

                    sSubTitle = 'Raw_Current  Raw_DAC  Current      DAC     Power       TXPWR/MPD_ADC'
                    self.Printf("%s\n" % sSubTitle, bHighlight = 'yellow')
                    for vLoop in range(0, len(aCurrentList), 1):
                        if 'Raw_Current' not in dictExcel[sArm].keys():
                            dictExcel[sArm]['Raw_Current']   = []
                            dictExcel[sArm]['Raw_DAC']       = []
                            dictExcel[sArm]['Current']       = []
                            dictExcel[sArm]['DAC']           = []
                            dictExcel[sArm]['Power']         = []
                            dictExcel[sArm]['TXPWR/MPD_ADC'] = []

                        # get raw Current
                        self.Printf("%s" % str(vRawCurrent).ljust(13))
                        dictExcel[sArm]['Raw_Current'].append(vRawCurrent)
                        vRawDAC = self.PI11211_IDAC_CurrentToDAC(vRawCurrent)
                        self.Printf("%s" % str(vRawDAC).ljust(9))
                        dictExcel[sArm]['Raw_DAC'].append(vRawDAC)

                        # set new Current value
                        vCurrent = aCurrentList[vLoop]
                        self.ARM_SetCurrent(sArm, vCurrent)
                        self.Printf("%s" % str(round(vCurrent, 4)).ljust(13))
                        dictExcel[sArm]['Current'].append(vCurrent)
                        vDAC = self.PI11211_IDAC_CurrentToDAC(vCurrent)
                        self.Printf("%s" % str(vDAC).ljust(8))
                        dictExcel[sArm]['DAC'].append(vDAC)

                        # get Power
                        vPower = round(self.ARM_CalPowerBaseOnCurrent(sArm, vCurrent), 6)
                        vPower = aDeltaPowerList[vLoop] * RANGE
                        self.Printf("%s" % str(vPower).ljust(12))
                        dictExcel[sArm]['Power'].append(vPower)

                        vMPD = self.DUT_MPD_Read()
                        self.Printf("%s\n" % str(vMPD))
                        dictExcel[sArm]['TXPWR/MPD_ADC'].append(vMPD)

                    # plot
                    vFig,vAx1 = plt.subplots(figsize = (10, 8))
                    plt.title(sArm)
                    vAx1.set_xlabel('Power(uW)')
                    vAx1.set_ylabel('TXPWR/MPD_ADC')
                    vAx1.grid(True)
                    vPowerMin  = float(min(dictExcel[sArm]['Power']))
                    vPowerMax  = float(max(dictExcel[sArm]['Power']))
                    vPowerStep = float((vPowerMax - vPowerMin) / SCAN_POINT)
                    # define 'X' 
                    plt.xticks(np.arange(vPowerMin,
                                        vPowerMax + vPowerStep,
                                        vPowerStep))
                    vMpdMin    = float(min(dictExcel[sArm]['TXPWR/MPD_ADC']))
                    vMpdMax    = float(max(dictExcel[sArm]['TXPWR/MPD_ADC']))
                    vMpdStep   = float((vMpdMax - vMpdMin) / SCAN_POINT)
                    vAx1.set_yticks(np.arange(vMpdMin,
                                            vMpdMax + vMpdStep,
                                            vMpdStep))

                    # fit curve for align MPD to max position
                    aResultList = np.polyfit(dictExcel[sArm]['Power'],  dictExcel[sArm]['TXPWR/MPD_ADC'], 2)
                    vFun        = np.poly1d(aResultList)
                    sA = '%E' % aResultList[0]
                    sB = (('+%E' % aResultList[1]) if (aResultList[1] >= 0) else ('%E' % aResultList[1]))
                    sC = (('+%E' % aResultList[2]) if (aResultList[2] >= 0) else ('%E' % aResultList[2]))
                    self.Printf("Y = %s*X^2 %s*X %s\n"
                                % (sA, sB, sC),
                                    bHighlight = 'yellow')
                    aIdealYList = vFun(dictExcel[sArm]['Power'])

                    vAx1.plot(dictExcel[sArm]['Power'],
                            dictExcel[sArm]['TXPWR/MPD_ADC'],
                            color = 'b',
                            label = 'Actual-Power-MPD')

                    vAx1.plot(dictExcel[sArm]['Power'],
                            aIdealYList,
                            color = 'orange',
                            label = 'Ideal-Power-MPD')

                    vFig.legend()

                    # create Image folder
                    sImageDirPath = self._logDir + 'image/align/' + sTestTime + '/' + sArm + '/'
                    if not os.path.exists(sImageDirPath):
                        os.makedirs(sImageDirPath)

                    plt.savefig(sImageDirPath + str(vCount) + '.png')
                    plt.close()

                    # get MPD ADC max position( y=a*x^2 +b*x+c, y''>0 : min point, y''<0=max point)
                    if True:
                        bMaxPoint = True if (2*aResultList[0] < 0) else False
                        if bMaxPoint:
                            vNewPower = (-float(aResultList[1] / (2 * aResultList[0])))  # extreme point=-b/2a
                        else:
                            aTempList = list(aIdealYList)
                            vIndex    = aTempList.index(max(aIdealYList))
                            vNewPower = dictExcel[sArm]['Power'][vIndex]
                            # vIndex    = dictExcel[sArm]['TXPWR/MPD_ADC'].index(max(dictExcel[sArm]['TXPWR/MPD_ADC']))
                            # vNewPower = dictExcel[sArm]['Power'][vIndex]
                    else:
                        bMaxPoint = True
                        aTempList = list(aIdealYList)
                        vIndex    = aTempList.index(max(aIdealYList))
                        vNewPower = dictExcel[sArm]['Power'][vIndex]
                    vNewPower = vNewPower if (vNewPower > min(aDeltaPowerList)) else min(aDeltaPowerList)
                    vNewPower = vNewPower if (vNewPower < max(aDeltaPowerList)) else max(aDeltaPowerList)
                    self.Printf("Power is %f uW when TXPWR/MPD_ADC in max postion.\n" % vNewPower)

                    # get new current
                    # vNewCurrent  = self.ARM_CalCurrentBaseOnPower(sArm, vNewPower)
                    vNewCurrent  = math.sqrt(math.pow(vRawCurrent,2) + vNewPower)

                    # update current to MPD max position
                    sDesc = 'Update %s current(%f mA) to MPD ADC max position.\n' % (sArm, vNewCurrent)
                    self.Printf("%s\n" % sDesc)
                    self.PI11211_IDAC_Write(self.dictArm[sArm],
                                            self.PI11211_IDAC_CurrentToDAC(vNewCurrent))

                    # check is align done or not
                    if vCount == 1:
                        dictPreCurrent2[sArm] = math.pow(vNewCurrent, 2)
                    dictCureent2[sArm] = math.pow(vNewCurrent, 2)

                    # save data to excel
                    sFileDocDirPath = self._logDir + 'document/align/' + sTestTime + '/' + sArm + '/'
                    if not os.path.exists(sFileDocDirPath):
                        os.makedirs(sFileDocDirPath)
                    sExcelPath = sFileDocDirPath + 'Iter_%d' % vCount + '.xlsx'
                    vDataFrame = pd.DataFrame(dictExcel[sArm])
                    vDataFrame.to_excel(sExcelPath, index = False)

                vMaxCurrent2Error = 0
                sMaxErrorArm = ''
                for sArm in self.dictArm.keys():
                    if vCount == 1:
                        break
                    else:
                        if sArm == 'CP':
                            continue

                    if abs(dictPreCurrent2[sArm] - dictCureent2[sArm]) > vMaxCurrent2Error:
                        vMaxCurrent2Error = abs(dictPreCurrent2[sArm] - dictCureent2[sArm])
                        sMaxErrorArm = sArm
                    dictPreCurrent2[sArm] = dictCureent2[sArm]

                if vMaxCurrent2Error <= vErrorExpected and vCount != 1:
                    self.Printf("Align done(I^2 error : %.04f).\n" % vMaxCurrent2Error,
                                bHighlight = 'yellow')
                    break

                if vCount != 1:
                    self.Printf("%s I^2 error : %.04f.\n" % (sMaxErrorArm, vMaxCurrent2Error))

            if vCount == vMaxIter:
                self.Printf("Align count reach max iterations.\n", bHighlight = 'yellow')

    def APL_CP_IsWaveJumpFromRawToMax(self, vWaveJumpVal : float = 0.12):
        'check wavelength is happen jump or not(CP DAC : Raw->Max->Raw)'
        """
        PARAMETERS:
            vWaveJumpVal(float)   : wavelength jump value;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """
        vWaveJumpVal = 0.12
        sDesc = 'IDAC         Wavelength(nm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
        self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
        vPreWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vPreWave))

        # set IDAC to max value
        vDACMax = self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX)
        self.PI11211_IDAC_Write(self.dictArm['CP'], vDACMax)
        self.Printf("%s" % (str(vDACMax) + '(Max)').ljust(13))
        vCurrentWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vCurrentWave))

        # set IDAC to raw value
        self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC)
        self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
        vCurrentWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vCurrentWave))
        vdelta = vCurrentWave - vPreWave
        print("1差值为%f" %vdelta)

        if (abs(vCurrentWave - vPreWave) >= vWaveJumpVal):
            return True     # wavelength jump
        else:
            return False

    def APL_CP_IsWaveJumpFromRawToMin(self, vWaveJumpVal : float = 0.12):
        'check wavelength is happen jump or not(CP DAC : Raw->Min->Raw)'
        """
        PARAMETERS:
            vWaveJumpVal(float)   : wavelength jump value;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        vWaveJumpVal = 0.12

        sDesc = 'IDAC         Wavelength(nm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
        self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
        vPreWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vPreWave))

        # set IDAC to max value
        vDACMin = self.PI11211_IDAC_CurrentToDAC(0)
        self.PI11211_IDAC_Write(self.dictArm['CP'], vDACMin)
        self.Printf("%s" % (str(vDACMin) + '(Min)').ljust(13))
        vCurrentWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vCurrentWave))

        # set IDAC to raw value
        self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC)
        self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
        vCurrentWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % (vCurrentWave))

        vdelta = abs(vCurrentWave - vPreWave)
        print("2差值%f\n" %vdelta)
        print("jump值%f\n" %vWaveJumpVal)

        if (abs(vCurrentWave - vPreWave) >= vWaveJumpVal):
            return True     # wavelength jump
        else:
            return False

    def APL_CP_GetArea(self, vWaveJumpVal : float):
        'get current CP area'
        """
        PARAMETERS:
            vWaveJumpVal(float) : wavelength jump value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        # current is min to max when change wavelength channel
        bJump = self.APL_CP_IsWaveJumpFromRawToMax(vWaveJumpVal)

        if bJump:
            return 'non-overlapping'
        else:
            return 'overlapping'

    def APL_CP_RestoreStatus(self, vRawDAC : int):
        'restore CP raw status'
        """
        PARAMETERS:
            vRawDAC(int) : CP raw DAC value;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        # get default output value
        self.SwitchPage(0x80)
        vDefDAC = ListToUint(self.Read(0xC5, 2))
        self.PI11211_IDAC_Write(self.dictArm['CP'], vDefDAC)
        self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC)

    def APL_CP_Overlapping_GetCalRange(self,
                                      vCoarseStep    : int   = 0x190,
                                      vFineStep      : int   = 0x50,
                                      vWaveJumpVal   : float = 0.12,
                                      vLogLineStrCnt : int   = 80):
        'get CP calibrate range when init CP position is in overlapping'
        """
        PARAMETERS:
            vCoarseStep(int)      : coarse step value;
            vFineStep(int)        : fine step value;
            vWaveJumpVal(float)   : wavelength jump value;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        dictCP = {}

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])

        sDesc = ' Get CP Scan Max DAC (Raw to Max) '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        vDAC      = vRawDAC + vCoarseStep
        bFineCtrl = False
        vPreWave  = self.FastWaveMenter.GetWavelength()
        while True:
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            vCurrentWave = self.FastWaveMenter.GetWavelength()
            if abs(vCurrentWave - vPreWave) >= vWaveJumpVal and not bFineCtrl:
                self.Printf("Current Wavelength is %f nm, happen wavelength jump.\n" % vCurrentWave,
                             bHighlight = 'yellow')
                bJump = True
            else:
                bJump = self.APL_CP_IsWaveJumpFromRawToMax(vWaveJumpVal)
            vPreWave = vCurrentWave
            if bJump and not bFineCtrl:
                self.APL_CP_RestoreStatus(vRawDAC)
                vDAC = vDAC - vCoarseStep
                self.Printf("Jump point appear in the Coarse-control process.\n",
                            bHighlight = 'yellow')
                bFineCtrl = True
            elif bJump and bFineCtrl:
                self.Printf("Jump point appear in the Fine-control process.\n",
                            bHighlight = 'yellow')
                dictCP['Max'] = vDAC
                break
            else:
                vDAC += vFineStep if bFineCtrl else vCoarseStep

            if vDAC >= self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX):
                self.Printf("Can't find overlapping area Max DAC value.!!!\n", bHighlight = 'red')
                dictCP['Max'] = self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX)
                break

        # restore raw CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        sDesc = ' Get CP Scan Min DAC (Raw to Min) '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        vDAC      = vRawDAC - vCoarseStep
        bFineCtrl = False
        vPreWave  = self.FastWaveMenter.GetWavelength()
        while True:
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            vCurrentWave = self.FastWaveMenter.GetWavelength()
            if abs(vCurrentWave - vPreWave) >= vWaveJumpVal and not bFineCtrl:
                self.Printf("Current Wavelength is %f nm, happen wavelength jump.\n" % vCurrentWave,
                            bHighlight = 'yellow')
                bJump = True
            else:
                bJump = self.APL_CP_IsWaveJumpFromRawToMin(vWaveJumpVal)
            vPreWave = vCurrentWave
            if bJump and not bFineCtrl:
                self.APL_CP_RestoreStatus(vRawDAC)
                vDAC = vDAC + vCoarseStep
                self.Printf("Jump point appear in the Coarse-control process.\n",
                            bHighlight = 'yellow')
                bFineCtrl = True
            elif bJump and bFineCtrl:
                self.Printf("Jump point appear in the Fine-control process.\n",
                            bHighlight = 'yellow')
                dictCP['Min'] = vDAC
                break
            else:
                vDAC -= vFineStep if bFineCtrl else vCoarseStep

            if vDAC <= 0:
                self.Printf("Can't find overlapping area Min DAC value.!!!", bHighlight = 'yellow')
                dictCP['Min'] = 0
                break

        return dictCP

    def APL_CP_NonOverlapping_GetCalRange(self,
                                          vCoarseStep    : int   = 0x106,
                                          vFineStep      : int   = 0x20,
                                          vWaveJumpVal   : float = 0.15,
                                          vLogLineStrCnt : int   = 80):
        'get CP calibrate range when init CP position is in non-overlapping'
        """
        PARAMETERS:
            vCoarseStep(int)  : coarse step value;
            vFineStep(int)    : fine step value;
            vWaveJumpVal(float)   : wavelength jump value;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        dictCP = {}

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])

        sDesc = ' Get Overlapping Min CP IDAC(Raw to Min) '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        vDAC      = vRawDAC + vCoarseStep
        bFineCtrl = False
        vPreWave  = self.FastWaveMenter.GetWavelength()
        while True:
            self.PI11211_IDAC_Write(self.dictArm['CP'], 0)
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            vCurrentWave = self.FastWaveMenter.GetWavelength()
            bJump        = self.APL_CP_IsWaveJumpFromRawToMax(vWaveJumpVal)
            vPreWave = vCurrentWave
            if not bJump and not bFineCtrl:
                vDAC = vDAC - vCoarseStep
                self.Printf("Entry overlapping area in the Coarse-control process.\n",
                            bHighlight = 'yellow')
                self.APL_CP_RestoreStatus(vRawDAC)
                bFineCtrl = True
            elif not bJump and bFineCtrl:
                self.Printf("Entry overlapping area in the Fine-control process.\n",
                            bHighlight = 'yellow')
                dictCP['Min'] = vDAC
                break
            else:
                vDAC += vFineStep if bFineCtrl else vCoarseStep

            if vDAC >= self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX):
                self.Printf("Can't find overlapping area Min DAC value.!!!\n", bHighlight = 'red')
                dictCP['Min'] = self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX)
                break

        sDesc = ' step 3 : Get Overlapping Max CP IDAC(Min to Max) '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        bFineCtrl = False
        vPreWave  = self.FastWaveMenter.GetWavelength()
        while True:
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            vCurrentWave = self.FastWaveMenter.GetWavelength()
            if abs(vCurrentWave - vPreWave) >= vWaveJumpVal and not bFineCtrl:
                self.Printf("Current Wavelength is %f nm, happen wavelength jump.\n" % vCurrentWave,
                             bHighlight = 'yellow')
                bJump = True
            else:
                bJump = self.APL_CP_IsWaveJumpFromRawToMax(vWaveJumpVal)
            vPreWave = vCurrentWave
            if bJump and not bFineCtrl:
                vDAC = vDAC - vCoarseStep
                self.Printf("Jump point appear in the Coarse-control process.\n",
                            bHighlight = 'yellow')
                self.APL_CP_RestoreStatus(vRawDAC)
                bFineCtrl = True
            elif bJump and bFineCtrl:
                self.Printf("Jump point appear in the Fine-control process.\n",
                            bHighlight = 'yellow')
                dictCP['Max'] = vDAC
                break
            else:
                vDAC += vFineStep if bFineCtrl else vCoarseStep

            if vDAC >= self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX):
                self.Printf("Can't find overlapping area Max DAC value.!!!\n", bHighlight = 'red')
                dictCP['Max'] = self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX)
                break

        return dictCP

    def APL_CP_ScanOverlapping(self,
                               vWaveJumpVal   : float = 0.15,
                               vScanStep      : int   = 0x20,
                               vCoarseStep    : int   = 0xA0,
                               vFineStep      : int   = 0x20,
                               vLogLineStrCnt : int   = 80,
                               sImageName     : str   = 'CP_Overlapping',
                               sTestTime      : str   = '20220822_152530'):
        'scan CP curve'
        """
        PARAMETERS:
            vScanStep(int)      : scan step value;
            vLogLineStrCnt(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """
        dictMin2MaxExcel = {}
        dictMax2MinExcel = {}
        dictExcel        = {}
        dictCP           = {}

        # sDesc = 'Setting SOA and Gain Current is big current '
        # self.Printf("%s" % sDesc.ljust(vLogLineStrCnt -6, '.'))
        # self.DUT_GAIN_Set(self.GAIN_BIG_CURRENT)
        # self.DUT_SOA_Set(self.SOA_BIG_CURRENT)
        # self.Printf(" Done.\n")

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                          'document')

        sDesc = ' check CP current area is overlapping or non-overlapping '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
        sArea   = self.APL_CP_GetArea(vWaveJumpVal)
        self.Printf("Raw CP area : %s.\n" % sArea, bHighlight = 'yellow')

        # get scan range
        dictCP = self.APL_CP_Overlapping_GetCalRange(vCoarseStep,
                                                     vFineStep,
                                                     vWaveJumpVal,
                                                     vLogLineStrCnt)

        dictCP['Max'] = min(dictCP['Max'] + vCoarseStep,
                            self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX))
        dictCP['Min'] = max(dictCP['Min'] - vCoarseStep, 0)

        sDesc = 'Raw_DAC    Raw_Current(mA)     Raw_Power(uW)       Wavelength(nm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        # restore raw CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        self.Printf("%s" % str(vRawDAC).ljust(11))
        dictExcel['DAC'] = []
        dictExcel['DAC'].append(str(vRawDAC) + '(Raw)')

        vRawCurrent = self.PI11211_IDAC_DACToCurrent(vRawDAC)
        self.Printf("%s" % str(vRawCurrent).ljust(20))
        dictExcel['Current(mA)'] = []
        dictExcel['Current(mA)'].append(str(vRawCurrent) + '(Raw)')

        vRawPower = self.ARM_CalPowerBaseOnCurrent('CP', vRawCurrent)
        self.Printf("%s" % str(vRawPower).ljust(20))
        dictExcel['Power(uW)'] = []
        dictExcel['Power(uW)'].append(str(vRawPower) + '(Raw)')

        vRawWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%s\n" % str(vRawWave))
        dictExcel['Wavelength(nm)'] = []
        dictExcel['Wavelength(nm)'].append(str(vRawWave) + '(Raw)')

        sDesc = ' Scan CP Min to Max(%d-%d) '   % (dictCP['Min'], dictCP['Max'])
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')

        sDesc = 'DAC    Current(mA)     Power(uW)       Wavelength(nm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
        # min to max, force set min value
        self.PI11211_IDAC_Write(self.dictArm['CP'], 0x0000)
        for vDAC in range(dictCP['Min'], dictCP['Max'] + vScanStep, vScanStep):
            vDAC = min(vDAC, dictCP['Max'])

            # set DAC
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            self.Printf("%s" % str(vDAC).ljust(7))
            dictMin2MaxExcel['DAC'] = [] if 'DAC' not in dictMin2MaxExcel.keys() \
                                      else dictMin2MaxExcel['DAC']
            dictMin2MaxExcel['DAC'].append(vDAC)

            # get current
            vCurrent = round(self.PI11211_IDAC_DACToCurrent(vDAC), 8)
            self.Printf("%s" % str(vCurrent).ljust(16))
            dictMin2MaxExcel['Current(mA)'] = [] if 'Current(mA)' not in dictMin2MaxExcel.keys() \
                                              else dictMin2MaxExcel['Current(mA)']
            dictMin2MaxExcel['Current(mA)'].append(vCurrent)

            vPower = round(self.ARM_CalPowerBaseOnCurrent('CP', vCurrent), 4)
            self.Printf("%s" % str(vPower).ljust(16))
            dictMin2MaxExcel['Power(uW)'] = [] if 'Power(uW)' not in dictMin2MaxExcel.keys() \
                                            else dictMin2MaxExcel['Power(uW)']
            dictMin2MaxExcel['Power(uW)'].append(vPower)

            # get wavelength
            vWave = self.FastWaveMenter.GetWavelength()
            dictMin2MaxExcel['Wavelength(nm)'] = [] if 'Wavelength(nm)' not in dictMin2MaxExcel.keys() \
                                                 else dictMin2MaxExcel['Wavelength(nm)']
            dictMin2MaxExcel['Wavelength(nm)'].append(vWave)
            self.Printf("%s\n" % str(vWave))

        sDesc = ' Scan CP Max to Min(%d-%d) '   % (dictCP['Max'], dictCP['Min'])
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')
        sDesc = 'DAC    Current(mA)     Power(uW)       Wavelength(nm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
        # max to min, force set max value
        self.PI11211_IDAC_Write(self.dictArm['CP'],
                                self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX))
        for vDAC in range(dictCP['Max'], dictCP['Min'] - vScanStep, -vScanStep):
            vDAC = max(vDAC, dictCP['Min'])
            # set DAC
            self.PI11211_IDAC_Write(self.dictArm['CP'], vDAC)
            self.Printf("%s" % str(vDAC).ljust(7))
            dictMax2MinExcel['DAC'] = [] if 'DAC' not in dictMax2MinExcel.keys() \
                                      else dictMax2MinExcel['DAC']
            dictMax2MinExcel['DAC'].append(vDAC)

            # get current
            vCurrent = round(self.PI11211_IDAC_DACToCurrent(vDAC), 8)
            self.Printf("%s" % str(vCurrent).ljust(16))
            dictMax2MinExcel['Current(mA)'] = [] if 'Current(mA)' not in dictMax2MinExcel.keys() \
                                              else dictMax2MinExcel['Current(mA)']
            dictMax2MinExcel['Current(mA)'].append(vCurrent)

            vPower = round(self.ARM_CalPowerBaseOnCurrent('CP', vCurrent), 4)
            self.Printf("%s" % str(vPower).ljust(16))
            dictMax2MinExcel['Power(uW)'] = [] if 'Power(uW)' not in dictMax2MinExcel.keys() \
                                            else dictMax2MinExcel['Power(uW)']
            dictMax2MinExcel['Power(uW)'].append(vPower)

            # get wavelength
            vWave = self.FastWaveMenter.GetWavelength()
            dictMax2MinExcel['Wavelength(nm)'] = [] if 'Wavelength(nm)' not in dictMax2MinExcel.keys() \
                                                 else dictMax2MinExcel['Wavelength(nm)']
            dictMax2MinExcel['Wavelength(nm)'].append(vWave)
            self.Printf("%s\n" % str(vWave))

        plt.title(' CP Overlapping ')
        plt.grid(True)
        vPowerMin = min(min(dictMin2MaxExcel['Power(uW)']), min(dictMax2MinExcel['Power(uW)'])) - 500
        vPowerMax = max(max(dictMin2MaxExcel['Power(uW)']), max(dictMax2MinExcel['Power(uW)'])) + 500
        plt.xlim(vPowerMin, vPowerMax)
        plt.xticks(np.arange(vPowerMin, vPowerMax, (vPowerMax - vPowerMin)/10.0))
        vWaveMin  = min(min(dictMin2MaxExcel['Wavelength(nm)']), min(dictMax2MinExcel['Wavelength(nm)'])) - 0.1
        vWaveMax  = max(max(dictMin2MaxExcel['Wavelength(nm)']), max(dictMax2MinExcel['Wavelength(nm)'])) + 0.1
        plt.ylim(vWaveMin, vWaveMax)
        plt.yticks(np.arange(vWaveMin, vWaveMax, (vWaveMax - vWaveMin)/4.0))
        plt.plot(dictMin2MaxExcel['Power(uW)'],
                 dictMin2MaxExcel['Wavelength(nm)'],
                 label = 'Min2Max')
        plt.plot(dictMax2MinExcel['Power(uW)'],
                 dictMax2MinExcel['Wavelength(nm)'],
                 label = 'Max2Min')
        plt.xlabel('Power(uW)')
        plt.ylabel('Wavelength')
        plt.scatter(vRawPower, vRawWave, marker='d', s= 30, c='blue', edgecolors='black')
        plt.legend()

        # create Image folder
        sImageDirPath = self._logDir + 'image/overlapping/' + sTestTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)

        plt.savefig(sImageDirPath + sImageName + '.png', dpi = 480)
        plt.close()

        for sKey in dictExcel.keys():
            dictExcel[sKey] += dictMin2MaxExcel[sKey]
            dictExcel[sKey].append('       ')
            dictExcel[sKey].append('Max2Min')
            dictExcel[sKey] += dictMax2MinExcel[sKey]

        # create document folder
        sDocDirPath = self._logDir + 'document/' + sTestTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)
        sDocFilePath = sDocDirPath + sTestTime + '.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocFilePath)

    def APL_CP_Cal(self,
                   vWaveChannelor : int,
                   vCalPos        : float = 0.5,
                   vCoarseStep    : int   = 0xA0,
                   vFineStep      : int   = 0x0A,
                   vWaveJumpVal   : float = 0.15,
                   bUpdateLUT     : bool  = True,
                   vLogLineStrCnt : int   = 80):
        'calibrate CP to overlapping area'
        """
        PARAMETERS:
            vCalPos(float)        : CP calibrate position;
            vCoarseStep(int)      : coarse step value;
            vFineStep(int)        : fine step value;
            vWaveJumpVal(float)   : wavelength jump value;
            bUpdateLUT(bool)      : True = update calibrate value to LUT, False = do nothing;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                          'document')

        sDesc = ' check Folding thermal tuning period is required or not '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')

        # get CP phase period
        sDocPath     = sDocDirPath + 'PhasePeriod.xlsx'
        vDataFrame    = pd.read_excel(sDocPath)
        dictExcel    = vDataFrame.to_dict()
        vPhasePeriod = dictExcel['CP(mW)'][0] * 1000   # mW -> uW

        vCurrent = self.ARM_GetCurrent('CP')
        vPower   = self.ARM_CalPowerBaseOnCurrent('CP', vCurrent)
        self.Printf("Current      : %f mA.\n" % vCurrent)
        self.Printf("Power        : %f uW.\n" % vPower)
        self.Printf("Phase Peroid : %f uW.\n" % vPhasePeriod)

        # get CP min and max power
        sDocPath     = sDocDirPath + 'I-V-P.xlsx'
        vDataFrame   = pd.read_excel(sDocPath, sheet_name = 'IP')
        dictExcel    = vDataFrame.to_dict()
        aPowerList   = list(dictExcel['CP_Power(uW)'].values())
        vPowerMin    = min(aPowerList)
        vPowerMax    = max(aPowerList)
        self.Printf("Power Min    : %f uW.\n" % vPowerMin)
        self.Printf("Power Max    : %f uW.\n" % vPowerMax)

        vFoldCnt = 0
        # folding thermal tuning period
        if (vPower - 1.2 * vPhasePeriod) <= vPowerMin:
            sDesc = 'A complete phase period could not be found(Lower bound may be verflow).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vPower   = vPower + vPhasePeriod
            vFoldCnt = 1
            sDesc = 'Update Power to next phase period(%f uW).' % vPower
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vCurrent = self.ARM_CalCurrentBaseOnPower('CP', vPower)
            self.ARM_SetCurrent('CP', vCurrent)
        elif (vPower + 1.2 * vPhasePeriod) >= vPowerMax:
            sDesc = 'A complete phase period could not be found(Lower bound may be verflow).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vPower   = vPower - vPhasePeriod
            vFoldCnt = -1
            sDesc    = 'Update Power to next phase period(%f uW).' % vPower
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vCurrent = self.ARM_CalCurrentBaseOnPower('CP', vPower)
            self.ARM_SetCurrent('CP', vCurrent)
        else:
            sDesc = 'A complete phase period could be found(do nothing).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        sDesc = ' check CP current area is Overlapping or non-overlapping '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])

        # restore CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        sArea = self.APL_CP_GetArea(vWaveJumpVal)
        self.Printf("Raw CP area : %s.\n" % sArea, bHighlight = 'yellow')

        # restore CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        if sArea == 'overlapping':
            dictCP = self.APL_CP_Overlapping_GetCalRange(vCoarseStep,
                                                          vFineStep,
                                                          vWaveJumpVal,
                                                          vLogLineStrCnt)
        else:
            dictCP = self.APL_CP_NonOverlapping_GetCalRange(vCoarseStep,
                                                            vFineStep,
                                                            vWaveJumpVal,
                                                            vLogLineStrCnt)

        if dictCP['Min'] == 0 or \
           dictCP['Max'] == self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX) or \
           dictCP['Min'] == self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX):
            raise Exception("Calibration range errorr!")

        if True:
            sDesc = 'Status    Current        Power'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            self.Printf("%s" % 'Min'.ljust(10))
            vCurrentMin = round(self.PI11211_IDAC_DACToCurrent(dictCP['Min']), 8)
            self.Printf("%s" % str(vCurrentMin).ljust(15))
            vPowerMin = self.ARM_CalPowerBaseOnCurrent('CP', vCurrentMin)
            self.Printf("%s\n" % str(vPowerMin))
            self.Printf("%s" % 'Max'.ljust(10))
            vCurrentMax = round(self.PI11211_IDAC_DACToCurrent(dictCP['Max']), 8)
            self.Printf("%s" % str(vCurrentMax).ljust(15))
            vPowerMax   = self.ARM_CalPowerBaseOnCurrent('CP', vCurrentMax)
            self.Printf("%s\n" % str(vPowerMax))
            vCalPower   = vPowerMin + (vPowerMax - vPowerMin) * vCalPos
            vCalCurrent = self.ARM_CalCurrentBaseOnPower('CP', vCalPower)
            vCalDAC     = self.PI11211_IDAC_CurrentToDAC(vCalCurrent)
            self.Printf("Cal Power : %.08f uW, Cal Current : %.08f mA\n" % (vCalPower, vCalCurrent),
                        bHighlight = 'yellow')
            vMaxDAC     = self.PI11211_IDAC_CurrentToDAC(vCurrentMax)

            vMinDAC     = self.PI11211_IDAC_CurrentToDAC(vCurrentMin)
        else:
            vCalDAC = int(dictCP['Min'] + (dictCP['Max'] - dictCP['Min']) * vCalPos)
            sDesc = 'Overlapping_Min    Overlapping_Max    Overlapping_%.02f_Position' % vCalPos
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            self.Printf("%s" % str(dictCP['Min']).ljust(19))
            self.Printf("%s" % str(dictCP['Max']).ljust(19))
            self.Printf("%s\n" % str(vCalDAC))

        self.PI11211_IDAC_Write(self.dictArm['CP'], vCalDAC)

        print("MaxDAC = %d" %vMaxDAC)
        print("MinDAC = %d" %vMinDAC)

        if bUpdateLUT:
            vCurrentWaveChannel = self.DUT_GetCurrentWaveChannel()
            sDesc = 'Updating Channel %d CP VDAC to 0x%04X' % (vCurrentWaveChannel, vCalDAC)
            self.Printf("%s" % sDesc.ljust(vLogLineStrCnt - 6, '.'))
            self.DUT_UpdateWaveArmLUT('CP',vWaveChannelor , vCalDAC)
            self.Printf(" Done.\n")

        return sArea,vFoldCnt

    def APL_UpdatePhaseCurve(self, dictArmFoldCnt : dict, dictArmPower : dict, dictArmWave : dict):
        'update phase curve'
        """
        PARAMETERS:
            dictArmFoldCnt(dict) : arm fold dict;
            dictArmPower(dict)   : arm power dict;
            dictArmWave(dict)    : arm wavelngth dict;
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sDocFilePath = sDocDirPath + 'PhaseCurve.xlsx'

        dictExcel = {}

        for sArm in self.dictArm.keys():
            vDataFrame                          = pd.read_excel(sDocFilePath, sheet_name = sArm)
            dictReadExcel                       = vDataFrame.to_dict(orient = 'list')
            dictExcel[sArm + '_Power(uW)']      = dictReadExcel['Power(uW)']      + dictArmPower[sArm]
            dictExcel[sArm + '_Wavelength(nm)'] = dictReadExcel['Wavelength(nm)'] + dictArmWave[sArm]
            dictExcel[sArm + '_FoldCnt']        = dictReadExcel['FoldCnt']        + dictArmFoldCnt[sArm]

        vExcel = pd.ExcelWriter(sDocFilePath)
        for sArm in self.dictArm.keys():
            dictTempExcel = {}
            dictTempExcel['Wavelength(nm)'] = dictExcel[sArm + '_Wavelength(nm)']
            dictTempExcel['Power(uW)']      = dictExcel[sArm + '_Power(uW)']
            dictTempExcel['FoldCnt']        = dictExcel[sArm + '_FoldCnt']
            vDataFrame = pd.DataFrame(dictTempExcel)
            vDataFrame = vDataFrame.sort_values(by='Wavelength(nm)', ascending=True)
            vDataFrame.to_excel(vExcel, sheet_name = sArm)
            dictExcel[sArm + '_Power(uW)']      = vDataFrame['Power(uW)'].tolist()
            dictExcel[sArm + '_Wavelength(nm)'] = vDataFrame['Wavelength(nm)'].tolist()

        plt.title(' Phase Curve ')
        plt.grid(True)
        plt.ylabel('Power(uW)')
        plt.xlabel('Wavelength(nm)')

        for sArm in self.dictArm.keys():
            dictSubExcel = \
            {
                'Fun' : [],
                'k'   : [],
                'b'   : [],
            }

            aWaveList  = dictExcel[sArm + '_Wavelength(nm)']
            aPowerList = dictExcel[sArm + '_Power(uW)']
            plt.plot(aWaveList,
                     aPowerList,
                     label = sArm)

            aResultList = np.polyfit(aWaveList, aPowerList, 1)
            dictSubExcel['Fun'].append('Y=%s*X+%s' % (('-%s' % abs(aResultList[0])
                                                       if aResultList[0]
                                                       else '%s' % abs(aResultList[0])),
                                                       ('-%s' % abs(aResultList[1])
                                                       if aResultList[1]
                                                       else '%s' % abs(aResultList[1]))))
            dictSubExcel['k'].append(aResultList[0])
            dictSubExcel['b'].append(aResultList[1])
            vDataFrame = pd.DataFrame(dictSubExcel)
            vDataFrame.to_excel(vExcel, sheet_name = sArm + '-Wave-Power', index = True)

        vExcel.close()

        # create Image folder
        sImageDirPath = self._logDir + 'image/' + 'phaseCurve/' + sTestStartTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)

        plt.legend()
        plt.savefig(sImageDirPath + 'Phase Curve' + '.png', dpi = 480)
        plt.close()

    def APL_BuildNewWave(self,
                         vWave : float,
                         vErrorExpected : float = 0.008,
                         bReFit : bool = True,
                         vLogLineStrCnt : int = 80,
                         bUpdatePhaseCurve : bool = True,
                         vScale : float = 0.75):
        'create new wavelength base on phase curve'
        """
        PARAMETERS:
            vWave(float)          : wavelength value(unit is nm);
            vErrorExpected(float) : error expected(unit is nm);
            bReFit(bool)          : True  = Re-fit curve when error is too large,
                                    False = Alarm when error is too large;
            vLogLineStrCnt(int)   : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')
        BOUNDARY = 25

        sDocFilePath = sDocDirPath + 'PhaseCurve.xlsx'

        dictArmFlodCnt = {}
        dictArmPower   = {}
        dictArmWave    = {}

        self.PrintfTitle(" Build Wavelength : %.04f nm " % vWave, vLogLineStrCnt)

        # init arm current
        for sArm in self.dictArm.keys():
            vDataFrame = pd.read_excel(sDocFilePath, sArm +'-Wave-Power')
            dictExcel  = vDataFrame.to_dict()
            vSlope     = list(dictExcel['k'].values())[0]
            vOffset    = list(dictExcel['b'].values())[0]
            vPower     = (vWave * vSlope + vOffset)
            vFoldCnt   = self.ARM_FlodPhasePeriod(sArm, vPower)
            if vFoldCnt != 0:
                vPower = self.ARM_GetPower(sArm)
                self.Printf("Fold %3s Power to %.08F uW(fold count : %d).\n"
                            % (sArm, vPower, vFoldCnt),
                            bHighlight = 'yellow')
            dictArmFlodCnt[sArm] = []
            dictArmFlodCnt[sArm].append(vFoldCnt)
            self.ARM_SetPower(sArm, vPower)
        print(self.FastWaveMenter.GetWavelength())
        while True:
            self.APL_APx_Align(vLogLineStrCount = vLogLineStrCnt)
            vCurrentWave = self.FastWaveMenter.GetWavelength()

            vWaveDelta = vWave - vCurrentWave
            sDesc = "Target Wavelength : %.04f, Current Wavelength : %.04f nm, error : %.04f nm(error Expected : %0.4f nm)." \
                     % (vWave, vCurrentWave, vWaveDelta, vErrorExpected)
            if abs(vWaveDelta) < vErrorExpected:
                self.Printf("%s\n" % sDesc, bHighlight = 'green')
                break
            elif abs(vWaveDelta) < (self.G_WAVE_VAL * BOUNDARY) and abs(vWaveDelta) > vErrorExpected:
                self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
                self.Printf("Wavelength exit error(less than %d G), compensate delta to eliminate.\n" % BOUNDARY,
                            bHighlight = 'yellow')

                # compensate wavelength delta
                for sArm in self.dictArm.keys():
                    vDataFrame  = pd.read_excel(sDocFilePath, sArm + '-Wave-Power')
                    dictExcel   = vDataFrame.to_dict()
                    vSlope      = list(dictExcel['k'].values())[0]
                    vPowerDelta = vWaveDelta * vSlope * vScale       # type value is 0.75
                    vPower      = self.ARM_GetPower(sArm)
                    vNewPower   = vPower + vPowerDelta
                    self.Printf("update %3s power to %.08f uW(compensate value : %.08f uW).\n"
                                % (sArm, vNewPower, vPowerDelta),
                                bHighlight = 'yellow')
                    self.ARM_SetPower(sArm, vNewPower)
            else:
                if bReFit:
                    bReFit = False
                    self.Printf("%s\n" % sDesc, bHighlight = 'red')
                    self.Printf("Wavelength exit error(greater than %d G), re-fit the curve.\n" % BOUNDARY,
                                bHighlight = 'red')

                    # re-fit curve
                    for sArm in self.dictArm.keys():
                        vDataFrame = pd.read_excel(sDocFilePath, sArm)
                        dictExcel  = vDataFrame.to_dict(orient='list')
                        vIndex     = -1
                        for vVal in dictExcel['Wavelength(nm)']:
                            vIndex += 1
                            if vVal >= vWave:
                                break

                        if vIndex == 0:
                            aXList = dictExcel['Wavelength(nm)'][0 : 2]
                            aYList = dictExcel['Power(uW)'][0 : 2]
                        elif vIndex == (len(dictExcel['Wavelength(nm)']) - 1):
                            aXList = dictExcel['Wavelength(nm)'][vIndex - 2 : ]
                            aYList = dictExcel['Power(uW)'][vIndex - 2 : ]
                        else:
                            vIndex = vIndex - 1
                            aXList = dictExcel['Wavelength(nm)'][vIndex : vIndex + 2]
                            aYList = dictExcel['Power(uW)'][vIndex : vIndex + 2]

                        aResult  = np.polyfit(aXList, aYList, 1)
                        vSlope   = aResult[0]
                        vOffset  = aResult[1]
                        vPower   = (vWave - dictExcel['Wavelength(nm)'][vIndex]) * vSlope + \
                                    dictExcel['Power(uW)'][vIndex]
                        vFoldCnt = self.ARM_FlodPhasePeriod(sArm, vPower, bForceRefersh = True)
                        vPower   = self.ARM_GetPower(sArm)
                        self.Printf("Fold %3s Power to %.08f uW(fold count : %d).\n"
                                        % (sArm, vPower, vFoldCnt),
                                        bHighlight = 'yellow')
                        dictArmFlodCnt[sArm] = []
                        dictArmFlodCnt[sArm].append(vFoldCnt)
                else:
                    self.Printf("Target Wavelength : %.04f nm, Current Wavelength : %.04f nm, error : %.04f nm.\n"
                                % (vWave, vCurrentWave, vWaveDelta),
                                bHighlight = 'red')
                    return False

        if bUpdatePhaseCurve:
            for sArm in self.dictArm.keys():
                vPhasePeriod       = self.ARM_GetPhasePeriod(sArm)
                vFoldCnt           = dictArmFlodCnt[sArm][0]
                dictArmPower[sArm] = []
                dictArmPower[sArm].append(self.ARM_GetPower(sArm) - vPhasePeriod * vFoldCnt)
                dictArmWave[sArm]  = []
                dictArmWave[sArm].append(vCurrentWave)

            self.APL_UpdatePhaseCurve(dictArmFlodCnt, dictArmPower, dictArmWave)

        return True

    def APL_OptimizePhaseCurve(self, vWaveInterval : float, vCount : int, vLogLineStrCnt : int = 80):
        'optimize phase curve though add points'
        """
        PARAMETERS:
            N/A
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sDocFilePath = sDocDirPath + 'PhaseCurve.xlsx'
        vDataFrame   = pd.read_excel(sDocFilePath, sheet_name = 'AP1')
        dictExcel    = vDataFrame.to_dict(orient='dict')

        if vWaveInterval < 0:
            vRawWave = min(dictExcel['Wavelength(nm)'].values())
        else:
            vRawWave = max(dictExcel['Wavelength(nm)'].values())

        for vLoop in range(1, vCount + 1, 1):
            dictArmFlodCnt = {}
            dictArmPower   = {}
            dictArmWave    = {}

            vTargetWave = round(vRawWave + vLoop * vWaveInterval * self.G_WAVE_VAL, 4)
            self.PrintfTitle("Target Wavelength : %.04f nm" % vTargetWave, vLogLineStrCnt)

            if False:
                if not (self.APL_BuildNewWave(vTargetWave, self.G_WAVE_VAL, False, vLogLineStrCnt)) :
                    raise Exception("Optimize phase curve fail!!!")
            else:
                # init arm current
                for sArm in self.dictArm.keys():
                    vDataFrame = pd.read_excel(sDocFilePath, sArm +'-Wave-Power')
                    dictExcel  = vDataFrame.to_dict()
                    vSlope     = list(dictExcel['k'].values())[0]
                    vOffset    = list(dictExcel['b'].values())[0]
                    vPower     = (vTargetWave * vSlope + vOffset)
                    vFoldCnt   = self.ARM_FlodPhasePeriod(sArm, vPower)
                    if vFoldCnt != 0:
                        vPower = self.ARM_GetPower(sArm)
                        self.Printf("Fold %3s Power to %.08F uW(fold count : %d).\n"
                                    % (sArm, vPower, vFoldCnt),
                                    bHighlight = 'yellow')
                    dictArmFlodCnt[sArm] = []
                    dictArmFlodCnt[sArm].append(vFoldCnt)
                    self.ARM_SetPower(sArm, vPower)
                self.APL_APx_Align(vLogLineStrCount = vLogLineStrCnt)
                vCurrentWave = self.FastWaveMenter.GetWavelength()

                for sArm in self.dictArm.keys():
                    vPhasePeriod       = self.ARM_GetPhasePeriod(sArm)
                    vFoldCnt           = dictArmFlodCnt[sArm][0]
                    dictArmPower[sArm] = []
                    dictArmPower[sArm].append(self.ARM_GetPower(sArm) - vPhasePeriod * vFoldCnt)
                    dictArmWave[sArm]  = []
                    dictArmWave[sArm].append(vCurrentWave)

                self.APL_UpdatePhaseCurve(dictArmFlodCnt, dictArmPower, dictArmWave)

    def APL_GetWaveLUT(self, sSheetName : str = 'Arm(before calibrate)'):
        'get wavelength LUT info'
        """
        PARAMETERS:
            sSheetName(str) : sheet name, 'Arm(before calibrate)'/'Arm(after calibrate)';
        RETURNS:
            wavelength dictionary.
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sDocFilePath = sDocDirPath + 'waveArmCurrent.xlsx'

        vDataFrame = pd.read_excel(sDocFilePath, sheet_name = sSheetName)
        dictWave   = vDataFrame.to_dict(orient='list')

        return dictWave

    def APL_UpdateWaveLUT(self, vWaveChannel : int, dictArmCurrent : dict, sSheetName : str = 'Arm(before calibrate)'):
        'update wavelength LUT info'
        """
        PARAMETERS:
            vWaveChannel(int)    : wavelength channel;
            dictArmCurrent(dict) : Arm current value dict;
            sSheetName(str)      : sheet name, Arm(before calibrate) or Arm(after calibrate);
        RETURNS:
            wavelength dictionary.
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sDocFilePath = sDocDirPath + 'waveArmCurrent.xlsx'

        vWorkBook  = openpyxl.load_workbook(sDocFilePath)
        vWorkSheet = vWorkBook[sSheetName]

        dictArmCol = \
        {
            'AP1' : 4,
            'AP2' : 5,
            'CP'  : 6,
            'AP4' : 7,
            'AP5' : 8,
            'AP6' : 9,
            'AP7' : 10,
            'AP8' : 11,
        }
        for sArm in self.dictArm.keys():
            vCell = vWorkSheet.cell(row = vWaveChannel + 1, column = dictArmCol[sArm])
            vCell.value = dictArmCurrent[sArm]

        vWorkBook.save(sDocFilePath)

class PROJECT_CMD(PSO, APL):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr = 0x000000A2, vWriteDelayMs = 2, sName = 'DUT-SFPx')

    def do_pi11211_reg_r(self, args):
        'pi11211_reg_r <page(hex)><addr(hex)><len(hex)> --- get PI11211 register value'

        # syntax check
        try:
            if len(args) == 3:
                vPage    = int(args[0], 16) & 0xFF
                vRegAddr = int(args[1], 16) & 0xFF
                vReadLen = int(args[2], 16) & 0xFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'PAGE    REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        aReadList = self.PI11211_REG_Read(vPage, vRegAddr, vReadLen)

        for vLoop in range(0, len(aReadList), 1):
            sDesc = '0x%02X' % (vPage)
            self.Printf("%s" % sDesc.ljust(8), bHighlight = False)

            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aReadList[vLoop]
            self.Printf("0x%04X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_pi11211_reg_w(self, args):
        'pi11211_reg_w <page(hex)><addr(hex)><data * n(hex)> --- write pi11211 register value'

        # syntax check
        try:
            if len(args) != 0:
                vPage      = int(args[0], 16) & 0xFF
                vRegAddr   = int(args[1], 16) & 0xFF
                aWriteList = args[2 : ]
                for vLoop in range(0, len(aWriteList), 1):
                    aWriteList[vLoop] = int(aWriteList[vLoop], 16) & 0xFFFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'PAGE    REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        self.PI11211_REG_Write(vPage, vRegAddr, aWriteList)

        for vLoop in range(0, len(aWriteList), 1):
            sDesc = '0x%02X' % (vPage)
            self.Printf("%s" % sDesc.ljust(8), bHighlight = False)

            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aWriteList[vLoop]
            self.Printf("0x%04X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_pi11211_idac_m(self, args):
        'pi11211_idac_m --- PI11211 IDAC monitor'

        # syntax check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')


        sDesc = 'Name        Channel    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        for sKey in self.dictPI11211IDAC.keys():
            self.Printf("%s" % sKey.ljust(12))

            vChannel = self.dictPI11211IDAC[sKey][0]
            self.Printf("%s" % str(vChannel).ljust(11))

            vVal = self.PI11211_IDAC_Read(vChannel)

            sDesc = '0x%04X' % vVal

            vVal = float(vVal / 2**self.PI11211_IDAC_Resoultion * self.PI11211_IDAC_IREF)

            sDesc += '/%.4f mA' % vVal

            self.Printf("%s\n" % sDesc)

    def do_pi11211_idac_r(self, args):
        'pi11211_idac_r <channel> --- read PI11211 IDAC value'

        # syntax check
        try:
            if len(args) == 1:
                vChannel = int(args[0])
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')


        sDesc = 'Name                  Channel    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        sName = list(self.dictPI11211ADC.keys())[vChannel]
        self.Printf("%s" % (sName.ljust(22)))

        self.Printf("%s" % str(vChannel).ljust(11))

        vVal = self.PI11211_IDAC_Read(vChannel)

        sDesc = '0x%04X' % vVal

        vVal = float(vVal / 2**self.PI11211_IDAC_Resoultion * self.PI11211_IDAC_IREF)

        sDesc += '/%.4f mA' % vVal

        self.Printf("%s\n" % sDesc)

    def do_pi11211_idac_w(self, args):
        'pi11211_idac_w <channel><val(hex)> --- write PI11211 IDAC value'

        # syntax check
        try:
            if len(args) == 2:
                vChannel = int(args[0])
                vVal     = int(args[1], 16) & 0xFFFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')


        sDesc = 'Name          Channel    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        self.Printf("%s" % list(self.dictPI11211IDAC.keys())[vChannel].ljust(14))

        self.Printf("%s" % str(vChannel).ljust(11))

        self.PI11211_IDAC_Write(vChannel, vVal)

        sDesc = '0x%04X' % vVal

        vVal = float(vVal / 2**self.PI11211_IDAC_Resoultion * self.PI11211_IDAC_IREF)

        sDesc += '/%.4f mA' % vVal

        self.Printf("%s\n" % sDesc)

    def do_pi11211_adc_m(self, args):
        'pi11211_adc_m --- PI11211 ADC monitor'

        # syntax check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'Name                  Channel    Value(integer part,filter fractional part)'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        for sKey in self.dictPI11211ADC.keys():
            self.Printf("%s" % sKey.ljust(22))

            vChannel = self.dictPI11211ADC[sKey][0]
            self.Printf("%s" % str(vChannel).ljust(11))

            # filter fractional part
            vADC = ReadBit(self.PI11211_ADC_Read(vChannel), 4, 12)

            sDesc = '0x%04X' % vADC

            # IDAC Current channel, Iiout = (ADC_OUT/2^12) * (FSR/0.75), FSR = 75mA
            if vChannel >= 8 and vChannel <= 15:
                vVal = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_IDAC_IREF)
                sDesc += '/%.4f mA' % vVal
            elif vChannel >= 0 and vChannel <= 7:    # IDAC Voltage channel, Viout = (ADC_OUT/2^12) * 5
                vVal   = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_IDAC_VREF)
                sDesc += '/%.4f mV' % vVal
            else:   # other channel Voltage sample, Vin = (ADC_OUT/2^12) * FSR, FSR = 2.5V/5V (default is 2.5V)
                vVal   = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_VREF)
                sDesc += '/%.4f mV' % vVal

            self.Printf("%s\n" % sDesc)

    def do_pi11211_adc_r(self, args):
        'pi11211_adc_r <channel> --- read PI11211 ADC value'

        # syntax check
        try:
            if len(args) == 1:
                vChannel = int(args[0])
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')


        sDesc = 'Name                  Channel    Value(integer part,filter fractional part)'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        self.Printf("%s" % list(self.dictPI11211ADC.keys())[vChannel].ljust(22))

        self.Printf("%s" % str(vChannel).ljust(11))

        vADC = ReadBit(self.PI11211_ADC_Read(vChannel), 4, 12)

        sDesc = '0x%04X' % vADC

        # IDAC Current channel, Iiout = (ADC_OUT/2^12) * (FSR/0.75), FSR = 75mA
        if vChannel >= 8 and vChannel <= 15:
            vVal = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_IDAC_IREF)
            sDesc += '/%.4f mA' % vVal
        elif vChannel >= 0 and vChannel <= 7:    # IDAC Voltage channel, Viout = (ADC_OUT/2^12) * 5
            vVal   = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_IDAC_VREF)
            sDesc += '/%.4f mV' % vVal
        else:   # other channel Voltage sample, Vin = (ADC_OUT/2^12) * FSR, FSR = 2.5V/5V (default is 2.5V)
            vVal   = float(vADC / 2**self.PI11211_ADC_Resoultion * self.PI11211_ADC_VREF)
            sDesc += '/%.4f mV' % vVal

        self.Printf("%s\n" % sDesc)

    def do_ux3463s_reg_r(self, args):
        'ux3463s_reg_r <addr(hex)><len(hex)> --- get UX3463S register value'

        # syntax check
        try:
            if len(args) == 2:
                vRegAddr = int(args[0], 16) & 0xFF
                vReadLen = int(args[1], 16) & 0xFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        aReadList = self.UX3463S_REG_Read(vRegAddr, vReadLen)

        for vLoop in range(0, len(aReadList), 1):
            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aReadList[vLoop]
            self.Printf("0x%02X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_ux3463s_reg_w(self, args):
        'ux3463s_reg_w <addr(hex)><data * n(hex)> --- write UX3463S register value'

        # syntax check
        try:
            if len(args) != 0:
                vRegAddr   = int(args[0], 16) & 0xFF
                aWriteList = args[1 : ]
                for vLoop in range(0, len(aWriteList), 1):
                    aWriteList[vLoop] = int(aWriteList[vLoop], 16) & 0xFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        self.UX3463S_REG_Write(vRegAddr, aWriteList)

        for vLoop in range(0, len(aWriteList), 1):
            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aWriteList[vLoop]
            self.Printf("0x%02X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_sgm41291_reg_r(self, args):
        'sgm41291_reg_r <addr(hex)><len(hex)> --- get SGM41291 register value'

        # syntax check
        try:
            if len(args) == 2:
                vRegAddr = int(args[0], 16) & 0xFF
                vReadLen = int(args[1], 16) & 0xFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        aReadList = self.SGM41291_REG_Read(vRegAddr, vReadLen)

        for vLoop in range(0, len(aReadList), 1):
            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aReadList[vLoop]
            self.Printf("0x%02X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_sgm41291_reg_w(self, args):
        'sgm41291_reg_w <addr(hex)><data * n(hex)> --- write SGM41291 register value'

        # syntax check
        try:
            if len(args) != 0:
                vRegAddr   = int(args[0], 16) & 0xFF
                aWriteList = args[1 : ]
                for vLoop in range(0, len(aWriteList), 1):
                    aWriteList[vLoop] = int(aWriteList[vLoop], 16) & 0xFF
            else:
                raise Exception()
        except:
            self.Printf('(Invalid Input Arguments)\n')

        sDesc = 'REG    Value'
        self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

        self.SGM41291_REG_Write(vRegAddr, aWriteList)

        for vLoop in range(0, len(aWriteList), 1):
            sDesc = '0x%02X' %(vRegAddr + vLoop)
            self.Printf("%s" % sDesc.ljust(7), bHighlight = False)

            vVal = aWriteList[vLoop]
            self.Printf("0x%02X\n" % vVal, bHighlight = 'yellow')

        self.Printf("\n")

    def do_scanArmIVP(self, args):
        'scanArmIVP --- scan Arm I-V-P curve'

        LOG_LINE_STR_COUNT = 100
        TITLE              = 'scanArmIVP'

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

        sPath = '%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                  self._fwId,
                                  self.GetVendorPN(),
                                  self.GetVendorSN())

        sFileDirPath = sPath + 'document/'
        sFilePath    =  sFileDirPath + 'I-V-P.xlsx'
        if not os.path.exists(sFileDirPath):
            os.makedirs(sFileDirPath)

        self.LogStart(TITLE)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)

        # create Current LUT
        aCurrentLUT = []
        for vLoop in range(1, int(self.ARM_CURRENT_MAX**2), 1):
            aCurrentLUT.append(math.sqrt(vLoop - 0.5))
            aCurrentLUT.append(math.sqrt(vLoop))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        sDesc = 'Setting SOA and Gain Current is 0 mA '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_GAIN_Set(0)
        self.DUT_SOA_Set(0)
        self.Printf(" Done.\n")

        dictIVExcel = {}
        dictIPExcel = {}

        # init all arm current to 0 mA
        sDesc = 'Initing all Arm(APx/CP) current to 0mA'
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        for sKey in self.dictPI11211IDAC.keys():
            self.PI11211_IDAC_Write(self.dictPI11211IDAC[sKey][0], 0)
        self.Printf(" Done.\n")

        # scan Arm I-V-P curve
        for sArm in self.dictArm.keys():
            sTitle = " Scan %s IV-Curve " % sArm
            self.PrintfTitle(sTitle, LOG_LINE_STR_COUNT)

            sDesc = 'IDAC    Current(mA)         Voltage(mV)         Power(mW)'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

            vFig,vAx1 = plt.subplots(figsize = (10, 8))
            plt.title(sArm)
            vAx1.set_xlabel('I')
            vAx2 = vAx1.twinx()
            vAx1.set_ylabel('V')
            vAx2.set_ylabel('P')
            vAx1.grid(True)
            vAx2.grid(True)
            plt.xticks(np.arange(self.ARM_CURRENT_MIN,
                                 self.ARM_CURRENT_MAX,
                                 float((self.ARM_CURRENT_MAX - self.ARM_CURRENT_MIN)/10.0)))

            for vCurrent in aCurrentLUT:
                vDAC = self.PI11211_IDAC_CurrentToDAC(vCurrent)
                self.Printf("%s" % str(vDAC).ljust(8))

                self.ARM_SetCurrent(sArm, vCurrent)
                if sArm == list(self.dictArm.keys())[0]:
                    dictIVExcel['IDAC'] = [] if 'IDAC' not in dictIVExcel.keys() \
                                        else dictIVExcel['IDAC']
                    dictIVExcel['IDAC'].append(vDAC)

                    dictIPExcel['IDAC'] = [] if 'IDAC' not in dictIPExcel.keys() \
                                        else dictIPExcel['IDAC']
                    dictIPExcel['IDAC'].append(vDAC)
                else:
                    pass

                # get current value
                sCurrent = '%.8f' % vCurrent
                self.Printf("%s" % sCurrent.ljust(20))
                if sArm == list(self.dictArm.keys())[0]:
                    dictIVExcel['Current(mA)'] = [] if 'Current(mA)' not in dictIVExcel.keys() \
                                               else dictIVExcel['Current(mA)']
                    dictIVExcel['Current(mA)'].append(vCurrent)

                    dictIPExcel['Current(mA)'] = [] if 'Current(mA)' not in dictIPExcel.keys() \
                                               else dictIPExcel['Current(mA)']
                    dictIPExcel['Current(mA)'].append(vCurrent)
                else:
                    pass

                # get voltage value
                vVoltage = self.ARM_GetVoltage(sArm)
                sVoltage = '%.8f' % vVoltage
                self.Printf("%s" % sVoltage.ljust(20))
                dictIVExcel[sArm + '_Voltage(mV)'] = [] if (sArm + '_Voltage(mV)') not in dictIVExcel.keys() \
                                                     else dictIVExcel[sArm + '_Voltage(mV)']
                dictIVExcel[sArm + '_Voltage(mV)'].append(vVoltage)

                # get power value
                vPower = vCurrent * vVoltage
                sPower = '%.8f' % vPower
                self.Printf("%s\n" % sPower.ljust(17))
                dictIPExcel[sArm + '_Power(uW)'] = [] if (sArm + '_Power(uW)') not in dictIPExcel.keys() \
                                                   else dictIPExcel[sArm + '_Power(uW)']
                dictIPExcel[sArm + '_Power(uW)'].append(vPower)

            # set APx/CP current to 0 mA
            sDesc = 'Setting %s current to 0mA when scan over ' % sArm
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.ARM_SetCurrent(sArm, 0)
            self.Printf(" Done.\n")

            vAx1.plot(dictIVExcel['Current(mA)'],
                      dictIVExcel[sArm + '_Voltage(mV)'],
                      color = 'b',
                      label = 'IV')

            vAx2.plot(dictIPExcel['Current(mA)'],
                      dictIPExcel[sArm + '_Power(uW)'],
                      color = 'orange',
                      label = 'IP')

            vFig.legend()

            # create Image folder
            sImageDirPath = self._logDir + 'image/' + '/IV/' + sTestStartTime + '/'
            if not os.path.exists(sImageDirPath):
                os.makedirs(sImageDirPath)

            plt.savefig(sImageDirPath + sArm + '.png')
            plt.close()

        vFile = pd.ExcelWriter(sFilePath)
        vDataFrame = pd.DataFrame(dictIVExcel)
        vDataFrame.to_excel(vFile, sheet_name = 'IV', index = False)
        vDataFrame = pd.DataFrame(dictIPExcel)
        vDataFrame.to_excel(vFile, sheet_name = 'IP', index = False)
        vFile.close()

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_calPhasePeriod(self, args):
        'calPhasePeriod --- calibrate Phase Period'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calPhasePeriod'
        PEAK_NUM           = 3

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

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vPowerMin  = float(self.ReadLine("Arm(APx/CP) scan Power Min value(unit is mW)  : ", bHighlight = 'yellow'))
        vPowerMax  = float(self.ReadLine("Arm(APx/CP) scan Power Max value(unit is mW)  : ", bHighlight = 'yellow'))
        vPowerStep = 0.05 # unit is mW

        # uiit change(mW->uW)
        vPowerMin  = vPowerMin * 1000
        vPowerMax  = vPowerMax * 1000
        vPowerStep = vPowerStep * 1000

        self.PrintfTitle(" Calculate Phase Period ", LOG_LINE_STR_COUNT)

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        sDesc = 'Setting SOA and Gain Current is small current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_GAIN_Set(self.GAIN_SMALL_CURRENT)
        self.DUT_SOA_Set(self.SOA_SMALL_CURRENT)
        self.Printf(" Done.\n")

        dictPowerMpdExcel = {}

        # init all arm current to 0 mA
        sDesc = 'Initing all Arm(APx/CP) current to 0mA'
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        for sKey in self.dictPI11211IDAC.keys():
            self.PI11211_IDAC_Write(self.dictPI11211IDAC[sKey][0], 0)
        self.Printf(" Done.\n")

        # scan Arm Power-Mpd curve
        for sArm in self.dictArm.keys():
            sTitle = " Scan %s PowerMpd-Curve " % sArm
            self.PrintfTitle(sTitle, LOG_LINE_STR_COUNT)

            sDesc = 'IDAC    Current(mA)         Power(mW)        TXPWR/MPD_ADC'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

            vPower = vPowerMin - vPowerStep
            while vPower < vPowerMax:
                vPower = vPower + vPowerStep
                if vPower >= vPowerMax:
                    vPower = vPowerMax
                self.ARM_SetPower(sArm, vPower)

                vDAC = self.PI11211_IDAC_Read(self.dictArm[sArm])
                self.Printf("%s" % str(vDAC).ljust(8))

                if sArm == list(self.dictArm.keys())[0]:
                    dictPowerMpdExcel['IDAC'] = [] if 'IDAC' not in dictPowerMpdExcel.keys() \
                                        else dictPowerMpdExcel['IDAC']
                    dictPowerMpdExcel['IDAC'].append(vDAC)
                else:
                    pass

                # get current value
                vCurrent = self.PI11211_IDAC_DACToCurrent(vDAC)
                sCurrent = '%.8f' % vCurrent
                self.Printf("%s" % sCurrent.ljust(20))
                if sArm == list(self.dictArm.keys())[0]:
                    dictPowerMpdExcel['Current(mA)'] = [] if 'Current(mA)' not in dictPowerMpdExcel.keys() \
                                               else dictPowerMpdExcel['Current(mA)']
                    dictPowerMpdExcel['Current(mA)'].append(vCurrent)
                else:
                    pass

                # get power value
                self.Printf("%s" % str(round(vPower, 4)).ljust(17))
                dictPowerMpdExcel[sArm + '_Power(uW)'] = [] if (sArm + '_Power(uW)') not in dictPowerMpdExcel.keys() \
                                                   else dictPowerMpdExcel[sArm + '_Power(uW)']
                dictPowerMpdExcel[sArm + '_Power(uW)'].append(vPower)

                # get TXPWR/MPD ADC
                vMpd = self.DUT_MPD_Read()
                self.Printf("%d\n" % vMpd)
                dictPowerMpdExcel[sArm + '_TXPWR/MPD_ADC'] = [] if (sArm + '_TXPWR/MPD_ADC') not in dictPowerMpdExcel.keys() \
                                                       else dictPowerMpdExcel[sArm + '_TXPWR/MPD_ADC']
                dictPowerMpdExcel[sArm + '_TXPWR/MPD_ADC'].append(vMpd)

            plt.subplots(figsize = (10, 8))
            plt.title(sArm)
            plt.xlabel('Power(uW)')
            plt.ylabel('TXPWR/MPD_ADC')
            plt.grid(True)
            vPowerMin  = min(dictPowerMpdExcel[sArm + '_Power(uW)'])
            vPowerMax  = max(dictPowerMpdExcel[sArm + '_Power(uW)'])
            plt.xticks(np.arange(float(vPowerMin),
                                 float(vPowerMax + 100.0),
                                 float((vPowerMax - vPowerMin)/10.0)))
            plt.plot(dictPowerMpdExcel[sArm + '_Power(uW)'],
                     dictPowerMpdExcel[sArm + '_TXPWR/MPD_ADC'],
                     label = 'Power-TXPWR/MPD_ADC')

            # create Image folder
            sImageDirPath = self._logDir + 'image/' + '/PowerMPD/' + sTestStartTime + '/'
            if not os.path.exists(sImageDirPath):
                os.makedirs(sImageDirPath)

            plt.savefig(sImageDirPath + sArm + '.png')
            plt.close()

            # set APx/CP current to 0 mA
            sDesc = 'Setting %s current to 0mA when scan over ' % sArm
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.PI11211_IDAC_Write(self.dictArmAdcChannel['V_' + sArm], 0)
            time.sleep(5)
            self.Printf(" Done.\n")

        # create document folder
        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocPath = sDocDirPath + 'Power-MPD.xlsx'
        vExcel   = pd.ExcelWriter(sDocPath)
        for sArm in self.dictArm.keys():
            dictTempExcel = {}
            dictTempExcel['IDAC']                  = dictPowerMpdExcel['IDAC']
            dictTempExcel['Current(mA)']           = dictPowerMpdExcel['Current(mA)']
            dictTempExcel[sArm + '_Power(uW)']     = dictPowerMpdExcel[sArm + '_Power(uW)']
            dictTempExcel[sArm + '_TXPWR/MPD_ADC'] = dictPowerMpdExcel[sArm + '_TXPWR/MPD_ADC']

            vDataFrame = pd.DataFrame(dictTempExcel)
            vDataFrame.to_excel(vExcel, sheet_name = sArm, index = False)
        vExcel.close()

        dictPhasePeriod = {}

        for sArm in self.dictArm.keys():
            dictPhasePeriod[sArm + '(mW)'] = []
            vDataFrame  = pd.read_excel(sDocPath, sheet_name = sArm)
            dictExcel  = vDataFrame.to_dict()
            aPowerList = (list(dictExcel[sArm + '_Power(uW)'].values()))
            aMpdList   = (list(dictExcel[sArm + '_TXPWR/MPD_ADC'].values()))

            if aPowerList[0] == aPowerList[1]:
                aPowerList = aPowerList[1 : ]
                aMpdList   = aMpdList[1 : ]

            # interpolation method
            vTck          = splrep(aPowerList, aMpdList)
            aNewPowerList = np.arange(vPowerMin, vPowerMax, 50)   # unit is uW
            aNewMpdList   = splev(aNewPowerList, vTck)
            aNewPowerList = aNewPowerList / 1000.0 # uW->mW
            aNewPowerList = list(savgol_filter(aNewPowerList, 11, 2)) # smooth handle

            aXList = []

            for vLoop in range(0, len(aNewPowerList) - 1, 1):
                aXList.append(-aNewPowerList[vLoop])
            aXList += aNewPowerList
            aXList  = sorted(aXList, reverse = True)

            aYList = aNewMpdList - np.mean(aNewMpdList)

            # calculate ACF
            aACFList = np.correlate(aYList, aYList, 'full')
            aACFList = aACFList / np.max(aACFList)  # normalization processing

            # get peak point
            aPeakIndexList = find_peaks(aACFList)[0]

            dictPeak = {}
            for vIndex in aPeakIndexList:
                dictPeak[vIndex] = aACFList[vIndex]
            aIndexList = sorted(dictPeak.items(), key=lambda x: x[1], reverse = True)[0 : PEAK_NUM]

            plt.plot(aXList, aACFList)
            aPhasePeriodIndexList = []
            for vLoop in range(0, len(aIndexList), 1):
                vIndex = aIndexList[vLoop][0]
                if vLoop != 0 and abs(aXList[vIndex]) < 1:
                    continue
                aPhasePeriodIndexList.append(vIndex)
                plt.axvline(aXList[vIndex], color = 'green')

            # create Image folder
            sImageDirPath = self._logDir + 'image/phasePeriod/' + sTestStartTime + '/'
            if not os.path.exists(sImageDirPath):
                os.makedirs(sImageDirPath)

            plt.savefig(sImageDirPath + sArm + '.png')
            plt.close()

            vPower = (abs(aXList[aPhasePeriodIndexList[0]] - aXList[aPhasePeriodIndexList[1]]) + \
                      abs(aXList[aPhasePeriodIndexList[0]] - aXList[aPhasePeriodIndexList[2]])) / 2.0

            if 1.5 < vPower < 2.5:
                vPower = vPower * 2
            elif vPower > 2.5 and vPower < 5.0:
                vPower = vPower
            else:
                raise Exception('%s Phase Period(%f mW) is too small!!!' % (sArm, vPower))

            self.Printf("%3s Arm Phase Period is %.8f mW.\n" % (sArm, vPower), bHighlight = 'yellow')
            dictPhasePeriod[sArm + '(mW)'].append(vPower)

        vDataFrame = pd.DataFrame(dictPhasePeriod)
        vDataFrame.to_excel(sDocDirPath + 'PhasePeriod' + '.xlsx')

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        vDataFrame = pd.DataFrame(dictPhasePeriod)
        vDataFrame.to_excel(sDocDirPath + sTestStartTime + '.xlsx')

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_psoSearchWave(self, args):
        'psoSearchWave --- search wavelength base on PSO'

        LOG_LINE_STR_COUNT = 120
        TITLE              = 'psoSearchWave'
        CP_INIT_POWER      = 5250   # unit is uW
        TARGET_WAVE        = 1550

        PSO_PARTICLE       = 30
        PSO_MIN            = [8,  8,  8,  8,  8,  8,  8]     # current min value, unit is mA
        PSO_MAX            = [12, 12, 12, 12, 12, 12, 12]    # current max value, unit is mA
        PSO_MAX_ITER       = 50
        PSO_DIEM           = 7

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

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannel = int(self.ReadLine("Wave channel : ", bHighlight = 'yellow'))

        self.PrintfTitle(" PSO Serach Wavelength ", LOG_LINE_STR_COUNT)

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        sDesc = 'Setting SOA and Gain Current is small current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_GAIN_Set(self.GAIN_SMALL_CURRENT)
        self.DUT_SOA_Set(self.SOA_SMALL_CURRENT)
        self.Printf(" Done.\n")

        # arm init current base on ori-chip
        dictInitArmCurrent = \
        {
            # APx default current is 10mA, CP default power is 5.25 mW
            'AP1' : 9.46,
            'AP2' : 10.47,
            'CP'  : 'NA',
            'AP4' : 10.64,
            'AP5' : 8.65,
            'AP6' : 11.22,
            'AP7' : 12.28,
            'AP8' : 10.27,
        }
        dictInitArmCurrent['CP'] = self.ARM_CalCurrentBaseOnPower('CP', CP_INIT_POWER)

        sDesc = 'Set CP Current to %f mA(init value)' % dictInitArmCurrent['CP']
        self.Printf("%s\n" % sDesc)
        self.PI11211_IDAC_Write(self.dictArm['CP'],
                                self.PI11211_IDAC_CurrentToDAC(dictInitArmCurrent['CP']))
        del dictInitArmCurrent['CP']
        aInitAPxCurrentList = list(dictInitArmCurrent.values())

        sDesc    = '%s' % ('Init PSO'.center(LOG_LINE_STR_COUNT))
        sDesc   += '\n'
        sSubDesc = 'Particle : %d  Min : %d  Max : %d  Max Iterations : %d  Dimensionality : %d' \
                 % (PSO_PARTICLE, PSO_MIN[0], PSO_MAX[1], PSO_MAX_ITER, PSO_DIEM)
        sDesc   += '%s' % sSubDesc.center(LOG_LINE_STR_COUNT)

        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self._PSO_Init(self.Instrument_FastWaveMeter_GetWave,
                       self.ARM_APx_Set,
                       PSO_PARTICLE,
                       PSO_MIN,
                       PSO_MAX,
                       PSO_MAX_ITER,
                       PSO_DIEM,
                       aInitAPxCurrentList,
                       True)

        while True:
            self._PSO_Init(self.Instrument_FastWaveMeter_GetWave,
                           self.ARM_APx_Set,
                           PSO_PARTICLE,
                           PSO_MIN,
                           PSO_MAX,
                           PSO_MAX_ITER,
                           PSO_DIEM,
                           aInitAPxCurrentList,
                           True)

            dictExcel = self._PSO_Optimization(TARGET_WAVE, 2.0)
            for sArm in self.dictArm.keys():
                vPower = self.ARM_GetPower(sArm)
                self.ARM_FlodPhasePeriod(sArm, vPower, bForceRefersh = True)
            self.APL_APx_Align(vLogLineStrCount = LOG_LINE_STR_COUNT)

            vWave = self.FastWaveMenter.GetWavelength()
            if abs(vWave - TARGET_WAVE) < 3.0:
                break
            else:
                self.Printf("Wavelenth error(%f nm) when align over, continue.\n" % vWave,
                             bHighlight = 'yellow')

        sDocDirPath = self._logDir + 'document/pso/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)
        sDocFilePath = sDocDirPath + 'PSO.xlsx'
        vExcel = pd.ExcelWriter(sDocFilePath)
        for sSheet in dictExcel.keys():
            vDataFrame = pd.DataFrame(dictExcel[sSheet])
            vDataFrame.to_excel(vExcel, sheet_name = sSheet, index = False)

        dictGolbalPosition = {}

        for sArm in self.dictArm.keys():
            dictGolbalPosition[sArm] = self.PI11211_IDAC_Read(self.dictArm[sArm])

        dictGolbalPosition['Result/Wave'] = self.dictPSO['GlobalBestResult']
        vDataFrame = pd.DataFrame(dictGolbalPosition, index=[1])
        vDataFrame.to_excel(vExcel, sheet_name = 'Result', index=True)
        vExcel.close()

        for sArm in self.dictArm.keys():
            vDAC = self.PI11211_IDAC_Read(self.dictArm[sArm])
            self.DUT_UpdateWaveArmLUT(sArm, vWaveChannel, vDAC)

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_scanCP(self, args):
        'scanCP --- scan CP curve'
        
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanCP'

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
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))

        self.PrintfTitle(" Scan CP ", LOG_LINE_STR_COUNT)

        dictWave = self.APL_GetWaveLUT('Arm(after calibrate)')

        if self.WAVE_CH_NUM == 96:
            aWaveList = dictWave['Wavelength'][1 : 97]
        else:
            aWaveList = dictWave['Wavelength']

        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd + 1 , 1):
            if vWaveChannel == vWaveChannelStart:
                self.DUT_SwitchWaveChannel(vWaveChannel - 1 if vWaveChannel != 1 else 2)
            self.DUT_SwitchWaveChannel(vWaveChannel)
            self.PrintfTitle(" Scan %d Wavelength Channel CP(%.04f nm)"
                            % (vWaveChannel, aWaveList[vWaveChannel - 1]),
                            LOG_LINE_STR_COUNT)

            self.APL_CP_ScanOverlapping(0.15,
                                        vLogLineStrCnt = LOG_LINE_STR_COUNT,
                                        sImageName     = str(vWaveChannel),
                                        sTestTime      = sTestStartTime)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_createPhaseCurve(self, args):
        'createPhaseCurve --- create Phase Curve'

        LOG_LINE_STR_COUNT = 160
        TITLE              = 'createPhaseCurve'

        dictArmDP = \
        {
            'AP4' : 217.3,  # unit is uW
            'AP2' : 156.6,
            'AP6' : 221.9,
            'AP5' : 218.6,
            'CP'  : 400,
            'AP1' : 103.4,
            'AP7' : 210.4,
            'AP8' : 87,
        }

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
        vWaveChannel  = int(self.ReadLine("Wave channel : ", bHighlight = 'yellow'))
        vCreatePoint  = int(self.ReadLine("Create point : ", bHighlight = 'yellow'))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        # resotre wavelength
        self.DUT_SwitchWaveChannel(vWaveChannel - 1 if vWaveChannel != 1 else 2)
        self.DUT_SwitchWaveChannel(vWaveChannel)

        self.PrintfTitle("Create Phase Curve", LOG_LINE_STR_COUNT)

        dictInitPhase = {}
        dictPhase     = {}

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sSubTitle = '               '
        for sArm in self.dictArm.keys():
            sSubTitle += '%s'  % sArm.ljust(13)
        self.Printf("%s\n" % sSubTitle, bHighlight = 'yellow')

        self.Printf("%s" % 'Current(mA)'.ljust(15), bHighlight = 'yellow')
        for sArm in self.dictArm.keys():
            vCurrent = self.ARM_GetCurrent(sArm)
            sCurrent = '%.08f' % vCurrent
            self.Printf("%s"   % sCurrent.ljust(13))
        self.Printf("\n")

        self.Printf("%s" % 'Power(uW)'.ljust(15), bHighlight = 'yellow')
        for sArm in self.dictArm.keys():
            vPower       = self.ARM_GetPower(sArm)
            sPower       = '%.04f' % vPower
            dictPhase[sArm + '_Power(uW)'] = []
            dictPhase[sArm + '_FlodCnt']   = []
            self.Printf("%s" % sPower.ljust(13))
        self.Printf("\n")

        self.Printf("%s" % 'Wavelength(nm)'.ljust(15), bHighlight = 'yellow')
        vWave = self.FastWaveMenter.GetWavelength()
        self.Printf("%f\n" % vWave)
        dictPhase['Wavelength(nm)'] = []

        for vPoint in range(1, vCreatePoint + 1, 1):
            sDesc = ' Create Point : %d ' % vPoint
            self.Printf("%s\n" % sDesc.center(LOG_LINE_STR_COUNT, '='), bHighlight = 'cyan')

            for sArm in self.dictArm.keys():
                if vPoint == 1:
                    vNewPower = self.ARM_GetPower(sArm) + dictArmDP[sArm]
                else:
                    vNewPower = (dictPhase[sArm + '_Power(uW)'][-1]) + dictArmDP[sArm]

                self.ARM_SetPower(sArm, vNewPower)
                sDesc = 'Set %3s Power to %f uW.' % (sArm, vNewPower)
                self.Printf("%s\n" % sDesc)
            # bAdd = False if bAdd else True

            self.APL_APx_Align(vLogLineStrCount = LOG_LINE_STR_COUNT)

            self.Printf("%s\n" % sSubTitle, bHighlight = 'yellow')
            self.Printf("%s" % 'Current(mA)'.ljust(15), bHighlight = 'yellow')
            for sArm in self.dictArm.keys():
                vCurrent = self.ARM_GetCurrent(sArm)
                sCurrent = '%.08f' % vCurrent
                self.Printf("%s" % sCurrent.ljust(13))
            self.Printf("\n")

            self.Printf("%s" % 'Power(uW)'.ljust(15), bHighlight = 'yellow')
            for sArm in self.dictArm.keys():
                vPower   = self.ARM_GetPower(sArm)
                sPower   = '%.04f' % vPower
                dictPhase[sArm + '_Power(uW)'].append(vPower)
                dictPhase[sArm + '_FlodCnt'].append(0)
                self.Printf("%s" % sPower.ljust(13))
            self.Printf("\n")

            # get wavelength
            self.Printf("%s" % 'Wavelength(nm)'.ljust(15), bHighlight = 'yellow')
            vWave = self.FastWaveMenter.GetWavelength()
            self.Printf("%f\n" % vWave)
            dictPhase['Wavelength(nm)'].append(vWave)

        sPath  = sDocDirPath + 'PhaseCurve.xlsx'
        vExcel = pd.ExcelWriter(sPath)

        for sArm in self.dictArm.keys():
            dictTempExcel = {'Wavelength(nm)' : [], 'Power(uW)' : [], 'FoldCnt' : []}
            dictTempExcel['Power(uW)']      = dictPhase[sArm + '_Power(uW)']
            dictTempExcel['Wavelength(nm)'] = dictPhase['Wavelength(nm)']
            dictTempExcel['FoldCnt']        = dictPhase[sArm + '_FlodCnt']
            vDataFrame = pd.DataFrame(dictTempExcel)
            vDataFrame = vDataFrame.sort_values(by='Wavelength(nm)', ascending=True)
            vDataFrame.to_excel(vExcel, sheet_name = sArm, index = False)

        plt.title(' Phase Curve ')
        plt.grid(True)
        plt.ylabel('Power(uW)')
        plt.xlabel('Wavelength(nm)')
        for sArm in self.dictArm.keys():
            plt.plot(dictPhase['Wavelength(nm)'],
                     dictPhase[sArm + '_Power(uW)'],
                     label = sArm)
            dictExcel = \
            {
                'Fun' : [],
                'k'   : [],
                'b'   : [],
            }
            aResultList = np.polyfit(dictPhase['Wavelength(nm)'],
                                     dictPhase[sArm + '_Power(uW)'],
                                     1)
            dictExcel['Fun'].append('Y=%s*X%s' %  (('-%s' % abs(aResultList[0])
                                                    if aResultList[0]
                                                    else '%s' % abs(aResultList[0])),
                                                    ('-%s' % abs(aResultList[1])
                                                    if aResultList[1]
                                                    else '%s' % abs(aResultList[1]))))
            dictExcel['k'].append(aResultList[0])
            dictExcel['b'].append(aResultList[1])
            vDataFrame = pd.DataFrame(dictExcel)
            vDataFrame.to_excel(vExcel, sheet_name = sArm + '-Wave-Power', index = True)

        vExcel.close()

        # create Image folder
        sImageDirPath = self._logDir + 'image/' + 'phaseCurve/' + sTestStartTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)

        plt.legend()
        plt.savefig(sImageDirPath + 'Phase Curve' + '.png', dpi = 480)
        plt.close()

        self.PrintfTitle(" Optimization Curve (10G -> 50G) ", LOG_LINE_STR_COUNT)
        self.APL_OptimizePhaseCurve(10, 5, LOG_LINE_STR_COUNT)

        self.PrintfTitle(" Optimization Curve (-10G -> -50G) ", LOG_LINE_STR_COUNT)
        self.APL_OptimizePhaseCurve(-10, 5, LOG_LINE_STR_COUNT)

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_buildWave(self, args):
        'buildWave --- build new wavelength channel'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'buildWave'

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

        self.LogStart(TITLE)

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vInit2MinWaveChannel = int(self.ReadLine("Init to Min wavelength channel(1-100) : ", bHighlight = 'yellow'))
        vInit2MaxWaveChannel = int(self.ReadLine("Init to Max wavelength channel(1-100) : ", bHighlight = 'yellow'))
        vMinWaveChannel      = int(self.ReadLine("Wavelength min channel(1-100)         : ", bHighlight = 'yellow'))
        vMaxWaveChannel      = int(self.ReadLine("Wavelength max channel(1-100)         : ", bHighlight = 'yellow'))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        dictWave = self.APL_GetWaveLUT()

        dictBuildWave = {'Min' : vInit2MinWaveChannel, 'Max' : vInit2MaxWaveChannel}
        dictArmCurrent = {}

        for vChannel in [vInit2MinWaveChannel, vInit2MaxWaveChannel]:
            vWave = dictWave['Wavelength'][vChannel - 1]
            self.PrintfTitle(" Build Init Wavelength(%02f nm), channel : %d "
                            % (vWave, vChannel), LOG_LINE_STR_COUNT)
            bPass = self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT)
            if not bPass:
                vWave = (vWave - 25 * self.G_WAVE_VAL) if vChannel == vInit2MaxWaveChannel \
                        else (vWave + 25 * self.G_WAVE_VAL)
                if not self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT):
                    raise Exception("Build wavelength channel %d fail!!!" % vChannel)
                if not self.APL_BuildNewWave(dictWave['Wavelength'][vChannel - 1],
                                             vLogLineStrCnt = LOG_LINE_STR_COUNT):
                    raise Exception("Build wavelength channel %d fail!!!" % vChannel)

            for sArm in self.dictArm.keys():
                dictArmCurrent[sArm] = self.ARM_GetCurrent(sArm)

            self.APL_UpdateWaveLUT(vChannel, dictArmCurrent)

        while dictBuildWave['Min'] != vMinWaveChannel or dictBuildWave['Max'] != vMaxWaveChannel:
            if dictBuildWave['Max'] != vMaxWaveChannel:
                dictBuildWave['Max'] = dictBuildWave['Max'] + 1
                vWave                = dictWave['Wavelength'][dictBuildWave['Max'] - 1]
                vWaveChannel         = dictWave['Wave Channel'][dictBuildWave['Max'] - 1]
                self.PrintfTitle(" Build Wavelength(Init->Max) : %.2f nm, channel : %d "
                                % (vWave, vWaveChannel)
                                ,LOG_LINE_STR_COUNT)

                bPass = self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT)
                if not bPass:
                    vWave = (vWave - 25 * self.G_WAVE_VAL)
                    if not self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT):
                        raise Exception("Build wavelength channel %d fail!!!" % vWaveChannel)
                    vWave = (vWave + 25 * self.G_WAVE_VAL)
                    if not self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT):
                        raise Exception("Build wavelength channel %d fail!!!" % vWaveChannel)

                for sArm in self.dictArm.keys():
                    dictArmCurrent[sArm] = self.ARM_GetCurrent(sArm)

                self.APL_UpdateWaveLUT(vWaveChannel, dictArmCurrent)

            if dictBuildWave['Min'] != vMinWaveChannel:
                dictBuildWave['Min'] = dictBuildWave['Min'] - 1
                vWave                = dictWave['Wavelength'][dictBuildWave['Min'] - 1]
                vWaveChannel         = dictWave['Wave Channel'][dictBuildWave['Min'] - 1]
                self.PrintfTitle(" Build Wavelength(Init->Min) : %.2f nm, channel : %d "
                                % (vWave, vWaveChannel)
                                ,LOG_LINE_STR_COUNT)
                bPass = self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT)
                if not bPass:
                    vWave = (vWave + 25 * self.G_WAVE_VAL)
                    if not self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT):
                        raise Exception("Build wavelength channel %d fail!!!" % vWaveChannel)
                    vWave = (vWave - 25 * self.G_WAVE_VAL)
                    if not self.APL_BuildNewWave(vWave, vLogLineStrCnt = LOG_LINE_STR_COUNT):
                        raise Exception("Build wavelength channel %d fail!!!" % vWaveChannel)

                for sArm in self.dictArm.keys():
                    dictArmCurrent[sArm] = self.ARM_GetCurrent(sArm)

                self.APL_UpdateWaveLUT(vWaveChannel, dictArmCurrent)

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT -6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_calWave(self, args):
        'calWave --- calibrate Wavelength for eliminate samll current and big current difference'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'calWave'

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

        self.LogStart(TITLE)

        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))
        vErrorExpected    = float(self.ReadLine("Wavelenth Error Expeceted(unit is nm) : ",
                                                 bHighlight = 'yellow'))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        dictWave = self.APL_GetWaveLUT()

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                           'document')

        sDocFilePath = sDocDirPath + 'PhaseCurve.xlsx'

        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd + 1 , 1):
            for sArm in self.dictArm.keys():
                vCurrent = dictWave['I_' + sArm][vWaveChannel - 1]
                self.ARM_SetCurrent(sArm, 0)
                self.ARM_SetCurrent(sArm, vCurrent)
            time.sleep(0.1)
            dictExcel = \
            {
                'TargetWave(nm)' : [],
                'SetWave(nm)'    : [],
                'CurrentWave(nm)': [],
                'Error(nm)'      : [],
            }

            self.PrintfTitle(" Calibrate %d Wavelength Channel(%f nm)"
                            % (vWaveChannel, dictWave['Wavelength'][vWaveChannel - 1]),
                            LOG_LINE_STR_COUNT)

            vSetWave = dictWave['Wavelength'][vWaveChannel - 1]
            while True:
                sDesc = 'Setting SOA and Gain Current is big current '
                self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
                self.DUT_GAIN_Set(self.GAIN_BIG_CURRENT)
                self.DUT_SOA_Set(self.SOA_BIG_CURRENT)
                self.Printf(" Done.\n")

                # check raw CP point area
                sDesc = 'IDAC         Wavelength(nm)'
                self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

                vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
                self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
                vPreWave = self.FastWaveMenter.GetWavelength()
                self.Printf("%f\n" % (vPreWave))

                # set IDAC to max value
                vDACMax = self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX)
                self.PI11211_IDAC_Write(self.dictArm['CP'], vDACMax)
                self.Printf("%s" % (str(vDACMax) + '(Max)').ljust(13))
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                self.Printf("%f\n" % (vCurrentWave))

                # set IDAC to raw value
                self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC)
                self.Printf("%s" % (str(vRawDAC) + '(Raw)').ljust(13))
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                vMax2MinWave = vCurrentWave
                self.Printf("%f\n" % (vCurrentWave))

                if ((vPreWave - vCurrentWave) >= 0.1):
                    bMin2Maxline = True
                    self.Printf("Raw CP postion is in Min to Max Line.\n", bHighlight = 'yellow')
                else:
                    bMin2Maxline = False
                    self.Printf("Raw CP postion is in Max to Min Line.\n", bHighlight = 'yellow')

                sArea,vCPCalFoldCnt = self.APL_CP_Cal(0.5, bUpdateLUT = False)

                sDesc = 'TargetWave(nm)  SetWave(nm)  CurrentWave(nm)  Error(nm)  ErrorExpeceted(nm)  Result(Pass/Fail)'
                self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

                # get target wavelength
                vTargetWave = dictWave['Wavelength'][vWaveChannel - 1]
                self.Printf("%s" % str(vTargetWave).ljust(16))
                dictExcel['TargetWave(nm)'].append(vTargetWave)

                # get small current wavelength
                sSetWave = '%.04f' % vSetWave
                self.Printf("%s" % sSetWave.ljust(13))
                dictExcel['SetWave(nm)'].append(vSetWave)

                # get current wavelength
                vCurrentWave = round(self.FastWaveMenter.GetWavelength(), 4)
                self.Printf("%s" % str(vCurrentWave).ljust(17))
                dictExcel['CurrentWave(nm)'].append(vCurrentWave)

                # get wavelength error
                vError = round(vTargetWave - vCurrentWave, 4)
                self.Printf("%s" % str(vError).ljust(11))
                dictExcel['Error(nm)'].append(vError)

                self.Printf("%s" % str(vErrorExpected).ljust(20))

                if abs(vError) < vErrorExpected:
                    bPass = True
                    self.Printf("Pass\n", bHighlight = 'green')

                    # save data to excel
                    sFileDocDirPath = self._logDir + 'document/calWave/' + sTestStartTime + '/'
                    if not os.path.exists(sFileDocDirPath):
                        os.makedirs(sFileDocDirPath)
                    sExcelPath = sFileDocDirPath + str(vWaveChannel) + '.xlsx'
                    vDataFrame = pd.DataFrame(dictExcel)
                    vDataFrame.to_excel(sExcelPath, index = False)
                else:
                    bPass = False
                    self.Printf("Fail\n", bHighlight = 'red')

                if bPass:
                    dictArmCurrent = {}
                    for sArm in self.dictArm.keys():
                        dictArmCurrent[sArm] = self.ARM_GetCurrent(sArm)

                    self.APL_UpdateWaveLUT(vWaveChannel, dictArmCurrent, 'Arm(after calibrate)')
                    break
                else:
                    self.Printf("Error too large, need re-calibrate in small current mode.\n",
                                bHighlight = 'yellow')

                    if bMin2Maxline == True:
                        vSetWave = vSetWave + (vCurrentWave - vMax2MinWave) * 0.5
                    else:
                        vSetWave = vSetWave + vError * 0.75
                    if not self.APL_BuildNewWave(vSetWave,
                                                 vErrorExpected = 0.008,
                                                 vLogLineStrCnt = LOG_LINE_STR_COUNT,
                                                 bReFit = True,
                                                 bUpdatePhaseCurve = False):
                        raise Exception("Build Wavelength fail!!!")

                    vSetWave = self.FastWaveMenter.GetWavelength()


        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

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

        sFilePath = self._logDir + sTestStartTime + '.xlsx'

        self.LogStart(TITLE)

        sDesc = ' Config Related Instrument '
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))
        vErrorExpected    = float(self.ReadLine("Wavelenth Error Expeceted(unit is nm) : ", bHighlight = 'yellow'))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        self.DUT_GAIN_Set(self.GAIN_BIG_CURRENT)
        self.DUT_SOA_Set(self.SOA_BIG_CURRENT)

        self.ReadLine("Note : compensate wavelength after calibrate Wavelength done(please press Enter to continue)!!!",
                      bHighlight = 'yellow')

        dictWave = self.APL_GetWaveLUT('Arm(after calibrate)')
        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd+1 , 1):
            for sArm in self.dictArm.keys():
                vCurrent = dictWave['I_' + sArm][vWaveChannel - 1]
                self.ARM_SetCurrent(sArm, 0)
                self.ARM_SetCurrent(sArm, vCurrent)
            time.sleep(1)

            vCurrentCPIDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])
            vRawCPIDAC     = vCurrentCPIDAC
            vTargetWave    = dictWave['Wavelength'][vWaveChannel - 1]
            self.PrintfTitle(" Compensate %d Wavelength Channel(%f nm)"
                            % (vWaveChannel, vTargetWave), LOG_LINE_STR_COUNT)

            sSubTitle = 'WaveChannel    Frequency(THz)    TargetWave(nm)    CurrentWave(nm)  Error    CP_DAC'
            self.Printf("%s\n" % sSubTitle, bHighlight = 'cyan')

            while True:
                self.Printf("%s" % str(vWaveChannel).ljust(15))

                # get frequency
                vFreq = dictWave['Frequency'][vWaveChannel - 1]
                self.Printf("%s" % str(vFreq).ljust(18))

                # get ideal wavelength
                self.Printf("%s" % str(vTargetWave).ljust(18))

                # get current wavelength
                vCurrentWave = self.FastWaveMenter.GetWavelength()
                self.Printf("%s" % str(vCurrentWave).ljust(17))

                # get wavelength error
                vError = round(vTargetWave - vCurrentWave, 4)
                self.Printf("%s" % str(vError).ljust(9))

                # get current CP DAC
                self.Printf("%s\n" % str(vCurrentCPIDAC))

                if abs(vError) < abs(vErrorExpected):
                    dictCurrent = {}
                    for sArm in self.dictArm.keys():
                        dictCurrent[sArm] = self.ARM_GetCurrent(sArm)
                    self.APL_UpdateWaveLUT(vWaveChannel, dictCurrent, 'Arm(after calibrate)')
                    self.Printf("CP VDAC compensate value : %d\n" % (vCurrentCPIDAC - vRawCPIDAC))
                    break
                else:
                    vCurrentCPIDAC = (vCurrentCPIDAC - COMPENSATE_STEP) \
                                     if (vError < 0) \
                                     else (vCurrentCPIDAC + COMPENSATE_STEP)
                    self.PI11211_IDAC_Write(self.dictArm['CP'], 0)
                    self.PI11211_IDAC_Write(self.dictArm['CP'], vCurrentCPIDAC)

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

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
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))

        bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
        bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
        bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

        sDesc = 'Closing APC/BIAS/SOA LUT '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  False)
        self.DUT_LUT_SetEN('BIAS', False)
        self.DUT_LUT_SetEN('SOA',  False)
        self.Printf(" Done.\n")

        vRawAPC  = self.UX3463S_APC_Get()
        vRawBIAS = self.UX3463S_BIAS_Get()
        vRawSOA  = self.SGM41291_ILD_Get()

        dictWave = self.APL_GetWaveLUT()

        dictExcel = \
        {
            'Channel'         : [],
            'TargetWave(nm)'  : [],
            'CurrentWave(nm)' : [],
            'Delta(nm)'       : [],
        }

        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd + 1 , 1):
            for sArm in self.dictArm.keys():
                vCurrent = dictWave['I_' + sArm][vWaveChannel - 1]
                self.ARM_SetCurrent(sArm, vCurrent)

            self.PrintfTitle(" Calibrate %d Wavelength Channel CP(%.04f nm)"
                            % (vWaveChannel, dictWave['Wavelength'][vWaveChannel - 1]),
                            LOG_LINE_STR_COUNT)

            sArea,vCPCalFoldCnt = self.APL_CP_Cal(0.5, bUpdateLUT = False)
            vCurrentWave        = round(self.FastWaveMenter.GetWavelength(), 4)

            sDesc = 'Channel  TargetWave(nm)  CurrentWave(nm)    Delta(nm)'
            self.Printf("%s\n" % sDesc, bHighlight = 'cyan')

            dictExcel['Channel'].append(vWaveChannel)
            self.Printf("%s" % str(vWaveChannel).ljust(9))

            # get target wavelength
            vTargetWave = dictWave['Wavelength'][vWaveChannel - 1]
            dictExcel['TargetWave(nm)'].append(vTargetWave)
            self.Printf("%s" % str(vTargetWave).ljust(16))

            # get current wavelength
            vCurrentWave = round(self.FastWaveMenter.GetWavelength(), 4)
            dictExcel['CurrentWave(nm)'].append(vCurrentWave)
            self.Printf("%s" % str(vCurrentWave).ljust(19))

            # get wavelenth delta
            vDeltaWave = round(vTargetWave - vCurrentWave, 4)
            dictExcel['Delta(nm)'].append(vDeltaWave)
            self.Printf("%s\n" % str(vDeltaWave))

            dictArmCurrent = {}
            for sArm in self.dictArm.keys():
                dictArmCurrent[sArm] = self.ARM_GetCurrent(sArm)

            vWaveChannel = dictWave['Wave Channel'][vWaveChannel - 1]
            self.APL_UpdateWaveLUT(vWaveChannel, dictArmCurrent, 'Arm(after calibrate)')

        # save data to excel
        sFileDocDirPath = self._logDir + 'document/calCP/' + sTestTime + '/'
        if not os.path.exists(sFileDocDirPath):
            os.makedirs(sFileDocDirPath)
        sExcelPath = sFileDocDirPath + 'calCP.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sExcelPath, index = False)

        sDesc = 'Restoring APC/BIAS/SOA Current '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.UX3463S_APC_Set(vRawAPC)
        self.UX3463S_BIAS_Set(vRawBIAS)
        self.SGM41291_ILD_Set(vRawSOA)
        self.Printf(" Done.\n")

        sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
        self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
        self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
        self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
        self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
        self.Printf(" Done.\n")

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_checkWave(self, args):
        'checkWave --- checkWave'

        LOG_LINE_STR_COUNT    = 100
        TITLE                 = 'checkWave'
        CHECK_MODE_BEFORE_CAL = 0
        CHECK_MODE_AFTER_CAL  = 1
        CHECK_MODE_CHANNEL    = 2
        WAVE_CHANNEL_START    = 1
        WAVE_CHANNEL_END      = 100
        vError_list = []

        dictCheckMode = \
        {
            CHECK_MODE_BEFORE_CAL : 'Arm(before calibrate)',
            CHECK_MODE_AFTER_CAL  : 'Arm(after calibrate)',
            CHECK_MODE_CHANNEL    : 'Channel',
        }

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
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))
        vErrorExpected    = float(self.ReadLine("Wavelenth Error Expeceted(unit is nm) : ", bHighlight = 'yellow'))
        vMode             = int(self.ReadLine("check Mode, 0 = Before Calibrate, 1 = After Calibrate, 2 = swtich channel: ",
                            bHighlight = 'yellow'))

        if vMode not in dictCheckMode.keys():
            raise Exception("Mode error!")

        if vMode != CHECK_MODE_CHANNEL:
            bRawApcLutEN  = self.DUT_LUT_GetStatus('APC')
            bRawBiasLutEN = self.DUT_LUT_GetStatus('BIAS')
            bRawSoaLutEN  = self.DUT_LUT_GetStatus('SOA')

            sDesc = 'Closing APC/BIAS/SOA LUT '
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.DUT_LUT_SetEN('APC',  False)
            self.DUT_LUT_SetEN('BIAS', False)
            self.DUT_LUT_SetEN('SOA',  False)
            self.Printf(" Done.\n")

            vRawAPC  = self.UX3463S_APC_Get()
            vRawBIAS = self.UX3463S_BIAS_Get()
            vRawSOA  = self.SGM41291_ILD_Get()

        if vMode != CHECK_MODE_CHANNEL:
            dictWave = self.APL_GetWaveLUT(dictCheckMode[vMode])
        else:
            dictWave = self.APL_GetWaveLUT()

        if vMode == CHECK_MODE_BEFORE_CAL:
            self.DUT_GAIN_Set(self.GAIN_SMALL_CURRENT)
            self.DUT_SOA_Set(self.SOA_SMALL_CURRENT)
        elif vMode == CHECK_MODE_AFTER_CAL:
            self.DUT_GAIN_Set(self.GAIN_BIG_CURRENT)
            self.DUT_SOA_Set(self.SOA_BIG_CURRENT)

        dictExcel = \
        {
            'WaveChannel'       : [],
            'Frequency(THz)'    : [],
            'TXPWR'             : [],
            'LDTEMP'            : [],
            'TEC_VDAC'          : [],
            'IdealWave(nm)'     : [],
            'CurrentWave(nm)'   : [],
            'Error'             : [],
            'Result(Pass/Fail)' : [],
        }

        sSubTitle = 'WaveChannel    Frequency(THz)    TXPWR    LDTEMP  TEC_VDAC  IdealWave(nm)    CurrentWave(nm)    Error    Result(Pass/Fail)'
        self.Printf("%s\n" % sSubTitle, bHighlight = 'cyan')

        bPass = True
        vErrorMaxChannel = 1
        vErrorMinChannel = 1
        vErrorMax        = 0
        vErrorMin        = 2000
        STEP = 0
        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd+1 , 1):
            STEP = STEP + 1

            

            if vMode == CHECK_MODE_CHANNEL:
                self.DUT_SwitchWaveChannel(vWaveChannel)
            else:
                for sArm in self.dictArm.keys():
                    vCurrent = dictWave['I_' + sArm][vWaveChannel - 1]
                    self.ARM_SetCurrent(sArm, 0)
                    self.ARM_SetCurrent(sArm, vCurrent)
                time.sleep(0.1)

            dictExcel['WaveChannel'].append(vWaveChannel)
            self.Printf("%s" % str(vWaveChannel).ljust(15))

            # get frequency
            if vMode == CHECK_MODE_CHANNEL:
                if self.WAVE_CH_NUM == 100:
                    vFreq = dictWave['Frequency'][vWaveChannel - 1]
                else:
                    vFreq = dictWave['Frequency'][vWaveChannel - 1]
            else:
                vFreq = dictWave['Frequency'][vWaveChannel - 1]
            dictExcel['Frequency(THz)'].append(vFreq)
            self.Printf("%s" % str(vFreq).ljust(18))

            # get TXPWR
            vTXPWR = round(self.FastWaveMenter.GetPower(), 2)
            dictExcel['TXPWR'].append(vTXPWR)
            self.Printf("%s" % str(vTXPWR).ljust(9))

            # get LDTEMP
            vLDTEMP = round(self.DUT_GetDDM()['LDTEMP'], 2)
            dictExcel['LDTEMP'].append(vLDTEMP)
            self.Printf("%s" % str(vLDTEMP).ljust(8))

            # get TEC_VDAC
            vVDAC = self.DUT_TEC_VDAC_Read()
            dictExcel['TEC_VDAC'].append(vVDAC)
            self.Printf("%s" % str(vVDAC).ljust(10))

            # get ideal wavelength
            if vMode == CHECK_MODE_CHANNEL:
                if self.WAVE_CH_NUM == 100:
                    vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]
                else:
                    vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]
            else:
                vIdealWave = dictWave['Wavelength'][vWaveChannel - 1]
            vIdealWave = round(self.LIGHT_SPEED / (vFreq * 1000), 4)
            dictExcel['IdealWave(nm)'].append(vIdealWave)
            self.Printf("%s" % str(vIdealWave).ljust(17))

            # get current wavelength
            vTime = 0 
            self.SwitchPage(0xC0)
            vLockStatus = self.Read(0xD8,1)
            while  (vLockStatus == 2):
                vLockStatus = self.Read(0xD8,1)
                time.sleep(0.2)
                vTime = vTime + 1
                
            if   vLockStatus  == 1 :
                self.Printf("LOCK  ")
            else:
                sLockStatus = "UnLock"
                self.Printf("UnLock" ) #判断锁定！！！！！！
            
            if STEP == 1:
                time.sleep(1)


            vCurrentWave = self.FastWaveMenter.GetWavelength()
            dictExcel['CurrentWave(nm)'].append(vCurrentWave)           
            self.Printf("%s" % str(vCurrentWave).ljust(19))

            # get wavelength error
            vError = round(vIdealWave - vCurrentWave, 3)
            vError_list.append(vError)
            median_error = statistics.median(vError_list)
            
            dictExcel['Error'].append(vError)
            self.Printf("%s" % str(vError).ljust(9))

            if abs(vError) >= abs(vErrorExpected):
                bPass = False
                self.Printf("Fail", bHighlight = 'red')
                dictExcel['Result(Pass/Fail)'].append('Fail')
            else:
                self.Printf("Pass", bHighlight = 'green')
                dictExcel['Result(Pass/Fail)'].append('Pass')
            self.Printf("\n")

            if   vWaveChannel  == vWaveChannelStart:
                vErrorMaxChannel = vWaveChannelStart
                vErrorMinChannel = vWaveChannelStart
                vErrorMax        = vError
                vErrorMin        = vError
            else:
                if  vError  > vErrorMax:
                    vErrorMax = vError
                    vErrorMaxChannel = vWaveChannel
                if vError  < vErrorMin:
                    vErrorMin = vError
                    vErrorMinChannel = vWaveChannel
            vMedian = vErrorMin + (vErrorMax -  vErrorMin) / 2

            # over program when press ESC
            if self._vt.ReadKey() == '\x1B':    #ESC
                break

        # create document folder
        sDocDirPath = self._logDir + 'document/' + sTestStartTime + '/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocDirPath + 'checkWave.xlsx')

        self.Printf("Error Max channel is %d, error is %f\n" % (vErrorMaxChannel, vErrorMax))
        self.Printf("Error Min channel is %d, error is %f\n" % (vErrorMinChannel, vErrorMin))
        self.Printf("中位数:{}\n" .format(median_error))
        self.Printf("最大+最小/2:{}\n" .format(vMedian))

        # plot image
        sImageDirPath = self._logDir + 'image/' + sTestStartTime + '/'
        if not os.path.exists(sImageDirPath):
            os.makedirs(sImageDirPath)
        sImagePath = sImageDirPath + 'Wavelength Error.png'

        plt.title(' Channel Wavelength Error')
        plt.xlabel('Channel')
        plt.ylabel('Error(nm)')
        plt.plot(dictExcel['WaveChannel'], dictExcel['Error'], 'b-', label = 'Error')
        plt.axhline(y = 0.02,  color = 'r', linestyle = '-')
        plt.axhline(y = -0.02, color = 'r', linestyle = '-')
        plt.axhline(y = vErrorMax, color = 'y', linestyle = '-')
        plt.axvline(x = vErrorMaxChannel, color = 'y', linestyle = '-')
        plt.text(max(dictExcel['WaveChannel']) * 1, vErrorMax,
                 'Max:' + str(vErrorMax),
                 color='y', va='center')
        plt.text(vErrorMaxChannel, -0.019,
                 'Channel:' + str(vErrorMaxChannel),
                 color='y', va='center')
        plt.axhline(y = vErrorMin, color = 'g', linestyle = '-')
        plt.axvline(x = vErrorMinChannel, color = 'y', linestyle = '-')
        plt.text(max(dictExcel['WaveChannel']) * 1, vErrorMin,
                 'Min:' + str(vErrorMin),
                color='g', va='center')
        plt.text(vErrorMinChannel, -0.019,
                 'Channel:' + str(vErrorMinChannel),
                 color='g', va='center')
        plt.grid(True)
        plt.legend()
        plt.savefig(sImagePath)
        plt.close()

        self.PrintfResult(bPass, LOG_LINE_STR_COUNT)

        if vMode!= CHECK_MODE_CHANNEL:
            sDesc = 'Restoring APC/BIAS/SOA Current '
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.UX3463S_APC_Set(vRawAPC)
            self.UX3463S_BIAS_Set(vRawBIAS)
            self.SGM41291_ILD_Set(vRawSOA)
            self.Printf(" Done.\n")

            sDesc = 'Restoring raw APC/BIAS/SOA LUT status '
            self.Printf("%s" % sDesc.ljust(LOG_LINE_STR_COUNT - 6, '.'))
            self.DUT_LUT_SetEN('APC',  bRawApcLutEN)
            self.DUT_LUT_SetEN('BIAS', bRawBiasLutEN)
            self.DUT_LUT_SetEN('SOA',  bRawSoaLutEN)
            self.Printf(" Done.\n")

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

        vVDACMin  = (int(vCurrentMin  * HEAT_RES / (1 + 6.8 / 5.1) / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))
        vVDACMax  = (int(vCurrentMax  * HEAT_RES / (1 + 6.8 / 5.1) / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))
        vVDACStep = (int(vCurrentStep * HEAT_RES / (1 + 6.8 / 5.1) / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))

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
                vCurrent = float(vVCC * (1 + 6.8 / 5.1) / HEAT_RES)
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

            # set HEAT VDAC to 0
            self.Printf("Set HEAT%s VDAC to 0.\n" % vHeatChannel, bHighlight = 'yellow')
            func(0)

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
            vFig.legend()
            plt.savefig(sImageDirPath + 'HEAT' + str(vHeatChannel) + '.png')
            plt.close()

            vDataFrameExcel = pd.DataFrame(dictExcel)
            vDataFrameExcel.to_excel(vExcel, sheet_name = 'HEAT' + str(vHeatChannel), index=False)

        vExcel.close()
        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_monitorTXOPM(self, args):
        'monitorTXOPM --- monitorTXOPM'
       
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'monitorTXOPM'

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

        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.TXOPM_Init('TXOPM', 1550, LOG_LINE_STR_COUNT)

        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vInterval = float(self.ReadLine("Interval(second) : ", bHighlight = 'yellow'))

        self.PrintfTitle('Monitor TXOPM', LOG_LINE_STR_COUNT)

        sDesc = 'Time(s)             TXPWR(dBm)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        dictExcel = {'Time' : [], 'TXPWR' : []}

        while True:
            vTime = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
            self.Printf("%s" % vTime.ljust(20))
            dictExcel['Time'].append(vTime)

            vTXPWR = round(self.TXOPM_GetPower(0), 4)
            self.Printf("%s\n" % str(vTXPWR).ljust(14))
            dictExcel['TXPWR'].append(vTXPWR)

            time.sleep(vInterval)

            if self._vt.ReadKey() == '\x1B':    #ESC
                break

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'TXPWR_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_importWaveLUT(self, args):
        'importWaveLUT --- import wavelength LUT'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'importWaveLUT'
        CHANNEL_START      = 1
        CHANNEL_END        = 100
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

        for vChannel in range(CHANNEL_START, CHANNEL_END + 1, 1):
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

    def do_scanWave(self, args):
        'scanWave --- scan Wavelength after change TEC Temperature'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanWave'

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
        vTecStart = float(self.ReadLine("TEC Start Temperature(degree C) : ", bHighlight = 'yellow'))
        vTecEnd   = float(self.ReadLine("TEC End Temperature(degree C)   : ", bHighlight = 'yellow'))
        vTecStep  = float(self.ReadLine("TEC Step Temperature(degree C)  : ", bHighlight = 'yellow'))
        vScanCnt  = int(self.ReadLine("scan point : ", bHighlight = 'yellow'))

        # init soucre meter
        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)
        sDesc = 'Init Source Meter(MPD1) '.ljust(LOG_LINE_STR_COUNT - 6, '.')
        self.Printf("%s" % sDesc)
        self.SourceMeterMPD1 = SourceMeter(sName = 'MPD1')
        self.Printf(" Done.\n")
        sDesc = 'Init Source Meter(MPD2) '.ljust(LOG_LINE_STR_COUNT - 6, '.')
        self.Printf("%s" % sDesc)
        self.SourceMeterMPD2 = SourceMeter(sName = 'MPD2')
        self.Printf(" Done.\n")
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')

        self.PrintfTitle(" Scan Wave ", LOG_LINE_STR_COUNT)

        sDesc = 'TEC(C)    Wavelength(nm)    MPD1(uA)       MPD2(uA)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        dictExcel = \
        {
            'TEC(C)'         : [],
            'Wavelength(nm)' : [],
            'MPD1(uA)'       : [],
            'MPD2(uA)'       : [],
        }

        vTecVal = vTecStart - vTecStep
        while (vTecVal != vTecEnd):
            vTecVal += vTecStep
            vTecVal  = vTecEnd if (vTecVal > vTecEnd) else vTecVal

            # set TEC temperature
            self.DUT_SetTEC(vTecVal)
            time.sleep(1)

            # wait TEC steady
            vPreADC  = self.DUT_TEC_ADC_Read()
            vLockCnt = 0
            while 1:
                time.sleep(0.1)
                vCurrentADC = self.DUT_TEC_ADC_Read()
                if abs(vPreADC - vCurrentADC) < 3:
                    vLockCnt += 1
                vPreADC = vCurrentADC

                if vLockCnt == 8:
                    break

            for vLoop in range(0, vScanCnt, 1):
                self.Printf("%s" % str(round(vTecVal, 2)).ljust(10))
                dictExcel['TEC(C)'].append(round(vTecVal, 2))

                # get wavelength
                vWavelength = self.FastWaveMenter.GetWavelength()
                self.Printf("%s" % str(vWavelength).ljust(18))
                dictExcel['Wavelength(nm)'].append(vWavelength)

                # get MPD1
                vMPD1 = round(self.SourceMeterMPD1.GetImeasure(), 2)  # unit is uA
                self.Printf("%s" % str(vMPD1).ljust(15))
                dictExcel['MPD1(uA)'].append(vMPD1)

                # get MPD2
                vMPD2 = round(self.SourceMeterMPD2.GetImeasure(), 2)  # unit is uA
                self.Printf("%s\n" % str(vMPD2).ljust(15))
                dictExcel['MPD2(uA)'].append(vMPD2)

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'scanWave_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_scanMPD(self, args):
        'scanMPD --- scan MPD'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'scanMPD'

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
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vInterval = float(self.ReadLine("Interval(second) : ", bHighlight = 'yellow'))

        # init soucre meter
        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)
        sDesc = 'Init Source Meter(MPD) '.ljust(LOG_LINE_STR_COUNT - 6, '.')
        self.Printf("%s" % sDesc)
        self.SourceMeter = SourceMeter(sName = 'MPD')
        self.Printf(" Done.\n")
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')

        self.PrintfTitle(" Scan MPD ", LOG_LINE_STR_COUNT)

        sDesc = 'Time(s)             MPD(uA)'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        dictExcel = {'Time' : [], 'MPD(uA)' : []}

        while True:
            vTime = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
            self.Printf("%s" % vTime.ljust(20))
            dictExcel['Time'].append(vTime)

            vMPD = round(self.SourceMeter.GetImeasure(), 4)
            self.Printf("%s\n" % str(vMPD).ljust(14))
            dictExcel['MPD(uA)'].append(vMPD)

            time.sleep(vInterval)

            if self._vt.ReadKey() == '\x1B':    #ESC
                break

        # create doc folder
        sDocDirPath = self._logDir + 'document/'
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)

        sDocFilePath = sDocDirPath + 'scanMPD_' + sTestStartTime + '.xlsx'
        DataFrame = pd.DataFrame(dictExcel)
        DataFrame.to_excel(sDocFilePath)

        self.PrintfDone(LOG_LINE_STR_COUNT)

        self.LogEnd()

    def do_lockWave(self, args):
        'lockWave --- lock wavelength'
        
        LOG_LINE_STR_COUNT = 80
        TITLE              = 'lockWave'
        LOCK_CNT           = 8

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
        vTargetR       = float(self.ReadLine("Target R       : ", bHighlight = 'yellow'))
        vErrorExpected = float(self.ReadLine("Error Expected : ", bHighlight = 'yellow'))

        # init soucre meter
        sDesc = 'Config Related Instrument'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        self.Instrument_FastWaveMeter_Init('FASTWAVELENGTHMETER', LOG_LINE_STR_COUNT)
        sDesc = 'Init Source Meter(MPD1) '.ljust(LOG_LINE_STR_COUNT - 6, '.')
        self.Printf("%s" % sDesc)
        self.SourceMeterMPD1 = SourceMeter(sName = 'MPD1')
        self.Printf(" Done.\n")
        sDesc = 'Init Source Meter(MPD2) '.ljust(LOG_LINE_STR_COUNT - 6, '.')
        self.Printf("%s" % sDesc)
        self.SourceMeterMPD2 = SourceMeter(sName = 'MPD2')
        self.Printf(" Done.\n")
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')
        bDesc = self.ReadLine("Make Sure Source Meter Init Done.", bHighlight = 'yellow')

        self.PrintfTitle("Lock Wave", LOG_LINE_STR_COUNT)

        dictExcel = \
        {
            'TEC(C)'        : [],
            'TEC_DAC'       : [],
            'TargetR'       : [],
            'Wavelength(nm)': [],
            'MPD1(uA)'      : [],
            'MPD2(uA)'      : [],
            'R(MPD1/MPD2)'  : [],
            'Error'         : [],
            'ErrorExpected' : [],
        }

        sDesc = 'TEC(C)  TEC_DAC  TargetR     Wavelength(nm)  MPD1(uA)      MPD2(uA)      R(MPD1/MPD2)    CurrentError     ErrorExpected'
        self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        vLockCnt = 0
        while True:
            # get current TEC TEMP
            vTosaTEMP = round(self.GetDDM()['LDTEMP'], 2)
            self.Printf("%s" % str(vTosaTEMP).ljust(8))
            dictExcel['TEC(C)'].append(vTosaTEMP)

            # get TEC current VDAC
            vDAC = self.DUT_TEC_VDAC_Read()
            self.Printf("%s" % str(vDAC).ljust(9))
            dictExcel['TEC_DAC'].append(vDAC)

            self.Printf("%s" % str(vTargetR).ljust(12))
            dictExcel['TargetR'].append(vDAC)

            # get wavelength
            vWave = self.FastWaveMenter.GetWavelength()
            self.Printf("%s" % str(vWave).ljust(16))
            dictExcel['Wavelength(nm)'].append(vWave)

            # get MPD1
            vMPD1 = round(self.SourceMeterMPD1.GetImeasure(), 2)
            self.Printf("%s" % str(vMPD1).ljust(14))
            dictExcel['MPD1(uA)'].append(vMPD1)

            # get MPD2
            vMPD2 = round(self.SourceMeterMPD2.GetImeasure(), 2)
            self.Printf("%s" % str(vMPD2).ljust(14))
            dictExcel['MPD2(uA)'].append(vMPD2)

            # get current R value
            vCurrentR = round(vMPD1/vMPD2, 4)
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
                    vSetDAC = vDAC + 1
                else:
                    vSetDAC = vDAC - 1

                self.DUT_TEC_VDAC_Write(vSetDAC)
                time.sleep(0.2)

            if vLockCnt == LOCK_CNT:
                pass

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

    def do_setMzm(self, args):
        'setMzm --- set MZM'

        LOG_LINE_STR_COUNT    = 80
        TITLE                 = 'setMzm'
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

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        vTopArmCurrent = float(self.ReadLine("Top    HEAT Arm Current value(unit is mA) : ",  bHighlight = 'yellow'))
        vBotArmCurrent = float(self.ReadLine("Bottom HEAT Arm Current value(unit is mA) : ",  bHighlight = 'yellow'))

        if vTopArmCurrent > 30 or vBotArmCurrent > 30:
            raise Exception("HEAT Arm Current value just support 0 ~ 30 mA!!!")

        # calculate vtop and vbot arm vdac value
        vTopArmVDAC = (int(vTopArmCurrent  * HEAT_RES / (1 + 6.8 / 5.1) / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))
        vBotArmVDAC = (int(vBotArmCurrent  * HEAT_RES / (1 + 6.8 / 5.1) / HEAT_VDAC_VREF * (2**HEAT_VDAC_Resoulation - 1)))

        self.DUT_HEAT1_VDAC_Write(vTopArmVDAC)
        self.DUT_HEAT2_VDAC_Write(vBotArmVDAC)

        sDesc = 'Arm       Current(mA)    VDAC'
        self.Printf("%s\n"   % sDesc, bHighlight = 'yellow')
        self.Printf("%s"   % 'TOP HEAT'.ljust(10))
        self.Printf("%s"   % str(vTopArmCurrent).ljust(15))
        self.Printf("%s\n" % str(vTopArmVDAC).ljust(15))
        self.Printf("%s"   % 'BOT HEAT'.ljust(10))
        self.Printf("%s"   % str(vBotArmCurrent).ljust(15))
        self.Printf("%s\n" % str(vBotArmVDAC).ljust(15))

    def do_importWaveByORI(self, args):
        'importWaveByORI --- import wavelength LUT by ORI'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'importWaveByORI'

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

        # get related configuration parameter
        sDesc = 'Get Related Configuration Parameter'
        self.PrintfTitle(sDesc, LOG_LINE_STR_COUNT)
        sCurrentLUTPath = self.ReadLine("Current LUT Path : ", bHighlight = 'yellow')

        dfExcel = pd.read_csv(sCurrentLUTPath)
        dfExcel = dfExcel.sort_values(by='Freqtable', ascending=True)

        if self.WAVE_CH_NUM == 96:
            vIndex = 0
        elif self.WAVE_CH_NUM == 100:
            vIndex = 0
        else:
            raise Exception("wavelength channel number just support 96 or 100!!!")

        for vChannel in range(1, 97, 1):
            sDesc = ' Wavelength Channel %d ' % vChannel
            self.Printf("%s\n" % sDesc.center(LOG_LINE_STR_COUNT, '='), bHighlight = 'yellow')
            for sArm in self.dictArm.keys():
                sColName     = 'ImA_' + sArm
                aCurrentList = dfExcel[sColName].tolist()
                vCurrent     = aCurrentList[vIndex]
                vVal         = self.PI11211_IDAC_CurrentToDAC(vCurrent)
                sCurrent = '{:03.08f}'.format(vCurrent)
                self.Printf("Update %3s current to %s mA(0x%04X).\n" % (sArm, sCurrent.ljust(11), vVal))
                self.DUT_UpdateWaveArmLUT(sArm, vChannel, vVal)
            vIndex  += 1

        self.PrintfDone(LOG_LINE_STR_COUNT)
        self.LogEnd()

    def do_apx_algin(self, args):
        'apx_algin'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'apx_algin'
        dictExcel = \
        {    
            'channel': [],
            'AP4'    : [],
            'AP2'    : [],
            'AP6'    : [],
            'AP5'    : [],
            'CP'     : [],
            'AP1'    : [],
            'AP7'    : [],
            'AP8'    : [],
        }

        # syntax check
        try:
            if len(args) == 0:
                pass
        except:
            self.Printf('(Invalid Input Arguments)\n')
        
        vWaveChannelStart = int(self.ReadLine("Wavelength Channel Start : ", bHighlight = 'yellow'))
        vWaveChannelEnd   = int(self.ReadLine("Wavelength Channel End   : ", bHighlight = 'yellow'))

        # init for log related
        self._logDir = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                            self._fwId,
                                            self.GetVendorPN(),
                                            self.GetVendorSN(),
                                            TITLE)
        # get test start time
        sTestStartTime = time.strftime('%Y%m%d-%H%M%S', time.localtime())    
        self.SGM41291_REG_Write(0x20, 0x00) 
        self.SGM41291_REG_Write(0x05, 0x00) 
        vGain = str (self.UX3463S_REG_Read(0x08,2))
        self.Printf("Current of Gain: {}\n".format(vGain))
        for vWaveChannel in range(vWaveChannelStart, vWaveChannelEnd + 1 , 1):
            self.DUT_SwitchWaveChannel(vWaveChannel)
            self.APL_APx_Align()
            self.Printf("Current Channel: {}\t".format(vWaveChannel))
            dictExcel['channel'].append(vWaveChannel)
            for sArm in self.dictArm.keys():
                vDAC = self.PI11211_IDAC_Read(self.dictArm[sArm])
                self.DUT_UpdateWaveArmLUT(sArm, vWaveChannel, vDAC)
                dictExcel[sArm].append(hex(vDAC))
                self.Printf(sArm + ": {}\t".format(hex(vDAC)))   
        self.Printf('\n')
        # create document folder
        sDocDirPath = self._logDir + 'document/' 
        if not os.path.exists(sDocDirPath):
            os.makedirs(sDocDirPath)
        sDocFilePath = sDocDirPath  + sTestStartTime + '.xlsx'
        vDataFrame = pd.DataFrame(dictExcel)
        vDataFrame.to_excel(sDocFilePath)

    def do_debug(self, args):
        'debug --- debug'

        LOG_LINE_STR_COUNT = 80
        TITLE              = 'debug'
        TARGET_WAVE        = 1547.915
        ERROR_EXPECTED     = 0.032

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
        self.APL_APx_Align()
    def APL_CP_Check(self,
                   vWaveChannelor : int,
                   vCalPos        : float = 0.5,
                   vCoarseStep    : int   = 0xA0,
                   vFineStep      : int   = 0x0A,
                   vWaveJumpVal   : float = 0.15,
                   bUpdateLUT     : bool  = True,
                   vLogLineStrCnt : int   = 80):
        'calibrate CP to overlapping area'
        """
        PARAMETERS:
            vCalPos(float)        : CP calibrate position;
            vCoarseStep(int)      : coarse step value;
            vFineStep(int)        : fine step value;
            vWaveJumpVal(float)   : wavelength jump value;
            bUpdateLUT(bool)      : True = update calibrate value to LUT, False = do nothing;
            vLogLineStrCount(int) : string count in one line(for align);
        RETURNS:
            N/A
        NOTES:
            N/A
        """

        sDocDirPath = '%s/%s/%s/%s/%s/' % (os.environ.get('LOG_DIR'),
                                           self._fwId,
                                           self.GetVendorPN(),
                                           self.GetVendorSN(),
                                          'document')

        sDesc = ' check Folding thermal tuning period is required or not '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')

        # get CP phase period
        sDocPath     = sDocDirPath + 'PhasePeriod.xlsx'
        vDataFrame    = pd.read_excel(sDocPath)
        dictExcel    = vDataFrame.to_dict()
        vPhasePeriod = dictExcel['CP(mW)'][0] * 1000   # mW -> uW

        vCurrent = self.ARM_GetCurrent('CP')
        vPower   = self.ARM_CalPowerBaseOnCurrent('CP', vCurrent)
        self.Printf("Current      : %f mA.\n" % vCurrent)
        self.Printf("Power        : %f uW.\n" % vPower)
        self.Printf("Phase Peroid : %f uW.\n" % vPhasePeriod)

        # get CP min and max power
        sDocPath     = sDocDirPath + 'I-V-P.xlsx'
        vDataFrame   = pd.read_excel(sDocPath, sheet_name = 'IP')
        dictExcel    = vDataFrame.to_dict()
        aPowerList   = list(dictExcel['CP_Power(uW)'].values())
        vPowerMin    = min(aPowerList)
        vPowerMax    = max(aPowerList)
        self.Printf("Power Min    : %f uW.\n" % vPowerMin)
        self.Printf("Power Max    : %f uW.\n" % vPowerMax)

        vRawDAC_save = self.PI11211_IDAC_Read(self.dictArm['CP'])

        vFoldCnt = 0
        # folding thermal tuning period
        if (vPower - 1.2 * vPhasePeriod) <= vPowerMin:
            sDesc = 'A complete phase period could not be found(Lower bound may be verflow).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vPower   = vPower + vPhasePeriod
            vFoldCnt = 1
            sDesc = 'Update Power to next phase period(%f uW).' % vPower
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vCurrent = self.ARM_CalCurrentBaseOnPower('CP', vPower)
            self.ARM_SetCurrent('CP', vCurrent)
        elif (vPower + 1.2 * vPhasePeriod) >= vPowerMax:
            sDesc = 'A complete phase period could not be found(Lower bound may be verflow).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vPower   = vPower - vPhasePeriod
            vFoldCnt = -1
            sDesc    = 'Update Power to next phase period(%f uW).' % vPower
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            vCurrent = self.ARM_CalCurrentBaseOnPower('CP', vPower)
            self.ARM_SetCurrent('CP', vCurrent)
        else:
            sDesc = 'A complete phase period could be found(do nothing).'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')

        sDesc = ' check CP current area is Overlapping or non-overlapping '
        self.Printf("%s\n" % sDesc.center(vLogLineStrCnt, '='), bHighlight = 'cyan')

        vRawDAC = self.PI11211_IDAC_Read(self.dictArm['CP'])

        # restore CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        sArea = self.APL_CP_GetArea(vWaveJumpVal)
        self.Printf("Raw CP area : %s.\n" % sArea, bHighlight = 'yellow')

        # restore CP status
        self.APL_CP_RestoreStatus(vRawDAC)

        if sArea == 'overlapping':
            dictCP = self.APL_CP_Overlapping_GetCalRange(vCoarseStep,
                                                          vFineStep,
                                                          vWaveJumpVal,
                                                          vLogLineStrCnt)
        else:
            dictCP = self.APL_CP_NonOverlapping_GetCalRange(vCoarseStep,
                                                            vFineStep,
                                                            vWaveJumpVal,
                                                            vLogLineStrCnt)

        if dictCP['Min'] == 0 or \
           dictCP['Max'] == self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX) or \
           dictCP['Min'] == self.PI11211_IDAC_CurrentToDAC(self.ARM_CURRENT_MAX):
            raise Exception("Calibration range errorr!")

        if True:
            sDesc = 'Status    Current        Power'
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            self.Printf("%s" % 'Min'.ljust(10))
            vCurrentMin = round(self.PI11211_IDAC_DACToCurrent(dictCP['Min']), 8)
            self.Printf("%s" % str(vCurrentMin).ljust(15))
            vPowerMin = self.ARM_CalPowerBaseOnCurrent('CP', vCurrentMin)
            self.Printf("%s\n" % str(vPowerMin))
            self.Printf("%s" % 'Max'.ljust(10))
            vCurrentMax = round(self.PI11211_IDAC_DACToCurrent(dictCP['Max']), 8)
            self.Printf("%s" % str(vCurrentMax).ljust(15))
            vPowerMax   = self.ARM_CalPowerBaseOnCurrent('CP', vCurrentMax)
            self.Printf("%s\n" % str(vPowerMax))
            vCalPower   = vPowerMin + (vPowerMax - vPowerMin) * vCalPos
            vCalCurrent = self.ARM_CalCurrentBaseOnPower('CP', vCalPower)
            vCalDAC     = self.PI11211_IDAC_CurrentToDAC(vCalCurrent)

            

            vMaxDAC     = self.PI11211_IDAC_CurrentToDAC(vCurrentMax)

            vMinDAC     = self.PI11211_IDAC_CurrentToDAC(vCurrentMin)





            self.Printf("Cal Power : %.08f uW, Cal Current : %.08f mA\n" % (vCalPower, vCalCurrent),
                        bHighlight = 'yellow')
        else:
            vCalDAC = int(dictCP['Min'] + (dictCP['Max'] - dictCP['Min']) * vCalPos)
            sDesc = 'Overlapping_Min    Overlapping_Max    Overlapping_%.02f_Position' % vCalPos
            self.Printf("%s\n" % sDesc, bHighlight = 'yellow')
            self.Printf("%s" % str(dictCP['Min']).ljust(19))
            self.Printf("%s" % str(dictCP['Max']).ljust(19))
            self.Printf("%s\n" % str(vCalDAC))

        self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC_save)
        print("MaxDAC = %d" %vMaxDAC)
        print("MinDAC = %d" %vMinDAC)

        #边界值
        Limit_min = 30
        Limit_max = 70
        

        # 判断vRawDAC_save是否在最小值和最大值之间
        color_code = '\033[91m'
        if vMinDAC <= vRawDAC_save <= vMaxDAC:


            channel_save = 0
            percentage_save = 0
            Suggestion_CP = 0
            Wave_error_change = 0
            Wave_error_raw = 0

            percentage = (vRawDAC_save - vMinDAC) / (vMaxDAC-vMinDAC) * 100
            color_code = '\033[92m'
            print(f"{color_code}位于重叠区域内, 位于 {percentage:.2f}% 区域\033[0m")
            

            if Limit_min > percentage or percentage > Limit_max:

                Limit_min_CP = int((vMaxDAC-vMinDAC)* 0.01 * Limit_min + vMinDAC)
                Limit_max_CP = int((vMaxDAC-vMinDAC)* 0.01 * Limit_max + vMinDAC)

                if percentage > 50:
                    Suggestion_CP_save = Limit_max_CP
                else:
                    Suggestion_CP_save = Limit_min_CP
                Suggestion_CP = Suggestion_CP_save
                

                self.PI11211_IDAC_Write(self.dictArm['CP'], Suggestion_CP_save)
                time.sleep(0.3)
                vWave_change = self.FastWaveMenter.GetWavelength()
                dictWave = self.APL_GetWaveLUT()
                vIdealWave = 299792.5/(191.3+ (vWaveChannelor-1)*0.05)
                Wave_error_change = vWave_change - vIdealWave
                self.PI11211_IDAC_Write(self.dictArm['CP'], vRawDAC_save)
                vWave_raw = self.FastWaveMenter.GetWavelength()
                Wave_error_raw = vWave_raw - vIdealWave
                time.sleep(0.3)

                print(f"{color_code}存在跳模风险\033[0m")
                channel_save = vWaveChannelor
                percentage_save = round(percentage,2)

        else:
           # 调模区域，用其他颜色，比如红色
            color_code = '\033[91m'
            print(f"{color_code}位于跳模区域内\033[0m")
            channel_save = vWaveChannelor
            

        # if bUpdateLUT:
        #     vCurrentWaveChannel = self.DUT_GetCurrentWaveChannel()
        #     sDesc = 'Updating Channel %d CP VDAC to 0x%04X' % (vCurrentWaveChannel, vCalDAC)
        #     self.Printf("%s" % sDesc.ljust(vLogLineStrCnt - 6, '.'))
        #     self.DUT_UpdateWaveArmLUT('CP',vWaveChannelor , vCalDAC)
        #     self.Printf(" Done.\n")

        return sArea,vFoldCnt,channel_save,percentage_save,Suggestion_CP,Wave_error_change,Wave_error_raw


