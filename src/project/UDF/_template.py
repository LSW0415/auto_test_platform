"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2018      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   Auto-Test Script Template.
 * HISTORY:
 *   2018.11.02        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys
import time
from common.converter import *
from tkinter import messagebox
from instrument.i2cm.cmd import CLI as _CLI
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from typing import Callable, Dict, Any, Optional, Tuple  # 导入Tuple类型
from project.Instrument._110_F001_20 import PROJECT_CMD as _110_F001_20_CMD
from project.Instrument._110_F001_20 import CLEAN_TG_FILES 

from instrument import i2cm
from instrument import mdiom
from instrument.osw.osw2 import *
from instrument.voa.voa2 import *
from instrument.opm.opm2 import *

from common.autoTest.sUI_database.aTs_upload_script import UPLOAD_SCRIPT, UPLOAD_PERMISSION
from common.autoTest.sUI_database.aTs_upload_configuration import UPLOAD_CONFIG
from common.autoTest.sUI_database.aTs_unzip import UNZIP_CONFIG 
from common.autoTest.sUI_database.aTs_upload_memmap import UPLOAD_MEMMAP

from rdi.i2cm.cmd import RDI_CMD as RDI_I2CM_CMD

DUT_ADDR       = 0xA0
WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 8   # bytes

class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self,vDutAddr=0xFFFFFFFF,sName='DEFAULT-DRIVER',isReleaseVersion="Yes")

        # init for log related
        self._logDir  = '%s/%s/' % (os.environ.get('LOG_DIR'), 'UDF')
        self._logFile = None

        dr = self.get_connect_device_list()

    def get_connect_device_list(self):
        get_device_list = _RDI_CMD.get_connect(self)
        return get_device_list
    
    def get_uid(self):
        get_uid_temp = _RDI_CMD.get_uid(self)
        end_index  = len(get_uid_temp) - 1
        while end_index  >= 0 and get_uid_temp[end_index] == 0:
            end_index -= 1
        self.get_uid_temp = get_uid_temp[:end_index + 1]
        return self.get_uid_temp
    
    def change_device_sn(self,sn):
        time.sleep(0.5)
        _RDI_CMD.SetVendorSN(self, sn)
        messagebox.showwarning("提示","已完成修改设备SN成功,自动重启设备，15秒后需要人工点击刷新数据")
        time.sleep(0.5)
        _RDI_CMD.Reboot(self)

    def get_itla_pcb_pn(self):
        # 需要先在0xFFFFFFFF中的0x48置1
        self.write(0xFFFFFFFF, 0x48, 1)
        time.sleep(0.5)

        # 然后通过0xA0中的[82].C0-DF  读取ITLA的PCB PN
        # 切页
        self.write(0x000000A0,0x7F,0x82)
        # 切换权限
        self.write(0x000000A0,0x7A,UintToList(PWD.FACTORY,32,8))
        # 读取 PN
        time.sleep(1)
        itla_pcb_pn = self.read(0x000000A0,0xC0,32)
        return ToAscii(itla_pcb_pn).strip()

    def get_itla_pcb_sn(self):
        # 需要先在0xFFFFFFFF中的0x48置1
        self.write(0xFFFFFFFF, 0x48, 1)
        time.sleep(0.5)

        # 然后通过0xA0中的E0-FF  读取ITLA的PCB SN
        # 切页
        self.write(0x000000A0,0x7F,0x82)
        # 切换权限
        self.write(0x000000A0,0x7A,UintToList(PWD.FACTORY,32,8))
        # 读取 SN
        time.sleep(1)
        itla_pcb_sn = self.read(0x000000A0,0xE0,32)
        return ToAscii(itla_pcb_sn).strip()
    
    def init_cfg_upload(self):
        self.uploader = UPLOAD_CONFIG()
        self.download_cfg = UNZIP_CONFIG()
        self.upload_memmap = UPLOAD_MEMMAP()
        self.clean_tg = CLEAN_TG_FILES()
    
    def user_operate_method(self):
        self.method_dict: Dict[str, Callable] = { # 该字典中如果存储的键值对为方法名，则调用方法时，直接调用字典中的键值对，不需要再加括号
            "设备重启" : self.Reboot,
            "初始化设备" : _110_F001_20_CMD.init_target_device,
            "修改厂商名称" : self.SetVendorName,
            "修改设备PN" : self.SetVendorPN,
            "修改设备SN" : self.SetVendorSN,
            "上传脚本" : UPLOAD_SCRIPT.verify_factory,
            "上传脚本配置" : self.uploader.cfg_w_init,
            "下载脚本配置" : self.download_cfg.download_config,
            "上传memmap" :  self.upload_memmap.upload_memmap_window,
            "下载memmap" : self.upload_memmap.download_memmap,
            "清理本地文件" : self.clean_tg.clean_tg,
        }
        return self.method_dict
        
    # 获取方法及其参数结构字典
    def param_structure_dict(self) -> Dict[str, Dict[str,  Tuple[str, Any]]]:
        self.init_cfg_upload()
        temp_uid = self.list_dec_to_hex_splice(self.get_uid_temp)
        return {
            "设备重启":{}, # 无参方法
            "初始化设备" : {"Type":("ProductType","")},
            "修改厂商名称" : {"sVN":("str","")},
            "修改设备PN" : {"sPN":("str","")},
            "修改设备SN" : {"sSN":("str","")},
            "上传脚本"   : {"mode":"str",
                           "uid":("DEF",temp_uid)},   # mode fact
            "上传脚本配置": {"uid":("DEF",temp_uid),
                            "pn":("str","")},
            "下载脚本配置" : {"uid":("DEF",temp_uid)},
            "上传memmap" : {"uid":("DEF",temp_uid)},
            "下载memmap" : {"uid":("DEF",temp_uid)},
            "清理本地文件" : {},
        }
    
    def list_dec_to_hex_splice(self, list_dec_num):
        result = 0
        for num in list_dec_num:
            # 每次左移8位（相当于乘以256），再加上当前字节值
            result = (result << 8) | num

        return hex(result)[2:].upper()

    # 当前没有使用这个方法
    def transfer_connect_device_info(self):
        info = _RDI_CMD.get_connect_info(self)
        return info

    def LogStart(self, fileNameHead=''):
        # make sure last log file is ended
        self.LogEnd()

        # create log directory
        if not os.path.exists(self._logDir):
            os.makedirs(self._logDir)

        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        logFileName = self._logDir + fileNameHead + sTime + '.log'
        self._logFile = open(logFileName, 'w')
        self._logFile.write('=========== Start Time: %s ===========\n' % sTime)
        self._logFile.flush()

        self.Printf('\nLog File: "%s"' % logFileName)
        self.Printf('\nLog Started Time: %s.\n' % sTime)

    def LogEnd(self):
        if self._logFile:
            sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
            self._logFile.write('\n=========== End Time: %s ===========\n' % sTime)
            self._logFile.flush()
            self._logFile = None
            self.Printf('\nLog End Time: %s\n' % sTime)

    def _instrumentInit(self):
        self.Printf('Init OSW ... ')
        self._osw = OSW2(self._instrument)
        self.Printf('Done.\n')

        self.Printf('Init OPM ... ')
        self._opm = OPM2(self._instrument)
        self.Printf('Done.\n')

        self.Printf('Init VOA ... ')
        self._voa = VOA2(self._instrument)
        self.Printf('Done.\n')

    def do_test(self):
        'test --- Start Test'

        # instrument init
        self._instrumentInit()

        # start logging
        self.LogStart()

        self.Printf('Get DUT Information: ')
        aPN = self._i2cm.Read(DUT_ADDR, 0x20, 0x10)
        sPN = ToAscii(aPN).strip()
        self.Printf(' -> PN: \"%s\"\n' % sPN)
        aSN = self._i2cm.Read(DUT_ADDR, 0x30, 0x10)
        sSN = ToAscii(aSN).strip()
        self.Printf(' -> SN: \"%s\"\n' % sSN)

        # demo code: OSW
        self._osw.Activate([0,1])  # IN0 <-> OUT1
        self._osw.Activate([1,3])  # IN1 <-> OUT3

        # demo code: VOA
        self._voa.SetWavelength(1310)
        self._voa.SetOutputEnable(True)
        self._voa.SetAttenuation(20.5)

        # demo code: OPM (LWDM4/CWDM4)
        vPowerCH1 = self._opm.GetPower(1)  # Read CH1 Input Power

        # demo code: I2C
        readBuf = self._i2cm.Read(0xA0, 0x00, 0x80)
        writeBuf = [0x12,0x34,0x56,0x78]
        self._i2cm.Write(0xA0, 0x00, writeBuf)

        # demo code: MDIO
        readBuf = self._mdiom.Read(0x0001, 0x8000, 0x80)
        writeBuf = [0x0012,0x0034,0x0056,0x0078]
        self._mdiom.Write(0x0001, 0x8000, writeBuf)

        # add your code here

        # end logging
        self.LogEnd()

    def tempplate_upload_script_to_PN(self,pn):
        # 获取对应设备的PN 关联脚本上传
        UPLOAD_PERMISSION().upload_script_get_device_pn(pn)
