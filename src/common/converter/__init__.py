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
 *    Common library: String/Integer Converter.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import ctypes
import math


def ToInt(data, *radix):
    'Convert string/integer to integer'

    vRadix = 10
    if len(radix) != 0:
        vRadix = radix[0]
        if vRadix not in [2,8,10,16]:
            vRadix = 10

    # override radix, for string provided header
    if isinstance(data, str):
        if data.startswith('0x') or data.startswith('0X'):
            vRadix = 16

    try:
        return int(data, vRadix)
    except:
        raise Exception('Unsupported Parameter "%s"/%d !' % (str(data),vRadix))

def ToList(val, **args):
    'Convert to list'

    buf = []

    if isinstance(val, int):
        buf.append(val)

    elif isinstance(val, str):
        sep   = None
        radix = None
        if len(args) != 0:
            if 'sep' in args:
                sep = args['sep']
            if 'radix' in args:
                radix = int(args['radix'])

        if sep is None:
            for i in range(len(val)):
                buf.append(ord(val[i]))
        else:
            for i in val.strip().split(sep):
                buf.append(ToInt(i,radix))

    elif isinstance(val, list):
        try:
            for i in val:
                if isinstance(i, str):
                    buf.append(ord(i))
                else:
                    buf.append(int(i))
        except:
            raise Exception('Unsupported Parameter!')

    else:
        try:
            for i in range(len(val)):
                buf.append(int(val[i]))
        except:
            raise Exception('Unsupported Parameter!')

    return buf

def ToStr(val, *fmt):
    'Convert to string'

    if val is None:
        strVal = 'None'

    elif isinstance(val, int):
        if len(fmt) == 0:
            fmt = '%d'
        elif len(fmt) == 1:
            fmt = fmt[0]
        else:
            raise Exception('Unsupported Parameter (1)!')

        strVal = fmt % val
    elif isinstance(val, tuple):
        if len(fmt) == 0:
            fmt = '0x%X'
        elif len(fmt) == 1:
            fmt = fmt[0]
        else:
            raise Exception('Unsupported Parameter (2)!')

        strVal = '('
        for i in range(len(val)):
            if i != 0:
                strVal += ','
            strVal += fmt % val[i]
        strVal += ')'
    elif isinstance(val, list):
        if len(fmt) == 0:
            fmt = '0x%X'
        elif len(fmt) == 1:
            fmt = fmt[0]
        else:
            raise Exception('Unsupported Parameter (3)!')

        strVal = '['
        for i in range(len(val)):
            if i != 0:
                strVal += ','
            strVal += fmt % val[i]
        strVal += ']'
    elif isinstance(val, dict):
        if len(fmt) == 0:
            fmt = '%s:%s'
        elif len(fmt) == 1:
            fmt = fmt[0]
        else:
            raise Exception('Unsupported Parameter (4)!')

        strVal = '{'
        for i in val:
            strVal += fmt % (i, val[i])
            strVal += ','
        strVal = strVal[:-1] + '}'
        if strVal == '}':
            strVal = '{}'
    else:
        try:
            if len(fmt) == 0:
                fmt = '0x%X'
            elif len(fmt) == 1:
                fmt = fmt[0]
            else:
                raise Exception('Unsupported Parameter (3)!')

            strVal = '['
            for i in range(len(val)):
                if i != 0:
                    strVal += ','
                strVal += fmt % val[i]
            strVal += ']'
        except:
            raise Exception('Unsupported Parameter (5)!')

    return strVal

def ToAscii(val, vWidth=8, bBigEndian=True):
    'Convert to ASCII'

    sAscii = ''
    if isinstance(val, list):
        for i in val:
            if vWidth == 8:
                if (i <= 0x00) or (i >= 0x80):
                    break
                sAscii += chr(i)
            elif vWidth == 16:
                if bBigEndian:
                    msb = (i>>8)&0xFF
                    lsb = (i>>0)&0xFF
                else:
                    msb = (i>>0)&0xFF
                    lsb = (i>>8)&0xFF
                if (msb <= 0x00) or (msb >= 0x80):
                    break
                sAscii += chr(msb)
                if (lsb <= 0x00) or (lsb >= 0x80):
                    break
                sAscii += chr(lsb)
            else:
                raise Exception('Unsupported Parameter!')
    else:
        raise Exception('Unsupported Parameter!')

    return sAscii

def ListToUint(vList, vWidth=8, bBigEndian=True):
    'Convert list to unsigned int'

    if not isinstance(vList, list):
        raise Exception('Unsupported Input Parameter!')

    val = 0
    if bBigEndian:
        for i in range(0,len(vList),1):
            val = val*pow(2,vWidth) + vList[i]
    else:
        for i in range(len(vList),0,-1):
            val = val*pow(2,vWidth) + vList[i-1]

    return val

def UintToList(vData, vDataWidth=32, vCellWidth=8, bBigEndian=True):
    'Convert unsigned int to list'

    if not isinstance(vData, int):
        raise Exception('Unsupported Input Parameter!')

    vDataLen  = math.ceil(vDataWidth/vCellWidth)
    vDataMask = (1<<vCellWidth) - 1

    buf = []
    for i in range(vDataLen):
        if bBigEndian:
            vTmpData = (vData >> (vCellWidth*(vDataLen-1-i))) & vDataMask
        else:
            vTmpData = (vData >> (vCellWidth*i)) & vDataMask
        buf.append(vTmpData)

    return buf

def ToSint32(strVal):
    'Convert string/integer to signed int32'

    val = ToInt(strVal)
    if (val & (1<<31)):    # bit[31] is sign flag
        return 0 - (((~val)&0xFFFFFFFF) + 1)
    else:
        return int(val)&0xFFFFFFFF

def ToSint16(strVal):
    'Convert string/integer to signed int16'

    val = ToInt(strVal)
    if (val & (1<<15)):    # bit[15] is sign flag
        return 0 - (((~val)&0xFFFF) + 1)
    else:
        return int(val)&0xFFFF

def ToSint8(strVal):
    'Convert string/integer to signed int8'

    val = ToInt(strVal)
    if (val & (1<<7)):     # bit[7] is sign flag
        return 0 - (((~val)&0xFF) + 1)
    else:
        return int(val)&0xFF

def mW2dBm(mW):
    'Convert mW to dBm'

    try:
        return 10 * math.log(mW, 10)
    except ValueError:
        # force to minimum -99.99 dBm
        return -99.99

def dBm2mW(dBm):
    'Convert dBm to mW'

    return math.pow(10, dBm/10.0)

def ToTemperature(adc, lsb=0.00390625):  # 1LSB = 1/256 C
    'Convert calibrated ADC to temperature value, unit of (DegC)'

    adc = ctypes.c_int16(adc).value

    return adc * lsb

def ToTemperature_100(adc, lsb=0.01):  # 1LSB = 1/100 C
        'Convert calibrated ADC to temperature value, unit of (DegC)'

        adc = ctypes.c_int16(adc).value

        return adc * lsb

def ToVCC(adc, lsb=0.0001, bSigned=False):
    'Convert calibrated ADC to VCC value, unit of (V)'

    if bSigned:
        adc = ctypes.c_int16(adc).value
    else:
        adc = ctypes.c_uint16(adc).value

    return adc * lsb

def ToBias(adc, lsb=0.002, bSigned=False):
    'Convert calibrated ADC to VCC value, unit of (mA)'

    if bSigned:
        adc = ctypes.c_int16(adc).value
    else:
        adc = ctypes.c_uint16(adc).value

    return adc * lsb

def ToPower(adc, lsb=0.0001, dBm=False):
    'Convert calibrated ADC to VCC value, unit of (mW)'

    adc = ctypes.c_uint16(adc).value

    vPower = adc * lsb
    if dBm:
        vPower = mW2dBm(vPower)
    return vPower

def ToFwId(buf):
    'Convert raw data(list) to firmware id(string)'

    if len(buf) >= 5:
        return ('%X%.2X-%.2X%.2X-%.2X' %
                (buf[0], buf[1], buf[2], buf[3],buf[4]))
    else:
        return 'Unknown'

def ToFwVersion(buf):
    'Convert raw data(list) to firmware version(string)'

    if len(buf) >= 8:
        return ('%X%.2X-%.2X%.2X-%.2X-%.2X-%.2X-%.2X' %
                (buf[0]&0xFF, buf[1]&0xFF, buf[2]&0xFF, buf[3]&0xFF,
                 buf[4]&0xFF, buf[5]&0xFF, buf[6]&0xFF, buf[7]&0xFF))
    else:
        return 'Unknown'

def ToStateMachine(state, bCMIS=False):
    'Convert raw data(uint16) to state machine(string)'

    aStateTable_CFP = {
        (1<<0) : 'Initialize',
        (1<<1) : 'LowPower',
        (1<<2) : 'HighPowerUp',
        (1<<3) : 'TxOff',
        (1<<4) : 'TxTurnOn',
        (1<<5) : 'Ready',
        (1<<6) : 'Fault',
        (1<<7) : 'TxTurnOff',
        (1<<8) : 'HighPowerDown',
        (1<<9) : 'Reset',
    }

    aStateTable_CMIS = {
        0x1 : 'LowPower',
        0x2 : 'PowerUp',
        0x3 : 'Ready',
        0x4 : 'PowerDown',
        0x5 : 'Fault',
    }
    if bCMIS:
        if state in aStateTable_CMIS:
            return aStateTable_CMIS[state]
    else:
        if state in aStateTable_CFP:
            return aStateTable_CFP[state]
        
    

    return 'Unknown'

def AOP2OMA(vAOP, vER):
    'Convert AOP(dBm) & ER(dB) to OMA(dBm)'

    vAOP_mW = dBm2mW(vAOP)
    vER_mW  = dBm2mW(vER)

    vOMA_mW   = ((vER_mW-1)*2) * vAOP_mW / (vER_mW+1)

    return mW2dBm(vOMA_mW)

def OMA2AOP(vOMA, vER):
    'Convert OMA(dBm) & ER(dB) to AOP(dBm)'

    vOMA_mW = dBm2mW(vOMA)
    vER_mW  = dBm2mW(vER)

    vAOP_mW   = (vER_mW+1) * vOMA_mW / ((vER_mW-1)*2)

    return mW2dBm(vAOP_mW)
