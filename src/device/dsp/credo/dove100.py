"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2022      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Dove100 Entry.
 * HISTORY:
 *   2022.05.26        Karl.Ren          Create
 *
******************************************************************************
"""

import os
from ctypes import *
import device.dsp.credo.base.Dove100_400_SDK_Customer as _SDK
from common.converter import *

class DOVE(object):
    def preloop(self, interface, cfg):
        self._cfg = cfg
        path = os.path.dirname(os.path.abspath(__file__))
        self.script_path = os.path.join(path, '.\script')
        self.bin_path = os.path.join(path, '.\Bin')

        self.sdk = _SDK
        self.sdk.preloop(self, interface)
        self._if = interface
    
    def do_dove_load_script(self, args):
        'dove_load_script --- load script'
        try:
            self.sdk.load_setup(os.path.join(self.script_path, self._cfg['SCRIPT']))
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_is_fw_running(self, args):
        'dove_is_fw_running --- check fw is running'
        try:
            is_running =  self.sdk.is_fw_running()
            if is_running:
                self.printf('\n FW running', bHighlight='GREEN')
            else:
                self.printf('\n FW not run', bHighlight='RED')
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_read(self, args):
        'dove_read <reg_off> --- read 16-bit reg from 16-bit addr'
        try:
            if len(args) != 1:
                return self.CMD_RESULT_INVALID_ARGUMENT

            buf = self.sdk.chip.MdioRd(ToInt(args[0]))
            print('Read Value: 0x%.4x'% buf)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_write(self, args):
        'dove_write <reg_off> <data> --- write 16-bit reg to 16-bit addr'
        try:
            if len(args) != 2:
                return self.CMD_RESULT_INVALID_ARGUMENT
            self.sdk.chip.MdioWr(ToInt(args[0]), ToInt(args[1]))
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_fw_unload(self, args):
        'dove_fw_unload --- unload fw from dove_100'
        try:
            self.sdk.fw_unload()
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_load(self, args):
        'dove_fw_load --- load fw to dove_100'
        try:
            self.sdk.fw_load(fw_file_name = os.path.join(self.bin_path, self._cfg['DOVE_FW']))
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_ready(self, args):
        'dove_fw_ready <lane> [timeout] --- check fw is ready state'
        try:
            if len(args) != 1 and len(args) != 2:
                return self.CMD_RESULT_INVALID_ARGUMENT

            timeout = 10
            lane = ToInt(args[0])
            if len(args) == 2:
                timeout = ToInt(args[1])
            is_ready = self.sdk.fw_ready(lane, timeout)
            if is_ready == 0:
                self.printf('Not Ready', bHighlight='RED')
            else:
                self.printf('Ready', bHighlight='GREEN')
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_ready_p100(self, args):
        'dove_fw_ready_p100 <lane:0-1> [timeout] --- check fw is ready state for p100 fw '
        try:
            if len(args) != 1 and len(args) != 2:
                return self.CMD_RESULT_INVALID_ARGUMENT

            timeout = 20
            lane = ToInt(args[0])

            if len(args) == 2:
                timeout = ToInt(args[1])
            is_ready = self.sdk.fw_ready_p100(lane, timeout)
            if is_ready == 0:
                self.printf('Not Ready', bHighlight='RED')
            else:
                self.printf('Ready', bHighlight='GREEN')
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_envelope_p100(self, args):
        'dove_fw_envelope_p100 <lane:0-1> --- measure the envelop of the incoming signal'
        try:
            if len(args) != 1:
                return self.CMD_RESULT_INVALID_ARGUMENT

            lane = ToInt(args[0])
            self.sdk.fw_envelope_p100(lane)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_config_mode_dr1(self, args):
        """dove_fw_config_mode_dr1 <mode> ---  dr1 only
                mode 0 = prbs mode
                mode 1 = function mode ( CAUI-4 to KPFEC mode )
                mode 2 = fec bypass mode
                mode 6 = KRFEC to KPFEC function mode"""
        try:
            if len(args) != 1:
                return self.CMD_RESULT_INVALID_ARGUMENT

            mode = ToInt(args[0])
            self.sdk.fw_config_mode_dr1(mode)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_reset(self, args):
        """dove_reset sel<0-3> --- issue reset
                0:  software reset
                1:  register reset
                2:  logic reset
                3:  cpu reset
        """
        try:
            if len(args) != 1:
                return self.CMD_RESULT_INVALID_ARGUMENT

            if ToInt(args[0]) == 0:
                self.sdk.soft_reset()
            elif ToInt(args[0]) == 1:
                self.sdk.reg_reset()
            elif ToInt(args[0]) == 2:
                self.sdk.logic_reset()
            elif ToInt(args[0]) == 3:
                self.sdk.cpu_reset()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_init_pon(self, args):
        'dove_init_pon --- auto init dove100'
        try:
             self.do_dove_fw_unload('')
             self.sdk.soft_reset()
             self.do_dove_load_script('')
             self.do_dove_fw_load('')
             return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_switch_host_mode(self, args):
        """ dove_switch_host_mode <mode> --- Setting the host side ( NRZ or PAM4 )
                mode='pam4'        : selects PAM4 signaling at 53.12500 Gbps (26.56250 Gbaud)
            
                mode='pam4cpri'    : selects PAM4 signaling at 50.13504 Gbps (25.06752 Gbaud)
                
                mode='nrz'         : selects  NRZ signaling at 25.78125 Gbps
                
                mode='nrz26'       : selects  NRZ signaling at 26.56250 Gbps
                
                mode='nrzcpri24'   : selects  NRZ signaling at 24.33020 Gbps
                
                mode='nrzcpri25'   : selects  NRZ signaling at 25.0675 Gbps (50.13504/2.0)
                
                Args:
                    mode (str, optional): 'pam4', 'pam4cpri', 'nrz' or 'nrzcpri'
        """
        try:
            if len(args) != 1:
                return self.CMD_RESULT_INVALID_ARGUMENT

            mode_sel = args[0]
            self.sdk.switch_host_mode(mode_sel)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_tx_taps(self, args):
        """ dove_tx_taps <pre3> <pre2> <pre1> <main> <post1> <post2> <post3> <lane> --- 
                    Read or write the tx taps on the line side
                Args:
                    pre3 (int, optional): tx tap -3 weight
                    pre2 (int, optional): tx tap -2 weight
                    pre1 (int, optional): tx tap -1 weight
                    main (int, optional): tx main tap weight
                    post1 (int, optional): tx tap 1 weight
                    post2 (int, optional): tx tap 2 weight
                    post3 (int, optional): tx tap 3 weight
                    lane (int, optional): target lane

                Returns:
                    list: Returns the tx tap values ( f-3, f-2, f-1, f0, f1,f2, f3 )
        """    
        try:
            if len(args) == 8:
                self.sdk.tx_taps(ToInt(args[0]), ToInt(args[1]), ToInt(args[2]), ToInt(args[3]), 
                                 ToInt(args[4]), ToInt(args[5]), ToInt(args[6]), ToInt(args[7]))
            elif len(args) == 0:
                print(self.sdk.tx_taps())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT

            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_tx_taps_rule_check(self, args):
        """ dove_tx_taps_rule_check [lane] --- taps rule check
            Reads target lanes tx tap weight to determine if tx rule has been violated (abs(tap_sum))<=63

            Args:
                lane (int, optional):target lane

            Returns:
                list: (True if unviolated else false, tx tap sum)
        """   
        try:
            if len(args) == 1:
                rule = self.sdk.tx_taps_rule_check(ToInt(args[0]))
            elif len(args) == 0:
                rule = self.sdk.tx_taps_rule_check()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            print(rule)
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_tx(self, args):
        """ dove_tx [lane] --- Get dove tx setting
                quick print out of target lane's tx parameters

            Args:
                lane (int, optional): target lane
        """   
        try:
            if len(args) == 1:
                self.sdk.tx(ToInt(args[0]))
            elif len(args) == 0:
                self.sdk.tx()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_rx(self, args):
        """ dove_rx [lane] --- Get dove rx setting
                host side pam4 reciever parameter print out

                Args:
                    lane (int, optional): target lane
        """   
        try:
            if len(args) == 1:
                self.sdk.rx(ToInt(args[0]))
            elif len(args) == 0:
                self.sdk.rx()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_ffe_p100(self, args):
        """ dove_ffe_p100 [lane] --- Read line side ffe tap values

                Args:
                    lane (int, optional): target lane. Defaults to 0.
                    print_en (bool, optional): print enable control. Defaults to True.
                    
                Returns:
                    dict: array of all FFE for target line side line
        """    
        try:
            if len(args) == 1:
                print(self.sdk.ffe_p100(lane = ToInt(args[0])))
            elif len(args) == 0:
                print(self.sdk.ffe_p100())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_dump_opt_p100(self, args):
        """ dove_dump_opt_p100 [lane] --- dupm opt """
        try:
            if len(args) == 1:
                self.sdk.fw_dump_opt_p100(lane = ToInt(args[0]))
            elif len(args) == 0:
                self.sdk.fw_dump_opt_p100()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    
    def do_dove_tx_prbs_en(self, args):
        """ dove_tx_prbs_en [en] [lane] --- read or write target lane tx prbs enable status

                Args:
                    en (int, optional): tx prbs en Defaults to None.
                    lane (int, optional): target lane

                Returns:
                    int: lane prbs enable status """
        try:
            if len(args) == 2:
                print(self.sdk.tx_prbs_en(ToInt(args[0]), ToInt(args[1])))
            elif len(args) == 0:
                print(self.sdk.tx_prbs_en())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_tx_prbs_mode(self, args):
        """ dove_tx_prbs_mode [pat] [lane] --- write target lane tx prbs pattern

                Args:
                    pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
                    lane (int, optional): target lane

                Returns:
                    str: tx prbs mode
                """    
        try:
            if len(args) == 2:
                print(self.sdk.tx_prbs_mode(args[0], ToInt(args[1])))
            elif len(args) == 0:
                print(self.sdk.tx_prbs_mode())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_rx_prbs_mode(self, args):
        """ dove_rx_prbs_mode [pat] [lane] --- read lane rx prbs checker ( checks if user in in PAM4 or NRZ mode)

                Args:
                    pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
                    lane (int, optional): target lane

                Returns:
                    tuple: (rx prbs checker status,rx prbs mode)
                """    
        try:
            if len(args) == 2:
                print(self.sdk.rx_prbs_mode(args[0], ToInt(args[1])))
            elif len(args) == 0:
                print(self.sdk.rx_prbs_mode())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_prbs_checker_pu(self, args):
        """ dove_prbs_checker_pu [en] [lane] --- get prbs """
        try:
            if len(args) == 2:
                self.sdk.prbs_checker_pu(ToInt(args[0]), ToInt(args[1]))
            elif len(args) == 0:
                self.sdk.prbs_checker_pu()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_ber(self, args):
        """ dove_ber [lane] [rst] [t] --- calculate host side pam4 ber

                Args:
                    lane (int, optional): [description]. target lane
                    rst (int, optional): option to clear prbs count register before ber collection
                    t (int, optional): time to collect ber in seconds
                    print_en (bool, optional): print enable by true or false
                Returns:
                    float: calculated ber
                """    
        try:
            if len(args) == 3:
                print(self.sdk.ber(ToInt(args[0]), ToInt(args[1]), ToInt(args[2]), print_en = True))
            elif len(args) == 0:
                print(self.sdk.ber())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_ber_demux(self, args):
        """ dove_ber_demux [lane] [rst] [t] [ber_per_lane] --- calculate host side pam4 ber demuxed

                Args:
                    lane (list, optional): target lane
                    rst (int, optional): option to clear prbs count register before ber collection
                    t (int, optional): time to collect ber in seconds
                    ber_per_lane (int, optional): option to return raw ber in addition to ber_dem
                    print_en (bool, optional): print enable by true or false
                Returns:
                    float/list: ber_demuxed,calculated ber; or just ber_demuxed
                """ 
        try:
            if len(args) == 4:
                print(self.sdk.ber_demux(ToInt(args[0]), ToInt(args[1]), ToInt(args[2]), ToInt(args[3]), print_en = True))
            elif len(args) == 0:
                print(self.sdk.ber_demux())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_serdes_params_uni(self, args):
        """ dove_serdes_params_uni [mode] [lane] [skip_header] [dr4_mode] --- base serdes parameter print out tool to be called by other functions; 

                Args:
                    mode (str, optional): target side; host only Defaults to 'Host'.
                    lane (int, optional): target lane
                    skip_header (int, optional): print options:
                                                                1: print header along with lane
                                                                0: print lane info only
                    dr4_mode (int, optional): 1:True 0:False; Used for special lane mapping
                """    
        try:
            if len(args) == 4:
                self.sdk.serdes_params_uni(ToInt(args[0]), ToInt(args[1]), ToInt(args[2]), ToInt(args[3]))
            elif len(args) == 0:
                self.sdk.serdes_params_uni()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_ber_p100(self, args):
        """ dove_fw_ber_p100 [lane] [time] --- Firmware command to measure the ber of the 100G PAM4 signal. Prints the BER result for 106.25Gb/s

                Args:
                    lane (int, optional): Target lane to issue fw command. Defaults to 0.
                    time (int, optional): Measurement time in seconds. Defaults to 1.
                    
                """    
        try:
            if len(args) == 2:
                self.sdk.fw_ber_p100(ToInt(args[0]), ToInt(args[1]))
            elif len(args) == 0:
                self.sdk.fw_ber_p100()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_fw_dump_opt_p100(self, args):
        """ dove_fw_dump_opt_p100 [lane] --- dump opt of p100

                Args:
                    lane  (int, optional): Target lane to issue fw command. Defaults to 0.
                """    
        try:
            if len(args) == 1:
                self.sdk.fw_dump_opt_p100(lane = ToInt(args[0]))
            elif len(args) == 0:
                self.sdk.fw_dump_opt_p100()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_serdes_params_p100(self, args):
        """ dove_serdes_params_p100 [lane] --- Parameter Display for show the status of the line side receiver settings

                Args:
                    lane (int, optional): Target lane to issue fw command. Defaults to 0.
                """    
        try:
            if len(args) == 1:
                self.sdk.serdes_params_p100(lane = ToInt(args[0]))
            elif len(args) == 0:
                self.sdk.serdes_params_p100()
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_serdes_params_all(self, args):
        """ dove_serdes_params_all--- Printout serdes parameters for all 4 lanes """    
        try:
            self.sdk.serdes_params_all()
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_serdes_params_dr1(self, args):
        """ dove_serdes_params_dr1--- Parameter Display for DR1 related lanes ( 1 lane line side & 4 lanes host side ) receiver settings """    
        try:
            self.sdk.serdes_params_dr1()
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_serdes_params_pon(self, args):
        """ dove_serdes_params_pon--- Parameter Display for DR1 related lanes ( 1 lane line side & 4 lanes host side ) receiver settings """    
        try:
            self.sdk.serdes_params_pon()
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    def do_dove_prbs_mode_p100(self, args):
        """ dove_prbs_mode_p100 [tx] [rx] [lane] --- read or write target lane's tx and rx prbs mode (line side )

                Args:
                    tx (str, optional): PRBS9, PRBS13, PRBS15, PRBS31
                    rx (str, optional): PRBS9, PRBS13, PRBS15, PRBS31
                    lane (int, optional): target lane

                Returns:
                    list: (tx prbs mode, rx prbs mode)
                """    
        try:
            if len(args) == 3:
                print(self.sdk.prbs_mode_p100(args[0], args[1], ToInt(args[2])))
            elif len(args) == 0:
                print(self.sdk.prbs_mode_p100())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL
    def do_dove_rx_prbs_mode_p100(self, args):
        """ dove_rx_prbs_mode_p100 [prbs_sel] [lane] --- read lane rx prbs checker ( checks if user in in PAM4 or NRZ mode) for line side

                Args:
                    pat (str, optional): 0:'PRBS7',1:'PRBS9',2:'PRBS11',3:'PRBS13',4:'PRBS15',5:'PRBS23',6:'PRBS31', Defaults to None.
                    lane (int, optional): target lane

                Returns:
                    tuple: (prbs mode enable , rx prbs mode)
                """
        try:
            if len(args) == 2:
                print(self.sdk.rx_prbs_mode_p100(args[0], ToInt(args[1])))
            elif len(args) == 0:
                print(self.sdk.rx_prbs_mode_p100())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

    def do_dove_tx_prbs_mode_p100(self, args):
        """ dove_tx_prbs_mode_p100 [pat] [lane] ---Set or Read lane Tx prbs pattern selection for line side lanes

                Args:
                    pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
                    lane (int, optional): target lane

                Returns:
                    tuple: (prbs mode enable , Tx prbs mode)
                """    
        try:
            if len(args) == 2:
                print(self.sdk.tx_prbs_mode_p100(args[0], ToInt(args[1])))
            elif len(args) == 0:
                print(self.sdk.tx_prbs_mode_p100())
            else:
                return self.CMD_RESULT_INVALID_ARGUMENT
            
            return self.CMD_RESULT_DONE
        except:
            return self.CMD_RESULT_FAIL

