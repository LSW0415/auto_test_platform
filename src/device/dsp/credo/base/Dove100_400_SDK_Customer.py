######################################### CHANGE LIST ###########################################
# Based on Credo Rev 0.20 

import numpy as np
from numpy import load
import sys, os, re, time,struct,datetime
global tp_list # Update inside function: define_tp()
sys.path.append(r'../') # test script should run from TestScript folder
import math

from collections import OrderedDict, namedtuple
import functools
import matplotlib.pyplot as plt
import random
import device.dsp.credo.base.credo_low_api as LibBase #L0
from device.dsp.credo.base.regmap import load_regmap, saveUsedRegsToFile, saveAllRegsToFile, load_Regs #L1


chip_name = 'DoveDR1'
####### REG DEFINITIONS ######
REG_MAGIC         = 0x9814

REG_CMD           = 0x9815
REG_CMD_DETAL     = 0x9816

REG_FW_REG_VALUE  = 0x9812
REG_DATA          = 0x9F00

REG_FW_CTRL_MUX   = 0x980f
REG_FW_MUX        = 0x9811
##############################

#=========== Serdes DSP / DTL Global Settings End ==============

gLane = 0
dove_size = 0
gSlice0=None
gSlice1=None
chip=None
def preloop(self, interface):
        global chip
        chip = LibBase
        chip.preloop(interface, self._cfg['PHY'])
        path = os.path.dirname(os.path.abspath(__file__))
        global gPhy
        load_Regs(self, self._cfg['NAME'], chip, textFilePath = os.path.join(self.script_path, self._cfg['REG_MAP']))
        gPhy = self._cfg['PHY']

def unsigned(n):
    """Takes input and returns

    Args:
        n (int): any int

    Returns:
        int: simply returns n without modification
    """    
    return n

def unsigned_hex(n):
    """Converts int to hex in string

    Args:
        n (int): Any int to convert to string hex

    Returns:
        str: Hex equivalent of input
    """    
    return '0x%04X' % n

def signed(n, width=16):
    """Takes unsigned int and bit witdth to calculte signed version

    Args:
        n (int): unsigned integer value to convert to signed
        width (int, optional): bit width of field Defaults to 16.

    Returns:
        int: signed int
    """    
    if n&(1<<(width-1)):
        n -= (1<<width)
    return n



def twos_to_int(twos_val, bitWidth):
    """converts two's compliment value to interger format

    Args:
        twos_val (int): value to convert
        bitWidth (int): bit field width

    Returns:
        int: converted value
    """    
    return twos_val - int((twos_val << 1) & 2**bitWidth)

def int_to_twos(value, bitWidth):
    """converts integer to two's compliment

    Args:
        value (int): integer to be converted
        bitWidth (int): bit field width

    Returns:
        int: converted value
    """    
    #return value - int((value << 1) & 2**bitWidth)
    return (2**bitWidth + value) & (2**bitWidth - 1)

def bin_gray(bb = 0):
    """binary to graycode converter

    Args:
        bb (int, optional): binary value in int to be convertd

    Returns:
        int: converted value
    """    
    gg = bb ^ (bb >> 1)
    return gg
    
def gray_bin(num = 0):
    """graycode to binary(int) converter

    Args:
        num (int, optional): graycoded value to be converted

    Returns:
        int: converted value
    """    
    mask = num
    while(mask != 0):
        mask = mask >> 1
        num = num ^ mask;
    return num


def rreg(addr):
    """read from a register address, or register field

    Args:
        addr (int): register address

    Returns:
        int: value of read register field
    """    
    '''
    
    '''
    if type(addr) == int:
        return chip.MdioRd(addr)
    elif type(addr) == list:
        val = 0
        i = 0
        while(i  < (len(addr)-1)):
            addr_1 = addr[i]
            val_tmp = chip.MdioRd(addr_1)
            i += 1
            mask = sum([1<<bit for bit in range(addr[i][0], addr[i][-1]-1, -1)])
            val_tmp = (val_tmp & mask)>>addr[i][-1]
            val = (val<<(addr[i][0]-addr[i][-1]+1)) + val_tmp
            i += 1
        return val
    else:
        print("\n***Error reading register***")
        return -1

gUsb = None
gPhy = None
gmdio = None
  
def update_connection_status(phy,usb,mdio):
    """Updates global connected usb/phy variables to keep track of which phy / usb is used

    Args:
        phy (int): connected phy address number
        usb (int): connected usb port number
    """    
    global gUsb
    global gPhy
    global gmdio
    gUsb = usb
    gPhy = phy
    gmdio = mdio
  
def Slice(phy_addr=None,usb_sel=None,mdio=None,print_en=True):
    """Connect to device by providing phy_addr, usb_sel, and mdio
    
    Args:
        phy_addr (int): target connect phy address; if empty, use previous
        usb_sel  (int): target connect usb port; if empty; use previous
        mdio     (int): desired action, 1 connect; 0 disconnect
    """
    if phy_addr == None:phy_addr = gPhy
    if usb_sel == None:usb_sel = gUsb
    if mdio == None:mdio = gmdio
    if chip.connected:
        if print_en: print('already connected, disconnecting first')
        chip.disconnect()
    try: 
        chip.connect(phy_addr=phy_addr, usb_sel=usb_sel, mdio=mdio)
        if (rreg(0x8000) == 0x106b)or(rreg(0x8000) == 0x906b)or(rreg(0x8000) == 0x1aeb)or(rreg(0x8000) == 0x9aeb):
            if print_en:
                print(('Connected with Valid Reg Read Slice(phy_addr=%s,usb_sel=%s,mdio=%s)'%(phy_addr,usb_sel,mdio)))
                print(('CONNECTED TO Slice %s'%phy_addr))
            update_connection_status(phy_addr,usb_sel,mdio)
            return True
        else:
            if print_en:print(('Connected with INVALID Reg Read (Phy%s,Usb_sel%s)'%(phy_addr,usb_sel)))
            return False
    except:
        if print_en:print(('Failed to Connect to (Phy%s,Usb_sel%s)'%(phy_addr,usb_sel)))
        return False

def reg(addr):
    """Read register address value and prints as string hex format

    Args:
        addr (int): register address to read
    """    
    print((hex(rreg(addr))))

def wreg(addr, val):
    """write to a register address, or register field

    Args:
        addr (int): register address to overwrite
        val (int): register overwrite value
    """    

    if type(addr) == int:
        chip.MdioWr(addr, val)
    elif type(addr) == list:
        addr_1 = addr[0]
        val_old = chip.MdioRd(addr_1)
        mask = sum([1<<bit for bit in range(addr[1][0], addr[1][-1]-1, -1)])
        val_new = (val_old & ~mask) + (val<<addr[1][-1] & mask)
        chip.MdioWr(addr_1, val_new)
    else:
        print("\n***Error writing register***")

def wregBits(addr, bits, val):
    """write to register address field

    Args:
        addr (int): register address to overwrite
        bits (list): list of [msb bit, lsb bit] of overwrite field
        val (int): register address field value to overwrite
    """    

    addr = [addr, bits]
    wreg(addr, val)

def rregBits(addr, bits):
    """read register addresss by field

    Args:
        addr (int): register address to read
        bits (list): list of bits to read [msb,lsb]

    Returns:
        int: register bit field value
    """    
    addr = [addr, bits]
    return rreg(addr)

def save_setup(filename = None):
    """Save all device register to textfile

    Args:
        filename (string, optional): Desired save file name. Defaults to None.
    """    

    timestr = time.strftime("%Y%m%d_%H%M%S")
    if filename == None:
        filename = chip_name + '_Reg_Setup_' + timestr + '.txt'
    path = r'../Scripts/'
    if not os.path.exists(path):
        os.mkdir(path)
    filename = os.path.join(path, filename)
    log = open(filename, 'w')
    log.write('\n#---------------------------------------------'),
    log.write('\n# %s' % filename),
    log.write("\n# %s" % time.asctime())
    log.write('\n#---------------------------------------------\n'),
    log.close()
      
    
    reg_group_dump(0x9f00, list(range(0x00, 0x100, 1)), 'MCU Registers', filename)
    reg_group_dump(0x9800, list(range(0x00, 0x031, 1)), 'RAPTOR_DR4_REG', filename)
    reg_group_dump(0x3c00, list(range(0x00, 0x100, 1)), 'Top PLL registers', filename)
    reg_group_dump(0x9100, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9300, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9500, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9B00, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9000, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9200, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x9400, list(range(0xA0, 0xBD, 1)),  'Reserved', filename)
    reg_group_dump(0x9A00, list(range(0x00, 0x100, 1)), 'Reserved', filename)
    reg_group_dump(0x8000, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane0', filename)
    reg_group_dump(0x8100, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane0', filename)
    reg_group_dump(0x8200, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane1', filename)
    reg_group_dump(0x8300, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane1', filename)
    reg_group_dump(0x8400, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane2', filename)
    reg_group_dump(0x8500, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane2', filename)
    reg_group_dump(0x8600, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane3', filename)
    reg_group_dump(0x8700, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane3', filename)


def reg_group_dump(base_addr, addr_range, addr_name, filename):
    """dump rergisters range to text file

    Args:
        base_addr (int): regsiter offset for target lane
        addr_range (list): range of registers to log
        addr_name (str): register block name for logging purposes
        filename (str): filname to log to
    """    
    log = open(filename, "a+")
    log.write('\n\n#---------------------------------------------')
    log.write('\n#%s (R%04X to R%04X)' % (addr_name, base_addr + addr_range[0], base_addr + addr_range[-1]) )
    log.write('\n#Addr Value')
    log.write('\n#---------------------------------------------\n'),

    for i in addr_range:
        addr = base_addr + i
        val = rreg(addr)
        log.write("%04X %04X\n" % (addr, val))
    if base_addr == 0x3c00:
        val = rreg(base_addr+1)
        #val_n = val & 0xfffb
        log.write("%04X %04X # TOP PLL PU [2] toggle\n" % (base_addr+1, val))
        val = rreg(base_addr + 12)
        val_n = val & 0x7fff
        log.write("%04X %04X # SDM reset toggle\n" % (base_addr+12, val_n))
        log.write("%04X %04X # SDM reset toggle\n" % (base_addr+12, val))
    if base_addr in (0x8000, 0x8200, 0x8400, 0x8600, 0x9400, 0x9410):
        for offset in (0xa0,):
            val = rreg(base_addr + offset)
            if val&0x2000 != 0x0: # 0=normal data
                log.write("%04X %04X # TX toggle\n" % (base_addr+offset, 0x8100))
                log.write("%04X %04X # TX toggle\n" % (base_addr+offset, val))
    log.write("\n")
    log.close()
    
    
def amn_print(dict,header=True,buffer = 1):
    """ Prints in formatted fashion; used by fw_ctrl and serdes_params_xx

    Args:
        dict (dictionary): dict with 2-3 item list per key. item 0 = header; item 1 = value; item 2 = discription (optional)
        header (bool, optional): True: prints only header (item 0)
                                 'both': prints header and value (item0 and item 1)
                                 else: prints ONLY value line and description line (item 1 and item 2)
        buffer (int, optional): [description]. Defaults to 1.
    """    
    #dictionary based print
    # key = index
    # value = [param name,parameter value]
    
    discriptor = len(dict[0])
    
    if header == True: # print only headers
        for key in dict.keys():
            print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][0]), end=' ')
        print('|')
        
    elif header == 'both':
        for key in dict.keys():
            print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][0]), end=' ')
        print('|')
        for key in dict.keys():
            if 'ber' in dict[key][0]: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][1]), end=' ') 
            else: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][1]), end=' ')
        print('|')
        if discriptor == 3:
            for key in dict.keys():
                if 'ber' in dict[key][0]: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][3]), end=' ') 
                else: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][2]), end=' ')
            print('|')
    else:
        for key in dict.keys():
            if 'ber' in dict[key][0]: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][1]), end=' ') 
            else: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][1]), end=' ')
        print('|')
        
        if discriptor == 3:
            for key in dict.keys():
                if 'ber' in dict[key][0]: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][2]), end=' ') 
                else: print(('|{0:%s}'%(len(dict[key][0])+buffer)).format(dict[key][2]), end=' ')
            print('|')
####################################################################################################
# copy_lane(source_lane, destination_lane)
#
# This function copies one lanes register to another lane, addr by addr
####################################################################################################
def copy_lane(base_addr_1, base_addr_2):
    """mimics registers of 1 register offset to another.

    Args:
        base_addr_1 (int): register offset to copy (offset example 0x8000)
        base_addr_2 (int): register offset to paste to (offset example 0x8200)
    """    

    first_addr=0x000
    last_addr =0x0FF

    for addr in range(first_addr, last_addr+1, +1):
        val=rreg(addr+base_addr_1)
        wreg(addr+base_addr_2, val)



def load_setup(filename = ""):
    """generic function to load register and value pairs

    Args:
        filename (str, optional): target file name. Defaults to "".
    """    
    try:
        f=open("%s"%filename, 'r')
        script = f.read()
        f.close()
    except IOError:
        print(("\n***Error: Can't Find Register Setup File: %s***\n" %filename))
        return
    insts = re.findall("^[\da-fA-F]{4}[ \t]+[\da-fA-F]{4}", script, flags = re.MULTILINE)
    insts = [(int(t[0:4], 16), int(t[5:], 16)) for t in insts]
    # convert extracted texts to 16-bit integers addr and data
    for inst in insts:
        chip.MdioWr(inst[0], inst[1])
        print('.', end = '')
        sys.stdout.flush()
    f=open("%s"%filename, 'r')
    dsp_toggle() # init all the DSP FFE and DFE values
    bp_clear()   # clear all prior breakpoints set by user in script
    #for x in f:
    #    if "#cm1_val" in x:
    #        cm1_val = x.split(':')[1]
    #        ffe_force_cm1_p100(int(cm1_val),lane=0)
    
    f.close()
    print(("\n...Successfully Loaded Register Setup File: %s" %filename))
    dis_tp()
    
def define_tp_Dove():
    # for Dove
    global tp_list
    global product_name
    global Vsensor_base_addr
    
    

    product_name='Dove'#'Quail'
    Vsensor_base_addr = 0xD000 #  RaptorDR4's On-chip Vsensor. Used for measuring test point output voltage

    tp_list=[]
    if dove_size == 1: # 0 is dove 100 / 1 is dove 400
                 #TEST GROUP NAME                                  [NUM_TPs], [TP Enable],[GRP Num],      [TP Mode] (PGATE,PMOS,NMOS)
        tp_list.append(['PLL_FSYN'                                         ,32, 0xF004,[1],0xF004,[6,2]   ,0xF004,[9,7]  ]) #0 Top PLL Registers
        tp_list.append(['Finch_ana_reg_rx_pll_0'                           ,32, 0x91f9,[3],0x91f9,[8,4]   ,0x91f9,[11,9]  ]) #1 Finch_Rx_pll_ANA_100G_Lane0
        tp_list.append(['Finch_ana_reg_rx_pll_1'                           ,32, 0x93f9,[3],0x93f9,[8,4]   ,0x93f9,[11,9]  ]) #2 Finch_Rx_pll_ANA_100G_Lane1
        tp_list.append(['Finch_ana_rx_0'                                   ,64, 0x91e4,[6],0x91e4,[12,7]  ,0x91e4,[15,13]  ]) #3 Finch_Rx_ANA_100G_Lane0
        tp_list.append(['Finch_ana_rx_1'                                   ,64, 0x93e4,[6],0x93e4,[12,7]  ,0x93e4,[15,13]  ]) #4 Finch_Rx_ANA_100G_Lane1
        
        tp_list.append(['Quail_tx_Pelican_ana_reg_0'                       ,32, 0x95b9,[7],0x95b9,[12,8]  ,0x95b9,[15,13]  ]) #5 Quail_TxANA_100G_Lane0
        tp_list.append(['Quail_tx_Pelican_ana_reg_1'                       ,32, 0x97b9,[7],0x97b9,[12,8]  ,0x97b9,[15,13]  ]) #6 Quail_TxANA_100G_Lane1
        
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_0'                    ,32, 0x81b9,[7],0x81b9,[12,8]  ,0x81b9,[15,13]  ]) #7 Condor_LP_50G_Tx_pll_Lane0
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_1'                    ,32, 0x83b9,[7],0x83b9,[12,8]  ,0x83b9,[15,13]  ]) #8 Condor_LP_50G_Tx_pll_Lane1
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_2'                    ,32, 0x85b9,[7],0x85b9,[12,8]  ,0x85b9,[15,13]  ]) #9 Condor_LP_50G_Tx_pll_Lane2
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_3'                    ,32, 0x87b9,[7],0x87b9,[12,8]  ,0x87b9,[15,13]  ]) #10 Condor_LP_50G_Tx_pll_Lane3
        tp_list.append(['Pelican_ana_reg_tx_lane_0'                        ,16, 0x81b6,[8],0x81b6,[12,9]  ,0x81b6,[15,13]  ]) #11 Condor_LP_50G_Tx_Lane0
        tp_list.append(['Pelican_ana_reg_tx_lane_1'                        ,16, 0x83b6,[8],0x83b6,[12,9]  ,0x83b6,[15,13]  ]) #12 Condor_LP_50G_Tx_Lane1
        tp_list.append(['Pelican_ana_reg_tx_lane_2'                        ,16, 0x85b6,[8],0x85b6,[12,9]  ,0x85b6,[15,13]  ]) #13 Condor_LP_50G_Tx_Lane2
        tp_list.append(['Pelican_ana_reg_tx_lane_3'                        ,16, 0x87b6,[8],0x87b6,[12,9]  ,0x87b6,[15,13]  ]) #14 Condor_LP_50G_Tx_Lane3
        
        tp_list.append(['Pelican_ana_reg_rx_lane_0'                        ,128, 0x80f9,[12],0x80ec,[15,9] ,0x80e4,[3,1]  ]) #15 Condor_LP_50G_Rx_pll_Lane0
        tp_list.append(['Pelican_ana_reg_rx_lane_1'                        ,128, 0x82f9,[12],0x82ec,[15,9] ,0x82e4,[3,1]  ]) #16 Condor_LP_50G_Rx_pll_Lane1
        tp_list.append(['Pelican_ana_reg_rx_lane_2'                        ,64, 0x84f9,[12],0x84ec,[14,9] ,0x84e4,[3,1]  ]) #17 Condor_LP_50G_Rx_pll_Lane2
        tp_list.append(['Pelican_ana_reg_rx_lane_3'                        ,64, 0x86f9,[12],0x86ec,[14,9] ,0x86e4,[3,1]  ]) #18 Condor_LP_50G_Rx_pll_Lane3
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_0'                    ,32, 0x80f9,[3],0x80f9,[8,4]  ,0x80f9,[11,9]  ]) #19 Condor_LP_50G_Rx_Lane0
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_1'                    ,32, 0x82f9,[3],0x82f9,[8,4]  ,0x82f9,[11,9]  ]) #20 Condor_LP_50G_Rx_Lane1
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_2'                    ,32, 0x84f9,[3],0x84f9,[8,4]  ,0x84f9,[11,9]  ]) #21 Condor_LP_50G_Rx_Lane2
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_3'                    ,32, 0x86f9,[3],0x86f9,[8,4]  ,0x86f9,[11,9]  ]) #22 Condor_LP_50G_Rx_Lane3
        
    else:
        tp_list.append(['PLL_FSYN'                                         ,32, 0xF004,[1],0xF004,[6,2]   ,0xF004,[9,7]  ]) #0 Top PLL Registers
        tp_list.append(['Finch_ana_reg_rx_pll_0'                           ,32, 0x93f9,[3],0x93f9,[8,4]   ,0x93f9,[11,9]  ]) #1 Finch_Rx_pll_ANA_100G_Lane0
        tp_list.append(['Finch_ana_reg_rx_pll_1'                           ,32, 0x91f9,[3],0x91f9,[8,4]   ,0x91f9,[11,9]  ]) #2 Finch_Rx_pll_ANA_100G_Lane1
        tp_list.append(['Finch_ana_rx_0'                                   ,64, 0x93e4,[6],0x93e4,[12,7]  ,0x93e4,[15,13]  ]) #3 Finch_Rx_ANA_100G_Lane0
        tp_list.append(['Finch_ana_rx_1'                                   ,64, 0x91e4,[6],0x91e4,[12,7]  ,0x91e4,[15,13]  ]) #4 Finch_Rx_ANA_100G_Lane1
        
        tp_list.append(['Quail_tx_Pelican_ana_reg_0'                       ,32, 0x97b9,[7],0x97b9,[12,8]  ,0x97b9,[15,13]  ]) #5 Quail_TxANA_100G_Lane0
        tp_list.append(['Quail_tx_Pelican_ana_reg_1'                       ,32, 0x95b9,[7],0x95b9,[12,8]  ,0x95b9,[15,13]  ]) #6 Quail_TxANA_100G_Lane1
        
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_0'                    ,32, 0x81b9,[7],0x81b9,[12,8]  ,0x81b9,[15,13]  ]) #7 Condor_LP_50G_Tx_pll_Lane0
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_1'                    ,32, 0x83b9,[7],0x83b9,[12,8]  ,0x83b9,[15,13]  ]) #8 Condor_LP_50G_Tx_pll_Lane1
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_2'                    ,32, 0x85b9,[7],0x85b9,[12,8]  ,0x85b9,[15,13]  ]) #9 Condor_LP_50G_Tx_pll_Lane2
        tp_list.append(['Pelican_ana_reg_tx_pll_lane_3'                    ,32, 0x87b9,[7],0x87b9,[12,8]  ,0x87b9,[15,13]  ]) #10 Condor_LP_50G_Tx_pll_Lane3
        tp_list.append(['Pelican_ana_reg_tx_lane_0'                        ,16, 0x81b6,[8],0x81b6,[12,9]  ,0x81b6,[15,13]  ]) #11 Condor_LP_50G_Tx_Lane0
        tp_list.append(['Pelican_ana_reg_tx_lane_1'                        ,16, 0x83b6,[8],0x83b6,[12,9]  ,0x83b6,[15,13]  ]) #12 Condor_LP_50G_Tx_Lane1
        tp_list.append(['Pelican_ana_reg_tx_lane_2'                        ,16, 0x85b6,[8],0x85b6,[12,9]  ,0x85b6,[15,13]  ]) #13 Condor_LP_50G_Tx_Lane2
        tp_list.append(['Pelican_ana_reg_tx_lane_3'                        ,16, 0x87b6,[8],0x87b6,[12,9]  ,0x87b6,[15,13]  ]) #14 Condor_LP_50G_Tx_Lane3
        
        tp_list.append(['Pelican_ana_reg_rx_lane_0'                        ,128, 0x80f9,[12],0x80ec,[15,9] ,0x80e4,[3,1]  ]) #15 Condor_LP_50G_Rx_pll_Lane0
        tp_list.append(['Pelican_ana_reg_rx_lane_1'                        ,128, 0x82f9,[12],0x82ec,[15,9] ,0x82e4,[3,1]  ]) #16 Condor_LP_50G_Rx_pll_Lane1
        tp_list.append(['Pelican_ana_reg_rx_lane_2'                        ,64, 0x84f9,[12],0x84ec,[14,9] ,0x84e4,[3,1]  ]) #17 Condor_LP_50G_Rx_pll_Lane2
        tp_list.append(['Pelican_ana_reg_rx_lane_3'                        ,64, 0x86f9,[12],0x86ec,[14,9] ,0x86e4,[3,1]  ]) #18 Condor_LP_50G_Rx_pll_Lane3
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_0'                    ,32, 0x80f9,[3],0x80f9,[8,4]  ,0x80f9,[11,9]  ]) #19 Condor_LP_50G_Rx_Lane0
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_1'                    ,32, 0x82f9,[3],0x82f9,[8,4]  ,0x82f9,[11,9]  ]) #20 Condor_LP_50G_Rx_Lane1
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_2'                    ,32, 0x84f9,[3],0x84f9,[8,4]  ,0x84f9,[11,9]  ]) #21 Condor_LP_50G_Rx_Lane2
        tp_list.append(['Pelican_ana_reg_rx_pll_lane_3'                    ,32, 0x86f9,[3],0x86f9,[8,4]  ,0x86f9,[11,9]  ]) #22 Condor_LP_50G_Rx_Lane3

    #print("\n....Test Point Options for %s:"%product_name)
    #for grp in range(len(tp_list)):
    #    print("\n    meas_tp('%s', 0-%d,'PMOS/NMOS/PGATE')  # Test Group %d"%(tp_list[grp][0],tp_list[grp][1]-1,grp)),
    #
    #print("\n\n....Test Group Options for %s:"%product_name)
    #for grp in range(len(tp_list)):
    #    print("\n    meas_tp_grp('%s','log_en=1')  # Test Group %d, %d Test Points"%(tp_list[grp][0],grp, tp_list[grp][1])),

def dis_tp():
    # call this before activating a test point to read to avoid multiple active test points
    for grp in range(len(tp_list)):
        #print("\n....Disabling Output for Test Group %d: %s"%(grp,tp_list[grp][0])),
        wregBits(tp_list[grp][2],tp_list[grp][3],0)
        wregBits(tp_list[grp][4],tp_list[grp][5],0)
        wregBits(tp_list[grp][6],tp_list[grp][7],0)

def sel_tp(tp_grp=None, tp_num=13, tp_mode="PGATE", lane=0):
    dis_tp()
    # activate a test point
    #Group numbers
                   #TEST GROUP NAME                                  [NUM_TPs], [TP Enable],[GRP Num],      [TP Mode] (PGATE,PMOS,NMOS)
    # tp_list.append(['PLL_FSYN'                                         ,32, 0x3C04,[1],0x3C04,[6,2]   ,0x3C04,[9,7]  ]) #0 Top PLL Registers
    # tp_list.append(['Finch_ana_reg_rx_pll_0'                           ,32, 0x91f9,[3],0x91f9,[8,4]   ,0x91f9,[11,9]  ]) #1 Finch_Rx_pll_ANA_100G_Lane0
    # tp_list.append(['Finch_ana_reg_rx_pll_1'                           ,32, 0x93f9,[3],0x93f9,[8,4]   ,0x93f9,[11,9]  ]) #2 Finch_Rx_pll_ANA_100G_Lane1
    # tp_list.append(['Finch_ana_rx_0'                                   ,64, 0x91e4,[6],0x91e4,[12,7]  ,0x91e4,[15,13]  ]) #3 Finch_Rx_ANA_100G_Lane0
    # tp_list.append(['Finch_ana_rx_1'                                   ,64, 0x93e4,[6],0x93e4,[12,7]  ,0x93e4,[15,13]  ]) #4 Finch_Rx_ANA_100G_Lane1

    # tp_list.append(['Quail_tx_Pelican_ana_reg_0'                       ,32, 0x95b9,[7],0x95b9,[12,8]  ,0x95b9,[15,13]  ]) #5 Quail_TxANA_100G_Lane0
    # tp_list.append(['Quail_tx_Pelican_ana_reg_1'                       ,32, 0x9bb9,[7],0x9bb9,[12,8]  ,0x9bb9,[15,13]  ]) #6 Quail_TxANA_100G_Lane1

    # tp_list.append(['Pelican_ana_reg_tx_pll_lane_0'                    ,32, 0x81b9,[7],0x81b9,[12,8]  ,0x81b9,[15,13]  ]) #7 Condor_LP_50G_Tx_pll_Lane0
    # tp_list.append(['Pelican_ana_reg_tx_pll_lane_1'                    ,32, 0x83b9,[7],0x83b9,[12,8]  ,0x83b9,[15,13]  ]) #8 Condor_LP_50G_Tx_pll_Lane1
    # tp_list.append(['Pelican_ana_reg_tx_pll_lane_2'                    ,32, 0x85b9,[7],0x85b9,[12,8]  ,0x85b9,[15,13]  ]) #9 Condor_LP_50G_Tx_pll_Lane2
    # tp_list.append(['Pelican_ana_reg_tx_pll_lane_3'                    ,32, 0x87b9,[7],0x87b9,[12,8]  ,0x87b9,[15,13]  ]) #10 Condor_LP_50G_Tx_pll_Lane3
    # tp_list.append(['Pelican_ana_reg_tx_lane_0'                        ,16, 0x81b6,[8],0x81b6,[12,9]  ,0x81b6,[15,13]  ]) #11 Condor_LP_50G_Tx_Lane0
    # tp_list.append(['Pelican_ana_reg_tx_lane_1'                        ,16, 0x83b6,[8],0x83b6,[12,9]  ,0x83b6,[15,13]  ]) #12 Condor_LP_50G_Tx_Lane1
    # tp_list.append(['Pelican_ana_reg_tx_lane_2'                        ,16, 0x85b6,[8],0x85b6,[12,9]  ,0x85b6,[15,13]  ]) #13 Condor_LP_50G_Tx_Lane2
    # tp_list.append(['Pelican_ana_reg_tx_lane_3'                        ,16, 0x87b6,[8],0x87b6,[12,9]  ,0x87b6,[15,13]  ]) #14 Condor_LP_50G_Tx_Lane3

    # tp_list.append(['Pelican_ana_reg_rx_lane_0'                        ,128, 0x80f9,[12],0x80ec,[15,9] ,0x80e4,[3,1]  ]) #15 Condor_LP_50G_Rx_Lane0
    # tp_list.append(['Pelican_ana_reg_rx_lane_1'                        ,128, 0x82f0,[12],0x82ec,[15,9] ,0x82e4,[3,1]  ]) #16 Condor_LP_50G_Rx_Lane1
    # tp_list.append(['Pelican_ana_reg_rx_lane_2'                        ,64, 0x84f9,[12],0x84ec,[14,9] ,0x84e4,[3,1]  ]) #17 Condor_LP_50G_Rx_Lane2
    # tp_list.append(['Pelican_ana_reg_rx_lane_3'                        ,64, 0x86f9,[12],0x86ec,[14,9] ,0x86e4,[3,1]  ]) #18 Condor_LP_50G_Rx_Lane3
    # tp_list.append(['Pelican_ana_reg_rx_pll_lane_0'                    ,32, 0x80f9,[3],0x80f9,[8,4]  ,0x80f9,[11,9]  ]) #19 Condor_LP_50G_Rx_pll_Lane0
    # tp_list.append(['Pelican_ana_reg_rx_pll_lane_1'                    ,32, 0x82f9,[3],0x82f9,[8,4]  ,0x82f9,[11,9]  ]) #20 Condor_LP_50G_Rx_pll_Lane1
    # tp_list.append(['Pelican_ana_reg_rx_pll_lane_2'                    ,32, 0x84f9,[3],0x84f9,[8,4]  ,0x84f9,[11,9]  ]) #21 Condor_LP_50G_Rx_pll_Lane2
    # tp_list.append(['Pelican_ana_reg_rx_pll_lane_3'                    ,32, 0x86f9,[3],0x86f9,[8,4]  ,0x86f9,[11,9]  ]) #22 Condor_LP_50G_Rx_pll_Lane3

    if type(tp_grp) == int:
        tg=tp_grp
    elif type(tp_grp) == str:
        for grp in range(len(tp_list)):
            if tp_grp == tp_list[grp][0]: # found a matching test group name
                tg = grp
                break
    else:
       pass
       #print("\n....Test Group Options for %s:"%product_name)
       #for grp in range(len(tp_list)):
       #    print("\n    sel_tp('%-20s', 0-%d,'PMOS/NMOS/PGATE')  # Test Group %d"%(tp_list[grp][0],tp_list[grp][1]-1,grp)),
       #return

    if tp_mode == "PGATE":
        tp_mode_val = 1
    elif tp_mode == "PMOS":
        tp_mode_val = 2
    elif tp_mode == "NMOS":
        tp_mode_val = 4
    else:

        print("\n Test Mode options are 'PGATE', 'PMOS' or 'NMOS'\n")

    dis_tp() # First, make sure all Test Points are disabled before enabling this test point first

    wregBits(tp_list[tg][6],tp_list[tg][7],tp_mode_val ) # select 1 of 3 test modes per test group: 001,010,100
    wregBits(tp_list[tg][4],tp_list[tg][5],tp_num      ) # select Test Point number
    wregBits(tp_list[tg][2],tp_list[tg][3],1          ) # lastly, Enable This Test Group Output

define_tp_Dove()
    

def InitVs(sel = 0):
    base = 0xd000 
    chip.MdioWr(base+0x3a, 0x7) #disable auto mode
    chip.MdioWr((base + 0x3f),0x800f) 
    time.sleep(0.1)
    chip.MdioWr((base + 0x4a),((chip.MdioRd(base+0x4a)&0xfff0) + sel))
    time.sleep(0.1)
    chip.MdioWr((base + 0xf6),0x0480)
    time.sleep(0.1)
    chip.MdioWr((base + 0xf6),0x0c80)

def ReadVs(sel,print_en=False):
    base = 0xd000 
    chip.MdioWr((base + 0x4a),((chip.MdioRd(base+0x4a)&0xfff0) + sel))
    time.sleep(0.1)
    rdatah = chip.MdioRd(base + 0xf5)
    rdatah = (rdatah& 0x3fff)
    rdata =  1.2077/5*(6.0*rdatah/2**14 -3.0/2**14-1.0)
    if (print_en):print("vh:%x, voltage sensor read data %f" % (rdatah,rdata))
    return rdata

def v_sensor(print_en=False):    
    result = []
    #for i in range(2):
    for i in [0,1]:
        InitVs(i)
        result += [ReadVs(i,print_en=print_en)]
    return result


def v_sensor_s(tpout=0,print_en=False):
    result = []
    #for i in range(2):
    for i in [tpout]:
        InitVs(i)
        result += [ReadVs(i,print_en=print_en)]
    return result
    

def meas_tp_all(fname="tp_capture.txt"):
    myfile = open(fname,'w')
    myfile.close()
    for grp in range(23):
        myfile = open(fname,'a')
        myfile.write("%s\n"%tp_list[grp][0])
        print((tp_list[grp][0]))
        print("N","PGATE","PMOS","NMOS")
        myfile.write("tp\tPGATE\tPMOS\tNMOS\n")
        for tp in range(tp_list[grp][1]):
            myfile.write("%s\t"%tp)
            print(tp, end=' ')
            for md in ["PGATE","PMOS","NMOS"]:
                sel_tp(grp,tp,md)
                if grp == 0:data = round(v_sensor_s(0)[0],3)
                else: data = round(v_sensor_s(1)[0],3)
                print(data, end=' ')
                myfile.write("%s\t"%((data)))
            print("")
            myfile.write("\n")
        myfile.close()
    dis_tp()
        
def meas_tp_VCO_all(fname="tp_vcocap_capture.txt"):
    myfile = open(fname,'w')
    myfile.close()
    print_dict = {}
    rename = ["top","LineRX0","LineRX1","LineTX0","LineTX1","HOSTTX0","HOSTTX1","HOSTTX2","HOSTTX3","HOSTRX0","HOSTRX1","HOSTRX2","HOSTRX3"]
    grplist = [0,1,2,5,6,7,8,9,10,19,20,21,22]
    for grp in grplist: #0 top pll 7-10 tx pll; 19-22 rx pll
        myfile = open(fname,'a')
        myfile.write("%s\n"%tp_list[grp][0])
        #print (tp_list[grp][0])
        #print "N","PGATE"#,"PMOS","NMOS"
        myfile.write("tp\tPGATE\tVCOCAP\n")
        for tp in [13]:
            if grp == 0: vcocap = chip.TOPPLL.lcvcocap
            elif grp in [1,2]: vcocap = pll_rx_p100(lane=grp-1)[1]
            elif grp in [5,6]: vcocap = pll_tx_p100(lane=grp-5)[1]
            elif grp in [7,8,9,10]: vcocap = pll_tx(lane=grp-7)[1]
            elif grp in [19,20,21,22]: vcocap = pll_rx(lane=grp-19)[1]
            else: vcocap=-1
            myfile.write("%s\t"%tp)
            #print tp,
            for md in ["PGATE"]:
                sel_tp(grp,tp,md)
                if grp == 0:data = round(v_sensor_s(0)[0],3)
                else: data = round(v_sensor_s(1)[0],3)
                #print data,vcocap
                myfile.write("%s\t%s"%((data,vcocap)))
                print_dict[grp] = [rename[grplist.index(grp)],vcocap,data]
            #print ""
            myfile.write("\n")
        myfile.close()
    amn_print(print_dict,header='both',buffer=2)
    dis_tp()
        

def soft_reset():
    """issue software reset
    """    
    #chip.TOPREG[0].soft_reset()
    chip.TOPREG[0].sw_rstb_magic = 0x888 #reg0x980d[11:0]
    chip.TOPREG[0].sw_rstb_magic = 0 #reg0x980d[11:0]

def reg_reset():
    """issue register reset
    """    
    #chip.TOPREG[0].reg_reset()
    chip.TOPREG[0].sw_rstb_magic = 0x999 #reg0x980d[11:0]
    chip.TOPREG[0].sw_rstb_magic = 0 #reg0x980d[11:0]

def logic_reset():
    """issue logic reset
    """    
    #chip.TOPREG[0].logic_reset()
    chip.TOPREG[0].sw_rstb_magic = 0x777 #reg0x980d[11:0]
    chip.TOPREG[0].sw_rstb_magic = 0 # Logic Reset after new FW downloaded #reg0x980d[11:0]

def cpu_reset():
    """issue cpu reset
    """
    #chip.TOPREG[0].cpu_reset()
    chip.TOPREG[0].sw_rstb_magic = 0xaaa #reg0x980d[11:0]
    chip.TOPREG[0].mcu_clk_sel  = 0 #reg0x980d[11:0]
    chip.TOPREG[0].sw_rstb_magic = 0 #reg0x980d[11:0]

# ##############################################
# '''
# level 2 - CONDOR LP tx
# '''


def err_inject(lane=None):
    """Issues 1 bit error to target lane

    Args:
        lane (int, optional): target lane. Defaults to None.

    """    
    if lane==None:
        lane=gLane
    #return chip.TX_DIG_TOP[lane].err_inject()
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen = 0 #reg0x00a0[10]
    time.sleep(0.001)
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen = 1 #reg0x00a0[10]
    time.sleep(0.001)
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen = 0 #reg0x00a0[10]
    
def tx_taps(pre3=None,pre2 = None, pre1 = None, main = None, post1 = None, post2 = None,post3=None, lane = None):
    """Read or program target lane tx tap values

    Args:
        pre3 (int, optional): tx tap -3 weight
        pre2 (int, optional): tx tap -2 weight
        pre1 (int, optional): tx tap -1 weight
        main (int, optional): tx main tap weight
        post1 (int, optional): tx tap 1 weight
        post2 (int, optional): tx tap 2 weight
        post3 (int, optional): tx tap 3 weight
        lane (int, optional): target lane
    """    
    if lane == None:
        lane = gLane
    asym_en = tx_asym_en(lane=lane)
   # return chip.TX_DIG_TOP[lane].tx_taps(pre3, pre2, pre1, main, post1, post2, post3)

    ## tap1 is precursor2, tap2 is precursor1, tap3 is main cursor, tap4 is postcursor1, tap5 is postcursor2
    if pre3 == pre2 == pre1 == main == post1 == post2 == post3 == None:
        pre3  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coefm3, 5) # f-3 #reg0x00a6[4:0]
        pre2  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coefm2, 6) # f-2 #reg0x00a8[5:0]
        pre1  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coefm1, 6) # f-1 #reg0x00aa[5:0]
        if asym_en == 0:main  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_0, 7) # main #reg0x00ab[14:8]
        else: main = tx_asym_level(lane=lane)[0]/3.0
        post1  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_1, 6) # f1 #reg0x00b1[5:0]
        post2  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_2, 6) # f2 #reg0x00b5[5:0]
        post3  = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_3, 5) # f3 #reg0x00b7[4:0]

        return pre3, pre2, pre1, main, post1, post2, post3 
    else:
        
        if pre3   != None: chip.TX_DIG_TOP[lane].reg_tx_coefm3 = int_to_twos(pre3,5) #reg0x00a6[4:0]               
        if pre2   != None: chip.TX_DIG_TOP[lane].reg_tx_coefm2 = int_to_twos(pre2,6) #reg0x00a8[5:0]      
        if pre1   != None: chip.TX_DIG_TOP[lane].reg_tx_coefm1 = int_to_twos(pre1,6) #reg0x00aa[5:0]       
        if (main  != None)and (asym_en == 0): chip.TX_DIG_TOP[lane].reg_tx_coef_0 = int_to_twos(main,7)   
        else:                                  print(' asym mode enabled; cannot write main tap')        
        if post1  != None: chip.TX_DIG_TOP[lane].reg_tx_coef_1 = int_to_twos(post1,6) #reg0x00b1[5:0]
        if post2  != None: chip.TX_DIG_TOP[lane].reg_tx_coef_2 = int_to_twos(post2,6) #reg0x00b5[5:0]
        if post3  != None: chip.TX_DIG_TOP[lane].reg_tx_coef_3 = int_to_twos(post3,5) #reg0x00b7[4:0]




def tx_pol(val = None, lane=None):
    """read or write target lane tx polarity
        only for hostside pam4

    Args:
        val (int, optional): 1: positive polarity
                             0: negative polarity
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: lane polarity status
    """    
    if lane==None:
        lane=gLane
    #return chip.TX_DIG_TOP[lane].tx_pol(val)
    if val == None:
        return chip.TX_DIG_TOP[lane].Tx_ana_output_flip #reg0x00a0[5]
    else:
        chip.TX_DIG_TOP[lane].Tx_ana_output_flip = val #reg0x00a0[5]
    
    
    

def tx_gray(en = None, lane = None):
    """read or write target lane tx gray code enable

    Args:
        en (int, optional): enable tx gray code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx gray code enable status
    """    
    if lane == None: lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_gray(en)
    if en == None:
        return chip.TX_DIG_TOP[lane].reg_gray_encode #reg0x00af[9]
    else:
        chip.TX_DIG_TOP[lane].reg_gray_encode = en #reg0x00af[9]
    
    

def tx_precoder(en = None, lane = None):
    """read or write target lane tx pre code enable

    Args:
        en (int, optional): enable tx pre code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx pre code enable status
    """ 
    if lane == None: lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_precoder(en)
    if en == None:
        return chip.TX_DIG_TOP[lane].reg_precoder_enable #reg0x00af[8]
    else:
        chip.TX_DIG_TOP[lane].reg_precoder_enable = en #reg0x00af[8]
    
    
    
    
    
def tx_msblsb(en = None, lane = None):
    """read or write target lane tx msblsb enable

    Args:
        en (int, optional): 1: LSB first
                            0: MSB first
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx msblsb enable status
    """ 
    if lane == None: lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_msb_swap(en)
    if en == None:
        return chip.TX_DIG_TOP[lane].reg_msb_swap #reg0x00af[10]
    else:
        chip.TX_DIG_TOP[lane].reg_msb_swap = en #reg0x00af[10]
    
    
    
  
def rx_pol(en=None,lane=None):
    """read or write target lane tx polarity only for hostside pam4

    Args:
        val (int, optional): 0: positive polarity
                             1: negative polarity
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: lane polarity status
    """
    if lane== None: lane=gLane
    
    if en == None:
        return chip.PAM100[lane].rx_data_customer_flip #reg0x0043[7]
    else:
        chip.PAM100[lane].rx_data_customer_flip = en #reg0x0043[7]
    
def rx_gray(en=None,lane=None):
    """read or write target lane rx gray code enable

    Args:
        en (int, optional): enable rx gray code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane rx gray code enable status
    """    
    if lane== None: lane=gLane

    if en == None:
        return chip.PAM100[lane].rx_gray_en #reg0x0042[0]
    else:
        chip.PAM100[lane].rx_gray_en = en #reg0x0042[0]


def rx_pc(en=None,lane=None):
    """read or write target lane rx pre code enable

    Args:
        en (int, optional): enable rx pre code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane rx pre code enable status
    """    
    if lane== None: lane=gLane

    if en == None:
        return chip.PAM100[lane].rx_precoder_en #reg0x0042[1]
    else:
        chip.PAM100[lane].rx_precoder_en = en #reg0x0042[1]

        
def rx_msblsb(en=None,lane=None):
    """read or write target lane rx msblsb enable

    Args:
        en (int, optional): 1: LSB first
                            0: MSB first
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane rx msblsb enable status
    """    
    if lane== None: lane=gLane
    
    if en == None:
        return chip.PAM100[lane].rx_swap_msb_lsb #reg0x0043[15]
    else:
        chip.PAM100[lane].rx_swap_msb_lsb = en #reg0x0043[15]

        
def pol(tx=None,rx=None,lane=None):
    """read or write tx and rx polarity of target lane only for hostside pam4

    Args:
        tx (int, optional): 1: positive polarity
                            0: negative polarity
        rx (int, optional): 0: positive polarity
                            1: negative polarity
        lane (int, optional): target lane

    Returns:
        list: (tx polarity status, rx polarity status)
    """    
    if lane== None: lane=gLane

    return tx_pol(tx,lane),rx_pol(rx,lane)

def pol_set():
  """programs host lanes to the same polarities
  """    
  for i in range(4):
    rx_pol(0, lane=i)
    rx_pol_nrz(1, lane=i)
    tx_pol(1, lane=i)

    
def gc(tx=None,rx=None,lane=None):
    """Read or write target lanes tx and rx graycode

    Args:
        tx (int, optional): tx graycode enable
        rx (int, optional): rx graycode enable
        lane (int, optional): target lane

    Returns:
        tuple: (tx graycode enable status, rx graycode enable status)
    """    
    if lane== None: lane=gLane
    return tx_gray(tx,lane),rx_gray(rx,lane)

    
def pc(tx=None,rx=None,lane=None):
    """Read or write target lanes tx and rx precode

    Args:
        tx (int, optional): tx precode enable
        rx (int, optional): rx precode enable
        lane (int, optional): target lane

    Returns:
        tuple: (tx precode enable status, rx precode enable status)
    """
    if lane== None: lane=gLane
    return tx_precoder(tx,lane),rx_pc(rx,lane)

    
def msblsb(tx=None,rx=None,lane=None):
    """Read or write target lanes tx and rx msblsb

    Args:
        tx (int, optional): 1: LSB first
                            0: MSB first
        rx (int, optional): 1: LSB first
                            0: MSB first
        lane (int, optional): target lane

    Returns:
        tuple: (tx msblsb  status, rx msblsb  status)
    """
    if lane== None: lane=gLane
    return tx_msblsb(tx,lane),rx_msblsb(rx,lane)

    
def tx_taps_rule_check(lane = None):
    """Reads target lanes tx tap weight to determine if tx rule has been violated (abs(tap_sum))<=63

    Args:
        lane (int, optional):target lane

    Returns:
        list: (True if unviolated else false, tx tap sum)
    """    
    if lane == None:
        lane = gLane
    tx_taps_sum_limit = 63
    taps = tx_taps(lane=lane)
    taps = [abs(taps[i]) for i in range(len(taps))]
    tx_taps_sum = sum(taps)
    return (tx_taps_sum <= tx_taps_sum_limit), tx_taps_sum
    
def tx(lane = None):
    """quick print out of target lane's tx parameters

    Args:
        lane (int, optional): target lane
    """    
    if lane == None: lane = gLane
    test_patt_en, mode = tx_test_patt(lane=lane)
    prbs_en = tx_prbs_en(lane=lane)
    prbs_sel = tx_prbs_mode(lane=lane)
    taps = tx_taps(lane=lane)
    sum = tx_taps_rule_check(lane=lane)[-1]
    asym_en = tx_asym_en(lane=lane)
    if lane>3:lanep = lane - 4
    else: lanep = lane
    print("ln:%s, PRBS enable: %s %s,Asym En: %s, test pattern enable: %s,Tap_sum: %s; taps: %s"%(lanep,bool(prbs_en), prbs_sel,asym_en, bool(test_patt_en),sum, ','.join((list(map(str,taps))))))
    if asym_en==1: print('asym_level:',tx_asym_level(lane=lane))
    
def tx_host_400():
    Slice(phy_addr = gSlice0[0],usb_sel = gSlice0[1], mdio = gSlice0[2],print_en=False) 
    for ln in range(4):
        tx(lane=ln)
    Slice(phy_addr = gSlice1[0],usb_sel = gSlice1[1], mdio = gSlice1[2],print_en=False) 
    for ln in range(4):
        tx(lane=ln)

def tx_asym_en(en=None,lane=None):
    """Target lane's tx asym control bit

    Args:
        en (int, optional): enables asymetric control of pam4 eye; user must program +3,+1,-1,-3 levels (see func tx_asym_level)
        lane (int, optional): target lane

    Returns:
        int: enabled status; 1 = enabled; 0 = disabled
    """    
    if lane == None:
        lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_asym_en(en=en)
    # 1 = asym    ( +3  main*3, -3 -main*3 , -1 -main, +1 main )
    # 0 = sym +1 value to main ( -1 - zero, +3 - zero , -3 zero )
    if en == None:
        return abs(chip.TX_DIG_TOP[lane].reg_tx_coef_auto_sel_0 - 1) #reg0x00af[4]
        #return lane_obj.reg_tx_coef_1_auto_sel, lane_obj.reg_tx_coef_2_auto_sel, lane_obj.reg_tx_coef_3_auto_sel, lane_obj.reg_tx_coef_4_auto_sel, lane_obj.reg_tx_coef_5_auto_sel
    else:
        if en == 0: 
            chip.TX_DIG_TOP[lane].reg_tx_coef_0 = int_to_twos(twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_0_3,9)/3,7)
            chip.TX_DIG_TOP[lane].reg_tx_coef_auto_sel_0 = 1  # select symmetric control #reg0x00af[4]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar = 0 # bar refers to minus 1 level #reg0x00ab[6:0]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_3 = 0   # refers to level 3 #reg00ac[8:0]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar_3 = 0 # refers to level minus 3 #reg00ad[8:0]
        elif en == 1:
            
            level1 = twos_to_int(chip.TX_DIG_TOP[lane].reg_tx_coef_0, 7) #reg0x00ab[14:8]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar = int_to_twos(-level1, 7) #reg0x00ab[6:0]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_3 = int_to_twos(3*level1, 9) #reg0x00ac[8:0]
            chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar_3 = int_to_twos(-3*level1, 9) #reg0x00ad[8:0]
            chip.TX_DIG_TOP[lane].reg_tx_coef_auto_sel_0 = 0   # select asymmetric control  #reg0x00af[4]      
    
def tx_asym_level(level3 = None, level1 = None, levelm1 = None, levelm3 = None,lane=None):
    """control target lane's asymetrical levels

    Args:
        level3 (int, optional): TX level 3 asymetrical control
        level1 (int, optional): TX level 1 asymetrical control
        levelm1 (int, optional): TX level -1 asymetrical control
        levelm3 (int, optional): TX level -3 asymetrical control
        lane (int, optional): target lane

    Returns:
        list: (tx level 3, tx level 1, tx level -1, tx level -3)
    """    
    if lane == None:
        lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_asym_level(level3=level3,level1=level1,levelm1=levelm1,levelm3=levelm3)
    asym_en = tx_asym_en(lane=lane)
    if asym_en == 0:
        print("Asymmetry disabled...")
        return
    else:
        #print 'Asymmetry enabled'
        if level3 == level1 == levelm1 == levelm3 == None:
            level1 = chip.TX_DIG_TOP[lane].reg_tx_coef_0 #reg0x00ab[14:8]
            levelm1 = chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar #reg0x00ab[6:0]
            level3 = chip.TX_DIG_TOP[lane].reg_tx_coef_0_3 #reg0x00ac[8:0]
            levelm3 = chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar_3 #reg0x00ad[8:0]
            level1 = twos_to_int(level1, 7)
            levelm1 = twos_to_int(levelm1, 7)
            level3 = twos_to_int(level3, 9)
            levelm3 = twos_to_int(levelm3, 9)
            return level3, level1, levelm1, levelm3
        else:
            if level1 != None: chip.TX_DIG_TOP[lane].reg_tx_coef_0 = int_to_twos(level1, 7) #reg0x00ab[14:8]
            if levelm1 != None: chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar = int_to_twos(levelm1, 7) #reg0x00ab[6:0]
            if level3 != None: chip.TX_DIG_TOP[lane].reg_tx_coef_0_3 = int_to_twos(level3, 9) #reg0x00ac[8:0]
            if levelm3 != None: chip.TX_DIG_TOP[lane].reg_tx_coef_0_bar_3 = int_to_twos(levelm3, 9) #reg0x00ad[8:0]
    
def tx_test_patt(en=None,tx_test_patt4_val=0x0000,tx_test_patt3_val=0x0000,tx_test_patt2_val=0x0000,tx_test_patt1_val=0x0000,mode=0,lane=None):
    """enable and control of target lane's test pattern

    Args:
        en (int, optional): enable test pattern
        tx_test_patt4_val (hexadecimal, optional): bits 48-63 of user defined test pattern
        tx_test_patt3_val (hexadecimal, optional): bits 32-47 of user defined test pattern
        tx_test_patt2_val (hexadecimal, optional): bits 16-31 of user defined test pattern
        tx_test_patt1_val (hexadecimal, optional): bits 0-15 of user defined test pattern
        mode (int, optional): mode 0 for user defined
                              mode 1 for prbs pattern 
                              mode 2 jp0b3b
                              mode 3 linearity pattern
        lane (int, optional): target lane
    Returns:
        list: (patt enabled,mode)
    """    
    if lane == None: lane = gLane
    if en == None:
        prbs_en = chip.TX_DIG_TOP[lane].prbsen # prbs enable #reg0x00a0[11]
        test_patt_en = chip.TX_DIG_TOP[lane].loopback_en # 0=normal, 1=test data #reg0x00a0[13]
        prbs_clk_en = chip.TX_DIG_TOP[lane].prbs_generator_en # prbs clk gate enable #reg0x00a0[14]
        test_patt_sc = chip.TX_DIG_TOP[lane].Tx_pattern # 0=test pattern memory, 1=prbs data #reg0x00a0[15]
        val = prbs_en & test_patt_en & prbs_clk_en & (1-test_patt_sc)
        m = chip.TX_DIG_TOP[lane].pattern_mode #reg0x00a0[3:2]
        return val, m
    elif en == 1:
        # test pattern mode    
        chip.TX_DIG_TOP[lane].loopback_en = 1 #reg0x00a0[13]
        chip.TX_DIG_TOP[lane].Tx_pattern = 0 #reg0x00a0[15]
        if mode == 0:
            chip.TX_DIG_TOP[lane].pattern_mode = 0 #reg0x00a0[3:2]
            chip.TX_DIG_TOP[lane].Pattern_Mem = (tx_test_patt4_val<<48) + (tx_test_patt3_val<<32) + (tx_test_patt2_val<<16) + tx_test_patt1_val #reg0x00a1[15:0] = pattern_mem[63:48], reg0x00a2[15:0] = pattern_mem[47:32], reg0x00a3[15:0] = pattern_mem[31:16], reg0x00a4[15:0] = pattern_mem[15:0]
        else:
            chip.TX_DIG_TOP[lane].pattern_mode = mode #reg0x00a0[3:2]
    else:
        # normal traffic mode
        chip.TX_DIG_TOP[lane].loopback_en = 0 #reg0x00a0[13]
        
        
    
def tx_prbs_en(en=None,lane=None):
    """read or write target lane tx prbs enable status

    Args:
        en (int, optional): tx prbs en Defaults to None.
        lane (int, optional): target lane

    Returns:
        int: lane prbs enable status
    """    
    if lane == None: lane = gLane
    if en == None:
        prbs_en = chip.TX_DIG_TOP[lane].prbsen # prbs enable #reg0x00a0[11]
        test_patt_en = chip.TX_DIG_TOP[lane].loopback_en # 0=normal, 1=test data #reg0x00a0[13]
        prbs_clk_en = chip.TX_DIG_TOP[lane].prbs_generator_en # prbs clk gate enable #reg0x00a0[14]
        test_patt_sc = chip.TX_DIG_TOP[lane].Tx_pattern # 0=test pattern memory, 1=prbs data #reg0x00a0[15]
        val = prbs_en & test_patt_en & prbs_clk_en & test_patt_sc
        return val
    else:
        chip.TX_DIG_TOP[lane].prbsen = en #reg0x00a0[11]
        chip.TX_DIG_TOP[lane].prbs_generator_en = en #reg0x00a0[14]
        chip.TX_DIG_TOP[lane].Tx_pattern = en #reg0x00a0[15]
        
def tx_prbs_mode(pat=None,lane=None):
    """write target lane tx prbs pattern

    Args:
        pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
        lane (int, optional): target lane

    Returns:
        str: tx prbs mode
    """    
    if lane == None: lane = gLane
    pam4_prbs_pat = ['PRBS9', 'PRBS13', 'PRBS15', 'PRBS31']
    if pat == None:
        val = chip.TX_DIG_TOP[lane].prbs_mode_sel #reg0x00a0[9:8]
        pat_sel = pam4_prbs_pat[val]
        return (pat_sel)
    elif type(pat) == int:
        tx_prbs_en(en=0,lane=lane)
        chip.TX_DIG_TOP[lane].prbs_mode_sel = pat #reg0x00a0[9:8]
        tx_prbs_en(en=1,lane=lane)
    elif type(pat) == str:
        tmp = re.findall('\d+', pat)[0]
        match = [pam4_prbs_pat[i].find(tmp) for i in range(4)]
        ind = [match.index(x) for x in match if x != -1]
        if len(ind) != 1:
            print(">>> Invalid pattern...")
            return
        chip.TX_DIG_TOP[lane].prbs_mode_sel = ind[0] #reg0x00a0[9:8]
        tx_prbs_en(en=0,lane=lane)
        tx_prbs_en(en=1,lane=lane)
        
def rx_prbs_mode(pat = None,lane=None):
    """read lane rx prbs checker ( checks if user in in PAM4 or NRZ mode)

    Args:
        pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
        lane (int, optional): target lane

    Returns:
        tuple: (rx prbs checker status,rx prbs mode)
    """    
    if lane == None: lane = gLane
    pam4_en = 1
    nrz_prbs_pat  = ['PRBS9-NRZ', 'PRBS15-NRZ', 'PRBS23-NRZ', 'PRBS31-NRZ'] 
    pam4_prbs_pat = ['PRBS9-PAM4', 'PRBS13-PAM4', 'PRBS15-PAM4', 'PRBS31-PAM4']
    if pat == None:
        checker = rx_checker(lane=lane)
        pat = chip.PAM100[lane].prbs_mode_sel #reg0x0043[6:5]
        if pam4_en == 1:
            pat_sel = pam4_prbs_pat[pat]
        else:
            pat_sel = nrz_prbs_pat[pat]
        return checker, pat_sel
    elif type(pat) == int:
        rx_checker(status=1,lane=lane)
        chip.PAM100[lane].prbs_mode_sel = pat #reg0x0043[6:5]
    elif type(pat) == str:
        tmp = re.findall('PRBS\d+', pat.upper())[0] + '-PAM4'
        val = pam4_prbs_pat.index(tmp) #if pam4_en else nrz_prbs_pat.index(pat)
        rx_checker(status=1,lane=lane)
        chip.PAM100[lane].prbs_mode_sel = val #reg0x0043[6:5]
        
def tx_nrz_en_host(en = None, lane = None):
    """Switches the TX for target lane from PAM4 to NRZ pattern

    Args:
        en (int, optional): Enable TX in NRZ mode
        lane (int, optional): Select target lane

    Returns:
        int: nrz_mode  0: PAM4 mode 1: NRZ mode
    """    
    if lane == None: lane = gLane
    if en == None:
        return chip.TX_DIG_TOP[lane].nrz_mode #reg0x00b0[1]
    else:
        chip.TX_DIG_TOP[lane].nrz_mode = en #reg0x00b0[1]
    

def tx_prbs_nrz_host(en = None, mode = None, lane = None):
    """write lane tx nrz prbs checker 

    Args:
        pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
        lane (int, optional): target lane

    Returns:
        int: nrz tx prbs status
    """    
    if lane == None: lane = gLane
    nrz_prbs_pat = ['PRBS9-NRZ', 'PRBS15-NRZ', 'PRBS23-NRZ', 'PRBS31-NRZ']
    if en == None:
        val = chip.TX_DIG_TOP[lane].prbs_mode_sel #reg0x00a0[9:8]
        pat_sel = nrz_prbs_pat[val]
        return chip.TX_DIG_TOP[lane].prbsen_nrz & chip.TX_DIG_TOP[lane].nrz_mode & chip.TX_DIG_TOP[lane].prbs_generator_en_nrz, pat_sel #reg0x00b0[11], reg0x00b0[1], reg0x00b0[14] 
    else:
        chip.TX_DIG_TOP[lane].prbsen_nrz = en #reg0x00b0[11]
        chip.TX_DIG_TOP[lane].prbs_generator_en_nrz = en #reg0x00b0[14] 
        chip.TX_DIG_TOP[lane].nrz_mode = en #reg0x00b0[1]
        if mode != None:
            if type(mode) == int:
                chip.TX_DIG_TOP[lane].prbs_mode_sel = mode #reg0x00a0[9:8]
            elif type(mode) == str:
                tmp = re.findall('\d+', mode)[0]
                match = [nrz_prbs_pat[i].find(tmp) for i in range(4)]
                ind = [match.index(x) for x in match if x != -1]
                if len(ind) != 1:
                    print(">>> Invalid pattern...")
                    return
                chip.TX_DIG_TOP[lane].prbs_mode_sel = ind[0] #reg0x00a0[9:8]  
    
def err_inject_nrz_host(lane = None):
    """Inject single bit error from transmitter lane

    Args:
        lane (int, optional): Select  TX lane to inject single bit error. Defaults to None.
    """    
    if lane == None: lane = gLane
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen_nrz = 1 #reg0x00b0[10]
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen_nrz = 0 #reg0x00b0[10]
## NRZ functions

def dac_nrz(lane=0):
    """Read the agcgain DAC value when in receiver is in NRZ mode

    Args:
        lane (int, optional): Readback the DAC value for RX NRZ side. Defaults to 0.

    Returns:
        int: Dac value should be greater than 8. Range is 0 to 15
    """    
    return chip.NRZ50[lane].read_DAC_sel_q #reg0x007f[15:12]

def ready_nrz(lane=0):
    """Reports if the target RX lane can detect signal detect & phy ready status. 
    
    Should not be used when fw is running. When firmware is running , use fw_ready_nrz()
    
    Args:
        lane (int, optional): [description]. 

    Returns:
        int:  1: link up 0: link down. 
    """    
    sd = int(chip.NRZ50[lane].read_state_number_q > 5) #reg0x000d[12:8]
    phy = chip.NRZ50[lane].read_phy_ready #reg0x002e[2]
    return sd, phy
def eye_nrz(lane=0):
    """Measures the realtime NRZ eye height for target lane

    Args:
        lane (int, optional): target lane for receiver measurement.Defaults to 0.

    Returns:
        list: ( dac value , eye height )
    """      
    dac_sel_reg = dac_nrz(lane=lane)
    for i in range(50):
        rdy = ready_nrz(lane=lane)[-1]
        if rdy:
            cnt = 0
            while(1):
                eye_reg_1 = chip.NRZ50[lane].read_eye_margin_q #reg0x002a[14:0]
                eye_reg_2 = chip.NRZ50[lane].read_eye_margin_q #reg0x002a[14:0]
                if abs(eye_reg_1 - eye_reg_2) < 50 :break#and eye_reg_1 < 0x7ff: break
                print(eye_reg_1,eye_reg_2)
                if cnt > 100: break
                cnt += 1
            if cnt > 100: eye_reg_2 = 0.0
            em = (float(eye_reg_2) / 2048.0) * ( 200.0 + (50.0 * float(dac_sel_reg)))
            
            break
        else:
            em = 0.0
        time.sleep(0.001)
    return (dac_sel_reg, em)
    
def dfe_nrz(lane=0):
    """Reports the NRZ mode DFE values for the target  RX lane 

    Args:
        lane (int, optional): Target lane for DFE measurement. Defaults to 0.

    Returns:
        tuple:3 tap dfe values - post1, post2, post3 (f1, f2,f3 )
    """    
    f1 = twos_to_int(chip.NRZ50[lane].read_f1_q,7)
    f2 = twos_to_int(chip.NRZ50[lane].read_f2_q,7)
    f3 = twos_to_int(chip.NRZ50[lane].read_f3_q,7)
    return f1,f2,f3
def prbs_rst_nrz(lane=0):
    """Issue a PRBS counter reset to target lane in NRZ mode

    Args:
        lane (int, optional):Target lane to reset PRBS counter register. Defaults to 0.
    """    
    chip.NRZ50[lane].prbs_cntr_reset = 0 #reg0x0061[15]
    time.sleep(0.001)
    chip.NRZ50[lane].prbs_cntr_reset = 1 #reg0x0061[15]
    time.sleep(0.001)
    chip.NRZ50[lane].prbs_cntr_reset = 0 #reg0x0061[15]
    
def prbs_checker_pu_nrz(en=1,lane=0):
    chip.NRZ50[lane].reg_prbs_checker_en=en
    time.sleep(0.1)
    
def ber_nrz(t=1,rst=1,lane=0):
    """Measures the BER when the RX lane is in the NRZ mode at 25.78125Ghz
    
    Args:
        t (int, optional): Measurement  time in seconds. Defaults to 5.
        rst (int, optional): Reset the error counter before starting. RST=1 resets the counter. Defaults to 1.
        lane (int, optional): Target lane for measurement. Defaults to 0.

    Returns:
        float: BER calcuated value ( # error/ (time* 25.78125 x10e9)  )
    """ 
    prbs_checker_pu_nrz(en=1,lane=lane)
    if(rst==1): 
        prbs_rst_nrz(lane=lane)
    err_cnt_pre, status = get_err_nrz(lane=lane)
    if status == 0:
        return -1
    time.sleep(t)
    err_cnt_post, status = get_err_nrz(lane=lane)
    if status == 0:
        return -1
    err = err_cnt_post - err_cnt_pre
    ber = float(err)/(t*25.78125*pow(10,9))
    nval=chip.PLL[lane].pll_n_rx
    div2set=chip.PLL[lane].bypass_div2pi_rx
    prbs_checker_pu_nrz(en=0,lane=lane)
    return (ber*66)/(3*nval*pow(2,1-div2set))
    #ber = float(err)/(t*26.5625*pow(10,9))
    
    
    
def get_err_nrz(lane=0):
    """Reports the number in the NRZ error counter for RX lane  
    Args:
        lane (int, optional): Target lane for measurement. Defaults to 0.

    Returns:
        int: NRZ mode BER counter value
    """    
    checker = rx_checker_nrz(lane=lane)
    rdy = ready_nrz(lane=lane)[-1]
    if checker == 0:
        print("***PRBS checker is off***")
        return -1, rdy
    err = chip.NRZ50[lane].read_prbs_err_cntr #reg0x0066[15:0]=read_prbs_err_cntr[31:16], reg0x0067[15:0]=read_prbs_err_cntr[15:0]
    return err, rdy
    
def rx_checker_nrz(status = None,lane=0):
    """RX prbs checker enable or disable for target lane

    Args:
        status (str, optional): 1 : enable 0: disabled. Defaults to None.
        lane (int, optional): target lane for measurement. Defaults to 0.

    Returns:
       int: RX  checker enable or disable
    """    
    if status == None:
        return chip.NRZ50[lane].reg_prbs_checker_en #reg0x0061[10]
    else:
        chip.NRZ50[lane].reg_prbs_checker_en = status #reg0x0061[10]
        
def rx_prbs_mode_nrz(pat=None,lane=0):
    """RX prbs mode  pattern in NRZ mode

    Args:
        pat (str, optional): 'PRBS9-NRZ', 'PRBS15-NRZ', 'PRBS23-NRZ', 'PRBS31-NRZ'. Defaults to None.
        lane (int, optional): Target RX lane. Defaults to 0.

    Returns:
        tuple: ( rx checker en, rx  pattern )
    """        
    nrz_prbs_pat = ['PRBS9-NRZ', 'PRBS15-NRZ', 'PRBS23-NRZ', 'PRBS31-NRZ']
    if pat == None:
        checker = rx_checker_nrz(lane=lane)
        pat = chip.NRZ50[lane].prbs_mode_sel #reg0x0061[13:12]
        pat_sel = nrz_prbs_pat[pat]
        return checker, pat_sel
    elif type(pat) == int:
        rx_checker_nrz(1,lane=lane)
        chip.NRZ50[lane].prbs_mode_sel = pat #reg0x0061[13:12]
    elif type(pat) == str:
        tmp = re.findall('\d+', pat)[0]
        match = [nrz_prbs_pat[i].find(tmp) for i in range(4)]
        ind = [match.index(x) for x in match if x != -1]
        if len(ind) != 1:
            print(">>> Invalid pattern...")
            return
        rx_checker_nrz(1,lane=lane)
        chip.NRZ50[lane].prbs_mode_sel = ind[0] #reg0x0061[13:12]
        
def ctle_nrz(ctle1=None,ctle2=None,lane=0):
    """2 stage CTLE value for RX  target lane for NRZ mode

    Args:
        ctle1 (int, optional): 1st  stage CTLE value. Defaults to None.
        ctle2 (int, optional): 2nd stage CTLE value . Defaults to None.
        lane (int, optional): RX target lane. Defaults to 0.

    Returns:
        tuple: CTLE value (ctle1, ctle2)
    """    
    # use same pam4 ctle
    return ctle(ctle1=ctle1,ctle2=ctle2) # point to pam
def rx_pol_nrz(val=None,lane=0):
    """control rx polarity (host side NRZ)

    Args:
        val (int, optional): 1: positive polarity
                             0: negative polarity
        lane (int, optional): target lane

    Returns:
        int: rx polarity status (host size nrz only)
    """    
    if val == None:
        return chip.NRZ50[lane].prbs_check_flip #reg0x0061[14]
    else:
        chip.NRZ50[lane].prbs_check_flip = val #reg0x0061[14]
def bp1_nrz(en=None,st=None,lane=0):
    """bp1 control for host side nrz

    Args:
        en (int, optional): enable control for bp1 
        st (int, optional): set breakpoint1 
        lane (int, optional): target lane

    Returns:
        tuple: (breakpoint1 enable, breakpoint1 state, breakpoint1 reached )
    """    
    if en == None and st == None:
        return chip.NRZ50[lane].breakpoint_1_EN, chip.NRZ50[lane].breakpoint_1_state, chip.NRZ50[lane].breakpoint_1_reached #reg0x000b[15],reg0x000b[12:8],reg0x000d[15]
    else:
        if en != None: chip.NRZ50[lane].breakpoint_1_EN = en #reg0x000b[15]
        if st != None: chip.NRZ50[lane].breakpoint_1_state = st #reg0x000b[12:8]
        
def bp2_nrz(en=None,st=None,lane=0):
    """bp2 control for host side nrz

    Args:
        en (int, optional): enable control for bp2 
        st (int, optional): set breakpoint2 
        lane (int, optional): target lane

    Returns:
        tuple: (breakpoint2 enable, breakpoint2 state, breakpoint2 reached )
    """    
    if en == None and st == None:
        return chip.NRZ50[lane].breakpoint_2_EN, chip.NRZ50[lane].breakpoint_2_state, chip.NRZ50[lane].breakpoint_2_reached #reg0x000b[7],reg0x000b[4:0],reg0x000d[14]
    else:
        if en != None: chip.NRZ50[lane].breakpoint_2_EN = en #reg0x000b[7]
        if st != None: chip.NRZ50[lane].breakpoint_2_state = st #reg0x000b[4:0]
def state_nrz(lane=0):
    """reads state machine register for host side nrz

    Args:
        lane (int, optional): target lane

    Returns:
        int: current statemachine state
    """    
    return chip.NRZ50[lane].read_state_number_q #reg0x000d[12:8]
def sm_cont_nrz(lane=0):
    """issue statemachine continue command

    Args:
        lane (int, optional): target lane
    """    
    chip.NRZ50[lane].statemachine_continue = 1 #reg0x000c[15]
    time.sleep(0.001)
    chip.NRZ50[lane].statemachine_continue = 0 #reg0x000c[15]
def wait_rdy_nrz(t=1,lane=0):
    """poll host side nrz for ready until ready or timeout reached

    Args:
        t (int, optional): amount of timeout time alloted 
        lane (int, optional): target lane

    Returns:
        int: ready status
    """    
    i = 0
    while(i<t):
        rdy = ready_nrz(lane=lane)[-1]
        em = eye_nrz(lane=lane)[-1]
        if rdy == 1 and em != 0.0: 
            break
        time.sleep(0.001)
        i += 0.001
    return rdy

def input_mode_nrz(mode=None,lane=0):
    """Define ac or dc couple mode

    Args:
        mode (str, optional): 'ac' or 'dc'
        lane (int, optional): target lane

    Returns:
        str: 'ac' or 'dc' mode
    """    
    if mode == None:
        mode = chip.PAM100[lane].en_vcominbuf
        if mode == 1: return 'ac'
        else: return 'dc'
    else:
        if type(mode) == str:
            if mode == 'ac': mode = 1
            else: mode = 0
        chip.PAM100[lane].en_vcominbuf = mode

def cntr_target_nrz(val=None,lane=0):
    """read or edit cntr target value for host side nrz

    Args:
        val (int, optional): counter target value for host side nrz
        lane (int, optional): target lane

    Returns:
        int: counter target value for host side nrz
    """    
    if val == None:
        val = chip.NRZ50[lane].toSM_Cntr_target #reg0x0002[15:4]
        return val
    else:
        chip.NRZ50[lane].toSM_Cntr_target = val #reg0x0002[15:4]
        
def tx_pol_nrz(val=None,lane=0):
    """read or write tx polarity for host side nrz

    Args:
        val (int, optional): 1: positive polarity
                             0: negative polarity
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: Tx polarity status
    """    
    return tx_pol(val=val,lane=lane) # uses pam4; its the same

def tx_test_patt_nrz(en=None,tx_test_patt2=0x0000,tx_test_patt1=0x0000,lane=0):
    """Read and Write TX Test Pattern for user 32 repeating pattern for NRZ host mode

    Args:
        en (int, optional): TX enable for test pattern. Defaults to None.
        tx_test_patt2_val (hexadecimal, optional): TX pattern register 1 ( 16 bit ). Defaults to 0x0000.
        tx_test_patt1_val (hexadecimal, optional): TX  pattern register 2 (16 bit ). Defaults to 0x0000.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        list: (patt enabled,mode)
    """    
    return tx_test_patt(en=en,tx_test_patt2=tx_test_patt2,tx_test_patt1=tx_test_patt1,lane=lane)
def tx_prbs_en_nrz(en=None, lane=0):
    """enable nrz prbs on tx host side

    Args:
        en ([int, optional): enable control for tx nrz prbs
        lane (int, optional): target lane

    Returns:
        int: nrz prbs enable status
    """    
    if en == None:
        prbs_en = chip.TX_DIG_TOP[lane].prbsen # prbs enable #reg0x00a0[11]
        test_patt_en = chip.TX_DIG_TOP[lane].loopback_en # 0=normal, 1=test data #reg0x00a0[13]
        prbs_clk_en = chip.TX_DIG_TOP[lane].prbs_generator_en # prbs clk gate enable #reg0x00a0[14]
        test_patt_sc = chip.TX_DIG_TOP[lane].Tx_pattern # 0=test pattern memory, 1=prbs data #reg0x00a0[15]
        val = prbs_en & test_patt_en & prbs_clk_en & test_patt_sc
        return val
    else:
        chip.TX_DIG_TOP[lane].prbsen = en #reg0x00a0[11]
        chip.TX_DIG_TOP[lane].loopback_en = en #reg0x00a0[13]
        chip.TX_DIG_TOP[lane].prbs_generator_en = en #reg0x00a0[14]
        chip.TX_DIG_TOP[lane].Tx_pattern = en #reg0x00a0[15]
def tx_prbs_mode_nrz(pat=None,lane=0):
    """TX prbs mode control for nrz host side

    Args:
        pat (str, optional): 'PRBS9', 'PRBS15', 'PRBS23', 'PRBS31'
        lane (int, optional): target lane

    Returns:
        tuple: (prbs enable status, pattern selected)
    """    
    prbs_pat  = ['PRBS9-NRZ', 'PRBS15-NRZ', 'PRBS23-NRZ', 'PRBS31-NRZ'] 
   
    if pat == None:
        en = tx_prbs_en_nrz(lane=lane)
        val = chip.TX_DIG_TOP[lane].prbs_mode_sel #reg0x00a0[9:8]
        pat_sel = prbs_pat[val]
        return (en, pat_sel)
    elif type(pat) == int:
        tx_prbs_en_nrz(0,lane=lane)
        chip.TX_DIG_TOP[lane].prbs_mode_sel = pat #reg0x00a0[9:8]
        tx_prbs_en_nrz(1,lane=lane)
    elif type(pat) == str:    
        tmp = re.findall('\d+', pat)[0]
        match = [prbs_pat[i].find(tmp) for i in range(4)]
        ind = [match.index(x) for x in match if x != -1]
        if len(ind) != 1:
            print(">>> Invalid pattern...")
            return
        tx_prbs_en_nrz(0,lane=lane)
        chip.TX_DIG_TOP[lane].prbs_mode_sel = ind[0] #reg0x00a0[9:8]
        tx_prbs_en_nrz(1,lane=lane)
def err_inject_nrz(lane=0):
    """injects one bit error on nrz tx

    Args:
        lane (int, optional): target lane
    """    
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen_nrz = 1 #reg0x00b0[10]
    time.sleep(0.001)
    chip.TX_DIG_TOP[lane].prbs_1b_err_gen_nrz = 0 #reg0x00b0[10]
    
def lane_reset_nrz(lane=0):
    """issue lane reset nrz

    Args:
        lane (int, optional): target lane
    """    

    chip.NRZ50[lane].toSM_state_reset = 1 #reg0x0081[11]
    time.sleep(0.001)
    chip.NRZ50[lane].toSM_state_reset = 0 #reg0x0081[11]

def lr_nrz(lane=None):
    """issue lane reset nrz to all lanes
    """    
    fw_running = is_fw_running()
    if lane == None: lane = list(range(4))
    else: lane = [lane]
    for x in lane:lane_reset_nrz(x)
    
def lane_reset_fast_nrz(lane=0):
    """issue lane reset fast nrz

    Args:
        lane (int, optional): target lane
    """  
    if is_fw_running():
        print('use lr_nrz(lane=target) when using firmware\lane_reset_fast_nrz not executed')
        return -1
    chip.NRZ50[lane].toSM_state_reset = 1 #reg0x0081[11]
    chip.NRZ50[lane].OWEN_adc_cal_start =1 #OWEN_adc_cal_start #reg0x0044[15]
    chip.NRZ50[lane].OW_adc_cal_start =0 #reg0x0044[7]
    chip.NRZ50[lane].OWEN_toSM_Cal_done =1 #reg0x000c[1]
    chip.NRZ50[lane].OW_toSM_Cal_done =0 #reg0x000c[0]

    chip.NRZ50[lane].toSM_state_reset = 0 #reg0x0081[11]
    chip.NRZ50[lane].OWEN_toSM_Cal_done =0 #reg0x000c[1]
    chip.NRZ50[lane].OWEN_adc_cal_start =0 #reg0x0044[15]
    

def pll_tx(plln=None,vcocap=None,bypass_div2=None,lane=None):
    """pll control for host side pam4 tx

    Args:
        plln (int, optional): tx plln value; multipier for clock rate
        vcocap (int, optional): tx vco cap value; correct value needed per GBaud rate
        lane (int, optional): target lane

    Returns:
        tuple: (plln tx, vcocap tx)
    """   
    if lane == None: lane = gLane
    
    if plln == vcocap == bypass_div2 == None:
        return chip.PLL[lane].pll_n_tx, chip.PLL[lane].lcvcocap_tx,chip.PLL[lane].bypass_div2pi_tx #reg0x00bd[15:7],reg0x00bc[15:9]
    else:
        if plln != None: chip.PLL[lane].pll_n_tx = plln #reg0x00bd[15:7]
        if vcocap != None: chip.PLL[lane].lcvcocap_tx = vcocap  #reg0x00bc[15:9]
        if bypass_div2 != None: chip.PLL[lane].bypass_div2pi_tx = bypass_div2  #reg0x00bc[15:9]
        
    
def pll_rx(plln=None,vcocap=None,bypass_div2=None,lane=None):
    """pll control for host side pam4 rx

    Args:
        plln (int, optional): rx plln value; multipier for clock rate
        vcocap (int, optional): rx vco cap value; correct value needed per GBaud rate
        lane (int, optional): target lane

    Returns:
        tuple: (plln rx, vcocap rx)
    """    
    if lane == None: lane = gLane

    if plln == vcocap == bypass_div2 ==  None:
        return chip.PLL[lane].pll_n_rx, chip.PLL[lane].lcvcocap_rx,chip.PLL[lane].bypass_div2pi_rx #reg0x00fd[15:7],reg0x00fc[15:9]
    else:
        if plln != None: chip.PLL[lane].pll_n_rx = plln #reg0x00fd[15:7]
        if vcocap != None: chip.PLL[lane].lcvcocap_rx = vcocap #reg0x00fc[15:9]
        if bypass_div2 != None: chip.PLL[lane].bypass_div2pi_rx = bypass_div2 #reg0x00fc[15:9]
        
def pll_frac_tx(pll_n_frac_tx = None, smen_tx = None, sdm_order_tx=None,mmdiv_tx=None,lane=0):
    """franctional pll control for tx

    Args:
        pll_n_frac_tx (int, optional): tx fractional plln
        smen_tx (int, optional): tbd
        sdm_order_tx (int, optional): tbd
        mmdiv_tx (int, optional): tbd
        lane (int, optional): target lane

    Returns:
        tuple: (pll_n_frac_tx, smen_tx, sdm_order_tx,mmdiv_tx)
    """    
    if pll_n_frac_tx == smen_tx == sdm_order_tx == mmdiv_tx ==None:
        return chip.PLL[lane].pll_n_frac_tx, chip.PLL[lane].sm_en_tx, chip.PLL[lane].sdm_order_tx, chip.PLL[lane].mmdiv_MOD_SEL_tx
    else:
       if pll_n_frac_tx != None: chip.PLL[lane].pll_n_frac_tx= pll_n_frac_tx
       if smen_tx != None: chip.PLL[lane].sm_en_tx = smen_tx
       if sdm_order_tx != None: chip.PLL[lane].sdm_order_tx = sdm_order_tx
       if mmdiv_tx != None: chip.PLL[lane].mmdiv_MOD_SEL_tx = mmdiv_tx

def pll_frac_rx( pll_n_frac_rx = None, smen_rx = None, sdm_order_rx=None,mmdiv_rx=None,lane=0):
    """fractional pll control for rx 

    Args:
        pll_n_frac_rx (int, optional): tbd
        smen_rx (int, optional): tbd
        sdm_order_rx (int, optional): tbd
        mmdiv_rx (int, optional): tbd
        lane (int, optional): target lane

    Returns:
        tuple: (pll_n_frac_rx, smen_rx, sdm_order_rx,mmdiv_rx)
    """    
    if pll_n_frac_rx == smen_rx == sdm_order_rx == mmdiv_rx ==None:
        return chip.PLL[lane].pll_n_frac_rx, chip.PLL[lane].sm_en_rx,chip.PLL[lane].sdm_order_rx,chip.PLL[lane].mmdiv_MOD_SEL_rx
    else:
       if pll_n_frac_rx != None: chip.PLL[lane].pll_n_frac_rx= pll_n_frac_rx
       if smen_rx != None: chip.PLL[lane].sm_en_rx = smen_rx
       if sdm_order_rx != None: chip.PLL[lane].sdm_order_rx = sdm_order_rx 
       if mmdiv_rx != None: chip.PLL[lane].mmdiv_MOD_SEL_rx = mmdiv_rx
       
def pll_tx_p100(plln=None,vcocap=None,bypass_div2=None,lane=None):
    if lane == None: lane = gLane
    if plln==vcocap==None:
        return chip.PLL_F[lane].pll_n_tx,chip.PLL_F[lane].lcvcocap_tx,chip.PLL_F[lane].bypass_div2pi_tx 
         
    else:
        if plln!=None:chip.PLL_F[lane].pll_n_tx = plln
        if vcocap!=None:chip.PLL_F[lane].lcvcocap_tx =vcocap
        if bypass_div2!=None:chip.PLL_F[lane].bypass_div2pi_tx =bypass_div2

def pll_rx_p100(plln=None,vcocap=None,bypass_div2=None,lane=None):
    if lane == None: lane = gLane
    if plln==vcocap==None:
        return chip.ANA_TOP_REG[lane].pll_n,chip.ANA_TOP_REG[lane].lcvcocap,chip.ANA_TOP_REG[lane].bypass_div2pi
         
    else:
        if plln!=None:chip.ANA_TOP_REG[lane].pll_n = plln
        if vcocap!=None:chip.ANA_TOP_REG[lane].lcvcocap =vcocap
        if bypass_div2!=None:chip.ANA_TOP_REG[lane].bypass_div2pi =bypass_div2
    
    
    
    
def pll_frac_tx_p100(pll_n_frac_tx = None, smen_tx = None, sdm_order_tx=None,mmdiv_tx=None,lane=0):
    
    if pll_n_frac_tx == smen_tx == sdm_order_tx == mmdiv_tx ==None:
        return chip.PLL_F[lane].pll_n_frac_tx, chip.PLL_F[lane].sm_en_tx, chip.PLL_F[lane].sdm_order_tx, chip.PLL_F[lane].mmdiv_MOD_SEL_tx
    else:
       if pll_n_frac_tx != None: chip.PLL_F[lane].pll_n_frac_tx= pll_n_frac_tx
       if smen_tx != None: chip.PLL_F[lane].sm_en_tx = smen_tx
       if sdm_order_tx != None: chip.PLL_F[lane].sdm_order_tx = sdm_order_tx
       if mmdiv_tx != None: chip.PLL_F[lane].mmdiv_MOD_SEL_tx = mmdiv_tx

def pll_frac_rx_p100( pll_n_frac_rx = None, smen_rx = None, sdm_order_rx=None,mmdiv_rx=None,lane=0):
    if pll_n_frac_rx == smen_rx == sdm_order_rx == mmdiv_rx ==None:
        return chip.ANA_TOP_REG[lane].reg_pll_n_frac, chip.ANA_TOP_REG[lane].sdm_en,chip.ANA_TOP_REG[lane].sdm_order,chip.ANA_TOP_REG[lane].mmdiv_MOD_SEL
    else:
       if pll_n_frac_rx != None: chip.ANA_TOP_REG[lane].reg_pll_n_frac= pll_n_frac_rx
       if smen_rx != None: chip.ANA_TOP_REG[lane].sdm_en = smen_rx
       if sdm_order_rx != None: chip.ANA_TOP_REG[lane].sdm_order = sdm_order_rx 
       if mmdiv_rx != None: chip.ANA_TOP_REG[lane].mmdiv_MOD_SEL = mmdiv_rx
       
        
def atten2(agc_attn=None,lane=None):
    """input stage attenuator 2
    
    Args:
        agc_attn (int, optional):program value for agcgain attenuator 0-3
        lane (int, optional): target lane

    Returns:
        int: programed value attenuator
    """    
    if lane == None: lane = gLane
    if agc_attn !=None: chip.PLL[lane].agcgain_attn = agc_attn #reg0x00c5[10:9]
    else:   return chip.PLL[lane].agcgain_attn #reg0x00c5[10:9]
def ffe_pu( stage1 = None, stage2 = None,stage3 = None, stage4 = None, lane=None):
    """ffe power up control

    Args:
        stage1 (int, optional): ffe power up control for stage 1 (k1-k5)
        stage2 (int, optional): ffe power up control for stage 2 (k2-k5)
        stage3 (int, optional): ffe power up control for stage 3 (k3-k5)
        stage4 (int, optional): ffe power up control for stage 4 (k4-k5)
        lane (int, optional): target lane

    Returns:
        tuple: (ffe power up status for stage 1,ffe power up status for stage 2,ffe power up status for stage 3,ffe power up status for stage 4)
    """    
    if lane == None: lane = gLane
    stages = chip.PLL[lane].pu_sum #reg0x00cc[3]=pu_sum[2],reg0x00cc[1]=pu_sum[1],reg0x00cb[15]=pu_sum[3],reg0x00cb[14]=pu_sum[0]
    lstage1 = (stages & 0x1)
    lstage2 = (stages & 0x2) >> 1
    lstage3 = (stages & 0x4) >> 2
    lstage4 = (stages & 0x8) >> 3

    if stage1 == stage2 == stage3 == stage4 == None:
        return lstage1, lstage2, lstage3, lstage4
    else:
        stageval = 0x0
        if stage1 != None:  
            stageval += stage1
        else:
            stageval += lstage1
        if stage2 != None:  
            stageval += stage2 << 1
        else:
            stageval += lstage2 << 1
        if stage3 != None:  
            stageval += stage3 << 2
        else:
            stageval += lstage3 << 2
        if stage4 != None:   
            stageval += stage4 << 3
        else:
            stageval += lstage4 << 3
        chip.PLL[lane].pu_sum = stageval #reg0x00cc[3]=pu_sum[2],reg0x00cc[1]=pu_sum[1],reg0x00cb[15]=pu_sum[3],reg0x00cb[14]=pu_sum[0]
        
def ffe_pol(k1= None,k2 = None, k3 = None, k4 = None, k5= None,lane=None):
    """ffe polarity control per k tap

    Args:
        k1 (int, optional): polarity of ffe tap k1
        k2 (int, optional): polarity of ffe tap k2
        k3 (int, optional): polarity of ffe tap k3
        k4 (int, optional): polarity of ffe tap k4
        k5 (int, optional): polarity of ffe tap k5
        lane (int, optional): target lane

    Returns:
        tuple: (ffe k1 polarity, ffe k2 polarity, ffe k3 polarity, ffe k4 polarity, ffe k5 polarity)
    """    
    if lane == None: lane = gLane
    #if (lane == 2) or (lane == 3):
    #    return chip.PLL[lane].ffe_pol(k2, k3, k4, k5)
    #elif (lane == 0) or (lane == 1):
    #return chip.PLL[lane].ffe_pol(k1,k2, k3, k4, k5)
    if k1 == k2 == k3 == k4 == k5== None:
        k1 = chip.PLL[lane].pol_mux1 #reg0x00f1[5]
        k2 = chip.PLL[lane].pol_mux2 #reg0x00f1[4]
        k3 = chip.PLL[lane].pol_mux3 #reg0x00f1[3]
        k4 = chip.PLL[lane].pol_mux4 #reg0x00f1[2]
        k5 = chip.PLL[lane].pol_mux5 #reg0x00a9[2]

        return k1,k2,k3,k4,k5
    else:
        if k1 != None:
            chip.PLL[lane].pol_mux1 = k1 #reg0x00f1[5]
        if k2 != None:
            chip.PLL[lane].pol_mux2 = k2 #reg0x00f1[4]
        if k3 != None:
            chip.PLL[lane].pol_mux3 = k3 #reg0x00f1[3]
        if k4 != None:
            chip.PLL[lane].pol_mux4 = k4 #reg0x00f1[2]
        if k5 != None:
            chip.PLL[lane].pol_mux5 = k5 #reg0x00a9[2]
def ffe(k1 = None, k2 = None, k3 = None, k4 = None,k5 = None, k6 = None, s0=None, s1=None, s2=None, print_en = True, lane=None):
    """ffe control

    Args:
        k1 (int, optional): control for ffe tap k1
        k2 (int, optional): control for ffe tap k2
        k3 (int, optional): control for ffe tap k3
        k4 (int, optional): control for ffe tap k4
        k5 (int, optional): control for ffe tap k5
        k6 (int, optional): control for ffe tap k6
        s0 (int, optional): control for ffe tap s0
        s1 (int, optional): control for ffe tap s1
        s2 (int, optional): control for ffe tap s2
        print_en (bool, optional): print enable by True or False
        lane (int, optional): target lane

    Returns:
        tuple: (k1,k2,k3,k4,k5,k6,s0,s1,s2)
    """    
    if lane == None: lane = gLane
    #if (lane == 2) or (lane == 3):
    #    return chip.PLL[lane - 2].ffe(k2, k3, k4, k5, s0, s1, s2, print_en=print_en)
    #elif (lane == 0) or (lane == 1):
    #return chip.PLL[lane].ffe(k1, k2, k3, k4, k5, s0, s1, s2, print_en = print_en)
    if k1 == k5 == k2 == k3 == k4 == s0 == s1 == s2== None:
        pol1, pol2, pol3, pol4,pol5 = ffe_pol(lane=lane)
        if pol1 == 0: pol1 =-1
        if pol2 == 0: pol2 =-1
        if pol3 == 0: pol3 =-1
        if pol4 == 0: pol4 =-1
        if pol5 == 0: pol5 =-1
        k1 =  (gray_bin(chip.PLL[lane].degenmain1_sum1)*pol1 , gray_bin(chip.PLL[lane].degenmain0_sum1)*pol1 ) #reg0x00f5[7:4], reg0x00f5[3:0]
        k2 =  (gray_bin(chip.PLL[lane].degenmain1_sum2)*pol2 , gray_bin(chip.PLL[lane].degenmain0_sum2)*pol2 ) #reg0x00f4[5:2], reg0x00f3[15:12]
        k3 =  (gray_bin(chip.PLL[lane].degenmain1_sum3)*pol3 , gray_bin(chip.PLL[lane].degenmain0_sum3)*pol3 ) #reg0x00f2[15:12], reg0x00f2[11:8]
        k4 =  (gray_bin(chip.PLL[lane].degenmain1_sum4)*pol4 , gray_bin(chip.PLL[lane].degenmain0_sum4)*pol4 ) #reg0x00ad[15:12], reg0x00ad[11:8]
        k5 =  (gray_bin(chip.PLL[lane].degensum1_sum4 )*pol5 , gray_bin(chip.PLL[lane].degensum0_sum4 )*pol5 ) #reg0x00f1[13:10], reg0x00f1[9:6]

        s0 = (gray_bin(chip.PLL[lane].degensum1_sum1), gray_bin(chip.PLL[lane].degensum0_sum1 )) #reg0x00f4[15:12],reg0x00f4[11:8]
        s1 = (gray_bin(chip.PLL[lane].degensum1_sum2), gray_bin(chip.PLL[lane].degensum0_sum2 )) #reg0x00f3[11:8],reg0x00f3[7:4]
        s2 = (gray_bin(chip.PLL[lane].degensum1_sum3), gray_bin(chip.PLL[lane].degensum0_sum3 )) #reg0x00f2[7:4], reg0x00f2[3:0]

        ## check for -0/+0, represent by -0.1/+0.1
        if k1[0] == 0 and pol1 == -1 : k1 = (-0.1,-0.1)
        if k2[0] == 0 and pol2 == -1 : k2 = (-0.1,-0.1)
        if k3[0] == 0 and pol3 == -1 : k3 = (-0.1,-0.1)
        if k4[0] == 0 and pol4 == -1 : k4 = (-0.1,-0.1)
        if k5[0] == 0 and pol5 == -1 : k5 = (-0.1,-0.1)
        if k1[0] == 0 and pol1 == 1 : k1 = ( 0.1, 0.1)
        if k2[0] == 0 and pol2 == 1 : k2 = ( 0.1, 0.1)
        if k3[0] == 0 and pol3 == 1 : k3 = ( 0.1, 0.1)
        if k4[0] == 0 and pol4 == 1 : k4 = ( 0.1, 0.1)
        if k5[0] == 0 and pol5 == 1 : k5 = ( 0.1, 0.1)
        if print_en:        
            print("{:^5s}|{:^5s}|{:^5s}|{:^5s}|{:^5s}|{:^5s}|{:^5s}|{:^5s}|".format('k1',  'k2',  'k3','k4','k5',  's0',  's1',  's2'))
            print("{:^5}|{:^5}|{:^5}|{:^5}|{:^5}|{:^5}|{:^5}|{:^5}|".format( k1[0], k2[0], k3[0],k4[0],k5[0], s0[0], s1[0], s2[0]))
        return  k1[0], k2[0], k3[0],k4[0],k5[0], s0[0], s1[0], s2[0]
    else:
        pol1, pol2, pol3, pol4,pol5 = ffe_pol(lane=lane)
        if k1 != None:
            pol1 = (k1 >= 0)
            k1 = int(abs(k1))
            chip.PLL[lane].degenmain1_sum1 = bin_gray(k1) #reg0x00f5[7:4]
            chip.PLL[lane].degenmain0_sum1 = bin_gray(k1) #reg0x00f5[3:0]
        if k2 != None:
            pol2  = (k2>=0)
            k2 = int(abs(k2))
            chip.PLL[lane].degenmain1_sum2 = bin_gray(k2) #reg0x00f4[5:2]
            chip.PLL[lane].degenmain0_sum2 = bin_gray(k2) #reg0x00f3[15:12]
        if k3 != None:
            pol3 = (k3>=0)
            k3 = int(abs(k3))
            chip.PLL[lane].degenmain1_sum3 = bin_gray(k3) #reg0x00f2[15:12]
            chip.PLL[lane].degenmain0_sum3 = bin_gray(k3) #reg0x00f2[11:8]
        if k4 != None:
            pol4 = (k4>=0)
            k4 = int(abs(k4))
            chip.PLL[lane].degenmain1_sum4 = bin_gray(k4) #reg0x00ad[15:12]
            chip.PLL[lane].degenmain0_sum4 = bin_gray(k4) #reg0x00ad[11:8]
        if k5 != None:
            pol5 = (k5>=0)
            k5 = int(abs(k5))
            chip.PLL[lane].degensum1_sum4 = bin_gray(k5) #reg0x00f1[13:10]
            chip.PLL[lane].degensum0_sum4 = bin_gray(k5) #reg0x00f1[9:6]
        if s0 != None:
            chip.PLL[lane].degensum1_sum1 = bin_gray(s0) #reg0x00f4[15:12]
            chip.PLL[lane].degensum0_sum1 = bin_gray(s0) #reg0x00f4[11:8]
        if s1 != None:
            chip.PLL[lane].degensum1_sum2 = bin_gray(s1) #reg0x00f3[11:8]
            chip.PLL[lane].degensum0_sum2 = bin_gray(s1) #reg0x00f3[7:4]
        if s2 != None:
            chip.PLL[lane].degensum1_sum3 = bin_gray(s2) #reg0x00f2[7:4]
            chip.PLL[lane].degensum0_sum3 = bin_gray(s2) #reg0x00f2[3:0]

        ffe_pol(pol1, pol2, pol3,pol4,pol5,lane=lane)
        
def dfe(lane=None):
    """read dfe

    Args:
        lane (int, optional): target lane

    Returns:
        tuple: (f0,f1, f1/f0 ratio(percent), dfe initial value-f13)
    """    
    if lane == None: lane = gLane
    #if (lane == 2) or (lane == 3):
    #    f0, f1, th_list = chip.PAM100[lane].get_pam4_dfe()
    #    return f0,f1, f1/f0,f0+f1
    #elif (lane == 0) or (lane == 1):
    if is_fw_running():
        return fw_dfe(lane=lane,print_en=False)
    while chip.PAM100[lane].read_state_number_q < 20 : #reg0x0028[13:9]
        time.sleep(0.1)
            
    #f0, f1, th_list = chip.PAM100[lane].get_pam4_dfe()
    ths_sel_list = [x for x in range(12)]
    ths_list = []

    for val in ths_sel_list:
        chip.PAM100[lane].Ths_q_sel = val #wregBits (pam4_dfe_sel_addr, pam4_dfe_sel_bit_loc, val) #reg0x0088[7:4]
        time.sleep(0.01)
        readout = chip.PAM100[lane].read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc) #reg0x002f[15:4]
        readout2 = chip.PAM100[lane].read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc) #reg0x002f[15:4]
        if readout == readout2:
            result = ((float(readout)/2048.0)+1.0) % 2.0 - 1.0
            #print("\n%2d 0x%04X %6.3f"%(val,readout,result)),
        else:
            readout = chip.PAM100[lane].read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc) #reg0x002f[15:4]
            result = ((float(readout)/2048.0)+1.0) % 2.0 - 1.0
            #print("\n*%2d 0x%04X %6.3f"%(val,readout,result)),
        ths_list.append(result)
      
    f0 = (-3.0/16.0)*((ths_list[0]-ths_list[2])+(ths_list[3]-ths_list[5])+(ths_list[6]-ths_list[8])+(ths_list[9]-ths_list[11]))
    f1 = (-3.0/20.0)*((ths_list[0]+ths_list[1]+ths_list[2]-ths_list[9]-ths_list[10]-ths_list[11])+(1.0/3.0)*(ths_list[3]+ths_list[4]+ths_list[5]-ths_list[6]-ths_list[7]-ths_list[8]))

    return f0,f1, f1/f0*100, f1/(f0+f1)*21

def read_margin(lane=0):
    """read margin command

    Args:
        lane (int, optional): target lane
    """    
    for i in range(12):
        chip.PAM100[lane].plus_margin_sel = i #reg0x0088[15:12]
        chip.PAM100[lane].minus_margin_sel = i #reg0x0088[11:8]
        plus_margin = chip.PAM100[lane].read_plus_margin_q #reg0x0032[15:4]
        if plus_margin > (2**11)-1:
            plus_margin -= 2**12
        minus_margin = chip.PAM100[lane].read_minus_margin_q #reg0x0032[3:0]=read_minus_margin_q[11:8],reg0x0033[15:8]=read_minus_margin_q[7:0]
        if minus_margin > (2**11)-1:
            minus_margin -= 2**12
        print(plus_margin, minus_margin, plus_margin-minus_margin)
    print('')

def prbs_mode(): #restores back to prbs phy mode from either bypass mode or mission mode
    print("Host rate configured to 25.78125GHz NRZ")
    chip.RX_DIG_TOP[0].read_freq_accu  
    wregBits(0x80a0, [15,8],0x23) #host side dc out
    wregBits(0x82a0, [15,8],0x23)
    wregBits(0x84a0, [15,8],0x23)
    wregBits(0x86a0, [15,8],0x23)
    
    wregBits(0x94a0,[15,8],0x23) #line side dc out
    wregBits(0x96a0,[15,8],0x23) #line side dc out
    for ln in range(2):
        chip.TOPREG[0].fec_en_A                    =0
        chip.TOPREG[0].fec_en_B                    =0
        chip.PLL_F[ln].pu_intp_txpll =0
        chip.ANA_TOP_REG[ln].pu_intp =1 
        
        chip.PLL_F[ln].en_clk_80t_tx                =0
        chip.PLL_F[ln].en_clkb_fec                  =1
        chip.PLL_F[ln].en_halfrate_fecclk           =1
        
        chip.ANA_TOP_REG[ln].en_clkb_fec_rx         =1
        chip.ANA_TOP_REG[ln].en_halfrate_fecclk_rx  =0
        chip.ANA_TOP_REG[ln].pu_intp_ma             =1
        
        chip.PLL_F[ln].reg_OWEN_phase_rotator     =0
        chip.PLL_F[ln].reg_OW_phase_rotator       =0
        chip.PLL_F[ln].reg_masterless_mode_disable=0
        chip.PLL_F[ln].reg_phase_rotator_flip     =0
        chip.PLL_F[ln].reg_tx_rotator_disable     =0
        chip.PLL_F[ln].reg_refclk_mux             =0
        chip.PLL_F[ln].reg_phase_rotator_flip_tx  =0
        chip.PLL_F[ln].reg_intp_speed             =0
        
        chip.RX_DIG_TOP[ln].reg_lock_phase_flip =  0
        chip.RX_DIG_TOP[ln].reg_spd_sel1        =  0
        chip.RX_DIG_TOP[ln].reg_spd_sel2        =  0
        chip.RX_DIG_TOP[ln].reg_freq_mup        =  5
        chip.RX_DIG_TOP[ln].reg_freq_multiplier =  0
        chip.RX_DIG_TOP[ln].reg_freq_shift_sel  =  4
        
        chip.PLL_F[ln].pu_intp_txpll =1
        
    for lane in range(4):
        chip.PLL[lane].pu_intp_txpll              = 0 # off tx interpolator 
        if chip.PLL[lane].bypass_div2pi_tx == 0:
            chip.PLL[lane].bypass_div2pi_tx = 1
            chip.PLL[lane].pll_n_tx = chip.PLL[lane].pll_n_tx*2
            
            chip.PLL[lane].mmdiv_PORB_tx = 0 # mmdiv reset per Arshan  ( not really needed since line side no change
            time.sleep(0.0001)
            chip.PLL[lane].mmdiv_PORB_tx =1
                  

        chip.NRZ50[lane].reg_lock_phase_flip      = 0  
        chip.NRZ50[lane].reg_spd_sel1             = 0  
        chip.NRZ50[lane].reg_freq_shift_sel       = 4  
        chip.PLL[lane].reg_intp_speed             = 0  
        chip.PLL[lane].reg_OWEN_phase_rotator     = 0  
        chip.PLL[lane].reg_masterless_mode_disable= 0  
        chip.TOP_Q[lane].reg_halfrate_tx          = 0  
        
    
        chip.PLL[lane].pu_intp                     =1
        chip.PLL[lane].en_clkb_fec                 =1
        chip.PLL[lane].en_halfrate_fecclk          =1
        chip.PLL[lane].en_clkb_div_rx              =0
        chip.PLL[lane].en_div10_rx                 =1
        chip.NRZ50[lane].reg_spd_sel2              =0
        chip.NRZ50[lane].reg_freq_mup              =5
        chip.NRZ50[lane].reg_freq_multiplier       =0
        chip.PLL[lane].reg_OW_phase_rotator        =0
        chip.PLL[lane].reg_phase_rotator_flip      =0
        chip.PLL[lane].reg_tx_rotator_disable      =0
        chip.PLL[lane].reg_refclk_mux              =0
        chip.PLL[lane].reg_phase_rotator_flip_tx   =0
        
        chip.PAM100[lane].reg_lock_phase_flip = 0
        chip.PAM100[lane].reg_spd_sel1        = 0
        chip.PAM100[lane].reg_spd_sel2        = 0
        chip.PAM100[lane].reg_freq_mup        = 5
        chip.PAM100[lane].reg_freq_multiplier = 0
        chip.PAM100[lane].reg_freq_shift_sel  = 4
        
        chip.PLL[lane].pu_intp_txpll              = 1 # restore tx interpolator 



    wreg(0x981f,0x0  )
    wreg(0x8800,0x0  )
    wreg(0x8a00,0x0  )
    wreg(0x8c00,0x0  )
    wreg(0x8e00,0x0  )
    wreg(0x8803,0x801)
    wreg(0x8a03,0x801)
    wreg(0x8c03,0x801)
    wreg(0x8e03,0x801)
    wreg(0x9803,0x0  )
    wreg(0x9802,0x0  )
    wreg(0x9c00,0x0  )
    wreg(0x9c03,0x801)
    
    
    chip.MdioWr(0x9a00, 0x0000)
    chip.MdioWr(0x9a03, 0x0801)
    chip.MdioWr(0x9804, 0x0000)
    chip.MdioWr(0x9805, 0x0000)# use 0x0020 for CAUI; 0x0070 for KR FEC
    chip.MdioWr(0x4040, 0x0000)
    chip.MdioWr(0x4140, 0x0000)
    chip.MdioWr(0x4050, 0x0003)
    chip.MdioWr(0x4150, 0x0003)
    
    
    
    
    wregBits(0x80a0, [15,8],0xeb)
    wregBits(0x82a0, [15,8],0xeb)
    wregBits(0x84a0, [15,8],0xeb)
    wregBits(0x86a0, [15,8],0xeb)
    wregBits(0x94a0, [15,8],0xeb)
    wregBits(0x96a0, [15,8],0xeb)
        
    fw_ctrl(bit7=0,bit6=0,bit5=0,bit4=0)
    print('Squelch and FEC TX / RX control disabled ')
    lr_nrz()
    lr()
    fw_lr_p100()
    rate()

    
def switch_host_mode(mode=None):
    """Select the host side interface rate and signaling mode ( NRZ or PAM4 )

    mode='pam4'      : selects PAM4 signaling at 53.12500 Gbps (26.56250 Gbaud)
    
    mode='pamcpri'   : selects PAM4 signaling at 50.13504 Gbps (25.06752 Gbaud)
    
    mode='nrz'       : selects  NRZ signaling at 25.78125 Gbps
    
    mode='nrz26'     : selects  NRZ signaling at 26.56250 Gbps
    
    mode='nrzcpri24'   : selects  NRZ signaling at 24.33020 Gbps
    
    mode='nrzcpri25'   : selects  NRZ signaling at 25.0675 Gbps (50.13504/2.0)
    
    Args:
        mode (str, optional): 'pam4', 'pam4cpri', 'nrz' or 'nrzcpri'

    Returns:
        int: -1 if invalid mode selected
    """    
    fw_status = is_fw_running()
    if mode == None:
        print('mode choices are:', 'pam4', '=53.125Gbps' ,'OR' ,'nrz', '=25.78125Gbps')
        print('mode choices are:', 'pam4cpri', '=50.13504Gbps' ,'OR' ,'nrzcpri24', '=24.3302Gbps')
        print('mode choices are:', 'nrz26''=26.5625Gbps','OR','nrzcpri25','=25.0675Gbps')
    
    
    
    elif  'pam4' in mode.lower():
        prbs_mode()
        fw_ctrl(bit14=0)
        time.sleep(0.1)
        fw_lr()
        if fw_status==True: fw_halt()
        print('Choosen -','mode=', mode)
        ## pam4 mode
        
        wreg(0x80b0, 0x4000) # set tx to pam4 mode
        wreg(0x8041, 0x9fdf) # set rx to pam4 mode 
        wreg(0x82b0, 0x4000)
        wreg(0x8241, 0x9fdf)
        wreg(0x84b0, 0x4000) # set tx to pam4 mode
        wreg(0x8441, 0x9fdf) # set rx to pam4 mode 
        wreg(0x86b0, 0x4000)
        wreg(0x8641, 0x9fdf)
        
        pll_tx(68,24,lane=0) # 53.125G (26.5625*2) TX_N=68, Vcocap=27
        pll_tx(68,24,lane=1)
        pll_tx(68,24,lane=2) 
        pll_tx(68,24,lane=3)        
        
        pll_rx(68,24,lane=0) # 53.125G (26.5625*2) RX_N=68, Vcocap=25 ( 2 codes lower)
        pll_rx(68,24,lane=1)
        pll_rx(68,24,lane=2)
        pll_rx(68,24,lane=3)  
        
        pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=0)
        pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=1)
        pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=2)
        pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=3)
        pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=0)
        pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=1)
        pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=2)
        pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=3)
        
        atten2(1,lane=0) # enable atten2
        atten2(1,lane=1)
        atten2(1,lane=2)
        atten2(1,lane=3)        
        
        ffe_pu(1,1,0,0,lane=0)
        ffe_pu(1,1,0,0,lane=1)
        ffe_pu(1,1,0,0,lane=2)
        ffe_pu(1,1,0,0,lane=3)
        
        gc(1,1,lane=0)  # enable graycode
        gc(1,1,lane=1)
        gc(1,1,lane=2)
        gc(1,1,lane=3)
        
        if tx_prbs_en(lane=0)==1:
            tx_prbs_en(en=0,lane=0) # toggle prbs
            tx_prbs_en(en=0,lane=1)
            tx_prbs_en(en=0,lane=2) # toggle prbs
            tx_prbs_en(en=0,lane=3)
            
            tx_prbs_en(en=1,lane=0)  # prbs enable
            tx_prbs_en(en=1,lane=1)
            tx_prbs_en(en=1,lane=2)
            tx_prbs_en(en=1,lane=3)    
        
        
        
        #if tx_prbs_mode(lane=0) == 'PRBS31':
        #    print " NOTE in Scope does not support PRBS31 pattern, change pattern "
        if 'cpri' in mode.lower():
            # Configure for CPRI rate = 50.135Gb/s PAM4
            pll_tx(64,37,lane=0) 
            pll_tx(64,37,lane=1) 
            pll_tx(64,37,lane=2) 
            pll_tx(64,37,lane=3) 
            pll_rx(64,37,lane=0) # might want to test 37
            pll_rx(64,37,lane=1)
            pll_rx(64,37,lane=2)
            pll_rx(64,37,lane=3)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=0)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=1)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=2)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=3)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=0)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=1)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=2)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=3)

        for ln in range(4):
            wreg(0x8000+0x200*ln,0x1aeb) # release PAM4 reset
            wreg(0x8181+0x200*ln,0x1980) # Put NRZ in reset
            
        time.sleep(1)
        if fw_status == True:fw_continue()
        lr()
        rate()
        
    elif 'nrz' in mode.lower():
        prbs_mode()
        fw_ctrl(bit14=1)
        time.sleep(0.1)
        fw_lr()
        if fw_status == True:fw_halt()
        print('Choosen -','mode=', mode)
        # set to nrz mode
        
        wreg(0x80b0, 0x4802) # set tx to nrz mode
        wreg(0x8041, 0x1fdf) # set rx to nrz mode
        wreg(0x82b0, 0x4802)
        wreg(0x8241, 0x1fdf)
        wreg(0x84b0, 0x4802) # set tx to nrz mode
        wreg(0x8441, 0x1fdf) # set rx to nrz mode
        wreg(0x86b0, 0x4802)
        wreg(0x8641, 0x1fdf)
        
        pll_tx(66,30,lane=0) # 25.78125G TX_N=66, Vcocap=33
        pll_tx(66,30,lane=1)
        pll_tx(66,30,lane=2) 
        pll_tx(66,30,lane=3)        
        
        pll_rx(66,30,lane=0) # 25.78125G TX_N=66, Vcocap=32 ( 1 codes lower)
        pll_rx(66,30,lane=1)
        pll_rx(66,30,lane=2)
        pll_rx(66,30,lane=3)        
        
        atten2(0,lane=0) # disable atten2
        atten2(0,lane=1)
        atten2(0,lane=2)
        atten2(0,lane=3)   

        ffe_pu(0,0,0,0,lane=0) # disable ffe
        ffe_pu(0,0,0,0,lane=1)
        ffe_pu(0,0,0,0,lane=2)
        ffe_pu(0,0,0,0,lane=3)
    
        skef(1,4,1,7,lane=0) # use fixed skef values
        skef(1,4,1,7,lane=1)
        skef(1,4,1,7,lane=2)
        skef(1,4,1,7,lane=3)
        
        gc(0,0,lane=0)  # disable graycode
        gc(0,0,lane=1)
        gc(0,0,lane=2)
        gc(0,0,lane=3)
        
        wregBits(0x8179, [6], 1) # bb_mode enable
        wregBits(0x8379, [6], 1) # bb_mode enable
        wregBits(0x8579, [6], 1) # bb_mode enable
        wregBits(0x8779, [6], 1) # bb_mode enable
        
        if tx_prbs_en(lane=0)==1:
            tx_prbs_en(en=0,lane=0) # toggle prbs 
            tx_prbs_en(en=0,lane=1)     
            tx_prbs_en(en=0,lane=2)
            tx_prbs_en(en=0,lane=3)
        
            tx_prbs_en(en=1,lane=0) # toggle prbs 
            tx_prbs_en(en=1,lane=1)     
            tx_prbs_en(en=1,lane=2)
            tx_prbs_en(en=1,lane=3)
        
        #if tx_prbs_mode(lane=0) == 'PRBS13':
        #    print " NOTE in NRZ mode - pattern changes to PRBS15,it is not PRBS13 "

        #if tx_prbs_mode(lane=0) == 'PRBS31':
        #    print " NOTE in Scope does not support PRBS31 pattern, change pattern "
            
        if '26' in mode.lower(): # OW pll for 26p5625G NRZ
            pll_tx(68,24,lane=0) # 26.5625 TX_N=68, Vcocap=27
            pll_tx(68,24,lane=1)
            pll_tx(68,24,lane=2) 
            pll_tx(68,24,lane=3)        
            
            pll_rx(68,24,lane=0) # 26.5625 RX_N=68, Vcocap=25 ( 2 codes lower)
            pll_rx(68,24,lane=1)
            pll_rx(68,24,lane=2)
            pll_rx(68,24,lane=3)  
            
            pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=0)
            pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=1)
            pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=2)
            pll_frac_tx(pll_n_frac_tx = 0, smen_tx = 0, sdm_order_tx= 0,mmdiv_tx= 1, lane=3)
            pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=0)
            pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=1)
            pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=2)
            pll_frac_rx(pll_n_frac_rx = 0, smen_rx = 0, sdm_order_rx= 0,mmdiv_rx= 1, lane=3)
        
        
        if 'cpri24' in mode.lower(): #nrz_24.33G
            pll_tx(62,47,lane=0) 
            pll_tx(62,47,lane=1)
            pll_tx(62,47,lane=2) 
            pll_tx(62,47,lane=3)
            pll_rx(62,47,lane=0) 
            pll_rx(62,47,lane=1)
            pll_rx(62,47,lane=2)
            pll_rx(62,47,lane=3)
            pll_frac_tx(pll_n_frac_tx = 0x490d, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=0)
            pll_frac_tx(pll_n_frac_tx = 0x490d, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=1)
            pll_frac_tx(pll_n_frac_tx = 0x490d, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=2)
            pll_frac_tx(pll_n_frac_tx = 0x490d, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=3)
            pll_frac_rx(pll_n_frac_rx = 0x490d, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=0)
            pll_frac_rx(pll_n_frac_rx = 0x490d, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=1)
            pll_frac_rx(pll_n_frac_rx = 0x490d, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=2)
            pll_frac_rx(pll_n_frac_rx = 0x490d, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=3)
            
        if 'cpri25' in mode.lower(): #nrz_25.0675GNRZ
            pll_tx(64,37,lane=0) 
            pll_tx(64,37,lane=1) 
            pll_tx(64,37,lane=2) 
            pll_tx(64,37,lane=3) 
            pll_rx(64,37,lane=0) # might want to test 37
            pll_rx(64,37,lane=1)
            pll_rx(64,37,lane=2)
            pll_rx(64,37,lane=3)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=0)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=1)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=2)
            pll_frac_tx(pll_n_frac_tx = 0x2c3a, smen_tx = 1, sdm_order_tx= 2,mmdiv_tx= 2, lane=3)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=0)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=1)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=2)
            pll_frac_rx(pll_n_frac_rx = 0x2c3a, smen_rx = 1, sdm_order_rx= 2,mmdiv_rx= 2, lane=3)
            
       
        
        for ln in range(4):
            wreg(0x8000+0x200*ln,0x9aeb) # put PAM4 in reset
            wreg(0x8181+0x200*ln,0x1180) # release NRZ reset
        
        if fw_status==True:fw_continue()
        time.sleep(1)
        lr_nrz()
        rate()
    else:
        print('invalid mode')
        return -1
    time.sleep(4)
    
# ##############################################
# '''
# level 2 - CONDOR LP rx
# '''
def agcgain(gain1 = None, gain2 = None, lane=None):
    """agcgain control

    Args:
        gain1 (int, optional): stage 1 agc gain
        gain2 (int, optional): stage 2 agc gain
        lane (int, optional): target lane
        
    Returns:
        tuple: (agcgain1 value, agcgain2 value)
    """    
    if lane == None: lane = gLane
    if gain1  == gain2 == None:
        gain1 = gray_bin(chip.PLL[lane].agcgain1) #reg0x00f5[12:8]=agcgain1[4:0],reg0x00c4[10]=agcgain1[5],reg0x00c4[9]=agcgain1[6]
        gain2 = gray_bin(chip.PLL[lane].agcgain2) #reg0x00c4[8]=agcgain2[0],reg0x00c4[7]=agcgain2[1],reg0x00c4[6]=agcgain2[2],reg0x00c4[5]=agcgain2[3],reg0x00c4[4]=agcgain2[4],reg0x00c4[3]=agcgain2[5],reg0x00c4[2]=agcgain2[6]
        return gain1, gain2
    else:
        if gain1 != None: chip.PLL[lane].agcgain1 = bin_gray(gain1) #reg0x00f5[12:8]=agcgain1[4:0],reg0x00c4[10]=agcgain1[5],reg0x00c4[9]=agcgain1[6]
        if gain2 != None: chip.PLL[lane].agcgain2 = bin_gray(gain2) #reg0x00c4[8]=agcgain2[0],reg0x00c4[7]=agcgain2[1],reg0x00c4[6]=agcgain2[2],reg0x00c4[5]=agcgain2[3],reg0x00c4[4]=agcgain2[4],reg0x00c4[3]=agcgain2[5],reg0x00c4[2]=agcgain2[6]
        #else:
    #    print 'lane error'

def ctle(ctle1 = None, ctle2 = None,lane=None):
    """clte control

    Args:
        ctle1 (int, optional): stage 1 peaking control
        ctle2 (int, optional): stage 2 peaking control
        lane (int, optional): target lane

    Returns:
        tuple: (ctle 1 value, ctle 2 value)
    """    
    if lane == None: lane = gLane
    if ctle1 == ctle2 ==  None:
        val1 = chip.PLL[lane].agc_degen #reg0x00f8[9]=agc_degen[9],reg0x00f8[8:0]=agc_degen[8:0]
        ctle1 = val1 & 0x1f
        ctle2 = val1 >> 5
        return ctle1, ctle2
    else:
        val1 = chip.PLL[lane].agc_degen #reg0x00f8[9]=agc_degen[9],reg0x00f8[8:0]=agc_degen[8:0]
        initctle1 = val1 & 0x1f
        initctle2 = val1 >> 5
        if ctle1 != None:
            val1 = ctle1
        else:
            val1 = initctle1
        if ctle2 !=None:
            val2 = ctle2
        else:
            val2 = initctle2
        
        chip.PLL[lane].agc_degen = val1 + (val2 << 5) #reg0x00f8[9]=agc_degen[9],reg0x00f8[8:0]=agc_degen[8:0]

def input_mode(mode = None,lane=None):
    """input couple mode

    Args:
        mode (str, optional): 'ac' or 'dc'
        lane (int, optional): target lane

    Returns:
        str: indicate if in ac or dc couple mode
    """    
    if lane == None: lane = gLane
    if mode == None:
        mode = chip.PLL[lane].en_vcominbuf #reg0x00f4[0]
        if mode == 1: return 'ac'
        else: return 'dc'
    else:
        if type(mode) == str:
            if mode == 'ac': mode = 1
            else: mode = 0
        chip.PLL[lane].en_vcominbuf = mode #reg0x00f4[0]



        
def ready(lane=None):
    """check if lane is ready

    Args:
        lane (int, optional): target lane

    Returns:
        tuple: (signal detect, phy ready status)
    """    
    if lane == None: lane = gLane
    sd = chip.PAM100[lane].read_sig_detect_s #reg0x0030[0]
    phy = chip.PAM100[lane].read_phy_ready_s #reg0x0030[1]
    time.sleep(0.001)
    sd = chip.PAM100[lane].read_sig_detect_s #reg0x0030[0]
    phy = chip.PAM100[lane].read_phy_ready_s #reg0x0030[1]
    return sd, phy

def delta(val = None,lane=None):
    """delta control

    Args:
        val (int, optional): delta overwrite value
        lane (int, optional): target lane

    Returns:
        int: delta value
    """    
    if lane == None: lane = gLane
    if val == None:
        val = twos_to_int(chip.PAM100[lane].read_delta_q,7) #reg0x0040[13:7]
        return val
    else:
        chip.PAM100[lane].OWEN_delta_q = 1 #reg0x0012[13]
        chip.PAM100[lane].OW_delta_q = int_to_twos(val,7) #reg0x0012[12:6]

def f13(val = None,lane=None): 
    """initial delta control
    
    Args:
        val (int, optional): initial delta value
        lane (int, optional): target lane

    Returns:
        int: inital delta value
    """    
    if lane == None: lane = gLane
    if val == None:
        val = chip.PAM100[lane].toSM_f1over3_init #reg0x0004[11:5]
        return val
    else:
        chip.PAM100[lane].toSM_f1over3_init = val #reg0x0004[11:5]

def lane_reset_simple(lane=None):
    """issue lane reset simple

    Args:
        lane (int, optional): target lane
    """    
    if lane == None: lane = gLane
    chip.PAM100[lane].SM_reset = 1 #reg0x0000[15]
    chip.PAM100[lane].statemachine_continue = 0 #reg0x0011[13]
    chip.PAM100[lane].statemachine_continue = 1 #reg0x0011[13]
    chip.PAM100[lane].step_state_machine_en = 1 #reg0x0011[7]
    chip.PAM100[lane].step_state_machine = 0 #reg0x0011[6]
    chip.PAM100[lane].step_state_machine = 1 #reg0x0011[6]
    chip.PAM100[lane].SM_reset = 0 #reg0x0000[15]
    fw_reg(163, 1<<lane) # new update
    chip.PAM100[lane].step_state_machine_en = 0 #reg0x0011[7]
    
def fw_lr(lane=0):
    if chip.PAM100[lane].reg_pam4_en == 1:
        lr_pam4(lane=lane)
    else:
        lr_nrz(lane=lane)
    
    
def lr_pam4(lane=None):
    """issue lane reset simple or lane reset depending on fw status for 4 lanes
    """    
    if lane ==None: 
        lane = list(range(4))
    elif type(lane)==int:
            lane= [lane]

    for x in lane:
        if is_fw_running:lane_reset_simple(x)
        else:         lane_reset_simple(x)
    
    
lr = lr_pam4

    
    
def fw_fastboot(en=None,lane=0):
    """enable / disable control for pam4 fastboot mode

    Args:
        en (bool, optional): True to enable fastboot mode; False to disable fastboot mode
        lane (int, optional): target lane
    """    
    if en==False:
            fw_reg(16, 0xffff)
    elif en == True:
            fw_reg(16,0xC000)
            print(" LP_mode_FastLink PAM4 enabled. Use this mode only with test condition is not changed. Use default mode fastboot=False")
    else:
        if fw_reg(16) == 0xC000: # enabled
            return 1
        else:#disabled
            return 0

            
def fw_fastboot_nrz(en=None,lane=0):
    """enable / disable control for nrz fastboot mode

    Args:
        en (bool, optional): True to enable fastboot mode; False to disable fastboot mode
        lane (int, optional): target lane
    """    
    if en==False:
            fw_reg(144,0xffff)
    elif en == True:
            fw_reg(144,0)
            print(" LP_mode_FastLink NRZ enabled. Use this mode only with test condition is not changed. Use default mode otherwise by fastboot=False")
    else:
        if fw_reg(144) == 0: # enabled
            return 1
        else:#disabled
            return 0 
    
def updn(en=0,t2=2, t3=3, t4=0, flip=1,lane=0):
    """updown mode control 

    Args:
        en (int, optional): enable with 1 or 0
        t2 (int, optional): phase 2 control
        t3 (int, optional): phase 3 control
        t4 (int, optional): phase 4 control
        flip (int, optional): cntrl 6-8 enable
        lane (int, optional): target lane
    """    
    if en == 1:#wregBits(0x8042, [15, 14], t2)  
        chip.PAM100[lane].updn_phase2_mux = t2   #reg0x0042[15:14]
        chip.PAM100[lane].updn_phase3_mux = t3   #reg0x0042[13:12]
        chip.PAM100[lane].updn_phase4_mux = t4   #reg0x0042[11:10]
        chip.PAM100[lane].cntr6_enable = flip    #reg0x0042[4]
        chip.PAM100[lane].cntr7_enable = flip    #reg0x0042[3]
        chip.PAM100[lane].cntr8_enable = flip    #reg0x0042[2]
        chip.PAM100[lane].theta2_update_mode =  1#reg0x0041[12]
        chip.PAM100[lane].theta3_update_mode =  1#reg0x0041[11]
        chip.PAM100[lane].theta4_update_mode =  1#reg0x0041[10]
        chip.PAM100[lane].OWEN_theta4_acc = 0    #reg0x0047[7]
        chip.PAM100[lane].OWEN_theta3_acc = 0    #reg0x0047[15]
        chip.PAM100[lane].OWEN_theta2_acc = 0    #reg0x0046[7]
    else:
        chip.PAM100[lane].updn_phase2_mux = t2    #reg0x0042[15:14]
        chip.PAM100[lane].updn_phase3_mux = t3    #reg0x0042[13:12]
        chip.PAM100[lane].updn_phase4_mux = t4    #reg0x0042[11:10]
        chip.PAM100[lane].cntr6_enable = flip     #reg0x0042[4]
        chip.PAM100[lane].cntr7_enable = flip     #reg0x0042[3]
        chip.PAM100[lane].cntr8_enable = flip     #reg0x0042[2]
        chip.PAM100[lane].theta2_update_mode = 0  #reg0x0041[12]
        chip.PAM100[lane].theta3_update_mode = 0  #reg0x0041[11]
        chip.PAM100[lane].theta4_update_mode = 0  #reg0x0041[10]
        chip.PAM100[lane].OWEN_theta4_acc = 0     #reg0x0047[7]
        chip.PAM100[lane].OWEN_theta3_acc = 0     #reg0x0047[15]
        chip.PAM100[lane].OWEN_theta2_acc = 0     #reg0x0046[7]
        
def lane_reset(t=1,lane=None):
    """issue lane reset

    Args:
        t (int, optional): wait time to see state >=0x12
        lane (int, optional): target lane
    """    
    if is_fw_running():
        print('use lr(lane=target) when using firmware\nlane_reset not executed')
        return -1
    
    if lane == None: lane = gLane

    updn_org = updn(lane=lane)
    updn(en=0, lane=lane)
    chip.PAM100[lane].SM_reset = 1                #reg0x0000[15]
    chip.PAM100[lane].statemachine_continue = 0        
    chip.PAM100[lane].statemachine_continue = 1   #reg0x0011[13]
    chip.PAM100[lane].step_state_machine_en = 1   #reg0x0011[7]
    chip.PAM100[lane].step_state_machine = 0      #reg0x0011[6]
    chip.PAM100[lane].step_state_machine = 1      #reg0x0011[6]
    chip.PAM100[lane].SM_reset = 0                #reg0x0000[15]
    chip.PAM100[lane].step_state_machine_en = 0   #reg0x0011[7]
    for i in range(int(t*1000)):
        if chip.PAM100[lane].read_state_number_q>= 0x12: #reg0x0028[13:9]
            break
        else:
            time.sleep(0.001)
    updn(en=updn_org,lane=lane)
def lane_reset_fast(lane=None):
    """issue lane reset fast

    Args:
        lane (int, optional): target lane
    """    
    if is_fw_running():
        print('use lr(lane=target) when using firmware\nlane_reset not executed')
        return -1
    if lane == None: lane = gLane
    ''' t is the time delay to turn on comparator mode '''
    updn_org = updn(lane=lane)
    updn(en=0, lane=lane)
    chip.PAM100[lane].SM_reset = 1 #reg0x0000[15]
    chip.PAM100[lane].statemachine_continue = 1 #reg0x0011[13]
    chip.PAM100[lane].OWEN_adc_cal_start_q =1 #reg0x001f[1]
    chip.PAM100[lane].OW_adc_cal_start_q =0 #reg0x001f[0]
    chip.PAM100[lane].OWEN_toSM_Cal_done =1 #reg0x0023[3]
    chip.PAM100[lane].OW_toSM_Cal_done =0 #reg0x0023[2]
    chip.PAM100[lane].statemachine_continue = 0 #reg0x0011[13]
    chip.PAM100[lane].SM_reset = 0 #reg0x0000[15]
    chip.PAM100[lane].OWEN_toSM_Cal_done =0 #reg0x0023[3]
    chip.PAM100[lane].OWEN_adc_cal_start_q =0 #reg0x001f[1]
    for i in range(int(t*1000)):
        if chip.PAM100[lane].read_state_number_q >= 0x12: #reg0x0028[13:9]
            break
        else:
            time.sleep(0.001)
    updn(en=updn_org,lane=lane)

def wait_rdy(t = 1,lane=None):
    """poll ready bit with max wait time of t

    Args:
        t (int, optional): max wait time in seconds
        lane (int, optional): target lane 

    Returns:
        int: ready status
    """
    if lane == None: lane = gLane
    i = 0
    while(i<t):
        rdy = ready(lane=lane)
        em = eye(lane=lane)[-1]
        if sum(rdy) == 2 and em != 0.0: 
            break
        time.sleep(0.001)
        i += 0.001
    return rdy


def eye(lane=None):
    """read host side pam4 eye
    
    Args:
        lane (int, optional): target lane

    Returns:
        list: [eye0,eye1,eye2]
    """    
    if is_fw_running():
        return fw_eye(lane=lane,print_en=False)
        
    else:
        if lane == None: lane = gLane
        dac_v = dac(lane=lane)[1]
        em = []
        for i in range(3):
            em_reg = []
            for j in range(4):
                chip.PAM100[lane].plus_margin_sel = i + j * 3 #reg0x0088[15:12]
                chip.PAM100[lane].minus_margin_sel = i + j * 3 #reg0x0088[11:8]
                em_reg.append(twos_to_int(chip.PAM100[lane].read_plus_margin_q,12) - twos_to_int(chip.PAM100[lane].read_minus_margin_q,12)) #reg0x0032[15:4], reg0x0032[3:0]=read_minus_margin_q[11:8],reg0x0033[15:8]=read_minus_margin_q[7:0]
            em.append((float(min(em_reg)) / 2048.0) * ( 100 + 50 * float(dac_v)))
        return em
        
        
def edge_control(edge_sel=None, edge_clk_gm_sel=None, addcap=None,lane=None):
    """function to control edge value; not for user; see edge()
    
    Args:
        edge_sel (int, optional): program edge sel 
        edge_clk_gm_sel (int, optional): program edge clock gm select
        addcap (int, optional): program edge (add caps)
        lane (int, optional): target lane

    Returns:
        tuple: (edge sel, edge clock gm sel, addcap)
    """    
    if lane == None: lane=gLane
    if edge_sel == edge_clk_gm_sel == addcap == None:
        return chip.PLL[lane].edge_sel,chip.PLL[lane].edge_clk_gm_sel,chip.PLL[lane].addcapxl #reg0x00e4[4],reg0x00e4[6:5],reg0x00e6[15:12]
    else:
        if addcap != None: 
            chip.PLL[lane].addcapxl = addcap #reg0x00e6[15:12]
            chip.PLL[lane].addcapxr = addcap #reg0x00e6[11:8]
            chip.PLL[lane].addcapyl = addcap #reg0x00e6[7:4]
            chip.PLL[lane].addcapyr = addcap #reg0x00e6[3:0]
        if edge_sel !=None:
            chip.PLL[lane].edge_sel = edge_sel #reg0x00e4[4]
        if edge_clk_gm_sel!=None:
            chip.PLL[lane].edge_clk_gm_sel = edge_clk_gm_sel #reg0x00e4[6:5]
            
def edge(idx=None,lane=None,print_en=True): 
    """control edge value by index 0-13

    Args:
        idx (int, optional): set edge values to pre set values
        lane (int, optional): target lane
        print_en (bool, optional): print enable by True or False

    Returns:
        int: current edge index value
    """    
    if lane == None: lane = gLane
    if idx == None: 
        if print_en :print(' pass an idx value of 0 - 13; 0 for less delay 13 for more delay')
        read_reg =  edge_control(lane=lane)
           #idx     #edge_sel    edge_clk_gm_sel[1:0]    addcap[1:0]
    edgeindex = [[0, 0,0,0,15.6],
                 [1, 0,0,1,16.94],
                 [2, 0,0,2,18.34],
                 [3, 0,0,3,19.75],
                 [4, 0,2,3,20.01],
                 [5, 0,1,3,20.64],
                 [6, 0,3,3,22.15],
                 [7, 1,0,0,23.28],
                 [8, 1,0,1,24.43],
                 [9, 1,0,2,25.67],
                 [10,1,0,3,26.95],
                 [11,1,2,3,27.09],
                 [12,1,1,3,27.44],
                 [13,1,3,3,28.43],]
    if idx !=None:
        edge_control(edge_sel=edgeindex[idx][1], edge_clk_gm_sel=edgeindex[idx][2], addcap=edgeindex[idx][3],lane=lane)
        print('Using IDX:%s\nedge_sel=%s\nedge_clk_gm_sel=%s\naddcap=%s\ndelay=%.2f'%(edgeindex[idx][0],edgeindex[idx][1],edgeindex[idx][2],edgeindex[idx][3],edgeindex[idx][4]))
    else: # no idx value get idx
        for set_idx in edgeindex:
            if ((read_reg[0] == set_idx[1]) and (read_reg[1] == set_idx[2])and (read_reg[2] == set_idx[3])):
                if print_en:print('Using IDX:%s\nedge_sel=%s\nedge_clk_gm_sel=%s\naddcap=%s\ndelay=%.2f'%(set_idx[0],set_idx[1],set_idx[2],set_idx[3],set_idx[4]))
                return set_idx[0]
        

        
def skef(en = None, degen = None, addcap = None, skefgain = None,lane=None):
    """read and write skin effect for host side pam4

    Args:
        en (int, optional): enable(1) or disable(0) skin effect
        degen (int, optional): edit degen value for skin effect
        addcap (int, optional): edit addcap value for skin effect
        skefgain (int, optional): edit gain for skin effect
        lane (int, optional): target lane

    Returns:
        tuple: (enable skin effect status, skin effect degen value, skin effect add cap value, skin effect gain value)
    """    
    if lane == None: lane = gLane

    if en == None and degen == None and addcap == None and skefgain == None:
        return chip.PLL[lane].en_skef, chip.PLL[lane].skef_degen, chip.PLL[lane].skef_addcap, chip.PLL[lane].skef_gain #reg0x00ed[6],reg0x00ed[5:3],reg0x00ed[2:0],reg0x00cc[7]=skef_gain[0],reg0x00cc[6]=skef_gain[1],reg0x00c7[10]=skef_gain[2]
    else:
        if en != None: chip.PLL[lane].en_skef = en #reg0x00ed[6]
        if degen != None: chip.PLL[lane].skef_degen = degen #reg0x00ed[5:3]
        if addcap != None: chip.PLL[lane].skef_addcap = addcap #reg0x00ed[2:0]
        if skefgain != None: chip.PLL[lane].skef_gain = (skefgain) #reg0x00cc[7]=skef_gain[0],reg0x00cc[6]=skef_gain[1],reg0x00c7[10]=skef_gain[2]


def atten(en3db = None, termtune=None,agc_attn=None, lane=None):
    """set attenuators for host side pam4

    Args:
        en3db (int, optional): enable / disable 3 dB attenuator
        termtune (int, optional): input termination 0-3
        agc_attn (int, optional): input stage 1 attenuator 0-3
        lane (int, optional): target lane

    Returns:
        tuple: (enable status of 3dB, termination tune, agc gain attenuator)
    """    
    if lane == None: lane = gLane
    if en3db == termtune ==agc_attn== None:
        en3db = chip.PLL[lane].rx_3db_atten_en #reg0x00c9[12]
        termtune = chip.PLL[lane].rx_term_tune #reg0x00c9[14:13]
        agc_attn = chip.PLL[lane].agcgain_attn #reg0x00c5[10:9]
        return en3db, termtune,agc_attn
    else:
        if en3db != None:chip.PLL[lane].rx_3db_atten_en = en3db  #reg0x00c9[12]
        if termtune !=None:chip.PLL[lane].rx_term_tune = termtune  #reg0x00c9[14:13]
        if agc_attn != None:chip.PLL[lane].agcgain_attn = agc_attn  #reg0x00c5[10:9]
    


        
def rx(lane=None):
    """host side pam4 reciever parameter print out

    Args:
        lane (int, optional): target lane
    """    
    if lane == None: lane = gLane
    mode = input_mode(lane = lane)
    checker, prbs = rx_prbs_mode(lane=lane)
    em = eye(lane=lane)[0]
    dacv = dac(lane=lane)[1]
    em_pam4 = eye(lane=lane)
    ctle_val = ctle(lane=lane)
    delta_val = delta(lane=lane)
    
    agcgain_val = agcgain(lane=lane)
    skef_en, skef_val, skef_addcap, degendac_skef = skef(lane=lane)
    edge_val = edge(lane=lane,print_en=False)
    attenuator1 = atten(lane=lane)
    #print "Input Mode: %s, Rx checker: %s, %s, dac: %2d, eye: %6.2f, %6.2f, %6.2f, %6.2f, delta: %d, ctle: %2d, %1d/%1d, agc_gain: %d, skef: en = %d, val = %d, addcap = %d, edge: %s"%(mode, bool(checker), prbs, dac, em, em_pam4[0], em_pam4[1], em_pam4[2], delta_val, ctle_val, ctle_map_val[0], ctle_map_val[1], agcgain_val, skef_en, skef_val, skef_addcap, ','.join(map(str, edge_val)))
    print("Input Mode: %s, Rx checker: %s, %s, dac: %2d, eye: %6.2f, %6.2f, %6.2f, %6.2f, delta: %d, ctle: %s,agc_gain: %s,Atten1: %s\n skef: en = %d, val = %d, addcap = %d, degendacskef = %d, edge: %s"%(mode, bool(checker), prbs, dacv, em, em_pam4[0], em_pam4[1], em_pam4[2], delta_val, ctle_val, agcgain_val,attenuator1, skef_en, skef_val, skef_addcap,degendac_skef, edge_val))

def prbs_rst(lane=None):
    """issue prbs counter reset

    Args:
        lane (int, optional): target lane
    """    
    if lane == None: lane = gLane
    chip.PAM100[lane].prbs_sync_cntr_reset = 0 #reg0x0043[0]
    time.sleep(0.001)
    chip.PAM100[lane].prbs_sync_cntr_reset = 1 #reg0x0043[0]
    time.sleep(0.001)
    chip.PAM100[lane].prbs_sync_cntr_reset = 0 #reg0x0043[0]
def rx_checker(status = None,lane=None):
    """host side pam4 rx checker power up bit

    Args:
        status (int, optional): rx checker power up
        lane (int, optional): target lane

    Returns:
        int: prbs rx checker power up status
    """    
    if lane == None: lane = gLane
    if status == None:
        return chip.PAM100[lane].prbs_sync_checker_pu #reg0x0043[3]
    else:
        chip.PAM100[lane].prbs_sync_checker_pu = status #reg0x0043[3]
def get_err(lane=None):    
    """read prbs counts for host side pam4 lane

    Args:
        lane (int, optional): target lane

    Returns:
        tuple: (prbs counts, lane ready status)
    """    
    if lane == None: lane = gLane
    checker = rx_checker(lane=lane)
    rdy = ready(lane=lane)
    if checker == 0:
        print("***PRBS checker is off***")
        return -1, rdy
    err = chip.PAM100[lane].read_prbs_sync_err_cntr #reg0x0050[15:0]=read_prbs_sync_err_cntr[31:16],reg0x0051[15:0]=read_prbs_sync_err_cntr[15:0]
    return err, rdy


def prbs_checker_pu(en=1,lane=0):
    chip.PAM100[lane].prbs_checker_pu=en
    chip.PAM100[lane].prbs_sync_checker_pu=en
    time.sleep(0.1)
    
def ber(lane=None,rst=1,t=1,print_en=False):
    """calculate host side pam4 ber

    Args:
        lane (int, optional): [description]. target lane
        rst (int, optional): option to clear prbs count register before ber collection
        t (int, optional): time to collect ber in seconds
        print_en (bool, optional): print enable by true or false
    Returns:
        float: calculated ber
    """    
    prbs_checker_pu(en=1,lane=lane)
    if lane == None: lane = gLane
    if ready(lane=lane) != (1,1):
        if print_en:print("Not ready...")
        return
    em = eye(lane=lane)[-1]
    if em < 50.0:
        if print_en:print("Eye margin is %dmV, not healthy..."%em)
    if(rst==1): 
        prbs_rst(lane=lane)
    err_cnt_pre, status = get_err(lane=lane)
    if status == 0:
        return -1
    time.sleep(t)
    err_cnt_post, status = get_err(lane=lane)
    if status == 0:
        return -1
    err = err_cnt_post - err_cnt_pre
    data_rate = 53.125 #pll(lane_obj)[-1]
    ber = float(err)/(t*data_rate*pow(10,9))
    if err < 0:
        if print_en:print("Too many errors, counter overflowed")
    if err == None:ber=-1
    prbs_checker_pu(en=0,lane=lane)
    return ber    

def ber_demux(lanes=[0,1],rst=1,t=1,ber_per_lane=0,print_en=0):
    """calculate host side pam4 ber demuxed

    Args:
        lane (list, optional): target lane
        rst (int, optional): option to clear prbs count register before ber collection
        t (int, optional): time to collect ber in seconds
        ber_per_lane (int, optional): option to return raw ber in addition to ber_dem
        print_en (bool, optional): print enable by true or false
    Returns:
        float/list: ber_demuxed,calculated ber; or just ber_demuxed
    """    
    k=0
    ber_sum=0
    ber_lane=[0,0]
    for lane in lanes:
        ber_this_lane = ber(lane=lane,rst=rst,t=t)
        ber_lane[k] = ber_this_lane
        ber_sum = ber_sum+ber_this_lane        
        k = k+1
            
    ber_dem = ber_sum/k
    if(print_en==1):
        print("Combined BER of lanes:", lanes,"=",ber_dem)
    if(ber_per_lane==1):
        return ber_dem,ber_lane
    else:
        return ber_dem

            
############################ FW Commands ################################
print_en=False
def fw_hash():
    """read fw hashcode

    Returns:
        int: fw hash code
    """    
    chip.TOPREG[0].reserved_reg2 = 0xf000 #reg0x9815[15:0]
    cnt=0
    while(chip.TOPREG[0].reserved_reg2 & 0x0f00 != 0x0f00):  #reg0x9815[15:0]
        cnt += 1
        if (cnt > 100): break
        pass
    high_word = (chip.TOPREG[0].reserved_reg2 & 0xff)  # upper byte #reg0x9815[15:0]
    low_word = (chip.TOPREG[0].reserved_reg3 & 0xffff) # lower bytes #reg0x009816[15:0]
    hash_code = (high_word <<16) + low_word
    if print_en: print(("\n....FW Hash Code: 0x%06X" %(hash_code)))
    return hash_code
    
    
def fw_crc():
    """read fw crc

    Returns:
        int: fw_crc value
    """    
    chip.TOPREG[0].reserved_reg2 = 0xf001  #reg0x9815[15:0]
    cnt = 0
    while(chip.TOPREG[0].reserved_reg2 & 0x0f00 != 0x0f00): #reg0x9815[15:0]
        cnt += 1
        if (cnt > 100): break
        pass
    checksum_code  = chip.TOPREG[0].reserved_reg3 #reg0x009816[15:0]
    if print_en: print(("\n....FW CRC Checksum: 0x%04X\n" %(checksum_code))) 
    return checksum_code
    
def dac(en = None,val = None, lane=None):
    """read or write dac value

    Args:
        en (int, optional): enable DAC overwrite (take user value)
        val (int, optional): overwrite dac value
        lane (int, optional): target lane

    Returns:
        tuple: (dac overwrite enable, dac overwrite value)
    """    
    # return value is (en, val)
    if lane == None: lane = gLane
    if val != None:
        chip.PAM100[lane].OW_DAC_sel_q = val # program dac #reg0x0021[11:8]
        chip.PAM100[lane].OWEN_DAC_sel_q = en # enable ow bit #reg0x0021[12]
    else:
        return (chip.PAM100[lane].OWEN_DAC_sel_q , chip.PAM100[lane].read_DAC_sel_q) #reg0x0021[12],reg0x0028[8:5]
        
def bp1( en = None, st = None, lane=None):
    """breakpoint1 command for hostside pam4

    Args:
        en (int, optional): enable bit
        st (int, optional): set breakpoint state
        lane (int, optional): target lane

    Returns:
       tuple: (breakpoint en, breakpoint state, breakpoint1 reached)
    """    
    if lane == None: lane = gLane
    if en == None and st == None:
        return chip.PAM100[lane].breakpoint_1_EN, chip.PAM100[lane].breakpoint_1_state, chip.PAM100[lane].breakpoint_1_reached #reg0x0011[15],reg0x0011[12:8],reg0x0028[15]
    else:
        if st != None: chip.PAM100[lane].breakpoint_1_state = st #reg0x0011[12:8]
        if en != None: chip.PAM100[lane].breakpoint_1_EN = en #reg0x0011[15]

def bp2( en = None, st = None, lane=None):
    """breakpoint2 command for hostside pam4

    Args:
        en (int, optional): enable bit
        st (int, optional): set breakpoint state
        lane (int, optional): target lane

    Returns:
       tuple: (breakpoint en, breakpoint state, breakpoint2 reached)
    """    
    if lane == None: lane = gLane
    if en == None and st == None:
        return chip.PAM100[lane].breakpoint_2_EN, chip.PAM100[lane].breakpoint_2_state, chip.PAM100[lane].breakpoint_2_reached #reg0x0011[14],reg0x0011[4:0],reg0x0028[14]
    else:
        if st != None: chip.PAM100[lane].breakpoint_2_state = st #reg0x0011[4:0]
        if en != None: chip.PAM100[lane].breakpoint_2_EN = en  #reg0x0011[14]

def state(lane=0):
    """reads state machine register for host

    Args:
        lane (int, optional): target lane

    Returns:
        int: current statemachine state
    """    
    return chip.PAM100[lane].read_state_number_q #reg0x000d[12:8]

def sm_cont(lane=None):
    """issue statemachine continue command

    Args:
        lane (int, optional): target lane
    """    
    if lane == None: lane = gLane
    chip.PAM100[lane].statemachine_continue = 0 #reg0x0011[13]
    time.sleep(0.001)
    chip.PAM100[lane].statemachine_continue = 1 #reg0x0011[13]  
    
def fw_halt():
    """issue firmware halt command

    Returns:
        bool: checks if firmware is now paused
    """    
    chip.TOPREG[0].reserved_reg2 = 0xd002 #reg0x9815[15:0]
    time.sleep(1)
    chip.TOPREG[0].reserved_reg2 = 0xd000 #reg0x9815[15:0]
    bp_clear()
    chip.ANA_TOP_REG[0].delay_clkb_en =1
    chip.ANA_TOP_REG[0].lms_clkb_en   =1
    chip.RX_DIG_REG[0].reg_cdfl_clk_en=1
    chip.ANA_TOP_REG[1].delay_clkb_en =1
    chip.ANA_TOP_REG[1].lms_clkb_en   =1
    chip.RX_DIG_REG[1].reg_cdfl_clk_en=1
    
    for ln in range(4):chip.PLL[ln].pu_clkcomp = 1 # needed for pam4 clk comparator mode
    return not(is_fw_running())
    
def bp_clear():
    """issue command to clear all break points
    """    
    for lane in range(4):
        sm_cont(lane=lane)
        bp1(en=0,lane=lane)
        bp2(en=0,lane=lane)
        bp1_nrz(en=0, lane=lane)
        bp2_nrz(en=0, lane=lane)
        sm_cont(lane=lane)
        sm_cont_nrz(lane=lane)
    wregBits(0x800f,[15],0)  # clear EM mode if fw sets
    wregBits(0x820f,[15],0)  # clear EM mode if fw sets
    wregBits(0x840f,[15],0)  # clear EM mode if fw sets
    wregBits(0x860f,[15],0)  # clear EM mode if fw sets   
    
def fw_continue():
    """Issues fw continue command; enables bp1 for respective mode before starting firmware

    Returns:
        bool: checks if firmware is running
    """    
    for lane in range(4):
        if chip.PAM100[lane].reg_pam4_en == 1: # pam4 mode
            bp1(en=1,lane=lane)
        else:
            bp1_nrz(en=1,lane=lane)
    
    chip.TOPREG[0].reserved_reg2 = 0xd001 #reg0x9815[15:0]
    chip.TOPREG[0].reserved_reg2 = 0xd003 #reg0x9815[15:0]
    return is_fw_running()

    
def fw_unload():
    """Issue fw unload command
    """    
    chip.TOPREG[0].reserved_reg1 = 0xfff0 #reg9814[15:0]
    cpu_reset()
    time.sleep(0.1)
    chip.TOPREG[0].reserved_reg1 = 0x0 #reg9814[15:0]
    print("....FW Unloaded")
    
def fw_load(fw_file_name='Dove100.fw.2ab03a.08282020.hostNRZ.bin', magic_word = 0x5a5a):
    """load target firmware to device

    Args:
        fw_file_name (str, optional): target firmware file
        magic_word (hexadecimal, optional): magic word check do not touch
    """    
    print_en=1

    ##### FW Download Register addresses
    FW0 = 0x9F00
    FW1 = 0x980B
    FW2 = 0x9814
    
    ##### FW Download starts here
    fw_path = ("%s"%fw_file_name)
    fw_file_ptr = open(fw_path, 'rb')
    fw_data = fw_file_ptr.read()
    start = 4096
    file_hash_code = struct.unpack_from('>I', fw_data[start   :start+4 ])[0]
    file_crc_code  = struct.unpack_from('>H', fw_data[start+4 :start+6 ])[0]
    file_date_code = struct.unpack_from('>H', fw_data[start+6 :start+8 ])[0]
    entryPoint     = struct.unpack_from('>I', fw_data[start+8 :start+12])[0]
    length         = struct.unpack_from('>I', fw_data[start+12:start+16])[0]
    ramAddr        = struct.unpack_from('>I', fw_data[start+16:start+20])[0]
    data           = fw_data[start+20:]

    d=datetime.date(1970, 1, 1) + datetime.timedelta(file_date_code)

    if print_en: print("fw_load Hash Code : 0x%06x" % file_hash_code)
    if print_en: print("fw_load Date Code : 0x%02x (%04d-%02d-%02d)" % (file_date_code, d.year, d.month, d.day))
    if print_en: print("fw_load  CRC Code : 0x%04x" % file_crc_code)
    if print_en: print("fw_load    Length : %d" % length)
    if print_en: print("fw_load     Entry : 0x%08x" % entryPoint)
    if print_en: print("fw_load       RAM : 0x%08x" % ramAddr)

    dataPtr = 0
    sections = (length+23)/24

    ##### FW Unload
    wreg(FW2, 0xFFF0)
    wreg(FW1, 0x0AAA)
    wreg(FW1, 0x0000)    
    start_time=time.time()
    checkTime = 0
    status = rreg(FW2)
    while status != 0:
        status = rreg(FW2)
        checkTime += 1
        if checkTime > 100000:
            print('\n...FW LOAD ERROR: : Wait for FW2=0 Timed Out! FW2 = 0x%X'% status, end=' ') #Wait for FW2=0: 0.000432 sec
            break
    stop_time=time.time()    
    wreg(FW2, 0x0000)
    ##### FW Unload Done
    
    download_start_time=time.time()

    ##### Main FW Download loop
    i = 0
    while i < sections:
        checkSum = 0x800c
        wreg(FW0+12, ramAddr>>16)
        wreg(FW0+13, (ramAddr & 0xFFFF))
        checkSum += ( ramAddr >> 16 ) + ( ramAddr & 0xFFFF )
        for j in range( 12 ):                                               
            if (dataPtr >= length):
                mdioData = 0x0000
            else: 
                mdioData = struct.unpack_from('>H', data[dataPtr:dataPtr+2])[0]
            wreg(FW0+j, mdioData)
            checkSum += mdioData
            dataPtr += 2
            ramAddr += 2
 
        wreg(FW0 + 14, (~checkSum+1) & 0xFFFF)
        wreg(FW0 + 15, 0x800C)
        print ('DEBUG fw_load: section %d, Checksum %X' % (i, checkSum))
 
        
        checkTime = 0
        status = rreg(FW0 + 15) 
        while status == 0x800c:
            status = rreg(FW0 + 15)
            checkTime += 1
            if checkTime > 1000:
                print('\n...FW LOAD ERROR: Write to Ram Timed Out! FW0 = %x'% status, end=' ')
                break
                
        if checkTime>0:
            if print_en: print(('\nfw_load: section %d, CheckTime= %d' % (i, checkTime)), end=' ')

        if status != 0:
            print(("\n...FW LOAD ERROR: Invalid Write to RAM, section %d, Status %d"%(i,status)), end=' ')         
        i += 1
        print(("\b\b\b\b\b%3.0f%%"%(100.0 *i/sections)), end=' ') # Display % download progressed
    ##### End of Main FW Download loop
    
    ##### Last steps of FW Download
    wreg(FW0 + 12, entryPoint>>16)
    wreg(FW0 + 13, ( entryPoint & 0xFFFF ))
    checkSum = ( entryPoint >> 16 ) + ( entryPoint & 0xFFFF ) + 0x4000
    wreg(FW0 + 14, ( ~checkSum+1 ) & 0xFFFF)
    wreg(FW0 + 15, 0x4000)    
    time.sleep(.1)
    
    download_time = time.time()-download_start_time     
    fw_file_ptr.close()
    
    return download_time, file_crc_code

    
def is_fw_running():
    """check if firmware is running

    Returns:
        bool: if running true; else false
    """    
    for x in range(3):
        wreg(0x9815,0xf001)
        if (rreg(0x9815) & 0x0f00 != 0x0f00):
            pass
        else:
            return True
    return False
         
       

#NRZ     = 0xC
#PAM4    = 0xD
#
#def config_fw(mode, speed=0, lane=0):
#    chip.MdioWr(REG_CMD_DETAL, speed)
#    cmd = 0x8000 + (mode<<4) + lane
#    fw_cmd(cmd)
    
    
def fw_ready(lane=0,timeout=10,print_en=True):
    """checks if fw adaptation is done by polling until done or timeout reached

    Args:
        lane (int, optional): target lane
        timeout (int, optional): max wait time
        print_en (bool, optional): print enable by True or False

    Returns:
        int: target lane ready status
    """    
    if lane == 0:
        field = [0,0]
    elif lane == 1:
        field = [1,1]
    elif lane == 2:
        field = [2,2]
    elif lane == 3:
        field = [3,3]
    data = rregBits(0x9811,field)
    timeelapsed = time.time()
    while (data != 1) and (time.time()-timeelapsed <= timeout):
        data = rregBits(0x9811,field)
        if print_en:print(data, end=' ')
        time.sleep(0.5)
        
    if print_en: print('')
    return data
        
    
def fw_info(cls, idx, lane=0, print_en=1, info=False):
    """fw info function; used by other functions not for user

    Args:
        idx (int): index
        lane (int, optional): target lane
        print_en (int, optional): print enable 1 or 0
        info (bool, optional): tbd
    Returns:
        int: fw debug register read
    """    
    '''
    DEBUG_TOP   = 0
    INFO_TOP    = 1
    DEBUG_PAM4  = 2
    INFO_PAM4   = 3
    '''

    if type(idx) is list:
        info_list = list()
        for i in idx:
            cmd = 0xb030 + (cls<<8) + lane
            chip.MdioWr(REG_CMD_DETAL, i)
            fw_cmd(cmd)
            info = chip.MdioRd(REG_CMD_DETAL)
            info_list.append(info)
        if print_en:
            print([hex(info) for info in info_list])
        else:
            return info_list
    else:
        cmd = 0xb030 + (cls<<8) + lane
        chip.MdioWr(REG_CMD_DETAL, idx)
        fw_cmd(cmd)
        
        # all exit codes, read from notepad
        if info:
            info_list = list()
            for i in range(16):
                info = chip.MdioRd(REG_DATA+i)
                info_list.append(info)
            if print_en:
                print([hex(info) for info in info_list])
            else:
                return info_list

        info = chip.MdioRd(REG_CMD_DETAL)
        if print_en:
            print(hex(info))
        else:
            return info
        return
        
def fw_rst_cnt(lane=0):
    """shows number of rsts by fw

    Args:
        lane (int, optional): target lane

    Returns:
        int: number of times lane rsts by fw
    """    
    return fw_info(1, 4, lane=lane, info=False, print_en=0)

def fw_gtv(lane=0, print_en=True):
    """firmware version of get tap value;

    Args:
        lane (int, optional): target lane
        print_en (bool, optional): display print outs enable

    Returns:
        list: [get tap values...]
    """    
    v = fw_info(3, 0, lane=lane, print_en=0, info=True)
    header = ['f-3', 'f-2', 'f-1', ' f2', ' f3', ' f4',' f5', ' f6', ' f7', ' f8', ' f9', 'f10','f11', 'f12', 'f13', 'f14', 'f15', 'f16']
    if print_en:
        for x in range(len(v)):
            print('  %s' % header[x], end=' ')
        print('')
    isi_sum = 0
 
    if print_en:
        i=0  
        for vv in v:
            if vv > (2**15)-1:
                vv -= 2**16
            print('%5d' % vv, end=' ')
            if (i>5):
                isi_sum += vv**2
            i += 1
        print(isi_sum)
        print('')
    else:
        return [signed(vv) for vv in v]
    
def fw_ffe(lane=0):
    """fw version of ffe printed out
    
    Args:
        lane (int, optional): target lane
    """    
    v = fw_info(3, 2, lane=lane, print_en=0, info=True)[:8]
    for vv in v:
        # print hex(vv)
        sign = ''
        if vv & 0x8000:
            vv = -(~vv)
            sign = '-'
        if vv > (2**15)-1:
            vv -= 2**16
        print('%s%d' % (sign, abs(vv)), end=' ')
    print('')
    
def fw_dfe(lane=0, print_en=True):
    """fw version of DFE read

    Args:
        lane (int, optional): target lane
        print_en (bool, optional): bool for print enable or disable

    Returns:
        tuple: (dfe f0, dfe f1)
    """    
    ths = fw_info(3, 1, lane=lane, print_en=0, info=True)
    i=0
    for v in ths:
        if v > (2**15)-1:
            v -= 2**16
            ths[i] = v
        i += 1
    f0 = (-3.0/16.0)*((ths[0]-ths[2])+(ths[3]-ths[5])+(ths[6]-ths[8])+(ths[9]-ths[11]))/2048
    f1 = (-3.0/20.0)*((ths[0]+ths[1]+ths[2]-ths[9]-ths[10]-ths[11])+(1/3)*(ths[3]+ths[4]+ths[5]-ths[6]-ths[7]-ths[8]))/2048
    if print_en:print("f0:%.3f; f1:%.3f; f0+f1:%.3f; f1/f0:%.3f, f13:%.3f" %(f0, f1, abs(f0)+abs(f1), f1/f0 , f1/(f0+f1)*21))  #f13best = int(h1/(h0+1)/3.0*63)
    return f0,f1#, f1/f0*100, f1/(f0+f1)*21
def exit_code(lane=0):
    """Firmware Debug function to get info on debugging index`

    Args:
        lane (int, optional): target lane
    """    
    fw_info(1, 100, lane=lane, info=1, print_en=1)
    
    

      
def fw_cmd(cmd):
    """function to issue firmware commands

    Args:
        cmd (int): target command

    Returns:
        int: error code
    """    
    chip.MdioWr(REG_CMD, cmd)
    while True:
        r = chip.MdioRd(REG_CMD)
        if r&0xF000 == 0:
            break
    if r&0x0F00 != (cmd>>4)&0x0F00:
        print(('Error code: %04X' % r))
    return r

def fw_reg(addr, data=None, section=0):
    """read / write to target firmware register

    Args:
        addr (int): target fw address
        data (int, optional): overwrite value 
        section (int, optional): section

    Returns:
        int: read fw register
    0       mcu_clk_ratio
    1       crystal_clk_ratio
    2       FEC_flag
    3       FEC_FIFO_max
    4       FEC_FIFO_min
    5       gb_wait_phy_timeout
    6       gb_wait_rx_timeout
    7       gb_wait_tx_timeout
    8       gb_state_wait
    9       fec_reset_count
    10      agcgain_running
    11      pll_cal_done    
    12      gpio_ctrl
    13      temperature_read
    14      temperature_state
    15      config_mode
    16      speed_mode
    17      fw_bp
    18      tracking_hold
    19      pam4_agc_init
    20      dcgain_search_OF_target
    21      agcstep_init
    22      agcgain_min
    23      agcgain_max
    24      DAC_target0
    25      DAC_target
    26      pam4_eq1_ratio_table
    27      pam4_eq1_ratio_table
    28      pam4_eq1_ratio_table
    29      pam4_eq1_ratio_table
    30      pam4_eq1_ratio_table
    31      pam4_eq1_ratio_table
    32      pam4_eq1_ratio_table
    33      pam4_eq1_ratio_table
    34      pam4_eq1_ratio_table
    35      skef_delay
    36      skef_margin_percent
    37      smart_check_margins
    38      smart_check_margins
    39      smart_check_margins
    40      eye_thre
    41      min_f0
    42      max_eye_ratio
    43      FFE_adapt_mu
    44      skef_isi_limit
    45      skef_f2_limit    
    46      ctle_wait
    47      ctle_f2_target
    48      force_skef
    49      wait_dac_time
    50      delta_fm1_target
    51      delta_optical_fm1_target
    52      delta_interval
    53      FFE_fine_step
    54      FFE_fine_step
    55      FFE_fine_step
    56      FFE_fine_step
    57      ffe_fine_flag
    58      edge_fm1_target_lower
    59      edge_fm1_target_upper
    60      ths_margin1
    61      ths_margin2
    62      manual_ctle_pam4 ## should already have
    63      f13_init
    64      ctle_init_idx 
    65      f13_init_alt1,f13_init_alt2
    66      ctle_init_alt_idx1,ctle_init_alt_idx2
    67      ctle_limit
    68      final_cntr_target
    69      edge_fm1_target_optical
    70      optical_fixed_ctle
    71      ca_ratio_atten_off
    72      ffe_adapt_iter_num
    73      gain_adapt_iter_num
    74      gain_adapt_mu
    75      gain_upper_ratio
    76      gain_lower_ratio
    77      ca_ratio_atten_inc
    78      temperature_thres
    79      low_temperature_crit
    80      finch_reset
    81      finch_sd_amp_diff
    82      finch_sd_cnt
    83      finch_sd_n
    84      finch_envelope_thr
    85      finch_eye_thd    
    86      finch_wait_time_kf
    87      finch_eye_thd2
    88      finch_blw_adapt_mu #base line loop mu value; when link up set to 1; after link up go up to 12
    89      nv_lower_limit#envelope target (2a,2c =  , 42 - 44)
    90      dfe_limit
    91      d1_mask, lvl_mask
    92      cdfl_sum_mask    
    93      cdfl_sum_mask2
    94      agcgain1_init_opt,agcgain2_init_opt
    95      agcgain1_init_elec,agcgain2_init_elec
    96      cm1_lower_limit
    97      cm1_upper_limit    
    98      finch_ctle_init
    99      finch_ctle_init
    100     agcgain_cdfle_target
    101     finch_ctle_init_50G
    102     finch_ctle_init_50G
    103     lms_clkb_en_pre
    104     d1_mask_50G lvl_mask_50G
    105     param_serach_flag
    106     dfe0_target
    107     gain_adjust
    108     cm1_lower_limit2    
    109     finch_agc_dac
    110     finch_mu
    111     finch_mu
    112     finch_eye_mu
    113     finch_eye_mu
    114     dac_envelope_target
    115     finch_eye_nrz_mu
    116     finch_eye_nrz_mu
    117     finch_gain_step,finch_temp_step1  # agcgain temperature thereshold(1af =, 1 is enable, af (175) is temp code after we change something) 
    118     ppm_crit1    
    119     finch_cm1_step,finch_temp_step2#    CM1 Temperature thereshold
    120     temp_dac_control,finch_temp_step3
    121     search_param
    122     search_metric
    123     search_start
    124     search_end
    125     search_step    
    126     search_target
    127     search_safe_mode
    128     
    129     
    130     
    131     
    132     dfe_f0_default    
    133     dfe_f0_half_default
    134     ca_ratio_atten_adj
    135     hi_temp_atten_adj
    136     gain_step_envelope
    137     ppm_diff2#         PPM KP threshold
    138     ppm_diff#       PPM KF threshold
    139     finch_freq_mup
    140     sd_fail_count
    141     squelch_delay
    142     vref_mu_eye_thd
    143     
    144     nrz_options
    145     DAC_lower_limit
    146     agcgain_min_nrz,agcgain_max_nrz
    147     nrz_agc_init    
    148     nrz_atten_agc
    149     cntr_tgt_pre
    150     cntr_tgt_linkup
    151     NRZ_dac_target
    152     nrz_gain_adapt_mu
    153     nrz_max_nonlinear
    154     
    155     
    156     
    157     manual_ctle_nrz
    158     ratio_eq
    159     ratio_eq
    160     ratio_eq
    161     ratio_eq
    162     nrz_gain_adapt_start
    163     host_lane_reset
    164     finch_nrz_eye_thd
    165     finch_nrz_eye_thd2
    166     finch_cm1_sel_crit1 # if eye <3%, force cm1 to -90 (dove100 only)
    167     
    168     
    169     low_temperature_crit_for_cm1
    170     cm1_lower_limit_low_temp    
    171     cm1_upper_limit_low_temp
    """    
    if data is None:
        cmd = 0xe010 + section
        chip.MdioWr(REG_CMD_DETAL, addr)
        fw_cmd(cmd)
        return chip.MdioRd(REG_FW_REG_VALUE)
    else:
        cmd = 0xe020 + section
        chip.MdioWr(REG_CMD_DETAL, addr)
        chip.MdioWr(REG_FW_REG_VALUE, data)
        fw_cmd(cmd)


def MdioRd(addr):
    """most basice register read by mdio

    Args:
        addr (int): target register address

    Returns:
        int: read value from target register address
    """    
    return chip.MdioRd(addr)
    
def MdioWr(addr, value):
    """most basic register write by mdio

    Args:
        addr (int): target register address
        value (int): overwrite value for target address
    """    
    chip.MdioWr(addr, value)

def Dove_debug(lane, mode, index):
    """Firwmare debug tool command 1( used for other call functions )

    Args:
        lane (int): target lane
        mode (int): read mode
        index (int): index mode

    Returns:
        int: debug read
    """   
    MdioWr(REG_CMD_DETAL, index)
    cmd = 0xB000 + ((mode&0xf)<<4) + lane
    result = fw_cmd(cmd)
    if (result!=0x0b00):
        raise IOError("Debug command failed with code %04x" % result)
    return MdioRd(REG_CMD_DETAL)

def Dove_debugs(lane, mode, index):
    """Firwmare debug tool command 2( used for other call functions )

    Args:
        lane (int): target lane
        mode (int): read mode
        index (int): index mode

    Returns:
        int: debug read
    """     
    return [Dove_debug(lane, mode, i) for i in index]

def Dove_debug32(lane, mode, index):
    """Firwmare debug tool command 3( used for other call functions )

    Args:
        lane (int): target lane
        mode (int): read mode
        index (int): index mode

    Returns:
        int: debug read
    """    
    h = Dove_debug(lane, mode, index)
    l = Dove_debug(lane, mode, index+1)
    return (h<<16)+l

def Dove_debug_signed(lane, mode, index):
    """Firmware debug tool command 4( used for other call functions )

    Args:
        lane (int): target lane
        mode (int): read mode
        index (int): index mode

    Returns:
        int: debug read
    """  
    value = Dove_debug(lane, mode, index)
    return value if value<0x8000 else value-0x10000

def Dove_debug32_signed(lane, mode, index):
    """Firwmare debug tool command 5( used for other call functions )

    Args:
        lane (int): target lane
        mode (int): read mode
        index (int): index mode

    Returns:
        int: debug read
    """    
    value = Dove_debug32(lane, mode, index)
    return value if value<0x80000000 else value-0x100000000



def dump_lr_info(lane = 0):
    """Firmware dump lane reset information for debug

    Args:
        lane (int, optional): target lane
    """    
    previous_dac = Dove_debug(lane, 2, 50)
    previous_cm1 = Dove_debug_signed(lane, 2, 51)
    f0 = Dove_debug(lane, 2, 52)
    f1 = Dove_debug(lane, 2, 53)
    freq = twos_to_int(Dove_debug_signed(lane, 2, 54),11)
    ber1 = Dove_debugs(lane, 2, list(range(100, 102)))
    ber2 = Dove_debugs(lane, 2, list(range(102, 104)))
    cm1_read = [Dove_debug_signed(lane, 2, 634+i) for i in range(100)]
    
    print("previous dac : ", previous_dac)
    print("previous cm1 : ", previous_cm1)
    print("f0/f1 : ", f0, f1)
    print("freq : ", freq)
    print("ber1 : ", ((ber1[1]*65536+ber1[0])/(1*53.125*(10**9)*2)))
    print("ber2 : ", ((ber2[1]*65536+ber2[0])/(1*53.125*(10**9)*2)))
    print("cm1")
    for i in range(10):
        for j in range (10):
            print(cm1_read[i*10+j], end=' ')
        print("")
        

def kp(val=None,lane=0):
    """control phase gain (Kp) of the line side timing loop 

    Args:
        val (int, optional): kp value
        lane (int, optional): target lane

    Returns:
        int: kp read value
    """     
    if val != None:
        chip.PAM100[lane].OWEN_Kp_q =1 # enable kp OW            #reg0x0020[9]
        chip.PAM100[lane].OW_Kp_q = val # write kp value         #reg0x0020[8:6]
    return chip.PAM100[lane].read_Kp_q
    
def kf(val=None,lane=0):
    """control freq gain (Kf) of the line side timing loop

    Args:
        val (int, optional): kf value
        lane (int, optional): target lane

    Returns:
        int: kf read value
    """    
    if val != None:
        chip.PAM100[lane].OWEN_Kf_q =1 # enable kp OW            #reg0x0020[12]
        chip.PAM100[lane].OW_Kf_q = val # write kp value         #reg0x0020[11:10]
    return chip.PAM100[lane].read_Kf_q
    
def kp_nrz(val=None,lane=0):
    """control kp for nrz

    Args:
        val (int, optional): kp value
        lane (int, optional): target lane

    Returns:
        int: kp nrz read value
    """   
    if val != None:
        #chip.NRZ50[lane].OWEN_Kp =1 # enable kp OW
        chip.NRZ50[lane].toSM_Kp_S6 = val # write kp value       #reg0x0082[15:13]
    return chip.NRZ50[lane].toSM_Kp_S6                           #reg0x0082[15:13]

def kf_nrz(val=None,lane=0):
    """control kf for nrz

    Args:
        val (int, optional): kf value
        lane (int, optional): target lane

    Returns:
        int: kf nrz read value
    """    
    if val != None:
        #chip.NRZ50[lane].OWEN_Kf =1 # enable kp OW
        chip.NRZ50[lane].toSM_Kf_S6 = val # write kp value       #reg0x0081[13:12]
    return chip.NRZ50[lane].toSM_Kf_S6                           #reg0x0081[13:12]
    
def fw_eye(lane=0, print_en=True):
    """firmware based eye read

    Args:
        lane (int, optional):target lane
        print_en (bool, optional): print debug info or not

    Returns:
        list: [eye0,eye1,eye2,..debug]
    """    
    is_ready = fw_ready(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        if print_en: print("Lane is not ready")
        return [-1,-1,-1]
    v = fw_info(3, 3, lane=lane, print_en=0, info=True)
    header = ['  0', '  1', '  2', '  3', '  4', '  5','  6', '  7', '  8', '  9', ' 10',' 11']
    if print_en:
        for x in range(3):
            print('  %s' % header[x], end=' ')
        print('')
 
    if print_en:
        i=0  
        for vv in v:
            if vv > (2**15)-1:
                vv -= 2**16
            print('%5d' % vv, end=' ')
            i += 1
            if i>=3:
                break
        print('')
    else:
        return [signed(vv) for vv in v]
        
def serdes_params_uni(mode ='Host',lane=0,skip_header=False,dr4_mode=False):  # DR200 Version - do not remove
    """base serdes parameter print out tool to be called by other functions; see serdes_params() and serdes_params_all(...)

    Args:
        mode (str, optional): target side; host only Defaults to 'Host'.
        lane (int, optional): target lane
        skip_header (bool, optional): print options:
                                                    True: print header along with lane
                                                    False:print lane info only
        dr4_mode (bool, optional): Used for special lane mapping
    """    
    slice = gPhy
    if type(lane) == list:
        lanes = lane
    else:
        lanes = [lane]
    fw_check = 0
    for x in range(3):
        if is_fw_running(): fw_check +=1
    if fw_check !=0: fw_running = True
    else: fw_running = False

    for lane in lanes:
        if dr4_mode:
            if mode.upper() == 'HOST': multiplier = 4
            else: multiplier = 2
            plane = lane+ ((1 - slice)*multiplier)#+modifier # s0l0=2,s0l1=3,s1l0=0,s1l1=1
        else:
            plane = lane
        print_dict = {}
        

        if chip.PAM100[lane].reg_pam4_en == 1: # pam4 mode   #reg0x0041[15]
            modes= 'P'
            link_check = 0
            if fw_running:
                for x in range(3):
                    if bool(fw_ready(lane=lane,timeout=0,print_en=False)): link_check +=1
                    
                if link_check !=0:lane_status = 1 # lane up
                else                                  : lane_status = 0 # lane down
                
            else:
                if (sum(ready(lane=lane))==2)         : lane_status = 1 # lane up
                else                                  : lane_status = 0 # lane down

            if lane_status == 1:
                if chip.TX_DIG_TOP[lane].prbsen == 1  :      #reg0x00a0[11]
                    try:
                        berbox = ber(lane=lane,t=0.1)
                        berbox = '%.1e'%berbox
                    except: berbox=-1
                else                                  :
                    berbox = 'mission'
            else:
                berbox = 'N/a'
            if fw_running:
                if bool(lane_status):
                    eye_val = fw_eye(lane=lane,print_en=False)
                    dfe_val = fw_dfe(lane=lane,print_en=False)
                else:
                    eye_val = (-1,-1,-1)    
                    dfe_val = (0,0)
                eye1 = int(eye_val[0])
                eye2 = int(eye_val[1])
                eye3 = int(eye_val[2])
                rst_cnt = fw_rst_cnt(lane=lane)
                
            else: # non-fw versons
                if bool(lane_status):
                    eye_val = eye(lane=lane)
                    dfe_val = dfe(lane=lane)[0:2]
                else:
                    eye_val = (-1,-1,-1)
                    dfe_val = (0,0)
                eye1 = int(eye_val[0])
                eye2 = int(eye_val[1])
                eye3 = int(eye_val[2])
                rst_cnt = -1
                
            dac_val = dac(lane=lane)[1]
            dfe_val = (round(dfe_val[0],2),round(dfe_val[1],2))
            
            agcgain_val =agcgain(lane=lane)
            atn_val = atten(lane=lane)[0],atten(lane=lane)[2]
            ctle_val =ctle(lane=lane)
            ffe_cm1_val = (edge(lane=lane,print_en=False),delta(lane=lane))
            if 1 in ffe_pu(lane=lane):
                ffe_hold = ffe(lane=lane,print_en=False)[0:-3]
                ffe_val = "%s,%s,%s,%s,%s"%(ffe_hold[0],ffe_hold[1],ffe_hold[2],ffe_hold[3],ffe_hold[4])
            else                     :ffe_val = 'disabled'
            ppm_val = twos_to_int(chip.PAM100[lane].read_freq_acc,11)     #reg0x0073[10:0]
            kf_val = kf(lane=lane)
            kp_val = kp(lane=lane)
        else: # nrz mode
            modes = 'N'
            link_check = 0
            for x in range(3):
                if bool(ready_nrz(lane=lane)[-1] == 1):link_check +=1  # link down
            if link_check == 0:
                lane_status = 0
                berbox = 'N/A'
            else: 
                lane_status = 1
                if chip.TX_DIG_TOP[lane].prbsen == 1:          #reg0x00a0[11]
                    berbox = ber_nrz(lane=lane,t=0.1)
                    berbox = '%.1e'%berbox
                else                                : berbox = 'mission'
                
            if fw_running:rst_cnt = fw_rst_cnt(lane=lane)
            else: rst_cnt = -1
            dac_val = dac_nrz(lane=lane)
            eye1 = int(eye_nrz(lane=lane)[1])
            eye2 = eye3 = 'n/a'
            agcgain_val = agcgain(lane=lane)
            atn_val = atten(lane=lane)[0],atten(lane=lane)[2]
            ctle_val = ctle(lane=lane)
            ffe_cm1_val = 'n/a'
            dfe_val = dfe_nrz(lane=lane)
            if 1 in ffe_pu(lane=lane):
                ffe_hold = ffe(lane=lane,print_en=False)[:-3]# skip s0s1s2
                ffe_val = "%s,%s,%s,%s,%s"%(ffe_hold[0],ffe_hold[1],ffe_hold[2],ffe_hold[3],ffe_hold[4])
            else:
                ffe_val = 'disabled'
            ppm_val = twos_to_int(chip.NRZ50[lane].Read_freq_accu,11)  #chip.PAM100[1].read_freq_acc   #reg0x0073[10:0]
            kf_val = kf_nrz(lane=lane)
            kp_val = kp_nrz(lane=lane)
            
        
        
        if bool(lane_status): lane_status = 'Up'
        else:                 lane_status = 'Down'
        
        
        print_dict[0]=['M',modes               ]
        print_dict[1]=['s',slice              ]
        print_dict[2]=['ln',plane               ]
        print_dict[3]=['Ready',lane_status               ]
        print_dict[4]=['RST',rst_cnt               ]
        print_dict[5]=['DAC', dac_val               ]
        print_dict[6]=['eye1',eye1               ]
        print_dict[7]=['eye2',eye2               ]
        print_dict[8]=['eye3',eye3               ]
        print_dict[9]=[' agcgain12',   agcgain_val            ]
        print_dict[10]=[' ATN',          '%s,%s'%(atn_val[0],atn_val[1])    ]
        print_dict[11]=['   CTLE   ',       ctle_val      ]
        print_dict[12]=[' EDG,Del',   ffe_cm1_val]
        print_dict[13]=['       DFE      ',dfe_val   ]
        print_dict[14]=['   FFE k1,2,3,4,5    ',ffe_val      ]
        print_dict[15]=[' PPM ',  ppm_val   ]
        print_dict[16]=['kf',kf_val     ]
        print_dict[17]=['kp',  kp_val   ]
        print_dict[18]=['  ber  ',berbox]
        
    
        if (lane == lanes[0] and not(skip_header)):amn_print(print_dict,'both',buffer=0)
        else: amn_print(print_dict,False,buffer=0)        
def serdes_params(lane=0):  # DR200 Version - do not remove
    """printout serdes parameters for target lane

    Args:
        lane (int, optional): target lane
    """    
    serdes_params_uni(mode='Host',lane=lane)
    
def serdes_params_all():  # DR200 Version - do not remove
    """Printout serdes parameters for all 4 lanes
    """    
    serdes_params_uni(mode='Host',lane=[0,1,2,3],skip_header=False)
    
def power_state(lane = None, top = None, tx = None, rx = None): # DR200 Version - do not remove
    """Function to control power state of top block; per lane tx and per lane rx blocks

    Args:
        lane (int, optional): target lane
        top (int, optional): topPLL on(1); topPll off(0)
        tx (int, optional): tx on(1); tx off(0)
        rx (int, optional): rx on(1); rx off(0)

    Returns:
        list: [Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0],PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1]]
    """    
    #chip.connect(phy_addr=phy_addr)
    Top_PLL_bg = chip.TOPPLL.pu_bg
    PLL_tx = [chip.PLL[0].pu_pll_tx,chip.PLL[1].pu_pll_tx]
    PLL_L_tx = [chip.PLL[2].pu_pll_tx,chip.PLL[3].pu_pll_tx]
    PLL_rx = [chip.PLL[0].pu_pll_rx,chip.PLL[1].pu_pll_rx]        
    PLL_L_rx = [chip.PLL[2].pu_pll_rx,chip.PLL[3].pu_pll_rx]
    state = [Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0],PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1]]
    if(top==tx==rx==lane==None):
        print("Power Status")
        #print "Phy Address = ",0
        print("TOP_PLL = ",state[0])
        print("Tx = ",state[1:5])
        print("Rx = ",state[5:9])
        print(state)
        return state#[Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0],PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1]]
    else:        
        if top != None:
            chip.TOPPLL.pu_bg = top
            chip.TOPPLL.pu_pll = top
            chip.TOPPLL.pu_rvdd = top
            chip.TOPPLL.en_rvddvco = top
        if tx != None:
            if lane != None:
                chip.PLL[lane].pu_pll_tx = tx
                chip.PLL[lane].pu_vdrv_ma = tx
                chip.PLL[lane].pu_vdrv = tx
                time.sleep(0.5)
                tx_prbs_en(en=0,lane=lane)
                time.sleep(0.5)
                tx_prbs_en(en=1,lane=lane)

            else: # lane is not designated
                print('Please enter a lane parameter; exiting function')
                return -1
        if rx != None:
            if lane != None:
                chip.PLL[lane].pu_pll_rx = rx                 
                chip.PLL[lane].pu_agc = rx 
                chip.PLL[lane].pu_agc_ma = rx#
                chip.PLL[lane].pu_adc = rx 
                chip.PLL[lane].pu_adc_ma = rx 
                chip.PLL[lane].pu_intp = rx 
                chip.PLL[lane].pu_intp_ma = rx
            else:
                print('Please enter a lane parameter exiting function')
                return -1
                
def fw_chan_est_nrz(lane=0):
    """Channel insertion loss estimator in NRZ mode for the host side ( 1.0 - 2.2 )

    1.1  - < 3.0dB IL loss
    
    1.7  - 10dB IL loss 
    
    2.2  - 15dB IL loss
    
    >2.5 - 20dB ++ IL loss 
    
    Args:
        lane (int, optional): target lane. Defaults to 0.

    Returns:
        float: fw chan est nrz value
    """    
    data = fw_reg(158+lane)
    return data/256.0
    
def fw_chan_est(lane=0):
    """Channel insertion loss estimator in pam4 mode for the host side ( 1.0 - 2.2 )

    1.1  - < 3.0dB IL loss
    
    1.7  - 10dB IL loss 
    
    2.2  - 15dB IL loss
    
    >2.5 - 20dB ++ IL loss 
    
    Args:
        lane (int, optional): target lane. Defaults to 0.

    Returns:
        float: fw chan est pam4 value
    """  
    return fw_info(2,7,lane, print_en=0)/256.0
    
    
def fw_manual_ctle_nrz(val=None): 
    """User overwrite control to host ctle peaking - user can select 0 - 9 dB peaking or select "auto" mode
    
    0      : (20,15)  # 0dB peaking
    
    1      : (16,15)  # 1dB peaking
    
    2      : (15,15)  # 2dB peaking
    
    3      : (14,14)  # 3dB peaking
    
    4      : (13,13)  # 4dB peaking
    
    5      : (12,12)  # 5dB peaking
    
    6      : (11,11)  # 6dB peaking
    
    7      : (10,10)  # 7dB peaking
    
    8      : (9,9)    # 8dB peaking
    
    9      : (8,8)    # 9dB peaking
    
    "auto" : auto CTLE selection mode 
    
    Args:
        val (int, optional): dB setting of 0-9 or "auto for auto selection mode. Defaults to None.
    """    
    if 0 <= val <=9:
        fw_reg(157,val)
        for x in range(4):lane_reset_nrz(lane=x)
        print("Ctle Peaking set to %sdB"%fw_reg(157))
    elif val == None:
        read_value = fw_reg(157)
        if 0 <= read_value <=8:print('CTLE peaking currently %sdB'%read_value)
        else:print('CTLE peaking currently in auto selection mode')
    elif type(val) == str: 
        if val.lower() == "auto":
            fw_reg(157,0xff)
            for x in range(4):lane_reset_nrz(lane=x)
            print("CTLE peaking set to auto selection Mode")
        else:
            'invalid string'
    else:
        #fw_reg(157,0xff)
        #for x in range(4):lane_reset_nrz(lane=x)
        print('Invalid user ctle selection, programming skipped')
        fw_manual_ctle_nrz(None)
        
def fw_manual_ctle_pam4(val=None): # 0: (20,15), 1:(16,15), 2:(15,15), 3:(14,14), 4:(13,13), 5:(12,12), 6:(11,11)
    """User overwrite control to host ctle peaking - user can select 0 - 6 dB peaking or select "auto" mode

    0      : (20,15)  # 0 dB peaking
    
    1      : (16,15)  # 1 dB peaking
    
    2      : (15,15)  # 2 dB peaking
    
    3      : (14,14)  # 3 dB peaking
    
    4      : (13,13)  # 4 dB peaking
    
    5      : (12,12)  # 5 dB peaking
    
    6      : (11,11)  # 6 dB peaking
    
    "auto" : auto CTLE selection mode 
    
    Args:
        val (int, optional): dB setting of 0-6 or "auto" for auto selection mode. Defaults to None.
    """    
    if 0 <= val <=6:
        fw_reg(62,val)
        for x in range(4):lane_reset_simple(lane=x)
        print("Ctle Peaking set to %sdB"%fw_reg(62))
    elif val == None:
        read_value = fw_reg(62)
        if 0 <= read_value <=8:print('CTLE peaking currently %sdB'%read_value)
        else:print('CTLE peaking currently in auto selection mode')
    elif type(val) == str: 
        if val.lower() == "auto":
            fw_reg(62,0xff)
            for x in range(4):lane_reset_simple(lane=x)
            print("CTLE peaking set to auto selection Mode")
        else:
            'invalid string'
    else:
        #fw_reg(157,0xff)
        #for x in range(4):lane_reset_nrz(lane=x)
        print('Invalid user ctle selection, programming skipped')
        fw_manual_ctle_pam4(None)
        
def fw_ctrl(bit0=None,
              bit1=None,
              bit2=None,
              bit3=None,
              bit4=None,
              bit5=None,
              bit6=None,
              bit7=None,
              bit8=None,
              bit9=None,
              bit10=None,
              bit11=None,
              bit12=None,
              bit13=None,
              bit14=None,
              bit15=None,
              ):
    """Single function to control fw control register 0x980f with printouts

    Args:
        bit0 (int, optional): fw control bit for host side lane 0 1 for mode1(default) 0 for mode0
        bit1 (int, optional): fw control bit for host side lane 1 1 for mode1(default) 0 for mode0
        bit2 (int, optional): fw control bit for host side lane 2 1 for mode1(default) 0 for mode0
        bit3 (int, optional): fw control bit for host side lane 3 1 for mode1(default) 0 for mode0
        bit4 (int, optional): fw control bit for Squelch EGR 1 for squel 0 for no squel
        bit5 (int, optional): fw control bit for Squelch IGR 1 for squel 0 for no squel
        bit6 (int, optional): fw control bit for TBD
        bit7 (int, optional): fw control bit for TBD
        bit8 (int, optional): fw control bit for TBD
        bit9 (int, optional): fw control bit for TBD
        bit10 (int, optional):fw control bit for Temp ramp background adaptation enable(1); disable(0)
        bit11 (int, optional):fw control bit for Lineside data rate 50G(1); 100G(0)
        bit12 (int, optional):fw control bit for Skip optimization noOPT(1); OPT(0)
        bit13 (int, optional):fw control bit for Top Clock control FwClk(1); UsrClk(0)
        bit14 (int, optional):fw control bit for Host side NRZ(1) mode or PAM4(0) mode
        bit15 (int, optional):fw control bit for TBD
    """              
    full_status = rreg(0x9820)
    bit_status = []
    for x in range(16):
        bit_status.append((full_status&(1<<x))>>x)
    if bit0==bit1==bit2==bit3==bit4==bit5==bit6==bit7==bit8==bit9==bit10==bit11==bit12==bit13==bit14==bit15==None: #only read
        print_dict = {}#'true' if True else 'false'
        print_dict[15] =  ['0H.m=1/0' , bit_status[0],'m1' if bit_status[0] else 'm0'   ] # 1 = m1; 0 m0
        print_dict[14] =  ['1H.m=1/0' , bit_status[1],'m1' if bit_status[1] else 'm0'    ]
        print_dict[13] =  ['2H.m=1/0' , bit_status[2],'m1' if bit_status[2] else 'm0'    ]
        print_dict[12] =  ['3H.m=1/0' , bit_status[3],'m1' if bit_status[3] else 'm0'    ]
        print_dict[11] =  ['4SqelTX' , bit_status[4],'sqel' if bit_status[4] else 'nosqel' ] # 0 = no sqel; 1 =sqel
        print_dict[10] =  ['5SqelRX' , bit_status[5],'sqel' if bit_status[5] else 'nosqel' ] # 0 = no sqel; 1 =sqel
        print_dict[9] =   ['6KP_FEC' , bit_status[6],'FEC' if bit_status[6] else 'noFEC' ]
        print_dict[8] =   ['7KR_FEC' , bit_status[7],'FEC' if bit_status[7] else 'noFEC' ]
        print_dict[7] =   ['8BYPM' , bit_status[8], 'EN' if bit_status[8] else 'DIS']
        print_dict[6] =   ['9TBD' , bit_status[9],'TBD']
        print_dict[5] = ['10Temp', bit_status[10],'En' if bit_status[10] else 'Dis']     # 0 = dis; 1 = en
        print_dict[4] = ['11LineRate', bit_status[11],'50g' if bit_status[11] else '100g'] # 0 = 100g; 1 = 50g
        print_dict[3] = ['12SkipOpt', bit_status[12],'noOPT' if bit_status[12] else 'OPT']  # 0 = opt; 1 = no opt
        print_dict[2] = ['13TopClk', bit_status[13],'FwClk' if bit_status[13] else 'UsrClk']   # 0 = UsrClk ; 1 = FwClk
        print_dict[1] = ['14NRZ/P4', bit_status[14],'NRZ' if bit_status[14] else 'PAM4']# 0 = PAM4 ; 1 = NRZ
        print_dict[0] = ['15TBD', bit_status[15],'TBD']
        amn_print(print_dict,header=True,buffer=0)
        amn_print(print_dict,header=False,buffer=0)
    else:
        write_bit = 0
        if bit0 !=None:write_bit+= bit0<<0
        else:         write_bit+=bit_status[0]<<0
        if bit1 !=None:write_bit+= bit1<<1
        else:         write_bit+=bit_status[1]<<1
        if bit2 !=None:write_bit+= bit2<<2
        else:         write_bit+=bit_status[2]<<2
        if bit3 !=None:write_bit+= bit3<<3
        else:         write_bit+=bit_status[3]<<3
        if bit4 !=None:write_bit+= bit4<<4
        else:         write_bit+=bit_status[4]<<4
        if bit5 !=None:write_bit+= bit5<<5
        else:         write_bit+=bit_status[5]<<5
        if bit6 !=None:write_bit+= bit6<<6
        else:         write_bit+=bit_status[6]<<6
        if bit7 !=None:write_bit+= bit7<<7
        else:         write_bit+=bit_status[7]<<7
        if bit8 !=None:write_bit+= bit8<<8
        else:         write_bit+=bit_status[8]<<8
        if bit9 !=None:write_bit+= bit9<<9
        else:         write_bit+=bit_status[9]<<9
        if bit10 !=None:write_bit+= bit10<<10
        else:         write_bit+=bit_status[10]<<10
        if bit11 !=None:write_bit+= bit11<<11
        else:         write_bit+=bit_status[11]<<11
        if bit12 !=None:write_bit+= bit12<<12
        else:         write_bit+=bit_status[12]<<12
        if bit13 !=None:write_bit+= bit13<<13
        else:         write_bit+=bit_status[13]<<13
        if bit14 !=None:write_bit+= bit14<<14
        else:         write_bit+=bit_status[14]<<14
        if bit15 !=None:write_bit+= bit15<<15
        else:         write_bit+=bit_status[15]<<15
        
        wreg(0x9820,write_bit)    

def fw_ctrl1(bit0=None,
              bit1=None,
              bit2=None,
              bit3=None,
              bit4=None,
              bit5=None,
              bit6=None,
              bit7=None,
              bit8=None,
              bit9=None,
              bit10=None,
              bit11=None,
              bit12=None,
              bit13=None,
              bit14=None,
              bit15=None,
              ):
    """Single function to control fw control register 0x9821 with printouts

    Args:
        bit0 (int, optional): Ultra fast link up (only for foic1.4)
        bit1 (int, optional): Fast Link Time Mode En (en=1, dis=0)
        bit2 (int, optional): When Ingress in PRBS & Egress in Mission (Prevent pu_intp in ingress direction) , that is, when in fw_config_mode(8)
        bit3 (int, optional): When Egress in PRBS & Ingress in mission (Prevent pu_intp in egress direction) , that is, when in fw_config_mode(9)
        bit4 (int, optional): Lane 0 TX squelch enable/disable
        bit5 (int, optional): Lane 0 RX squelch enable/disable
        bit6 (int, optional): Lane 1 TX squelch enable/disable
        bit7 (int, optional): Lane 1 RX squelch enable/disable
        bit8 (int, optional): not used for seagull
        bit9 (int, optional): not used for seagull
        bit10 (int, optional):not used for seagull
        bit11 (int, optional):not used for seagull
        bit12 (int, optional):auto mode number after fw_download
        bit13 (int, optional):auto mode number after fw_download
        bit14 (int, optional):auto mode number after fw_download
        bit15 (int, optional):Auto fw_config_mode_en
    """      
        
    full_status = rreg(0x9821)
    bit_status = []
    for x in range(16):
        bit_status.append((full_status&(1<<x))>>x)
    if bit0==bit1==bit2==bit3==bit4==bit5==bit6==bit7==bit8==bit9==bit10==bit11==bit12==bit13==bit14==bit15==None: #only read
        print_dict = {}#'true' if True else 'false'
        print_dict[15] =  ['0UltraLink' , bit_status[0],'en' if bit_status[0] else 'dis'   ] # 1 = m1; 0 m0
        print_dict[14] =  ['1FstLink' , bit_status[1],'en' if bit_status[1] else 'dis'    ]
        print_dict[13] =  ['2Igrs_intp' , bit_status[2],'en' if bit_status[2] else 'dis'    ]
        print_dict[12] =  ['3Egrs_intp' , bit_status[3],'en' if bit_status[3] else 'dis'    ]
        print_dict[11] =  ['4SqelTX0' , bit_status[4],'sqel' if bit_status[4] else 'nosqel' ] # 0 = no sqel; 1 =sqel
        print_dict[10] =  ['5SqelRX0' , bit_status[5],'sqel' if bit_status[5] else 'nosqel' ] # 0 = no sqel; 1 =sqel
        print_dict[9] =   ['6SquelTX1' , bit_status[6],'sqel' if bit_status[6] else 'nosqel' ]
        print_dict[8] =   ['7SqelRX1' , bit_status[7],'sqel' if bit_status[7] else 'nosqel' ]
        print_dict[7] =   ['8NotUsed' , bit_status[8],'tbd' if bit_status[8] else 'tbd']
        print_dict[6] =   ['9NotUsed' , bit_status[9],'tbd' if bit_status[9] else 'tbd']
        print_dict[5] = ['10NotUsed', bit_status[10],'tbd' if bit_status[10] else 'tbd']     # 0 = dis; 1 = en
        print_dict[4] = ['11NotUsed', bit_status[11],'tbd' if bit_status[11] else 'tbd'] # 0 = 100g; 1 = 50g
        print_dict[3] = ['12AutoNUM', bit_status[12],'1' if bit_status[12] else '0']  # 0 = opt; 1 = no opt
        print_dict[2] = ['13AutoNUM', bit_status[13],'1' if bit_status[13] else '0']   # 0 = UsrClk ; 1 = FwClk
        print_dict[1] = ['14AutoNUM', bit_status[14],'1' if bit_status[14] else '0']# 0 = PAM4 ; 1 = NRZ
        print_dict[0] = ['15AutoCFG', bit_status[15],'en' if bit_status[15] else 'dis']
        amn_print(print_dict,header=True,buffer=0)
        amn_print(print_dict,header=False,buffer=0)
    else:
        write_bit = 0
        if bit0 !=None:write_bit+= bit0<<0
        else:         write_bit+=bit_status[0]<<0
        if bit1 !=None:write_bit+= bit1<<1
        else:         write_bit+=bit_status[1]<<1
        if bit2 !=None:write_bit+= bit2<<2
        else:         write_bit+=bit_status[2]<<2
        if bit3 !=None:write_bit+= bit3<<3
        else:         write_bit+=bit_status[3]<<3
        if bit4 !=None:write_bit+= bit4<<4
        else:         write_bit+=bit_status[4]<<4
        if bit5 !=None:write_bit+= bit5<<5
        else:         write_bit+=bit_status[5]<<5
        if bit6 !=None:write_bit+= bit6<<6
        else:         write_bit+=bit_status[6]<<6
        if bit7 !=None:write_bit+= bit7<<7
        else:         write_bit+=bit_status[7]<<7
        if bit8 !=None:write_bit+= bit8<<8
        else:         write_bit+=bit_status[8]<<8
        if bit9 !=None:write_bit+= bit9<<9
        else:         write_bit+=bit_status[9]<<9
        if bit10 !=None:write_bit+= bit10<<10
        else:         write_bit+=bit_status[10]<<10
        if bit11 !=None:write_bit+= bit11<<11
        else:         write_bit+=bit_status[11]<<11
        if bit12 !=None:write_bit+= bit12<<12
        else:         write_bit+=bit_status[12]<<12
        if bit13 !=None:write_bit+= bit13<<13
        else:         write_bit+=bit_status[13]<<13
        if bit14 !=None:
            write_bit+= bit14<<14
        else:         write_bit+=bit_status[14]<<14
        if bit15 !=None:write_bit+= bit15<<15
        else:         write_bit+=bit_status[15]<<15
        
        wreg(0x9821,write_bit)   

#########################################################################################################################################
#########################################################################################################################################
########################################### Line Side Functions Begin ###################################################################
#########################################################################################################################################
#########################################################################################################################################
    
def serdes_params_uni(mode ='Line',lane=0,skip_header=False,dr4_mode=False):  # DR200 Version - do not remove
    """Call function to display parameter to show the status of the line or host side receiver settings. Other functions are used to call this main function such as serdes_params_p100()

    Args:
        mode (str, optional): selects whether to display line side parameters or host side parameters. Defaults to 'Line'.
        lane (int, optional): Target lane to display parameters. Defaults to 0.
        skip_header (bool, optional): Select whether to display the parameter header above the parameters. Defaults to False.
        dr4_mode (bool, optional): selects whether to display 8 lanes or 4 lanes and lane definition by slice. Defaults to False.
    """    
    slice = gPhy
    if type(lane) == list:
        lanes = lane
    else:
        lanes = [lane]
    fw_check = 0
    for x in range(3):
        if is_fw_running(): fw_check +=1
    if fw_check !=0: fw_running = True
    else: fw_running = False
    for lane in lanes:
        if dr4_mode:
            if mode.upper() == 'HOST': multiplier = 4
            else: multiplier = 2
            plane = lane + ((1 - slice)*multiplier)#+modifier # s0l0=2,s0l1=3,s1l0=0,s1l1=1
        else:
            plane = lane
        print_dict = {}
        if mode.upper() == 'LINE':
            modes = 'L'
            if fw_running:
                link_check = 0
                for x in range(3):
                    if bool(fw_ready_p100(lane=lane,timeout=0,print_en=False)): link_check +=1
                if link_check !=0: lane_status =1
                else: lane_status =0
                rst_cnt= fw_rst_cnt_p100(lane=lane)
            else:         
                lane_status = ready_p100(lane=lane,print_en=False)[0] 
                rst_cnt = -1
            if lane_status ==1:
                if chip.TX_DIG_TOP[lane+4].prbsen == 1: # prbs mode #reg0x00a0[11]
                    berbox = ber_p100(lane=lane,t=0.1,print_en=False)
                    if prbs_lock_p100(lane=lane)==1:
                        berbox = '%.1e'%berbox
                        
                    else:berbox='NOMATCH'
                    
                else: # mission mode
                    berbox = 'Mission'
                if (fw_running):
                    eye1,eye2,eye3= fw_eye_p100(lane=lane,print_en=False)
                else:
                    eye1,eye2,eye3= eye_p100(lane=lane,print_en=0)
            else:
                eye1=eye2=eye3 =berbox = 'n/a'
            dac_val = dac_p100(lane=lane)
            holder = dfe_p100(lane=lane)
            dfe_val = (holder[0][0],holder[1][0])
            ffe_hold = ffe_p100(lane=lane,print_en=False)[0][4:9]
            ffe_val = "%s,%s,%s,%s,%s"%(ffe_hold[0],ffe_hold[1],ffe_hold[2],ffe_hold[3],ffe_hold[4])
            agcgain_val = agcgain_p100(lane=lane)
            atn_val = ('N','A')#atten(lane=lane)[0][0],atten(lane=lane)[1]
            ctle_val = ctle_p100(lane=lane)[0]
            ffe_cm1_val = ffe_cm1_p100(lane=lane)   
            ppm_val = twos_to_int(chip.RX_DIG_TOP[lane].read_freq_accu,13)/32 #reg0x004c[10:0]
            kf_val = kf_p100(lane=lane)
            kp_val = kp_p100(lane=lane)
        else:
            if chip.PAM100[lane].reg_pam4_en == 1: # pam4 mode #reg0x0041[15]
                modes= 'P'
                link_check = 0
                if fw_running:
                    for x in range(3):
                        if bool(fw_ready(lane=lane,timeout=0,print_en=False)): link_check +=1
                        
                    if link_check !=0:lane_status = 1 # lane up
                    else                                  : lane_status = 0 # lane down
                    
                else:
                    if (sum(ready(lane=lane))==2)         : lane_status = 1 # lane up
                    else                                  : lane_status = 0 # lane down

                if lane_status == 1:
                    if chip.TX_DIG_TOP[lane].prbsen == 1  :  #reg0x00a0[11]
                        try:
                            berbox = ber(lane=lane,t=0.1)
                            berbox = '%.1e'%berbox
                        except:
                            berbox=-1
                    else                                  :
                        berbox = 'mission'
                else:
                    berbox = 'N/a'
                if fw_running:
                    if bool(lane_status):
                        eye_val = fw_eye(lane=lane,print_en=False)
                        dfe_val = fw_dfe(lane=lane,print_en=False)
                    else:
                        eye_val = (-1,-1,-1)    
                        dfe_val = (0,0)
                    eye1 = int(eye_val[0])
                    eye2 = int(eye_val[1])
                    eye3 = int(eye_val[2])
                    rst_cnt = fw_rst_cnt(lane=lane)
                    
                else: # non-fw versons
                    if bool(lane_status):
                        eye_val = eye(lane=lane)
                        dfe_val = dfe(lane=lane)[0:2]
                    else:
                        eye_val = (-1,-1,-1)
                        dfe_val = (0,0)
                    eye1 = int(eye_val[0])
                    eye2 = int(eye_val[1])
                    eye3 = int(eye_val[2])
                    rst_cnt = -1
                    
                dac_val = dac(lane=lane)[1]
                dfe_val = (round(dfe_val[0],2),round(dfe_val[1],2))
                
                agcgain_val =agcgain(lane=lane)
                atn_val = atten(lane=lane)[0],atten(lane=lane)[2]
                ctle_val =ctle(lane=lane)
                ffe_cm1_val = (edge(lane=lane,print_en=False),delta(lane=lane))
                if 1 in ffe_pu(lane=lane):
                    ffe_hold = ffe(lane=lane,print_en=False)[0:-3]
                    ffe_val = "%s,%s,%s,%s,%s"%(ffe_hold[0],ffe_hold[1],ffe_hold[2],ffe_hold[3],ffe_hold[4])
                else                     :ffe_val = 'disabled'
                ppm_val = twos_to_int(chip.PAM100[lane].read_freq_acc,11) #reg0x0073[10:0]
                kf_val = kf(lane=lane)
                kp_val = kp(lane=lane)
            else: # nrz mode
                modes = 'N'
                link_check = 0
                for x in range(3):
                    if bool(ready_nrz(lane=lane)[-1] == 1):link_check +=1  # link down
                if link_check == 0:
                    lane_status = 0
                    berbox = 'N/A'
                else: 
                    lane_status = 1
                    if chip.TX_DIG_TOP[lane].prbsen == 1:  #reg0x00a0[11]
                        berbox = ber_nrz(lane=lane,t=0.1)
                        berbox = '%.1e'%berbox
                    else                                : berbox = 'mission'
                    
                if fw_running:rst_cnt = fw_rst_cnt(lane=lane)
                else: rst_cnt = -1
                dac_val = dac_nrz(lane=lane)
                eye1 = int(eye_nrz(lane=lane)[1])
                eye2 = eye3 = 'n/a'
                agcgain_val = agcgain(lane=lane)
                atn_val = atten(lane=lane)[0],atten(lane=lane)[2]
                ctle_val = ctle(lane=lane)
                ffe_cm1_val = 'n/a'
                dfe_val = dfe_nrz(lane=lane)
                if 1 in ffe_pu(lane=lane):
                    ffe_hold = ffe(lane=lane,print_en=False)[:-3]# skip s0s1s2
                    ffe_val = "%s,%s,%s,%s,%s"%(ffe_hold[0],ffe_hold[1],ffe_hold[2],ffe_hold[3],ffe_hold[4])
                else:
                    ffe_val = 'disabled'
                ppm_val = twos_to_int(chip.NRZ50[lane].Read_freq_accu,11)  #chip.PAM100[1].read_freq_acc #reg0x0073[10:0]
                kf_val = kf_nrz(lane=lane)
                kp_val = kp_nrz(lane=lane)
                
            
            
        if bool(lane_status): lane_status = 'Up'
        else:                 lane_status = 'Down'
        
        
        print_dict[0]=['M',modes               ]
        print_dict[1]=['s',slice              ]
        print_dict[2]=['ln',plane               ]
        print_dict[3]=['Ready',lane_status               ]
        print_dict[4]=['RST',rst_cnt               ]
        print_dict[5]=['DAC', dac_val               ]
        print_dict[6]=['eye1',eye1               ]
        print_dict[7]=['eye2',eye2               ]
        print_dict[8]=['eye3',eye3               ]
        print_dict[9]=[' agcgain12',   agcgain_val            ]
        print_dict[10]=[' ATN',          '%s,%s'%(atn_val[0],atn_val[1])    ]
        print_dict[11]=['   CTLE   ',       ctle_val      ]
        print_dict[12]=[' EDG,Del',   ffe_cm1_val]
        print_dict[13]=['       DFE      ',dfe_val   ]
        print_dict[14]=['   FFE k1,2,3,4,5    ',ffe_val      ]
        print_dict[15]=[' PPM ',  ppm_val   ]
        print_dict[16]=['kf',kf_val     ]
        print_dict[17]=['kp',  kp_val   ]
        print_dict[18]=['  ber  ',berbox]
        
    
        if (lane == lanes[0] and not(skip_header)):amn_print(print_dict,'both',buffer=0)
        else: amn_print(print_dict,False,buffer=0)
        
def fw_lr_p100(lane = 0,debug=False):
    """Firmware command : to issue a lane reset ( link reset ) to target lane. Whether optimization is done refer to fw_ctrl() function or reg 0x980f

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
        debug (bool, optional): display print of the fw state machine status during reset. Defaults to False.
    """    
    #is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    #if(is_ready == 0):
    #    print "Lane is not ready"
    #    return
    
    
    if not(debug):
        reset = fw_reg(80)
        reset = reset | (1<<lane)
        fw_reg(80,reset)
    else:
        if rregBits(0x9820,[12]) == 1:print('completing lane reset without optimization')
        else:                         print('completing lane reset with optimization')
     
        if rregBits(0x9820,[11]) == 0:
            print(" 100G Mode lane reset ")# 0 100G Mode , 1 50G Mode
            multi = 1
        else:                         
            print(" 50G Mode lane reset ") 
            multi = 2
        
        cmd = 0x8000 + ((0x00&0xf)<<4) + lane
        fw_cmd(cmd)
        cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
        while (status&(1<<lane)) != 0 :
            fw_cmd(cmd)
            status = chip.MdioRd(REG_CMD_DETAL)
    
        previous_dac = Dove_debug(lane, 2, 50)
        previous_cm1 = Dove_debug_signed(lane, 2, 51)
        f0 = Dove_debug(lane, 2, 52)
        f1 = Dove_debug(lane, 2, 53)
        freq = twos_to_int(Dove_debug_signed(lane, 2, 54),11)
        ber1 = Dove_debugs(lane, 2, list(range(100, 102)))
        ber2 = Dove_debugs(lane, 2, list(range(102, 104)))
        ber3 = Dove_debugs(lane, 2, list(range(98, 100)))
        
        print("previous dac : ", previous_dac)
        print("previous cm1 : ", previous_cm1)
        print("f0/f1 : ", f0, f1)
        print("freq : ", freq)
        print("ber1 : ", ((ber1[1]*65536+ber1[0])/(1*53.125*(10**9)*2)) * multi)
        print("ber2 : ", ((ber2[1]*65536+ber2[0])/(1*53.125*(10**9)*2)) * multi)
        print("ber3 : ", ((ber3[1]*65536+ber3[0])/(1*53.125*(10**9)*2)) * multi)
        #def finch_lane_reset(lane=0):
        
def fw_rst_cnt_p100(lane=0):
    """Fw command to display the number of times when firmware link went down and firmware had to restart the link. Note this counter does not increase of fw_lr_p100() command is issued by user.

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.

    Returns:
        int: Reset count number
    """    
    return Dove_debug(lane, 2, 2)
    
def serdes_params_p100(lane=0):
    """Parameter Display for show the status of the line side receiver settings

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
    """    
    serdes_params_uni(mode='Line',lane=lane)
    
    
def serdes_params_all():
    """Parameter Display for all the lanes to show the status of both line & host side receiver settings
    """    
    serdes_params_uni(mode='Line',lane=[0,1],skip_header=False)
    serdes_params_uni(mode='Host',lane=[0,1,2,3],skip_header=True)
    
def serdes_params_dr1():
    """Parameter Display for DR1 related lanes ( 1 lane line side & 4 lanes host side ) receiver settings
    """    
    serdes_params_uni(mode='Line',lane=[0],skip_header=False)
    serdes_params_uni(mode='Host',lane=[0,1,2,3],skip_header=True)
    
def serdes_params_pon():
    """Parameter Display for DR1 related lanes ( 1 lane line side & 4 lanes host side ) receiver settings
    """    
    serdes_params_uni(mode='Line',lane=[0],skip_header=False)
    serdes_params_uni(mode='Host',lane=[0,2],skip_header=True)
    
def serdes_params_dr4():

    Slice(phy_addr = gSlice0[0],usb_sel = gSlice0[1], mdio = gSlice0[2],print_en=False) 
    serdes_params_uni(mode='Line',lane=[0,1],skip_header=False,dr4_mode=True)
    #serdes_params_uni(mode='Line',lane=[1],skip_header=True)
    Slice(phy_addr = gSlice1[0],usb_sel = gSlice1[1], mdio = gSlice1[2],print_en=False) 
    serdes_params_uni(mode='Line',lane=[0,1],skip_header=True,dr4_mode=True)
    Slice(phy_addr = gSlice0[0],usb_sel = gSlice0[1], mdio = gSlice0[2],print_en=False) 

    serdes_params_uni(mode='Host',lane=[0,1,2,3],skip_header=True,dr4_mode=True)
    Slice(phy_addr = gSlice1[0],usb_sel = gSlice1[1], mdio = gSlice1[2],print_en=False) 
    serdes_params_uni(mode='host',lane=[0,1,2,3],skip_header=True,dr4_mode=True)
    Slice(phy_addr = gSlice0[0],usb_sel = gSlice0[1], mdio = gSlice0[2],print_en=False) 
 
def fw_eye_nrz_p100(lane = 0,print_en=True):
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return 
    cmd = 0x8000 + ((0x0C&0xf)<<4) + lane
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    eye = [Dove_debug_signed(lane, 2, 80+i) for i in range(8)]

    return eye
 
def fw_eye_p100(lane = 0,print_en=True,timeout=5):
    """Fw command to display the measured real time eye height for target lane ( bottom, middle, top ) . Note : top and bottom eye can be swapped depending on polarity.

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
        print_en (bool, optional): Print enable to display the measurements made to do the calculation. Defaults to True.

  
    """    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return 
        
    if chip.RX_DIG_REG[lane].reg_nrz_en == 1:
        return fw_eye_nrz_p100(lane=lane)[0],'n/a','n/a'
    cmd = 0x8000 + ((0x02&0xf)<<4) + lane
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    start_time = time.time()
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
        if time.time()-start_time > timeout:
            return [-1,-1,-1]
            
    eye = [Dove_debug_signed(lane, 2, 80+i) for i in range(14)]
    top_eye = {}
    mid_eye = {}
    bot_eye = {}  
    for i in range(12) :
        if(i>=8) :
            top_eye[i-8] = eye[i]
        elif(i>=4) :
            mid_eye[i-4] = eye[i]
        else :
            bot_eye[i] = eye[i]
    avg_top_eye = 0
    avg_mid_eye = 0
    avg_bot_eye = 0
    for i in range(4) :
        avg_top_eye += top_eye[i]
        avg_mid_eye += mid_eye[i]
        avg_bot_eye += bot_eye[i]
    if print_en:
        print(' top eyes 8 - > 11','Total: ', avg_top_eye)
        for x in top_eye: print(top_eye[x], end=' ')
        print('')
        print(' middle eyes 4 -> 7',' Total: ', avg_mid_eye)
        for x in mid_eye: print(mid_eye[x], end=' ')
        print('')
        print(' bottom eyes 0 -> 3','Total: ', avg_bot_eye)
        for x in bot_eye: print(bot_eye[x], end=' ')
        print('')
        print(' extra eyes 12 -> 13','Total: ', eye[12]+eye[13])
        for i in range(2): print(eye[i+12], end=' ')
        print('')
    return [avg_bot_eye/4,avg_mid_eye/4,avg_top_eye/4]

def fw_envelope_p100(lane = 0):
    """Firmware command to measure the envelop of the incoming signal. Display is positive and negative value.

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
        
        
    """    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    #cmd = 0x8000 + ((0x09&0xf)<<4) + lane   
    #fw_cmd(cmd)
    #
    #cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    #fw_cmd(cmd)
    #status = chip.MdioRd(REG_CMD_DETAL)
    #while (status&(1<<lane)) != 0 :
    #    fw_cmd(cmd)
    #    status = chip.MdioRd(REG_CMD_DETAL)
    amp_p = Dove_debug(lane, 2, 61)
    amp_n = Dove_debug(lane, 2, 62)
    print(amp_p, amp_n)    
        

def fw_ber_p100(lane = 0, time = 1):
    """Firmware command to measure the ber of the 100G PAM4 signal. Prints the BER result for 106.25Gb/s

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
        time (int, optional): Measurement time in seconds. Defaults to 1.
        
    """    
    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    prbs_checker_pu_p100(en=1,lane=lane)
    cmd = 0x8000 + (time << 8) + ((0x01&0xf)<<4) + lane
    fw_cmd(cmd)
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    ber = Dove_debugs(lane, 2, list(range(100, 102)))
    print(((ber[1]*65536+ber[0])/(1*53.125*(10**9)*2)))
    prbs_checker_pu_p100(en=0,lane=lane)


def fw_dump_opt_p100(lane = 0, timeout_value=50):
    # if rregBits(0x9820,[11]) != 0:
        # print 'Not in 100G mode'
        # return -1
    
    time.sleep(1)

    param = ['dac', 'agcgain1', 'agcgain2', 'ctle', 'cm1', 'dfe_f1', 'agcgainall']
    metric = ['ber', 'cdfl_sum', 'cdfl_std_dev', 'fm1_abs', 'envelope', 'eye_slope', 'dfe_f0', 'eye_worst_slope', 'f1', 'f2', 'fm1', 'cdfl_env', 'worst_eye', 'worst_eye2', 'cdfl_sum2', 'eye_nrz']
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return

    agcgain = Dove_debugs(lane, 2, list(range(1000, 1030)))
    cdfle = Dove_debugs(lane, 2, list(range(1030, 1060)))
    log_index = Dove_debug(lane, 2, 60)
    log_param = Dove_debugs(lane, 2, list(range(184, 184+log_index)))
    log_metric = Dove_debugs(lane, 2, list(range(194, 194+log_index)))
    log_target = [Dove_debug_signed(lane, 2, 204+i) for i in range(log_index)]
    log_index2 = Dove_debugs(lane, 2, list(range(214, 214+log_index)))
    log_sel = [Dove_debug_signed(lane, 2, 224+i) for i in range(log_index)]
    log_val = [[Dove_debug_signed(lane, 2, 234+j*20+i) for i in range(20)] for j in range(log_index)]
    log_data = [[Dove_debug_signed(lane, 2, 434+j*20+i) for i in range(20)] for j in range(log_index)]

    for i in range(20):
        print(agcgain[i], cdfle[i])
    sel_agcgain = agcgain_p100(lane = lane)[0]
    print("Selected Agcgain :", sel_agcgain)
    fw_reg(94,sel_agcgain*256+sel_agcgain)
    print("Selected Dac :",  dac_p100(lane=lane))
    for i in range(log_index):
        print(param[log_param[i]], metric[log_metric[i]], "Target = ", log_target[i], "Selected = ", log_sel[i])
        for j in range(log_index2[i]):
            print(log_val[i][j], log_data[i][j])
    
    return




    
def fw_isi_p100(lane = 0):
    """fw command to print the measured isi value of the 100G receiver signal

    Args:
        lane (int, optional): Target lane to issue fw command. Defaults to 0.
    """    
    cmd = 0x8000 + ((0x03&0xf)<<4) + lane
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    isi = [[Dove_debug_signed(lane, 2, 116+j*17+i) for i in range(17)] for j in range(4)]
    print(' ISI = ', end=' ')
    for i in range(-5,12):
        print('%4s,'%('f'+str(i)), end=' ')
    print()
    for phs in range(4) :
        print('phs%d = '%phs, end=' ')
        for i in range(17) :
            print('%4d,'%isi[phs][i], end=' ')
        print()

def fw_cdfle_p100(lane = 0, mu_ap = 2, mu_p = 7, mu_n = 12):
    """Firmware command to measure the eye opening 

    Args:
        lane (int, optional): Target lane to issue fw command.. Defaults to 0.
        mu_ap (int, optional): Positive margin of eye top mu setting. Defaults to 2.
        mu_an (int, optional): Negative margin of eye top mu setting. Defaults to 9.
        mu_bp (int, optional): Negative margin of eye bot mu setting. Defaults to 9.
        mu_bn (int, optional): Postive margin of eye bot mu setting. Defaults to 2.

    Returns:
        int: Measured value of the eye opening  ( value is between 0 - 377 )
    """    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    fw_reg(110, mu_p)
    fw_reg(111, mu_n)
    cmd = 0x8000 + ((11&0xf)<<4) + lane   
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    
    eye_plus = Dove_debug_signed(lane, 2, 63)
    eye_mins = Dove_debug_signed(lane, 2, 64)
    return eye_plus, eye_mins, (eye_mins-eye_plus)
    
def fw_agcgain_search_p100(lane = 0, dac = 7, mu_p = 8, mu_n = 11):
    """Manual command for issue agcgain optimization. fw_reg(100) used for cdfl target value

    Args:
        lane (int, optional): Target Lane to issue firmware command. Defaults to 0.
        dac (int, optional): Dac target used to optimize agcgain. Defaults to 9.
        mu_ap (int, optional): eye top mu setting for eye measurement using cdfl. Defaults to 2.
        mu_an (int, optional): eye top mu setting for eye measurement using cdfl. Defaults to 9.
        mu_bp (int, optional): eye bot mu setting for eye measurement using cdfl. Defaults to 9.
        mu_bn (int, optional): eye bot mu setting for eye measurement using cdfl. Defaults to 2.
    """    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    fw_reg(109, dac)
    fw_reg(110, mu_p)
    fw_reg(111, mu_n)
    cmd = 0x8000 + ((0x0A&0xf)<<4) + lane
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    agcgain = Dove_debugs(lane, 2, list(range(1000, 1030)))
    cdfle = Dove_debugs(lane, 2, list(range(1030, 1060)))
    for i in range(20):
        print(agcgain[i], cdfle[i])
    sel_agcgain = agcgain_p100(lane = lane)[0]
    print("Selected Agcgain :", sel_agcgain)
    fw_reg(94,sel_agcgain*256+sel_agcgain)
    print("Selected Dac :",  dac_p100(lane=lane))
    

def fw_dfe_to_vref_p100(lane = 0):
    """Fw command to copy initial linear optimized comparator values to DSP engine for further calibration

    Args:
        lane (int, optional): Target lane for firmware command. Defaults to 0.
    """    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    cmd = 0x8000 + ((0x08&0xf)<<4) + lane   
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
        
        
def fw_opt_p100(lane = 0, mode='optical',fw94=0x1e1e, fw95=0x1e1e,timeout_value=50):
    """Manual firmware command to optimize 100G lane. Fixed agcgain selection is used during optimization

    Args:
        lane (int, optional): Target lane to issue firmware command. Defaults to 0.
        mode (str, optional): Type of input signal being send to the receiver. Select between optical and electrical1. Defaults to 'optical'.
        fw94 (hexadecimal, optional): (agcgain1,agcgain2) in hex setting to be used for optical optimization. Defaults to 0x1e1e.
        fw95 (hexadecimal, optional): (agcgain1,agcgain2) in hex setting to be used for electrical1 optimization.. Defaults to 0x1e1e.
        timeout_value (int, optional): firmware timeout if the command does not finish. Defaults to 50.

    Returns:
        int: firmware exit code
    """    
    if rregBits(0x980f,[11]) != 0:
        print('Not in 100G mode')
        return -1
    prbs_checker_pu_p100(en=1,lane=lane)
    time.sleep(1)
    # fw94 = 0x3f3f agcgain for optical! 
    # fw95 = 0x1e1e  agcgain for electrical1 or electrical2
    param = ['dac', 'agcgain1', 'agcgain2', 'ctle', 'cm1', 'dfe_f1']
    metric = ['ber', 'cdfl_sum', 'cdfl_std_dev', 'fm1_abs', 'envelope', 'eye_slope', 'dfe_f0', 'eye_worst_slope', 'f1', 'f2', 'fm1', 'cdfl_env', 'worst_eye', 'worst_eye2']
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    if(is_ready == 0):
        print("Lane is not ready")
        return
    if mode == 'electrical1':   
        mode1 = 2
        fw_reg(95,fw95) # agcgain for electrical adapt
        print('fw95 = ', hex(fw_reg(95)))
    elif mode == 'electrical2':
        mode1 = 3
        fw_reg(94,fw95) # agcgain for electrical adapt
        print('fw95 = ', hex(fw_reg(95)))
    else :
        mode1 = 0  
        fw_reg(94,fw94) # agcgain for optical adapt
        print('fw94 = ', hex(fw_reg(94)))
    
    cmd = 0x8000 + (mode1<<8) + ((0x05&0xf)<<4) + lane
    fw_cmd(cmd)
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    time_check = 0
    while ((status&(1<<lane)) != 0)and (time_check < timeout_value) :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
        time.sleep(1)
        time_check +=1
        #print 'time_value',time_check
    if not(((status&(1<<lane)) != 0)):
        log_index = Dove_debug(lane, 2, 60)
        log_param = Dove_debugs(lane, 2, list(range(184, 184+log_index)))
        log_metric = Dove_debugs(lane, 2, list(range(194, 194+log_index)))
        log_target = [Dove_debug_signed(lane, 2, 204+i) for i in range(log_index)]
        log_index2 = Dove_debugs(lane, 2, list(range(214, 214+log_index)))
        log_sel = [Dove_debug_signed(lane, 2, 224+i) for i in range(log_index)]
        log_val = [[Dove_debug_signed(lane, 2, 234+j*20+i) for i in range(20)] for j in range(log_index)]
        log_data = [[Dove_debug_signed(lane, 2, 434+j*20+i) for i in range(20)] for j in range(log_index)]
        f0 = Dove_debug(lane, 2, 52)
        f1 = Dove_debug(lane, 2, 53)
        freq = twos_to_int(Dove_debug_signed(lane, 2, 54),11)
        ber1 = Dove_debugs(lane, 2, list(range(100, 102)))
        ber2 = Dove_debugs(lane, 2, list(range(102, 104)))
        ber3 = Dove_debugs(lane, 2, list(range(98, 100)))
        
        for i in range(log_index):
            print(param[log_param[i]], metric[log_metric[i]], "Target = ", log_target[i], "Selected = ", log_sel[i])
            for j in range(log_index2[i]):
                print(log_val[i][j], log_data[i][j])
                
        print("f0/f1 : ", f0, f1)
        print("freq : ", freq)
        print("ber1 : ", ((ber1[1]*65536+ber1[0])/(1*53.125*(10**9)*2)))
        print("ber2 : ", ((ber2[1]*65536+ber2[0])/(1*53.125*(10**9)*2)))
        print("ber3 : ", ((ber3[1]*65536+ber3[0])/(1*53.125*(10**9)*2)))
    prbs_checker_pu_p100(en=0,lane=lane)
    return status

def fw_opt_vref_p100(lane = 0):
    """Fw command to initiate DSP engine calibration for line side

    Args:
        lane (int, optional): Target lane to initiate firmware command. Defaults to 0.
    """    
    init_lms_clkb_en = chip.ANA_TOP_REG[lane].lms_clkb_en
    
    is_ready = fw_ready_p100(lane,timeout=0,print_en=False)
    chip.ANA_TOP_REG[lane].lms_clkb_en = 1
    if(is_ready == 0):
        print("Lane is not ready")
        return
    mask = fw_reg(91)
    fw_reg(91,0xf0f)
    cmd = 0x8000 + ((0x07&0xf)<<4) + lane   
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    fw_reg(91,mask)
    chip.ANA_TOP_REG[lane].lms_clkb_en = init_lms_clkb_en



        
def fw_ready_p100(lane = 0, timeout= 20,print_en=True):
    """fw status to report the link readiness of 100G/50G Line side ( signal detect/phy ready )

    Args:
        lane (int, optional): Target lane to measure status. Defaults to 0.
        timeout (int, optional): Firware timeout time (sec) if command does not finish. Defaults to 20.
        print_en (bool, optional): Debug log using print. Defaults to True.

    Returns:
        int: 1 : lane ready , 0: Lane not ready 
    """    
    if lane == 0:
        field = [8,8]
    elif lane == 1:
        field = [9,9]
    data = rregBits(0x9811,field)
    timeelapsed = time.time()
    data3 = 0
    while ((data != 1) or (data3 !=0)) and (time.time()-timeelapsed <= timeout):
        data = rregBits(0x9811,field)
        data2 = Dove_debug(lane, 2, 0)
        data3 = Dove_debug(lane, 2, 1)
        if timeout == 0:
            break
        if print_en:print(data2, "[", data3, "]")
        time.sleep(0.5)
        
    if print_en: print('')
    return data  

        
         


        
# ##############################################
# '''
# level 2 - QUAIL tx
# '''

def pol_p100(tx=None,rx=None,lane=None):
    """Configure the TX polarity and RX polarity for a target lane

    Args:
        tx (int, optional): TX polarity value 1: positive 0: negative. Defaults to None.
        rx (int, optional): RX polarity value 0: positive 1: negative.. Defaults to None.
        lane (int, optional): Target lane for configuration. Defaults to None.

    Returns:
        tuple: (TX polarity , RX Polarity)
    """    
    if lane==None:
        lane=gLane 
        
    if tx == rx == None:
        return tx_pol_p100(lane=lane),rx_pol_p100(lane=lane)
    else:
        tx_pol_p100(val=tx,lane=lane)
        rx_pol_p100(val=rx,lane=lane)

def pol_set():
  """function to program all the host & line lanes to the given polarity configuration
  """    
  for i in range(4):
    tx_pol_p100(1, lane=0)
    tx_pol_p100(1, lane=1)
    rx_pol(0, lane=i)
    rx_pol_nrz(1, lane=i)
    tx_pol(1, lane=i)

def tx_pol_p100(val = None, lane=None):
    """Function to program the TX polarity on the line side for given lane

    Args:
        val (int, optional): Tx polarity value 1: positive 0: negative. Defaults to None.
        lane (int, optional): Target lane to set. Defaults to None.

    Returns:
        int: Tx polarity value
    """    
    if lane==None:
        lane=gLane
    return tx_pol(val,lane=lane+4)
    
def rx_pol_p100(val= None, lane=None):
    """Function to program the RX polarity on the line side for given lane

    Args:
        val (int, optional): Rx polarity value 1: positive 0: negative. Defaults to None.
        lane (int, optional): Target lane to set. Defaults to None.

    Returns:
        int: Rx polarity value
    """    
    if lane == None:
        lane = gLane
    if val != None:
        chip.RX_DIG_TOP[lane].reg_rx_data_customer_flip = val         #reg0x0001[14]
    else:
        return chip.RX_DIG_TOP[lane].reg_rx_data_customer_flip        #reg0x0001[14]




def err_inject_p100(lane=None):
    """Issues 1 bit error to target lane (line side)

    Args:
        lane (int, optional): target lane. Defaults to None.

    """    
    if lane==None:
        lane=gLane
    err_inject(lane=lane+4)

def tx_taps_p100(pre3=None,pre2 = None, pre1 = None, main = None, post1 = None, post2 = None,post3=None,lane = None):
    """Read or write the tx taps on the line side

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
    if lane == None:
        lane = gLane
    return tx_taps(pre3, pre2, pre1, main, post1, post2, post3,lane=lane+4)


def tx_gray_p100(en = None, lane = None):
    """read or write target lane tx gray code enable (line side )

    Args:
        en (int, optional): enable tx gray code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx gray code enable status
    """  
    if lane == None:
        lane = gLane
    return tx_gray(en,lane=lane+4)

def tx_precoder_p100(en = None, lane = None):
    """read or write target lane tx pre code enable (line side )

    Args:
        en (int, optional): enable tx pre code. Defaults to None.
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx pre code enable status
    """
    if lane == None:
        lane = gLane
    return tx_precoder(en,lane=lane+4)
    
def tx_msb_swap_p100(en = None, lane = None):
    """read or write target lane tx msblsb enable (line side )

    Args:
        en (int, optional): 1: LSB first
                            0: MSB first
        lane (int, optional): target lane. Defaults to None.

    Returns:
        int: target lane tx msblsb enable status
    """ 
    if lane == None:
        lane = gLane
    return tx_msb_swap(en,lane=lane+4)
    
    
def tx_p100(lane = None):
    """Quick print out of target lane's tx parameters configuration

    Args:
        lane (int, optional): target lane
        
    """    
    if lane == None:
        lane = gLane
    return tx(lane=lane+4)
    
def tx_p400():
    Slice(phy_addr = gSlice0[0],usb_sel = gSlice0[1], mdio = gSlice0[2],print_en=False) 
    for ln in range(2):
        tx_p100(lane=ln)
    Slice(phy_addr = gSlice1[0],usb_sel = gSlice1[1], mdio = gSlice1[2],print_en=False) 
    for ln in range(2):
        tx_p100(lane=ln)
    
def tx_test_patt_p100(en=None,tx_test_patt4_val=0x0000,tx_test_patt3_val=0x0000,tx_test_patt2_val=0x0000,tx_test_patt1_val=0x0000,mode=0,lane=None):
    """Enable and control of target lane's TX test pattern (line side )

    Args:
        en (int, optional): enable test pattern
        tx_test_patt4_val (hexadecimal, optional): bits 48-63 of user defined test pattern
        tx_test_patt3_val (hexadecimal, optional): bits 32-47 of user defined test pattern
        tx_test_patt2_val (hexadecimal, optional): bits 16-31 of user defined test pattern
        tx_test_patt1_val (hexadecimal, optional): bits 0-15 of user defined test pattern
        mode (int, optional): mode 0 for user defined
                              mode 1 for prbs pattern 
                              mode 2 jp0b3b
                              mode 3 linearity pattern
        lane (int, optional): target lane
    Returns:
        list: (patt enabled,mode)
    """    
    if lane==None:
        lane=gLane
    return tx_test_patt(en,mode, tx_test_patt4_val,tx_test_patt3_val,tx_test_patt2_val,tx_test_patt1_val,lane=lane+4)

def tx_prbs_en_p100(en=None,lane=None):
    """read or write target lane tx prbs enable status (line side )

    Args:
        en (int, optional): tx prbs en Defaults to None.
        lane (int, optional): target lane

    Returns:
        int: lane prbs enable status
    """   
    if lane==None:
        lane=gLane
    return tx_prbs_en(en,lane=lane+4)


def dac_p100(val=None,lane=0):
    """Read or write the dac value for line side (100G)

    Args:
        val (int, optional): Overwrite the dac value Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: Dac value
    """    
    if val == None:
        return chip.ANA_TOP_REG[lane].vadcsw            #reg0x00e3[15:12]
    else:
        chip.ANA_TOP_REG[lane].vadcsw = val             #reg0x00e3[15:12]
    
def agcgain_p100(gain1=None,gain2=None,lane=0):
    """Read or write the agcgain value for the line side (100G)

    Args:
        gain1 (int, optional): agcgain1 value. Defaults to None.
        gain2 (int, optional): agcgain2 value. Defaults to None.
        lane (int, optional):Target lane. Defaults to 0.

    Returns:
        tuple: (agcgain1, agcgain2) values
    """    
    if gain1  == gain2 == None:
        gain1 = gray_bin(chip.ANA_TOP_REG[lane].agcgain1)           #reg0x00f5[8:3]
        gain2 = gray_bin(chip.ANA_TOP_REG[lane].agcgain2)           #reg0x00f2[13]=agcgain2[0],reg0x00ef[5]=agcgain2[1],reg0x00ef[4]=agcgain2[2],reg0x00f1[14]=agcgain2[3],reg0x00f1[13]=agcgain2[4],reg0x00f1[12]=agcgain2[5]
        return gain1, gain2
    else:
        if gain1 != None: chip.ANA_TOP_REG[lane].agcgain1 = bin_gray(gain1)   #reg0x00f5[8:3]
        if gain2 != None: chip.ANA_TOP_REG[lane].agcgain2 = bin_gray(gain2)   #reg0x00f2[13]=agcgain2[0],reg0x00ef[5]=agcgain2[1],reg0x00ef[4]=agcgain2[2],reg0x00f1[14]=agcgain2[3],reg0x00f1[13]=agcgain2[4],reg0x00f1[12]=agcgain2[5]
        
        
def envelope_p100(cnt=3,n=3,lane=0):
    """Measure the envelop of the line side receive signal. Should not be used when firmware is running. Use fw_envelope_p100()

    Args:
        cnt (int, optional): Signal detect count value. Defaults to 3.
        n (int, optional): N value used for envelop calculation. Defaults to 3.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        tuple: (amplitude p, amplitude n)
    """    
    amp_p = 0
    amp_n = 0
    for A in range(24, 0, -1):
        if A < 0: amp = 64 + A
        else:amp = A
        sdt_p, sdt_n, cnt_p, cnt_n = sd(amp, cnt, n,lane=lane)
        amp_p += sdt_p
        amp_n += sdt_n
        if print_en: print(("[%d]: %d.%d (%d.%d)" % (A, sdt_p, sdt_n, cnt_p, cnt_n)))
    return amp_p, amp_n
    
def skef_p100(en=None,degen=None,addcap=None,degendac=None,lane=0):
    """Function to read and write the skin effect values for the line side

    Args:
        en (int, optional): Enable bit. Defaults to None.
        degen (int, optional): Skef Gain value. Defaults to None.
        addcap (int, optional): Skef Freq value. Defaults to None.
        degendac (int, optional): Skef range value. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        list: ( enable, degen, addcap, degendac)
    """    
    if en == degen == addcap == degendac == None:
        return (chip.ANA_TOP_REG[lane].en_skef,chip.ANA_TOP_REG[lane].skef_degen,chip.ANA_TOP_REG[lane].skef_addcap,chip.ANA_TOP_REG[lane].degendac_skef)       #reg0x00ec[0],reg0x00ec[7:4],reg0x00ec[3:1],reg0x00eb[11:10]
    else:
        if en !=None: chip.ANA_TOP_REG[lane].en_skef = en                        #reg0x00ec[0]
        if degen !=None: chip.ANA_TOP_REG[lane].skef_degen = degen               #reg0x00ec[7:4]
        if addcap !=None: chip.ANA_TOP_REG[lane].skef_addcap = addcap            #reg0x00ec[3:1]
        if degendac !=None: chip.ANA_TOP_REG[lane].degendac_skef = degendac      #reg0x00eb[11:10]
        
        
def ctle_p100(ctle1=None,ctle_dac=None,ctle_fine=None,ctle_cap=None,lane=0):
    """Function to program the ctle of the  line side

    Args:
        ctle1 (int, optional): Ctle value. Higher value indicates less peaking(range 31 - 5). Defaults to None.
        ctle_dac (int, optional): CTLE Dac value. Defaults to None.
        ctle_fine (int, optional): CTLE Vgavdsat regulator value. Defaults to None.
        ctle_cap (int, optional): CTLE encap value. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        list: (ctle peaking, ctle_dac, vgavdsat, ctle_encap ) 
    """
    if ctle1 == ctle_dac == ctle_fine == ctle_cap == None:
        mylist = []
        mylist.append(chip.ANA_TOP_REG[lane].agc_degen_s1)              #reg0x00f5[15:11]
        mylist.append(chip.ANA_TOP_REG[lane].degendac_s1)               #reg0x00f5[10:9]
        mylist.append(chip.ANA_TOP_REG[lane].vgavdsat   )               #reg0x00f7[15:12]
        mylist.append(chip.ANA_TOP_REG[lane].agc_encap   )              #reg0x00f1[6:4]=agc_encap[4:2],reg0x00f2[1:0]=agc_encap[1:0]
        return mylist
    else:
        if ctle1 !=None:chip.ANA_TOP_REG[lane].agc_degen_s1=ctle1                       #reg0x00f5[15:11]
        if ctle_dac !=None:chip.ANA_TOP_REG[lane].degendac_s1=ctle_dac                     #reg0x00f5[10:9]
        if ctle_fine !=None:chip.ANA_TOP_REG[lane].vgavdsat=ctle_fine                       #reg0x00f7[15:12]
        if ctle_cap !=None:chip.ANA_TOP_REG[lane].agc_encap=ctle_cap                       #reg0x00f1[6:4]=agc_encap[4:2],reg0x00f2[1:0]=agc_encap[1:0]
    
def pc_p100(tx=None,rx=None,lane=None):
    """Read or write the precoder enable for TX and RX for target lane (line side )

    Args:
        tx (int, optional): TX precoder enable or disable ( 1: enable 0: disable ) Defaults to None.
        rx (int, optional): RX precoder enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        list: (Tx precoder enable/disable , RX precoder enable/disable)
    """    
    if lane == None: lane = gLane
    if tx == rx == None:
        return tx_pc_p100(lane=lane),rx_pc_p100(lane=lane)
        
    else:
        tx_pc_p100(en=tx,lane=lane)
        rx_pc_p100(en=rx,lane=lane)
    
def rx_pc_p100(en=None,lane=None):
    """Read or write the RX precoder setting for line side lane (100G)

    Args:
        en (int, optional): RX precoder enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: Rx precoder enable/diable
    """   
    if lane == None: lane = gLane
    if en!=None: chip.RX_DIG_TOP[lane].reg_rx_precoder_en = en          #reg0x0001[0]
    return chip.RX_DIG_TOP[lane].reg_rx_precoder_en                     #reg0x0001[0]

def tx_pc_p100(en=None,lane=None):
    """Read or write the TX precoder setting for line side lane (100G)

    Args:
        en (int, optional): TX precoder enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: TX precoder enable or disable
    """    
    if lane == None: lane = gLane
    return tx_precoder(en=en,lane=lane+4)

def gc_p100(tx=None,rx=None,lane=None):
    """Read or write the graycode enable for TX and RX for target lane (line side )

    Args:
        tx (int, optional): TX graycode enable or disable ( 1: enable 0: disable ) Defaults to None.
        rx (int, optional): RX graycode enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        list: (Tx graycode enable/disable , RX graycode enable/disable)
    """    
    if lane == None: lane = gLane
    if tx == rx == None:
        return tx_gc_p100(lane=lane),rx_gc_p100(lane=lane)
    else:
        tx_gc_p100(en=tx,lane=lane)
        rx_gc_p100(en=rx,lane=lane)
    
def rx_gc_p100(en=None,lane=None):
    """Read or write the RX Graycode setting for line side lane (100G)

    Args:
        en (int, optional): RX Graycode enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: RX Graycode enable or disable
    """  
    if lane == None: lane = gLane
    if en!=None: chip.RX_DIG_TOP[lane].reg_rx_gray_en = en              #reg0x0001[1]
    return chip.RX_DIG_TOP[lane].reg_rx_gray_en                         #reg0x0001[1]
    
def tx_gc_p100(en=None,lane=None):
    """Read or write the TX Graycode setting for line side lane (100G)

    Args:
        en (int, optional): TX Graycode enable or disable ( 1: enable 0: disable ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: TX Graycode enable or disable
    """    
    if lane == None: lane = gLane
    return tx_gray(en=en,lane=lane+4)

def msblsb_p100(tx=None,rx=None,lane=None):
    """Read or write the msblsb(swizzle) enable for TX and RX for target lane (line side )

    Args:
        tx (int, optional): TX msblsb enable or disable ( 1: lsb first 0: msb first ) Defaults to None.
        rx (int, optional): RX graycode enable or disable ( 1: lsb first 0: msb first ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        list: (Tx MSB/LSB bit , RX MSB/LSB bit)
    """    
    if lane == None: lane = gLane
    if tx == rx == None:
        return tx_msblsb_p100(lane=lane), rx_msblsb_p100(lane=lane)
    else:
        tx_msblsb_p100(en=tx,lane=lane)
        rx_msblsb_p100(en=rx,lane=lane)
    
def rx_msblsb_p100(en=None,lane=None):
    """Read or write the msblsb(swizzle) enable for RX for target lane (line side )

    Args:
        en (int, optional): RX graycode enable or disable ( 1: lsb first 0: msb first ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: 1: LSB first 0: MSB first
    """    
    if lane == None: lane = gLane
    if en!=None: chip.RX_DIG_TOP[lane].reg_rx_swap_msb_lsb = en           #reg0x0001[2]
    return chip.RX_DIG_TOP[lane].reg_rx_swap_msb_lsb                      #reg0x0001[2]
    
def tx_msblsb_p100(en=None,lane=None):
    """Read or write the msblsb(swizzle) enable for TX for target lane (line side )

    Args:
        en (int, optional): TX graycode enable or disable ( 1: lsb first 0: msb first ). Defaults to None.
        lane (int, optional): Target lane. Defaults to None.

    Returns:
        int: 1: LSB first 0: MSB first
    """   
    if lane == None: lane = gLane
    return tx_msb_swap(en=en,lane=lane+4)
    
def prbs_mode_p100(tx=None,rx=None,lane=None):
    """read or write target lane's tx and rx prbs mode (line side )

    Args:
        tx (str, optional): PRBS9, PRBS13, PRBS15, PRBS31
        rx (str, optional): PRBS9, PRBS13, PRBS15, PRBS31
        lane (int, optional): target lane

    Returns:
        list: (tx prbs mode, rx prbs mode)
    """    
    if lane == None: lane = gLane
    if tx == rx == None:
        return tx_prbs_mode_p100(lane=lane)[1],rx_prbs_mode_p100(lane=lane)[1]
    else:
        tx_prbs_mode_p100(tx,lane=lane)
        if type(rx) == str:
            prbs_list = ['PRBS7','PRBS9','PRBS11','PRBS13','PRBS15','PRBS23','PRBS31','ILLEGAL']
            rx = prbs_list.index(rx.upper())
        rx_prbs_mode_p100(prbs_sel=rx,lane=lane)
        
        
def rx_prbs_mode_p100(prbs_sel=None,lane=None):
    """read lane rx prbs checker ( checks if user in in PAM4 or NRZ mode) for line side

    Args:
        pat (str, optional): 0:'PRBS7',1:'PRBS9',2:'PRBS11',3:'PRBS13',4:'PRBS15',5:'PRBS23',6:'PRBS31', Defaults to None.
        lane (int, optional): target lane

    Returns:
        tuple: (prbs mode enable , rx prbs mode)
    """
    if lane == None: lane = gLane
    #prbs_sel:
    #0 -  prbs7 ; 1 -  prbs9 ; 2 - prbs11 ; 3 - prbs13
    #4 - prbs15 ; 5 - prbs23 ; 6 - prbs31 ; default - illegal

    prbs_list = ['PRBS7','PRBS9','PRBS11','PRBS13','PRBS15','PRBS23','PRBS31','ILLEGAL']
    if (prbs_sel!=None): # prbs mode on
        chip.RX_DIG_TOP[lane].prbs_sync_checker_pu = 1        #reg0x0054[3]
        chip.RX_DIG_TOP[lane].prbs_mode_sel = prbs_sel        #reg0x0054[6:4]
        chip.RX_DIG_TOP[lane].prbs_sync_cntr_reset = 1        #reg0x0054[0]
        time.sleep(gRegclk*2) # 20ns
        chip.RX_DIG_TOP[lane].prbs_sync_cntr_reset = 0        #reg0x0054[0]
    return [chip.RX_DIG_TOP[lane].prbs_sync_checker_pu,prbs_list[chip.RX_DIG_TOP[lane].prbs_mode_sel]]   #reg0x0054[3],reg0x0054[6:4]
    

def tx_prbs_mode_p100(pat=None,lane=None):
    """Set or Read lane Tx prbs pattern selection for line side lanes

    Args:
        pat (str, optional): 'PRBS9', 'PRBS13', 'PRBS15', 'PRBS31' Defaults to None.
        lane (int, optional): target lane

    Returns:
        tuple: (prbs mode enable , Tx prbs mode)
    """    
    if lane==None:
        lane=gLane
    return tx_prbs_mode(pat,lane=lane+4)

def ssprq_100G(en=None,mode_50g=0,lane=0):
    # for line side only
    if en == 1: # enable ssprq 100g mode
        wreg(0x9a00,0); wreg(0x9c00,0)
        wreg(0x9a03,0); wreg(0x9c03,0)
        chip.TX_DIG_TOP[lane+4].reg_gray_encode = 0
        ### tx function mode ###
        chip.TX_DIG_TOP[lane+4].prbsen = 0
        chip.TX_DIG_TOP[lane+4].prbs_generator_en = 0
        chip.TX_DIG_TOP[lane+4].loopback_en = 0
        ### ssprq ###
        chip.TOPREG[0].ssprg_clk_en = 1
        chip.TOPREG[0].ssprq_en = 1
        if lane == 1:
            chip.TOPREG[0].test_pat_en_A1 = 0
            chip.TOPREG[0].test_pat_en_A0 = 1
        elif lane == 0:
            chip.TOPREG[0].test_pat_en_A1 = 1
            chip.TOPREG[0].test_pat_en_A0 = 0
    
        chip.TOP_DSP[lane].tx_data_double_mux_sel = 1
        chip.TOP_DSP[lane].tx_data_mux_sel = 1
        chip.TOP_DSP[lane].reg_pam4_en_tx = 1
        if mode_50g==1:
            chip.TX_DIG_TOP[lane+4].mode10g_enable = 1
        elif mode_50g==0:
            chip.TX_DIG_TOP[lane+4].mode10g_enable = 0
        
    elif en == 0: #restore to prbs31 mode from ssprq 100g mode
        chip.TX_DIG_TOP[lane+4].reg_gray_encode = 1
        ### tx function mode ###
        chip.TX_DIG_TOP[lane+4].prbsen = 1
        chip.TX_DIG_TOP[lane+4].prbs_generator_en = 1
        chip.TX_DIG_TOP[lane+4].loopback_en = 1
        ### ssprq ###
        chip.TOPREG[0].ssprg_clk_en = 1
        chip.TOPREG[0].ssprq_en = 0
        if lane == 1:
            #chip.TOPREG[0].test_pat_en_A1 = 0
            chip.TOPREG[0].test_pat_en_A0 = 0
        elif lane == 0:
            chip.TOPREG[0].test_pat_en_A1 = 0
            #chip.TOPREG[0].test_pat_en_A0 = 0
        
        chip.TOP_DSP[lane].tx_data_double_mux_sel = 1
        chip.TOP_DSP[lane].tx_data_mux_sel = 0
        chip.TOP_DSP[lane].reg_pam4_en_tx = 0
        chip.TX_DIG_TOP[lane+4].mode10g_enable = 0
    else:
        print('please set en either to 1 to enable ssprq or 0 to revert to prbs31')
        return -1
    
def ssprq_100G_dr4(en=None,mode_50g=0,lane=0):
    # for line side only
    if en == 1: # enable ssprq 100g mode
        wreg(0x9a00,0); wreg(0x9c00,0)
        wreg(0x9a03,0); wreg(0x9c03,0)
        chip.TX_DIG_TOP[lane+4].reg_gray_encode = 0
        ### tx function mode ###
        chip.TX_DIG_TOP[lane+4].prbsen = 0
        chip.TX_DIG_TOP[lane+4].prbs_generator_en = 0
        chip.TX_DIG_TOP[lane+4].loopback_en = 0
        ### ssprq ###
        chip.TOPREG[0].ssprg_clk_en = 1
        chip.TOPREG[0].ssprq_en = 1
        if lane == 0:
            chip.TOPREG[0].test_pat_en_A1 = 0
            chip.TOPREG[0].test_pat_en_A0 = 1
        elif lane == 1:
            chip.TOPREG[0].test_pat_en_A1 = 1
            chip.TOPREG[0].test_pat_en_A0 = 0
    
        chip.TOP_DSP[lane].tx_data_double_mux_sel = 1
        chip.TOP_DSP[lane].tx_data_mux_sel = 1
        chip.TOP_DSP[lane].reg_pam4_en_tx = 1
        if mode_50g==1:
            chip.TX_DIG_TOP[lane+4].mode10g_enable = 1
        elif mode_50g==0:
            chip.TX_DIG_TOP[lane+4].mode10g_enable = 0
        
    elif en == 0: #restore to prbs31 mode from ssprq 100g mode
        chip.TX_DIG_TOP[lane+4].reg_gray_encode = 1
        ### tx function mode ###
        chip.TX_DIG_TOP[lane+4].prbsen = 1
        chip.TX_DIG_TOP[lane+4].prbs_generator_en = 1
        chip.TX_DIG_TOP[lane+4].loopback_en = 1
        ### ssprq ###
        chip.TOPREG[0].ssprg_clk_en = 1
        chip.TOPREG[0].ssprq_en = 0
        if lane == 1:
            chip.TOPREG[0].test_pat_en_A1 = 0
            #chip.TOPREG[0].test_pat_en_A0 = 0
        elif lane == 0:
            #chip.TOPREG[0].test_pat_en_A1 = 0
            chip.TOPREG[0].test_pat_en_A0 = 0
        
        chip.TOP_DSP[lane].tx_data_double_mux_sel = 1
        chip.TOP_DSP[lane].tx_data_mux_sel = 0
        chip.TOP_DSP[lane].reg_pam4_en_tx = 0
        chip.TX_DIG_TOP[lane+4].mode10g_enable = 0
    else:
        print('please set en either to 1 to enable ssprq or 0 to revert to prbs31')
        return -1
    
def fw_dfe_p100(val0=None,val1=None,lane=0):
    """Read the DFE values for the line side lane. Note: It should not be used when FW is running ( use fw_dfe_p100() ) 

    Args:
        val0 (int, optional): Program the F0 tap value. Defaults to None.
        val1 (int, optional): Program the F1 tap value. Defaults to None.
        lane (int, optional): Target lane for measurement. Defaults to 0.

    Returns:
        list: ( f0 list, f1 list ) DFE tap values
    """    
    dfe_p100(val0=val0,val1=val1,lane=lane)

def dfe_p100(val0=None,val1=None,lane=0):
    """Read the DFE values for the line side lane. Note: It should not be used when FW is running ( use fw_dfe_p100() ) 

    Args:
        val0 (int, optional): Program the F0 tap value. Defaults to None.
        val1 (int, optional): Program the F1 tap value. Defaults to None.
        lane (int, optional): Target lane for measurement. Defaults to 0.

    Returns:
        list: ( f0 list, f1 list ) DFE tap values
    """    
    if val0 == val1 == None:
        f0 = [0] * 4
        f1 = [0] * 4
        for ph in range(4):
            chip.RXDSP_REG[lane].reg_dfe_adapt_phase_rd_sel = 1 << ph        #reg0x0051[11:8]
            f0[ph] = chip.RXDSP_REG[lane].reg_dfe_f0_rd#,8)       #reg0x0000[15:8]
            f1[ph] = twos_to_int(chip.RXDSP_REG[lane].reg_dfe_f1_rd,6)       #reg0x0001[4:0]
        chip.RXDSP_REG[lane].reg_dfe_adapt_phase_rd_sel = 0                  #reg0x0051[11:8]
        return f0,f1
    else:

        if val0!=None:
            chip.RXDSP_REG[lane].reg_dfe_f0_ow = val0                       #reg0x0056[7:0]
            chip.RXDSP_REG[lane].reg_dfe_f0_owen = 1                        #reg0x0055[8]
            chip.RXDSP_REG[lane].reg_dfe_f0_owen = 0                        #reg0x0055[8]
            
        if val1!=None:
            chip.RXDSP_REG[lane].reg_dfe_f1_ow = int_to_twos(val1, 6)       #reg0x0058[4:0]
            chip.RXDSP_REG[lane].reg_dfe_f1_owen = 1                        #reg0x0057[8]
            chip.RXDSP_REG[lane].reg_dfe_f1_owen = 0                        #reg0x0057[8]
    


def dfe_nonlinear_mode_p100(en=None,lane=0):
    """Function to enable the DFE / FFE calibration function. For line side

    Args:
        en (int, optional): Enable nonlinear mode. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: Enable or Disable mode status
    """    
    if en == None:
        return chip.RXDSP_REG[lane].reg_dfe_nl_mode                         #reg0x0009[8]
    else:
        chip.RXDSP_REG[lane].reg_dfe_nl_mode = en                           #reg0x0009[8]

    
def kf_p100(kf=None,lane=0):   
    """Read or write the kf value ( freq gain term  of timing loop ) for line side

    Args:
        kf (int, optional): Set Kf value. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: kf programmed value
    """    
    if kf!=None: chip.RX_DIG_TOP[lane].reg_KF = kf                          #reg0x0043[7:6]
    return chip.RX_DIG_TOP[lane].reg_KF                                     #reg0x0043[7:6]
    
def kp_p100(kp=None,lane=0):
    """Read or write the kp value ( phase gain term  of timing loop ) for line side

    Args:
        kp (int, optional): Set Kp value. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: kp programmed value
    """     
    if kp!=None: chip.RX_DIG_TOP[lane].reg_KP = kp                          #reg0x0043[10:8]
    return chip.RX_DIG_TOP[lane].reg_KP                                     #reg0x0043[10:8]


    
def ber_p100(lane=0,t=1, rst=1, print_en=True):
    """Calculate line side pam4 ber

    Args:
        rst (int, optional): option to clear prbs count register before ber collection
        t (int, optional): time to collect ber in seconds
        lane (int, optional): [description]. target lane
        print_en (bool, optional): print enable by true or false
    Returns:
        float: calculated ber
    """    
    prbs_checker_pu_p100(en=1,lane=lane)
    if rst==1:
        chip.RX_DIG_TOP[lane].prbs_sync_cntr_reset = 1                          #reg0x0054[0]
        chip.RX_DIG_TOP[lane].prbs_sync_cntr_reset = 0                          #reg0x0054[0]
    time1=time.time()
    time2=time.time()
    
    #if rregBits(0x980f,[11]) == 0: multi =1
    #else: multi =2
    
    while True:
        time2=time.time()
        if (time2-time1)>10:
            if print_en:print('ber time out...')
            prbs_checker_pu_p100(en=0,lane=lane)
            return False
        prbs1 = chip.RX_DIG_TOP[lane].read_prbs_sync_err_cntr               #reg0x0057[15:0]=read_prbs_sync_err_cntr[31:16],reg0x0058[15:0]=read_prbs_sync_err_cntr[15:0]
        time.sleep(t)
        prbs2 = chip.RX_DIG_TOP[lane].read_prbs_sync_err_cntr               #reg0x0057[15:0]=read_prbs_sync_err_cntr[31:16],reg0x0058[15:0]=read_prbs_sync_err_cntr[15:0]
        if (prbs2-prbs1)>=0:
            break
    data_rate = rate(print_en=False)[0]
    rslt = ((prbs2-prbs1)/(t*data_rate*(10**9)))
    if print_en:
        print(('ber = %.2e'% rslt))
        print(("err count = %d" % (prbs2-prbs1)))
    prbs_checker_pu_p100(en=0,lane=lane)
    return rslt

def prbs_per_phase_p100( t=1,lane=0,phases=list(range(8))):
    chip.RX_DIG_TOP[lane].prbs_sync_checker_pu = 1
    if phases is None:    
        errs, ttls = read_prbs_pat_err_p100(phase=None,lane=lane)    
    else:    
        errs = list()    
        ttls = list()    
        for ph in phases:    
            print(("Phase%d" % ph))    
            err,ttl = read_prbs_pat_err_p100(phase=ph, t=t,lane=lane)    
            errs.append(err)    
            ttls.append(ttl)    
    chip.RX_DIG_TOP[lane].prbs_sync_checker_pu = 0
    print(("Sum Error = %d (%d)" % (np.sum(errs), np.mean(ttls))))    

def decode(d,lane=0):
    """ Rx """
    dig = chip.RX_DIG_TOP[lane]
    MAP_FLIP = [3, 2, 1, 0]
    MAP_SWAP = [0, 2, 1, 3]
    MAP_GRAY = [0, 1, 3, 2]
    ans = d
    if dig.reg_rx_data_customer_flip: ans = MAP_FLIP[ans]
    if dig.reg_rx_gray_en: ans = MAP_GRAY[ans]
    if not dig.reg_rx_swap_msb_lsb: ans = MAP_SWAP[ans]
    return ans

def encode(d,lane=0):
    """ Tx """
    dig = chip.RX_DIG_TOP[lane]
    MAP_FLIP = [3, 2, 1, 0]
    MAP_SWAP = [0, 2, 1, 3]
    MAP_GRAY = [0, 1, 3, 2]
    ans = d
    if not dig.reg_rx_swap_msb_lsb: ans = MAP_SWAP[ans]
    if dig.reg_rx_gray_en: ans = MAP_GRAY[ans]
    if dig.reg_rx_data_customer_flip: ans = MAP_FLIP[ans]
    return ans

def read_prbs_pat_err_p100(phase=None, t=1, d1s=(0, 1, 2, 3),cases=(1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14), pri_en=True,lane=0):
    """Read PRBS error counter per error case
    :param t: Count Error Duration
    :param phase: Phase
    :param d1s: SerDes Symbol
    :param cases: Error Cases
    :param pri_en: Print Enable
    """
    dig = chip.RX_DIG_TOP[lane]

    msg = 'D1  '
    prbs_err_pat = np.zeros((16,4), dtype=int)
    for i in range(16):
        if i % 5 != 0:
            msg += "[ %1d<-%1d ]" % (encode(i / 4), encode(i % 4))
    msg += '\n'
    for d1 in d1s:
        dig.prbs_pattern_prev1_en = 1
        dig.prbs_pattern_prev1 = decode(d1)

        if phase is None:
            dig.reg_prbs_chk_phase_en = 0
        else:
            # dig.reg_prbs_chk_phase_en = 1
            # dig.reg_prbs_chk_phase_en = 0xff - (0x88 >> phase)
            dig.reg_prbs_chk_phase_en = 0xff - (0x80 >> phase)

        dig.prbs_pattern_cntr_reset = 1
        dig.prbs_pattern_cntr_reset = 0
        total0 = dig.read_prbs_sync_err_cntr
        time.sleep(t)
        total1 = dig.read_prbs_sync_err_cntr
        dig.reg_prbs_chk_phase_en = 0xff

        for i in cases:
            if i == 11:
                prbs_err_pat[i,d1] = dig.read_prbs_pattern_B_cntr
            elif i == 12:
                prbs_err_pat[i,d1] = dig.read_prbs_pattern_C_cntr
            elif i == 13:
                prbs_err_pat[i,d1] = dig.read_prbs_pattern_D_cntr
            elif i == 14:
                prbs_err_pat[i,d1] = dig.read_prbs_pattern_E_cntr
            else:
                prbs_err_pat[i,d1] = dig.read_prbs_pattern_cntr[i]

        msg += "%-4d" % d1
        for i in range(16):
            if i % 5 != 0:
                msg += "%8d" % (prbs_err_pat[i,d1])
        total = total1-total0
        msg += ' %8d\n' % total
    if pri_en: print(msg)
    return prbs_err_pat, total

def fec_dr1_ber(t = 1, bin = 1, print_en = True):
    if bin < 1:
        print("Wrong bin number...")
        return
    #if gFW:  #( Remove temporarily )
    #    # if firmware loaded, check if it is prbs mode, check if the ready bit set
    #    start = time.time()
    #    while time.time() < start + 5:
    #        if rregBits(0x9811,[14]) == 1:
    #            break
    #    if rregBits(0x9811,[14]) != 1:
    #        print "Not ready"
    #        return
    R42c9 = rreg(0x42c9)
    if print_en: print('AM Status R42c9 = %04x'% (R42c9))
    wregBits(0x4063, [0], 1) # clear error counter
    wregBits(0x4063, [0], 0)
    wregBits(0x4063, [1], 0) # unfreeze the counter
    wregBits(0x4063, [4], 0) # disable clkgating
    time.sleep(t)
    wregBits(0x4063, [1], 1) # freeze the counter
    wregBits(0x4060, [4,0], bin) # select bin
    sym_err_cnt = (rreg(0x4062)<<16) + rreg(0x4061)
    bit_err_cnt = (rreg(0x407f)<<32) + (rreg(0x407e)<<16) + rreg(0x407d)
    R42cc = rreg(0x42cc)                                   # Read R42cc, R42cd % uncorr CW
    R42cd = rreg(0x42cd)
    correctable_err_cnt = (rreg(0x42cb)<<16) + rreg(0x42ca)
    wregBits(0x4063, [1], 0) # unfreeze the counter   
    uncorrectable_err_cnt = R42cd*65536+R42cc
    ber = sym_err_cnt / (106.25E9) / t
    if print_en:
        print("{:^8}|{:>10}|{:>10}|{:>10}|{:>10}".format('BER', 'Symbol Err', 'Bit Err', 'Cor Err', 'Uncor Err'))
        print("{:^.2E}|{:>10}|{:>10}|{:>10}|{:>10}".format(ber, sym_err_cnt, bit_err_cnt, correctable_err_cnt, uncorrectable_err_cnt))
    return ber, sym_err_cnt, bit_err_cnt, correctable_err_cnt, uncorrectable_err_cnt
    
def ber_mission(loop = 1, t = 1, bin = 1):
    chip.ANA_TOP_REG[0].fec_clkb_en=1
    time.sleep(0.1)
    for i in range(loop):
        print('BER: %.2E'%fec_dr1_ber(t,bin,False)[0])
        #ber_m = fec_dr1_ber(t,bin,False)[0]
    chip.ANA_TOP_REG[0].fec_clkb_en=0
    return ber_m
def cdfl_tha(val=None,lane=0):
    """Measure CDFL Threshold A value for top of eye. Note should not be used when firmware is running

    Args:
        val (int, optional): Enter the Threshold A  Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: CDFL Threshold A value
    """    
    if val == None:
        return twos_to_int(chip.RX_DIG_TOP[lane].CDFLA_thd_ld, 12)                  #reg0x0037[8:0]
    else:
        CDFL_TH_MAX = 2**(12-1)-1 #dove1.0
        CDFL_TH_MIN = -CDFL_TH_MAX #dove1.0
        
        
        val = max(CDFL_TH_MAX, val)
        val = min(CDFL_TH_MIN, val)
        chip.RX_DIG_TOP[lane].reg_CDFLA_acc_ld_val = int_to_twos(val << (16-12), 16)     #reg0x0032[15:0]
        chip.RX_DIG_TOP[lane].reg_CDFLA_acc_ld = 1                                 #reg0x0030[7]
        chip.RX_DIG_TOP[lane].reg_CDFLA_acc_ld = 0                                 #reg0x0030[7]
def cdfl_thb(val=None,lane=0):
    """Measure CDFL Threshold B value for bottom of eye. Note should not be used when firmware is running

    Args:
        val (int, optional): Enter the Threshold B  Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: CDFL Threshold B value
    """    
    if val == None:
        return twos_to_int(chip.RX_DIG_TOP[lane].CDFLB_thd_ld, 12)                  #reg0x0038[8:0]
    else:
        CDFL_TH_MAX = 2**(12-1)-1 #dove1.0
        CDFL_TH_MIN = -CDFL_TH_MAX #dove1.0
        
        
        val = max(CDFL_TH_MAX, val)
        val = min(CDFL_TH_MIN, val)
    
        chip.RX_DIG_TOP[lane].reg_CDFLB_acc_ld_val = int_to_twos(val << (16-12), 16)     #reg0x0033[15:0]
        chip.RX_DIG_TOP[lane].reg_CDFLB_acc_ld = 1                                 #reg0x0031[7]
        chip.RX_DIG_TOP[lane].reg_CDFLB_acc_ld = 0                                 #reg0x0031[7]
def cdfl_mu(mu=None,lane=0):
    """Measure CDFL Threshold measurement mu value. Note works only when firmware is not running

    Args:
        mu (int, optional): Enter the Threshold mu. Defaults to None.
        lane (int, optional): Target lane. Defaults to 0.

    Returns:
        int: CDFL Threshold mu value
    """     
    dig = chip.RX_DIG_TOP[lane]
    
    if mu != None:
        diff = mu[0] - mu[1]
        if diff > 0:
            dig.reg_CDFL_mu_p = 12 - diff
            dig.reg_CDFL_mu_n = 12
        elif diff < 0:
            dig.reg_CDFL_mu_p = 12
            dig.reg_CDFL_mu_n = 12 + diff
        else:
            dig.reg_CDFL_mu_p = 12
            dig.reg_CDFL_mu_n = 12
    
    else:
        return (dig.reg_CDFL_mu_p,dig.reg_CDFL_mu_n)#,dig.reg_CDFLB_mu_p,dig.reg_CDFLB_mu_n)

def cdfl_eye(eye=0, ph=0, mu=(10,2), t=0.1,f1=0, noinit=False,lane=0):
        """CDFL  measurement function. Note it should not be used if firmware is running. Use fw_eye_p100()

        Args:
            eye (int, optional): [description]. Defaults to 0.
            ph (int, optional): phase selection. Defaults to 0.
            mu (tuple, optional): mu for eye top and bot. Defaults to (11,3,4,11).
            t (float, optional): time. Defaults to 0.1.
            noinit (bool, optional): TBD. Defaults to False.
            lane (int, optional): Target lane. Defaults to 0.

        Returns:
            int: Measured value of the eye opening  ( value is between 0 - 377 )
        """                
        dig = chip.RX_DIG_TOP[lane]
        dig.reg_cdfl_all_eye_ptn = 0                        #reg0x0039[13]
        if eye == 12:
            dig.reg_cdfl_all_ISI_ptn = 0                    #reg0x0039[4]
            dig.reg_cdfl_exclude_ISI_ptn = 0                #reg0x0039[3]
            dig.cdf_selL = 2                                #reg0x0036[5:0]
            dig.reg_cdfl_ISI_ptn = 3                        #reg0x0039[2:1]
            dig.reg_cdfl_eye_ptn_A = 12                     #reg0x0039[12:9]
            dig.reg_cdfl_eye_ptn_B = 8                      #reg0x0039[8:5]
            dh = +3
            dl = +1
            d1 = -3 #dove1.0
        elif eye == 13:
            dig.reg_cdfl_all_ISI_ptn = 0                    #reg0x0039[4]
            dig.reg_cdfl_exclude_ISI_ptn = 0                #reg0x0039[3]
            dig.cdf_selL = 2                                #reg0x0036[5:0]
            dig.reg_cdfl_ISI_ptn = 0                        #reg0x0039[2:1]
            dig.reg_cdfl_eye_ptn_A = 7                      #reg0x0039[12:9]
            dig.reg_cdfl_eye_ptn_B = 3                      #reg0x0039[8:5]
            dh = -1
            dl = -3
            d1 = +3 #dove1.0
        elif eye == 14:
            dig.reg_cdfl_all_ISI_ptn = 0                    #reg0x0039[4]
            dig.reg_cdfl_exclude_ISI_ptn = 1                #reg0x0039[3]
            dig.cdf_selL = 2                                #reg0x0036[5:0]
            dig.reg_cdfl_ISI_ptn = 3                        #reg0x0039[2:1]
            dig.reg_cdfl_eye_ptn_A = 12                     #reg0x0039[12:9]
            dig.reg_cdfl_eye_ptn_B = 8                      #reg0x0039[8:5]
            dh = +3
            dl = +1
            d1 = -1
        elif eye == 15:
            dig.reg_cdfl_all_ISI_ptn = 0                    #reg0x0039[4]
            dig.reg_cdfl_exclude_ISI_ptn = 1                #reg0x0039[3]
            dig.cdf_selL = 2                                #reg0x0036[5:0]
            dig.reg_cdfl_ISI_ptn = 0                        #reg0x0039[2:1]
            dig.reg_cdfl_eye_ptn_A = 7                      #reg0x0039[12:9]
            dig.reg_cdfl_eye_ptn_B = 3                      #reg0x0039[8:5]
            dh = -1
            dl = -3
            d1 = +1
        else:
            dig.reg_cdfl_all_ISI_ptn = 1                    #reg0x0039[4]
            dig.reg_cdfl_eye_ptn_A = eye+4                  #reg0x0039[12:9]
            dig.reg_cdfl_eye_ptn_B = eye                    #reg0x0039[8:5]
            dh = ((eye // 4)+1)*2-3
            dl = ((eye // 4)+0)*2-3
            d1 = (eye % 4)*2-3 #dove1.0
        dig.reg_cdfl_phase_sel = ph                         #reg0x0036[7:6]
        cdfl_mu([15]*4,lane=lane)
        if not noinit:
            cdfl_tha((64*dh+d1*f1*2)*4,lane=lane)
            cdfl_thb((64*dl+d1*f1*2)*4,lane=lane)
        cdfl_mu(mu,lane=lane)
        time.sleep(t)
        THA = cdfl_tha(lane=lane)
        THB = cdfl_thb(lane=lane)
        return THA, THB
        
def show_eye(fmt=0,lane=0):
        
    def eye_meas_nrz(phase=list(range(4)), mu=(11,3,3,11), pri_en=False,lane=0):
        eyes = list()
        #dat = list()
        #for x in range(14):dat.append(-1)
        #for x in range(14):eyes.append(dat)
            
        for ph in phase:
            for i in (0,1):
                tha, thb = cdfl_eye_nrz(eye=i, ph=ph, mu=mu,lane=lane)
                eyes.append(tha - thb)
                #print eyes[ph][i]
            #for i in range(2,14):
            #    eyes[ph][i] = 0
        #print eyes
        return eyes
                
    def cdfl_eye_nrz(eye=0, ph=0, mu=(10,2,2,10), t=0.02, f1=0,lane=0):
        """EYE Measure using CDFL
        :param eye: 0: D1=-3 1: D1=+3
        :param ph: Phase 0..3
        :param mu: [mua_p, mua_n, mub_p, mub_n]
        :param t: wait time
        :param f1: DFE F1 value
        :return: THA: Upper eye lid; THB: Lower eye lid
        """
        dig =  chip.RX_DIG_REG[lane]
        dig.reg_cdfl_all_eye_ptn = 0
        dig.reg_cdfl_all_ISI_ptn = 1
        if eye==0:
            dig.reg_cdfl_eye_ptn_A = 12
            dig.reg_cdfl_eye_ptn_B = 0
            dh = +3
            dl = -3
            d1 = -3
        else:
            dig.reg_cdfl_eye_ptn_A = 15
            dig.reg_cdfl_eye_ptn_B = 3
            dh = +3
            dl = -3
            d1 = +3
    
        dig.reg_cdfl_phase_sel = ph
        cdfl_mu(mu,lane)
        initp = dh*2**8 + d1*f1*2**(8-5)
        initn = dl*2**8 + d1*f1*2**(8-5)
        cdfl_tha(initp,lane)
        cdfl_thb(initn,lane)
        time.sleep(t)
        THA = cdfl_tha(lane=lane)
        THB = cdfl_thb(lane=lane)
        return THA, THB
        
    def cdfl_tha(val=None,lane=0):
        if val!=None:
            val = min(2047, val)
            val = max(-2047, val)
            chip.RX_DIG_REG[lane].reg_CDFLA_acc_ld_val = int_to_twos(val << (16-12), 16)
            chip.RX_DIG_REG[lane].reg_CDFLA_acc_ld = 1
            chip.RX_DIG_REG[lane].reg_CDFLA_acc_ld = 0
        else:
            return twos_to_int(chip.RX_DIG_REG[lane].CDFLA_thd_ld, 12)
        
    def cdfl_thb(val=None,lane=0):
        if val!=None:
            val = min(2047, val)
            val = max(-2047, val)
            chip.RX_DIG_REG[lane].reg_CDFLB_acc_ld_val = int_to_twos(val << (16-12), 16)
            chip.RX_DIG_REG[lane].reg_CDFLB_acc_ld = 1
            chip.RX_DIG_REG[lane].reg_CDFLB_acc_ld = 0
        else:
            return twos_to_int(chip.RX_DIG_REG[lane].CDFLB_thd_ld, 12)
            
    def eye_print_nrz(eyes,fmt=0,lane=0):
        """
        Print NRZ Eye Nicely
        @param fmt: 0: Raw Value 1: Percent of F0 2: code in DCO precision
        @return: None
        """
        phase = list(range(4))
        for ph in phase:
            print(("# Phase %d #|" % ph ), end=' ')
        print('')
        for d0 in [0]:
            for ph in phase:
                for d1 in [0, 1]:
                    eye_scaler(eyes[ph][d0 * 4 + d1], ph, fmt, 1,lane=lane)
                print((' |'), end=' ')
            print('')
        for _ in phase:
            print(("-----------|" ), end=' ')
        print('')
    
    def eye_scaler(val, ph, fmt=0, pri_en=False,lane=lane):
        """
        Scale eye
        @param ph: Phase
        @param fmt: 0: Raw Value 1: Percent of F0 2: code in DCO precision
        @return: eye size normalized to format
        """
        if fmt == 0:
            rslt = val
            print(('%4d ' % val), end=' ')
        if fmt == 1:
            rslt = val * 100.0 / 2 ** 8
            if pri_en: print(('%4.0f%%' % rslt), end=' ')
        if fmt == 2:
            dfeval = fw_dfe_sg50(lane=lane)
            rslt = (float(val) / 2 ** 8 * dfeval[0][ph] / 2 ** 11) * 2 ** 9
            if pri_en: print(('%4.0f#' % rslt), end=' ')
        return rslt
    
    
        
    dig = chip.RX_DIG_TOP[lane]
    dsp = chip.RXDSP_REG[lane]
    if dsp.reg_dfe_nrz_mode==1:
        data = eye_meas_nrz(lane=lane)
        return data
def eye_nrz_p100(phases=2,lane=0):# only reads first 2 phases!
    return sum(show_eye(lane=lane)[:phases*2])/(phases*2)
        
def eye_p100(mu=(10,2),t=0.1,lane=0,print_en=True):
    """Eye measurement function. Should not be used when firmware is running.

    Args:
        mu (tuple, optional): Mu (bandwidth ) for the eye measurement. Defaults to (11,3,4,11).
        t (float, optional): measruement time. Defaults to 0.1.
        lane (int, optional): Target lane. Defaults to 0.
        print_en (bool, optional): display results. Defaults to True.

    Returns:
        list: (eye top, eye middle, eye bottom)
    """    
    if is_fw_running() == True:
        print('fw running, use fw variant')
        return -1
    # reads 12 eyes and sums the difference of the + and -
    if chip.RX_DIG_REG[lane].reg_nrz_en == 1:
        return eye_nrz_p100(lane=lane),'n/a','n/a'
    
    top_eye = {}
    mid_eye = {}
    bot_eye = {}
    for x in range (11,-1,-1):
        data = cdfl_eye(mu=mu,t=t,eye=x,lane=lane)
        data = data[0] - data[1]
        if x in range(0,4):
            bot_eye[x] = data
        elif x in range(4,8):
            mid_eye[x] = data
        else:
            top_eye[x] = data
            
            
            
    initval=0
    for x in top_eye: initval+=top_eye[x]
    avg_top_eye = initval
    
    initval=0
    for x in mid_eye: initval+=mid_eye[x]
    avg_mid_eye = initval
             
    initval=0
    for x in bot_eye: initval+=bot_eye[x]
    avg_bot_eye = initval
            
   
    if print_en:
        print(' top eyes 8 - > 11','Total: ', avg_top_eye)
        for x in top_eye: print(top_eye[x], end=' ')
        print('')
        print(' middle eyes 4 -> 7',' Total: ', avg_mid_eye)
        for x in mid_eye: print(mid_eye[x], end=' ')
        print('')
        print(' bottom eyes 0 -> 3','Total: ', avg_bot_eye)
        for x in bot_eye: print(bot_eye[x], end=' ')
        print('')
    return (avg_bot_eye/4,avg_mid_eye/4,avg_top_eye/4)
    
    
def ffe_cm1_p100(val=None,lane=0):
    """Program precursor1 for the line side ffe taps 

    Args:
        val (int, optional): cm1 value. Defaults to None.
        lane (int, optional): Target lane . Defaults to 0.

    Returns:
        int: programmed cm1 value
    """    
    if val == None:
        chip.RXDSP_REG[lane].reg_ffe_adapt_phase_rd_sel = 1                  #reg0x004c[11:8]
        rslt = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pre1_rd, 8)          #reg0x0003[15:8]
        chip.RXDSP_REG[lane].reg_ffe_adapt_phase_rd_sel = 0                  #reg0x004c[11:8]
        return rslt
        
        
def fw_ffe_p100(lane=0,print_en=True):
    """Read line side ffe tap values

    Args:
        lane (int, optional): target lane. Defaults to 0.
        print_en (bool, optional): print enable control. Defaults to True.
        
    Returns:
        dict: array of all FFE for target line side line
    """   
    ffe_p100(lane=lane,print_en=print_en)
        
def fw_ffe_cm1_p100(cm1 = -26,lane=0):
    chip.MdioWr(REG_CMD_DETAL, cm1)
    cmd = 0x8000 + ((0x04&0xf)<<4) + lane
    fw_cmd(cmd)
    
    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
        
        
def ffe_p100 (lane=0,print_en=True): # customer flat version
    """Read line side ffe tap values

    Args:
        lane (int, optional): target lane. Defaults to 0.
        print_en (bool, optional): print enable control. Defaults to True.
        
    Returns:
        dict: array of all FFE for target line side line
    """    
    
    def ffe_line(lane):
        """read all ffe values for target line side lane
    
        Args:
            lane (int): target lane
    
        Returns:
            tuple: (pre ffe, post ffe, floating ffe)
        """    


        pre_ph = np.empty([4,4], dtype=int)
        pst_ph = np.empty([4,8], dtype=int)
        flt_ph = np.empty([4,2], dtype=int)
        for ph in range(4): 
            chip.RXDSP_REG[lane].reg_ffe_adapt_phase_rd_sel = (1 << ph)                    #reg0x004c[11:8]
            time.sleep(0.1)
            # print("FFE Phase %d" % ph)
            pre_ph[ph][0] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pre4_rd, 5)           #reg0x0005[4:0]
            pre_ph[ph][1] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pre3_rd, 5)           #reg0x0004[12:8]
            pre_ph[ph][2] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pre2_rd, 7)           #reg0x0004[6:0]
            pre_ph[ph][3] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pre1_rd, 8)           #reg0x0003[15:8]
            pst_ph[ph][0] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst1_rd, 8)           #reg0x0005[15:8]
            pst_ph[ph][1] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst2_rd, 7)           #reg0x0006[6:0]
            pst_ph[ph][2] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst3_rd, 6)           #reg0x0006[13:8]
            pst_ph[ph][3] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst4_rd, 5)           #reg0x0007[4:0]
            pst_ph[ph][4] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst5_rd, 5)           #reg0x0007[12:8]
            pst_ph[ph][5] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst6_rd, 5)           #reg0x0008[4:0]
            pst_ph[ph][6] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst7_rd, 5)           #reg0x0008[12:8]
            pst_ph[ph][7] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_pst8_rd, 5)           #reg0x0009[4:0]
            flt_ph[ph][0] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_flt0_rd, 5)           #reg0x0001[12:8]
            flt_ph[ph][1] = twos_to_int(chip.RXDSP_REG[lane].reg_ffe_flt1_rd, 5)           #reg0x0002[4:0]
            chip.RXDSP_REG[lane].reg_ffe_adapt_phase_rd_sel = 0                            #reg0x004c[11:8]
        return pre_ph, pst_ph, flt_ph

        
    preffe, postffe, fltffe = ffe_line(lane)
    ffe = {}
    for ffephase in range(4): # stitch all ffe to phase x ffe val
        temp1 =[]
        temp2 =[]
        temp3 =[]
        for loop in preffe[ffephase]:
            temp1.append(loop)
        for loop in postffe[ffephase]:
            temp2.append(loop)
        for loop in fltffe[ffephase]:
            temp3.append(loop)
        ffe[ffephase] = temp1+temp2+temp3
    if print_en :print('\n-------- ffe taps --------')
    for y in range(4,0,-1):
        if print_en :print('  f-%s\t'%y, end=' ')
    for y in range(1,9):
        if print_en :print('  f%s\t'%y, end=' ')
    for y in range(2):
        if print_en :print('flt%s\t'%y, end=' ')
    if print_en :print('\n')
    for phase in range(4):
        for x in ffe[phase]:
            if print_en :print('%4d\t'%x, end=' ')
        if print_en :print('\n')
    return ffe

def ffe_force_cm1_p100(val=None,lane=0):
    """option to read or write ffe cm1 (line side) tap to user setting

    Args:
        lane (int, optional): target lane. Defaults to 0.
        val (int, optional): cm1 to be programmed Defaults to None.
        
    Returns:
        list: array of all phases of ffe cm1 lineside
    """
    x=1
    obj = chip.RXDSP_REG[lane]
    if val is None:
        ans=[None]*4
        for ph in range(4):
            obj.reg_ffe_adapt_phase_rd_sel = 1 << ph
            ans[ph] = twos_to_int(obj.__getattr__('reg_ffe_pre%d_rd' % x), 8)
        obj.reg_ffe_adapt_phase_rd_sel = 0
        return ans
    else:
        obj.__setattr__('reg_ffe_pre%d_ow' % x,  int_to_twos(val, 8))
        obj.reg_ffe_pre_owen = 1 << (x-1)
        obj.reg_ffe_pre_owen = 0
    
def fec_analyzer_init(M=10,N=5440,T=15,err_type=0,prbs_mode=3,lane=0):
    """Initilize Fec Analyzer related registers

    Args:
        M (int, optional): fec symbol size. Defaults to 10.
        N (int, optional): fec frame size. Defaults to 5440.
        T (int, optional): fec error correction capability. Defaults to 15.
        err_type (int, optional): error type. Defaults to 0.
        lane (int, optional): target lane. Defaults to 0.
    """    
    '''
    M: 
        fec symbol size(bits).
        KP4=10, KR4=10, BCH=1
    N:
        fec frame size (number of bits), which is a multiple of 160.
        The number of symbols per frame is N/M.
        160 * (1,...,10,11,12,...,33,34)
        KP4=5440, KR4=5280, Base-R=1920, BCH=2560
    T:
        fec error correction capability.
        1,2,...,16,...,24
        KP4=15, KR4=7
    '''
    chip.Debug_sram_reg[lane].fec_clk_en = 1                                            #reg0x0001[1]

    chip.Debug_sram_reg[lane].reg_prbs_chk_cntr_reset = 0                               #reg0x0009[15]
    chip.Debug_sram_reg[lane].reg_rx_prbs_force_reload = 1                              #reg0x0009[14]
    chip.Debug_sram_reg[lane].reg_rx_prbs_auto_sync_en = 1                              #reg0x0009[13]
    chip.Debug_sram_reg[lane].reg_prbs_mismatch_thres = 16                              #reg0x0009[12:5]
    chip.Debug_sram_reg[lane].reg_prbs_sync_thres = 2                                   #reg0x0009[4:0]
    
    chip.Debug_sram_reg[lane].prbs_mode = prbs_mode                                             #reg0x0008[4:3]
    chip.Debug_sram_reg[lane].sym_size = M                                              #reg0x0000[3:0]
    chip.Debug_sram_reg[lane].fram_size = N                                             #reg0x0004[12:0]
    chip.Debug_sram_reg[lane].corr_size = T                                             #reg0x0005[11:7]
    chip.Debug_sram_reg[lane].th_size = T                                               #reg0x0005[6:3]

    chip.Debug_sram_reg[lane].ctrl_teo = err_type                                       #reg0x000c[1:0]
    chip.Debug_sram_reg[lane].ctrl_tei = err_type                                       #reg0x000b[1:0]

    chip.Debug_sram_reg[lane].fec_clk_en = 1                                            #reg0x0001[1]
    chip.Debug_sram_reg[lane].fec_ana_en = 1                                            #reg0x0001[0]

    chip.Debug_sram_reg[lane].cnt_clr = 1                                               #reg0x0001[3]
    chip.Debug_sram_reg[lane].cnt_clr = 0                                               #reg0x0001[3]
    
def fec_his_init(i=0,M=10,N=5440,T=15,err_type=0,prbs_mode=3,lane=0):
    """Initilize fec histogram related registers

    Args:
        i (int, optional): refers to block of 4 bins 0-3. Defaults to 0.
        M (int, optional): fec symbol size. Defaults to 10.
        N (int, optional): fec frame size. Defaults to 5440.
        T (int, optional): fec error correction capability. Defaults to 15.
        err_type (int, optional): error type. Defaults to 0.
        lane (int, optional): target lane. Defaults to 0.
    """    
    chip.Debug_sram_reg[lane].reset_his = 1                                             #reg0x0005[12]
    chip.Debug_sram_reg[lane].reset_his = 0                                             #reg0x0005[12]
    chip.Debug_sram_reg[lane].n_his = i                                                 #reg0x0005[2:0]                  
    fec_analyzer_init(M,N,T,err_type,prbs_mode,lane)
    
def fec_his_read(i=0,lane=0):
    """Read fec histogram error data

    Args:
        i (int, optional): refers to block of 4 bins 0-3. Defaults to 0.
        lane (int, optional): target lane. Defaults to 0.
        
    Returns:
        tuple: (hist0 fec error counts, hist1 fec error counts, hist2 fec error counts, hist3 fec error counts)
    """    
    chip.Debug_sram_reg[lane].read_sel = 12                                             #reg0x000d[15:0]
    hist_l = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    chip.Debug_sram_reg[lane].read_sel = 13                                             #reg0x000d[15:0]
    hist_h = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    hist0 = (hist_h<<16) + hist_l

    chip.Debug_sram_reg[lane].read_sel = 14                                             #reg0x000d[15:0]
    hist_l = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    chip.Debug_sram_reg[lane].read_sel = 15                                             #reg0x000d[15:0]
    hist_h = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    hist1 = (hist_h<<16) + hist_l

    chip.Debug_sram_reg[lane].read_sel = 16                                             #reg0x000d[15:0]
    hist_l = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    chip.Debug_sram_reg[lane].read_sel = 17                                             #reg0x000d[15:0]
    hist_h = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    hist2 = (hist_h<<16) + hist_l

    chip.Debug_sram_reg[lane].read_sel = 18                                             #reg0x000d[15:0]
    hist_l = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    chip.Debug_sram_reg[lane].read_sel = 19                                             #reg0x000d[15:0]
    hist_h = chip.Debug_sram_reg[lane].read_data                                        #reg0x0007[15:0]
    hist3 = (hist_h<<16) + hist_l
    
    return hist0,hist1,hist2,hist3
    
def read_fec_ana_histogram(i=0,prbs_mode=3,delay=10,err_type=2,T=15,M=10,N=5440,lane=0,print_en=False):
    """Reading Histrogram for the FEC analyzer on line side

    Args:
        i (int, optional): refers to which block of bins.Defaults to 0.
            i0 for bin 1-3; 
            i1 for bin 4-7; 
            i2 for bin 8-11; 
            i3 for bin12-15. 
        prbs_mode (int, optional): PRBS patt (0)PRBS9, (1)PRBS13, (2)PRBS15, (3)PRBS31. Defaults to 3.
        delay (int, optional): time in seconds. Defaults to 10.
        err_type (int, optional): indicates error type (bit/word/packet?) TBD. Defaults to 2.
        T (int, optional): fec error correction capability. Defaults to 15.
        M (int, optional): fec symbol size. Defaults to 10.
        N (int, optional): fec frame size. Defaults to 5440.
        lane (int, optional): target lane. Defaults to 0.
        print_en (bool, optional): print enable control by True or False. Defaults to False.

    Returns:
        tuple: (hist0 fec error counts, hist1 fec error counts, hist2 fec error counts, hist3 fec error counts)
    """    
    fec_his_init(i,M,N,T,err_type,prbs_mode,lane=lane)
    time.sleep(delay)
    hist = fec_his_read(i,lane=lane)
    if print_en:
        print(hist)
        print('histogram sei>=%2d: %d' %(i*4  ,hist[0]))
        print('histogram sei>=%2d: %d' %(i*4+1,hist[1]))
        print('histogram sei>=%2d: %d' %(i*4+2,hist[2]))
        print('histogram sei>=%2d: %d' %(i*4+3,hist[3]))
    return hist
    
def hist_p100(t=2,prbs_mode=3,lane=0):
    """quick postfec histogram of all 16 bins for line side(note that t is 4x input value; ie t=10 and function will take ~40 seconds)

    Args:
        t (int, optional): time in seconds x 4. Defaults to 2.
        prbs_mode (int, optional): PRBS patt (0)PRBS9, (1)PRBS13, (2)PRBS15, (3)PRBS31. Defaults to 3.
        lane (int, optional): target lane. Defaults to 0.
    """    
    chip.ANA_TOP_REG[lane].fec_clkb_en=1
    time.sleep(0.1)
    err_type=2;T=15;M=10;N=5440
    hist1 = read_fec_ana_histogram(i=0,prbs_mode=prbs_mode,delay=t,err_type=err_type,T=T,M=M,N=N,lane=lane,print_en=False)
    hist2 = read_fec_ana_histogram(i=1,prbs_mode=prbs_mode,delay=t,err_type=err_type,T=T,M=M,N=N,lane=lane,print_en=False)
    hist3 = read_fec_ana_histogram(i=2,prbs_mode=prbs_mode,delay=t,err_type=err_type,T=T,M=M,N=N,lane=lane,print_en=False)
    hist4 = read_fec_ana_histogram(i=3,prbs_mode=prbs_mode,delay=t,err_type=err_type,T=T,M=M,N=N,lane=lane,print_en=False)
    chip.ANA_TOP_REG[lane].fec_clkb_en=0
    


    #print 'histogram sei>=%2d: %d; %.2e' %(0,hist1[0],hist1[1]/float(hist1[0])/5440.0)  # bin 1
    print('histogram sei>=%2d: %10d; %.2e' %(1,hist1[1],hist1[1]/float(hist1[0])/5440.0))  # bin 1
    print('histogram sei>=%2d: %10d; %.2e' %(2,hist1[2],hist1[2]/float(hist1[0])/5440.0))  # bin 2
    print('histogram sei>=%2d: %10d; %.2e' %(3,hist1[3],hist1[3]/float(hist1[0])/5440.0))  # bin 3
                                               # bin 
    print('histogram sei>=%2d: %10d; %.2e' %(4,hist2[0],hist2[0]/float(hist1[0])/5440.0))  # bin 4
    print('histogram sei>=%2d: %10d; %.2e' %(5,hist2[1],hist2[1]/float(hist1[0])/5440.0))  # bin 5
    print('histogram sei>=%2d: %10d; %.2e' %(6,hist2[2],hist2[2]/float(hist1[0])/5440.0))  # bin 6
    print('histogram sei>=%2d: %10d; %.2e' %(7,hist2[3],hist2[3]/float(hist1[0])/5440.0))  # bin 7
                                              # bin 
    print('histogram sei>=%2d: %10d; %.2e' %( 8,hist3[0],hist3[0]/float(hist1[0])/5440.0))  # bin 8
    print('histogram sei>=%2d: %10d; %.2e' %( 9,hist3[1],hist3[1]/float(hist1[0])/5440.0))  # bin 9
    print('histogram sei>=%2d: %10d; %.2e' %(10,hist3[2],hist3[2]/float(hist1[0])/5440.0))  # bin 10 
    print('histogram sei>=%2d: %10d; %.2e' %(11,hist3[3],hist3[3]/float(hist1[0])/5440.0))  # bin 11
                                            # bin 
    print('histogram sei>=%2d: %10d; %.2e' %(12,hist4[0],hist4[0]/float(hist1[0])/5440.0))  # bin 12
    print('histogram sei>=%2d: %10d; %.2e' %(13,hist4[1],hist4[1]/float(hist1[0])/5440.0))  # bin 13
    print('histogram sei>=%2d: %10d; %.2e' %(14,hist4[2],hist4[2]/float(hist1[0])/5440.0))  # bin 14
    print('histogram sei>=%2d: %10d; %.2e' %(15,hist4[3],hist4[3]/float(hist1[0])/5440.0))  # bin 15
    
def sd(amp=7, cnt=0, n=1, verbose=False,lane=0):
    """signal detect for line side 

    Args:
        amp (int, optional): tbd. Defaults to 7.
        cnt (int, optional): tbd. Defaults to 0.
        n (int, optional): tbd. Defaults to 1.
        verbose (bool, optional): tbd. Defaults to False.
        lane (int, optional): target lane. Defaults to 0.

    Returns:
        tuple: tbd
    """    
    ''' Signal Detect API '''
    
    chip.RX_DIG_TOP[lane].reg_sdt_amp_th = amp                                        #reg0x0020[9:4]
    chip.RX_DIG_TOP[lane].reg_sdt_cnt_th = cnt                                        #reg0x0020[1:0]
    chip.RX_DIG_TOP[lane].reg_sdt_n_sel = n                                           #reg0x0020[3:2]
    time.sleep(0.05)
    sdt_p = chip.RX_DIG_TOP[lane].sdt_out_p                                           #reg0x0022[12]
    sdt_n = chip.RX_DIG_TOP[lane].sdt_out_n                                           #reg0x0021[12]
    cnt_p = chip.RX_DIG_TOP[lane].sdt_cnt_p                                           #reg0x0022[6:0]
    cnt_n = chip.RX_DIG_TOP[lane].sdt_cnt_n                                           #reg0x0022[6:0]
    msg = '';
    msg += "SDT_OUT = %d/%d\n" % (sdt_p, sdt_n)
    msg += "SDT_CNT = %d/%d\n" % (cnt_p,cnt_n)
    TH = [0x8, 0x10, 0x20, 0x40]
    N = [0x40, 0x100, 0x400, 0x1000]
    msg += "SDT_AMP_TH = %d; " % (chip.RX_DIG_TOP[lane].reg_sdt_amp_th)               #reg0x0020[9:4]
    msg += "SDT_CNT_TH = %d; " % (TH[chip.RX_DIG_TOP[lane].reg_sdt_cnt_th])           #reg0x0020[1:0]
    msg += "SDT_N = %d\n" % N[chip.RX_DIG_TOP[lane].reg_sdt_n_sel]                    #reg0x0020[3:2]
    if verbose:
        print(msg)
    return sdt_p, sdt_n, cnt_p, cnt_n

def ready_p100(lane=0,print_en=True):
    """Checks lane ready statusfor line side; if fw is running, will automatically use fw version

    Args:
        lane (int, optional): target lane. Defaults to 0.
        print_en (bool, optional): print enable controled by True or False. Defaults to True.

    Returns:
        list: [signal detect status, either phy ready or fw ready]
    """    
    value = [0,0]
    local_SD = sd(lane=lane)
    if local_SD[0] == local_SD[1] == 1:
        value[0] = 1
        for x in range (11,-1,-1):
            if is_fw_running() == True:
                value[1] = fw_ready_p100(lane=lane,timeout=0,print_en=False)
                return value
            tha,thb = cdfl_eye(eye=x,t=0.05,lane=lane)
            if ((tha-thb)>1536)or((tha-thb) < 10):
                if print_en: print('Bad Signal')
                return value # SD good, eye bad return [1,0]
    else:
        if print_en: print('No signal')
        return value # no SD, did not chech eye, return [0,0]
    if print_en: print('Good Signal')
    value[1] = 1
    return value
   

def tx_asym_en_p100(en=None,lane=None):
    """Target lane Tx asymmetry control bit

    Args:
        en (int, optional): enables asymetric control of pam4 eye; user must program +3,+1,-1,-3 levels (see func tx_asym_level)
        lane (int, optional): target lane

    Returns:
        int: enabled status; 1 = enabled; 0 = disabled
    """    
    if lane == None:
        lane = gLane
    tx_asym_en(en=en,lane=lane+4)
    
def tx_asym_level_p100(level3 = None, level1 = None, levelm1 = None, levelm3 = None,lane=None):
    """Control target lane's transmitter asymetrical levels

    Args:
        level3 (int, optional): TX level 3 asymetrical control
        level1 (int, optional): TX level 1 asymetrical control
        levelm1 (int, optional): TX level -1 asymetrical control
        levelm3 (int, optional): TX level -3 asymetrical control
        lane (int, optional): target lane

    Returns:
        list: (tx level 3, tx level 1, tx level -1, tx level -3)
    """    
    if lane == None:
        lane = gLane
    #return chip.TX_DIG_TOP[lane].tx_asym_level(level3=level3,level1=level1,levelm1=levelm1,levelm3=levelm3)
    tx_asym_level(level3 = level3, level1 = level1, levelm1 = levelm1, levelm3 = levelm3,lane=lane+4)
    
    
def dsp_toggle():
    """Toggles line side DSP registers to latch any loaded Overwrite values into device
    """    
    global chip
    # toggles owen registers for dsp side to latch in values (dfe and ffe)!
    for x in range(2):
        chip.RXDSP_REG[x].reg_ffe_pst_owen =0
        chip.RXDSP_REG[x].reg_ffe_pre_owen = 0
        chip.RXDSP_REG[x].reg_ffe_flt_owen = 0
        chip.RXDSP_REG[x].reg_ffe_adapt_phase_owen= 0
        chip.RXDSP_REG[x].reg_dfe_adapt_phase_owen= 0
        chip.RXDSP_REG[x].reg_dfe_f0_owen  = 0
        chip.RXDSP_REG[x].reg_dfe_f1_owen  = 0
        chip.RXDSP_REG[x].reg_blw_coe_owen = 0
        
        chip.RXDSP_REG[x].reg_ffe_pst_owen = 0xff
        chip.RXDSP_REG[x].reg_ffe_pre_owen = 0xf
        chip.RXDSP_REG[x].reg_ffe_flt_owen = 0x3
        chip.RXDSP_REG[x].reg_ffe_adapt_phase_owen= 0xf
        chip.RXDSP_REG[x].reg_dfe_adapt_phase_owen= 0xf
        chip.RXDSP_REG[x].reg_dfe_f0_owen   =1
        chip.RXDSP_REG[x].reg_dfe_f1_owen   =1
        chip.RXDSP_REG[x].reg_blw_coe_owen  =1
        
        chip.RXDSP_REG[x].reg_ffe_pst_owen =0
        chip.RXDSP_REG[x].reg_ffe_pre_owen = 0
        chip.RXDSP_REG[x].reg_ffe_flt_owen = 0
        chip.RXDSP_REG[x].reg_ffe_adapt_phase_owen= 0
        chip.RXDSP_REG[x].reg_dfe_adapt_phase_owen= 0
        chip.RXDSP_REG[x].reg_dfe_f0_owen  = 0
        chip.RXDSP_REG[x].reg_dfe_f1_owen  = 0
        chip.RXDSP_REG[x].reg_blw_coe_owen = 0
        
        # rajan added after half rate debug
        chip.RXDSP_REG[x].reg_ffe_adapt_mu = 0
        chip.RXDSP_REG[x].reg_ffe_adapt_mu = 1   


def load_setup(filename = ""): # redefines initial load setup to include dsp_toggle which is needed for line side
    """Generic function to load register and value pairs

    Args:
        filename (str, optional): target file name. Defaults to "".
    """    

    try:
        f=open("%s"%filename, 'r')
        script = f.read()
        f.close()
    except IOError:
        print(("\n***Error: Can't Find Register Setup File: %s***\n" %filename))
        return
    insts = re.findall("^[\da-fA-F]{4}[ \t]+[\da-fA-F]{4}", script, flags = re.MULTILINE)
    insts = [(int(t[0:4], 16), int(t[5:], 16)) for t in insts]
    # convert extracted texts to 16-bit integers addr and data
    for inst in insts:
        chip.MdioWr(inst[0], inst[1])
        print('.', end = '')
        sys.stdout.flush()
    f=open("%s"%filename, 'r')
    dsp_toggle()
    bp_clear()
    f.close()
    print(("\n...Successfully Loaded Register Setup File: %s" %filename))
    dis_tp()
    
def power_state(lane = None, top = None, host_tx = None, host_rx = None, line_tx = None, line_rx = None):
    """Power up and down control of target lane by target block 
    
    blocks include: top pll, host tx, host rx, line tx, amd line rx

    Args:
        lane (int, optional): target lane. Defaults to None.
        top (int, optional): top pll block. Defaults to None.
        host_tx (int, optional): host side tx block. Defaults to None.
        host_rx (int, optional): host side rx block. Defaults to None.
        line_tx (int, optional): line side tx block. Defaults to None.
        line_rx (int, optional): line side rx block. Defaults to None.

    Returns:
        list: [Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0]
        ,PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1],PLL_F_tx[0],PLL_F_tx[1],PLL_F_rx[0],PLL_F_rx[1]] 
    """    
    #chip.connect(phy_addr=phy_addr)
    Top_PLL_bg = chip.TOPPLL.pu_bg                                            #reg0x0001[4]                
    PLL_tx = [chip.PLL[0].pu_pll_tx,chip.PLL[1].pu_pll_tx]                    #reg0x00bd[6]
    PLL_L_tx = [chip.PLL[2].pu_pll_tx,chip.PLL[3].pu_pll_tx]                  #reg0x00bd[6]
    PLL_rx = [chip.PLL[0].pu_pll_rx,chip.PLL[1].pu_pll_rx]                    #reg0x00fd[6]    
    PLL_L_rx = [chip.PLL[2].pu_pll_rx,chip.PLL[3].pu_pll_rx]                  #reg0x00fd[6]  
    PLL_F_tx = [chip.PLL_F[0].pu_pll_tx,chip.PLL_F[1].pu_pll_tx]              #reg0x00bd[6]
    PLL_F_rx = [chip.ANA_TOP_REG[0].pu_pll,chip.ANA_TOP_REG[1].pu_pll]        #reg0x00fd[6]
    state = [Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0],PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1],PLL_F_tx[0],PLL_F_tx[1],PLL_F_rx[0],PLL_F_rx[1]]   
    if(top==host_tx==host_rx==line_tx==line_rx==lane==None):
        print("Power Status")
        #print "Phy Address = ",0
        print("TOP_PLL = ",state[0])
        print("Host_Tx = ",state[1:5])
        print("Host_Rx = ",state[5:9])
        print("Line_Tx = ",state[9:11])
        print("Line_Rx = ",state[11:13])    
        print(state)
        return state#[Top_PLL_bg,PLL_tx[0],PLL_tx[1],PLL_L_tx[0],PLL_L_tx[1],PLL_rx[0],PLL_rx[1],PLL_L_rx[0],PLL_L_rx[1],PLL_F_tx[0],PLL_F_tx[1],PLL_F_rx[0],PLL_F_rx[1]]
    else:        
        if top != None:
            chip.TOPPLL.pu_bg = top
            chip.TOPPLL.pu_pll = top
            chip.TOPPLL.pu_rvdd = top
            chip.TOPPLL.en_rvddvco = top
        if host_tx != None:
            if lane != None:
                chip.PLL[lane].pu_pll_tx = host_tx                            #reg0x00bd[6]
                chip.PLL[lane].pu_vdrv_ma = host_tx                           #reg0x00bf[5]
                chip.PLL[lane].pu_vdrv = host_tx                              #reg0x00b8[13]
                time.sleep(0.5)
                tx_prbs_en(en=0,lane=lane)
                time.sleep(0.5)
                tx_prbs_en(en=1,lane=lane)

            else: # lane is not designated
                print('Please enter a lane parameter; exiting function')
                return -1
        if host_rx != None:
            if lane != None:
                chip.PLL[lane].pu_pll_rx = host_rx                             #reg0x00fd[6]   
                chip.PLL[lane].pu_agc = host_rx                                #reg0x00f7[8]
                chip.PLL[lane].pu_agc_ma = host_rx                             #reg0x00ff[5]
                chip.PLL[lane].pu_adc = host_rx                                #reg0x00e4[0]
                chip.PLL[lane].pu_adc_ma = host_rx                             #reg0x00ff[1]
                chip.PLL[lane].pu_intp = host_rx                               #reg0x00d1[1]
                chip.PLL[lane].pu_intp_ma = host_rx                            #reg0x00ff[2]
            else:
                print('Please enter a lane parameter exiting function')
                return -1
        if line_tx != None:
            if lane != None:
                chip.PLL_F[lane].pu_pll_tx = line_tx                           #reg0x00bd[6]
                chip.PLL_F[lane].pu_vdrv = line_tx                             #reg0x00b8[13]
                chip.PLL_F[lane].pu_vdrv_ma = line_tx                          #reg0x00bf[5]
            else:
                print(' Please enter a lane parameter exiting function')
                return -1         
        if line_rx != None:
            if lane != None:                            
                chip.ANA_TOP_REG[lane].pu_pll = line_rx                        #reg0x00fd[6]                         
                chip.ANA_TOP_REG[lane].pu_adc = line_rx                        #reg0x00e9[7]
                chip.ANA_TOP_REG[lane].pu_adc_ma = line_rx                     #reg0x00ff[1]
                chip.ANA_TOP_REG[lane].pu_agc = line_rx                        #reg0x00f8[15]
                chip.ANA_TOP_REG[lane].pu_agc_ma = line_rx                     #reg0x00ff[3]
                chip.ANA_TOP_REG[lane].pu_intp = line_rx                       #reg0x00eb[15]
                chip.ANA_TOP_REG[lane].pu_intp_ma = line_rx                    #reg0x00ff[2]

                
                chip.ANA_TOP_REG[lane].acal_clkb_en = line_rx                  #reg0x00cf[3]
                chip.ANA_TOP_REG[lane].delay_clkb_en = line_rx                 #reg0x00cf[2]
                chip.ANA_TOP_REG[lane].en_clkb_fec_rx = line_rx                #reg0x00cf[11]
                
                chip.ANA_TOP_REG[lane].lms_aon_clkb_en = line_rx               #reg0x00cf[9]
                chip.ANA_TOP_REG[lane].lms_clkb_en = line_rx                   #reg0x00cf[4]
                chip.ANA_TOP_REG[lane].pclkb_en = line_rx                      #reg0x00cf[6]
                
                chip.RXDSP_REG[lane].reg_ffe_adapt_gate_y = 1-line_rx          #reg0x0062[8]   
                chip.RXDSP_REG[lane].reg_blw_adapt_gate_e = 1-line_rx          #reg0x0064[0]
                chip.RXDSP_REG[lane].reg_dfe_adapt_f0_gate_e = 1-line_rx       #reg0x0063[8]
                chip.RXDSP_REG[lane].reg_dfe_adapt_f1_gate_e = 1-line_rx       #reg0x0063[0]
                chip.RX_DIG_TOP[lane].reg_data_sel = 1-line_rx                 #reg0x0001[3]             
            else:
                print(' Please enter a lane parameter exiting function')
                return -1
                
def power_down(side=None):
    """Power down entire "side" of device (line / host / or both)

    Args:
        side (str, optional): Enter 'host','line', or 'both' to power down respective lanes. Defaults to None.
    """    
    # top pll is not powered down
    powerval = 0
    if (side == None ):
        print("Options for side parameter:\nboth\nhost\nline")
    elif side.lower()=="both":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
            if (x==1) or (x == 0):power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    elif side.lower()=="host":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
    elif side.lower()=="line":
        for x in range(2):
            power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    else:
        print('invalid side')
    
    
def power_up_dr4(side=None):
    """Power up target lanes for DR4 Configuration

    Args:
        side (str, optional): Enter 'host','line', or 'both' to power on respective lanes. Defaults to None.
    """    
    # top pll is assumed to be on; command does not touch top pll
    powerval = 1
    if (side == None ):
        print("Options for side parameter:\nboth\nhost\nline")
    elif side.lower()=="both":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
            if (x==1) or (x == 0):power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    elif side.lower()=="host":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
    elif side.lower()=="line":
        for x in range(2):
            power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    else:
        print('invalid side')
        
def power_up_dr2(side=None):
    """Power up target lanes for DR2 Configuration

    Args:
        side (str, optional): Enter 'host','line', or 'both' to power on respective lanes. Defaults to None.
    """    
    # top pll is assumed to be on; command does not touch top pll
    powerval = 1
    if (side == None ):
        print("Options for side parameter:\nboth\nhost\nline")
    elif side.lower()=="both":
        for x in range(2):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
            if  (x == 0):power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    elif side.lower()=="host":
        for x in range(2):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
    elif side.lower()=="line":
        for x in range(1):
            power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    else:
        print('invalid side')
        
def power_up_dr1(side=None):
    """Power up target lanes for DR1 Configuration

    Args:
        side (str, optional): Enter 'host','line', or 'both' to power on respective lanes. Defaults to None.
    """    
    # top pll is assumed to be on; command does not touch top pll
    powerval = 1
    if (side == None ):
        print("Options for side parameter:\nboth\nhost\nline")
    elif side.lower()=="both":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
            if  (x == 0):power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    elif side.lower()=="host":
        for x in range(4):
            power_state(lane=x,Host_Tx = powerval, Host_Rx = powerval)
    elif side.lower()=="line":
        for x in range(1):
            power_state(lane=x,Line_Tx = powerval, Line_Rx = powerval)
    else:
        print('invalid side')
                
def save_setup(filename = None):
    """Save all device register to textfile

    Args:
        filename (string, optional): Desired save file name. Defaults to None.
    """    
    timestr = time.strftime("%Y%m%d_%H%M%S")
    if filename == None:
        filename = chip_name + '_Reg_Setup_' + timestr + '.txt'
    path = r'../Scripts/'
    if not os.path.exists(path):
        os.mkdir(path)
    filename = os.path.join(path, filename)
    log = open(filename, 'w')
    log.write('\n#---------------------------------------------'),
    log.write('\n# %s' % filename),
    log.write("\n# %s" % time.asctime())
    log.write('\n#---------------------------------------------\n'),
    log.close()
    
    
    reg_group_dump(0x9800, list(range(0x01, 0x30, 1)), 'TOP Registers', filename)
    reg_group_dump(0x9f00, list(range(0x00, 0x010, 1)), 'MCU Registers', filename)
    reg_group_dump(0xf000, list(range(0x00, 0x016, 1)), 'Top PLL registers', filename)
    reg_group_dump(0x9100, list(range(0x00, 0x100, 1)), 'Finch_Rx_ANA_100G_Lane0', filename)
    reg_group_dump(0x9300, list(range(0x00, 0x100, 1)), 'Finch_Rx_ANA_100G_Lane1', filename)
    reg_group_dump(0x9500, list(range(0x00, 0x100, 1)), 'Quail_TxANA_100G_Lane0', filename)
    reg_group_dump(0x9700, list(range(0x00, 0x100, 1)), 'Quail_TxANA_100G_Lane1', filename)
    reg_group_dump(0x9000, list(range(0x00, 0x100, 1)), 'Finch_Rx_100G_Dig_and_DSP_Lane0', filename)
    reg_group_dump(0x9200, list(range(0x00, 0x100, 1)), 'Finch_RX_100G_Dig_and DSP_Lane1', filename)
    reg_group_dump(0x9400, list(range(0xA0, 0xBD, 1)), 'Quail_TX_100G_Digital_Lane0', filename)
    reg_group_dump(0x9600, list(range(0xA0, 0xBD, 1)), 'Quail_TX_100G_Digital_Lane1', filename)
    reg_group_dump(0x8000, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane0', filename)
    reg_group_dump(0x8100, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane0', filename)
    reg_group_dump(0x8200, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane1', filename)
    reg_group_dump(0x8300, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane1', filename)
    reg_group_dump(0x8400, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane2', filename)
    reg_group_dump(0x8500, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane2', filename)
    reg_group_dump(0x8600, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Rx_Lane3', filename)
    reg_group_dump(0x8700, list(range(0x00, 0x100, 1)), 'Condor_LP_50G_Tx_Lane3', filename)
    
    
    #fec related registers
    reg_group_dump(0xA000, list(range(0x00, 0x028, 1)), 'GPIO_Top_Reg', filename)
    reg_group_dump(0x4000, list(range(0xfa, 0x0fd, 1)), 'pchk_rx_reg_lane0', filename)
    reg_group_dump(0x4100, list(range(0xfa, 0x0fd, 1)), 'pchk_rx_reg_lane1', filename)
    reg_group_dump(0x4000, list(range(0xf0, 0x0f4, 1)), 'pchk_tx_reg_lane0', filename)
    reg_group_dump(0x4100, list(range(0xf0, 0x0f4, 1)), 'pchk_tx_reg_lane1', filename)
    reg_group_dump(0x4200, list(range(0xc8, 0x100, 1)), 'RSFEC_IEEE_lane0', filename)
    reg_group_dump(0x4300, list(range(0xc8, 0x100, 1)), 'RSFEC_IEEE_lane1', filename)
    reg_group_dump(0x4400, list(range(0x00, 0x01c, 1)), 'RSFEC_IEEE2_lane0', filename)
    reg_group_dump(0x4500, list(range(0x00, 0x01c, 1)), 'RSFEC_IEEE2_lane1', filename)
    reg_group_dump(0x4000, list(range(0x00, 0x0d5, 1)), 'RSFEC_Custom_lane0', filename)
    reg_group_dump(0x4100, list(range(0x00, 0x0d5, 1)), 'RSFEC_Custom_lane1', filename)
    reg_group_dump(0x4700, list(range(0xaa, 0x0ac, 1)), 'BRFEC_IEEE', filename)
    reg_group_dump(0x4800, list(range(0x2c, 0x034, 1)), 'BRFEC_IEEE1', filename)
    reg_group_dump(0x4900, list(range(0xbc, 0x0c4, 1)), 'BRFEC_IEEE2', filename)
    reg_group_dump(0x4600, list(range(0x00, 0x01d, 1)), 'BRFEC_Custom', filename)
    reg_group_dump(0x8900, list(range(0x00, 0x100, 1)), 'FEC_ANA_REG_LN0', filename)
    reg_group_dump(0x8b00, list(range(0x00, 0x100, 1)), 'FEC_ANA_REG_LN1', filename)
    reg_group_dump(0x8d00, list(range(0x00, 0x100, 1)), 'FEC_ANA_REG_LN2', filename)
    reg_group_dump(0x8f00, list(range(0x00, 0x100, 1)), 'FEC_ANA_REG_LN3', filename)
    reg_group_dump(0x8800, list(range(0x00, 0x100, 1)), 'REG_QUAIL_ONE_LANE0', filename)
    reg_group_dump(0x8A00, list(range(0x00, 0x100, 1)), 'REG_QUAIL_ONE_LANE1', filename)
    reg_group_dump(0x8C00, list(range(0x00, 0x100, 1)), 'REG_QUAIL_ONE_LANE2', filename)
    reg_group_dump(0x8E00, list(range(0x00, 0x100, 1)), 'REG_QUAIL_ONE_LANE3', filename)
   
    
    log.close()
    

def shorten_txt(referencefilename,savefilename):
    """
    takes refernce file to use register addresses as a reference to trim down the save file 
    """
    read_file1=open(referencefilename,'r') # reference file to save important register addresses
    read_file2=open(savefilename,'r') # actuall grab values for important register addresses and store into write file
    write_file = open(savefilename.strip(".txt")+"_short.txt",'w') # final write file, use same savefilename + short
    
    
    lined1 = [] # list to be added with important register addresses from reference file 
    
    for line in read_file1.readlines(): # step through ref and capture addresses + comments
        lined1.append(line[0:4])
        #print line[0:4]
        
    for line in read_file2.readlines(): # step through save file and check for matches from lined1
        if line[0:4] in lined1:
            
            write_file.write(line)
    write_file.close()
        
def new_save(ref,save):
    """
    new save load script method generates:
        full save
        reduced save based of ref
        .bin save based on reduced save
    saves new load script settings by:
        1. capture whole register setting into new file
        2. use ref to only grab important registers of new save file
        3. use item 2 captured data to create new "..._short.txt"
        4. use item 3 to create brand new ".bin" version of short in byte array format
    """
    ref = '..\\Scripts\\'+ref
    save = '..\\Scripts\\'+save 
    save_setup(save) # generate full save setup file from current chip settings
    shorten_txt(ref,save) # generate shorten version of new save

    
def shallow_loopback(side = 'host', en = 1, gc_pam50=1, lsb_pam50=0):
    """Simple function that places target side into shallow loopback (RX -> TX)

    Args:
        side (str, optional): enter 'host' or 'line' for target side. Defaults to 'host'.
        en (int, optional): set en to 1 to enable shallow loopback, 0 to disable . Defaults to 1.
        gc_pam50 (int, optional): GrayCode control for host side pam4. Defaults to 1.
        lsb_pam50 (int, optional): (1)LSB control for host side pam4;(0) for MSB first. Defaults to 0.
    """    
    print ("WARNING: ENSURE SHALLOW LOOPBACK MODE IS DISABLED WHEN RUNNING THIS FUNCTION")
    if side == 'host':lanes = [0,1,2,3]
    else: lanes = [0,1] #line conditions
    
    for lane in lanes:
        TOP = chip.TOPREG
        if side.lower()=='line':
            ANA = chip.ANA_TOP_REG[lane]
            DIG = chip.RX_DIG_REG[lane]
            QTA = chip.Quail_tx_pelican_ana_reg[lane]
            TXD = chip.TX_DIG_TOP[lane+4]
    
        if side.lower() == 'line' and en == 1:

            chip.PLL_F[lane].pu_intp_txpll = 1
            chip.ANA_TOP_REG[lane].pu_intp = 1
            
            if chip.PLL_F[lane].bypass_div2pi_tx !=0:
                chip.PLL_F[lane].bypass_div2pi_tx = 0
                pll_n = chip.PLL_F[lane].pll_n_tx
                chip.PLL_F[lane].pll_n_tx = pll_n/2
            
            chip.PLL_F[lane].reg_OWEN_phase_rotator = 1
            chip.PLL_F[lane].reg_OW_phase_rotator = 0
            chip.PLL_F[lane].reg_masterless_mode_disable = 1
            chip.PLL_F[lane].reg_phase_rotator_flip = 0
            chip.PLL_F[lane].reg_tx_rotator_disable = 0
            chip.PLL_F[lane].reg_refclk_mux = 0
            chip.PLL_F[lane].reg_phase_rotator_flip_tx = 0
            chip.PLL_F[lane].reg_intp_speed = 1
            
            chip.RX_DIG_TOP[lane].reg_lock_phase_flip = 1
            chip.RX_DIG_TOP[lane].reg_spd_sel1 = 0
            chip.RX_DIG_TOP[lane].reg_spd_sel2 = 0
            chip.RX_DIG_TOP[lane].reg_freq_mup = 5
            chip.RX_DIG_TOP[lane].reg_freq_multiplier = 0
            chip.RX_DIG_TOP[lane].reg_freq_shift_sel = 4
            
            chip.MdioWr(0x981f, 0x0000)
            
            chip.MdioWr(0x9803, 0x002c)
            
            chip.MdioWr(0x9a00, 0x0084)
            chip.MdioWr(0x9a03, 0x0c49)  ### 0x0c41
            chip.MdioWr(0x9c00, 0x0084)
            chip.MdioWr(0x9c03, 0x0c49)
            
            #wregBits(0x94a0+((lane)*0x200), [15,8], 0x83)
            chip.TX_DIG_TOP[lane+4].Tx_pattern        = 1
            chip.TX_DIG_TOP[lane+4].prbs_generator_en = 0
            chip.TX_DIG_TOP[lane+4].loopback_en       = 0
            chip.TX_DIG_TOP[lane+4].prbsen            = 0
            chip.TX_DIG_TOP[lane+4].prbs_mode_sel     = 3
            
            
            
        elif side.lower() == 'line' and en == 0:    
            chip.PLL_F[lane].pu_intp_txpll = 1
            chip.ANA_TOP_REG[lane].pu_intp = 1
            
            chip.PLL_F[lane].reg_OWEN_phase_rotator = 1
            chip.PLL_F[lane].reg_OW_phase_rotator = 0
            chip.PLL_F[lane].reg_masterless_mode_disable = 1
            chip.PLL_F[lane].reg_phase_rotator_flip = 0
            chip.PLL_F[lane].reg_tx_rotator_disable = 0
            chip.PLL_F[lane].reg_refclk_mux = 0
            chip.PLL_F[lane].reg_phase_rotator_flip_tx = 0
            chip.PLL_F[lane].reg_intp_speed = 1
            
            chip.RX_DIG_TOP[lane].reg_lock_phase_flip = 1
            chip.RX_DIG_TOP[lane].reg_spd_sel1 = 0
            chip.RX_DIG_TOP[lane].reg_spd_sel2 = 0
            chip.RX_DIG_TOP[lane].reg_freq_mup = 5
            chip.RX_DIG_TOP[lane].reg_freq_multiplier = 0
            chip.RX_DIG_TOP[lane].reg_freq_shift_sel = 4
            
            chip.MdioWr(0x981f, 0x0000)
            
            chip.MdioWr(0x9803, 0x0024)# dove400
            
            chip.MdioWr(0x9a00, 0x0084)
            chip.MdioWr(0x9a03, 0x0c49)  ### 0x0c41
            chip.MdioWr(0x9c00, 0x0084)
            chip.MdioWr(0x9c03, 0x0c49)
            
            #wregBits(0x94a0+((lane)*0x200), [15,8], 0xeb)
            chip.TX_DIG_TOP[lane+4].Tx_pattern       =1
            chip.TX_DIG_TOP[lane+4].prbs_generator_en=1
            chip.TX_DIG_TOP[lane+4].loopback_en      =1
            chip.TX_DIG_TOP[lane+4].prbsen           =1
            chip.TX_DIG_TOP[lane+4].prbs_mode_sel    =3
    
    
        elif side.lower() == 'host' and en == 1:
                      
            bypass_div2 = chip.PLL[lane].bypass_div2pi_tx              #reg0x98be[0]
            if bypass_div2 == 1:# need to set to 0 and div plln
                pll_read = chip.PLL[lane].pll_n_tx 
                chip.PLL[lane].pll_n_tx = int(pll_read/2)
                chip.PLL[lane].bypass_div2pi_tx=0

            chip.PLL[lane].pu_intp_txpll = 1                                #reg0x00af[1]

            if chip.PAM100[lane].reg_pam4_en == 1: # pam4 mode #reg0x0041[15]:
                chip.MdioWr(0x8800, 0x00e4) # 00e4
                chip.MdioWr(0x8a00, 0x00e4)
                chip.MdioWr(0x8c00, 0x00e4)
                chip.MdioWr(0x8e00, 0x00e4)
                                        
                chip.MdioWr(0x8803, 0x0860) # 0860
                chip.MdioWr(0x8a03, 0x0860)
                chip.MdioWr(0x8c03, 0x0860)
                chip.MdioWr(0x8e03, 0x0860)
                                        
                chip.MdioWr(0x9802, 0x0b1a)
                chip.PLL[lane].reg_phase_rotator_flip_tx = 0   
                ### 50G loopback TRF setting ###
                chip.PAM100[lane].reg_spd_sel2 = 0                              #reg0x0079[11:10]
                chip.PAM100[lane].reg_spd_sel1 = 0                              #reg0x0079[9:8]
                chip.PAM100[lane].reg_freq_mup = 5                              #reg0x0079[7:5]
                chip.PAM100[lane].reg_freq_multiplier = 0                       #reg0x0079[4:3]
                chip.PAM100[lane].reg_freq_shift_sel = 4                        #reg0x0079[2:0]
            else: # NRZ mode
                wreg(0x8800, 0x0084) # 00e4
                wreg(0x8a00, 0x0084)
                wreg(0x8c00, 0x0084)
                wreg(0x8e00, 0x0084)      
                wreg(0x8803, 0x0830) # 0860
                wreg(0x8a03, 0x0830)
                wreg(0x8c03, 0x0830)
                wreg(0x8e03, 0x0830)
    
                wreg(0x9802,0x0b1a)
                chip.NRZ50[lane].reg_lock_phase_flip = 1
                chip.PLL[lane].reg_phase_rotator_flip_tx=0
                ### 25G loopback TRF setting ###
                chip.NRZ50[lane].reg_spd_sel2 = 0                              #reg0x0079[11:10]
                chip.NRZ50[lane].reg_spd_sel1 = 0                              #reg0x0079[9:8]
                chip.NRZ50[lane].reg_freq_mup = 5                              #reg0x0079[7:5]
                chip.NRZ50[lane].reg_freq_multiplier = 0                       #reg0x0079[4:3]
                chip.NRZ50[lane].reg_freq_shift_sel = 4  
            ### TX Rotator setting ###  

            chip.PLL[lane].reg_intp_speed = 1
            chip.PLL[lane].reg_OWEN_phase_rotator = 1                       #reg0x00d1[15]
            chip.PLL[lane].reg_OW_phase_rotator = 0                         #reg0x00d1[14:8]
            chip.PLL[lane].reg_masterless_mode_disable = 1                  #reg0x00d1[7]
            chip.PLL[lane].reg_phase_rotator_flip = 0                       #reg0x00d1[6]
            chip.PLL[lane].reg_tx_rotator_disable = 0                       #reg0x00d1[5]
            chip.PLL[lane].reg_refclk_mux = 0                               #reg0x00d1[4:3]

            chip.PAM100[lane].reg_halfrate_rx = 0                           #reg0x0079[15]
            chip.PAM100[lane].reg_ted12_en = 0                              #reg0x0079[14]
            chip.PAM100[lane].reg_ted_qual_off = 0                          #reg0x0079[13]
            chip.PAM100[lane].reg_lock_phase_flip = 1                       #reg0x0079[12]


            chip.PAM100[lane].rx_gray_en = gc_pam50                         #reg0x0042[0]
            chip.PAM100[lane].rx_swap_msb_lsb = lsb_pam50                   #reg0x0043[15]
            chip.TX_DIG_TOP[lane].reg_msb_swap = lsb_pam50                  #reg0x00af[10]
            chip.TX_DIG_TOP[lane].reg_gray_encode = gc_pam50                #reg0x00af[9]
            chip.TX_DIG_TOP[lane].reg_precoder_enable = 0                   #reg0x00af[8]


            chip.TX_DIG_TOP[lane].Tx_pattern = 1                            #reg0x00a0[15]  
            chip.TX_DIG_TOP[lane].prbs_generator_en = 0                     #reg0x00a0[14]
            chip.TX_DIG_TOP[lane].loopback_en = 0                           #reg0x00a0[13]  
            chip.TX_DIG_TOP[lane].loopback_clk_inv = 0                      #reg0x00a0[12]
            chip.TX_DIG_TOP[lane].prbsen = 0                                #reg0x00a0[11]  
            chip.TX_DIG_TOP[lane].prbs_1b_err_gen = 0                       #reg0x00a0[10]
            chip.TX_DIG_TOP[lane].prbs_mode_sel = 3 
            
            fw_ctrl(bit7=0,bit6=0,bit5=0,bit4=0)
            print('Squelch / FEC  TX / RX Disabled if fw running')
            
        elif side.lower() == 'host' and en == 0: 
            # # put in PRBS31 mode

            wreg(0x8800, 0x0000) # 00e4
            wreg(0x8a00, 0x0000)
            wreg(0x8c00, 0x0000)
            wreg(0x8e00, 0x0000)      
            wreg(0x8803, 0x0801) # 0860
            wreg(0x8a03, 0x0801)
            wreg(0x8c03, 0x0801)
            wreg(0x8e03, 0x0801)

            wreg(0x9802,0x0000)
            
            chip.PLL[lane].pu_intp_txpll = 0                                #reg0x00af[1]
            
            bypass_div2 = chip.PLL[lane].bypass_div2pi_tx              #reg0x98be[0]
            if bypass_div2 == 0:# need to set to 0 and div plln
                pll_read = chip.PLL[lane].pll_n_tx 
                chip.PLL[lane].pll_n_tx = int(pll_read*2)
                chip.PLL[lane].bypass_div2pi_tx=1
            

            chip.PLL[lane].reg_OWEN_phase_rotator = 0                       #reg0x00d1[15]
            chip.PLL[lane].reg_OW_phase_rotator = 0                         #reg0x00d1[14:8]
            chip.PLL[lane].reg_masterless_mode_disable = 0                  #reg0x00d1[7]
            chip.PLL[lane].reg_phase_rotator_flip = 0                       #reg0x00d1[6]
            chip.PLL[lane].reg_tx_rotator_disable = 0                       #reg0x00d1[5]
            chip.PLL[lane].reg_refclk_mux = 0                               #reg0x00d1[4:3]
            chip.PLL[lane].reg_phase_rotator_flip_tx = 0                    #reg0x00d1[2]

            chip.PAM100[lane].reg_halfrate_rx = 0                           #reg0x0079[15]
            chip.PAM100[lane].reg_ted12_en = 0                              #reg0x0079[14]
            chip.PAM100[lane].reg_ted_qual_off = 1                          #reg0x0079[13]
            chip.PAM100[lane].reg_lock_phase_flip = 0                       #reg0x0079[12]
            chip.PAM100[lane].reg_spd_sel2 = 0                              #reg0x0079[11:10]
            chip.PAM100[lane].reg_spd_sel1 = 0                              #reg0x0079[9:8]
            chip.PAM100[lane].reg_freq_mup = 3                              #reg0x0079[7:5]
            chip.PAM100[lane].reg_freq_multiplier = 0                       #reg0x0079[4:3]
            chip.PAM100[lane].reg_freq_shift_sel = 4                        #reg0x0079[2:0]
            
            chip.NRZ50[lane].reg_lock_phase_flip = 1
            ### 25G loopback TRF setting ###
            chip.NRZ50[lane].reg_spd_sel2 = 0            
            chip.NRZ50[lane].reg_spd_sel1 = 0            
            chip.NRZ50[lane].reg_freq_mup = 3            
            chip.NRZ50[lane].reg_freq_multiplier = 0     
            chip.NRZ50[lane].reg_freq_shift_sel = 4  
            
            
            chip.PAM100[lane].rx_gray_en = gc_pam50                         #reg0x0042[0]
            chip.PAM100[lane].rx_swap_msb_lsb = lsb_pam50                   #reg0x0043[15]
            
            if chip.PAM100[lane].reg_pam4_en == 1:

                chip.TX_DIG_TOP[lane].reg_msb_swap = lsb_pam50                  #reg0x00af[10]
                chip.TX_DIG_TOP[lane].reg_gray_encode = gc_pam50                #reg0x00af[9]
                chip.TX_DIG_TOP[lane].reg_precoder_enable = 0                   #reg0x00af[8]
            else: # nrz case; make sure gc/pc =0 on tx side
                chip.TX_DIG_TOP[lane].reg_msb_swap = 0  
                chip.TX_DIG_TOP[lane].reg_gray_encode = 0
                chip.TX_DIG_TOP[lane].reg_precoder_enable = 0   
                
            

            chip.TX_DIG_TOP[lane].Tx_pattern = 1                            #reg0x00a0[15]  
            chip.TX_DIG_TOP[lane].prbs_generator_en = 1                     #reg0x00a0[14]
            chip.TX_DIG_TOP[lane].loopback_en = 1                           #reg0x00a0[13]  
            chip.TX_DIG_TOP[lane].loopback_clk_inv = 0                      #reg0x00a0[12]
            chip.TX_DIG_TOP[lane].prbsen = 1                                #reg0x00a0[11]  
            chip.TX_DIG_TOP[lane].prbs_1b_err_gen = 0                       #reg0x00a0[10]
            chip.TX_DIG_TOP[lane].prbs_mode_sel = 3                         #reg0x00a0[9:8]       

            fw_ctrl(bit7=0,bit6=0,bit5=0,bit4=0)
            print('Squelch / FEC  TX / RX Disabled if fw running')

def scope_linetx_by_linerx_dr4(en=None):
    """Enable mode causes line rx0 data -> line tx0 data with line tx1 as clock trigger 6.64GHz
    """

    if en == 1:

        chip.PLL_F[0].vrefvddintp_txpll=4
        chip.PLL_F[1].vrefvddintp_txpll=4
        for ln in range(2): # make sure div2 bypass for tx is 0 (line side)
            if chip.PLL_F[ln].bypass_div2pi_tx !=0:
                chip.PLL_F[ln].bypass_div2pi_tx = 0
                pll_n = chip.PLL_F[ln].pll_n_tx
                chip.PLL_F[ln].pll_n_tx = pll_n/2

        for ln in range(4): # make sure div2 bypass for tx is 0 (host side)
            if chip.PLL[ln].bypass_div2pi_tx !=0:
                chip.PLL[ln].bypass_div2pi_tx = 0
                pll_n = chip.PLL[ln].pll_n_tx
                chip.PLL[ln].pll_n_tx = pll_n/2

           
        if chip.TOPPLL[0].refoutdiv_n != 16:
            chip.TOPPLL[0].refoutdiv_n = 16
            
            for ln in range(2):  #further cut rate in half to account for top pll div
                chip.PLL_F[ln].pll_n_tx = chip.PLL_F[ln].pll_n_tx/2#pll_tx_sg50(17,27,lane=0)
                chip.ANA_TOP_REG[ln].pll_n = chip.ANA_TOP_REG[ln].pll_n/2
                chip.PLL_F[ln].BM_POFFDAC_tx = 7    #0
                chip.PLL_F[ln].BM_NOFFDAC_tx = 7    #0
                chip.PLL_F[ln].vipmp_tx      = 7    #5
                
                chip.PLL_F[ln].LPF_C2_SEL_tx = 0 #2
                chip.PLL_F[ln].LPF_C3_SEL_tx = 0 #0
                chip.PLL_F[ln].LPF_CZ_SEL_tx = 0 #1
                chip.PLL_F[ln].LPF_R2_SEL_tx = 0 #0
                chip.PLL_F[ln].LPF_RZ_SEL_tx = 1 #1
                
            

        
        chip.PLL_F[0].pu_intp_txpll = 1
        chip.PLL_F[0].reg_OWEN_phase_rotator = 1
        chip.PLL_F[0].reg_OW_phase_rotator = 0
        chip.PLL_F[0].reg_masterless_mode_disable = 1
        chip.PLL_F[0].reg_phase_rotator_flip = 0
        chip.PLL_F[0].reg_tx_rotator_disable = 0
        chip.PLL_F[0].reg_refclk_mux = 0
        chip.PLL_F[0].reg_phase_rotator_flip_tx = 0
        chip.PLL_F[0].reg_intp_speed = 1
  
        chip.ANA_TOP_REG[0].pu_intp = 1
        chip.RX_DIG_TOP[0].reg_lock_phase_flip = 1
        chip.RX_DIG_TOP[0].reg_spd_sel1 = 0
        chip.RX_DIG_TOP[0].reg_spd_sel2 = 0
        chip.RX_DIG_TOP[0].reg_freq_mup = 5
        chip.RX_DIG_TOP[0].reg_freq_multiplier = 0
        chip.RX_DIG_TOP[0].reg_freq_shift_sel = 4
        
        chip.TX_DIG_TOP[5].Pattern_Mem=0xff00ff00ff00ff00 # line side lane 1
        chip.TX_DIG_TOP[5].Tx_pattern        = 0  # select fixed pattern 0x2320
        chip.TX_DIG_TOP[5].prbs_generator_en = 0
        chip.TX_DIG_TOP[5].loopback_en       = 1
        chip.TX_DIG_TOP[5].prbsen            = 0
        chip.TX_DIG_TOP[5].prbs_mode_sel     = 3
        
        chip.MdioWr(0x9803, 0x0024)
        
        chip.PLL_F[1].pu_intp_txpll = 1
        chip.PLL_F[1].reg_OWEN_phase_rotator = 1
        chip.PLL_F[1].reg_OW_phase_rotator = 0
        chip.PLL_F[1].reg_masterless_mode_disable = 1
        chip.PLL_F[1].reg_phase_rotator_flip = 0
        chip.PLL_F[1].reg_tx_rotator_disable = 0
        chip.PLL_F[1].reg_refclk_mux = 0
        chip.PLL_F[1].reg_phase_rotator_flip_tx = 0
        chip.PLL_F[1].reg_intp_speed = 1

        
        chip.MdioWr(0x981f, 0x0000)

        chip.MdioWr(0x9a00, 0x0084)
        chip.MdioWr(0x9a03, 0x0c49)  ### 0x0c41
        chip.MdioWr(0x9c00, 0x0084)
        chip.MdioWr(0x9c03, 0x0c49)
        
        #wregBits(0x94a0), [15,8], 0x83)
        
        chip.TX_DIG_TOP[4].Pattern_Mem=0 # line side lane 1
        chip.TX_DIG_TOP[4].Tx_pattern        = 1  # select func pattern 0x8320
        chip.TX_DIG_TOP[4].prbs_generator_en = 0
        chip.TX_DIG_TOP[4].loopback_en       = 0
        chip.TX_DIG_TOP[4].prbsen            = 0
        chip.TX_DIG_TOP[4].prbs_mode_sel     = 3
        
        tx_taps_p100(0,0,0,63,0,0,0, lane=1)
        print('line tx1 tap changed to 0,0,63,0,0')
    elif en == 0:
        chip.PLL_F[0].vrefvddintp_txpll=4
        chip.PLL_F[1].vrefvddintp_txpll=4
        for ln in range(2): # make sure div2 bypass for tx is 0 (line side)
            if chip.PLL_F[ln].bypass_div2pi_tx !=0:
                chip.PLL_F[ln].bypass_div2pi_tx = 0
                pll_n = chip.PLL_F[ln].pll_n_tx
                chip.PLL_F[ln].pll_n_tx = pll_n/2

        for ln in range(4): # make sure div2 bypass for tx is 0 (host side)
            if chip.PLL[ln].bypass_div2pi_tx !=0:
                chip.PLL[ln].bypass_div2pi_tx = 0
                pll_n = chip.PLL[ln].pll_n_tx
                chip.PLL[ln].pll_n_tx = pll_n/2

           
        if chip.TOPPLL[0].refoutdiv_n != 32:
            chip.TOPPLL[0].refoutdiv_n = 32
            
            for ln in range(2):  #further cut rate in half to account for top pll div
                chip.PLL_F[ln].pll_n_tx = chip.PLL_F[ln].pll_n_tx*2#pll_tx_sg50(17,27,lane=0)
                chip.ANA_TOP_REG[ln].pll_n = chip.ANA_TOP_REG[ln].pll_n*2
                chip.PLL_F[ln].BM_POFFDAC_tx = 0    #0
                chip.PLL_F[ln].BM_NOFFDAC_tx = 0    #0
                chip.PLL_F[ln].vipmp_tx      = 5    #5
                
                chip.PLL_F[ln].LPF_C2_SEL_tx = 0 #2
                chip.PLL_F[ln].LPF_C3_SEL_tx = 0 #0
                chip.PLL_F[ln].LPF_CZ_SEL_tx = 0 #1
                chip.PLL_F[ln].LPF_R2_SEL_tx = 0 #0
                chip.PLL_F[ln].LPF_RZ_SEL_tx = 1 #1
                
            

        
        chip.PLL_F[0].pu_intp_txpll = 1
        chip.PLL_F[0].reg_OWEN_phase_rotator = 1
        chip.PLL_F[0].reg_OW_phase_rotator = 0
        chip.PLL_F[0].reg_masterless_mode_disable = 1
        chip.PLL_F[0].reg_phase_rotator_flip = 0
        chip.PLL_F[0].reg_tx_rotator_disable = 0
        chip.PLL_F[0].reg_refclk_mux = 0
        chip.PLL_F[0].reg_phase_rotator_flip_tx = 0
        chip.PLL_F[0].reg_intp_speed = 1
  
        chip.ANA_TOP_REG[0].pu_intp = 1                 
        chip.RX_DIG_TOP[0].reg_lock_phase_flip = 0
        chip.RX_DIG_TOP[0].reg_spd_sel1 = 0             
        chip.RX_DIG_TOP[0].reg_spd_sel2 = 0             
        chip.RX_DIG_TOP[0].reg_freq_mup = 5             
        chip.RX_DIG_TOP[0].reg_freq_multiplier = 0      
        chip.RX_DIG_TOP[0].reg_freq_shift_sel = 4       
        
        chip.TX_DIG_TOP[5].Pattern_Mem=0 # line side lane 1
        chip.TX_DIG_TOP[5].Tx_pattern        = 1  # select  0xeb20
        chip.TX_DIG_TOP[5].prbs_generator_en = 1
        chip.TX_DIG_TOP[5].loopback_en       = 1
        chip.TX_DIG_TOP[5].prbsen            = 1
        chip.TX_DIG_TOP[5].prbs_mode_sel     = 3
        
        chip.MdioWr(0x9803, 0x002d)
        
        chip.PLL_F[1].pu_intp_txpll = 1
        chip.PLL_F[1].reg_OWEN_phase_rotator = 1
        chip.PLL_F[1].reg_OW_phase_rotator = 0
        chip.PLL_F[1].reg_masterless_mode_disable = 1
        chip.PLL_F[1].reg_phase_rotator_flip = 0
        chip.PLL_F[1].reg_tx_rotator_disable = 0
        chip.PLL_F[1].reg_refclk_mux = 0
        chip.PLL_F[1].reg_phase_rotator_flip_tx = 0
        chip.PLL_F[1].reg_intp_speed = 1

        
        chip.MdioWr(0x981f, 0x0000)

        chip.MdioWr(0x9a00, 0x0084)
        chip.MdioWr(0x9a03, 0x0c49)  ### 0x0c41
        chip.MdioWr(0x9c00, 0x0084)
        chip.MdioWr(0x9c03, 0x0c49)
        
        chip.TX_DIG_TOP[4].Pattern_Mem=0 # line side lane 1
        chip.TX_DIG_TOP[4].Tx_pattern        = 1  # select fixed pattern 0x2320
        chip.TX_DIG_TOP[4].prbs_generator_en = 1
        chip.TX_DIG_TOP[4].loopback_en       = 1
        chip.TX_DIG_TOP[4].prbsen            = 1
        chip.TX_DIG_TOP[4].prbs_mode_sel     = 3
        
        tx_taps_p100(0,0,-6,42,-4,0,0, lane=1)
        print('line tx1 tap changed to 0,-6,42,-4,0')
    else:
        print('set en = 0 or 1')
        



def blwc_adapt(en=0,lane=0):
    if en==0:
        chip.RXDSP_REG[lane].reg_blw_adapt_en = 0
        chip.RXDSP_REG[lane].reg_blw_adapt_mu = 0
    else:
        print('invalid use')
        
def blw_coe(val=None,lane=0):
    if val == None:
        val = chip.RXDSP_REG[lane].reg_blw_coe_rd
        return twos_to_int(val, 6)
    chip.RXDSP_REG[lane].reg_blw_coe_ow = int_to_twos(val, 6)
    chip.RXDSP_REG[lane].reg_blw_coe_owen = 1
    chip.RXDSP_REG[lane].reg_blw_coe_owen = 0
        
            
def bw_p100(kp = None, kf = None,lane=0):
    if kp == kf == None:
        return chip.RX_DIG_TOP[lane].reg_KP,  chip.RX_DIG_TOP[lane].reg_KF
    else:
        chip.RX_DIG_TOP[lane].reg_phase_fast_rotate = 0
        chip.RX_DIG_TOP[lane].reg_DTL_reload = 0
        chip.RX_DIG_TOP[lane].reg_ted_slope_decision = 1
        if kp != None:chip.RX_DIG_TOP[lane].reg_KP = kp
        if kf != None:chip.RX_DIG_TOP[lane].reg_KF = kf
            
def updn_mode_p100(en=None, flip=0, kth1=3, kth2=3, kth3=3,lane=0):
    chip.RX_DIG_TOP[lane].reg_clk_comp_flip = flip
    if (en==1): # timing updn mode 
        chip.RX_DIG_TOP[lane].reg_Ktheta1 = kth1
        chip.RX_DIG_TOP[lane].reg_Ktheta2 = kth2
        chip.RX_DIG_TOP[lane].reg_Ktheta3 = kth3
        chip.RX_DIG_TOP[lane].reg_theta1_update_mode = 1
        chip.RX_DIG_TOP[lane].reg_theta2_update_mode = 1
        chip.RX_DIG_TOP[lane].reg_theta3_update_mode = 1
    elif (en==0): # clk comp mode
        chip.RX_DIG_TOP[lane].reg_Ktheta1 = kth1
        chip.RX_DIG_TOP[lane].reg_Ktheta2 = kth2
        chip.RX_DIG_TOP[lane].reg_Ktheta3 = kth3
        chip.RX_DIG_TOP[lane].reg_theta1_update_mode = 0
        chip.RX_DIG_TOP[lane].reg_theta2_update_mode = 0
        chip.RX_DIG_TOP[lane].reg_theta3_update_mode = 0

    else:
        chip.RX_DIG_TOP[lane].reg_Ktheta1 = kth1
        chip.RX_DIG_TOP[lane].reg_Ktheta2 = kth2
        chip.RX_DIG_TOP[lane].reg_Ktheta3 = kth3

    theta1 = chip.RX_DIG_TOP[lane].reg_theta1_update_mode
    theta2 = chip.RX_DIG_TOP[lane].reg_theta2_update_mode
    theta3 = chip.RX_DIG_TOP[lane].reg_theta3_update_mode

    return [theta1, theta2, theta3]
            
def phase_rotate_p100(en = None,lane=0): 
    if (en == True):
        chip.RX_DIG_TOP[lane].reg_phase_fast_rotate = 1
    elif (en == False):
        chip.RX_DIG_TOP[lane].reg_phase_fast_rotate = 0
    return chip.RX_DIG_TOP[lane].reg_phase_fast_rotate
       
def blw_adapt(en=1, mu=1,lane=0):
    chip.RXDSP_REG[lane].reg_blw_adapt_en = en
    chip.RXDSP_REG[lane].reg_blw_adapt_mu = mu

def dfe_adapt(en=[1,1], mu=[1,1], per_phase = 1,lane=0):
    chip.RXDSP_REG[lane].reg_dfe_adapt_per_phase_mode = per_phase
    chip.RXDSP_REG[lane].reg_dfe_adapt_phase_en = 0xf
    chip.RXDSP_REG[lane].reg_dfe_adapt_f0_en = en[0]
    chip.RXDSP_REG[lane].reg_dfe_adapt_f1_en = en[1]
    chip.RXDSP_REG[lane].reg_dfe_adapt_f0_mu = mu[0]
    chip.RXDSP_REG[lane].reg_dfe_adapt_f1_mu = mu[1]
       
def ffe_adapt(en=[0xf, 0xff, 0xf], mu=1, pre1_mu=0, per_phase = 1,lane=0):
    chip.RXDSP_REG[lane].reg_ffe_adapt_per_phase_mode = per_phase
    chip.RXDSP_REG[lane].reg_ffe_adapt_phase_en = 0xf
    chip.RXDSP_REG[lane].reg_ffe_adapt_pre_en = en[0]
    chip.RXDSP_REG[lane].reg_ffe_adapt_pst_en = en[1]
    chip.RXDSP_REG[lane].reg_ffe_adapt_flt_en = en[2]
    chip.RXDSP_REG[lane].reg_ffe_adapt_mu = mu
    chip.RXDSP_REG[lane].reg_ffe_adapt_pre1_mu = pre1_mu

def dfe_lms_p100(cm1_en=0,en=0,lane=0):
    if en == 1:
        blw_adapt(1,lane=lane) 
        dfe_adapt([1,0], mu=[1,1], per_phase = 1,lane=lane)
        ffe_adapt([0xf,0xff,0xf], mu=1, pre1_mu=cm1_en, per_phase = 1,lane=lane)
    else:
        blw_adapt(0,lane=lane)
        dfe_adapt([0,0], mu=[1,1], per_phase = 0,lane=lane)
        ffe_adapt([0,0,0], mu=1, pre1_mu=0, per_phase = 0,lane=lane)
            
def adc_cal_p100(lane=0,print_en=False):
    chip.ANA_TOP_REG[lane].acal_clkb_en = 1
    chip.ANA_TOP_REG[lane].acal_clkb_sel = 0 

    storage = []
    
    chip.RX_DIG_TOP[lane].rg_adc_cal_wait_sel_s = 5
    chip.RX_DIG_TOP[lane].cal_match_limit = 0x40
    chip.RX_DIG_TOP[lane].cal_search_limit = 0x7f
    chip.RX_DIG_TOP[lane].rg_init_calp =0x40
    
    #chip.RX_DIG_TOP[lane].rg_adc_reg4_s = 0 ## xiaofan said 'bypass this bit'
    chip.RX_DIG_TOP[lane].comparator_start = 0
    chip.RX_DIG_TOP[lane].comparator_start = 1
    
    time1=time.time()
    time2=time.time()
    while (chip.RX_DIG_TOP[lane].done_c==0):
        time2=time.time()
        if (time2-time1)>5:
            print('adc cal timeout...')
            return False
    time.sleep(1) # temp until new done bit found AMN
    result = {}
    for row in range(1,48):
        result[row] = [0]*8
        for s in range(2): # 0 left, 1 right
            for n in range(2): # 1 h, 0 i
                org = chip.RX_DIG_TOP[lane].rg_adc_reg1_s
                data = (org & 0x7d80)+((s&1)<<6)+((n&1)<<9)+(row & 0x3f)
                storage.append(data)
                chip.RX_DIG_TOP[lane].rg_adc_reg1_s = data#(org & 0xfd80)+((s<<6)&1)+((n<<9)&1)+(row & 0x3f)
                read_data = chip.RX_DIG_TOP[lane].arr_reg3_read_data_c
                caln = read_data & 0x7f
                calp = (read_data>>8)&0x7f
                #if caln>0x1f: caln = caln - 0x40
                #if calp>0x1f: calp = calp - 0x40
                #result[row][s*2+n*2]   = calp
                #result[row][(s*2+n*2+1] = caln

                if (pri_en):print('s%d - n%d (%4d,%4d) row%d'%(s,n,calp,caln,row))
    return storage
    
def prbs_checker_pu_p100(en=1,lane=0):
    chip.RX_DIG_TOP[lane].prbs_sync_checker_pu=en
    time.sleep(0.1)
            
def prbs_lock_p100(N=100, lane=0):
    prbs_checker_pu_p100(en=1,lane=lane)
    n=0
    for i in range(N):
        n += chip.RX_DIG_TOP[lane].prbs_sync
    prbs_checker_pu_p100(en=0,lane=lane)
    return n/float(N)
    
def dump_dco_output_p100(lane=0):
    chip.RX_DIG_TOP[lane].reg_fec_512_sel = 1
    chip.Debug_sram_reg[lane].fec_clk_sel = 1
    chip.ANA_TOP_REG[lane].fec_clkb_en = 1
    srm_clear_sram(1,lane=lane)
    time.sleep(gRegclk*10)
    srm_clear_sram(0,lane=lane)
    srm_source_sel(1,lane=lane)
    srm_dsp_dump_trigger(1,lane=lane)
    time.sleep(gRegclk*50)
    srm_dsp_dump_trigger(0,lane=lane)
    time.sleep(gRegclk*10)
            
def regbus_readout(pri_en=False,lane=0):
    chip.Debug_sram_reg[lane].fec_clk_sel = 1
    chip.Debug_sram_reg[lane].mem2_data_sel = 0
    chip.Debug_sram_reg[lane].dsp_cfg = 0x4001
    chip.Debug_sram_reg[lane].read_sel = 20; mem1_last_addr = chip.Debug_sram_reg[lane].read_data
    chip.Debug_sram_reg[lane].read_sel = 21; mem2_last_addr = chip.Debug_sram_reg[lane].read_data
    chip.Debug_sram_reg[lane].dsp_cfg = 0x0000
    
    #print 'mem1 last addr',mem1_last_addr
    #print 'mem2 last addr',mem2_last_addr

    mem1_data = np.array([[0]]*128) * np.array([0]*16)
    mem2_data = np.array([[0]]*128) * np.array([0]*16)

    for i in range(128):  
        for m in range(8):
            chip.Debug_sram_reg[lane].mem1_raddr = ((mem1_last_addr+i+1)%128 << 3) + m
            chip.Debug_sram_reg[lane].mem2_raddr = ((mem2_last_addr+i+1)%128 << 3) + m

            chip.Debug_sram_reg[lane].read_sel =  8; mem1_rdata_l = chip.Debug_sram_reg[lane].read_data
            chip.Debug_sram_reg[lane].read_sel =  9; mem1_rdata_h = chip.Debug_sram_reg[lane].read_data
            chip.Debug_sram_reg[lane].read_sel = 10; mem2_rdata_l = chip.Debug_sram_reg[lane].read_data
            chip.Debug_sram_reg[lane].read_sel = 11; mem2_rdata_h = chip.Debug_sram_reg[lane].read_data

            mem1_data[127-i][15-m*2] = mem1_rdata_l
            mem1_data[127-i][14-m*2] = mem1_rdata_h
            mem2_data[127-i][15-m*2] = mem2_rdata_l
            mem2_data[127-i][14-m*2] = mem2_rdata_h

    if (pri_en): print_sram(mem=[mem1_data,mem2_data])
    return [mem1_data,mem2_data]
            
gRegclk = 1e-9
def init_adc_dump_p100(mu=[13,8,8,13],print_en=False,lane=0):
    #rx_prbs_mode_p100(1,6,lane=lane)
    dfe_nonlinear_mode_p100(en=0,lane=lane)#chip.RXDSP_REG[lane].reg_dfe_nl_mode = 0
    dfe_p100(val0=67,val1=7,lane=lane)
    blwc_adapt(0,lane=lane)
    blw_coe(val=0,lane=lane)
    bw_p100(kp=0,kf=0,lane=lane)
    #chip.ANA_TOP_REG[lane].vadcsw = 11
    dac_p100(12,lane=lane) #adc scale; like dac
    rx_msblsb_p100(en=0,lane=lane)
    updn_mode_p100(en=0, kth1=1, kth2=1, kth3=1,lane=lane)
    phase_rotate_p100(en=0,lane=lane)
    #ffe_adapt_p100(en=0,lane=lane)
    dfe_lms_p100(en=0,lane=lane)
    adc_cal_p100(lane=lane)
    print('prbs lock status: ',prbs_lock_p100(lane=lane))
    bw_p100(kp=7,kf=1,lane=lane)
    print('Test 1')
    time.sleep(1)
    print('prbs lock status after kp7kf1: ', prbs_lock_p100(lane=lane)) 

def srm_source_sel(val=None,lane=0):
    # overwrtie val to bits [15,14]
    bits = [15,14]
    cfg_org = chip.Debug_sram_reg[lane].dsp_cfg
    if val!=None: 
        cfg = (cfg_org&(0xffff-((2**(bits[0]-bits[-1]+1)-1)<<bits[-1])))+(val<<bits[-1])
        chip.Debug_sram_reg[lane].dsp_cfg=cfg
    return (chip.Debug_sram_reg[lane].dsp_cfg>>bits[-1])&(2**(bits[0]-bits[-1]+1)-1)
    
def srm_clear_sram(val=None,lane=0):
    bits = [2]
    cfg_org = chip.Debug_sram_reg[lane].dsp_cfg
    if val!=None: 
        cfg = (cfg_org&(0xffff-((2**(bits[0]-bits[-1]+1)-1)<<bits[-1])))+(val<<bits[-1])
        chip.Debug_sram_reg[lane].dsp_cfg=cfg
    return (chip.Debug_sram_reg[lane].dsp_cfg>>bits[-1])&(2**(bits[0]-bits[-1]+1)-1)
    
def srm_dsp_dump_trigger(val=None,lane=0):
    bits = [0]
    cfg_org = chip.Debug_sram_reg[lane].dsp_cfg
    if val!=None: 
        cfg = (cfg_org&(0xffff-((2**(bits[0]-bits[-1]+1)-1)<<bits[-1])))+(val<<bits[-1])
        chip.Debug_sram_reg[lane].dsp_cfg=cfg
    return (chip.Debug_sram_reg[lane].dsp_cfg>>bits[-1])&(2**(bits[0]-bits[-1]+1)-1)
    
def dump_adc_output_p100(lane=0):
    chip.RX_DIG_TOP[lane].reg_fec_512_sel = 0
    chip.Debug_sram_reg[lane].fec_clk_sel = 1
    srm_source_sel(1,lane=lane)
    chip.ANA_TOP_REG[lane].fec_clkb_en = 1
    srm_clear_sram(1,lane=lane)
    time.sleep(gRegclk*10)
    srm_clear_sram(0,lane=lane)
    srm_dsp_dump_trigger(1,lane=lane)
    time.sleep(gRegclk*50)
    srm_dsp_dump_trigger(0,lane=lane)
    time.sleep(gRegclk*10)
def dump_sram_p100(lane=0,f='str',bits=6):
    '''
    bits: serdes signal format. could be 6 bits or 8 bits.
    '''
    data = regbus_readout(lane=lane)
    log = []
    phase = []
    g = open('SramDumpData_%dbits_%s.txt'%(bits,f),'w')
    for i in range(128):
        tmp_h=int(0) ; tmp_l=int(0)
        for j in range(16):
            tmp_l += int(data[0][127-i][15-j]) << (j*16)
            tmp_h += int(data[1][127-i][15-j]) << (j*16) 
        tmp = [0]*64
        
        for j in range(32):
            tmp[j]    = (tmp_l>>(j*bits)) & (2**bits-1)
            tmp[j+32] = (tmp_h>>(j*bits)) & (2**bits-1)
        for j in tmp:
            if j>(2**(bits-1)-1):j=j-(2**bits)
            print(j, file=g)
            log.append(j)
        phs = data[1][127-i][3] & 0xff
        phase.append(phs)
    g.close()
    h = open('SramDumpData_%dbits_%s_phase.txt'%(bits,f),'w')
    for i in phase:
        print(i, file=h)
    h.close()
    return [data,log,phase]

def draw(f='txt'):
    y=np.loadtxt(f) 
    numPts = 100
    x = list(range(len(y)))
    ax1=plt.plot(x[:numPts],y[:numPts])
    plt.show()
    
def dump_sram_image_p100(bits=6,lane=0):

    if bits==6:
        dump_adc_output_p100(lane=0)
        print(dump_sram_p100(lane=0,bits=6)[0])
        draw(f='SramDumpData_6bits_str.txt')
    elif bits==8:
        dump_dco_output_p100(lane=0)
        print(dump_sram_p100(lane=0,bits=8)[0])
        draw(f='SramDumpData_8bits_str.txt')

def adc_dump(lane=0):
    #raw_input('Use prbs31 pattern; hit enter to continue')
    #soft_reset()
    #load_setup(init_file)
    #init_adc_dump_p100(lane=lane)
    #raw_input('Use desired pattern; hit enter to continue')
    dump_sram_image_p100(bits=6,lane=lane)
    chip.ANA_TOP_REG[lane].fec_clkb_en=0
    
def fifo_tx(side = 0):
    ''' side = 0 means fec_A Line side, 
        side = 1 means fec_B Host side,
        return fifo_cur, fifo_min, fifo_max'''
    if type(side) == str:
        if side == 'a': side = 0
        elif side == 'b': side = 1
        else:
            print("Wrong side...")        
    return rregBits(0x409c+side*0x100, [10,0]), rregBits(0x409d+side*0x100, [10,0]), rregBits(0x409e+side*0x100, [10,0])
    
def fifo_rx(side = 0):
    ''' side = 0 means fec_A Line side, 
        side = 1 means fec_B Host side,
        return fifo_cur, fifo_min, fifo_max'''
    if type(side) == str:
        if side == 'a': side = 0
        elif side == 'b': side = 1
        else:
            print("Wrong side...")
    return rregBits(0x409f+side*0x100, [10,0]), rregBits(0x40a0+side*0x100, [10,0]), rregBits(0x40a1+side*0x100, [10,0])

    
    
def fec_lock(print_en=True):
    fail=False
    if rregBits(0x9820,[7]) == 1: # KR is enabled
        flag_a = ['']*7
        flag_b = ['']*7
        am, aligned = fec_am(side = 1)
        rx_fifo_cur, rx_fifo_min, rx_fifo_max = fifo_rx(side = 1)
        tx_fifo_cur, tx_fifo_min, tx_fifo_max = fifo_tx(side = 0)
        err_pre, err_post = fec_err(side = 1)        
        if am != 0xf: flag_b[0] = '*';fail=True
        if aligned != 1: flag_b[1] = '*';fail=True
        if rx_fifo_cur == 0 or rx_fifo_cur == 0x500: flag_b[2] = '*';fail=True
        if rx_fifo_min == 0 or rx_fifo_min == 0x500: flag_b[3] = '*';fail=True
        if rx_fifo_max == 0 or rx_fifo_max == 0x500: flag_b[4] = '*';fail=True
        if err_post != 0: flag_b[6] = '*';fail=True
        if tx_fifo_cur == 0 or tx_fifo_cur == 0x500: flag_a[2] = '*';fail=True
        if tx_fifo_min == 0 or tx_fifo_min == 0x500: flag_a[3] = '*';fail=True
        if tx_fifo_max == 0 or tx_fifo_max == 0x500: flag_a[4] = '*';fail=True
        if(print_en):
            print("|  |{:^20}|{:^20}|  |".format('FEC_B', 'FEC_A'))
            print("|{:47}|".format('-'*47))
            print("|  |AM {:>16}{:1}|AM {:>16}{:1}|  |".format(hex(am), flag_b[0], '--', flag_a[0]))
            print("|  |Lock {:>14}{:1}|Lock {:>14}{:1}|  |".format(hex(aligned), flag_b[1], '--', flag_a[1]))
            print("|RX|FIFO cur {:>10}{:1}|FIFO cur {:>10}{:1}|TX|".format(rx_fifo_cur, flag_b[2], tx_fifo_cur, flag_a[2]))
            print("|  |FIFO min {:>10}{:1}|FIFO min {:>10}{:1}|  |".format(rx_fifo_min, flag_b[3], tx_fifo_min, flag_a[3]))
            print("|  |FIFO max {:>10}{:1}|FIFO max {:>10}{:1}|  |".format(rx_fifo_max, flag_b[4], tx_fifo_max, flag_a[4]))
            print("|  |Total err {:>9}{:1}|Total err {:>9}{:1}|  |".format(err_pre, flag_b[5], '--', flag_a[5]))
            print("|  |Uncor err {:>9}{:1}|Uncor err {:>9}{:1}|  |".format(err_post, flag_b[6], '--', flag_a[6]))
            print("|{:47}|".format('-'*47))
        flag_a = ['']*7
        flag_b = ['']*7
        am, aligned = fec_am(side = 0)
        rx_fifo_cur, rx_fifo_min, rx_fifo_max = fifo_rx(side = 0)
        tx_fifo_cur, tx_fifo_min, tx_fifo_max = fifo_tx(side = 1)
        err_pre, err_post = fec_err(side = 0)
        
        if am != 0xf: flag_a[0] = '*'
        if aligned != 1: flag_a[1] = '*'
        if rx_fifo_cur == 0 or rx_fifo_cur == 0x500: flag_a[2] = '*'
        if rx_fifo_min == 0 or rx_fifo_min == 0x500: flag_a[3] = '*'
        if rx_fifo_max == 0 or rx_fifo_max == 0x500: flag_a[4] = '*'
        if err_post != 0: flag_a[6] = '*'
        if tx_fifo_cur == 0 or tx_fifo_cur == 0x500: flag_b[2] = '*'
        if tx_fifo_min == 0 or tx_fifo_min == 0x500: flag_b[3] = '*'
        if tx_fifo_max == 0 or tx_fifo_max == 0x500: flag_b[4] = '*' 
        if(print_en):
            print("|  |AM {:>16}{:1}|AM {:>16}{:1}|  |".format('--', flag_b[0], hex(am), flag_a[0]))
            print("|  |Lock {:>14}{:1}|Lock {:>14}{:1}|  |".format('--', flag_b[1], hex(aligned), flag_a[1]))
            print("|TX|FIFO cur {:>10}{:1}|FIFO cur {:>10}{:1}|RX|".format(tx_fifo_cur, flag_b[2], rx_fifo_cur, flag_a[2]))
            print("|  |FIFO min {:>10}{:1}|FIFO min {:>10}{:1}|  |".format(tx_fifo_min, flag_b[3], rx_fifo_min, flag_a[3]))
            print("|  |FIFO max {:>10}{:1}|FIFO max {:>10}{:1}|  |".format(tx_fifo_max, flag_b[4], rx_fifo_max, flag_a[4]))
            print("|  |Total err {:>9}{:1}|Total err {:>9}{:1}|  |".format('--', flag_b[5], err_pre, flag_a[5]))
            print("|  |Uncor err {:>9}{:1}|Uncor err {:>9}{:1}|  |".format('--', flag_b[6], err_post, flag_a[6]))
            print("|{:47}|".format('-'*47))

    else:
        flag = ['']*13
        block_lock_tx = hex((rregBits(0x4419, [11,0])<<8) + rregBits(0x4418, [7,0]))
        am_lock_tx = hex((rregBits(0x441b, [11,0])<<8) + rregBits(0x441a, [7,0]))
        pcs_lock = rregBits(0x42c9,[15])
        am, aligned = fec_am(side = 0)
        rx_fifo_cur, rx_fifo_min, rx_fifo_max = fifo_rx(side = 0)
        tx_fifo_cur, tx_fifo_min, tx_fifo_max = fifo_tx(side = 0)
        err_pre, err_post = fec_err(side = 0)
        if block_lock_tx != '0xfffff': flag[0] = '*';fail=True
        if am_lock_tx != '0xfffff': flag[1] = '*';fail=True
        if pcs_lock != 1: flag[2] = '*';fail=True
        if am != 0xf: flag[3] = '*';fail=True
        if aligned != 1: flag[4] = '*';fail=True
        if rx_fifo_cur == 0 or rx_fifo_cur == 0x500: flag[5] = '*';fail=True
        if rx_fifo_min == 0 or rx_fifo_min == 0x500: flag[6] = '*';fail=True
        if rx_fifo_max == 0 or rx_fifo_max == 0x500: flag[7] = '*';fail=True
        if tx_fifo_cur == 0 or tx_fifo_cur == 0x500: flag[8] = '*';fail=True
        if tx_fifo_min == 0 or tx_fifo_min == 0x500: flag[9] = '*';fail=True
        if tx_fifo_max == 0 or tx_fifo_max == 0x500: flag[10] = '*';fail=True
        if err_post != 0: flag[12] = '*';fail=True

        if(print_en):
            print("|  |{:^20}|  |".format('FEC_A'))
            print("|{:26}|".format('-'*26))
            print("|  |Block {:>13}{:1}|  |".format(block_lock_tx, flag[0]))
            print("|  |AM {:>16}{:1}|  |".format(am_lock_tx, flag[1]))
            print("|  |PCS {:>15}{:1}|  |".format(pcs_lock, flag[2]))
            print("|  |FIFO cur {:>10}{:1}|TX|".format(tx_fifo_cur, flag[8]))
            print("|  |FIFO min {:>10}{:1}|  |".format(tx_fifo_min, flag[9]))
            print("|  |FIFO max {:>10}{:1}|  |".format(tx_fifo_max, flag[10]))
            print("|  |Total err {:>9}{:1}|  |".format('--', ''))
            print("|  |Uncor err {:>9}{:1}|  |".format('--', ''))
            print("|{:26}|".format('-'*26))
            print("|  |AM {:>16}{:1}|  |".format(hex(am), flag[3]))
            print("|  |Lock {:>14}{:1}|  |".format(hex(aligned), flag[4]))
            print("|  |FIFO cur {:>10}{:1}|RX|".format(rx_fifo_cur, flag[5]))
            print("|  |FIFO min {:>10}{:1}|  |".format(rx_fifo_min, flag[6]))
            print("|  |FIFO max {:>10}{:1}|  |".format(rx_fifo_max, flag[7]))
            print("|  |Total err {:>9}{:1}|  |".format(err_pre, flag[11]))
            print("|  |Uncor err {:>9}{:1}|  |".format(err_post, flag[12]))
            print("|{:26}|".format('-'*26))
    return not(fail)
        
def fec_am(side = 0):
    return rregBits(0x42c9+side*0x100, [11,8]), rregBits(0x42c9+side*0x100, [14])
    
def fec_reset_tx(side = 0):
    ''' side = 0 means fec_A Line side, 
        side = 1 means fec_B Host side '''    
    if type(side) == str:
        if side == 'a': side = 0
        elif side == 'b': side = 1
        else:
            print("Wrong side...")
    wregBits(0x4080+side*0x100, [11,10], 0x3)
    wregBits(0x4080+side*0x100, [11,10], 0x2)

def fec_reset_rx(side = 0):
    ''' side = 0 means fec_A Line side, 
        side = 1 means fec_B Host side '''
    if type(side) == str:
        if side == 'a': side = 0
        elif side == 'b': side = 1
        else:
            print("Wrong side...")
    wregBits(0x4080+side*0x100, [9,8], 0x3)
    wregBits(0x4080+side*0x100, [9,8], 0x2)
    
def fec_err(side = 0):
    ''' side = 0 means fec_A Line side, 
        side = 1 means fec_B Host side,
        return corrected error, uncorrected error'''
    if type(side) == str:
        if side == 'a': side = 0
        elif side == 'b': side = 1
        else:
            print("Wrong side...")
    correctable_err_cnt = (rreg(0x42cb+side*0x100)<<16) + rreg(0x42ca+side*0x100)
    uncorrectable_err_cnt = (rreg(0x42cd+side*0x100)<<16) + rreg(0x42cc+side*0x100)
    return correctable_err_cnt, uncorrectable_err_cnt


def ber_postFECstats(hfilename="hist_file.txt", t = 1, flag = False,print_en=True): 
    #if gFW:   #( Remove temporarily )
    #    # if firmware loaded, check if it is prbs mode, check if the ready bit set
    #    start = time.time()
    #    while time.time() < start + 5:
    #        if rregBits(0x9811,[14]) == 1:
    #            break
    #    if rregBits(0x9811,[14]) != 1:
    #        print "Not ready"
    #        return
    R42c9 = rreg(0x42c9)
    if(print_en):print('AM Status R42c9 = %04x'% (R42c9))
    wregBits(0x4063, [0], 1) # clear error counter
    wregBits(0x4063, [0], 0)
    wregBits(0x4063, [1], 0) # unfreeze the counter
    time.sleep(t)
    wregBits(0x4063, [1], 1) # freeze the counter
    berList = []
    for i in range(1,17):
        wregBits(0x4060, [4,0], i) # select bin
        err_cnt = (rreg(0x4062)<<16) + rreg(0x4061)
        if i == 0:
            wregBits(0x4060, [4,0], i+17)
            err_cnt += (rreg(0x4061)<<32)
        ber = err_cnt / (106.25E9) / t
        berList.append(ber)
        R42cc = rreg(0x42cc)                                   # Read R42cc, R42cd % uncorr CW
        R42cd = rreg(0x42cd)
        if(print_en):
            print("%2d, %d, %12d, %4d, %.2E"% (i, t, err_cnt, R42cd*65536+R42cc, ber)) 
        log=open(hfilename,'a')
        log.write("%2d, %d, %12d, %4d, %.2E\n"% (i, t, err_cnt, R42cd*65536+R42cc, ber) )
        log.close()
    wregBits(0x4063, [1], 0) # unfreeze the counter 
    if flag:
        return berList
    
def startFECstats(): # start FEC start 
    global gTimer
    R42c9 = rreg(0x42c9)
    print('AM Status R42c9 = %04x'% (R42c9))
    wregBits(0x4063, [0], 1) # clear error counter
    wregBits(0x4063, [0], 0)
    wregBits(0x4063, [1], 0) # unfreeze the counter
    gTimer = time.time()
    print('FEC stats counter starts at %s'%time.strftime('%d_%b_%Y_%H_%M_%S'))

def endFECstats(hfilename="hist_file.txt"):  # end FEC gathering
    global gTimer
    t = time.time() - gTimer
    print('FEC stats counter ends at %s'%time.strftime('%d_%b_%Y_%H_%M_%S'))
    wregBits(0x4063, [1], 1) # freeze the counter
    for i in range(1,17):
        wregBits(0x4060, [4,0], i) # select bin
        err_cnt = (rreg(0x4062)<<16) + rreg(0x4061)
        if i == 0:
            wregBits(0x4060, [4,0], i+17)
            err_cnt += (rreg(0x4061)<<32)
        ber = err_cnt / (106.25E9) / t
        R42cc = rreg(0x42cc)                                   # Read R42cc, R42cd % uncorr CW
        R42cd = rreg(0x42cd)
        print("%2d, %d, %12d, %4d, %.2E"% (i, t, err_cnt, R42cd*65536+R42cc, ber)) 
        log=open(hfilename,'a')
        log.write("%2d, %d, %12d, %4d, %.2E\n"% (i, t, err_cnt, R42cd*65536+R42cc, ber) )
        log.close()
    wregBits(0x4063, [1], 0) # unfreeze the counter    
        
    
def fec_dr1_ber(t = 1, bin = 1, print_en = True):
    if bin < 1:
        print("Wrong bin number...")
        return
    #if gFW:  #( Remove temporarily )
    #    # if firmware loaded, check if it is prbs mode, check if the ready bit set
    #    start = time.time()
    #    while time.time() < start + 5:
    #        if rregBits(0x9811,[14]) == 1:
    #            break
    #    if rregBits(0x9811,[14]) != 1:
    #        print "Not ready"
    #        return
    R42c9 = rreg(0x42c9)
    if print_en: print('AM Status R42c9 = %04x'% (R42c9))
    wregBits(0x4063, [0], 1) # clear error counter
    wregBits(0x4063, [0], 0)
    wregBits(0x4063, [1], 0) # unfreeze the counter
    wregBits(0x4063, [4], 0) # disable clkgating
    time.sleep(t)
    wregBits(0x4063, [1], 1) # freeze the counter
    wregBits(0x4060, [4,0], bin) # select bin
    sym_err_cnt = (rreg(0x4062)<<16) + rreg(0x4061)
    bit_err_cnt = (rreg(0x407f)<<32) + (rreg(0x407e)<<16) + rreg(0x407d)
    R42cc = rreg(0x42cc)                                   # Read R42cc, R42cd % uncorr CW
    R42cd = rreg(0x42cd)
    correctable_err_cnt = (rreg(0x42cb)<<16) + rreg(0x42ca)
    wregBits(0x4063, [1], 0) # unfreeze the counter   
    uncorrectable_err_cnt = R42cd*65536+R42cc
    ber = sym_err_cnt / (106.25E9) / t
    if print_en:
        print("{:^8}|{:>10}|{:>10}|{:>10}|{:>10}".format('BER', 'Symbol Err', 'Bit Err', 'Cor Err', 'Uncor Err'))
        print("{:^.2E}|{:>10}|{:>10}|{:>10}|{:>10}".format(ber, sym_err_cnt, bit_err_cnt, correctable_err_cnt, uncorrectable_err_cnt))
    return ber, sym_err_cnt, bit_err_cnt, correctable_err_cnt, uncorrectable_err_cnt
    
def ber_mission(loop = 1, t = 1, bin = 1):
    chip.ANA_TOP_REG[0].fec_clkb_en=1
    time.sleep(0.1)
    for i in range(loop):
        data = fec_dr1_ber(t,bin,False)[0]    
        #print 'BER: %.2E'%data
    chip.ANA_TOP_REG[0].fec_clkb_en=0
        
    return data
    
def hist(lane=0,delay=10,i=[0,1,2,3],check=True):
    '''
    check: if check data linearity.
    '''


    FEC_BASE_ADDR = [0x8900,0x8B00,0x8D00,0x8F00]


    def setup(err_type, T =2,M=10,N=5440,lane=0):
        #err_type: tei ctrl teo ctrl
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x9, 0x6202) #set PRBS mode: force reload
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x8, (chip.MdioRd(FEC_BASE_ADDR[lane]+0x8) | 0x0018)) #set PRBS mode:PRBS31
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x0, ((chip.MdioRd(FEC_BASE_ADDR[lane]+0x0)&0xFFF0) | M))  #set M = 10
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x4, N) #set N = 5440
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x5, (chip.MdioRd(FEC_BASE_ADDR[lane]+0x5) & 0xf007) | ((T<<7)+(T<<3))) #set T = 2
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x1, 0x000b) #reset FEC_counter
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x1, 0x0003) #release the reset 
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xc, err_type) #set TEO error type
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xb, err_type) #set TEi error type
   

    def read_histogram(i=[0,1,2,3],delay=30,err_type=2,ll=15,M=10,N=5440,lane=0):
        result={}
        for ii in i:
            print('Group%d ......  0.0%%'%ii, end=' ')
            read_histogram1(ii, err_type, T,M,N, lane)
            for i in range(delay):
                time.sleep(1)
                print('\b\b\b\b\b\b\b%5.1f%%'%(float(i+1)/float(delay)*100), end=' ')
            result[ii]=read_histogram2(ii, err_type,T,M,N,lane)
            #print result[ii]=read_histogram2(ii, err_type,T,M,N,lane)
        return result

    def read_histogram1(i=0,err_type=0,T=15,M=10,N=5440, lane=0):
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x5, (chip.MdioRd(FEC_BASE_ADDR[lane]+0x5) | 0x1000)) #reset Histogram
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x5, (chip.MdioRd(FEC_BASE_ADDR[lane]+0x5) & 0xefff)) #cleare the reset
            
        chip.MdioWr(FEC_BASE_ADDR[lane]+0x5, (chip.MdioRd(FEC_BASE_ADDR[lane]+0x5) & 0xfff8) | (i&0x7))#select which group of histogram to read
        setup(err_type, T,M,N,lane=lane)# setup the FEC

    def read_histogram2(i=0,err_type=0,T=15,M=10,N=5440,lane=0):
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,12 ) #set reading data of histogram 0 low 16 bit
        hisg0_l = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,13 ) #set reading data of histogram 0 high 16 bit
        hisg0_h = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        hisg0 = hisg0_h*65536+hisg0_l #combinate the data
    
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,14 ) #set reading data of histogram 1 low 16 bit
        hisg1_l = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,15 ) #set reading data of histogram 1 high 16 bit
        hisg1_h = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        hisg1 = hisg1_h*65536+hisg1_l #combinate the data
    
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,16 ) #set reading data of histogram 2 low 16 bit
        hisg2_l = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,17 ) #set reading data of histogram 2 high 16 bit
        hisg2_h = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        hisg2 = hisg2_h*65536+hisg2_l #combinate the data
    
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,18 ) #set reading data of histogram 3 low 16 bit
        hisg3_l = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        chip.MdioWr(FEC_BASE_ADDR[lane]+0xD,19 ) #set reading data of histogram 3 high 16 bit
        hisg3_h = chip.MdioRd(FEC_BASE_ADDR[lane]+0x7)#read data
        hisg3 = hisg3_h*65536+hisg3_l #combinate the data
    
        #print ':histogram sei>=%d: %d' %(i*4  ,hisg0)
        #print ':histogram sei>=%d: %d' %(i*4+1,hisg1)
        #print ':histogram sei>=%d: %d' %(i*4+2,hisg2)
        #print ':histogram sei>=%d: %d' %(i*4+3,hisg3)
        
        return [hisg0, hisg1, hisg2, hisg3]

    def fec_histogram(i=[0,1,2,3],delay=30,err_type=0,T=15,M=10,N=5440,lane=0):
        if type(lane)==int:
            lanes = [lane]
        elif type(lane)==list:
            lanes = lane
        else:
            lanes = [0]
        result={}
        for ln in lanes:
            result[ln]={}
        for ii in i:
            print('Group%d ...  0.0%%'%ii, end=' ')
            for ln in lanes:
                read_histogram1(ii, err_type, T,M,N, ln)
            for i in range(delay):
                time.sleep(1)
                print('\b\b\b\b\b\b\b%5.1f%%'%(float(i+1)/float(delay)*100), end=' ')
    
            for ln in lanes:
                result[ln][ii]=read_histogram2(ii, err_type,T,M,N,ln)
        return result   

    ########################################################################
    ########################################################################
    '''
    separate flow to 3 steps.
    1. histogram module init
    2. histogram result collection
    3. analysis and print results
    '''
    def fec_histogram_pre(i=[0,1,2,3],err_type=0,T=15,M=10,N=5440,lane=0):
        if type(lane)==int:
            lanes = [lane]
        elif type(lane)==list:
            lanes = lane
        else:
            lanes = [0]
        
        result={}
        for ln in lanes:
            result[ln]={}
        for ii in i:
            for ln in lanes:
                read_histogram1(ii, err_type, T,M,N, ln)
    
    def fec_histogram_post(i=[0,1,2,3],err_type=0,T=15,M=10,N=5440,lane=0):
        if type(lane)==int:
            lanes = [lane]
        elif type(lane)==list:
            lanes = lane
        else:
            lanes = [0]
    
        result={}
        for ln in lanes:
            result[ln]={}
        for ii in i:
            for ln in lanes:
                result[ln][ii]=read_histogram2(ii, err_type, T,M,N, ln)
        return result
    
    def fec_histogram_print(data={},ref=None,delay=500,title=True):
        '''
        the 'data' here should be 'fec_histogram_post()' result.
        sys: 0 - delay time.
            1 - enable print title.
            2 - print result.
        '''
        lanes = list(data.keys())
        i = list(data[lanes[0]].keys())
    
        lanes.sort()
        i.sort()
    
        lanes_class = { 0:'A0', 1:'A1', 2:'A2', 3:'A3', 4:'A4', 5:'A5', 6:'A6', 7:'A7',
                        8:'B0', 9:'B1',10:'B2',11:'B3',12:'B4',13:'B5',14:'B6',15:'B7'}
    
        if (title):
            print('\n>>>> fec histogram result for %ds (by hex):'%(delay), end=' ')  
            print('\n>>>>  Lane No.     ', end=' ')
            for n in lanes:
                print('%8s,'%lanes_class[n], end=' ')
    
        for ii in i: 
            for sei in range(4):
                if not(ii==sei==0):print('\nhistogram sei>=%2d: '%(ii*4+sei), end=' ') 
                for ln in lanes:
                    if (sei == ii == 0):ref = float(data[ln][0][0])
                    if not(ii==sei==0):print('%d,%.2e,'%(data[ln][ii][sei],data[ln][ii][sei]/ref/5440.0), end=' ')
                    #print '%.2e,'%(data[ln][ii][sei]/ref),
        return ref


    def fec_histogram_check(hist={},delay=500,pri_en=True):
        lanes = list(hist.keys())
        i = list(hist[lanes[0]].keys())
        lanes.sort()
        i.sort()
        
        result = {}
        for ln in lanes:
            x=[]
            y=[]
            v=[]
            for ii in i:
                for sei in range(4):
                    if hist[ln][ii][sei]!=0:
                        x.append(ii*4+sei)
                        v.append(hist[ln][ii][sei])
            
            for vv in v:
                y.append(math.log(vv*5440/float(53.125*(10**6)*delay),10))
    
            if len(x)<=2:
                result[ln]=-99.9
            else:
                z= np.polyfit(x,y,1)
                post15 = 15*float(z[0])+z[1]
                result[ln]= post15
    
        if (pri_en):
            print('\nhist golden bench: ', end=' ') 
            for ln in lanes:
                print('%8.1f,'%result[ln], end=' ')
    
        return result
    chip.MdioWr(0x8800,0x8000)
    chip.MdioWr(0x8a00,0x8000)
    chip.MdioWr(0x8c00,0x8000)
    chip.MdioWr(0x8e00,0x8000)
    chip.MdioWr(0x880c,0x8000)
    chip.MdioWr(0x8a0c,0x8000)
    chip.MdioWr(0x8c0c,0x8000)
    chip.MdioWr(0x8e0c,0x8000)
    if type(lane)==int:
        lanes = [lane]
    elif type(lane)==list:
        lanes = lane
    else:
        lanes = [0]

    lanes.sort()
    i.sort()

    total = {}
    for ln in lanes:
        total[ln]={}

    lanes_class = { 0:'A0', 1:'A1', 2:'A2', 3:'A3', 4:'A4', 5:'A5', 6:'A6', 7:'A7',
                    8:'B0', 9:'B1',10:'B2',11:'B3',12:'B4',13:'B5',14:'B6',15:'B7'}

    for ii in i:
        if ii==i[0]:
            print('\n>>>> fec histogram result for %ds (by hex):'%(delay), end=' ')  
            print('\n>>>>  Lane No.     ', end=' ')
            for n in lanes:
                print('%8s,'%lanes_class[n], end=' ')
        print('Group%d ...  0.0%%'%ii, end=' ')

        fec_histogram_pre(i=[ii],lane=lanes)

        time1=time.time()
        while True:
            time2=time.time()
            t = time2-time1
            if t>=delay:
                print('\b\b\b\b\b\b\b%5.1f%%'%(100), end=' ')
                break
            else:
                print('\b\b\b\b\b\b\b%5.1f%%'%(float(t)/float(delay)*100), end=' ')    

        tmp = fec_histogram_post(i=[ii],lane=lanes)
        if ii==0:ref = fec_histogram_print(data=tmp,delay=delay,title=False)
        else: fec_histogram_print(data=tmp,ref=ref,delay=delay,title=False)

        for ln in lanes:
            total[ln][ii]=tmp[ln][ii]

    if (check):fec_histogram_check(hist=total,delay=delay,pri_en=True)
    
def rate(ref_clk=156.25,print_en=True):

    top_div4 = chip.TOPPLL.en_refclk_div4
    top_plln = chip.TOPPLL.pll_n
    top_outdiv = chip.TOPPLL[0].refoutdiv_n
    
    

    line_rx_frac = pll_frac_rx_p100(lane=0) # item 0 = plln frac; item 1 = en
    line_rx_pam4_check = chip.RX_DIG_REG[0].reg_nrz_en
    line_rx_div2=chip.ANA_TOP_REG[0].bypass_div2pi
    line_rx_plln=chip.ANA_TOP_REG[0].pll_n
    line_rx_half = chip.ANA_TOP_REG[0].halfrate_en 
    if line_rx_half == 1: rx_half_multiplier = 0.5
    else: rx_half_multiplier = 1.0
    if line_rx_frac[1] == 1: line_rx_plln = line_rx_plln + line_rx_frac[0]/float(pow(2,16))
    line_rx = ref_clk*1e6*pow(2,1-line_rx_div2)*line_rx_plln/1e9*4 *top_plln/(2*top_outdiv)*pow(4,top_div4)*rx_half_multiplier*2 # not sure where the 5 comes in
    if line_rx_pam4_check == 1:
        line_rx=line_rx/2.0
        line_rx_data = 'NRZ'
    else:
        line_rx_data = 'PAM4'
    
    line_tx_frac = pll_frac_tx_p100(lane=0)
    line_tx_pam4_check = chip.TX_DIG_TOP[4].nrz_mode
    line_tx_div2=chip.PLL_F[0].bypass_div2pi_tx
    line_tx_plln=chip.PLL_F[0].pll_n_tx
    line_tx_half = chip.TX_DIG_TOP[4].mode10g_enable
    if line_tx_half==1:tx_half_multipler=0.5
    else:tx_half_multipler=1
    if line_tx_frac[1] == 1: line_tx_plln = line_tx_plln + line_tx_frac[0]/float(pow(2,16))
    line_tx = ref_clk*1e6*pow(2,1-line_tx_div2)*line_tx_plln/1e9 *4 *top_plln/(2*top_outdiv)*pow(4,top_div4)*tx_half_multipler*2# not sure where the 5 comes in
    if line_tx_pam4_check==1:
        line_tx = line_tx/2.0
        line_tx_data = 'NRZ'
    else:
        line_tx_data= 'PAM4'
    
    
    if print_en == True:
        print('LINE side TX rate = %.4f GHz %s'%(line_tx,line_tx_data))
        print('LINE side RX rate = %.4f GHz %s'%(line_rx,line_rx_data))
    
    for ln in [0]:
        if chip.PAM100[ln].reg_pam4_en == 1: # pam4 mode
            pam4_multi=4
            pam4_status='PAM4'
            
        else:
            pam4_multi=2
            pam4_status='NRZ'
 
            
        host_tx_frac = pll_frac_tx(lane=0)
        host_tx_div2=chip.PLL[ln].bypass_div2pi_tx
        host_tx_plln=chip.PLL[ln].pll_n_tx
        host_tx_halfrate = chip.TX_DIG_TOP[0].mode10g_enable
        if host_tx_halfrate == 1:host_tx_multiplier = 0.5
        else: host_tx_multiplier = 1
        if host_tx_frac[1] == 1:host_tx_plln = host_tx_plln + host_tx_frac[0]/float(pow(2,16))
        host_rx_frac = pll_frac_rx(lane=0)
        host_rx_div2=chip.PLL[ln].bypass_div2pi_rx
        host_rx_plln=chip.PLL[ln].pll_n_rx
        host_rx_halfrate = chip.NRZ50[0].reg_mode10g
        if host_rx_halfrate == 1: host_rx_multiplier = 0.5
        else: host_rx_multiplier = 1
        if host_rx_frac[1] == 1: host_rx_plln = host_rx_plln + host_rx_frac[0]/float(pow(2,16))
        
        host_tx = ref_clk*1e6*pow(2,1-host_tx_div2)*host_tx_plln/1e9*pam4_multi *top_plln/(2*top_outdiv)*pow(4,top_div4)*host_tx_multiplier
        host_rx = ref_clk*1e6*pow(2,1-host_rx_div2)*host_rx_plln/1e9*pam4_multi *top_plln/(2*top_outdiv)*pow(4,top_div4)*host_rx_multiplier
        if print_en == True:
            print('HOST side TX rate = %.4f GHz %s'%(host_tx,pam4_status))
            print('HOST side RX rate = %.4f GHz %s'%(host_rx,pam4_status))
        
    return (line_tx,host_tx)  
    
    
    for ln in [0]:
        if chip.PAM100[ln].reg_pam4_en == 1: # pam4 mode
            pam4_multi=4
            pam4_status='PAM4'
            
        else:
            pam4_multi=2
            pam4_status='NRZ'
        host_tx_div2=chip.PLL[ln].bypass_div2pi_tx
        host_tx_plln=chip.PLL[ln].pll_n_tx
        host_rx_div2=chip.PLL[ln].bypass_div2pi_rx
        host_rx_plln=chip.PLL[ln].pll_n_rx    
        
        host_tx = ref_clk*1e6*pow(2,1-host_tx_div2)*host_tx_plln/1e9*pam4_multi *top_plln/(2*top_outdiv)*pow(4,top_div4)
        host_rx = ref_clk*1e6*pow(2,1-host_rx_div2)*host_rx_plln/1e9*pam4_multi *top_plln/(2*top_outdiv)*pow(4,top_div4)
        print('HOST side TX rate = %.4f GHz %s'%(host_tx,pam4_status))
        print('HOST side RX rate = %.4f GHz %s'%(host_rx,pam4_status))
        
    return (line_tx,host_tx)   
        
def fifo_tx_check():
    print(" round robin (-2,-1,0,1,2,3,4,5) ")
    for lane in range(4):
        fifo1 = gray_bin(rregBits(0x8801+(lane*0x200),[12,10])) - 2
        fifo0 = gray_bin(rregBits(0x8801+(lane*0x200),[15,13])) - 2
        print_dict = {}
        print_dict[0]=['Lane', lane]
        print_dict[1]=['Fifo-1',fifo1]
        print_dict[2]=['Fifo-0',fifo0]
        amn_print(print_dict,'both')
        
def fifo_tx_check_lane(lane=0):
    print(" round robin (-2,-1,0,1,2,3,4,5) ")
    fifo1 = gray_bin(rregBits(0x8801+(lane*0x200),[12,10])) - 2
    fifo0 = gray_bin(rregBits(0x8801+(lane*0x200),[15,13])) - 2
    print_dict = {}
    print_dict[0]=['Lane', lane]
    print_dict[1]=['Fifo-1',fifo1]
    print_dict[2]=['Fifo-0',fifo0]
    amn_print(print_dict,'both')
    return fifo0,fifo1
        
    
def fifo_rx_check_dr1():
    if rreg(0x981f)==0x4000:# 4:1 mode
        print (" round robin (-2,-1,0,1,2,3,4,5) ")
        fifo0 = gray_bin(rregBits(0x9c06,[2,0]))-2
        fifo1 = gray_bin(rregBits(0x9c06,[5,3]))-2
        fifo2 = gray_bin(rregBits(0x9c06,[8,6]))-2
        fifo3 = gray_bin(rregBits(0x9c06,[11,9]))-2
        print_dict = {}
        print_dict[3]=['Fifo-0',fifo0]    
        print_dict[2]=['Fifo-1',fifo1]
        print_dict[1]=['Fifo-2',fifo2]
        print_dict[0]=['Fifo-3',fifo3]
        amn_print(print_dict,'both')
        return fifo0,fifo1,fifo2,fifo3
    elif rreg(0x981f)==0x8000:#:2:1 mode
        fifo0 = gray_bin(rregBits(0x9c01,[12,10]))-2
        fifo1 = gray_bin(rregBits(0x9c01,[15,13]))-2
        print_dict = {}
        print_dict[2]=['Lane',0]    
        print_dict[1]=['Fifo-0',fifo0]    
        print_dict[0]=['Fifo-1',fifo1]
        amn_print(print_dict,'both')
    else:
        print("0x981f invalid")

def fifo_rx_check_dr4():
    print(" round robin (-2,-1,0,1,2,3,4,5) ")
    for ln in range(2):
        fifo0 = gray_bin(rregBits(0x9a01+(ln*0x200),[12,10]))-2
        fifo1 = gray_bin(rregBits(0x9a01+(ln*0x200),[15,13]))-2
        print_dict = {}
        print_dict[2]=['Lane',ln]    
        print_dict[1]=['Fifo-0',fifo0]    
        print_dict[0]=['Fifo-1',fifo1]
        amn_print(print_dict,'both')
    
def fifo_lb_check_p100(lane=0):
    """read current fifo status for rx


    Returns:
        list: fifo0,fifo1 values
    """
    print(" round robin (-2,-1,0,1,2,3,4,5) ")
    if dove_size==0: #dove100
        fifo0 = gray_bin(rregBits(0x9c01,[9,7]))-2
        fifo1 = gray_bin(rregBits(0x9c01,[6,4]))-2
    else: #dove400
        fifo0 = gray_bin(rregBits(0x9a01+(lane*0x200),[9,7]))-2
        fifo1 = gray_bin(rregBits(0x9a01+(lane*0x200),[6,4]))-2
    print_dict = {}
    print_dict[1]=['Fifo-0',fifo0]
    print_dict[0]=['Fifo-1',fifo1]


    amn_print(print_dict,'both')
    return fifo0,fifo1
    
def fifo_lb_check(lane=[0,1,2,3]):
    """read current fifo status for rx

    Returns:
        list: fifo0,fifo1 values
    """
    print(" round robin (-2,-1,0,1,2,3,4,5) ")
    for ln in lane:
        fifo0 = gray_bin(rregBits(0x8801+(0x200*ln),[9,7]))-2
        fifo1 = gray_bin(rregBits(0x8801+(0x200*ln),[6,4]))-2
        print_dict = {}
        print_dict[2]=['Fifo-0',fifo0]
        print_dict[1]=['Fifo-1',fifo1]
        print_dict[0]=['lane',ln]


        if ln==lane[0]:amn_print(print_dict,'both')
        else:amn_print(print_dict,False)
    return fifo0,fifo1
    
def fifo_tx_adjust(inc=None,dec=None,fifo=[0,1],lane=0):
    if is_fw_running():
        print(' cannot adjust when fw running')
        return -1
    if not(type(fifo)==list):
        fifo=[fifo]
    for fifoN in fifo:
        targetbit = 0
        if inc == 1:
            targetbit+=0
        elif dec ==1:
            targetbit+=2
        else:
            print('set inc == 1 or dec == 1')
            return -1
        if fifoN==0:
            targetbit+=0
        elif fifoN==1:
            targetbit+=1
        else:
            print('set fifoN == 0 or fifoN == 1')
            return -1
        
        wregBits(0x8802+(lane*0x200),[targetbit],1)
        wregBits(0x8802+(lane*0x200),[targetbit],0)


def fifo_rx_adjust_p100(inc=None,dec=None,fifo=[0,1],lane=0):
    if is_fw_running():
        print('cannot adjust fifo while fw is running')
        return -1
    if not(type(fifo)==list):
        fifo=[fifo]
    for fifoN in fifo:
        targetbit = 0
        if inc == 1:
            targetbit+=0
        elif dec ==1:
            targetbit+=2
        else:
            print('set inc == 1 or dec == 1')
            return -1
        if fifoN==1:
            targetbit+=0
        elif fifoN==0:
            targetbit+=1
        else:
            print('set fifoN == 0 or 1')
            return -1
        if dove_size==0:# dove 100
            wregBits(0x9c02+(lane*0x200),[targetbit],1)
            wregBits(0x9c02+(lane*0x200),[targetbit],0)
        else:#dove400
            wregBits(0x9a02+(lane*0x200),[targetbit],1)
            wregBits(0x9a02+(lane*0x200),[targetbit],0)
            
def fifo_rx_adjust_p100(inc=None,dec=None,fifo=[0,1],lane=0):
    if is_fw_running():
        print('cannot adjust fifo while fw is running')
        return -1
    if not(type(fifo)==list):
        fifo=[fifo]
    for fifoN in fifo:
        targetbit = 0
        if inc == 1:
            targetbit+=0
        elif dec ==1:
            targetbit+=2
        else:
            print('set inc == 1 or dec == 1')
            return -1
        if fifoN==1:
            targetbit+=0
        elif fifoN==0:
            targetbit+=1
        else:
            print('set fifoN == 0 or 1')
            return -1

        if dove_size==0:# dove 100# 2:1 mode only 06 for 4:1
            if rreg(0x981f)==0x4000:# 4:1 mode
                wregBits(0x9c0a,[targetbit],1)
                wregBits(0x9c0a,[targetbit],0)
            elif rreg(0x981f)==0x8000:#:2:1 mode
                wregBits(0x9c02,[targetbit],1)
                wregBits(0x9c02,[targetbit],0)
        
        else:#dove400
            wregBits(0x9a02+(lane*0x200),[targetbit],1)
            wregBits(0x9a02+(lane*0x200),[targetbit],0)

def fw_fifo_tx_tune(lane=0):
    if rregBits(0x9820,[8])==1:
        Dove_debug(lane,0,300)
        fifo_tx_check_lane(lane=lane)
    else:
        print('invalid fw ctrl mode')
    
def fw_fifo_rx_tune_dr1():
    if rregBits(0x9820,[8])==1:
        Dove_debug(0,0,200)
        fifo_rx_check_dr1()
    else:
        print('invalid fw ctrl mode')
    
def fw_fifo_rx_tune_dr4():
    if rregBits(0x9820,[8])==1:
        Dove_debug(0,0,200)
        Dove_debug(1,0,200)
        fifo_rx_check_dr4()
    else:
        print('invalid fw ctrl mode')
    
    

def fw_temp():
    
    if dove_size==0:return round(fw_reg(13)*0.057570-68.6464,1)  #dr1  
    else:return round(fw_reg(13)*0.081197-119.986,1)   #dr4

def temp():
    temp_sensor_init(0)
    temp_sensor_read(0)

def temp_sensor_init(auto = 0 ):
    """init used by temp sensor read function

    Args:
        auto (int, optional): auto read enable. Defaults to 0.
    """    
    base = 0xd000 
    #chip.MdioWr(0x4d00, 0x5d81) #enable clock
    if(auto):
        chip.MdioWr(base+0x3a, 0x3f) #enable auto mode
    else:
        chip.MdioWr(base+0x3a, 0x7) #disable auto mode
    chip.MdioWr(base+0x3e, 0x800a) #set clock //8034
    #time.sleep(1)
    chip.MdioWr(base+0x37, 0x0014) #reset sensor 
    #time.sleep(1)
    chip.MdioWr(base+0x3b, 0x0101)  #load cfg = b1000
    #time.sleep(1)
    chip.MdioWr(base+0x3b, 0x0000)   #load cfg = b1000
    #time.sleep(1)
    chip.MdioWr(base+0x37, 0x0004)

def temp_sensor_read(sel=0):
    """read temp sensor

    Args:
        sel (int, optional): target sensor. Defaults to 0.

    Returns:
        list: reg value, scaled value
    """    
    base = 0xd000 
    chip.MdioWr(base+0x37, 0xe) #set no ack
    time.sleep(1)
    rdy = chip.MdioRd(base+0x38)>>8
    time1=time.time()
    time2=time.time()
    while(rdy==1): # wait for rdy
        rdy = chip.MdioRd(base+0x38)>>8
        time2=time.time()
        if (time2-time1)>=2:
            print('ReadTSensor test timeout.2..')
            break

    value = chip.MdioRd(base+0x39)
    #realVal = (value/4094.0-0.5)*202.8 + 59.1 - 0.16*(75/11.0)
    if dove_size==0:realVal = value*0.057570-68.6464
    else:realVal = value*0.081197-119.986
    
    print(('tempsensor%d: %04x,realVal:%f'%(sel,value,realVal)))
    return value

    
def InitVs(sel = 0):
    base = 0xd000 
    chip.MdioWr(base+0x3a, 0x7) #disable auto mode
    chip.MdioWr((base + 0x3f),0x800f) 
    time.sleep(0.1)
    chip.MdioWr((base + 0x4a),((chip.MdioRd(base+0x4a)&0xfff0) + sel))
    time.sleep(0.1)
    chip.MdioWr((base + 0xf6),0x0480)
    time.sleep(0.1)
    chip.MdioWr((base + 0xf6),0x0c80)

def ReadVs(sel,print_en=False):
    base = 0xd000 
    chip.MdioWr((base + 0x4a),((chip.MdioRd(base+0x4a)&0xfff0) + sel))
    time.sleep(0.1)
    rdatah = chip.MdioRd(base + 0xf5)
    rdatah = (rdatah& 0x3fff)
    rdata =  1.2077/5*(6.0*rdatah/2**14 -3.0/2**14-1.0)
    if (print_en):print("vh:%x, voltage sensor read data %f" % (rdatah,rdata))
    return rdata

def v_sensor(print_en=False):
    result = []
    #for i in range(2):
    for i in [0,1]:
        InitVs(i)
        result += [ReadVs(i,print_en=print_en)]
    return result
    
def meas_tp_all(vsense=0,log_en=1):
    #measure all test points of all test groups of a product
    timestr = time.strftime("%Y%m%d_%H%M%S")
    log_file_name = product_name + '_Analog_Test_Points__ALL' + timestr + '.txt'
    if log_en: log_file = open(log_file_name, 'w')
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.write("\n\n     %s Test Point Voltages"%product_name)
    if log_en: log_file.write("\n\n     File: %s" %(log_file_name))
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.close()

    if log_en: log_file = open(log_file_name, 'a+')

    #for tstgroup in [(len(tp_list))-1]:
    for tstgroup in range(len(tp_list)):
        log_file.write('\n%s\n'%tp_list[tstgroup][0]) # write tp group name
        log_file.write('\tPGATE\tPMOS\tNMOS\n') # write tp group name
        print('\n',tp_list[tstgroup][0])
        print('\tPGATE\tPMOS\tNMOS\n') # write tp group name
       #print '\n',tp_list[tstgroup][0]
        for tstnum in range(tp_list[tstgroup][1]): # itterate through number of test points
            print("%3.i:"%tstnum, end=' ')
            log_file.write("%3.i:"%tstnum)
            for tstgate in [1,2,4]: # itterate throu group
                if tstgate == 1:
                    tp_mode= 'PGATE'
                elif tstgate == 2:
                    tp_mode = 'PMOS'
                else:
                    tp_mode = 'NMOS'
                sel_tp(tp_grp=tstgroup, tp_num=tstnum, tp_mode=tp_mode)
                if(vsense==0):
                    this_meas = mm.v
                else:
                    if(tstgroup==0):
                        this_meas = v_sensor(print_en=False)[0]
                    else:
                        this_meas = v_sensor(print_en=False)[1]
                log_file.write('%.3f\t'%(this_meas))
                print('%.3f\t'%this_meas, end=' ')
            log_file.write('\n')
            print('\n', end=' ')
           #print '\n'

def meas_tstgroup(tstgroup=1,vsense=0,log_en=1):
    #measure all test points of all test groups of a product
    timestr = time.strftime("%Y%m%d_%H%M%S")
    log_file_name = product_name + '_Analog_Test_Points__ALL' + timestr + '.txt'
    if log_en: log_file = open(log_file_name, 'w')
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.write("\n\n     %s Test Point Voltages"%product_name)
    if log_en: log_file.write("\n\n     File: %s" %(log_file_name))
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.close()

    if log_en: log_file = open(log_file_name, 'a+')

    #for tstgroup in [(len(tp_list))-1]:
    #for tstgroup in tstgroup:
    log_file.write('\n%s\n'%tp_list[tstgroup][0]) # write tp group name
    log_file.write('\tPGATE\tPMOS\tNMOS\n') # write tp group name
    print('\n',tp_list[tstgroup][0])
    print('\tPGATE\tPMOS\tNMOS\n') # write tp group name
    #print '\n',tp_list[tstgroup][0]
    for tstnum in range(tp_list[tstgroup][1]): # itterate through number of test points
        print("%3.i:"%tstnum, end=' ')
        log_file.write("%3.i:"%tstnum)
        for tstgate in [1,2,4]: # itterate throu group
            if tstgate == 1:
                tp_mode= 'PGATE'
            elif tstgate == 2:
                tp_mode = 'PMOS'
            else:
                tp_mode = 'NMOS'
            sel_tp(tp_grp=tstgroup, tp_num=tstnum, tp_mode=tp_mode)
            if(vsense==0):
                this_meas = mm.v
            else:
                if(tstgroup==0):
                    this_meas = v_sensor(print_en=False)[0]
                else:
                    this_meas = v_sensor(print_en=False)[1]
            log_file.write('%.3f\t'%(this_meas))
            print('%.3f\t'%this_meas, end=' ')
        log_file.write('\n')
        print('\n', end=' ')
       #print '\n'

def meas_tstpoint(tstgroup=1,tstnum=0,tstgate=0,vsense=0,log_en=1):
    #measure all test points of all test groups of a product
    timestr = time.strftime("%Y%m%d_%H%M%S")
    log_file_name = product_name + '_Analog_Test_Points__ALL' + timestr + '.txt'
    if log_en: log_file = open(log_file_name, 'w')
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.write("\n\n     %s Test Point Voltages"%product_name)
    if log_en: log_file.write("\n\n     File: %s" %(log_file_name))
    if log_en: log_file.write("\n\n======================================================================================")
    if log_en: log_file.close()

    if log_en: log_file = open(log_file_name, 'a+')

    #for tstgroup in [(len(tp_list))-1]:
    #for tstgroup in tstgroup:
    log_file.write('\n%s\n'%tp_list[tstgroup][0]) # write tp group name
    log_file.write('\tPGATE\tPMOS\tNMOS\n') # write tp group name
    print('\n',tp_list[tstgroup][0])
    print('\tPGATE\tPMOS\tNMOS\n') # write tp group name
    #print '\n',tp_list[tstgroup][0]       
    #for tstnum in range(tp_list[tstgroup][1]): # itterate through number of test points
    print("%3.i:"%tstnum, end=' ')
    log_file.write("%3.i:"%tstnum)
    if(tstgate==7):
        tstgate_list = [1,2,4]
    else:
        tstgate_list = [tstgate]
    for tstgate in tstgate_list: # itterate throu group
        if tstgate == 1:
            tp_mode= 'PGATE'
        elif tstgate == 2:
            tp_mode = 'PMOS'
        else:
            tp_mode = 'NMOS'
        sel_tp(tp_grp=tstgroup, tp_num=tstnum, tp_mode=tp_mode)
        if(vsense==0):
            this_meas = mm.v
        else:
            if(tstgroup==0):
                this_meas = v_sensor(print_en=False)[0]
            else:
                this_meas = v_sensor(print_en=False)[1]
        log_file.write('%.3f\t'%(this_meas))
        print('%.3f\t'%this_meas, end=' ')
    log_file.write('\n')
    print('\n', end=' ')
    

def init_dove100_PON():
    fw_unload()
    soft_reset()   
    load_setup('Dove100_1.0_PHY_Mode_reduced_PON_50G_04212022.txt')    
    fw_load('Dove100.lz4e.fw.fc8cec.04212022.bin')
    
  


def fw_config_mode_dr1(mode=None):
    # dr1 only
    #mode 0 = prbs mode
    #mode 1 = function mode ( CAUI-4 to KPFEC mode )
    #mode 2 = fec bypass mode
    #mode 6 = KRFEC to KPFEC function mode
    if mode == None:
        print('Invalid Mode')
        print('Enter 0 for prbs mode; 1 for function mode; 2 for fec bypass mode')
    else:
        if mode < 8:
            if mode == 0:print('Entering Prbs Mode DR1')
            elif mode ==1: print('Entering Function Mode DR1')
            elif mode ==2: print('Entering Fec Bypass Mode DR1')
            elif mode ==6: print('Entering KRFEC Function Mode DR1')
            elif mode ==7: print('Entering Shallow Loopback')
            
            cmd = 0x7000 + (mode<<4)
        else:
            if mode == 13: print('Entering OTN1 Rate Mode DR1 (FOIC1.4, 111.809Gbps, Host 27.95236GBd NRZ)')
            elif mode == 14: print('Entering OTN2 Rate Mode DR1 (FOIC1e.2, 106.495Gbps, Host 53.129Gbps PAM4)')
            elif mode == 15: print('Entering OTU4 Rate Mode DR1 (OTL4.4, 111.809Gbps, Host 27.952493GBd NRZ)')
            elif mode == 16: print("Entering 50G PON mode")

            cmd = 0x7003 + (mode<<4)
        fw_cmd(cmd)
        if mode == 14:
            for x in range(2):power_state(host_tx=0,host_rx=0,lane=x)
            print("Note: cannot transition between mode 14 and 16")
        elif mode == 16:
            for x in [1,3]:power_state(host_tx=0,host_rx=0,lane=x)
            print("Note: cannot transition between mode 14 and 16")
        else:
            msa_fw_lp_mode(en=0,mode=0) 
        fw_ctrl()


def fw_config_mode_dr4(mode=None):
    # dr4 only
    #mode 0 = prbs mode
    #mode 1 = function mode
    if mode == None:
        print('invalid mode')
        print('Enter 0 for prbs mode; 1 for function mode')
    else:
        for sl in [gSlice0,gSlice1]:
            Slice(phy_addr = sl[0],usb_sel = sl[1], mdio = sl[2],print_en=False) 
            if mode <8:
                if mode == 0:print('Entering Prbs mode DR4')
                elif mode ==1: print('Entering Function Mode DR4')
                elif mode ==7: print('Entering Shallow Loopback')
                cmd = 0x7000 + (mode<<4)
            else:
                if mode == 13:  print('Entering OTN Rate Mode DR4 (FOIC1.4, 55.90474GBd, Host 27.95237GBd PAM4)')
                cmd = 0x7003 + (mode<<4)
            fw_cmd(cmd)
            fw_ctrl()

        
def fw_speed_mode_dr4(speed=None):
    # dr4 only
    #speed 3 = PAM4 26G    ( line PAM4=0, host PAM4=0 ) 
    #speed 4 = PAM4  25.7G ( line PAM4=0, host PAM4=0 ) 
    #speed 5 = NRZ   25.06G( line NRZ=1 , host NRZ=1 ) 
    #speed 6 = NRZ   10.31256G( line NRZ=1 , host NRZ=1 ) 
    if speed == None:
        print('invalid mode')
        return -1
    else:
        for sl in [gSlice0,gSlice1]:
            Slice(phy_addr = sl[0],usb_sel = sl[1], mdio = sl[2],print_en=False) 
            if speed ==3: print('Entering PAM4 26Gbaud')
            elif speed ==4: print('Entering PAM4 25.78Gbaud')
            #elif speed ==5: print('Entering NRZ 25.06Gbaud')
            #elif speed ==6: print('Entering NRZ 10.31Gbaud')
            else:
                print('invalid speed')
                return -1
    
            cmd = 0x7000 + ((speed+8)<<4)
            fw_cmd(cmd)
            fw_ctrl()    


        
def fw_pll_cal(lane=0, mode=1):
    # mode 0 : Host TX PLL Calibration
    # mode 1 : Host RX PLL Calibration
    # mode 2 : Line TX PLL Calibration
    # mode 3 : Line RX PLL Calibration
    # mode 4 : Top PLL Calibration
    if mode == 0:
        print("Host TX PLL Calibration")
    elif mode == 1:
        print("Host RX PLL Calibration")
    elif mode == 2:
        print("Line TX PLL Calibration")
    elif mode == 3:
        print("Line RX PLL Calibration")
    elif mode == 4:
        print("Top PLL Calibration")
    else:
        print("Not supported")
        return
    fw_cmd(0x9000+mode*16+lane)
    init_vco = fw_reg(128)
    sel_lcvcocap = fw_reg(129)
    lock_status = (fw_reg(131)<<16)+fw_reg(130)
    low_vco = init_vco-10
    max_vco = init_vco+10
    if low_vco <0: low_vco = 0
    if max_vco >127: max_vco = 127
    shift = 0
    if mode == 4:
        print("init vcocap =", init_vco)
    else:
        i=0
        for vcocap in range(low_vco, max_vco, 1):
            lock = (lock_status>>shift) & 1
            shift = shift + 1
            i=i+1
            print(vcocap, lock)
    
    print("selected vcocap =", sel_lcvcocap)
    
def msa_gpio_dr4(state = 1,brd_pin = 3,open_drain=0):# fw_reg(12 [bit15]=1 ) is open_drain control

    """
    brd_pin define GPIO number 0,1,2,3
        warning:
                python    slice     physical-pin    USE by FW
                GPIO 0       0           GPIO0      Slice0Lane0LOS
                GPIO 1       1           GPIO1      Slice1Lane0LOS
                GPIO 2       0           GPIO2      Slice0Lane0LOL
                GPIO 3       0           GPIO3      Slice0Lane1LOL
                GPIO 2       1           GPIO4      Slice1Lane0LOL
                GPIO 3       1           GPIO5      Slice1Lane1LOL
    
    
    GPIO 0/1   reg A026 | A024  | A020
    low         0       | 0     |   001
    high        1       | 1     |   001

    GPIO 2/3   reg A026 | A024 | A020
    low         0       | 0     |   000
    high        1       | 1     |   001    
    
    state = 1 for high voltage; = 0 for low voltage
    Pin Bits	Reg		A026_Bit
    0	9:7		GPIO2	2
    1	6:4		GPIO3	3
    2	15:13	GPIO0	0
    3	12:10	GPIO1	1
    """
    gpio_src = 1 # 1 is user controlled GPIO
    gpio_top = chip.gpio_top_reg
    #Enable Host LOL & LOS 1st Level Mux for Lane 0
    wreg(0xA008,0xA)#LOL
    wreg(0xA016,0x1)#LOS
    if(brd_pin==0): # reg A020
        gpio_top.GPIO2_DEF0= 1       #A020
        gpio_top.GPIO2_DEF1= 0
        gpio_top.GPIO2_DEF2= 0
        gpio_top.GPIO_OUT2 = state                  # A026 
        if open_drain==0: # not open_drain
            gpio_top.GPIO_PU2 = 0        #A024 push-pull
        else:
            gpio_top.GPIO_PU2 = state    #A024 open_drain    
    elif(brd_pin==1):
        gpio_top.GPIO3_DEF0= 1
        gpio_top.GPIO3_DEF1= 0
        gpio_top.GPIO3_DEF2= 0
        gpio_top.GPIO_OUT3 = state
        if open_drain==0: # not open-drain
            gpio_top.GPIO_PU3 = 0       #A024 push-pull
        else:
            gpio_top.GPIO_PU3 = state   #A024 open_drain
    elif(brd_pin==2):
        gpio_top.GPIO0_DEF0= state       #(gpio_src/2**0)%2
        gpio_top.GPIO0_DEF1= 0           #(gpio_src/2**1)%2
        gpio_top.GPIO0_DEF2= 0           #(gpio_src/2**2)%2
        gpio_top.GPIO_OUT0 = state
        gpio_top.GPIO_PU0 = state                   #A024
    elif(brd_pin==3):
        gpio_top.GPIO1_DEF0= state 
        gpio_top.GPIO1_DEF1= 0     
        gpio_top.GPIO1_DEF2= 0     
        gpio_top.GPIO_OUT1 = state
        gpio_top.GPIO_PU1 = state                   #A024
def msa_squelch_enable(en=1):
    # bit 5 is for RX direction (line to host)
    # bit 4 is for TX direction (host to line)
    fw_ctrl(bit5=en,bit4=en)
    fw_ctrl()
    
   #fw_lr()
   #fw_lr_sg50(lane=0)
   #fw_lr_sg50(lane=1)


    
def msa_rx_output_disable(en=1):
    """
    disable tx output of host side lanes (condorlp)
    """

    if en == 1:
        wreg(0x80a0,0x2320)
        wreg(0x82a0,0x2320)
        wreg(0x84a0,0x2320)
        wreg(0x86a0,0x2320)
        
        wreg(0x80a1,0)
        wreg(0x80a2,0)
        wreg(0x80a3,0)
        wreg(0x80a4,0)
        wreg(0x82a1,0)
        wreg(0x82a2,0)
        wreg(0x82a3,0)
        wreg(0x82a4,0)
        wreg(0x84a1,0)
        wreg(0x84a2,0)
        wreg(0x84a3,0)
        wreg(0x84a4,0)
        wreg(0x86a1,0)
        wreg(0x86a2,0)
        wreg(0x86a3,0)
        wreg(0x86a4,0)
        

        
    elif en == 0:    
        wreg(0x80a0,0xe920)
        wreg(0x82a0,0xe920)
        wreg(0x84a0,0xe920)
        wreg(0x86a0,0xe920)
        
def msa_tx_disable_dr4(en=1):
    """
    enable / disable tx output of line side lanes
    """
    
    if en ==0:
        wreg(0x94a0,0x8320)
        wreg(0x96a0,0x8320)
        
        
    elif en == 1:
        wreg(0x94a0,0x2320)
        wreg(0x96a0,0x2320)
        
        wreg(0x94a1,0)
        wreg(0x94a2,0)
        wreg(0x94a3,0)
        wreg(0x94a4,0)
        wreg(0x96a1,0)
        wreg(0x96a2,0)
        wreg(0x96a3,0)
        wreg(0x96a4,0)
        
def msa_lol_los_enable_dr4(lol=1, los=0):
    """ 
        bit 0 : output when gpio 0 with LOL (line side)
        bit 1 : output when gpio 1 with LOS (line side)
    """
    #return -1
    if gPhy == 1:fw_reg(12, los+lol*12) # GPIO0 for Slice1 Lane 0 LOS
    else:fw_reg(12, 2*los+lol*12)   # GPIO1 for Slice0 Lane 0 (Lane2) LOS
    if lol == 1: bit0 = 'enabled'
    else: bit0 = 'disabled' 
    if los  == 1: bit1 = 'enabled'
    else: bit1 = 'disabled'
    print((" FW control %s (LOL)"%bit0))
    print((" FW control %s (LOS)"%bit1))

    return fw_reg(12)
        
    
def msa_los_lol_register_status():
    """Single function to read fw los / lol status
    """              
    full_status = rreg(0x9811)
    bit_status = []
    for x in range(16):
        bit_status.append((full_status&(1<<x))>>x)
    
    print_dict = {}#'true' if True else 'false'
    print_dict[15] =  ['TxLOL0', bit_status[0]]#'m1' if bit_status[0] else 'm0'   ] # 1 = m1; 0 m0
    print_dict[14] =  ['TxLOL1', bit_status[1]]#'m1' if bit_status[1] else 'm0'    ]
    print_dict[13] =  ['TxLOL2', bit_status[2]]#'m1' if bit_status[2] else 'm0'    ]
    print_dict[12] =  ['TxLOL3', bit_status[3]]#'m1' if bit_status[3] else 'm0'    ]
    print_dict[11] =  ['TxLOS0', bit_status[4]]#'sqel' if bit_status[4] else 'nosqel' ] # 0 = no sqel; 1 =sqel
    print_dict[10] =  ['TxLOS1', bit_status[5]]#'sqel' if bit_status[5] else 'nosqel' ] # 0 = no sqel; 1 =sqel
    print_dict[9] =   ['TxLOS2', bit_status[6]]#'FEC' if bit_status[6] else 'noFEC' ]
    print_dict[8] =   ['TxLOS3', bit_status[7]]#'FEC' if bit_status[7] else 'noFEC' ]
    print_dict[7] =   ['RxLOL0', bit_status[8]]#'En' if bit_status[8] else 'Dis']
    print_dict[6] =   ['RxLOL1', bit_status[9]]#'TBD']
    print_dict[5] =   ['RxLOS0', bit_status[10]]#'En' if bit_status[10] else 'Dis']     # 0 = dis; 1 = en
    print_dict[4] =   ['RxLOS1', bit_status[11]]#'half' if bit_status[11] else 'full'] # 0 = 100g; 1 = 50g
    print_dict[3] =   ['TBD',  bit_status[12]]#'noOPT' if bit_status[12] else 'OPT']  # 0 = opt; 1 = no opt
    print_dict[2] =   ['TBD',  bit_status[13]]#'FwClk' if bit_status[13] else 'UsrClk']   # 0 = UsrClk ; 1 = FwClk
    print_dict[1] =   ['TBD', bit_status[14]]#'NRZ' if bit_status[14] else 'PAM4']# 0 = PAM4 ; 1 = NRZ
    print_dict[0] =   ['TBD', bit_status[15]]#'NRZ' if bit_status[15] else 'PAM4']
    amn_print(print_dict,header=True,buffer=0)
    amn_print(print_dict,header=False,buffer=0)
    
    
def msa_lp_mode_dr4(mode=None):
    """
    mode0: Full power
    mode1: Low power mode
    mode2: full power down
    """
    if mode == 0:
        # enable fec
        for x in range(4):
            host_tx(pwr=1,lane=x)
            host_rx(pwr=1,lane=x)
        for x in range(2):
            line_tx(pwr=1,lane=x)
            line_rx(pwr=1,lane=x)
    elif mode == 1: # power target of 0.75mW 100ms target
        
        for x in range(2):
            line_tx(pwr=0,lane=x)
            line_rx(pwr=0,lane=x)
        for x in range(4):
            host_tx(pwr=0,lane=x)
            host_rx(pwr=1,lane=x)


        #maybe add FEC power done if needed    
    elif mode == 2:
        for x in range(2):
            line_tx(pwr=0,lane=x)
            line_tx(pwr=0,lane=x)
        for x in range(4):
            host_tx(pwr=0,lane=x)
            host_rx(pwr=0,lane=x)

    else: 'help'
    
def msa_los_enable_dr4(gpio=None):
    if gpio!=None:
        if gpio == 0:
            fw_reg(12,13)
        elif gpio == 1:
            fw_reg(12,14)
        elif gpio == -1:
            fw_reg(12,12)
        else:
            print('invalid gpio input; use either 0 or 1; -1 to disable')
            
    else:
        read_value = fw_reg(12)
        if read_value == 13:
            print('LOS configured to GPIO pin 0')
        elif read_value == 14:
            print('LOS configured to GPIO pin 1')
        elif read_value == 12:
            print('LOS disabled')
        else:
            print('LOS/LOL definition incorrect')
    
    
    
def host_tx(pwr,lane):
    chip.PLL[lane].pu_pll_tx = pwr
    chip.PLL[lane].pu_vdrv_ma = pwr
    chip.PLL[lane].pu_vdrv = pwr
    
def host_rx(pwr,lane):
    
    chip.PLL[lane].pu_pll_rx = pwr                 
    chip.PLL[lane].pu_agc = pwr 
    chip.PLL[lane].pu_agc_ma = pwr#Added master control
    chip.PLL[lane].pu_adc = pwr 
    chip.PLL[lane].pu_adc_ma = pwr #Added master control
    chip.PLL[lane].pu_intp = pwr 
    chip.PLL[lane].pu_intp_ma = pwr#Added master control

def line_tx(pwr,lane):

    chip.PLL_F[lane].pu_pll_tx = pwr
    chip.PLL_F[lane].pu_vdrv = pwr
    chip.PLL_F[lane].pu_vdrv_ma = pwr #Added master control

def line_rx(pwr,lane):

    chip.ANA_TOP_REG[lane].pu_pll =                   pwr  
    chip.ANA_TOP_REG[lane].pu_adc =                   pwr
    chip.ANA_TOP_REG[lane].pu_adc_ma =                pwr
    chip.ANA_TOP_REG[lane].pu_agc =                   pwr
    chip.ANA_TOP_REG[lane].pu_agc_ma =                pwr
    chip.ANA_TOP_REG[lane].pu_intp =                  pwr
    chip.ANA_TOP_REG[lane].pu_intp_ma =               pwr

    chip.ANA_TOP_REG[lane].acal_clkb_en =             pwr
    chip.ANA_TOP_REG[lane].delay_clkb_en =            pwr
    chip.ANA_TOP_REG[lane].en_clkb_fec_rx =           pwr
                                                
    chip.ANA_TOP_REG[lane].lms_aon_clkb_en =          pwr
    chip.ANA_TOP_REG[lane].lms_clkb_en =              pwr
    chip.ANA_TOP_REG[lane].pclkb_en =                 pwr
                                                 
    chip.RXDSP_REG[lane].reg_ffe_adapt_gate_y = 1-    pwr
    chip.RXDSP_REG[lane].reg_blw_adapt_gate_e = 1-    pwr
    chip.RXDSP_REG[lane].reg_dfe_adapt_f0_gate_e = 1- pwr
    chip.RXDSP_REG[lane].reg_dfe_adapt_f1_gate_e = 1- pwr
    chip.RX_DIG_TOP[lane].reg_data_sel = 1-           pwr
    
    
    
#############################################
#############################################
#############################################
#############################################
#############################################

    


        
def msa_tx_disable_dr1(en=1):
    """
    enable / disable tx output of line side lanes
    """
    lane=1
    if en ==0:

        wreg(0x94a0+(0x200*lane),0x8320)
    elif en == 1:

        wreg(0x94a0+(0x200*lane),0x2320)
        wreg(0x94a1+(0x200*lane),0)
        wreg(0x94a2+(0x200*lane),0)
        wreg(0x94a3+(0x200*lane),0)
        wreg(0x94a4+(0x200*lane),0)
        

    
def msa_lol_los_enable_dr1(lol=1, los=0,lol2=0):
    """ 
        bit 0 : output when gpio 0 with LOL (line side)
        bit 1 : output when gpio 1 with LOS (line side)
    """
    fw_reg(12, 4*lol2+2*los+lol*12)
    if lol == 1: bit0 = 'enabled'
    else: bit0 = 'disabled'
    if los  == 1: bit1 = 'enabled'
    else: bit1 = 'disabled'
    if lol2 == 1: bit2 = 'enabled'
    else: bit2 = 'disabled'
    print((" FW control GPIO0 %s (LOL)"%bit0))
    print((" FW control GPIO1 %s (LOS)"%bit1))
    print((" FW control GPIO2 %s (LOL)"%bit2))
    return fw_reg(12)
    
    
def msa_gpio_dr1(state = 1,brd_pin = 3,open_drain=0):# fw_reg(12 [bit15]=1 ) is open_drain control

    """
    brd_pin define GPIO number 0,1,2,3
        warning:GPIO 0 used by FW for LOL
                GPIO 1 used by FW for LOS
                GPIO 2 used by FW for LOL
                GPIO 3 free for user
    
    
    GPIO 0/1   reg A026 | A024  | A020
    low         0       | 0     |   001
    high        1       | 1     |   001

    GPIO 2/3   reg A026 | A024 | A020
    low         0       | 0     |   000
    high        1       | 1     |   001    
    
    state = 1 for high voltage; = 0 for low voltage
    Pin Bits	Reg		A026_Bit
    0	9:7		GPIO2	2
    1	6:4		GPIO3	3
    2	15:13	GPIO0	0
    3	12:10	GPIO1	1
    """
    gpio_src = 1 # 1 is user controlled GPIO
    gpio_top = chip.gpio_top_reg
    #Enable Host LOL & LOS 1st Level Mux for Lane 0
    wreg(0xA008,0xA)#LOL
    wreg(0xA016,0x1)#LOS
    if(brd_pin==0): # reg A020
        gpio_top.GPIO2_DEF0= 1       #A020
        gpio_top.GPIO2_DEF1= 0
        gpio_top.GPIO2_DEF2= 0
        gpio_top.GPIO_OUT2 = state                  # A026 
        if open_drain==0: # not open_drain
            gpio_top.GPIO_PU2 = 0        #A024 push-pull
        else:
            gpio_top.GPIO_PU2 = state    #A024 open_drain    
    elif(brd_pin==1):
        gpio_top.GPIO3_DEF0= 1
        gpio_top.GPIO3_DEF1= 0
        gpio_top.GPIO3_DEF2= 0
        gpio_top.GPIO_OUT3 = state
        if open_drain==0: # not open-drain
            gpio_top.GPIO_PU3 = 0       #A024 push-pull
        else:
            gpio_top.GPIO_PU3 = state   #A024 open_drain
    elif(brd_pin==2):
        gpio_top.GPIO0_DEF0= state       #(gpio_src/2**0)%2
        gpio_top.GPIO0_DEF1= 0           #(gpio_src/2**1)%2
        gpio_top.GPIO0_DEF2= 0           #(gpio_src/2**2)%2
        gpio_top.GPIO_OUT0 = state
        gpio_top.GPIO_PU0 = state                   #A024
    elif(brd_pin==3):
        gpio_top.GPIO1_DEF0= state 
        gpio_top.GPIO1_DEF1= 0     
        gpio_top.GPIO1_DEF2= 0     
        gpio_top.GPIO_OUT1 = state
        gpio_top.GPIO_PU1 = state                   #A024
 
    
def msa_lp_mode_dr1(en=1,mode=1):
    """
    mode0: Full power
    mode1: Low power mode
    mode2: full power down
    """
    if en==0:mode=0 # if en 0 default to full power mode
    if mode == 0: # Full power mode
        line_tx(pwr=1,lane=0)
        line_rx(pwr=1,lane=0)
        if chip.TOPREG.reg_bm12 == 0: # verify if 2:1 or 1:1
            host_tx(pwr=1,lane=0)
            host_rx(pwr=1,lane=0)
            host_rx(pwr=0,lane=1)
            host_rx(pwr=0,lane=1)
        else:
            for x in range(4):
                host_tx(pwr=1,lane=x)
                host_rx(pwr=1,lane=x)
    elif mode == 1: # lower power mode
        line_tx(pwr=0,lane=0)
        line_rx(pwr=0,lane=0)

        for x in range(4):
            host_tx(pwr=0,lane=x)
            host_rx(pwr=1,lane=x)
            

         
    elif mode == 2: # full power down mode
        line_tx(pwr=0,lane=0)
        line_rx(pwr=0,lane=0)
        for x in range(4):
            host_tx(pwr=0,lane=x)
            host_rx(pwr=0,lane=x)

    elif mode == 3: # enter low power PON mode   egress host rx <--> line tx (off)
        line_tx(pwr=0,lane=0)
        #line_rx(pwr=0,lane=0)
        for x in [0,2]:
            #host_tx(pwr=0,lane=x)
            host_rx(pwr=0,lane=x)
            
    elif mode == 4: # exit low power PON mode   egress host rx <--> line tx 
        line_tx(pwr=1,lane=0)
        line_rx(pwr=1,lane=0)
        for x in [0,2]:
            host_tx(pwr=1,lane=x)
            host_rx(pwr=1,lane=x)            
    else:
        print("invalid mode")

    
def msa_fw_lp_mode(en=1,mode=1):
    #mode 0 = full power mode (with calibration) ( for PON only host lane 0 & 2 )
    #mode 1 = low power mode
    #mode 2 = full power down mode
    #mode 3 = egress power down mode  ( for PON only host lane 0 & 2)
    #mode 4 = ingress power down mode
    #mode 5 = full power mode (without calibration) ( for PON only host lane 0 & 2)
    if en == 0: mode = 0
    if mode == 0:print('Entering full power mode')
    elif mode ==1: print('Entering low power mode')
    elif mode ==2: print('Entering full power down mode')
    elif mode ==3: print('Entering full power down egress host rx - line tx down')
    elif mode ==4: print('Entering full power down ingress line rx - host tx down')
    elif mode ==5: print('Entering full power on mode without calibration')
    cmd = 0x7001 + (mode<<4)
    fw_cmd(cmd)

def read_dro(timeout=10,print_en=False):
    # read dro values
    timeout_check=[0,0,0]

    
    MdioWr(0x9842, 0xB000)# kick off SVT read
    MdioWr(0x9842, 0xF000)
    starttime=time.time()
    while (MdioRd(0x9843) == 0): # check for done
        if time.time()-starttime>timeout:
            timeout_check[0]=1
    SVT = rregBits(0x9843,[14,0]) #read SVT



    MdioWr(0x9842, 0xB200)# kick off LVT read
    MdioWr(0x9842, 0xF200)
    starttime=time.time()
    while (MdioRd(0x9843) == 0): # check for done
        if time.time()-starttime>timeout:
            timeout_check[1]=1
    LVT = rregBits(0x9843,[14,0]) # read SVT


    MdioWr(0x9842, 0xB400) # kick off ULVT read
    MdioWr(0x9842, 0xF400)
    starttime=time.time()
    while (MdioRd(0x9843)==0): # check for done
        if time.time()-starttime>timeout:
            timeout_check[2]=1
    ULVT = rregBits(0x9843,[14,0])

    if timeout_check[0]: SVT = -1
    if timeout_check[1]: LVT = -1
    if timeout_check[2]: ULVT = -1
    
    print_dict = {} 
    print_dict[0]=['SVT',SVT]
    print_dict[1]=['LVT',LVT]
    print_dict[2]=['ULVT',ULVT]
    if print_en:amn_print(print_dict,'both')
    return SVT,LVT,ULVT
    
def read_dtl_phase(lane):
    return chip.PAM100[lane].read_phase1


def temp_ramp_test(temp=31):  
    for i in range(31):
        t = 2
        temp = 31
        #Add temperature controller code here
        #tc.temp = temp - i
        for j in range((20-t)/t+1):
            x = ber_postFECstats(hfilename='hist_file.txt', t=5, flag=True,print_en=False)
            #Replace with case temp measurement code here
            #this_temp = tc.temp
            print(i, j, fw_reg(13), this_temp, fw_temp(), agcgain_p100(), dfe_p100(), dac_p100(), ffe_cm1_p100(), x)
    startFECstats
       
       
def fw_host_esnr(lane=0):   
    print('If channel conditions change, lane reset is required')
    print('Must be in pam4 mode')
    ledge = edge(lane=lane,print_en=False)
    if(ledge>6 or ledge <1):
        print("illegal edge value, returning -1")
        return -1
    escale = (fw_eye(lane=lane,print_en=0)[0]/300.0)
    return round((fw_info(2,13,lane, print_en=0)*escale)/256.0,2)
    
def fw_line_snr_all_phase(lane=0):
    nrz=bool(chip.RX_DIG_REG[lane].reg_nrz_en)
    cmd = 0x8000 + ((0x0D&0xf)<<4) + lane
    fw_cmd(cmd)

    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    snr_ph0 = [Dove_debug_signed(lane, 2, 1060+i) for i in range(12)]
    snr_ph1 = [Dove_debug_signed(lane, 2, 1072+i) for i in range(12)]
    snr_ph2 = [Dove_debug_signed(lane, 2, 1084+i) for i in range(12)]
    snr_ph3 = [Dove_debug_signed(lane, 2, 1096+i) for i in range(12)]
    d0s = [0] if nrz else [2, 1, 0]
    d1s = [0, 3] if nrz else [0, 1, 2, 3]
    #for phase in range(4):
    #    print("###### Phase%2d ######.....|" % phase),
    #    print('')
    for d0 in d0s:
        for d1 in d1s:
            print(snr_ph0[d0*4+d1]/10.0, end=' ')
        print(("     "), end=' ')
        print((' |'), end=' ')
        for d1 in d1s:
            print(snr_ph1[d0*4+d1]/10.0, end=' ')
        print(("     "), end=' ')
        print((' |'), end=' ')
        for d1 in d1s:
            print(snr_ph2[d0*4+d1]/10.0, end=' ')
        print(("     "), end=' ')
        print((' |'), end=' ')
        for d1 in d1s:
            print(snr_ph3[d0*4+d1]/10.0, end=' ')
        print(("     "), end=' ')
        print((' |'), end=' ')
        print('')
    #for i in range(4):
    #    print("---------------------.....|"),
    #    print('')

def fw_line_snr(lane=0):
    nrz=bool(chip.RX_DIG_REG[lane].reg_nrz_en)
    cmd = 0x8000 + ((0x0D&0xf)<<4) + lane
    fw_cmd(cmd)

    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    snr_ph0 = [Dove_debug_signed(lane, 2, 1060+i) for i in range(12)]

    d0s = [0] if nrz else [2, 1, 0]
    d1s = [0, 3] if nrz else [0, 1, 2, 3]

    for d0 in d0s:
        for d1 in d1s:
            print(snr_ph0[d0*4+d1]/10.0, end=' ')
        print("     ")
    return round(sum(snr_ph0)/120.0,2)



def fw_sd_window_len(win=None): 
    #Determines the length of SD window for Line side RX
    #Setting of 10 is recommended for better link stability at low optical power
    #Setting of 7 is recommended for better squelch time at high optical power
    if(win==None):
        return(fw_reg(140))
    fw_reg(140,win)
    
def fw_ltp(lane=0,d0=0):
    mu1=5
    cmd = 0x8000 + ((d0&0xf)<<8) + ((0x0E&0xf)<<4) + lane
    fw_cmd(cmd)

    cmd = 0x8000 + ((0x0f&0xf)<<4) + lane
    fw_cmd(cmd)
    status = chip.MdioRd(REG_CMD_DETAL)
    while (status&(1<<lane)) != 0 :
        fw_cmd(cmd)
        status = chip.MdioRd(REG_CMD_DETAL)
    cmis_p = [Dove_debug_signed(lane, 2, 1110+i) for i in range(4)]
    cmis_v = [Dove_debug_signed(lane, 2, 1114+i) for i in range(3)]

    vcnt = 2.0 ** (12 - mu1 + 10) / (2 ** (12 - mu1 + 10) + 2 ** 32)
    ltp = 10 * np.log10(min([(0.6/cmis_p[i+1] + 0.6/cmis_p[i])/2.0/(vcnt/cmis_v[i]) for i in range(3)]))*256 

    print(('CMIS_LTP=', ltp))

    return ltp



def linkup_time_line_test_mission(delay=0.05,flip=0,frac0=0,frac1=0):
    """
    use this to test ultra fast link up mode
    assumes self loopback and configured in mission mode
    also has ppm flipping mechanism
    """
    if flip:nfrac= frac0
    else:nfrac=frac1
    wreg(0x96a0, 0x2300) # DC pattern
    pll_frac_tx_p100(nfrac) # edit ppm
    time.sleep(delay)
    wreg(0x96a0, 0x8300) # back to mission mode 
    tt1 = time.time()

    while rregBits(0x9811,[10])!=1:pass#LOS
    tt2=time.time()
    while rregBits(0x9811,[8])!=1:pass # LOL
    tt3= time.time()
    print("LOS 0 -> 1 time:",tt2-tt1)
    print("LOL 0 -> 1 time:",tt3-tt2)
    print("total time:",tt3-tt1)
    time.sleep(1)
    print("ppm:",twos_to_int(chip.RX_DIG_TOP[0].read_freq_accu,13)/32) #reg0x004c[10:0]

    
def linkup_time_line_test_mission(delay=0.05):
    """
    use this to test ultra fast link up mode
    assumes self loopback and configured in mission mode
    """
    wreg(0x96a0, 0x2300) # DC pattern
    time.sleep(delay)
    wreg(0x96a0, 0x8300) # back to mission mode 
    tt1 = time.time()

    while rregBits(0x9811,[10])!=1:pass#LOS
    tt2=time.time()
    while rregBits(0x9811,[8])!=1:pass # LOL
    tt3= time.time()
    print("LOS 0 -> 1 time:",tt2-tt1)
    print("LOL 0 -> 1 time:",tt3-tt2)
    print("total time:",tt3-tt1)


def linkup_time_line_test_prbs(delay=0.05):
    """
    use this to test ultra fast link up mode
    assumes self loopback and configured in mission mode
    """
    wreg(0x96a0, 0x2300) # DC pattern
    time.sleep(delay)
    wreg(0x96a0, 0xeb00) # back to prbs mode
    tt1 = time.time()

    while rregBits(0x9811,[10])!=1:pass#LOS
    tt2=time.time()
    while rregBits(0x9811,[8])!=1:pass # LOL
    tt3= time.time()
    print("LOS 0 -> 1 time:",tt2-tt1)
    print("LOL 0 -> 1 time:",tt3-tt2)
    print("total time:",tt3-tt1)



def linkup_time_hosttest(t=30, delay=0.1, lane=1):
    wregBits(0x80a0+(lane*0x200), [15,8], 0x23)
    time.sleep(delay)
    wregBits(0x80a0+(lane*0x200), [15,8], 0xeb)
    #lane_reset_nrz(lane=1)
    tt=time.time()
    #time.sleep(0.1)
    #Slice(0,3,mdio=True)#DUT board
    for i in range(t):
        print(hex(rreg(0x9811)),datetime.datetime.now().strftime('%H:%M:%S.%f'),'T=',time.time()-tt, fw_rst_cnt(lane=lane), fw_info(2,0,1))
        time.sleep(0.01) 

def read_phase_all_nrz(lane=0):
    data0 = phase0_nrz(lane=lane)
    data1 = phase1_nrz(lane=lane)
    data2 = phase2_nrz(lane=lane)
    data3 = phase3_nrz(lane=lane)
    return [data0,data1,data2,data3]

def read_phase0_unsigned(lane=0):
    return chip.PLL[lane].vdacclkphase0
    
def phase0_nrz(val=None,lane=0):
    if val!=None:chip.PLL[lane].vdacclkphase0 =  bin_gray(val+64)
    return gray_bin(chip.PLL[lane].vdacclkphase0)-64
    
def phase1_nrz(val=None,lane=0):
    if val!=None:
        chip.NRZ50[lane].reg_OWEN_theta2 = 1
        chip.NRZ50[lane].reg_OW_theta2_acc = int_to_twos(val,7)
    n =  (chip.NRZ50[lane].read_theta2_acc)
    if n >= 64:
        return chip.NRZ50[lane].reg_OWEN_theta2,n-128
    else:
        return chip.NRZ50[lane].reg_OWEN_theta2,n
        
def phase2_nrz(val=None,lane=0):
    if val!=None:
        chip.NRZ50[lane].reg_OWEN_theta3 = 1#
        chip.NRZ50[lane].reg_OW_theta3_acc = int_to_twos(val,7)
    n= (chip.NRZ50[lane].read_theta3_acc)
    if n >= 64:
        return chip.NRZ50[lane].reg_OWEN_theta3,n-128
    else:
        return chip.NRZ50[lane].reg_OWEN_theta3,n
        
def phase3_nrz(val=None,lane=0):
    if val!=None:
        chip.NRZ50[lane].reg_OWEN_theta4 = 1
        chip.NRZ50[lane].reg_OW_theta4_acc = int_to_twos(val,7)
    n = (chip.NRZ50[lane].read_theta4_acc)
    if n >= 64:
        return chip.NRZ50[lane].reg_OWEN_theta4,n-128
    else:
        return chip.NRZ50[lane].reg_OWEN_theta4,n

def read_phase_all(lane=0):
    data0 =  phase0(lane=lane)
    data1 =phase1(lane=lane)
    data2 =phase2(lane=lane)
    data3 =phase3(lane=lane)
    return [data0,data1,data2,data3]
    
def read_phase0_unsigned(lane=0):
    return chip.PLL[lane].vdacclkphase0

def phase0(val=None,lane=0):
    if val !=None:chip.PLL[lane].vdacclkphase0 = bin_gray(val+64)
    return gray_bin(chip.PLL[lane].vdacclkphase0)-64

def phase1(val=None,lane=0):
    if val !=None:
        chip.PAM100[lane].OWEN_theta2_acc = 1
        chip.PAM100[lane].OW_theta2_acc = int_to_twos(val,7)
    n = chip.PAM100[lane].read_theta2
    if n >= 64:
        return chip.PAM100[lane].OWEN_theta2_acc,n-128
    else:
        return chip.PAM100[lane].OWEN_theta2_acc,n

def phase2(val=None,lane=0):
    if val !=None:
        chip.PAM100[lane].OWEN_theta3_acc = 1
        chip.PAM100[lane].OW_theta3_acc = int_to_twos(val,7)
    n = chip.PAM100[lane].read_theta3
    if n >= 64:
        return chip.PAM100[lane].OWEN_theta3_acc,n-128
    else:
        return chip.PAM100[lane].OWEN_theta3_acc,n

def phase3(val=None,lane=0):
    if val !=None:
        chip.PAM100[lane].OWEN_theta4_acc = 1
        chip.PAM100[lane].OW_theta4_acc = int_to_twos(val,7)
    n = chip.PAM100[lane].read_theta4
    if n >= 64:
        return chip.PAM100[lane].OWEN_theta4_acc,n-128
    else:
        return chip.PAM100[lane].OWEN_theta4_acc,n

def phase0_p100(val=None,lane=0):
    if val!=None:chip.ANA_TOP_REG[lane].vdacclkphase0 = bin_gray(val+64)   
    return gray_bin(chip.ANA_TOP_REG[lane].vdacclkphase0)-64
    
def phase1_p100(val=None,lane=0):
    if val!=None:
        chip.RX_DIG_TOP[lane].reg_OWEN_theta1_acc = 1
        chip.RX_DIG_TOP[lane].reg_OW_theta1_acc = int_to_twos(val,7)
        
    n =  chip.RX_DIG_TOP[lane].read_theta1_acc
    if n >= 64:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta1_acc,n-128
    else:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta1_acc,n
    
def phase2_p100(val=None,lane=0):
    if val!= None:
        chip.RX_DIG_TOP[lane].reg_OWEN_theta2_acc = 1
        chip.RX_DIG_TOP[lane].reg_OW_theta2_acc = int_to_twos(val,7)
    n =  chip.RX_DIG_TOP[lane].read_theta2_acc
    if n >= 64:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta2_acc,n-128
    else:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta2_acc,n
    
def phase3_p100(val=None,lane=0):
    if val != None:
        chip.RX_DIG_TOP[lane].reg_OWEN_theta3_acc = 1
        chip.RX_DIG_TOP[lane].reg_OW_theta3_acc = int_to_twos(val,7)
    n =  chip.RX_DIG_TOP[lane].read_theta3_acc
    if n >= 64:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta3_acc,n-128
    else:
        return chip.RX_DIG_TOP[lane].reg_OWEN_theta3_acc,n

def read_phase_all_p100(lane=0):
    data0 = phase0_p100(lane=lane)
    data1 = phase1_p100(lane=lane)
    data2 = phase2_p100(lane=lane)
    data3 = phase3_p100(lane=lane)
    return [data0,data1,data2,data3]


def get_pam4_dfe(lane=0):
    lane_obj = chip.PAM100[lane]
    ths_sel_list = [x for x in range(12)]
    ths_list = []

    for val in ths_sel_list:
        lane_obj.Ths_q_sel = val #wregBits (pam4_dfe_sel_addr, pam4_dfe_sel_bit_loc, val)
        time.sleep(0.01)
        readout = lane_obj.read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc)
        readout2 = lane_obj.read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc)
        if readout == readout2:
            result = ((float(readout)/2048.0)+1.0) % 2.0 - 1.0
            #print("\n%2d 0x%04X %6.3f"%(val,readout,result)),
        else:
            readout = lane_obj.read_Ths_q #rregBits(pam4_dfe_read_addr, pam4_dfe_read_bit_loc)
            result = ((float(readout)/2048.0)+1.0) % 2.0 - 1.0
            #print("\n*%2d 0x%04X %6.3f"%(val,readout,result)),
        ths_list.append(result)
      
    f0 = (-3.0/16.0)*((ths_list[0]-ths_list[2])+(ths_list[3]-ths_list[5])+(ths_list[6]-ths_list[8])+(ths_list[9]-ths_list[11]))
    f1 = (-3.0/20.0)*((ths_list[0]+ths_list[1]+ths_list[2]-ths_list[9]-ths_list[10]-ths_list[11])+(1.0/3.0)*(ths_list[3]+ths_list[4]+ths_list[5]-ths_list[6]-ths_list[7]-ths_list[8]))

    return f0, f1, ths_list  
    
def get_pam4_dfe_ths(lane=0):
    lane_obj = chip.PAM100[lane]
    lane_obj.toSM_EM_enable = 1
    for i in range(5000):
        if lane_obj.read_state_number_q >= 0x18:
            break
    else:
        print("EM mode wait timeout...")
    f0, f1, ths_list = get_pam4_dfe()
    lane_obj.toSM_EM_enable = 0
    return f0, f1, ths_list

def read_margin(lane=0):
    """read margin command

    Args:
        lane (int, optional): target lane
    """    
    for i in range(12):
        chip.PAM100[lane].plus_margin_sel = i #reg0x0088[15:12]
        chip.PAM100[lane].minus_margin_sel = i #reg0x0088[11:8]
        plus_margin = chip.PAM100[lane].read_plus_margin_q #reg0x0032[15:4]
        if plus_margin > (2**11)-1:
            plus_margin -= 2**12
        minus_margin = chip.PAM100[lane].read_minus_margin_q #reg0x0032[3:0]=read_minus_margin_q[11:8],reg0x0033[15:8]=read_minus_margin_q[7:0]
        if minus_margin > (2**11)-1:
            minus_margin -= 2**12
        print((plus_margin, minus_margin, plus_margin-minus_margin))
    print('')

def supercal(en = None,lane=0):
    lane_obj = chip.PAM100[lane]
    if en == None:
        mu = lane_obj.OW_mu_offset_q
        return (mu == 3)
    elif en == 0:
        lane_obj.OW_mu_offset_q = 0
        lane_obj.OWEN_mu_offset_q = 1
    else:
        lane_obj.OW_mu_offset_q = 3
        lane_obj.OWEN_mu_offset_q = 1