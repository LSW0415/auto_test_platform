from instrument._interface.ins_nin1 import Instrument as _Instrument

class SWITCH_BOARD(_Instrument):
    def __init__(self,vInstrument,sType='ITLA',sName='ITLA_SWITCH_BOARD'):
        'TEC Init'
        _Instrument.__init__(self, vInstrument, sType, sName)
