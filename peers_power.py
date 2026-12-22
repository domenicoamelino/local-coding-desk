"""Session-owned Windows idle-sleep request. Never change global policy or display settings."""
import ctypes as c
from ctypes import wintypes as w

class Detailed(c.Structure):
    _fields_=[('module',w.HANDLE),('id',w.ULONG),('count',w.ULONG),('strings',c.POINTER(w.LPWSTR))]
class Reason(c.Union):
    _fields_=[('simple',w.LPWSTR),('detailed',Detailed)]
class Context(c.Structure):
    _fields_=[('version',w.ULONG),('flags',w.DWORD),('reason',Reason)]

def windows():
    api=c.WinDLL('kernel32',use_last_error=True)
    api.PowerCreateRequest.argtypes=[c.POINTER(Context)]
    api.PowerCreateRequest.restype=w.HANDLE
    for f in (api.PowerSetRequest,api.PowerClearRequest):
        f.argtypes=[w.HANDLE,c.c_int];f.restype=w.BOOL
    api.CloseHandle.argtypes=[w.HANDLE];api.CloseHandle.restype=w.BOOL
    return api

class Awake:
    def __init__(self,api=None):
        self.api=api
        self.handle=None
        self.status='Idle sleep allowed'
        self.failed=False
    def update(self,active):
        if not active:
            self.failed=False
            if self.handle is not None:
                h=self.handle;self.handle=None
                cleared=self.api.PowerClearRequest(h,1)
                closed=self.api.CloseHandle(h)
                if not cleared or not closed:
                    self.status='Power request release error'
                    return self.status
            self.status='Idle sleep allowed'
        elif self.handle is None and not self.failed:
            try:
                if self.api is None:self.api=windows()
                context=Context(0,1,Reason(simple='OpenCode Peers is processing a local coding request'))
                h=self.api.PowerCreateRequest(c.byref(context))
                if h in (None,0,c.c_void_p(-1).value):raise c.WinError(c.get_last_error())
                if not self.api.PowerSetRequest(h,1): # PowerRequestSystemRequired
                    error=c.get_last_error()
                    self.api.CloseHandle(h)
                    raise c.WinError(error)
                self.handle=h
                self.status='System awake requested'
            except (OSError,AttributeError) as exc:
                self.failed=True
                self.status='Sleep protection unavailable ('+str(getattr(exc,'winerror','API'))+')'
        return self.status
    def __enter__(self):return self
    def __exit__(self,*args):self.update(False)

