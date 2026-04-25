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
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2019.01.08        Panda.Xiong          Create
 *
******************************************************************************
"""

from common.converter import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='OSW')

        # supported product table
        self._productTable = {
            'OSW-6101C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-6101C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     ----------                                       '
                '                IN1 (P1/White) ---> |    1x2   | ---> OUT1 (P2/Black)                 '
                '                                    | (OSW301) | ---> OUT2 (P3/Red)                   '
                '                                     ----------                                       '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # control size       (2B) : 32 bytes
                    0x00,0x02,   # total  index       (2B) : 2 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFF,0xFD,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xFE,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # status size       (2B) : 32 bytes
                    0x00,0x02,   # total  index      (2B) : 2 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x00,0x01,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x02,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-6102C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-6102C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     ----------                                       '
                '                IN1 (P1/White) ---> |    2x2   | ---> OUT1 (P2/Black)                 '
                '                IN2 (P3/Red)   ---> | (OSW301) | ---> OUT2 (P4/Blue)                  '
                '                                     ----------                                       '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x01,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # control size       (2B) : 32 bytes
                    0x00,0x02,   # total  index       (2B) : 2 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x01,0x00,0x00,   0xFF,0xFD,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xFE,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # status size       (2B) : 32 bytes
                    0x00,0x02,   # total  index      (2B) : 2 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x01,0x00,0x00,   0x00,0x01,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x02,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-6103C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-6103C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     -----------                                      '
                '                                    |           | ---> OUT1 (P1/Red)                  '
                '                IN (COM/White) ---> |    1x4    | ---> OUT2 (P2/Blue)                 '
                '                                    |  (OSW300) | ---> OUT3 (P3/Black)                '
                '                                    |           | ---> OUT4 (P4/White)                '
                '                                     -----------                                      '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # control size       (2B) : 64 bytes
                    0x00,0x04,   # total  index       (2B) : 4 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFF,0xD7,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xDB,       # index 1
                    0x02,0x00,0x00,0x00,   0xFF,0xE7,       # index 2
                    0x03,0x00,0x00,0x00,   0xFF,0xEB,       # index 3

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # status size       (2B) : 64 bytes
                    0x00,0x04,   # total  index      (2B) : 4 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x00,0x14,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x18,       # index 1
                    0x02,0x00,0x00,0x00,   0x00,0x24,       # index 2
                    0x03,0x00,0x00,0x00,   0x00,0x28,       # index 3

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-6104C' : [
                # description
                '''
                '======================================================================================='
                '=                             OSW-6104C Internal Connection                           ='
                '======================================================================================='
                '                                                                                       '
                '      IN1      ----------  (P2/Black)      (P4/Blue)   ----------   (P1/White)         '
                '  ----------> |    1x2   | -------------------------> |    2x2   | ------------> OUT1  '
                '  (P1/White)  | (OSW301) | ----------     ----------> | (OSW303) | ------------> OUT2  '
                '               ----------  (P3/Red)  \   / (P2/Black)  ----------    (P3/Red)          '
                '                                      \ /                                              '
                '                                       x                                               '
                '                                      / \                                              '
                '      IN2      ----------  (P2/Black)/   \ (P1/White)  ----------   (P2/Black)         '
                '  ----------> |    1x2   | ----------     ----------> |    2x2   | ------------> OUT3  '
                '  (P1/White)  | (OSW304) | -------------------------> | (OSW305) | ------------> OUT4  '
                '               ----------  (P3/Red)         (P3/Red)   ----------   (P4/Blue)          '
                '                                                                                       '
                '======================================================================================='
                ''',

                # default control value(s)
                [0x00,0x01,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x80,   # control size       (2B) : 128 bytes
                    0x00,0x0C,   # total  index       (2B) : 12 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -   - Index -   ------ LCD -----    - OSW301 -    - OSW303 -   - OSW304 -    - OSW305 -
                    0x00,0x01,0x00,0x00,   0xFF,0x59,   #  0      IN1-OUT1,IN2-OUT2      P1-P2      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x00,0x02,0x00,0x00,   0xFF,0xA9,   #  1      IN1-OUT1,IN2-OUT3      P1-P2      P1-P4,P2-P3     P1-P3      P1-P4,P2-P3
                    0x00,0x03,0x00,0x00,   0xFF,0x69,   #  2      IN1-OUT1,IN2-OUT4      P1-P2      P1-P4,P2-P3     P1-P3      P1-P2,P3-P4
                    0x01,0x00,0x00,0x00,   0xFF,0x55,   #  3      IN1-OUT2,IN2-OUT1      P1-P2      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x01,0x02,0x00,0x00,   0xFF,0xA5,   #  4      IN1-OUT2,IN2-OUT3      P1-P2      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    0x01,0x03,0x00,0x00,   0xFF,0x65,   #  5      IN1-OUT2,IN2-OUT4      P1-P2      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x02,0x00,0x00,0x00,   0xFF,0x56,   #  6      IN1-OUT3,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x02,0x01,0x00,0x00,   0xFF,0x5A,   #  7      IN1-OUT3,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x02,0x03,0x00,0x00,   0xFF,0x66,   #  8      IN1-OUT3,IN2-OUT4      P1-P3      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x03,0x00,0x00,0x00,   0xFF,0x96,   #  9      IN1-OUT4,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P4,P2-P3
                    0x03,0x01,0x00,0x00,   0xFF,0x9A,   # 10      IN1-OUT4,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P4,P2-P3
                    0x03,0x02,0x00,0x00,   0xFF,0xA6,   # 11      IN1-OUT4,IN2-OUT3      P1-P3      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    #                                                                   - S0/S1 -    - S2/S3 -     - S4/S5 -     - S6/S7 -

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x80,   # status size       (2B) : 128 bytes
                    0x00,0x0C,   # total  index      (2B) : 12 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status -----    - Value -   - Index -   ------ LCD -----    - OSW301 -    - OSW303 -   - OSW304 -    - OSW305 -
                    0x00,0x01,0x00,0x00,   0x00,0x59,   #  0      IN1-OUT1,IN2-OUT2      P1-P2      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x00,0x02,0x00,0x00,   0x00,0xA9,   #  1      IN1-OUT1,IN2-OUT3      P1-P2      P1-P4,P2-P3     P1-P3      P1-P4,P2-P3
                    0x00,0x03,0x00,0x00,   0x00,0x69,   #  2      IN1-OUT1,IN2-OUT4      P1-P2      P1-P4,P2-P3     P1-P3      P1-P2,P3-P4
                    0x01,0x00,0x00,0x00,   0x00,0x55,   #  3      IN1-OUT2,IN2-OUT1      P1-P2      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x01,0x02,0x00,0x00,   0x00,0xA5,   #  4      IN1-OUT2,IN2-OUT3      P1-P2      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    0x01,0x03,0x00,0x00,   0x00,0x65,   #  5      IN1-OUT2,IN2-OUT4      P1-P2      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x02,0x00,0x00,0x00,   0x00,0x56,   #  6      IN1-OUT3,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x02,0x01,0x00,0x00,   0x00,0x5A,   #  7      IN1-OUT3,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x02,0x03,0x00,0x00,   0x00,0x66,   #  8      IN1-OUT3,IN2-OUT4      P1-P3      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x03,0x00,0x00,0x00,   0x00,0x96,   #  9      IN1-OUT4,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P4,P2-P3
                    0x03,0x01,0x00,0x00,   0x00,0x9A,   # 10      IN1-OUT4,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P4,P2-P3
                    0x03,0x02,0x00,0x00,   0x00,0xA6,   # 11      IN1-OUT4,IN2-OUT3      P1-P3      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    #                                                                   - M0/M1 -    - M2/M3 -     - M4/M5 -     - M6/M7 -

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-6108C' : [
                # description
                '''
                '==================================================================================================='
                '=                           OSW-6108C Internal Connection                                          '
                '==================================================================================================='
                '                                                             -----------                           '
                '                                                            |           | ---> OUT1 (P1/Red)       '
                '                                               (COM/White)  |    1x4    | ---> OUT2 (P2/Blue)      '
                '                                            --------------- |  (OSW300) | ---> OUT3 (P3/Black)     '
                '                                          /                 |           | ---> OUT4 (P4/White)     '
                '       IN       ----------  (P2/Black)   /                   -----------                           '
                '   ----------> |    1x2   | ------------                                                           '
                '   (P1/White)  | (OSW301) | ------------                                                           '
                '                ----------  (P3/Red)     \                   -----------                           '
                '                                          \    (COM/White)  |           | ---> OUT5 (P1/Red)       '
                '                                            --------------- |    1x4    | ---> OUT6 (P2/Blue)      '
                '                                                            |  (OSW302) | ---> OUT7 (P3/Black)     '
                '                                                            |           | ---> OUT8 (P4/White)     '
                '                                                             -----------                           '
                '==================================================================================================='
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # control size       (2B) : 64 bytes
                    0x00,0x08,   # total  index       (2B) : 8 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFD,0x55,       # index 0
                    0x01,0x00,0x00,0x00,   0xFD,0x59,       # index 1
                    0x02,0x00,0x00,0x00,   0xFD,0x65,       # index 2
                    0x03,0x00,0x00,0x00,   0xFD,0x69,       # index 3
                    0x04,0x00,0x00,0x00,   0xFD,0x56,       # index 4
                    0x05,0x00,0x00,0x00,   0xFD,0x96,       # index 5
                    0x06,0x00,0x00,0x00,   0xFE,0x56,       # index 6
                    0x07,0x00,0x00,0x00,   0xFE,0x96,       # index 7

                    # padding (unused)
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # status size       (2B) : 64 bytes
                    0x00,0x08,   # total  index      (2B) : 8 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x01,0x55,       # index 0
                    0x01,0x00,0x00,0x00,   0x01,0x59,       # index 1
                    0x02,0x00,0x00,0x00,   0x01,0x65,       # index 2
                    0x03,0x00,0x00,0x00,   0x01,0x69,       # index 3
                    0x04,0x00,0x00,0x00,   0x01,0x56,       # index 4
                    0x05,0x00,0x00,0x00,   0x01,0x96,       # index 5
                    0x06,0x00,0x00,0x00,   0x02,0x56,       # index 6
                    0x07,0x00,0x00,0x00,   0x02,0x96,       # index 7

                    # padding (unused)
                ],
            ],

            'OSW-1201C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-1201C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     ----------                                       '
                '                IN1 (P1/White) ---> |    1x2   | ---> OUT1 (P2/Black)                 '
                '                                    | (OSW301) | ---> OUT2 (P3/Red)                   '
                '                                     ----------                                       '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # control size       (2B) : 32 bytes
                    0x00,0x02,   # total  index       (2B) : 2 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFF,0xFD,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xFE,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # status size       (2B) : 32 bytes
                    0x00,0x02,   # total  index      (2B) : 2 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x00,0x01,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x02,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-1202C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-1202C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     ----------                                       '
                '                IN1 (P1/White) ---> |    2x2   | ---> OUT1 (P2/Black)                 '
                '                IN2 (P3/Red)   ---> | (OSW301) | ---> OUT2 (P4/Blue)                  '
                '                                     ----------                                       '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x01,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # control size       (2B) : 32 bytes
                    0x00,0x02,   # total  index       (2B) : 2 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x01,0x00,0x00,   0xFF,0xFD,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xFE,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x20,   # status size       (2B) : 32 bytes
                    0x00,0x02,   # total  index      (2B) : 2 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x01,0x00,0x00,   0x00,0x01,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x02,       # index 1

                    # padding (unused)
                    0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-1203C' : [
                # description
                '''
                '======================================================================================'
                '=                           OSW-1203C Internal Connection                             '
                '======================================================================================'
                '                                                                                      '
                '                                     -----------                                      '
                '                                    |           | ---> OUT1 (P1/Red)                  '
                '                IN (COM/White) ---> |    1x4    | ---> OUT2 (P2/Blue)                 '
                '                                    |  (OSW300) | ---> OUT3 (P3/Black)                '
                '                                    |           | ---> OUT4 (P4/White)                '
                '                                     -----------                                      '
                '                                                                                      '
                '======================================================================================'
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # control size       (2B) : 64 bytes
                    0x00,0x04,   # total  index       (2B) : 4 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFF,0xD7,       # index 0
                    0x01,0x00,0x00,0x00,   0xFF,0xDB,       # index 1
                    0x02,0x00,0x00,0x00,   0xFF,0xE7,       # index 2
                    0x03,0x00,0x00,0x00,   0xFF,0xEB,       # index 3

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # status size       (2B) : 64 bytes
                    0x00,0x04,   # total  index      (2B) : 4 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x00,0x14,       # index 0
                    0x01,0x00,0x00,0x00,   0x00,0x18,       # index 1
                    0x02,0x00,0x00,0x00,   0x00,0x24,       # index 2
                    0x03,0x00,0x00,0x00,   0x00,0x28,       # index 3

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-1204C' : [
                # description
                '''
                '======================================================================================='
                '=                             OSW-1204C Internal Connection                           ='
                '======================================================================================='
                '                                                                                       '
                '      IN1      ----------  (P2/Black)      (P4/Blue)   ----------   (P1/White)         '
                '  ----------> |    1x2   | -------------------------> |    2x2   | ------------> OUT1  '
                '  (P1/White)  | (OSW301) | ----------     ----------> | (OSW303) | ------------> OUT2  '
                '               ----------  (P3/Red)  \   / (P2/Black)  ----------    (P3/Red)          '
                '                                      \ /                                              '
                '                                       x                                               '
                '                                      / \                                              '
                '      IN2      ----------  (P2/Black)/   \ (P1/White)  ----------   (P2/Black)         '
                '  ----------> |    1x2   | ----------     ----------> |    2x2   | ------------> OUT3  '
                '  (P1/White)  | (OSW304) | -------------------------> | (OSW305) | ------------> OUT4  '
                '               ----------  (P3/Red)         (P3/Red)   ----------   (P4/Blue)          '
                '                                                                                       '
                '======================================================================================='
                ''',

                # default control value(s)
                [0x00,0x01,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x80,   # control size       (2B) : 128 bytes
                    0x00,0x0C,   # total  index       (2B) : 12 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -   - Index -   ------ LCD -----    - OSW301 -    - OSW303 -   - OSW304 -    - OSW305 -
                    0x00,0x01,0x00,0x00,   0xFF,0x59,   #  0      IN1-OUT1,IN2-OUT2      P1-P2      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x00,0x02,0x00,0x00,   0xFF,0xA9,   #  1      IN1-OUT1,IN2-OUT3      P1-P2      P1-P4,P2-P3     P1-P3      P1-P4,P2-P3
                    0x00,0x03,0x00,0x00,   0xFF,0x69,   #  2      IN1-OUT1,IN2-OUT4      P1-P2      P1-P4,P2-P3     P1-P3      P1-P2,P3-P4
                    0x01,0x00,0x00,0x00,   0xFF,0x55,   #  3      IN1-OUT2,IN2-OUT1      P1-P2      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x01,0x02,0x00,0x00,   0xFF,0xA5,   #  4      IN1-OUT2,IN2-OUT3      P1-P2      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    0x01,0x03,0x00,0x00,   0xFF,0x65,   #  5      IN1-OUT2,IN2-OUT4      P1-P2      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x02,0x00,0x00,0x00,   0xFF,0x56,   #  6      IN1-OUT3,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x02,0x01,0x00,0x00,   0xFF,0x5A,   #  7      IN1-OUT3,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x02,0x03,0x00,0x00,   0xFF,0x66,   #  8      IN1-OUT3,IN2-OUT4      P1-P3      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x03,0x00,0x00,0x00,   0xFF,0x96,   #  9      IN1-OUT4,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P4,P2-P3
                    0x03,0x01,0x00,0x00,   0xFF,0x9A,   # 10      IN1-OUT4,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P4,P2-P3
                    0x03,0x02,0x00,0x00,   0xFF,0xA6,   # 11      IN1-OUT4,IN2-OUT3      P1-P3      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    #                                                                   - S0/S1 -    - S2/S3 -     - S4/S5 -     - S6/S7 -

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x80,   # status size       (2B) : 128 bytes
                    0x00,0x0C,   # total  index      (2B) : 12 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status -----    - Value -   - Index -   ------ LCD -----    - OSW301 -    - OSW303 -   - OSW304 -    - OSW305 -
                    0x00,0x01,0x00,0x00,   0x00,0x59,   #  0      IN1-OUT1,IN2-OUT2      P1-P2      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x00,0x02,0x00,0x00,   0x00,0xA9,   #  1      IN1-OUT1,IN2-OUT3      P1-P2      P1-P4,P2-P3     P1-P3      P1-P4,P2-P3
                    0x00,0x03,0x00,0x00,   0x00,0x69,   #  2      IN1-OUT1,IN2-OUT4      P1-P2      P1-P4,P2-P3     P1-P3      P1-P2,P3-P4
                    0x01,0x00,0x00,0x00,   0x00,0x55,   #  3      IN1-OUT2,IN2-OUT1      P1-P2      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x01,0x02,0x00,0x00,   0x00,0xA5,   #  4      IN1-OUT2,IN2-OUT3      P1-P2      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    0x01,0x03,0x00,0x00,   0x00,0x65,   #  5      IN1-OUT2,IN2-OUT4      P1-P2      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x02,0x00,0x00,0x00,   0x00,0x56,   #  6      IN1-OUT3,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P2,P3-P4
                    0x02,0x01,0x00,0x00,   0x00,0x5A,   #  7      IN1-OUT3,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P2,P3-P4
                    0x02,0x03,0x00,0x00,   0x00,0x66,   #  8      IN1-OUT3,IN2-OUT4      P1-P3      P1-P2,P3-P4     P1-P3      P1-P2,P3-P4
                    0x03,0x00,0x00,0x00,   0x00,0x96,   #  9      IN1-OUT4,IN2-OUT1      P1-P3      P1-P2,P3-P4     P1-P2      P1-P4,P2-P3
                    0x03,0x01,0x00,0x00,   0x00,0x9A,   # 10      IN1-OUT4,IN2-OUT2      P1-P3      P1-P4,P2-P3     P1-P2      P1-P4,P2-P3
                    0x03,0x02,0x00,0x00,   0x00,0xA6,   # 11      IN1-OUT4,IN2-OUT3      P1-P3      P1-P2,P3-P4     P1-P3      P1-P4,P2-P3
                    #                                                                   - M0/M1 -    - M2/M3 -     - M4/M5 -     - M6/M7 -

                    # padding (unused)
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,
                ],
            ],

            'OSW-1208C' : [
                # description
                '''
                '==================================================================================================='
                '=                           OSW-1208C Internal Connection                                          '
                '==================================================================================================='
                '                                                             -----------                           '
                '                                                            |           | ---> OUT1 (P1/Red)       '
                '                                               (COM/White)  |    1x4    | ---> OUT2 (P2/Blue)      '
                '                                            --------------- |  (OSW300) | ---> OUT3 (P3/Black)     '
                '                                          /                 |           | ---> OUT4 (P4/White)     '
                '       IN       ----------  (P2/Black)   /                   -----------                           '
                '   ----------> |    1x2   | ------------                                                           '
                '   (P1/White)  | (OSW301) | ------------                                                           '
                '                ----------  (P3/Red)     \                   -----------                           '
                '                                          \    (COM/White)  |           | ---> OUT5 (P1/Red)       '
                '                                            --------------- |    1x4    | ---> OUT6 (P2/Blue)      '
                '                                                            |  (OSW302) | ---> OUT7 (P3/Black)     '
                '                                                            |           | ---> OUT8 (P4/White)     '
                '                                                             -----------                           '
                '==================================================================================================='
                ''',

                # default control value(s)
                [0x00,0x00,0x00,0x00],

                # control mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # control size       (2B) : 64 bytes
                    0x00,0x08,   # total  index       (2B) : 8 index
                    0x00,        # stack control size (1B) : (raw-mode, unused)
                    0x00,        # stack value   size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Control ----    - Value -
                    0x00,0x00,0x00,0x00,   0xFD,0x55,       # index 0
                    0x01,0x00,0x00,0x00,   0xFD,0x59,       # index 1
                    0x02,0x00,0x00,0x00,   0xFD,0x65,       # index 2
                    0x03,0x00,0x00,0x00,   0xFD,0x69,       # index 3
                    0x04,0x00,0x00,0x00,   0xFD,0x56,       # index 4
                    0x05,0x00,0x00,0x00,   0xFD,0x96,       # index 5
                    0x06,0x00,0x00,0x00,   0xFE,0x56,       # index 6
                    0x07,0x00,0x00,0x00,   0xFE,0x96,       # index 7

                    # padding (unused)
                ],

                # status mapping table
                [
                    # Header: (16B)
                    0x00,0x40,   # status size       (2B) : 64 bytes
                    0x00,0x08,   # total  index      (2B) : 8 index
                    0x00,        # stack status size (1B) : (raw-mode, unused)
                    0x00,        # stack value  size (1B) : (raw-mode, unused)
                    0x00,0x00,
                    0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,

                    # Mapping LUT: (Raw-Mode)
                    # ---- Status ----     - Value -
                    0x00,0x00,0x00,0x00,   0x01,0x55,       # index 0
                    0x01,0x00,0x00,0x00,   0x01,0x59,       # index 1
                    0x02,0x00,0x00,0x00,   0x01,0x65,       # index 2
                    0x03,0x00,0x00,0x00,   0x01,0x69,       # index 3
                    0x04,0x00,0x00,0x00,   0x01,0x56,       # index 4
                    0x05,0x00,0x00,0x00,   0x01,0x96,       # index 5
                    0x06,0x00,0x00,0x00,   0x02,0x56,       # index 6
                    0x07,0x00,0x00,0x00,   0x02,0x96,       # index 7

                    # padding (unused)
                ],
            ],

        }

    def do_init(self, args):
        'init --- Init for OSW'

        # do basic configuration
        sPN = self.initBasicConfig()
        if sPN not in self._productTable:
            raise Exception('Unsupported Product Name: "%s"' % sPN)

        sDesc,aDefaultCtrl,aCtrl,aStat = self._productTable[sPN]
        self.Printf(sDesc + '\n')
        self.Printf('Make sure connection is ready, then press "ENTER" to continue ...\n')
        self.ReadLine('')

        self.Printf(' Set Default Control Value(s)  ......... ')
        self._i2cm.SetWriteDelay(50)
        self.SwitchPage(0x83)
        self.Write(0xC0, aDefaultCtrl)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

        self.Printf(' Set Control Mapping LUT  .............. ')
        self._eeprom.Write(0x0000, aCtrl)
        self.Printf('Done.\n')

        self.Printf(' Set Status Mapping LUT  ............... ')
        self._eeprom.Write(len(aCtrl), aStat)
        self.Printf('Done.\n')

        self.Printf(' Mark EEPROM Valid  .................... ')
        self.eepromSig(len(aCtrl)+len(aStat))
        self.Printf('Done.\n')

        self.Printf(' Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def do_monitor(self, args):
        'monitor --- Monitor for OSW'

        aCtrl = {
            0 : (2,4),  # OSW_CTRL0: P2.4
            1 : (2,5),  # OSW_CTRL0: P2.5
            2 : (2,6),  # OSW_CTRL0: P2.6
            3 : (2,7),  # OSW_CTRL0: P2.7
            4 : (3,0),  # OSW_CTRL0: P3.0
            5 : (3,1),  # OSW_CTRL0: P3.1
            6 : (3,2),  # OSW_CTRL0: P3.2
            7 : (3,3),  # OSW_CTRL0: P3.3
            8 : (3,4),  # OSW_CTRL0: P3.4
            9 : (3,5),  # OSW_CTRL0: P3.5
        }
        aStat = {
            0 : (3,6),  # OSW_CTRL0: P3.6
            1 : (3,7),  # OSW_CTRL0: P3.7
            2 : (4,0),  # OSW_CTRL0: P4.0
            3 : (4,1),  # OSW_CTRL0: P4.1
            4 : (4,2),  # OSW_CTRL0: P4.2
            5 : (4,3),  # OSW_CTRL0: P4.3
            6 : (4,4),  # OSW_CTRL0: P4.4
            7 : (4,5),  # OSW_CTRL0: P4.5
            8 : (4,6),  # OSW_CTRL0: P4.6
            9 : (4,7),  # OSW_CTRL0: P4.7
        }

        self.Printf(' OSW_CTRL: ')
        vCtrl = 0x0000
        for i in range(len(aCtrl)):
            (vPort,vBit) = aCtrl[i]
            vData = self._rdi_GPIO.ReadPin(vPort,vBit)
            vCtrl |= (vData << i)
        self.Printf('%.4X' % vCtrl)
        self.Printf('\n')

        self.Printf(' OSW_STAT: ')
        vStat = 0x0000
        for i in range(len(aStat)):
            (vPort,vBit) = aStat[i]
            vData = self._rdi_GPIO.ReadPin(vPort,vBit)
            vStat |= (vData << i)
        self.Printf('%.4X' % vStat)
        self.Printf('\n')
