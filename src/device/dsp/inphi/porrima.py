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
 *    Device-Gearbox library: Inphi-Porrima Related.
 * HISTORY:
 *   2019.01.31        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import csv
from ctypes import *
from xmlrpc.server import SimpleXMLRPCServer
from common import logger
from common.converter import *


class INPHI_GUI_SERVER(object):
    'creating an XML-RPC server that Inphi Explorer GUI can connect to'

    def __init__(self, vInterface, fPrint, sIP, vPort, vDie=-1, sName='porrima'):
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
            vRegVal = self._if.Read(vAddr, vOffset)
            self._log.Info('MDIOM_R: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
            vResult = self.INPHI_OK
        except AssertionError:
            self._log.Warn('MDIOM_R: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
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
            self._if.Write(vAddr, vOffset, [vRegVal])
            self._log.Info('MDIOM_W: %.4X.%.4X=%.4X' % (vAddr, vOffset, vRegVal))
            vResult = self.INPHI_OK
        except AssertionError:
            self._log.Warn('MDIOM_W: %.4X.%.4X=[FAIL]' % (vAddr, vOffset))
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

        for i in range(len(addrs)):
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

    def __init__(self, vInterface, fPrint, sName='porrima'):
        self._if     = vInterface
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

        (vAddr, vOffset) = self.remap_addr(die, addr)
        try:
            vRegVal = self._if.Read(vAddr, vOffset)
            self._log.Info('MDIOM_R: DIE[%.8X] %.4X.%.4X=%.4X'   % (die, vAddr, vOffset, vRegVal))
        except AssertionError:
            self._log.Warn('MDIOM_R: DIE[%.8X] %.4X.%.4X=[FAIL]' % (die, vAddr, vOffset))
            vRegVal = -1

        return vRegVal

    def reg_set(self, die, addr, data):
        """The XML-RPC call to write a register.

           @param die  [I] - The die to access as a hex string.
           @param addr [I] - The address to access as a hex string.
           @param data [I] - The data to write as a hex string.

           @return
           INPHI_OK on success, or INPHI_ERROR on failure.
        """

        (vAddr, vOffset) = self.remap_addr(die, addr)
        try:
            vRegVal = data
            self._if.Write(vAddr, vOffset, [vRegVal])
            self._log.Info('MDIOM_W: DIE[%.8X] %.4X.%.4X=%.4X'   % (die, vAddr, vOffset, vRegVal))
            vResult = self.INPHI_OK
        except AssertionError:
            self._log.Warn('MDIOM_W: DIE[%.8X] %.4X.%.4X=[FAIL]' % (die, vAddr, vOffset))
            vResult = self.INPHI_ERROR

        return vResult

    def printf(self, sMsg, bHighlight):
        sMsg = sMsg.decode()
        if bHighlight == 1:
            self._printf(sMsg, bHighlight=True)
        elif bHighlight == 2:
            self._printf(sMsg, bHighlight='white|lightred')
        else:
            self._printf(sMsg)

        return len(sMsg)


class Porrima(object):
    def preloop(self, vHwMap):
        self._hwMap = vHwMap
        self._die   = self._hwMap['die']
        self._line  = self._hwMap['line']
        self._host  = self._hwMap['host']

        # get DUT API version
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(3, [], self._rdi.calcDataLen(64))
        if not bSuccess:
            raise Exception('Get DUT API Version Failed!')
        vDllRev       = ListToUint(aReadBuf[:self._rdi.calcDataLen(32)], vWidth=self._rdi._cellBitWidth)
        sDllRev       = 'v%d.%d.%d' % ((vDllRev>>20)&0xF, (vDllRev>>16)&0xF, vDllRev&0xFFFF)
        self._ruleLen = ListToUint(aReadBuf[self._rdi.calcDataLen(32):], vWidth=self._rdi._cellBitWidth)
        self.Printf(' ')
        self.Printf(' DUT API Version: %s ' % sDllRev, bHighlight='black|lightgreen')
        self.Printf('\n')

        # init callback
        self._api_callback = INPHI_API_CALLBACK(self._rdi_MDIOM, self.Printf)
        REG_SET_FUNC = CFUNCTYPE(c_int, c_uint, c_uint, c_uint)
        self._reg_set_callback = REG_SET_FUNC(self._api_callback.reg_set)
        REG_GET_FUNC = CFUNCTYPE(c_int, c_uint, c_uint)
        self._reg_get_callback = REG_GET_FUNC(self._api_callback.reg_get)
        PRINTF_FUNC = CFUNCTYPE(c_int, c_char_p, c_int)
        self._printf_callback = PRINTF_FUNC(self._api_callback.printf)

        # register callback
        sDllName = 'porrima_%s.dll' % sDllRev
        try:
            self._inphi = CDLL(sDllName)
        except:
            raise Exception('Load DLL "%s" Failed!' % sDllName)
        self._inphi.por_reg_register(self._reg_set_callback, self._reg_get_callback, self._printf_callback)

        # supported interface
        self.aInterfaceTable = {
            'LRX'    : (1<<0),           # Line RX
            'LTX'    : (1<<1),           # Line TX
            'HRX'    : (1<<2),           # Host RX
            'HTX'    : (1<<3),           # Host TX
            'EG_FEC' : (1<<5),           # Egress FEC
            'IG_FEC' : (1<<6),           # Ingress FEC
            'ANY_FEC': ((1<<5)|(1<<6)),  # Any FEC
            'PSR'    : ((1<<2)|(1<<3)),  # PSR side
            'PKR'    : ((1<<0)|(1<<1)),  # PKR side
            'ALL'    : 0xFF,             # All
        }

    def do_porrima_xmlrpc_server(self, args):
        'porrima_xmlrpc_server {<port>} {<die>} --- Porrima Enable XML-RPC Server'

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
        server = INPHI_GUI_SERVER(self._rdi_MDIOM, self.Printf, '127.0.0.1', vPort, vDie)
        server.start()

        return self.CMD_RESULT_DONE

    def do_porrima_display_version(self, args):
        'porrima_display_version {<die>} --- Porrima Display Version'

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

    def do_porrima_dump_registers(self, args):
        'porrima_dump_registers {<die>} --- Porrima Dump All Registers'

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

    def do_porrima_dump_mcu_debug_log(self, args):
        'porrima_dump_mcu_debug_log {<die>} --- Porrima Dump MCU Debug Log'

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

    def do_porrima_dump_mcu_pc_log(self, args):
        'porrima_dump_mcu_pc_log <num_entries> {<die>} --- Porrima Dump MCU PC Log'

        # argument check
        try:
            if len(args) == 1:
                num_entries = ToInt(args[0])
                dieList     = self._die
            elif len(args) == 2:
                num_entries = ToInt(args[0])
                dieId       = ToInt(args[1])
                dieList     = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_mcu_pc_log(dieList[die], num_entries)

        return self.CMD_RESULT_DONE

    def do_porrima_dump_gpio(self, args):
        'porrima_dump_gpio {<die>} --- Porrima Dump GPIO'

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
            self._inphi.example_dump_gpio(dieList[die])

        return self.CMD_RESULT_DONE

    def do_porrima_dump_fec_pcs_stats(self, args):
        'porrima_dump_fec_pcs_stats <EG_FEC|IG_FEC> {<die>} --- Porrima Dump FEC PCS Stats'

        # argument check
        try:
            if len(args) == 1:
                interface = args[0]
                dieList   = self._die
            elif len(args) == 2:
                interface = args[0]
                dieId     = ToInt(args[1])
                dieList   = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
            if interface not in ['EG_FEC','IG_FEC']:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_fec_pcs_stats(dieList[die], self.aInterfaceTable[interface])

        return self.CMD_RESULT_DONE

    def do_porrima_dump_fec_pcs_status(self, args):
        'porrima_dump_fec_pcs_status <EG_FEC|IG_FEC> {<die>} --- Porrima Dump FEC PCS Status'

        # argument check
        try:
            if len(args) == 1:
                interface = args[0]
                dieList   = self._die
            elif len(args) == 2:
                interface = args[0]
                dieId     = ToInt(args[1])
                dieList   = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
            if interface not in ['EG_FEC','IG_FEC']:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_fec_pcs_status(dieList[die], self.aInterfaceTable[interface])

        return self.CMD_RESULT_DONE

    def do_porrima_dump_hrx_debug(self, args):
        'porrima_dump_hrx_debug {<die>} --- Porrima Dump HRX Configuration (for debug)'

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

    def do_porrima_dump_hrx_hist(self, args):
        'porrima_dump_hrx_hist {<die>} --- Porrima Dump HRX Histogram Data'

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

    def do_porrima_dump_hrx_pulse_resp(self, args):
        'porrima_dump_hrx_pulse_resp {<die>} --- Porrima Dump HRX Pulse Response'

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

    def do_porrima_dump_lrx_dsp_hist(self, args):
        '''porrima_dump_lrx_dsp_hist {<errgen>} {<die>} --- Porrima Dump LRX DSP Histogram Data
        <errgen>: =1, POR_RX_DSP_ERR_GEN1_NO_RC;
                  =2, POR_RX_DSP_ERR_GEN2_POST_RC;
                  =3, POR_RX_DSP_ERR_GEN_USE_DEFAULT; (default)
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
            self._inphi.example_dump_lrx_dsp_hist(dieList[die], vErrGen)

        return self.CMD_RESULT_DONE

    def do_porrima_dump_link_status(self, args):
        'porrima_dump_link_status {<die>} --- Porrima Dump Link Status'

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

    def do_porrima_dump_prbs_status(self, args):
        'porrima_dump_prbs_status <LRX|HRX> {<die>} --- Porrima Dump PRBS Status'

        # argument check
        try:
            if len(args) == 1:
                interface = args[0]
                dieList   = self._die
            elif len(args) == 2:
                interface = args[0]
                dieId     = ToInt(args[1])
                dieList   = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
            if interface not in ['LRX','HRX']:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')
            self._inphi.example_dump_rx_prbs_chk_status(dieList[die], self.aInterfaceTable[interface])

        return self.CMD_RESULT_DONE

    def do_porrima_write_lut_ltx(self, args):
        '''porrima_write_lut_ltx <ch> <lut_path> --- Porrima Write LUT for LTX
        <ch>       : LTX Lane Id; (start from 0)
        <lut_path> : LUT File Path;
        '''

        # argument check
        try:
            if len(args) != 2:
                raise Exception()

            vLane    = ToInt(args[0])
            vLutPath = args[1]

            if not os.path.exists(vLutPath):
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        lut = []
        with open(vLutPath,'r',encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
            for row in header:
                lut.append(int(row))

        lut_data = (c_int*len(lut)) ()
        for i in range(len(lut_data)):
            lut_data[i] = lut[i]

        self.Printf(' Porrima Write LUT for LTX [%d]:' % vLane)
        self.Printf('\n  -> LUT : %s\n' % ToStr(lut,'%d'))

        # get physical die & lane
        if vLane not in self._line:
            return self.CMD_RESULT_INVALID_ARGUMENT
        (vDie,vPhyLane) = self._line[vLane]

        self._inphi.example_write_lut(self._die[vDie], vPhyLane,
                                      self.aInterfaceTable['LTX'],
                                      len(lut_data),
                                      byref(lut_data))

        return self.CMD_RESULT_DONE

    def do_porrima_dump_rule(self, args):
        'porrima_dump_rule {<die>} --- Porrima Dump Current Rules'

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

    def do_porrima_config_ltx(self, args):
        '''porrima_config_ltx <ch> <tap0> <tap1> <tap2> {<tap3> <tap4> <tap5> <tap6>} <innerEye1> <innerEye2> <swing> --- Porrima Config LineTX
        <ch>       : LTX Lane Id; (start from 0)
        <tap0-6>   : Coefficient PreTap,       range: [-1000,1000],  where -1000 =  -1, 1000 = 1;
        <innerEye1>: Scale PAM lower InnerEye, range: [  500,1500],  where   500 = 0.5, 1500 = 1.5;
        <innerEye2>: Scale PAM upper InnerEye, range: [ 1500,2500],  where  1500 = 1.5, 2500 = 2.5;
        <swing>    : Tx Swing Adjustment:
                      =2, 80%;
                      =3, 90%;
                      =4, 100%;
                      =5, 110%;
                      =6, 120%;
        '''

        aSwingTable = {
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
            elif len(args) == 11:
                # 7-tap
                vIdInnerEye = 8
                aTaps[3] = ToInt(args[4])
                aTaps[4] = ToInt(args[5])
                aTaps[5] = ToInt(args[6])
                aTaps[6] = ToInt(args[7])
            else:
                raise Exception()

            vLane      = ToInt(args[0])
            aTaps[0]   = ToInt(args[1])
            aTaps[1]   = ToInt(args[2])
            aTaps[2]   = ToInt(args[3])
            vInnerEye1 = ToInt(args[vIdInnerEye+0])
            vInnerEye2 = ToInt(args[vIdInnerEye+1])
            vSwing     = ToInt(args[vIdInnerEye+2])

            if vSwing not in aSwingTable:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Porrima Config LTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %s\n' % aSwingTable[vSwing])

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

    def do_porrima_config_htx(self, args):
        '''porrima_config_htx <ch> <tap0> <tap1> <tap2> {<tap3> <tap4> <tap5> <tap6>} <innerEye1> <innerEye2> <swing> --- Porrima Config HostTX
        <ch>       : HTX Lane Id; (start from 0)
        <tap0-6>   : Coefficient PreTap,       range: [-1000,1000],  where -1000 =  -1, 1000 = 1;
        <innerEye1>: Scale PAM lower InnerEye, range: [  500,1500],  where   500 = 0.5, 1500 = 1.5;
        <innerEye2>: Scale PAM upper InnerEye, range: [ 1500,2500],  where  1500 = 1.5, 2500 = 2.5;
        <swing>    : Tx Swing Adjustment:
                      =2, 80%;
                      =3, 90%;
                      =4, 100%;
                      =5, 110%;
                      =6, 120%;
        '''

        aSwingTable = {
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
            elif len(args) == 11:
                # 7-tap
                vIdInnerEye = 8
                aTaps[3] = ToInt(args[4])
                aTaps[4] = ToInt(args[5])
                aTaps[5] = ToInt(args[6])
                aTaps[6] = ToInt(args[7])
            else:
                raise Exception()

            vLane      = ToInt(args[0])
            aTaps[0]   = ToInt(args[1])
            aTaps[1]   = ToInt(args[2])
            aTaps[2]   = ToInt(args[3])
            vInnerEye1 = ToInt(args[vIdInnerEye+0])
            vInnerEye2 = ToInt(args[vIdInnerEye+1])
            vSwing     = ToInt(args[vIdInnerEye+2])

            if vSwing not in aSwingTable:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Porrima Config HTX [%d]:\n' % vLane)
        self.Printf('  -> taps       : %s\n' % ToStr(aTaps,'%d'))
        self.Printf('  -> inner_eye1 : %d\n' % vInnerEye1)
        self.Printf('  -> inner_eye2 : %d\n' % vInnerEye2)
        self.Printf('  -> swing      : %s\n' % aSwingTable[vSwing])

        # get physical die & lane
        if vLane not in self._host:
            return self.CMD_RESULT_INVALID_ARGUMENT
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

    def do_porrima_set_mode(self, args):
        '''porrima_set_mode <op_mode> <ptcl_mode> <fec_mode> {<die>} --- Porrima Set Mode
        <op_mode>  : =0,  MISSION_MODE;
                     =1,  LINE_PRBS;
                     =2,  HOST_PRBS;
                     =3,  DUAL_PRBS;
                     =4,  LINE_PCS;
                     =5,  HOST_PCS;
                     =7,  SHALLOW_LINE_LOOPBACK;
                     =8,  SHALLOW_HOST_LOOPBACK;
                     =11, LINE_PRBS_EXT_HOST_LOOPBACK;
                     =12, HOST_PRBS_EXT_LINE_LOOPBACK;
        <ptcl_mode>: =0,  400G_KP8_TO_KP4;
                     =1,  200G_KP4_TO_KP2;
                     =2,  200G_KP4_TO_KP4;
                     =3,  200G_KP8_TO_KP2;
                     =4,  100G_KP2_TO_KP1;
                     =5,  100G_KP4_TO_KP1;
                     =6,  100G_KP4_TO_KP4;
                     =7,  100G_KR4_TO_KP1;
                     =8,  100G_KR4_TO_KP4;
                     =9,  100G_PCS4_TO_KP1;
                     =10, 100G_PCS4_TO_KP4;
                     =11, 100G_PCS4_TO_PCS4;
                     =12, 50G_KP1_TO_KP1;
                     =13, 50G_KP2_TO_KP1;
                     =14, 50G_PCS2_TO_KP1;
                     =15, 50G_KP2_TO_KP2;
                     =16, 50G_PCS2_TO_PCS2;
                     =17, 25G_KR1_TO_KP1;
                     =18, 25G_KP1_TO_KP1;
                     =19, 25G_PCS1_TO_PCS1;
                     =31, 200G_KP8_TO_KP4;
                     =32, 100G_KP4_TO_KP2;
                     =33, 100G_PCS4_TO_KR1;
                     =34, 100G_KR2_TO_KR1;
                     =35, 50G_KR2_TO_KR1;
                     =36, 50G_KR1_TO_KR1;
                     =37, 25G_KR1_TO_KR1;
        <fec_mode> : =0,  FEC_BYPASS;
                     =1,  FEC_REGEN;
                     =3,  FEC_TP_GEN;
        '''

        # argument check
        try:
            if len(args) == 3:
                vOpMode   = ToInt(args[0])
                vPtclMode = ToInt(args[1])
                vFecMode  = ToInt(args[2])
                dieList   = self._die
            elif len(args) == 4:
                vOpMode   = ToInt(args[0])
                vPtclMode = ToInt(args[1])
                vFecMode  = ToInt(args[2])
                dieId     = ToInt(args[0])
                dieList   = {}
                dieList[dieId] = self._die[dieId]
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        for die in dieList:
            if len(dieList) > 1:
                self.Printf('\n====================== Die [%d] ======================\n' % die, bHighlight='cyan')

            self.Printf(' Porrima: OpMode[%d], ProtocolMode[%d], FecMode[%d] ...\n' % (vOpMode,vPtclMode,vFecMode))
            vUdfId    = 2
            aWriteBuf = [vOpMode, vPtclMode, vFecMode, die]
            vReadLen  = 0
            (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
            if not bSuccess:
                break

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def do_porrima_i(self, args):
        'porrima_i {<die>} --- Porrima Init'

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

            self.Printf(' Porrima Init ...\n')
            vUdfId    = 1
            aWriteBuf = [die]
            vReadLen  = 0
            (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)
            if not bSuccess:
                break

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL
