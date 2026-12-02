import ctypes as ct
import numpy as np
from scipy import sparse

class Capture:
    def __init__(self):
        self.lib=ct.CDLL(None)
        self.lib.p6_data.restype=ct.c_void_p
        self.lib.p6_name.restype=ct.c_char_p

    def array(self,k,n,dtype):
        address=self.lib.p6_data(k)
        dtype=np.dtype(dtype)
        if n==0:return np.empty(0,dtype)
        return np.frombuffer((ct.c_char*(dtype.itemsize*n)).from_address(address),dtype).copy()

    def snapshot(self):
        ne,no,n,physical=map(self.lib.p6_size,range(4))
        if not n: raise ValueError('no native grid')
        e=self.array(0,ne,[('i','i4'),('j','i4'),('g','f8')])
        g=sparse.csc_matrix((e['g'],(e['i'],e['j'])),shape=(n,n))
        owners=self.array(1,no,[('id','i4'),('i','i4'),('j','i4'),('cuts','i4'),('share','f8')])
        return g,self.array(2,n,'f8'),self.array(3,n,'f8'),physical,owners

    def names(self):
        return [self.lib.p6_name(i).decode() for i in range(self.lib.p6_size(2))]
