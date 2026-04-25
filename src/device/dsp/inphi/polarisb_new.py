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
 *    Device-Gearbox library: Inphi-PolarisB Related.
 * HISTORY:
 *   2019.01.31        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
from ctypes import *
from xmlrpc.server import SimpleXMLRPCServer
from common import logger
from common.converter import *


class INPHI_GUI_SERVER(object):
    'creating an XML-RPC server that Inphi Explorer GUI can connect to'

    def __init__(self, vInterface, fPrint, sIP, vPort, vDie=-1, sName='polarisb'):
        self._if     = vInterface
        self._ip     = sIP
        self._port   = vPort
        self._die    = vDie
        self._printf = fPrint

        # Inphi Return Codes
        self.INPHI_OK    = 0
        self.INPHI_ERROR = -1

        self._log = logger.Logger(sName, logger.WARN)

    def remap_addr(self, die, addr):
        'remap INPHY address'

        # The lower bits of the die parameter represents the die of the ASIC.
        # Depending on the ASIC package there may be multiple physical dies
        # inside the package. The lower 4 bits of the die parameter are used
        # to select between the die inside the package. For example, the
        # gearbox part (PLR_PACKAGE_TYPE_GEARBOX) has two physical dies inside
        # the package so the phyad field will be 0 or 1 depending on which
        # die is being accessed inside the package. These bits are passed as
        # the PHYAD field in the MDIO frame.
        phyad = (die & 0xF)

        # The upper bits of the die parameter are used to represent
        # multiple ASICs. These bits are set from the user's code and
        # get passed through from the die parameter of the higher level API calls.
        # They are entirely user-defined; the API will never use them directly.
        asic_instance = (die >> 8) & 0xFFFF

        # The registers are organized in MMDs. Polaris only supports
        # two MMDs (0 and 8). This is passed as the DEVAD field of the
        # MDIO frame.
        devad = (addr >> 16) & 0xFF

        # The lower 16 bits of the reg_addr represent the register
        # address within the selected MMD.
        offset_in_mmd = addr & 0xFFFF

        # reading the register value from RDI
        if self._die == -1:
            vMdiosAddr = ((phyad<<8)|devad)
        else:
            asic_instance = (self._die >> 8) & 0xFFFF
            vMdiosAddr = ((asic_instance<<8)|devad)

        return (vMdiosAddr, offset_in_mmd)

    def reg_get(self, die, addr):
        """The XML-RPC call to read a register.

           @param die  [I] - The die to access as a hex string.
           @param addr [I] - The address to access as a hex string.

           @return
           A tuple containing
           - the status (INPHI_OK or INPHI_ERROR)
           - the register value as a hex string.
        """

        die  = int(die, 16)
        addr = int(addr, 16)

        (vAddr, vOffset) = self.remap_addr(die, addr)
        try:

            aWriteBuf = [(vAddr   >> 8) & 0xFF,
                         (vAddr   >> 0) & 0xFF,
                         (vOffset >> 8) & 0xFF,
                         (vOffset >> 0) & 0xFF
                        ]
            vUdfId = 13
            (bSuccess, aReadBuf) = self._if.UDF(vUdfId, aWriteBuf, len(aWriteBuf) + 2)
            vRegVal = (aReadBuf[4]<<8) | (aReadBuf[5] << 0)
            self._log.Info('I2CM_R: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
            vResult =  self.INPHI_OK if bSuccess else self.INPHI_ERROR
        except AssertionError:
            self._log.Warn('I2CM_R: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
            vResult = self.INPHI_ERROR
            vRegVal = 0

        return (vResult, "0x%X" % vRegVal)

    def reg_set(self, die, addr, data):
        """The XML-RPC call to write a register.

           @param die  [I] - The die to access as a hex string.
           @param addr [I] - The address to access as a hex string.
           @param data [I] - The data to write as a hex string.

           @return
           INPHI_OK on success, or INPHI_ERROR on failure.
        """

        die  = int(die, 16)
        addr = int(addr, 16)
        data = int(data, 16)

        (vAddr, vOffset) = self.remap_addr(die, addr)
        try:
            vRegVal = data

            aWriteBuf = [(vAddr   >> 8) & 0xFF,
                         (vAddr   >> 0) & 0xFF,
                         (vOffset >> 8) & 0xFF,
                         (vOffset >> 0) & 0xFF,
                         (vRegVal >> 8) & 0xFF,
                         (vRegVal >> 0) & 0xFF,
                        ]
            vUdfId = 14
            (bSuccess, aReadBuf) = self._if.UDF(vUdfId, aWriteBuf, 0)
            self._log.Info('I2CM_W: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
            vResult =  self.INPHI_OK if bSuccess else self.INPHI_ERROR
        except AssertionError:
            self._log.Warn('I2CM_W: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
            vResult = self.INPHI_ERROR

        return vResult

    def reg_get_list(self, die, addrs):
        """The XML-RPC call to read a list of registers.

           @param die  [I] - The die to access (hex string).
           @param addr [I] - The address to access (hex string).

           @return
           A tuple containing:
           - INPHI_OK on success, or INPHI_ERROR on failure.
           - A string of hex register values separated by ,
        """
        status = self.INPHI_OK

        addrs = addrs.split(",")
        datas = []

        for addr in addrs:
            (rc, val) = self.reg_get(die, addr)
            status |= rc

            datas.append(val)

        return (status, ",".join(datas))

    def reg_set_list(self, die, addrs, datas):
        """The XML-RPC call to set a list of registers.

           @param die   [I] - The die to access (hex string)
           @param addrs [I] - The list of addresses to set encoded as
                              hex strings separated by comma
           @param datas [I] - The list of values to set encoded as
                              hex strings separated by comma

           @return INPHI_OK on success, INPHI_ERROR on failure.
        """
        status = self.INPHI_OK
        addrs = addrs.split(",")
        datas = datas.split(",")

        for i in xrange(0, len(addrs)):
            addr = addrs[i].strip()
            data = datas[i].strip()

            status |= self.reg_set(die, addr, data)

        return status

    def start(self):
        'Start the XML-RPC sever, listening for requests from Inphi Explorer'

        server = SimpleXMLRPCServer((self._ip, self._port))
        server.register_introspection_functions()

        # Register Access Methods
        server.register_function(self.reg_get,          "dev.reg_get")
        server.register_function(self.reg_set,          "dev.reg_set")
        server.register_function(self.reg_get_list,     "dev.reg_get_list")
        server.register_function(self.reg_set_list,     "dev.reg_set_list")

        try:
            if self._die == -1:
                self._printf(' XMLRPC Server is Listening at %s:%d ...\n' % (self._ip, self._port))
            else:
                self._printf(' Die[%.8X]: XMLRPC Server is Listening at %s:%d ...\n' % (self._die, self._ip, self._port))
            server.serve_forever()
        except KeyboardInterrupt:
            self._printf(' Shutting down the Server ... ')
            server.server_close()
            server.shutdown()
            self._printf('Done.\n')


class INPHI_API_CALLBACK(object):
    'INPHI API Callback Related'

    def __init__(self, vInterface, fPrint, sName='polarisb'):
        self._if     = vInterface
        self._printf = fPrint

        self._log = logger.Logger(sName, logger.WARN)

    def reg_set(self, vAddr, vOffset, vRegVal):
        try:
            aWriteBuf = [(vAddr   >> 8) & 0xFF,
                         (vAddr   >> 0) & 0xFF,
                         (vOffset >> 8) & 0xFF,
                         (vOffset >> 0) & 0xFF,
                         (vRegVal >> 8) & 0xFF,
                         (vRegVal >> 0) & 0xFF,
                        ]

            vUdfId = 14
            (bSuccess, aReadBuf) = self._if.UDF(vUdfId, aWriteBuf, 0)

            self._log.Info('I2CM_W: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
            vResult = 0 if bSuccess else -1
        except AssertionError:
            self._log.Warn('I2CM_W: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
            vResult = -1

        return vResult

    def reg_get(self, vAddr, vOffset):
        try:
            aWriteBuf = [(vAddr   >> 8) & 0xFF,
                         (vAddr   >> 0) & 0xFF,
                         (vOffset >> 8) & 0xFF,
                         (vOffset >> 0) & 0xFF
                        ]

            vUdfId = 13
            (bSuccess, aReadBuf) = self._if.UDF(vUdfId, aWriteBuf, len(aWriteBuf) + 2)
            vRegVal = (aReadBuf[4]<<8) | (aReadBuf[5] << 0)

            self._log.Info('I2CM_R: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
        except AssertionError:
            self._log.Warn('I2CM_R: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
            vRegVal = -1

        return vRegVal

    def printf(self, sMsg, bHighlight):
        sMsg = sMsg.decode()
        if bHighlight == 1:
            self._printf(sMsg, bHighlight=True)
        elif bHighlight == 2:
            self._printf(sMsg, bHighlight='white|lightred')
        else:
            self._printf(sMsg)

        return len(sMsg)


class PolarisB(object):
    def preloop(self, vHwMap):
        self._hwMap = vHwMap
        self._die   = self._hwMap['die']
        self._line  = self._hwMap['line']
        self._host  = self._hwMap['host']

        # get DUT API version
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(4, [], self._rdi.calcDataLen(64))
        if bSuccess:
            vDllRev       = ListToUint(aReadBuf[:self._rdi.calcDataLen(32)], vWidth=self._rdi._cellBitWidth)
            sDllRev       = 'v%d.%d.%d' % ((vDllRev>>20)&0xF, (vDllRev>>16)&0xF, vDllRev&0xFFFF)
            self._ruleLen = ListToUint(aReadBuf[self._rdi.calcDataLen(32):], vWidth=self._rdi._cellBitWidth)
        else:
            sDllRev       = 'v1.4.524'
            self._ruleLen = 1200
        self.Printf(' ')
        self.Printf(' DUT API Version: %s ' % sDllRev, bHighlight='black|lightgreen')
        self.Printf('\n')

        # init callback
        self._api_callback = INPHI_API_CALLBACK(self._rdi_UDF, self.Printf)
        REG_SET_FUNC = CFUNCTYPE(c_int, c_ushort, c_ushort, c_ushort)
        self._reg_set_callback = REG_SET_FUNC(self._api_callback.reg_set)
        REG_GET_FUNC = CFUNCTYPE(c_int, c_ushort, c_ushort)
        self._reg_get_callback = REG_GET_FUNC(self._api_callback.reg_get)
        PRINTF_FUNC = CFUNCTYPE(c_int, c_char_p, c_int)
        self._printf_callback = PRINTF_FUNC(self._api_callback.printf)

        # register callback
        sDllName = 'polarisb_%s.dll' % sDllRev
        try:
            self._inphi = CDLL(sDllName)
        except:
            raise Exception('Load DLL "%s" Failed!' % sDllName)
        self._inphi.plr_reg_register(self._reg_set_callback, self._reg_get_callback, self._printf_callback)

        # supported interface
        self.aInterfaceTable = {
            'LRX' : (1<<0),                         # Line RX
            'LTX' : (1<<1),                         # Line TX
            'HRX' : (1<<2),                         # Host RX
            'HTX' : (1<<3),                         # Host TX
            'PSR' : ((1<<2)|(1<<3)),                # PSR side
            'PKR' : ((1<<0)|(1<<1)),                # PKR side
            'ALL' : ((1<<0)|(1<<1)|(1<<2)|(1<<3)),  # All
        }

        # supported rate table
        self.aRateTable = {
            0 : 25781250,   # 25.78125 Gbps
            1 : 26562500,   # 26.5625  Gbps
            2 : 25000000,   # 25.0     Gbps
            3 : 20625000,   # 20.625   Gbps
            4 : 10312500,   # 10.31250 Gbps
            5 :  2500000,   #  2.5     Gbps
        }

    def do_polarisb_xmlrpc_server(self, args):
        'polarisb_xmlrpc_server {<port>} {<die>} --- PolarisB Enable XML-RPC Server'

        # argument check
        try:
            if len(args) == 0:
                vPort  = 50000   # default server port
                vDieId = -1
            elif len(args) == 1:
                vPort  = ToInt(args[0])
                vDieId = -1
            elif len(args) == 2:
                vPort  = ToInt(args[0])
                vDieId = ToInt(args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        if vDieId in self._die:
            vDie = self._die[vDieId]
        else:
            vDie = -1

        # start the server
        server = INPHI_GUI_SERVER(self._rdi_UDF, self.Printf, '127.0.0.1', vPort, vDie)
        server.start()

        return self.CMD_RESULT_DONE

    def do_polarisb_display_version(self, args):
        'polarisb_display_version {<die>} --- PolarisB Display Version'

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
            self._inphi.example_display_version(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_program_eeprom(self, args):
        'polarisb_program_eeprom {<die>} --- PolarisB Program EEPROM'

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
            if self._inphi.example_program_eeprom(dieList[die]):
                self.Printf('\n (Done)\n')
            else:
                self.Printf('\n (Fail)\n')

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_registers(self, args):
        'polarisb_dump_registers {<die>} --- PolarisB Dump All Registers'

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
            self._inphi.example_dump_registers(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_mcu_debug_log(self, args):
        'polarisb_dump_mcu_debug_log {<die>} --- PolarisB Dump MCU Debug Log'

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
            self._inphi.example_dump_mcu_debug_log(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_dsp_hist(self, args):
        '''polarisb_dump_dsp_hist {<errgen>} {<die>} --- PolarisB Dump DSP Histogram Data
        <errgen>: =1, PLR_RX_DSP_ERR_GEN1_NO_RC;
                  =2, PLR_RX_DSP_ERR_GEN2_POST_RC;
                  =3, PLR_RX_DSP_ERR_GEN_USE_DEFAULT; (default)
        '''

        # argument check
        try:
            if len(args) == 0:
                vErrGen = 3
                dieList = self._die
            elif len(args) == 1:
                vErrGen = ToInt(args[0])
                dieList = self._die
            elif len(args) == 2:
                vErrGen = ToInt(args[0])
                dieId   = ToInt(args[1])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_dsp_hist(dieList[die], vErrGen)

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_hrx_debug(self, args):
        'polarisb_dump_hrx_debug {<die>} --- PolarisB Dump HRX Configuration (for debug)'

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
            self._inphi.example_hrx_debug_dump(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_hrx_hist(self, args):
        'polarisb_dump_hrx_hist {<die>} --- PolarisB Dump HRX Histogram Data'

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
            self._inphi.example_dump_hrx_hist(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_hrx_pulse_resp(self, args):
        'polarisb_dump_hrx_pulse_resp {<die>} --- PolarisB Dump HRX Pulse Response'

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
            self._inphi.example_dump_hrx_pulse_resp(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_link_status(self, args):
        'polarisb_dump_link_status {<die>} --- PolarisB Dump Link Status'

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
            self._inphi.example_dump_link_status(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_prbs_status(self, args):
        'polarisb_dump_prbs_status {<die>} --- PolarisB Dump PRBS Status (Host&Line)'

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
            self._inphi.example_dump_prbs_status(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_host_prbs_status(self, args):
        'polarisb_dump_host_prbs_status {<die>} --- PolarisB Dump PRBS Status (Host)'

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
            self._inphi.example_dump_host_prbs_status(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_line_prbs_status(self, args):
        'polarisb_dump_line_prbs_status {<die>} --- PolarisB Dump PRBS Status (Line)'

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
            self._inphi.example_dump_line_prbs_status(dieList[die])

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_lm_status(self, args):
        '''polarisb_dump_lm_status <dir> {<die>} --- PolarisB Dump Link Monitor Status
        <dir>: =0, Ingress Direction; (Line Side)
               =1, Egress  Direction; (Host Side)
        '''

        # argument check
        try:
            if len(args) == 1:
                vDir    = c_int(ToInt(args[0]))
                dieList = self._die
            elif len(args) == 2:
                vDir    = c_int(ToInt(args[0]))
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
            self._inphi.example_dump_lm_status(dieList[die], vDir)

        return self.CMD_RESULT_DONE

    def do_polarisb_dump_lm_prbs_status(self, args):
        '''polarisb_dump_lm_prbs_status <dir> {<die>} --- PolarisB Dump Link Monitor PRBS Status
        <dir>: =0, Ingress Direction; (Line Side)
               =1, Egress  Direction; (Host Side)
        '''

        # argument check
        try:
            if len(args) == 1:
                vDir    = c_int(ToInt(args[0]))
                dieList = self._die
            elif len(args) == 2:
                vDir    = c_int(ToInt(args[0]))
                dieId   = ToInt(args[0])
                dieList = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in self._die:
            if len(self._die) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_lm_prbs_status(self._die[die], vDir)

        return self.CMD_RESULT_DONE

    def do_polarisb_config_lm(self, args):
        '''polarisb_config_lm <dir> <fecMode> {<die>} --- PolarisB Config Link Monitor
        <dir>    : =0, Ingress Direction; (Line Side)
                   =1, Egress  Direction; (Host Side)
        <fecMode>: =0, 50G_KS4;
                   =1, 50G_KR4;
                   =2, 50G_KP4;
                   =3, 100G_KR4;
                   =4, 100G_KP4;
                   =5, 200G_KP4;
                   =6, 400G_KP4;
        '''

        aDirection = {
            0: 'INGRESS',
            1: 'EGRESS',
        }

        aFecMode = {
            0: '50G_KS4',
            1: '50G_KR4',
            2: '50G_KP4',
            3: '100G_KR4',
            4: '100G_KP4',
            5: '200G_KP4',
            6: '400G_KP4',
        }

        # argument check
        try:
            if len(args) == 2:
                vDir     = ToInt(args[0])
                vFecMode = ToInt(args[1])
                dieList  = self._die
            elif len(args) == 3:
                vDir     = ToInt(args[0])
                vFecMode = ToInt(args[1])
                dieId    = ToInt(args[0])
                dieList  = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PolarisB: Direction[%s], FEC[%s] ... \n' % (aDirection[vDir],aFecMode[vFecMode]))
        try:
            for die in dieList:
                if len(dieList) > 1:
                    self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
                self._inphi.example_config_lm(dieList[die], c_int(vDir), c_int(vFecMode))
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_polarisb_dump_rule(self, args):
        'polarisb_dump_rule {<die>} --- PolarisB Dump Current Rules'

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

        # dump power-on rules
        self.Printf('===============================================================\n', bHighlight='cyan')
        self.Printf('=                      Power-On Rules                         =\n', bHighlight='cyan')
        self.Printf('===============================================================\n', bHighlight='cyan')

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            aRuleBuf = []
            bufMaxSize = self._rdi._dutOption.bufLen-1
            for vOffset in range(0, self._ruleLen, bufMaxSize):
                vDataLen  = min(self._ruleLen-vOffset, bufMaxSize)
                vUdfId    = 15
                aWriteBuf = [die] + self._rdi.uintToList(vOffset,16) + self._rdi.uintToList(vDataLen,16)
                vReadLen  = vDataLen
                (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
                if not bSuccess:
                    raise Exception()
                else:
                    aRuleBuf += aReadBuf
            ruleBuf = (c_ubyte*len(aRuleBuf)) ()
            for i in range(len(aRuleBuf)):
                ruleBuf[i] = aRuleBuf[i]
            self._inphi.example_dump_rules(dieList[die], byref(ruleBuf))

        # dump run-time eye rules
        self.Printf('\n')
        self.Printf('===============================================================\n', bHighlight='cyan')
        self.Printf('=                    Run-Time Eye Rules                       =\n', bHighlight='cyan')
        self.Printf('===============================================================\n', bHighlight='cyan')
        aInterface = [self.aInterfaceTable['LTX'],
                      self.aInterfaceTable['HTX'],
                     ]
        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            for vInterface in aInterface:
                self._inphi.example_dump_eye(dieList[die], vInterface)

        return self.CMD_RESULT_DONE

    def do_polarisb_config_ltx(self, args):
        '''polarisb_config_ltx <ch> {<preTap2> <preTap1>} <preTap> <mainTap> <postTap> {<postTap1> <postTap2>} <innerEye1> <innerEye2> <swing> --- PolarisB Config LTX
        <ch>       : LTX Lane Id; (start from 0)
        <preTap>   : Coefficient PreTap,       range: [-1000,1000],  where -1000 =  -1, 1000 = 1;
        <mainTap>  : Coefficient MainTap,      range: [-1000,1000],  where -1000 =  -1, 1000 = 1;
        <postTap>  : Coefficient PostTap,      range: [-1000,1000],  where -1000 =  -1, 1000 = 1;
        <innerEye1>: Scale PAM lower InnerEye, range: [  500,1500],  where   500 = 0.5, 1500 = 1.5;
        <innerEye2>: Scale PAM upper InnerEye, range: [ 1500,2500],  where  1500 = 1.5, 2500 = 2.5;
        <Swing>    : Tx Swing Adjustment:
                      =0, 60%;
                      =1, 70%;
                      =2, 80%;
                      =3, 90%;
                      =4, 100%;
                      =5, 110%;
                      =6, 120%;
        '''

        aSwingTable = {
            0: '60%',
            1: '70%',
            2: '80%',
            3: '90%',
            4: '100%',
            5: '110%',
            6: '120%',
        }

        # argument check
        aTaps = [0 for i in range(7)]
        try:
            if len(args) == 7:
                # 3-tap
                vIdInnerEye = 4
                aTaps[2] = ToInt(args[1])
                aTaps[3] = ToInt(args[2])
                aTaps[4] = ToInt(args[3])
            elif len(args) == 11:
                # 7-tap
                vIdInnerEye = 8
                aTaps[0] = ToInt(args[1])
                aTaps[1] = ToInt(args[2])
                aTaps[2] = ToInt(args[3])
                aTaps[3] = ToInt(args[4])
                aTaps[4] = ToInt(args[5])
                aTaps[5] = ToInt(args[6])
                aTaps[6] = ToInt(args[7])
            else:
                raise Exception()

            vLane      = ToInt(args[0])
            vInnerEye1 = ToInt(args[vIdInnerEye+0])
            vInnerEye2 = ToInt(args[vIdInnerEye+1])
            vSwing     = ToInt(args[vIdInnerEye+2])

            if vSwing not in aSwingTable:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PolarisB Config LTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %s\n' % aSwingTable[vSwing])

        # first, use DUT provided UDF command,
        #  if unsupported, will auto use *.dll provided API.
        vUdfId     = 3
        aWriteBuf  = ([vLane, self.aInterfaceTable['LTX']]              +
                      UintToList(aTaps[0],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[1],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[2],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[3],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[4],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[5],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[6],  16,self._rdi._cellBitWidth) +
                      UintToList(vInnerEye1,16,self._rdi._cellBitWidth) +
                      UintToList(vInnerEye2,16,self._rdi._cellBitWidth) +
                      UintToList(vSwing,    16,self._rdi._cellBitWidth))
        vReadLen   = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if not bSuccess:
            # UDF command is unsupported by DUT, use *.dll provided API

            # get physical die & lane
            if vLane not in self._line:
                return self.CMD_RESULT_INVALID_ARGUMENT
            (vDie,vPhyLane) = self._line[vLane]

            bSuccess = self._inphi.example_config_eye(self._die[vDie], vPhyLane,
                                                      self.aInterfaceTable['LTX'],
                                                      aTaps[0], aTaps[1], aTaps[2], aTaps[3],
                                                      aTaps[4], aTaps[5], aTaps[6],
                                                      vInnerEye1, vInnerEye2,
                                                      vSwing)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_polarisb_config_htx(self, args):
        'polarisb_config_htx <ch> {<preTap2> <preTap1>} <preTap> <mainTap> <postTap> {<postTap1> <postTap2>} <innerEye1> <innerEye2> <swing> --- PolarisB Config HTX'

        aSwingTable = {
            0: '60%',
            1: '70%',
            2: '80%',
            3: '90%',
            4: '100%',
            5: '110%',
            6: '120%',
        }

        # argument check
        aTaps = [0 for i in range(7)]
        try:
            if len(args) == 7:
                # 3-tap
                vIdInnerEye = 4
                aTaps[2] = ToInt(args[1])
                aTaps[3] = ToInt(args[2])
                aTaps[4] = ToInt(args[3])
            elif len(args) == 11:
                # 7-tap
                vIdInnerEye = 8
                aTaps[0] = ToInt(args[1])
                aTaps[1] = ToInt(args[2])
                aTaps[2] = ToInt(args[3])
                aTaps[3] = ToInt(args[4])
                aTaps[4] = ToInt(args[5])
                aTaps[5] = ToInt(args[6])
                aTaps[6] = ToInt(args[7])
            else:
                raise Exception()

            vLane      = ToInt(args[0])
            vInnerEye1 = ToInt(args[vIdInnerEye+0])
            vInnerEye2 = ToInt(args[vIdInnerEye+1])
            vSwing     = ToInt(args[vIdInnerEye+2])

            if vSwing not in aSwingTable:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PolarisB Config HTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %s\n' % aSwingTable[vSwing])

        # first, use DUT provided UDF command,
        #  if unsupported, will auto use *.dll provided API.
        vUdfId     = 3
        aWriteBuf  = ([vLane, self.aInterfaceTable['HTX']]              +
                      UintToList(aTaps[0],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[1],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[2],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[3],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[4],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[5],  16,self._rdi._cellBitWidth) +
                      UintToList(aTaps[6],  16,self._rdi._cellBitWidth) +
                      UintToList(vInnerEye1,16,self._rdi._cellBitWidth) +
                      UintToList(vInnerEye2,16,self._rdi._cellBitWidth) +
                      UintToList(vSwing,    16,self._rdi._cellBitWidth))
        vReadLen   = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if not bSuccess:
            # UDF command is unsupported by DUT, use *.dll provided API

            # get physical die & lane
            if vLane not in self._host:
                self.Printf(' (Invalid Input Arguments)\n')
                return False
            (vDie,vPhyLane) = self._host[vLane]

            bSuccess = self._inphi.example_config_eye(self._die[vDie], vPhyLane,
                                                      self.aInterfaceTable['HTX'],
                                                      aTaps[0], aTaps[1], aTaps[2], aTaps[3],
                                                      aTaps[4], aTaps[5], aTaps[6],
                                                      vInnerEye1, vInnerEye2,
                                                      vSwing)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_polarisb_set_mode(self, args):
        '''polarisb_set_mode <mode> <rate> --- PolarisB Set Mode
        <mode>: =0,  DUPLEX_RETIMER (PAM);
                =1,  DUPLEX_GEARBOX;
                =2,  LINE_RETIMER   (PAM);  (Line Side Loopback)
                =3,  HOST_RETIMER   (PAM);  (Host Side Loopback)
                =4,  LINE_PRBS      (PAM);
                =5,  HOST_PRBS      (PAM);
                =6,  DUAL_PRBS      (PAM);
                =7,  LINE_PRBS_EXT_HOST_LOOPBACK;
                =8,  HOST_PRBS_EXT_LINE_LOOPBACK;
                =9,  Reserved;
                =10, LINE_RETIMER   (NRZ);  (Line Side Loopback)
                =11, HOST_RETIMER   (NRZ);  (Host Side Loopback)
                =12, LINE_PRBS      (NRZ);
                =13, HOST_PRBS      (NRZ);
                =14, DUAL_PRBS      (NRZ);
                =15, DUPLEX_RETIMER (NRZ);
        <rate>: =0,  25.78125 Gbps; (KR4)
                =1,  26.56250 Gbps; (KP4)
                =2,  25.0     Gbps;
                =3,  20.625   Gbps;
                =4,  10.31250 Gbps;
                =5,   2.5     Gbps;
        '''

        # argument check
        try:
            if len(args) == 2:
                vMode = ToInt(args[0])
                vRate = ToInt(args[1])
                if vRate not in self.aRateTable:
                    raise Exception()
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        vRate = self.aRateTable[vRate]
        self.Printf(' PolarisB: Mode[%d], Rate[%d] ... \n' % (vMode,vRate))
        vUdfId    = 2
        aWriteBuf = [vMode] + UintToList(vRate,32,self._rdi._cellBitWidth)
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_polarisb_i(self, args):
        'polarisb_i --- PolarisB Init'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PolarisB Init ... \n')
        vUdfId    = 1
        aWriteBuf = []
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL
