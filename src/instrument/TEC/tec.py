from instrument._interface.ins_nin1 import Instrument as _Instrument

class TEC(_Instrument):
    def __init__(self,vInstrument,sType='TEC',sName='TEC-DRV'):
        'TEC Init'
        _Instrument.__init__(self, vInstrument, sType, sName)


    def tec_write(self,offst,buf):
        self.Write(offst,buf)

    def tec_read(self,offst,len):
        return self.Read(offst,len)