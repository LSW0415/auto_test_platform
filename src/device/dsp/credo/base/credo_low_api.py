from ast import arg
from pickle import TRUE
import platform
import os
import ctypes as c
import re

from matplotlib.cbook import pts_to_midstep

gAddr = 0
gMethod = None

def preloop(interface, addr = 0):
    global gAddr
    global gMethod
    gAddr = addr
    gMethod = interface

def MdioRd(reg):
    off = [reg >> 8, reg & 0xff]
    aDataBuf = gMethod.Read(gAddr, off, 2)
    return ((aDataBuf[0] << 8) | aDataBuf[1])

def MdioWr(reg, val):
    buf = [val >> 8, val & 0xFF]
    off = [reg >> 8, reg & 0xff]
    return gMethod.Write(gAddr, off, buf)
        

