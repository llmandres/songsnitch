import ctypes
from ctypes import wintypes

ERROR_ALREADY_EXISTS = 183
INFINITE = 0xFFFFFFFF

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]


class SingleInstance:
    """A named event: a second launch signals the first one and exits."""

    def __init__(self, name):
        self._event = kernel32.CreateEventW(None, False, False, f"Local\\{name}")
        self.already_running = ctypes.get_last_error() == ERROR_ALREADY_EXISTS

    def signal(self):
        kernel32.SetEvent(self._event)

    def wait(self):
        kernel32.WaitForSingleObject(self._event, INFINITE)
