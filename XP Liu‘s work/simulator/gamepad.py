"""Read Windows XInput controllers without drivers, hooks, or extra packages."""
import ctypes
import math
import os


class GamepadState(ctypes.Structure):
    _fields_=[('buttons',ctypes.c_uint16),('lt',ctypes.c_uint8),('rt',ctypes.c_uint8),
              ('lx',ctypes.c_int16),('ly',ctypes.c_int16),('rx',ctypes.c_int16),('ry',ctypes.c_int16)]


class XInputState(ctypes.Structure):
    _fields_=[('packet',ctypes.c_uint32),('pad',GamepadState)]


def normalize_axis(value):
    return value/(32768 if value<0 else 32767)


def deadzone(value,threshold):
    """Continuous per-axis dead zone, rescaled to preserve the full command range."""
    return math.copysign(max(0,abs(value)-threshold)/(1-threshold),value)


class XInput:
    def __init__(self):
        self.dll=None
        self.name=None
        if os.name=='nt':
            for name in ('xinput1_4.dll','xinput9_1_0.dll','xinput1_3.dll'):
                try:
                    self.dll=ctypes.WinDLL(name)
                    self.dll.XInputGetState.argtypes=[ctypes.c_uint32,ctypes.POINTER(XInputState)]
                    self.dll.XInputGetState.restype=ctypes.c_uint32
                    self.name=name
                    break
                except (OSError,AttributeError):
                    self.dll=None

    def read(self,index=0):
        if not isinstance(index,int) or not 0<=index<=3:
            raise ValueError('Controller slot must be 0..3')
        result={'supported':self.dll is not None,'connected':False,'slot':index,
                'name':f'Windows XInput controller {index+1}','axes':[0.,0.,0.,0.],
                'buttons':{'a':False,'rb':False,'b':False,'start':False},'triggers':[0.,0.],'packet':0}
        if self.dll is None:
            result['name']='Windows XInput is unavailable on this host'
            return result
        state=XInputState()
        if self.dll.XInputGetState(index,ctypes.byref(state))!=0:
            return result
        p=state.pad
        result.update(connected=True,packet=state.packet,axes=[normalize_axis(v) for v in (p.lx,p.ly,p.rx,p.ry)],
                      buttons={'a':bool(p.buttons&0x1000),'rb':bool(p.buttons&0x0200),'b':bool(p.buttons&0x2000),'start':bool(p.buttons&0x0010)},
                      triggers=[p.lt/255,p.rt/255])
        return result
