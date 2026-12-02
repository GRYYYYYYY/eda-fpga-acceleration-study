import ctypes as c,os,platform
class Event(c.Structure):
    _fields_=[('type',c.c_uint32),('size',c.c_uint32),('config',c.c_uint64),('pad',c.c_char*112)]
lib=c.CDLL(None,use_errno=True)
for config in (0,2,3):
    a=Event(0,128,config)
    fd=lib.syscall(298,c.byref(a),0,-1,-1,0) if platform.machine()=='x86_64' else -1
    print('hardware-event',config,'fd',fd,'errno',c.get_errno(),os.strerror(c.get_errno()))
    if fd>=0:os.close(fd)
