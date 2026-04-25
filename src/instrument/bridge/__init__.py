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
 *    Instrument-Bridge library.
 * HISTORY:
 *   2018.05.21        Panda.Xiong          Create
 *
******************************************************************************
"""

from ctypes import *
from common.vt import VT


def Init():
    'Initialize for Instrument-Bridge'

    sDllName = 'bridge.dll'
    try:
        _bridge = CDLL(sDllName)
    except:
        raise Exception('Load DLL "%s" Failed!' % sDllName)

    # bridge internal init
    if not _bridge.Init():
        raise Exception('Bridge Internal Init Failed!')

    return _bridge

def GetDeviceList(_bridge, masterType='I2CM'):
    'Get All Device List, for Specific Master Type'

    _bridge.GetSnList.restype  = c_char_p
    _snList = _bridge.GetSnList()
    if _snList is None:
        raise Exception('No Avaliable %s Device!' % masterType)
    snList = _snList.decode().split('\n')

    # filter, to only get the specific master type SN list
    devList = {}
    for devSN in snList:
        try:
            isAvailable = getattr(_bridge, '%s_IsAvailable'%masterType)
            vBusCount   = isAvailable(byref(create_string_buffer(devSN.encode())))
            if vBusCount > 0:
                devList[devSN] = vBusCount
        except:
            raise Exception('Unsupported Master Type!')

    return {k: devList[k] for k in sorted(devList)}

def GetMasterList(_bridge, masterType='I2CM', name='I2CM', devList=None):
    'Get Master List, for Specific Master Type'

    if not devList:
        devList = GetDeviceList(_bridge, masterType)
        if not devList:
            return None

    # filter, to only get the specific master head name
    masterList = {}
    for devSN in devList:
        if devSN.startswith(name):
            masterList[devSN] = devList[devSN]

    return {k: masterList[k] for k in sorted(masterList)}

def GetActiveMaster(_bridge, masterType='I2CM', name='I2CM', ifChoose=True):
    'Get Current Active Master, for Specific Master Type'

    devList    = GetDeviceList(_bridge, masterType)
    masterList = GetMasterList(_bridge, masterType, name, devList)

    devSN = ''

    _vt = VT()
    _vt.WriteLine('All %s Device(s):' % name, bHighlight='lightcyan')
    _vt.WriteLine('  ID    Device Name                   BusCount ', bHighlight='cyan')
    _vt.WriteLine(' ==== ============================== ==========', bHighlight='cyan')
    if len(devList) == 0:
        raise Exception('No Avaliable %s Device!' % name)

    elif len(masterList) > 0:
        if len(masterList) == 1:
            # only one master detected, auto-activate it
            devSN = list(masterList.keys())[0]
            _vt.WriteLine('  %2d   %-28s   %.8X   ' % (0, devSN, masterList[devSN]))
        else:
            # multi-master detected
            # list all master
            for devId in range(len(masterList)):
                devSN = list(masterList.keys())[devId]
                _vt.WriteLine('  %2d   %-28s   %.8X   %-8s' % (devId, devSN, masterList[devSN], ''))
            # prompt to select
            devId = None
            while devId is None:
                sDevId = _vt.ReadLine('Enter "%s" Device ID to Activate: ' % name)
                try:
                    devId = int(sDevId)
                    if (devId < 0) or (devId >= len(masterList)):
                        raise Exception()
                    devSN = list(masterList.keys())[devId]
                except:
                    _vt.WriteLine(' Invalid %s Device ID!' % name, bHighlight='white|lightred')
                    devId = None

    else:
        # multi-device detected

        # list all device
        for devId in range(len(devList)):
            devSN = list(devList.keys())[devId]
            _vt.WriteLine('  %2d   %-28s  %.8X   %-8s' % (devId, devSN, devList[devSN], ''))

        # prompt to select
        devId = None
        while devId is None:
            if ifChoose == True:
                sDevId = _vt.ReadLine('Enter "%s" Device ID to Activate: ' % name)
            else:
                sDevId = 0  # 这样处理方便直接进入后续的模式
            try:
                devId = int(sDevId)
                if (devId < 0) or (devId >= len(devList)):
                    raise Exception()
                devSN = list(devList.keys())[devId]
            except:
                _vt.WriteLine(' Invalid %s Device ID!' % name, bHighlight='white|lightred')
                devId = None

    _vt.WriteLine('%s Device: %s (Active)' % (name, devSN), bHighlight='black|lightgreen')
    return (devSN, devList)
