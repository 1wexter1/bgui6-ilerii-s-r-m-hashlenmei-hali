"""Windows fiziksel bellek ve test sunucusunun çalışma kümesi (MiB)."""
import ctypes as c
import threading


def sample():
    kernel = c.windll.kernel32
    mem = (c.c_ulonglong*8)(64)
    counters = (c.c_size_t*10)()
    if not kernel.GlobalMemoryStatusEx(mem) or not c.windll.psapi.GetProcessMemoryInfo(
            c.c_void_p(-1), counters, c.sizeof(counters)):
        raise c.WinError()
    return ((mem[1]-mem[2]) >> 20, counters[2] >> 20)


def start(event):
    peak = list(sample())

    def collect():
        while not event.wait(.25):
            peak[:] = map(max, peak, sample())

    threading.Thread(target=collect,daemon=True).start()
    return peak

