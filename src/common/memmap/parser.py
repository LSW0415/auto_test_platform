"""
 ******************************************************************************
 * COPYRIGHT:
 *   Panda.Xiong (yaxi1984@gmail.com)
 * DESCRIPTION:
 *   Memmap parser.
 * HISTORY:
 *   2016/01/29        Panda.Xiong           Create
******************************************************************************
"""

import os
import math
import string
import xlrd
import collections
from common import logger
from common import converter


class LMA(object):
    'LMA(Logical-Memory-Address) related'

    def __init__(self):
        # memory LMA type
        self.LMA_TYPE_RAM     = 0       # LMA type: RAM
        self.LMA_TYPE_ROM     = 1       # LMA type: ROM
        self.LMA_TYPE_VIRTUAL = 2       # LMA type: VIRTUAL

        self.type  = self.LMA_TYPE_RAM  # LMA type
        self.start = 0                  # LMA start address
        self.end   = 0                  # LMA end address


class VMA(object):
    'VMA(Virtual-Memory-Address) related'

    def __init__(self):
        # VMA label
        self.LABEL_I2C        = 'I2CM'          # I2C
        self.LABEL_MDIO       = 'MDIOM'         # MDIO
        # memory page type definition
        self.PAGE_TYPE_DIRECT = 0               # direct page
        self.PAGE_TYPE_EXTEND = 1               # extend page
        # memory type definition
        self.TYPE_UNIT        = 0               # unit(s)
        self.TYPE_BIT         = 1               # bit(s)

        self.label     = self.LABEL_I2C         # VMA label
        self.addr      = 0                      # VMA slave address
        self.page_type = self.PAGE_TYPE_DIRECT  # VMA page type
        self.page      = 0                      # VMA page: for direct page, page start offset; for extend page, page extend id.
        self.type      = self.TYPE_UNIT         # VMA type
        self.offset    = 0                      # VMA offset: for bit(s) memory, this is the parent memory unit offset.
        self.bit       = 0                      # VMA start bit: only valid for bit(s) memory.
        self.len       = 0                      # VMA length: for unit(s) memory, memory unit length; for bit(s) memory, memory bit width.


class Password(object):
    'password related'

    def __init__(self):

        # password level definition
        self.PWD_LEVEL_NA      = -1
        self.PWD_LEVEL_NORMAL  = 0x00
        self.PWD_LEVEL_UserRO  = 0x01
        self.PWD_LEVEL_UserRW  = 0x02
        self.PWD_LEVEL_OEM     = 0x04
        self.PWD_LEVEL_FACTORY = 0x08
        self.PWD_LEVEL_DIAG    = 0x10

        # password level table
        self._level_table = {}
        self._level_table['NA']      = self.PWD_LEVEL_NA
        self._level_table['NORMAL']  = self.PWD_LEVEL_NORMAL
        self._level_table['USERRO']  = self.PWD_LEVEL_UserRO
        self._level_table['USERRW']  = self.PWD_LEVEL_UserRW
        self._level_table['OEM']     = self.PWD_LEVEL_OEM
        self._level_table['FACTORY'] = self.PWD_LEVEL_FACTORY
        self._level_table['DIAG']    = self.PWD_LEVEL_DIAG

        # init read/write password level
        self.read_level  = self.PWD_LEVEL_NA
        self.write_level = self.PWD_LEVEL_NA


class Parser(object):
    'memmap parser related'

    def __init__(self, memmap_name, log_level=logger.WARN, name='MemmapParser'):

        self._name = name
        self._log = logger.Logger(self._name, log_level)

        # check memmap existence
        if not os.path.isfile(memmap_name):
            print(os.path)
            print('\n')
            raise Exception('memmap does not exist: "%s"' % memmap_name)

        self._ram_base = 0
        self._rom_base = 0

        # create an empty dictionary
        self._memtable = collections.OrderedDict()

        self._log.Info('----- memmap parsing start -----')
        self._log.Info('memmap="%s"' % memmap_name)

        # parse memmap
        self.parseMemmap(memmap_name)

        self._log.Info('----- memmap parsing end   -----')

    def SetLogLevel(self, level):
        'set log level'

        self._log.setLevel(level)

    def _parseLMA(self, s_lma):
        'parse LMA'

        lma = LMA()
        if s_lma.startswith(r'VIRTUAL.'):
            lma.type = lma.LMA_TYPE_VIRTUAL
        else:
            if s_lma.startswith(r'RAM.'):
                lma.type = lma.LMA_TYPE_RAM
                lma_base = self._ram_base
            elif s_lma.startswith(r'ROM.'):
                lma.type = lma.LMA_TYPE_ROM
                lma_base = self._rom_base
            else:
                raise Exception('Invalid LMA (1): %s' % s_lma)

            ss_addr = s_lma[4:].split('-')
            try:
                lma.start = lma_base + converter.ToInt(ss_addr[0], 16)
                lma.end   = lma_base + converter.ToInt(ss_addr[1], 16)
            except:
                raise Exception('Invalid LMA (2): %s' % s_lma)

        return lma

    def _parseVMA(self, s_vma):  # 解析VMA
        'parse VMA'
        # convert to upper characters, for easier parsing
        # 转换为大写字符，以便更容易解析
        s_vma = s_vma.upper()

        vma = VMA()
        # check memory category
        if s_vma[0:4] == 'I2C.':
            # I2C memory
            vma.label = vma.LABEL_I2C
            s_vma = s_vma[4:]
        elif s_vma[0:5] == 'MDIO.':
            # MDIO memory
            vma.label = vma.LABEL_MDIO
            s_vma = s_vma[5:]
        else:
            raise Exception('Invalid VMA (0): %s' % s_vma)

        # check whether VMA string is valid
        valid_char_table = ['0','1','2','3','4','5','6','7','8','9',
                            'A','B','C','D','E','F',
                            '[',']','.','-']
        for i in range(len(s_vma)):
            if not s_vma[i] in valid_char_table:
                raise Exception('Invalid VMA (1): %s' % s_vma)

        # split input address string
        ss_parse = s_vma.split('.')

        # get memory address & page
        if (len(ss_parse) != 2) and (len(ss_parse) != 3):
            raise Exception('Invalid VMA (2): %s' % s_vma)

        # get memory offset & length
        if ss_parse[1].find('-') == -1:
            # memory length is 1 unit
            vma.offset = int(ss_parse[1], 16)
            vma.len    = 1
        else:
            # memory length is over 1 unit
            if len(ss_parse) == 3:
                raise Exception('Invalid VMA (3): %s' % s_vma)
            ss_offset = ss_parse[1].split('-')
            vma.offset = int(ss_offset[0], 16)
            vma.len    = int(ss_offset[1], 16) - vma.offset + 1

        if ss_parse[0].find('[') == -1:
            # direct page
            vma.addr      = int(ss_parse[0], 16)
            vma.page_type = vma.PAGE_TYPE_DIRECT
            vma.page      = vma.offset & 0xFF80
        else:
            # extend page
            addr_end_id   = ss_parse[0].index('[')
            page_end_id   = ss_parse[0].index(']')
            vma.addr      = int(ss_parse[0][0:addr_end_id], 16)
            vma.page_type = vma.PAGE_TYPE_EXTEND
            if ss_parse[0].find('-') == -1:
                # 1 extend page
                vma.page  = int(ss_parse[0][addr_end_id+1:page_end_id], 16)
            else:
                # multiple extend page
                if vma.len != 0x80:
                    raise Exception('Invalid VMA (4): %s' % s_vma)
                page_head = int(ss_parse[0][addr_end_id+1:ss_parse[0].index('-')], 16)
                page_tail = int(ss_parse[0][ss_parse[0].index('-')+1:page_end_id], 16)
                vma.page  = page_head
                vma.len   = (page_tail - page_head + 1) * vma.len

        # get memory bit
        if len(ss_parse) == 2:
            # unit(s) memory
            vma.type = vma.TYPE_UNIT
            vma.bit = 0
        else:
            # bit(s) memory
            vma.type = vma.TYPE_BIT
            ss_bit = ss_parse[2].split('-')
            vma.bit = int(ss_bit[0], 16)
            if len(ss_bit) == 1:
                # memory length is 1 bit
                vma.len = 1
            else:
                # memory length is over 1 bit
                vma.len = int(ss_bit[1], 16) - vma.bit + 1

        return vma

    def _parseFormat(self, s_fmt):
        'parse memory format'

        # TODO(Panda.Xiong): parse memory format.
        return s_fmt.replace('\n', ' ').replace('\r', ' ')

    def _parseDescription(self, s_desc):
        'parse memory description'

        # TODO(Panda.Xiong): parse memory description.
        return s_desc.replace('\n', ' ').replace('\r', ' ').strip()

    def _parseDefault(self, s_default, vma):
        'parse memory default value'

        width = 1
        if vma.label == vma.LABEL_I2C:
            width = 1
        elif vma.label == vma.LABEL_MDIO:
            width = 2
        else:
            raise Exception('Unsupported memory category!')

        if s_default == '--':
            # page field (no default value)
            return None
        elif s_default == 'RT':
            # real-time field
            return 0x0
        elif vma.type == vma.TYPE_BIT:
            # bit field
            return converter.ToInt(s_default,16)
        elif s_default[-1] == 's':
            # plural field
            s_value = s_default[:-1]

            if len(s_value) % 2 != 0:
                raise Exception('Invalid default field (1): %s' % s_default)
            elif ((vma.len*width) % (len(s_value)/2)) != 0:
                raise Exception('Invalid default field (2): %s' % s_default)

            # convert to normal field
            count = math.floor((vma.len*width) / (len(s_value)/2))
            s_value = s_value * count
        else:
            # normal field
            s_value = s_default

        # parsing default field
        if len(s_value) != vma.len*width*2:
            raise Exception('Invalid default field (3): %s' % s_default)
        tmp_table = []
        for i in range(vma.len):
            s_val = s_value[(i+0)*width*2 : (i+1)*width*2]
            tmp_table.append(converter.ToInt(s_val,16))
        return tmp_table

    def _parsePassword(self, s_pwd):
        'parse memory password'

        ss_pwd = s_pwd.upper().split('/')
        if len(ss_pwd) != 2:
            raise Exception('Invalid password field (0): %s' % s_pwd)

        pwd = Password()
        try:
            pwd.read_level  = pwd._level_table[ss_pwd[0]]
            pwd.write_level = pwd._level_table[ss_pwd[1]]
        except:
            raise Exception('Invalid password field (1): %s' % s_pwd)

        return pwd

    def _validatePage(self, s_name, page_info):
        'validate page information'

        # check whether this page is recorded
        if s_name in self._memtable.keys():
            raise Exception('Duplicate page detected: "%s"' % s_name)

        # check LMA
        lma = page_info['lma']
        if lma.type == lma.LMA_TYPE_VIRTUAL:
            # virtual page, no need to check
            return
        if lma.start > lma.end:
            raise Exception('Invalid page LMA(0): %#X-%#X'
                            % (lma.start, lma.end))
        for _s_name in self._memtable.keys():
            _mem_info = self._memtable[_s_name]

            if 'lma' in _mem_info:
                _lma = _mem_info['lma']
                if (lma.start <= _lma.end) and (lma.end >= _lma.start):
                    raise Exception('Overlapped page LMA: "%s" '
                                    '\n\r (Overlapped with "%s")'
                                    % (s_name, _s_name))

        # TODO: check VMA

    def _validateMemory(self, s_name, mem_info):
        'validate memory information'

        # check whether this memory is recorded
        if s_name in self._memtable.keys():
            raise Exception('Duplicate memory detected: "%s"' % s_name)

        # check memory offset/bit/length boundary
        vma = mem_info['vma']
        if vma.len <= 0:
            raise Exception('Invalid memory (bit) length: %#X' % vma.len)
        if vma.label == vma.LABEL_I2C:
            if (vma.page_type == vma.PAGE_TYPE_EXTEND) and (vma.offset < 0x80):
                raise Exception('Invalid memory offset: %#X' % vma.offset)
            if vma.offset >= 0x100:
                raise Exception('Invalid memory offset: %#X' % vma.offset)
            if vma.bit >= 0x8:
                raise Exception('Invalid memory bit: %#X' % vma.bit)
            if (vma.type == vma.TYPE_UNIT) and (vma.len > 0x100) and not s_name.startswith('LUT_'):
                raise Exception('Invalid memory length: %#X' % vma.len)
            elif (vma.type == vma.TYPE_BIT) and (vma.len > 0x8):
                raise Exception('Invalid memory bit length: %#X' % vma.len)
            elif (vma.type == vma.TYPE_BIT) and (vma.bit+vma.len > 0x8):
                raise Exception('Invalid memory bit length: %#X' % vma.len)
        elif vma.label == vma.LABEL_MDIO:
            if vma.offset >= 0x10000:
                raise Exception('Invalid memory offset: %#X' % vma.offset)
            if vma.bit >= 0x10:
                raise Exception('Invalid memory bit: %#X' % vma.bit)
            if (vma.type == vma.TYPE_UNIT) and (vma.len > 0x10000):
                raise Exception('Invalid memory length: %#X' % vma.len)
            elif (vma.type == vma.TYPE_BIT) and (vma.len > 0x10):
                raise Exception('Invalid memory bit length: %#X' % vma.len)
            elif (vma.type == vma.TYPE_BIT) and (vma.bit+vma.len > 0x10):
                raise Exception('Invalid memory bit length: %#X' % vma.len)

        # check every memory information,
        #  whether the input memory address is overlapped with others.
        for _s_name in self._memtable.keys():
            _mem_info = self._memtable[_s_name]
            if 'lma' in _mem_info:
                # non-memory
                continue
            _vma = _mem_info['vma']

            if (vma.label==_vma.label) and (vma.addr==_vma.addr) and (vma.type==_vma.type):
                # cross page, do nothing
                if (vma.page_type!=_vma.page_type) or (vma.page!=_vma.page):
                    continue

                if vma.type == vma.TYPE_UNIT:
                    # memory unit(s)
                    vma_info_start  = vma.offset
                    vma_info_end    = vma_info_start + vma.len - 1
                    _vma_info_start = _vma.offset
                    _vma_info_end   = _vma_info_start + _vma.len - 1
                    if ((vma_info_start <= _vma_info_end) and
                            (_vma_info_start <= vma_info_end)):
                        raise Exception('Overlapped memory address: "%s" '
                                        '\n\r (Overlapped with "%s")'
                                        % (s_name, _s_name))
                elif vma.type == vma.TYPE_BIT:
                    # memory bit(s)
                    if vma.offset == _vma.offset:
                        vma_info_start  = vma.bit
                        vma_info_end    = vma_info_start + vma.len - 1
                        _vma_info_start = _vma.bit
                        _vma_info_end   = _vma_info_start + _vma.len - 1
                        if ((vma_info_start <= _vma_info_end) and
                                (_vma_info_start <= vma_info_end)):
                            raise Exception('Overlapped memory address: "%s" '
                                            '\n\r (Overlapped with "%s")'
                                            % (s_name, _s_name))
                else:
                    raise Exception('Internal Error')

    def parsePage(self, s_name, mem_data):
        'parse page'

        # parse page information
        page_info = {}
        lma     = self._parseLMA(s_name)                    # page LMA
        vma     = self._parseVMA(str(mem_data[0]))          # page VMA
        fmt     = self._parseFormat(str(mem_data[1]))       # page format
        desc    = self._parseDescription(str(mem_data[2]))  # page description
        default = self._parseDefault(str(mem_data[3]), vma) # page default value
        pwd     = self._parsePassword(str(mem_data[4]))     # page password
        page_info['lma']         = lma
        page_info['vma']         = vma
        page_info['format']      = fmt
        page_info['description'] = desc
        page_info['default']     = default
        page_info['password']    = pwd

        # validate page information
        self._validatePage(s_name, page_info)

        # logging
        self._log.Debug('"%s" :' % s_name)
        self._log.Debug(' LMA :')
        self._log.Debug('  type     : %#X'  % lma.type)
        self._log.Debug('  start    : %#X'  % lma.start)
        self._log.Debug('  end      : %#X'  % lma.end)
        self._log.Debug(' VMA :')
        self._log.Debug('  category : %s'   % vma.label)
        self._log.Debug('  addr     : %#X'  % vma.addr)
        self._log.Debug('  page type: %#X'  % vma.page_type)
        self._log.Debug('  page     : %#X'  % vma.page)
        self._log.Debug('  type     : %#X'  % vma.type)
        self._log.Debug('  offset   : %#X'  % vma.offset)
        self._log.Debug('  bit      : %#X'  % vma.bit)
        self._log.Debug('  len      : %#X'  % vma.len)
        self._log.Debug(' Format :')
        self._log.Debug('  format   : "%s"' % fmt)
        self._log.Debug(' Description :')
        self._log.Debug('  desc     : "%s"' % desc)
        self._log.Debug(' Password :')
        self._log.Debug('  read   : %#X' % pwd.read_level)
        self._log.Debug('  write  : %#X' % pwd.write_level)

        return page_info

    def parseMemory(self, s_name, mem_data):
        'parse memory'

        # parse memory information
        mem_info = {}
        vma      = self._parseVMA(str(mem_data[0]))             # memory VMA
        fmt      = self._parseFormat(str(mem_data[1]))          # memory format
        desc     = self._parseDescription(str(mem_data[2]))     # memory description
        default  = self._parseDefault(str(mem_data[3]), vma)    # memory default value
        pwd      = self._parsePassword(str(mem_data[4]))        # memory password
        mem_info['vma']         = vma
        mem_info['format']      = fmt
        mem_info['description'] = desc
        mem_info['default']     = default
        mem_info['password']    = pwd

        # validate memory information
        self._validateMemory(s_name, mem_info)

        # logging
        self._log.Debug('Memory "%s" :' % s_name)
        self._log.Debug(' VMA :')
        self._log.Debug('  category : %s'   % vma.label)
        self._log.Debug('  addr     : %#X'  % vma.addr)
        self._log.Debug('  page type: %#X'  % vma.page_type)
        self._log.Debug('  page     : %#X'  % vma.page)
        self._log.Debug('  type     : %#X'  % vma.type)
        self._log.Debug('  offset   : %#X'  % vma.offset)
        self._log.Debug('  bit      : %#X'  % vma.bit)
        self._log.Debug('  len      : %#X'  % vma.len)
        self._log.Debug(' Format :')
        self._log.Debug('  format   : "%s"' % fmt)
        self._log.Debug(' Description :')
        self._log.Debug('  desc     : "%s"' % desc)
        self._log.Debug(' Default :')
        if vma.type == vma.TYPE_BIT:
            self._log.Debug('  default  : %s' % converter.ToStr(default, '%X'))
        elif vma.type == vma.TYPE_UNIT:
            if vma.label == vma.LABEL_I2C:
                self._log.Debug('  default  : %s' % converter.ToStr(default, '%02X'))
            elif vma.label == vma.LABEL_MDIO:
                self._log.Debug('  default  : %s' % converter.ToStr(default, '%04X'))
        self._log.Debug(' Password :')
        self._log.Debug('  read   : %#X' % pwd.read_level)
        self._log.Debug('  write  : %#X' % pwd.write_level)

        return mem_info

    def parseMemmap(self, memmap_name):
        'parse memmap file'

        # open excel file
        try:
            self._xlBook = xlrd.open_workbook(memmap_name)
            self._sheet = self._xlBook.sheet_by_name('Memmap')
        except:
            raise Exception('Open memmap "%s" fail!' % memmap_name)

        # launch all memory definitions
        for row in range(1, self._sheet.nrows):
            # read memory data
            mem_data = self._sheet.row_values(row)

            # filter all leading & tailing spaces
            try:
                for column in range(len(mem_data)):
                    mem_data[column] = mem_data[column].strip()
            except:
                pass

            s_name = mem_data[0]
            if not s_name:
                # empty line, skip it
                continue

            # parse & record this memory
            try:
                self._log.Info('Parsing line [%d]: "%s"' % (row+1, s_name))
                if s_name.startswith(r'##'):
                    # memmap header
                    s_name = s_name[2:]
                    if   s_name.startswith(r'ROM_BASE='):
                        self._rom_base = converter.ToInt(s_name[9:], 16)
                    elif s_name.startswith(r'RAM_BASE='):
                        self._ram_base = converter.ToInt(s_name[9:], 16)
                    else:
                        raise Exception('Unsupported Memmap Header: %s' % s_name)
                elif s_name.startswith(r'#'):
                    # page
                    s_name = s_name[1:]
                    mem_info = self.parsePage(s_name, mem_data[1:])
                    self._memtable[s_name] = mem_info
                else:
                    # memory
                    mem_info = self.parseMemory(s_name, mem_data[1:])
                    self._memtable[s_name] = mem_info
            except Exception as e:
                import traceback
                self._log.Critical('Parse failed at line[%d]: \n\r%s'
                                   % (row+1, traceback.format_exc()))

                os.system('')
                print('\033[1;31;40m')
                print(' ' + '='*80)
                print(' Parse failed at line[%d]: ' % (row+1))
                print(' ' + '='*80)
                print('\033[0m', end='')
                raise Exception(traceback.format_exc())

    def GetTotalMemoryList(self):
        'get total memory list'

        return self._memtable.keys()

    def GetMemoryInformation(self, s_name):
        'get memory information'

        if s_name not in self._memtable:
            raise Exception('Memory "%s" can\'t be found!' % s_name)

        return self._memtable[s_name]

    def GetMemoryVMA(self, s_name):
        'get memory VMA(Virtual-Memory-Address)'

        mem_info = self.GetMemoryInformation(s_name)
        if 'vma' in mem_info:
            return mem_info['vma']
        else:
            raise Exception('No "VMA" for memory "%s"' % s_name)

    def GetMemoryFormat(self, s_name):
        'get memory format'

        mem_info = self.GetMemoryInformation(s_name)
        if 'format' in mem_info:
            return mem_info['format']
        else:
            raise Exception('No "format" for memory "%s"' % s_name)

    def GetMemoryDescription(self, s_name):
        'get memory description'

        mem_info = self.GetMemoryInformation(s_name)
        if 'description' in mem_info:
            return mem_info['description']
        else:
            raise Exception('No "description" for memory "%s"' % s_name)

    def GetMemoryDefault(self, s_name):
        'get memory default value'

        mem_info = self.GetMemoryInformation(s_name)
        if 'default' in mem_info:
            return mem_info['default']
        else:
            raise Exception('No "default" for memory "%s"' % s_name)

    def GetMemoryPassword(self, s_name):
        'get memory password'

        mem_info = self.GetMemoryInformation(s_name)
        if 'password' in mem_info:
            return mem_info['password']
        else:
            raise Exception('No "password" for memory "%s"' % s_name)
