# -*- coding: utf-8 -*-
"""
磁盘清理大师 · 引擎 (portable engine, stdlib only)

设计目标
  * 兼容 Windows 7 SP1 / 8 / 8.1 / 10 / 11 —— 只依赖 Python 3.8 + Win32 ANSI API
  * 便携：不写注册表、不装服务、不留后台进程
  * 省资源：单遍历线程 + 低于普通优先级 + 显式内存上限 + GC 调优
  * 安全：所有删除动作都要过护栏；不确定的一律只报告不删除

去重算法参考 Czkawka 的三级比对（size -> partial hash -> full hash），
清理目标清单参考 BleachBit 的分类思路（每个目标都带说明，可单独开关）。
"""

import ctypes
import gc
import hashlib
import heapq
import os
import re
import stat
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

KB = 1024
MB = 1024 * KB
GB = 1024 * MB
FILE_ATTRIBUTE_REPARSE_POINT = 0x400

# ----------------------------------------------------------------------
#  资源上限（防止在老机器 / 大容量盘上吃内存）
# ----------------------------------------------------------------------
DUP_MIN_SIZE = 1 * MB          # 参与去重的最小文件体积
DUP_MAX_CANDIDATES = 200000    # 去重候选文件数量上限
BIG_FILE_MIN = 200 * MB        # 大文件阈值
BIG_FILE_KEEP = 400            # 只保留最大的 N 个
JUNK_KEEP = 4000               # 疑似垃圾文件最多记录数
JUNK_MAX_PATHS = 40000         # 可清理的散落垃圾文件最多记录条数
DIR_KEEP = 300                 # 目录占用排行保留数
EXT_KEEP = 24                  # 扩展名排行保留数


# ======================================================================
#  工具函数
# ======================================================================
def fmt_size(n) -> str:
    n = float(n)
    if n < 1024:
        return "%d B" % n
    for unit in ("KB", "MB", "GB", "TB"):
        n /= 1024.0
        if n < 1024 or unit == "TB":
            if n >= 100:
                return "%.0f %s" % (n, unit)
            if n >= 10:
                return "%.1f %s" % (n, unit)
            return "%.2f %s" % (n, unit)
    return "%.0f B" % n


def fmt_num(n) -> str:
    return format(int(n), ",")


def is_win7() -> bool:
    try:
        return sys.getwindowsversion().major == 6 and sys.getwindowsversion().minor == 1
    except Exception:
        return False


class Throttle:
    """自适应让出 CPU：每处理 n 个单位休眠极短时间，保证界面和系统不卡。"""

    def __init__(self, every=400, pause=0.0015):
        self.every = every
        self.pause = pause
        self.n = 0

    def tick(self):
        self.n += 1
        if self.n % self.every == 0:
            time.sleep(self.pause)


class SmoothProgress:
    """把「总量未知」的长循环映射成平滑前进的百分比。

    以前的算法是每 N 个文件报一次、按固定除数换算，结果大目录里进度条
    半天不动、活一干完又一口气冲到 100，看上去就是「磨磨蹭蹭然后瞬间扫完」。
    这里改成双通道渐近推进：工作量（文件/条目）和耗时各自逼近上限、取走得
    快的那条，条子就始终在往前走；阶段收尾由调用方 finish() 一次性收满。
    输出按时间限频（120ms），免得把界面信号队列塞爆。
    """

    def __init__(self, emit, lo, hi, k=40000.0, tau=35.0, expected=None):
        self.emit = emit
        self.lo, self.hi = float(lo), float(hi)
        self.k = float(k)       # 工作量半饱和点：done==k 时走到该段一半
        self.tau = float(tau)   # 时间半饱和点（秒）
        self.expected = float(expected) if expected else None  # 总量已知时走线性
        self.done = 0.0
        self.t0 = time.time()
        self._last_v = -1.0
        self._last_t = 0.0

    def set_done(self, d):
        self.done = float(d)

    def frac(self):
        if self.expected:
            w = min(1.0, self.done / self.expected) if self.done > 0 else 0.0
        else:
            w = self.done / (self.done + self.k) if self.done > 0 else 0.0
        t = time.time() - self.t0
        tf = t / (t + self.tau)
        return min(0.97, max(w, tf))

    def push(self, text=""):
        now = time.time()
        if (now - self._last_t) < 0.12:
            return
        self._last_t = now
        v = self.lo + (self.hi - self.lo) * self.frac()
        self._last_v = v
        self.emit(int(v), text)

    def finish(self, text=""):
        self._last_v, self._last_t = self.hi, time.time()
        self.emit(int(self.hi), text)


def lower_thread_priority():
    """把当前工作线程降到普通以下，避免扫描时系统变卡。"""
    try:
        k32 = ctypes.windll.kernel32
        k32.SetThreadPriority(k32.GetCurrentThread(), -1)  # THREAD_PRIORITY_BELOW_NORMAL
        return True
    except Exception:
        return False


def tune_gc():
    """冻结启动期对象并放宽 GC 阈值，减少扫描时的 GC 抖动。"""
    try:
        gc.collect()
        gc.freeze()
    except Exception:
        pass
    try:
        gc.set_threshold(50000, 100, 100)
    except Exception:
        pass


# ======================================================================
#  磁盘探测
# ======================================================================
DRIVE_REMOVABLE, DRIVE_FIXED, DRIVE_REMOTE, DRIVE_CDROM, DRIVE_RAMDISK = 2, 3, 4, 5, 6

_IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
_BUS_USB = 7     # STORAGE_BUS_TYPE.BusTypeUsb
_BUS_SD = 12
_BUS_MMC = 13
_INVALID_HANDLE = ctypes.c_void_p(-1).value


class _STORAGE_PROPERTY_QUERY(ctypes.Structure):
    _fields_ = [("PropertyId", ctypes.c_uint),
                ("QueryType", ctypes.c_uint),
                ("AdditionalParameters", ctypes.c_ubyte * 1)]


def _bus_type(letter: str) -> int:
    """返回物理总线类型：7=USB 12=SD 13=MMC，-1=未知。"""
    try:
        k32 = ctypes.windll.kernel32
        k32.CreateFileW.restype = ctypes.c_void_p
        k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint,
                                    ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                                    ctypes.c_void_p]
        dev = "\\\\.\\%s:" % letter
        h = k32.CreateFileW(dev, 0, 3, None, 3, 0, None)
        if not h or h == _INVALID_HANDLE:
            return -1
        try:
            q = _STORAGE_PROPERTY_QUERY()
            q.PropertyId = 0      # StorageDeviceProperty
            q.QueryType = 0       # PropertyStandardQuery
            buf = ctypes.create_string_buffer(1024)
            ret = ctypes.c_ulong(0)
            ok = k32.DeviceIoControl(ctypes.c_void_p(h), _IOCTL_STORAGE_QUERY_PROPERTY,
                                     ctypes.byref(q), ctypes.sizeof(q),
                                     buf, 1024, ctypes.byref(ret), None)
            if not ok:
                return -1
            return ctypes.c_uint.from_buffer(buf, 28).value
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))
    except Exception:
        return -1


def drive_type(letter: str) -> int:
    try:
        return int(ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(letter + ":\\")))
    except Exception:
        return -1


_FIXED_CACHE = {}                          # 盘符列表短期缓存（避免启动期反复 IOCTL）
_FIXED_TTL = 2.0                           # 2 秒内复用；2 秒足够覆盖一次界面构建


def fixed_drives(exclude_usb=True) -> List[str]:
    """枚举本机所有内置固定盘，排除 U 盘 / 移动硬盘 / 光驱 / 网络盘。

    枚举要对每个盘符开设备句柄做 IOCTL 判总线（慢），而界面构建期会连着
    调用十几次。这里按 2 秒短缓存复用结果：窗口刚打开的那一串调用只真正
    枚举一次，之后即使插拔 U 盘，2 秒后也会重新枚举，不影响正确性。
    """
    now = time.time()
    hit = _FIXED_CACHE.get(exclude_usb)
    if hit is not None and (now - hit[0]) < _FIXED_TTL:
        return list(hit[1])
    out = []
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
    except Exception:
        mask = 0
    if not mask:
        sd = os.environ.get("SystemDrive", "C:")[:1].upper()
        out = [sd]
    else:
        for i in range(26):
            if not (mask & (1 << i)):
                continue
            L = chr(65 + i)
            if drive_type(L) != DRIVE_FIXED:
                continue
            if not os.path.isdir(L + ":\\"):
                continue
            if exclude_usb:
                bt = _bus_type(L)
                if bt in (_BUS_USB, _BUS_SD, _BUS_MMC):
                    continue
            out.append(L)
    _FIXED_CACHE[exclude_usb] = (now, list(out))
    return out


def invalidate_drives():
    """盘符可能变化时主动作废缓存（U 盘插拔、扫描前刷新）。"""
    _FIXED_CACHE.clear()


def drive_space(letter: str):
    try:
        free = ctypes.c_ulonglong(0)
        total = ctypes.c_ulonglong(0)
        ok = ctypes.windll.kernel32.GetDiskFreeSpaceExW(
            ctypes.c_wchar_p(letter + ":\\"), ctypes.byref(free),
            ctypes.byref(total), None)
        if not ok:
            return 0, 0
        return total.value, free.value
    except Exception:
        return 0, 0


def drive_label(letter: str) -> str:
    try:
        buf = ctypes.create_unicode_buffer(261)
        fs = ctypes.create_unicode_buffer(261)
        ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(letter + ":\\"), buf, 261, None, None, None, fs, 261)
        return buf.value.strip()
    except Exception:
        return ""


# ======================================================================
#  安全护栏
# ======================================================================
# Steam / 游戏目录保护：游戏本体、创意工坊、Steam 云存档与配置一律不碰。
# 只匹配路径片段，不管 Steam 装在哪个盘、库文件夹叫什么名字都能拦住。
STEAM_GAME_BLOCK = re.compile(
    r"(?i)\\steamapps\\(common|workshop)(\\|$)"
    r"|\\steam\\userdata(\\|$)"
    r"|\\userdata(\\|$)"
    r"|\\steam\\config(\\|$)")


class Safety:
    """缓存目录删除护栏：六重判定，任何一条不过就拒绝。"""

    SHALLOW_OK = {"temp", "tmp", "cache", "caches", "logs", "log",
                  "downloading", "tempstate", "tempfiles", "crashdumps",
                  "systemtemp", "appcache", "depotcache", "shadercache",
                  "cachestorage", "minidump", "livekernelreports",
                  "d3dscache", "dxcache", "glcache", "prefetch", "临时文件",
                  # 显卡/芯片组驱动安装包解压出的盘根目录，装好后是纯残留
                  "nvidia", "amd", "intel", "swsetup"}
    LEAF_BLOCK = {"desktop", "documents", "downloads", "pictures", "videos",
                  "music", "onedrive", "windows", "users", "program files",
                  "program files (x86)", "programdata", "system volume information",
                  "$recycle.bin", "appdata", "saved games", "favorites", "contacts"}
    USER_DATA_RE = re.compile(
        r"(?i)\\users\\[^\\]+\\(desktop|documents|pictures|videos|music|onedrive|favorites)(\\|$)")

    def __init__(self):
        env = os.environ
        roots = [env.get("SystemDrive", "C:") + "\\", env.get("SystemRoot", ""),
                 env.get("ProgramFiles", ""), env.get("ProgramFiles(x86)", ""),
                 env.get("ProgramData", ""), env.get("USERPROFILE", ""),
                 env.get("LOCALAPPDATA", ""), env.get("APPDATA", ""),
                 env.get("PUBLIC", ""), env.get("SystemDrive", "C:") + "\\Users"]
        self.roots = [os.path.normpath(r).rstrip("\\").lower() for r in roots if r]

    def check(self, path: str) -> bool:
        if not path or not path.strip():
            return False
        try:
            full = os.path.normpath(os.path.abspath(path)).rstrip("\\")
        except Exception:
            return False
        low = full.lower()
        if len(full) < 4:
            return False
        if re.match(r"^[a-z]:$", low):
            return False
        if low in self.roots:
            return False
        leaf = os.path.basename(low)
        if leaf in self.LEAF_BLOCK:
            return False
        if STEAM_GAME_BLOCK.search(low):
            return False
        if low.count("\\") <= 2 and leaf not in self.SHALLOW_OK:
            return False
        if self.USER_DATA_RE.search(low):
            return False
        return True

    # 盘根 / 系统目录里绝不能删的关键文件
    SYS_FILES = {"pagefile.sys", "hiberfil.sys", "swapfile.sys", "bootmgr",
                 "bootnxt", "ntldr", "ntdetect.com", "boot.ini", "autoexec.bat",
                 "config.sys", "bootsect.bak", "dumpstack.log.tmp", "bootTel.dat"}

    # ---- 重复文件删除护栏（可以动用户数据，但绝不动系统目录）----
    SYS_RE = re.compile(
        r"(?i)^[a-z]:\\(windows|program files|program files \(x86\)|programdata"
        r"|system volume information|\$recycle\.bin|\$windows\.~|recovery|boot)(\\|$)")

    def check_dup_file(self, path: str) -> bool:
        if not path:
            return False
        full = os.path.normpath(os.path.abspath(path))
        if len(full) < 4:
            return False
        if STEAM_GAME_BLOCK.search(full):
            return False
        if self.SYS_RE.match(full):
            return False
        if os.path.basename(full).lower() in self.SYS_FILES:
            return False
        if not os.path.isfile(full):
            return False
        return True


# ======================================================================
#  数据模型
# ======================================================================
@dataclass
class Target:
    tier: int
    name: str
    path: str
    note: str = ""
    kind: str = "dir"          # dir / file / glob / recycle / do / files
    origin: str = "fixed"      # fixed / dyn / junk
    nbytes: int = 0
    nfiles: int = 0
    exists: bool = False
    paths: list = field(default_factory=list)   # kind=files 时的具体文件清单
    cmd: str = ""                               # kind=cmd 时要执行的命令

    @property
    def size_text(self) -> str:
        return fmt_size(self.nbytes)

    @property
    def where(self) -> str:
        """给界面看的"位置"文案。"""
        if self.kind == "files":
            if self.origin == "downloads":
                return "下载目录 · %d 个文件" % (len(self.paths) or self.nfiles)
            if self.origin == "updater":
                return "应用更新缓存 · %d 个文件" % (len(self.paths) or self.nfiles)
            return "整盘散落 · %d 个文件" % (len(self.paths) or self.nfiles)
        return self.path


@dataclass
class DupGroup:
    size: int
    digest: str
    paths: List[str] = field(default_factory=list)

    @property
    def wasted(self) -> int:
        return self.size * max(len(self.paths) - 1, 0)


@dataclass
class Insight:
    level: str      # good / info / warn / danger
    title: str
    detail: str
    action: str = ""


@dataclass
class Survey:
    drives: list = field(default_factory=list)
    targets: list = field(default_factory=list)
    total_files: int = 0
    total_bytes: int = 0
    empty_files: int = 0
    empty_dirs: int = 0
    big_files: list = field(default_factory=list)      # [(path, size, mtime)]
    junk_files: list = field(default_factory=list)     # [(path, size, mtime)]
    junk_count: int = 0
    junk_bytes: int = 0
    dir_top: list = field(default_factory=list)        # [(dir, bytes)]
    ext_top: list = field(default_factory=list)        # [(ext, bytes, count)]
    drive_stats: list = field(default_factory=list)    # [(letter, bytes, files)]
    dup_groups: list = field(default_factory=list)     # [DupGroup]
    dup_files: int = 0
    dup_wasted: int = 0
    dup_skipped: int = 0
    dup_checked: bool = False                          # 本次是否真的查了重复文件
    insights: list = field(default_factory=list)
    score: int = 100
    elapsed: float = 0.0
    os_name: str = ""

    @property
    def sum_t1(self):
        return sum(t.nbytes for t in self.targets if t.tier == 1)

    @property
    def sum_t2(self):
        return sum(t.nbytes for t in self.targets if t.tier == 2)

    @property
    def sum_t3(self):
        return sum(t.nbytes for t in self.targets if t.tier == 3)

    @property
    def sum_clean(self):
        return self.sum_t1 + self.sum_t2


# ======================================================================
#  清理目标清单
# ======================================================================
def _steam_libraries(drives) -> List[str]:
    """读注册表 + libraryfolders.vdf，找出跨盘安装的 Steam 库。"""
    out = []
    paths = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam")):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ("SteamPath", "InstallPath"):
                        try:
                            v, _ = winreg.QueryValueEx(k, name)
                            if v:
                                paths.append(v)
                        except OSError:
                            pass
            except OSError:
                continue
    except Exception:
        pass

    for p in paths:
        vdf = os.path.join(p, "steamapps", "libraryfolders.vdf")
        if not os.path.isfile(vdf):
            continue
        try:
            with open(vdf, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    m = re.search(r'"path"\s+"([^"]+)"', line)
                    if not m:
                        m = re.search(r'^\s*"\d+"\s+"([A-Za-z]:[^"]*)"', line)
                    if m:
                        out.append(m.group(1).replace("\\\\", "\\"))
        except Exception:
            pass
    seen, res = set(), []
    for p in out:
        k = p.lower().rstrip("\\")
        if k not in seen and k:
            seen.add(k)
            res.append(p)
    return res


def _build_targets(drives) -> List[Target]:
    env = os.environ
    # 环境变量缺失时（被精简的启动环境、计划任务等）退回标准路径，
    # 否则 Windows 相关的清理项会整片消失
    UP = env.get("USERPROFILE") or ""
    sys_letter = (env.get("SystemDrive") or "C:")[:1].upper()
    SR = env.get("SystemRoot") or env.get("windir") or (sys_letter + ":\\Windows")
    PD = env.get("ProgramData") or (sys_letter + ":\\ProgramData")
    LAD = env.get("LOCALAPPDATA") or (os.path.join(UP, "AppData", "Local") if UP else "")
    AD = env.get("APPDATA") or (os.path.join(UP, "AppData", "Roaming") if UP else "")
    TEMP = env.get("TEMP") or env.get("TMP") or (os.path.join(LAD, "Temp") if LAD else "")
    PF = env.get("ProgramFiles") or (sys_letter + ":\\Program Files")
    PF86 = env.get("ProgramFiles(x86)") or PF

    T = []

    def add(tier, name, path, note="", kind="dir", origin="fixed", on=True):
        if not path:
            return
        t = Target(tier, name, path, note, kind, origin)
        t.default_on = on
        T.append(t)

    def j(*parts):
        return os.path.join(*[p for p in parts if p])

    # ---------------- T1  纯缓存 / 临时文件 ----------------
    add(1, "用户临时文件", TEMP, "软件安装、解压、渲染时释放的临时文件")
    if LAD:
        add(1, "用户临时文件(镜像)", j(LAD, "Temp"), "同一个目录的另一种路径写法")
    add(1, "系统临时文件", j(SR, "Temp"), "系统级临时目录")
    add(1, "系统临时文件(备用)", j(SR, "SystemTemp"), "部分安装程序使用")
    add(1, "LocalService 临时", j(SR, "ServiceProfiles", "LocalService", "AppData", "Local", "Temp"),
        "服务账户的临时目录（Win7 上也可能有）")
    add(1, "NetworkService 临时", j(SR, "ServiceProfiles", "NetworkService", "AppData", "Local", "Temp"),
        "网络服务账户的临时目录")
    add(1, "Windows 更新缓存", j(SR, "SoftwareDistribution", "Download"),
        "已下载的更新包，清理后系统会重新下载", "dir")
    add(1, "更新数据库日志", j(SR, "SoftwareDistribution", "DataStore", "Logs"), "更新组件日志")
    add(1, "传递优化缓存", j(SR, "ServiceProfiles", "NetworkService", "AppData", "Local",
                        "Microsoft", "Windows", "DeliveryOptimization", "Cache"),
        "更新分发用的 P2P 缓存", "do")
    if LAD:
        add(1, "缩略图缓存", j(LAD, "Microsoft", "Windows", "Explorer", "thumbcache_*.db"),
            "资源管理器缩略图数据库", "glob")
        add(1, "图标缓存", j(LAD, "Microsoft", "Windows", "Explorer", "iconcache_*.db"),
            "图标数据库，清理后会自动重建", "glob")
        add(1, "网页缓存", j(LAD, "Microsoft", "Windows", "INetCache"), "IE / 系统组件网页缓存")
        add(1, "临时 Internet 文件", j(LAD, "Microsoft", "Windows", "Temporary Internet Files"),
            "系统级 Web 缓存")
        add(1, "应用崩溃转储", j(LAD, "CrashDumps"), "程序崩溃时生成的 .dmp 文件")
        add(1, "用户错误报告", j(LAD, "Microsoft", "Windows", "WER"), "错误报告队列")
    add(1, "系统错误报告", j(PD, "Microsoft", "Windows", "WER"), "错误报告与归档")
    add(1, "错误报告日志", j(SR, "System32", "LogFiles", "WER"), "系统级错误报告")
    add(1, "组件安装日志", j(SR, "Logs", "CBS"), "组件安装日志，常达数百 MB")
    add(1, "DISM 日志", j(SR, "Logs", "DISM"), "镜像维护日志")
    add(1, "Windows 日志目录", j(SR, "Logs"), "各类系统组件的运行日志")
    add(1, "安装日志(Panther)", j(SR, "Panther"), "系统安装 / 升级过程日志，经常几百 MB")
    add(1, "更新协调器日志", j(PD, "USOShared", "Logs"), "Windows 更新任务的调度日志")
    add(1, "小型内存转储", j(SR, "Minidump"), "蓝屏时生成的小型转储")
    add(1, "内存转储文件", j(SR, "MEMORY.DMP"), "蓝屏完整转储，通常等于内存大小", "file")
    add(1, "内核实时报告", j(SR, "LiveKernelReports"), "驱动异常报告，经常几个 GB")
    add(1, "传递优化目录", j(SR, "SoftwareDistribution", "DeliveryOptimization"),
        "更新分发的 P2P 数据（与上面的缓存是两处）")
    add(3, "安装器补丁缓存", j(SR, "Installer", "$PatchCache$"),
        "旧补丁缓存，删除后修复安装会变慢", "dir", "fixed", False)

    # 每个固定盘的回收站
    for L in drives:
        add(1, "回收站 %s:" % L, L + ":\\$Recycle.Bin",
            "清空后无法还原，请确认没有要找回的文件", "recycle")

    # ---------------- T2  应用缓存 ----------------
    chromium = [
        ("Google\\Chrome", "Chrome"),
        ("Microsoft\\Edge", "Edge"),
        ("BraveSoftware\\Brave-Browser", "Brave"),
        ("Vivaldi", "Vivaldi"),
        ("Opera Software\\Opera Stable", "Opera"),
    ]
    if LAD:
        for rel, label in chromium:
            base = j(LAD, rel, "User Data")
            add(2, "%s 缓存" % label, j(base, "*", "Cache"), "网页缓存", "glob")
            add(2, "%s 代码缓存" % label, j(base, "*", "Code Cache"), "已编译脚本缓存", "glob")
            add(2, "%s GPU 缓存" % label, j(base, "*", "GPUCache"), "显卡着色缓存", "glob")
            add(2, "%s 着色器缓存" % label, j(base, "*", "ShaderCache"), "着色器编译结果", "glob")
            add(2, "%s GPU 着色缓存" % label, j(base, "*", "GrShaderCache"), "GPU 着色器缓存", "glob")
            add(2, "%s Dawn 缓存" % label, j(base, "*", "GraphiteDawnCache"), "新版图形后端缓存", "glob")
            add(2, "%s Service Worker" % label,
                j(base, "*", "Service Worker", "CacheStorage"), "PWA 离线缓存", "glob")
            add(2, "%s 扩展组件缓存" % label, j(base, "component_crx_cache"),
                "浏览器扩展安装包缓存，清掉后按需重新下载")
        add(2, "Firefox 缓存", j(LAD, "Mozilla\\Firefox\\Profiles", "*", "cache2"), "网页缓存", "glob")
        add(2, "Firefox 启动缓存", j(LAD, "Mozilla\\Firefox\\Profiles", "*", "startupCache"),
            "启动脚本缓存", "glob")
        add(2, "Firefox 着色器缓存", j(LAD, "Mozilla\\Firefox\\Profiles", "*", "shader-cache"),
            "图形着色缓存", "glob")
        add(2, "Epic 日志", j(LAD, "EpicGamesLauncher", "Saved", "Logs"), "启动器日志")
        add(2, "Epic Web 缓存", j(LAD, "EpicGamesLauncher", "Saved", "webcache"), "启动器内嵌网页缓存")

        for rel, label in [("Tencent\\WeChat", "微信"),
                           ("Tencent\\QQ", "QQ"),
                           ("DingTalk", "钉钉"),
                           ("Tencent\\WXWork", "企业微信"),
                           ("Feishu", "飞书"),
                           ("Lark", "飞书(国际)"),
                           ("Microsoft\\Teams", "Teams"),
                           ("Slack", "Slack"),
                           ("Discord", "Discord"),
                           ("Zoom", "Zoom"),
                           ("Bytedance\\LarkShell", "飞书")]:
            # Discord 的缓存实际在 Roaming\discord，Local 下是程序本体
            cbase = j(AD, "discord") if label == "Discord" else j(LAD, rel)
            add(2, "%s 缓存" % label, j(cbase, "Cache"), "聊天与会议软件缓存（不含聊天记录）")
            add(2, "%s 日志" % label, j(cbase, "logs"), "运行日志")
            add(2, "%s GPUCache" % label, j(cbase, "GPUCache"), "界面渲染缓存")
        add(2, "Discord 代码缓存", j(AD, "discord", "Code Cache"), "已编译脚本缓存")

        # 常见 Electron / 内嵌浏览器应用：目录层级较深，靠固定清单兜住
        dou = j(LAD, "Doubao", "User Data")
        add(2, "豆包 缓存", j(dou, "Default", "Cache"), "网页缓存")
        add(2, "豆包 代码缓存", j(dou, "Default", "Code Cache"), "已编译脚本缓存")
        add(2, "豆包 GPU 缓存", j(dou, "Default", "GPUCache"), "显卡着色缓存")
        add(2, "豆包 Gecko 缓存", j(dou, "gecko_cache"), "内置浏览引擎的网页缓存")
        add(2, "豆包 更新安装包", j(dou, "update"),
            "下载好的更新安装包，删后需要时重新下载")
        qu = j(LAD, "Quark", "User Data")
        add(2, "夸克 缓存", j(qu, "Default", "Cache"), "网页缓存")
        add(2, "夸克 代码缓存", j(qu, "Default", "Code Cache"), "已编译脚本缓存")
        add(2, "夸克 GPU 缓存", j(qu, "Default", "GPUCache"), "显卡着色缓存")
        add(2, "夸克 着色器缓存", j(qu, "GrShaderCache"), "显卡着色缓存")
        add(2, "夸克 扩展组件缓存", j(qu, "component_crx_cache"),
            "浏览器扩展安装包缓存，清掉后按需重新下载")
        add(2, "夸克 资源缓存", j(qu, "remote_resource_cache"), "在线资源缓存")
        add(2, "夸克 智能体缓存", j(qu, "quark-agent", "resources", "cache"),
            "智能体运行缓存")
        add(2, "夸克 编译缓存", j(qu, "quark-agent", "resources", "bundle_compile_cache"),
            "脚本编译缓存")
        add(2, "BambuStudio WebView2 缓存", j(LAD, "BambuStudio", "WebView2Cache"),
            "内嵌网页运行缓存")
        add(2, "WebView2 缓存", j(LAD, "*", "WebView2Cache"),
            "各类应用内嵌网页运行缓存", "glob")
        add(2, "NVIDIA Overlay CEF 缓存",
            j(LAD, "NVIDIA Corporation", "NVIDIA Overlay", "CefCache"), "覆盖层网页缓存")
        add(2, "NVIDIA App CEF 缓存",
            j(LAD, "NVIDIA Corporation", "NVIDIA App", "CefCache"), "应用内网页缓存")

        # 开发工具：只取真正的缓存子目录，绝不指向程序安装目录或配置目录
        for base, label, subs in [
            (j(AD, "Code"), "VS Code", ("Cache", "CachedData", "Code Cache",
                                        "GPUCache", "logs", "CachedExtensionVSIXs")),
            (j(AD, "Cursor"), "Cursor", ("Cache", "CachedData", "Code Cache",
                                         "GPUCache", "logs")),
            (j(AD, "Trae CN"), "Trae CN", ("Cache", "CachedData", "Code Cache",
                                           "GPUCache", "logs")),
            (j(AD, "GitHub Desktop"), "GitHub Desktop", ("logs", "Cache", "GPUCache")),
        ]:
            for sub in subs:
                add(2, "%s %s" % (label, sub), j(base, sub), "编辑器缓存与日志")
        if LAD:
            add(2, "JetBrains 缓存", j(LAD, "JetBrains", "*", "caches"), "IDE 索引缓存", "glob")
            add(2, "Unity 缓存", j(LAD, "Unity", "cache"), "资源导入缓存")
            add(2, "Unity 缓存(LocalLow)", j(LAD + "Low", "Unity", "cache"), "资源导入缓存")
            add(2, "Adobe 媒体缓存", j(LAD, "Adobe", "Common", "Media Cache Files"),
                "Premiere / AE 媒体缓存")

        # 开发依赖缓存一律默认不勾选：这些都是从网络下载来的依赖/插件，
        # 删掉不会释放"垃圾"空间，只会让下次构建重新下载（离线时直接构建失败）。
        # 用户明确需要腾空间时可自行勾选，洞察页仍有提示。
        add(2, "npm 缓存", j(LAD, "npm-cache"), "npm 包缓存，删后需重新下载", on=False)
        add(2, "npm 缓存(_cacache)", j(LAD, "npm", "_cacache"), "npm 内容寻址缓存", on=False)
        add(2, "Yarn 缓存", j(LAD, "Yarn", "Cache"), "Yarn 包缓存", on=False)
        add(2, "pnpm 缓存", j(LAD, "pnpm", "store"), "pnpm 全局存储", on=False)
        add(2, "pip 缓存", j(LAD, "pip", "Cache"), "Python 包缓存", on=False)
        add(2, "NuGet 缓存", j(UP, ".nuget", "packages"), "NuGet 包缓存", on=False)
        add(2, "Gradle 缓存", j(UP, ".gradle", "caches"), "Maven/Gradle 依赖缓存", on=False)
        add(2, "Maven 仓库", j(UP, ".m2", "repository"), "Maven 本地仓库", on=False)
        add(2, "Cargo 缓存", j(UP, ".cargo", "registry", "cache"), "Rust 包缓存", on=False)
        add(2, "Go 构建缓存", j(LAD, "go-build"), "Go 编译缓存", on=False)

        add(2, "NVIDIA 着色器缓存", j(LAD, "NVIDIA", "DXCache"), "游戏着色器缓存")
        add(2, "NVIDIA GL 缓存", j(LAD, "NVIDIA", "GLCache"), "OpenGL 着色器缓存")
        add(2, "NVIDIA 计算缓存", j(LAD, "NVIDIA", "ComputeCache"), "CUDA 计算缓存")
        add(2, "AMD 着色器缓存", j(LAD, "AMD", "DxCache"), "游戏着色器缓存")
        add(2, "AMD 着色器缓存(GLCache)", j(LAD, "AMD", "GLCache"), "OpenGL 缓存")
        add(2, "Intel 着色器缓存", j(LAD, "Intel", "ShaderCache"), "集成显卡着色缓存")

        add(2, "Office 文档缓存", j(LAD, "Microsoft", "Office", "16.0", "OfficeFileCache"), "Office 文档缓存")
        add(2, "OneDrive 日志", j(LAD, "Microsoft", "OneDrive", "logs"), "同步日志")
        add(2, "字体缓存", j(LAD, "FontCache"), "字体渲染缓存")
        add(2, "系统缓存(用户)", j(LAD, "Microsoft", "Windows", "Caches"),
            "当前账户的图标 / 通知缓存")

    add(2, "字体缓存(服务)", j(PD, "Microsoft", "Windows", "FontCache"), "字体服务缓存")
    add(2, "系统缓存目录", j(PD, "Microsoft", "Windows", "Caches"), "系统图标 / 缩略图缓存")
    add(2, "HTTP 错误日志", j(SR, "System32", "LogFiles", "HTTPERR"), "IIS / HTTP 组件的错误日志")
    add(2, "防火墙日志", j(SR, "System32", "LogFiles", "Firewall"), "防火墙拦截记录")
    add(2, "LocalService 字体缓存",
        j(SR, "ServiceProfiles", "LocalService", "AppData", "Local", "FontCache"),
        "服务账户的字体渲染缓存")
    add(2, "NVIDIA 驱动下载残留", j(PD, "NVIDIA Corporation", "Downloader"),
        "驱动安装包的下载缓存，装完就没用了")
    add(2, "NVIDIA 驱动安装包缓存",
        j(PD, "NVIDIA Corporation", "NVIDIA App", "UpdateFramework", "ota-artifacts"),
        "NVIDIA App 下载的驱动安装包（OTA），装完后可安全删除")
    add(2, "NVIDIA 驱动安装器缓存", j(PD, "NVIDIA Corporation", "Installer2"),
        "旧版驱动安装包解压出的组件，装完后可安全删除")

    # ---- 安装包 / 驱动解压残留：装完之后就是纯占空间 ----
    for root_name, label, note in (
        ("NVIDIA", "NVIDIA 驱动解压残留",
         "显卡驱动安装包解压出的文件，驱动装好后可安全删除"),
        ("AMD", "AMD 驱动解压残留",
         "AMD 显卡/芯片组驱动安装包的解压残留，可安全删除"),
        ("Intel", "Intel 驱动解压残留",
         "Intel 驱动安装包的解压残留，可安全删除"),
    ):
        add(2, label, j(sys_letter + ":\\", root_name), note)
    add(2, "HP 预置安装包", j(sys_letter + ":\\", "SWSetup"),
        "惠普预装的驱动与软件安装包，删除后重装需从官网下载", "dir", "fixed", False)
    add(2, "Edge 更新安装包缓存", j(PF86, "Microsoft", "EdgeUpdate", "Download"),
        "浏览器更新组件下载的安装包，清掉后可重新下载")
    add(2, "Chrome 更新安装包缓存", j(PF86, "Google", "Update", "Download"),
        "浏览器更新组件下载的安装包，清掉后可重新下载")
    add(2, "Adobe 更新安装包缓存", j(PD, "Adobe", "ARM"),
        "Adobe Reader / Acrobat 更新包下载缓存，装完后可删")
    if LAD:
        add(2, "ClickOnce 安装包缓存", j(LAD, "Downloaded Installations"),
            "部分软件的在线安装包副本，可安全删除")
    add(2, "Visual Studio 安装包缓存", j(PD, "Microsoft", "VisualStudio", "Packages"),
        "VS 安装 / 更新包缓存，删除后修复或修改安装需重新下载", "dir", "fixed", False)
    if LAD:
        add(2, "Visual Studio 安装包缓存(用户)", j(LAD, "Microsoft", "VisualStudio", "Packages"),
            "用户级 VS 安装包缓存，删除后修复安装需重新下载", "dir", "fixed", False)

    add(2, "预取文件", j(SR, "Prefetch"), "会略微增加软件首次启动时间", "dir", "fixed", False)
    add(2, "Defender 扫描历史", j(PD, "Microsoft", "Windows Defender", "Scans", "History"),
        "杀毒扫描记录，不影响防护")
    if LAD:
        add(2, "DirectX 着色器缓存", j(LAD, "D3DSCache"), "游戏与视频的着色器缓存")
        add(2, "UWP 应用缓存", j(LAD, "Packages", "*", "LocalCache"),
            "商店应用本地缓存，个别应用会重置偏好", "glob", "fixed", False)
    for root in (j(PD, "NVIDIA Corporation"),
                 j(os.environ.get("ProgramFiles", ""), "NVIDIA Corporation"),
                 j(LAD, "NVIDIA Corporation")):
        if root:
            add(2, "NVIDIA 安装日志", j(root, "*", "debug.log"), "驱动安装调试日志", "glob")
    for root in (j(AD, "kingsoft"), j(LAD, "Kingsoft"), j(AD, "Kingsoft")):
        if root:
            add(2, "WPS 备份残留", j(root, "office6", "backup"), "WPS 自动备份的旧副本")
            add(2, "WPS 日志", j(root, "office6", "log"), "WPS 运行日志")
    add(3, "安装包缓存(Package Cache)", j(PD, "Package Cache"),
        "VS / 运行库的安装缓存，删除后修复安装需重新下载", "dir", "fixed", False)

    # Steam / 游戏平台
    for lib in ([os.path.join(os.environ.get("ProgramFiles(x86)", "") or "", "Steam")] +
                _steam_libraries(drives)):
        if not lib:
            continue
        for sub, label, note in [("appcache", "Steam 应用缓存", "商店与客户端缓存"),
                                 ("depotcache", "Steam 清单缓存", "已下载的清单文件"),
                                 ("downloading", "Steam 下载临时", "未完成的下载内容"),
                                 ("temp", "Steam 临时文件", "客户端临时目录"),
                                 ("logs", "Steam 日志", "客户端日志")]:
            add(2, "%s %s" % (label, lib[:2]), j(lib, sub), note)

    # ---------------- T3  系统级 ----------------
    add(3, "旧版 Windows", j(sys_letter + ":\\", "Windows.old"),
        "升级前的旧系统，删除后无法回退上一版本")
    add(3, "升级暂存(~BT)", sys_letter + ":\\$WINDOWS.~BT", "升级安装残留")
    add(3, "升级暂存(~WS)", sys_letter + ":\\$WINDOWS.~WS", "升级安装残留")
    add(3, "升级下载", sys_letter + ":\\$GetCurrent", "升级临时下载")
    add(3, "搜索索引", j(PD, "Microsoft", "Search", "Data"), "删除后搜索会变慢")
    add(3, "事件日志", j(SR, "System32", "winevt", "Logs"), "系统事件日志，删除后排查问题无记录")
    add(3, "升级恢复暂存", sys_letter + ":\\$WinREAgent", "升级过程中的恢复暂存目录")

    # 休眠文件：只有关掉休眠才会真正消失，通常等于内存的 40%~100%
    hb = j(sys_letter + ":\\", "hiberfil.sys")
    try:
        hsz = os.path.getsize(hb) if os.path.isfile(hb) else 0
    except OSError:
        hsz = 0
    if hsz > 0:
        th = Target(3, "休眠文件 hiberfil.sys", hb,
                    "关闭休眠后释放；会失去休眠与快速启动", "cmd", "fixed",
                    hsz, 1, True)
        th.cmd = "powercfg /h off"
        th.default_on = False
        T.append(th)

    # ---------------- 所有固定盘上的临时目录 ----------------
    for L in drives:
        root = L + ":\\"
        for name in ("Temp", "temp", "Tmp", "tmp", "Cache", "cache",
                     "Logs", "logs", "临时文件", "Downloads\\Temp"):
            p = os.path.join(root, name)
            if os.path.isdir(p):
                add(1 if name.lower() in ("temp", "tmp", "临时文件") else 2,
                    "%s:\\%s" % (L, name), p, "数据盘上的临时/缓存目录")
    return T


# ======================================================================
#  目录统计 / 目标解析
# ======================================================================
def dir_stat(path, should_stop=None, on_tick=None):
    """统计目录体积，返回 (字节数, 文件数)。

    on_tick(已见文件数) 每处理 2000 个文件回调一次，供调用方推进进度条。
    """
    total = 0
    count = 0
    if not os.path.exists(path):
        return 0, 0
    if os.path.isfile(path):
        try:
            return os.path.getsize(path), 1
        except OSError:
            return 0, 0
    stack = [path]
    while stack:
        if should_stop is not None and should_stop():
            break
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        st = e.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                        continue
                    if stat.S_ISDIR(st.st_mode):
                        stack.append(e.path)
                    else:
                        total += st.st_size
                        count += 1
                        if on_tick is not None and count % 2000 == 0:
                            on_tick(count)
        except OSError:
            continue
    return total, count


def resolve_paths(target: Target):
    p = target.path
    if not p:
        return []
    if target.kind == "glob" or "*" in p or "?" in p:
        import glob as _glob
        try:
            return [x for x in _glob.glob(p) if os.path.exists(x)]
        except Exception:
            return []
    return [p] if os.path.exists(p) else []


# ======================================================================
#  缓存目录嗅探
# ======================================================================
CACHE_NAMES = {
    "temp", "tmp", "cache", "caches", "cache2", "cachedata", "logs", "log",
    "downloading", "tempstate", "tempfiles", "gpucache", "code cache",
    "shadercache", "shadercache2", "cachestorage", "dxcache", "glcache",
    "computecache", "d3dscache", "media cache", "blob_storage",
    "crashdumps", "minidump", "appcache", "cache_data", "cache_data2",
    # 常见应用内嵌浏览器 / 扩展的缓存目录（Electron、CEF、WebView2）
    "webview2cache", "cefcache", "component_crx_cache", "gecko_cache",
    "grshadercache", "remote_resource_cache", "bundle_compile_cache",
}
SKIP_DIRS = {
    "system volume information", "$recycle.bin", "recovery", "config.msi",
    "$winreagent", "$sysreset", "windowsapps", "$windows.~bt", "$windows.~ws",
    "winsxs", "driverstore", "assembly", "catroot2", "system32", "syswow64",
}
SNIFF_BLOCK = re.compile(
    r"(?i)^[a-z]:\\(windows|program files|program files \(x86\)|programdata\\microsoft)(\\|$)")
SYS_SCAN_BLOCK = re.compile(
    r"(?i)^[a-z]:\\(windows|program files|program files \(x86\)|programdata"
    r"|system volume information|\$recycle\.bin)(\\|$)")
# 重复检测额外排除：恢复分区镜像 / 升级暂存，里面的 Winre.wim 重复也不能删
DUP_SCAN_BLOCK = re.compile(
    r"(?i)^[a-z]:\\(windows|program files|program files \(x86\)|programdata"
    r"|system volume information|\$recycle\.bin|recovery|\$winreagent"
    r"|config\.msi|\$windows\.~bt|\$windows\.~ws)(\\|$)")
JUNK_EXT = {".tmp", ".temp", ".bak", ".old", ".dmp", ".mdmp", ".hdmp",
            ".chk", ".etl", ".wer", ".prv", ".log", ".gsf", ".~tmp",
            ".crash", ".stackdump"}

# 散落垃圾（可整盘按扩展名清）：只收明确的临时产物，.bak/.old 这类"可能是备份"的不在其中
JUNK_TMP_EXT = {".tmp", ".temp", ".part", ".crdownload", ".download",
                ".chk", ".etl", ".dmp", ".mdmp", ".hdmp", ".wer", ".prv",
                ".stackdump", ".crash", ".gid", ".~tmp"}
JUNK_LOG_EXT = {".log"}
JUNK_MSP_EXT = {".msp"}
# 下载目录里按扩展名识别安装包：只列出清单让用户勾选，绝不自动删除
INSTALLER_EXT = {".exe", ".msi", ".msix", ".appx", ".appxbundle",
                 ".iso", ".img", ".msu"}
# 「安装包残留」分组关键词：界面分组与智能分析共用
INSTALLER_GROUP_KEYS = ("安装包", "安装器", "安装补丁", "驱动解压", "驱动下载",
                        "patchcache", "package cache", "clickonce",
                        "visual studio", "swsetup", "adobe 更新", "更新安装包")
# 用户自己放的资料目录一律不动
PROTECT_USER = re.compile(
    r"(?i)\\(desktop|documents|pictures|videos|music|onedrive"
    r"|wechat files|tencent files|wechat backup)(\\|$)")


# ======================================================================
#  重复文件检测（三级比对）
# ======================================================================
def _hash_partial(path, size):
    h = hashlib.blake2b(digest_size=16)
    with open(path, "rb", buffering=0) as f:
        h.update(f.read(64 * 1024))
        if size > 128 * 1024:
            try:
                f.seek(-64 * 1024, os.SEEK_END)
                h.update(f.read(64 * 1024))
            except OSError:
                pass
    return h.digest()


def _hash_full(path, on_tick=None):
    """完整哈希。on_tick(已读字节数) 每 16MB 回调一次，供大文件哈希时推进进度条。"""
    h = hashlib.blake2b(digest_size=20)
    read = 0
    nxt = 16 * MB
    with open(path, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
            read += len(b)
            if on_tick is not None and read >= nxt:
                on_tick(read)
                nxt += 16 * MB
    return h.digest()


def find_duplicates(size_map, should_stop=None, on_progress=None):
    """size -> 部分哈希 -> 完整哈希，返回按浪费空间排序的分组。

    进度按「实际处理的文件数 / 字节数」推进（不是按第几组），大文件哈希
    期间也持续上报，条子不会卡住再瞬移。
    """
    stop = should_stop or (lambda: False)
    raw_prog = on_progress or (lambda pct, text: None)
    _gate = [0.0]

    def prog(pct, text=""):
        """限频上报：哈希回调很密，120ms 一次足够看清也不会塞爆界面。"""
        now = time.time()
        if now - _gate[0] < 0.12:
            return
        _gate[0] = now
        raw_prog(int(pct), text)

    cand = []
    for size, paths in size_map.items():
        if len(paths) > 1:
            cand.append((size, paths))
    cand.sort(key=lambda x: -x[0] * (len(x[1]) - 1))
    if not cand:
        raw_prog(100, "没有同尺寸文件")
        return []

    thr = Throttle(60, 0.002)
    # 第二级：首尾 64KB（按文件数推进）
    total2 = sum(len(ps) for _s, ps in cand) or 1
    done2 = 0
    stage2 = []
    for size, paths in cand:
        if stop():
            break
        buckets = {}
        for p in paths:
            if stop():
                break
            done2 += 1
            try:
                k = _hash_partial(p, size)
            except (OSError, IOError):
                continue
            buckets.setdefault(k, []).append(p)
            if done2 % 8 == 0:
                prog(done2 * 45 / total2, "比对内容 %d/%d" % (done2, total2))
            thr.tick()
        for k, ps in buckets.items():
            if len(ps) > 1:
                stage2.append((size, ps))
    raw_prog(45, "开始精确校验…")

    # 第三级：完整哈希（按字节推进，读到哪儿进度跟到哪儿）
    groups = []
    total3 = sum(sz * len(ps) for sz, ps in stage2) or 1
    done3 = 0
    for i, (size, paths) in enumerate(stage2):
        if stop():
            break
        buckets = {}
        for p in paths:
            if stop():
                break
            base = done3
            try:
                k = _hash_full(p, lambda n, _b=base: prog(
                    45 + (_b + n) * 55 / total3,
                    "精确校验 %d/%d" % (i + 1, len(stage2))))
            except (OSError, IOError):
                done3 += size
                continue
            done3 += size
            buckets.setdefault(k, []).append(p)
            thr.tick()
        for k, ps in buckets.items():
            if len(ps) > 1:
                groups.append(DupGroup(size=size, digest=k.hex(), paths=ps))

    groups.sort(key=lambda g: (-g.wasted, -g.size))
    raw_prog(100, "去重完成")
    return groups


def scan_duplicates(drives, min_size=1 * MB, on_progress=None, should_stop=None):
    """独立的重复文件检测：只遍历 + 比对，不碰缓存、不产生清理项。

    主扫描（缓存 / 垃圾）和它是两条互不影响的线，用户可以在「重复文件」
    页单独挑盘、单独开跑，扫完也不会覆盖主扫描的结果。
    返回 (groups, files, wasted)。
    """
    stop = should_stop or (lambda: False)
    prog = on_progress or (lambda pct, text: None)
    size_map = {}
    n = max(len(drives), 1)

    for i, L in enumerate(drives):
        if stop():
            return [], 0, 0
        root = L + ":\\"
        if not os.path.isdir(root):
            continue
        lo, hi = int(i * 55 / n), int((i + 1) * 55 / n)
        pg = SmoothProgress(prog, lo, hi, k=60000.0, tau=15.0)
        pg.push("遍历 %s 盘…" % L)
        # 用 scandir 而不是 os.walk + os.stat：后者每个文件都要多一次 stat，
        # 五十万文件的盘上能差出十几倍时间。
        stack = [root]
        count = 0
        while stack:
            if stop():
                return [], 0, 0
            d = stack.pop()
            try:
                it = os.scandir(d)
            except (OSError, ValueError):
                continue
            try:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            st = e.stat(follow_symlinks=False)
                            # junction（Documents and Settings / Application Data 这类
                            # 兼容性链接）会指回同一批文件，进去一次就把重复算两遍
                            if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                                continue
                            # 系统目录不参与：里面的"重复 DLL"删了会坏系统
                            if not DUP_SCAN_BLOCK.match(e.path):
                                stack.append(e.path)
                        else:
                            st = e.stat(follow_symlinks=False)
                            if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                                continue
                            if st.st_size >= min_size:
                                size_map.setdefault(st.st_size, []).append(e.path)
                    except (OSError, ValueError):
                        continue
                    count += 1
                    if count % 3000 == 0:
                        pg.set_done(count)
                        pg.push("遍历 %s 盘 · 已发现 %s 个文件" % (L, fmt_num(count)))
            finally:
                try:
                    it.close()
                except Exception:
                    pass
        pg.set_done(count)
        pg.finish("%s 盘遍历完成 · %s 个文件" % (L, fmt_num(count)))

    if stop():
        return [], 0, 0
    prog(58, "按大小分组，比对内容…")
    groups = find_duplicates(
        size_map, stop,
        lambda pct, text: prog(58 + int(pct * 42 / 100), text))
    files = sum(len(g.paths) for g in groups)
    wasted = sum(g.wasted for g in groups)
    prog(100, "重复文件查找完成")
    return groups, files, wasted


# ======================================================================
#  扫描器
# ======================================================================
def download_installers(enabled=True, limit=1000):
    """清点「下载」文件夹里的安装包，生成一个默认不勾选的清理项。

    里面也可能有免安装程序的 exe（便携软件），所以只列清单交给用户
    逐个确认，绝不自动勾选、更不会自动删除。
    """
    if not enabled:
        return None
    up = os.environ.get("USERPROFILE") or ""
    base = os.path.join(up, "Downloads")
    if not up or not os.path.isdir(base):
        return None
    rows = []
    stack = [(base, 0)]
    while stack:
        cur, depth = stack.pop()
        try:
            it = os.scandir(cur)
        except OSError:
            continue
        try:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                if stat.S_ISDIR(st.st_mode):
                    if depth < 3:
                        stack.append((e.path, depth + 1))
                    continue
                if os.path.splitext(e.name)[1].lower() in INSTALLER_EXT:
                    rows.append((e.path, st.st_size))
        except OSError:
            pass
        finally:
            try:
                it.close()
            except Exception:
                pass
    if not rows:
        return None
    rows.sort(key=lambda x: -x[1])
    rows = rows[:limit]
    t = Target(3, "下载目录中的安装包", base,
               "Downloads 里下载过的 .exe / .msi / .iso 等安装包副本；默认不勾选，请逐个确认",
               "files", "downloads", sum(sz for _p, sz in rows), len(rows), True)
    t.paths = [p for p, _sz in rows]
    t.default_on = False
    return t


def updater_installers(enabled=True, limit=2000):
    """清点各软件更新器下载的安装包。

    Electron / Squirrel 类更新器会把 installer.exe、pending 包放在
    %LOCALAPPDATA%\\<应用>-updater 或 app_shell_cache_* 里，装完之后
    这些包就是纯占空间；删掉后需要更新时会重新下载。
    """
    if not enabled:
        return None
    lad = os.environ.get("LOCALAPPDATA") or ""
    if not lad or not os.path.isdir(lad):
        return None
    rows = []
    try:
        entries = list(os.scandir(lad))
    except OSError:
        return None
    for e in entries:
        try:
            if not e.is_dir(follow_symlinks=False):
                continue
        except OSError:
            continue
        nm = e.name.lower()
        if not (nm.endswith("-updater") or nm.endswith("_updater")
                or nm.startswith("app_shell_cache_")):
            continue
        stack = [e.path]
        while stack and len(rows) < limit:
            cur = stack.pop()
            try:
                it = os.scandir(cur)
            except OSError:
                continue
            try:
                for f in it:
                    try:
                        st = f.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                        continue
                    if stat.S_ISDIR(st.st_mode):
                        stack.append(f.path)
                    elif st.st_size >= 1 * MB:
                        rows.append((f.path, st.st_size))
            except OSError:
                pass
            finally:
                try:
                    it.close()
                except Exception:
                    pass
    if not rows:
        return None
    rows.sort(key=lambda x: -x[1])
    rows = rows[:limit]
    t = Target(2, "应用更新安装包残留", lad,
               "各软件更新器下载的安装包（installer.exe / pending），删后需要时会重新下载",
               "files", "updater", sum(sz for _p, sz in rows), len(rows), True)
    t.paths = [p for p, _sz in rows]
    t.default_on = True
    return t


class Scanner:
    def __init__(self, drives=None, deep=True, safety=None, dup=True,
                 min_size=DUP_MIN_SIZE, on_progress=None, on_log=None,
                 should_stop=None):
        self.drives = drives or fixed_drives()
        self.deep = deep
        self.safety = safety or Safety()
        self.dup = dup
        self.min_size = min_size
        self.on_progress = on_progress or (lambda pct, text: None)
        self.on_log = on_log or (lambda text: None)
        self.should_stop = should_stop or (lambda: False)

    def run(self) -> Survey:
        t0 = time.time()
        lower_thread_priority()
        tune_gc()

        s = Survey(drives=list(self.drives))
        try:
            s.os_name = "%s %s" % (os.environ.get("OS", "Windows"), sys.getwindowsversion().platform_version)
        except Exception:
            s.os_name = "Windows"

        targets = _build_targets(self.drives)
        self.on_log("识别到 %d 个固定盘：%s" % (len(self.drives), " ".join(self.drives)))
        self.on_log("清理目标模板 %d 项" % len(targets))

        # 进度分段：固定目标 → 全盘遍历 → (去重) → 汇总。
        # 以前去重那段78~98%在主扫描里永远不跑，条子在50%附近干等到瞬移，
        # 现在按「有没有开去重」动态分段，每段都落到实工作量上。
        p_fix = 22.0
        if self.deep and self.dup:
            p_trav, p_dup = 66.0, 95.0
        else:
            p_trav, p_dup = 95.0, 95.0

        # ---- 阶段 1：测量固定目标 ----
        seen = set()
        thr = Throttle(3, 0.0)
        pg1 = SmoothProgress(self.on_progress, 0, p_fix, tau=10.0,
                             expected=float(max(len(targets), 1)))
        for i, t in enumerate(targets):
            if self.should_stop():
                break
            pg1.set_done(i)
            pg1.push("检查：%s" % t.name)
            paths = resolve_paths(t)
            if not paths:
                continue
            got = cnt = 0
            base_cnt = [0]   # 跨路径累计文件数：tick 要平滑续接，不能每次从 0 回退
            for p in paths:
                key = os.path.normpath(p).rstrip("\\").lower()
                if key in seen:
                    continue
                seen.add(key)

                def _tick(n, _i=i, _b=base_cnt, _name=t.name):
                    # 大目录（Windows.old / 更新缓存）一个目标就几十万文件，
                    # 进度跟着文件数渐近爬升，不会整段冻住
                    f = (_b[0] + n) / (_b[0] + n + 3000.0)
                    pg1.set_done(_i + 0.92 * f)
                    pg1.push("检查：%s" % _name)

                try:
                    b, c = dir_stat(p, self.should_stop, on_tick=_tick)
                except Exception:
                    b, c = 0, 0
                got += b
                cnt += c
                base_cnt[0] += c
            if got > 0 or t.kind == "recycle":
                t.nbytes = got
                t.nfiles = cnt
                t.exists = True
            thr.tick()
        pg1.finish("检查完成")

        # 动态发现的目录若已被固定清单覆盖，就不再重复计入
        fixed_dirs = [os.path.normpath(p).rstrip("\\").lower() for p in seen]

        # ---- 阶段 2：全盘遍历 ----
        size_map, dyn = {}, []
        self._dyn = []
        if self.deep:
            self._traverse(s, seen, size_map, dyn, fixed_dirs, p_fix, p_trav)
            targets = targets + self._dyn + getattr(self, "_junk_targets", [])
            # 下载目录里的安装包：只在扫描范围包含系统盘时清点，避免范围外多出条目
            sys_letter = (os.environ.get("SystemDrive") or "C:")[:1].upper()
            self.on_log("清点下载目录中的安装包")
            inst = download_installers(any(L.upper() == sys_letter for L in self.drives))
            if inst:
                targets.append(inst)
            upd = updater_installers(True)
            if upd:
                targets.append(upd)

        # ---- 阶段 3：去重 ----
        if self.deep and self.dup:
            s.dup_checked = True
            self.on_log("开始查找重复文件（>= %s）" % fmt_size(self.min_size))
            groups = find_duplicates(
                size_map, self.should_stop,
                lambda pct, text: self.on_progress(p_trav + pct * (p_dup - p_trav) / 100.0,
                                                   text))
            s.dup_groups = groups
            s.dup_files = sum(len(g.paths) for g in groups)
            s.dup_wasted = sum(g.wasted for g in groups)
            self.on_log("重复文件：%d 组，可回收 %s" % (len(groups), fmt_size(s.dup_wasted)))
            if s.dup_skipped:
                self.on_log("候选超过上限，已跳过 %s 个文件" % fmt_num(s.dup_skipped))

        # ---- 汇总 ----
        s.targets = [t for t in targets if t.exists]
        s.targets.sort(key=lambda x: (x.tier, -x.nbytes))

        self.on_progress(int(p_dup), "分析中")
        s.insights, s.score = analyze(s)
        s.elapsed = time.time() - t0
        self.on_progress(100, "完成")
        return s

    # ------------------------------------------------------------------
    def _traverse(self, s: Survey, seen: set, size_map: dict, dyn: list,
                  fixed_dirs=None, p_lo=22.0, p_hi=95.0):
        big_heap = []      # (size, path, mtime) 小顶堆
        junk_heap = []
        junk_rows = []     # (path, size, ext) 可整盘清理的散落垃圾
        junk_dirs = {}     # 父目录 -> 是否已在固定清理目标里（避免重复计数）
        dir_agg = {}
        ext_bytes = {}
        ext_count = {}
        n_drives = max(len(self.drives), 1)
        thr = Throttle(300, 0.0015)
        cand_count = 0
        fixed_dirs = fixed_dirs or []
        # 遍历占 p_lo → p_hi-3，最后 3 个点留给嗅探缓存统计，全程不回退
        span = (p_hi - 3.0 - p_lo) / n_drives

        for di, L in enumerate(self.drives):
            if self.should_stop():
                break
            root = L + ":\\"
            if not os.path.isdir(root):
                continue
            self.on_log("遍历 %s" % root)
            # 每块盘平分一段进度：段内按已见文件数渐近爬升（+ 耗时兜底），
            # 盘扫完把本段收满。几十万文件的大盘也一直在动，不再冻住后瞬移。
            pg2 = SmoothProgress(self.on_progress, p_lo + span * di,
                                 p_lo + span * (di + 1), k=25000.0, tau=20.0)
            files = nbytes = 0
            tick = 0
            stack = [root]

            while stack:
                if self.should_stop():
                    break
                d = stack.pop()
                try:
                    it = os.scandir(d)
                except OSError:
                    continue
                saw_entry = False          # 复用本次 scandir 判断空目录，省掉第二次列目录
                try:
                    for e in it:
                        saw_entry = True
                        try:
                            st = e.stat(follow_symlinks=False)
                        except OSError:
                            continue
                        attr = getattr(st, "st_file_attributes", 0)
                        if attr & FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                        p = e.path
                        if stat.S_ISDIR(st.st_mode):
                            nm = e.name.lower()
                            if nm in SKIP_DIRS:
                                continue
                            depth = p.count("\\")
                            if (2 <= depth <= 8 and nm in CACHE_NAMES
                                    and not SNIFF_BLOCK.match(p)
                                    and not STEAM_GAME_BLOCK.search(p)
                                    and self.safety.check(p)):
                                dyn.append(p)
                                continue
                            stack.append(p)
                            continue

                        # --- 文件 ---
                        sz = st.st_size
                        files += 1
                        nbytes += sz
                        if sz == 0:
                            s.empty_files += 1
                        tick += 1
                        if tick % 3000 == 0:
                            pg2.set_done(tick)
                            pg2.push("扫描 %s: — %s 个文件" % (L, fmt_num(files)))
                            thr.tick()

                        parts = p.split("\\")
                        key = "\\".join(parts[:3]) if len(parts) >= 4 else "\\".join(parts[:-1])
                        dir_agg[key] = dir_agg.get(key, 0) + sz

                        dot = p.rfind(".")
                        ext = p[dot:].lower() if dot > p.rfind("\\") else "(无扩展名)"
                        ext_bytes[ext] = ext_bytes.get(ext, 0) + sz
                        ext_count[ext] = ext_count.get(ext, 0) + 1

                        if sz >= BIG_FILE_MIN and not STEAM_GAME_BLOCK.search(p):
                            if len(big_heap) < BIG_FILE_KEEP:
                                heapq.heappush(big_heap, (sz, p, st.st_mtime))
                            elif sz > big_heap[0][0]:
                                heapq.heapreplace(big_heap, (sz, p, st.st_mtime))

                        if ext in JUNK_EXT:
                            s.junk_count += 1
                            s.junk_bytes += sz
                            if len(junk_heap) < JUNK_KEEP:
                                heapq.heappush(junk_heap, (sz, p, st.st_mtime))
                            elif sz > junk_heap[0][0]:
                                heapq.heapreplace(junk_heap, (sz, p, st.st_mtime))

                        # 整盘散落的临时文件：收路径，供「可清理项」直接删干净
                        if ((ext in JUNK_TMP_EXT or ext in JUNK_LOG_EXT
                             or ext in JUNK_MSP_EXT)
                                and len(junk_rows) < JUNK_MAX_PATHS
                                and not SYS_SCAN_BLOCK.match(p)
                                and not STEAM_GAME_BLOCK.search(p)
                                and not PROTECT_USER.search(p)):
                            dad = p.rsplit("\\", 1)[0].lower()
                            hit = junk_dirs.get(dad)
                            if hit is None:
                                hit = False
                                for f in fixed_dirs:
                                    if dad == f or dad.startswith(f + "\\"):
                                        hit = True
                                        break
                                junk_dirs[dad] = hit
                            if not hit:
                                junk_rows.append((p, sz, ext))

                        if (self.dup and sz >= self.min_size
                                and not SYS_SCAN_BLOCK.match(p)
                                and not STEAM_GAME_BLOCK.search(p)):
                            if cand_count < DUP_MAX_CANDIDATES:
                                size_map.setdefault(sz, []).append(p)
                                cand_count += 1
                            else:
                                s.dup_skipped += 1
                    # 本次 scandir 一个条目都没有 → 空目录（原来这里要再 os.listdir 一次）
                    if not saw_entry and d != root:
                        s.empty_dirs += 1
                except OSError:
                    pass
                finally:
                    try:
                        it.close()
                    except Exception:
                        pass

            s.total_files += files
            s.total_bytes += nbytes
            s.drive_stats.append((L, nbytes, files))
            pg2.finish("扫描 %s 完成 · %s 个文件" % (L, fmt_num(files)))
            self.on_log("%s: 完成 — %s 文件 / %s" % (L, fmt_num(files), fmt_size(nbytes)))

        # ---- 动态发现的缓存目录 ----
        uniq = {}
        for p in dyn:
            k = p.lower().rstrip("\\")
            if k not in uniq and not SYS_SCAN_BLOCK.match(p):
                uniq[k] = p
        dyn_rows = []
        fixed_dirs = fixed_dirs or []
        # 这一步会 dir_stat 每个嗅探到的缓存目录，大缓存也要十几秒，
        # 单独给 3% 的尾巴，条子继续走而不是停住
        todo = [p for p in uniq.values()
                if not any(p.lower().rstrip("\\") == d
                           or p.lower().rstrip("\\").startswith(d + "\\")
                           for d in fixed_dirs)]
        pg3 = SmoothProgress(self.on_progress, p_hi - 3.0, p_hi, tau=8.0,
                             expected=float(max(len(todo), 1)))
        for di, p in enumerate(todo):
            if self.should_stop():
                break
            pg3.set_done(di)
            pg3.push("统计缓存 %s" % os.path.basename(p))
            try:
                nb, nc = dir_stat(p, self.should_stop,
                                  on_tick=lambda n, _i=di, _nm=os.path.basename(p):
                                  (pg3.set_done(_i + 0.9 * n / (n + 2000.0)),
                                   pg3.push("统计缓存 %s" % _nm)))
            except Exception:
                continue
            if nb < 20 * MB:
                continue
            origin = os.path.basename(p)
            dyn_rows.append(Target(2, "额外缓存 · %s" % origin, p,
                                   "按目录名自动识别：%s" % os.path.dirname(p),
                                   "dir", "dyn", nb, nc, True))
        pg3.finish("缓存统计完成")
        dyn_rows.sort(key=lambda x: -x.nbytes)
        self._dyn = dyn_rows[:60]

        s.big_files = [(p, sz, mt) for sz, p, mt in
                       sorted(big_heap, key=lambda x: -x[0])]
        s.junk_files = [(p, sz, mt) for sz, p, mt in
                        sorted(junk_heap, key=lambda x: -x[0])]
        s.dir_top = sorted(dir_agg.items(), key=lambda x: -x[1])[:DIR_KEEP]
        s.ext_top = sorted(((k, v, ext_count[k]) for k, v in ext_bytes.items()),
                           key=lambda x: -x[1])[:EXT_KEEP]

        # ---- 整盘散落的垃圾做成可清理项（和固定目录不重复） ----
        def _mk(tier, name, note, exts, on=True):
            rows = [(p, sz) for p, sz, e in junk_rows if e in exts]
            if not rows:
                return None
            rows.sort(key=lambda x: -x[1])
            t = Target(tier, name, "整盘散落", note, "files", "junk",
                       sum(sz for _p, sz in rows), len(rows), True)
            t.paths = [p for p, _sz in rows]
            t.default_on = on
            return t

        self._junk_targets = [x for x in (
            _mk(2, "散落的临时文件",
                "各软件残留的 .tmp / .part / .dmp，整盘搜出来的", JUNK_TMP_EXT, True),
            _mk(3, "散落的日志文件",
                "整盘的 .log，删除后程序照常运行", JUNK_LOG_EXT, False),
            _mk(3, "安装补丁包 (.msp)",
                "补丁安装包，删除后修复安装需重新下载", JUNK_MSP_EXT, False),
        ) if x is not None]


# ======================================================================
#  智能分析
# ======================================================================
def _space_health(used_pct):
    """已用率 → 0~1 的连续健康度：70% 以内满分，95% 归零，中间是折线不是台阶。"""
    if used_pct <= 70:
        return 1.0
    if used_pct <= 85:
        return 1.0 - (used_pct - 70) / 15.0 * 0.45       # 1.00 → 0.55
    if used_pct <= 95:
        return 0.55 - (used_pct - 85) / 10.0 * 0.45     # 0.55 → 0.10
    return max(0.0, 0.10 - (used_pct - 95) / 5.0 * 0.10)


def _ratio_health(ratio, full, zero):
    """占比 → 0~1：full 以内满分，zero 归零，中间用 0.8 次幂缓降（小超标不重罚）。"""
    if ratio <= full:
        return 1.0
    t = min(1.0, (ratio - full) / max(1e-9, zero - full))
    return (1.0 - t) ** 0.8


# 各维度权重（space 空间 / clean 可清理缓存 / dup 重复文件 / junk 零散垃圾）
HEALTH_W = (("space", 0.50), ("clean", 0.28), ("dup", 0.12), ("junk", 0.10))


def health_score(s: Survey) -> int:
    """
    磁盘健康度评分：同一台机器、同一状态下扫多少次都该是同一个分。

    旧实现从 100 分开始逐项硬扣（>=80% 扣 8、>=90% 扣 16），空间占用在阈值附近
    上下 1% 就会跳 8~16 分；而且重复文件维度只在勾选检测时才有数据，于是「查了 88、
    没查 100」。这里改成：
      * 每个维度先算 0~1 的连续健康度，再按固定权重加权——没有台阶，就没有跳变；
      * 缺失的维度（没勾选重复检测）不参与归一化，开关检测不会凭空换一个分数；
      * 输入全部来自本次扫描的确定性数据，不含时间、不含随机。
    """
    total = 0
    for L in s.drives:
        try:
            total += drive_space(L)[0]
        except Exception:
            pass

    parts = {}
    # 1) 空间水位：最紧的那块盘占七成，其余平均占三成
    hs = []
    for L in s.drives:
        try:
            cap, free = drive_space(L)
        except Exception:
            continue
        if cap > 0:
            hs.append(_space_health((cap - free) * 100.0 / cap))
    if hs:
        parts["space"] = min(hs) * 0.7 + (sum(hs) / len(hs)) * 0.3

    if total > 0:
        # 2) 可清理缓存占全部磁盘的比例：0.3% 以内满分，3% 归零
        parts["clean"] = _ratio_health(s.sum_clean / float(total), 0.003, 0.030)
        # 3) 零散垃圾：0.5% 以内满分，5% 归零
        parts["junk"] = _ratio_health(s.junk_bytes / float(total), 0.005, 0.050)
        # 4) 重复文件：只有真的查过才评价
        if getattr(s, "dup_checked", False):
            parts["dup"] = _ratio_health(s.dup_wasted / float(total), 0.002, 0.020)

    if not parts:
        return 100
    wsum = sum(w for k, w in HEALTH_W if k in parts)
    if wsum <= 0:
        return 100
    val = sum(w * parts[k] for k, w in HEALTH_W if k in parts) / wsum
    return int(max(5, min(100, val * 100 + 0.5)))


def analyze(s: Survey):
    ins = []

    # 1) 每块盘的空间水位
    for L in s.drives:
        total, free = drive_space(L)
        if total <= 0:
            continue
        used_pct = (total - free) * 100.0 / total
        if used_pct >= 90:
            ins.append(Insight("danger", "%s 盘剩余空间严重不足（%.0f%% 已用）" % (L, used_pct),
                               "仅剩 %s 可用，系统更新和临时文件可能失败。建议先清理再使用。" % fmt_size(free),
                               "清理 T1 + T2，并考虑转移大文件"))
        elif used_pct >= 80:
            ins.append(Insight("warn", "%s 盘空间偏紧（%.0f%% 已用）" % (L, used_pct),
                               "剩余 %s。低于 15%% 时 Windows 会明显变慢。" % fmt_size(free),
                               "建议清理缓存"))
        elif used_pct >= 65:
            ins.append(Insight("info", "%s 盘使用率 %.0f%%" % (L, used_pct),
                               "剩余 %s，属于正常范围。" % fmt_size(free)))

    # 2) 可清理总量
    if s.sum_clean > 0:
        ratio = 0.0
        tot = sum(drive_space(L)[0] for L in s.drives) or 1
        ratio = s.sum_clean * 100.0 / tot
        if s.sum_clean >= 5 * GB:
            ins.append(Insight("warn", "缓存与临时文件累积 %s" % fmt_size(s.sum_clean),
                               "占全部磁盘的 %.1f%%，说明很久没清理过了。" % ratio,
                               "建议执行一次完整清理"))
        else:
            ins.append(Insight("good", "可安全释放 %s" % fmt_size(s.sum_clean),
                               "共 %d 项缓存，占磁盘 %.1f%%。清理后系统和软件会自动重建。" %
                               (len([t for t in s.targets if t.tier <= 2]), ratio),
                               "推荐清理"))

    # 3) 重复文件
    if s.dup_groups:
        if s.dup_wasted >= 1 * GB:
            lvl = "warn"
        elif s.dup_wasted >= 200 * MB:
            lvl = "info"
        else:
            lvl = "good"
        ins.append(Insight(lvl, "重复文件 %d 组，浪费 %s" %
                           (len(s.dup_groups), fmt_size(s.dup_wasted)),
                           "共 %s 个文件内容完全一致。每组保留一份即可，其余删除不影响任何程序。" %
                           fmt_num(s.dup_files),
                           "在「重复文件」页挑出要保留的副本"))

    # 4) 单个项目异常膨胀
    for t in s.targets:
        if t.nbytes >= 8 * GB and t.tier <= 2:
            ins.append(Insight("warn", "%s 异常偏大（%s）" % (t.name, fmt_size(t.nbytes)),
                               "%s —— 单一缓存达到这个体积，通常意味着某个软件在持续写入不清理。" % t.path,
                               "确认该软件是否仍在正常使用"))

    # 5) 临时文件泄漏
    temp_sum = sum(t.nbytes for t in s.targets
                   if t.tier == 1 and ("临时" in t.name or "Temp" in t.path))
    if temp_sum >= 5 * GB:
        ins.append(Insight("warn", "临时文件达 %s" % fmt_size(temp_sum),
                           "正常使用下临时目录不应长期超过 5 GB，可能有软件在崩溃后遗留文件。",
                           "清理后观察是否快速反弹"))

    # 6) 开发缓存
    dev = sum(t.nbytes for t in s.targets if any(
        k in t.path for k in (".gradle", ".m2", "npm", "yarn", "pnpm", "pip",
                              ".nuget", ".cargo", "go-build")))
    if dev >= 300 * MB:
        ins.append(Insight("info", "开发工具缓存 %s" % fmt_size(dev),
                           "清理后下次构建需要重新下载依赖，网络差的环境建议保留。",
                           "不着急的话可以先留着"))

    # 7) 大文件
    if s.big_files:
        top = s.big_files[0]
        ins.append(Insight("info", "最大的单个文件 %s" % fmt_size(top[1]),
                           "%s" % top[0],
                           "确认用途后可手动处理"))

    # 8) 疑似垃圾
    if s.junk_count:
        ins.append(Insight("info", "另有 %s 个零散临时文件，共 %s" %
                           (fmt_num(s.junk_count), fmt_size(s.junk_bytes)),
                           ".tmp / .bak / .dmp / .log 等。其中临时类已列进「可清理项」，"
                           ".bak / .old 可能是备份，不自动删除。"))

    # 9) 系统级可挖掘项
    sysroot = os.environ.get("SystemRoot", "C:\\Windows")
    sd = os.environ.get("SystemDrive", "C:") + "\\"
    hiber = os.path.join(sd, "hiberfil.sys")
    if os.path.isfile(hiber):
        try:
            hb = os.path.getsize(hiber)
        except OSError:
            hb = 0
        if hb > 0:
            ins.append(Insight("info", "休眠文件占用 %s" % fmt_size(hb),
                               "hiberfil.sys 约等于物理内存的四成。关掉休眠能立刻腾出这块，"
                               "代价是没有「休眠」和「快速启动」。",
                               "在「可清理项」勾选它即可关闭（恢复：powercfg /h on）"))
    for name, tip in (("Windows.old", "升级前的旧系统，删除后无法回退上一版本"),
                      ("$WINDOWS.~BT", "升级安装残留")):
        p = os.path.join(sd, name)
        if os.path.isdir(p):
            b, _ = dir_stat(p)
            if b > 0:
                ins.append(Insight("info", "发现 %s（%s）" % (name, fmt_size(b)), tip,
                                   "设置 → 系统 → 存储 → 临时文件中可清理"))

    # 10) 安装包 / 驱动解压残留
    inst = [t for t in s.targets
            if any(k in (t.name + " " + t.path).lower() for k in INSTALLER_GROUP_KEYS)]
    inst_bytes = sum(t.nbytes for t in inst)
    if inst_bytes >= 200 * MB:
        ins.append(Insight("info", "安装包与驱动残留 %s" % fmt_size(inst_bytes),
                           "共 %d 项：驱动解压目录、更新安装包与安装包缓存。"
                           "标记为修复用的安装包默认不勾选，删了会导致修复安装重新下载。" % len(inst),
                           "在「可清理项 → 安装包残留」按需勾选"))

    # 11) 评分结论
    score = health_score(s)
    if not ins:
        ins.append(Insight("good", "磁盘状态良好", "没有发现需要处理的问题。"))
    if score >= 90:
        ins.insert(0, Insight("good", "磁盘健康度 %d 分" % score, "空间充足，缓存量正常。"))
    elif score >= 70:
        ins.insert(0, Insight("info", "磁盘健康度 %d 分" % score, "存在一些可优化项，清理后会更顺畅。"))
    elif score >= 50:
        ins.insert(0, Insight("warn", "磁盘健康度 %d 分" % score, "空间偏紧或缓存较多，建议清理。"))
    else:
        ins.insert(0, Insight("danger", "磁盘健康度 %d 分" % score, "磁盘空间告急，请尽快清理。"))
    return ins, score


# ======================================================================
#  清理执行
# ======================================================================
def clear_dir(path, dry=False, should_stop=None, on_tick=None):
    """清空目录内容但保留目录本身。返回 (freed, files, locked)。

    on_tick(已处理文件数) 每 500 个文件回调一次，供进度条平滑推进。
    """
    freed = [0]
    files = [0]
    locked = [0]
    if not os.path.isdir(path):
        return 0, 0, 0
    dirs = []
    stack = [path]
    while stack:
        if should_stop is not None and should_stop():
            break
        d = stack.pop()
        dirs.append(d)
        try:
            it = os.scandir(d)
        except OSError:
            continue
        try:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if stat.S_ISDIR(st.st_mode):
                    if getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT:
                        if not dry:
                            try:
                                os.rmdir(e.path)
                            except OSError:
                                pass
                    else:
                        stack.append(e.path)
                    continue
                sz = st.st_size
                if dry:
                    freed[0] += sz
                    files[0] += 1
                    continue
                try:
                    os.remove(e.path)
                    freed[0] += sz
                    files[0] += 1
                except OSError:
                    try:
                        os.chmod(e.path, stat.S_IWRITE)
                        os.remove(e.path)
                        freed[0] += sz
                        files[0] += 1
                    except OSError:
                        locked[0] += 1
                if on_tick is not None and files[0] % 500 == 0:
                    on_tick(files[0])
        except OSError:
            pass
        finally:
            try:
                it.close()
            except Exception:
                pass

    if not dry:
        for d in reversed(dirs[1:]):
            try:
                os.rmdir(d)
            except OSError:
                pass
    return freed[0], files[0], locked[0]


def clear_file(path, dry=False):
    try:
        sz = os.path.getsize(path)
    except OSError:
        return 0, 0, 0
    if dry:
        return sz, 1, 0
    try:
        os.remove(path)
        return sz, 1, 0
    except OSError:
        try:
            os.chmod(path, stat.S_IWRITE)
            os.remove(path)
            return sz, 1, 0
        except OSError:
            return 0, 0, 1


def empty_recycle(letter, dry=False):
    """调用 Shell API 清空回收站，兼容 Win7 及以上。"""
    if dry:
        return True
    try:
        flags = 0x1 | 0x2 | 0x4   # 无确认框 / 无进度条 / 无声音
        hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, letter + ":\\", flags)
        return hr == 0
    except Exception:
        return False


def clear_delivery_optimization(dry=False):
    if dry:
        return True
    try:
        import subprocess
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Delete-DeliveryOptimizationCache -Force -ErrorAction SilentlyContinue"],
            creationflags=0x08000000, timeout=120,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def run_hidden(cmd):
    """静默执行一条系统命令（powercfg 之类），不弹窗口。"""
    try:
        import subprocess
        subprocess.run(cmd, shell=True, creationflags=0x08000000, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def _svc(action, name):
    """net stop/start，静默执行，失败不抛异常（兼容 Win7）。"""
    try:
        import subprocess
        subprocess.run(["net", action, name, "/y"] if action == "stop" else ["net", action, name],
                       creationflags=0x08000000, timeout=40,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


@dataclass
class CleanResult:
    freed: int = 0
    files: int = 0
    locked: int = 0
    refused: int = 0          # 被安全护栏拒绝（系统目录/关键系统文件）
    items: list = field(default_factory=list)
    dry: bool = False


def clean_targets(targets, safety=None, dry=False, on_progress=None,
                  on_item=None, should_stop=None):
    safety = safety or Safety()
    prog = on_progress or (lambda pct, text: None)
    item_cb = on_item or (lambda name, freed, files, locked: None)
    stop = should_stop or (lambda: False)
    res = CleanResult(dry=dry)
    total = max(len(targets), 1)
    thr = Throttle(20, 0.001)
    # 每个清理目标平分进度段，段内按实际删除的文件数渐近推进，
    # 大缓存目录清几十万文件时条子也一直在动，不会冻住再瞬移
    pg = SmoothProgress(prog, 0, 100, tau=8.0, expected=float(total))

    for i, t in enumerate(targets):
        if stop():
            break
        pg.set_done(i)
        pg.push("清理：%s" % t.name)
        freed = files = locked = 0

        # 需要先停服务才能删干净的目标
        svc = None
        if "搜索索引" in t.name:
            svc = "WSearch"
        elif "字体缓存(服务)" in t.name:
            svc = "FontCache"
        if svc and not dry:
            _svc("stop", svc)

        if t.kind == "recycle":
            L = t.path[:1]
            nbytes = t.nbytes
            ok = empty_recycle(L, dry)
            if ok and not dry:
                total_, free_ = drive_space(L)
                freed = nbytes
                files = t.nfiles
            elif dry:
                freed = nbytes
                files = t.nfiles
        elif t.kind == "do":
            before = t.nbytes
            clear_delivery_optimization(dry)
            if dry:
                freed = before
            else:
                b2, _ = dir_stat(t.path)
                freed = max(before - b2, 0)
        elif t.kind == "cmd":
            if dry:
                freed = t.nbytes
                files = t.nfiles
            else:
                existed = bool(t.path) and os.path.exists(t.path)
                run_hidden(t.cmd)
                # 命令生效与否，用文件是否真的消失来判断
                if existed and not os.path.exists(t.path):
                    freed = t.nbytes
                    files = max(t.nfiles, 1)
        elif t.kind == "files":
            base_c = [0]
            for p in t.paths:
                if stop():
                    break
                if not safety.check_dup_file(p):
                    res.refused += 1
                    continue
                f, c, l = clear_file(p, dry)
                freed += f
                files += c
                locked += l
                base_c[0] += c
                if len(t.paths) > 20 and base_c[0] % 200 == 0:
                    pg.set_done(i + 0.9 * base_c[0] / (base_c[0] + 2000.0))
                    pg.push("清理：%s" % t.name)
        else:
            base_c = [0]

            def _tick(n, _i=i, _b=base_c, _nm=t.name):
                pg.set_done(_i + 0.9 * (_b[0] + n) / (_b[0] + n + 3000.0))
                pg.push("清理：%s" % _nm)

            for p in resolve_paths(t):
                if not safety.check(p):
                    continue
                if os.path.isdir(p):
                    f, c, l = clear_dir(p, dry, stop, on_tick=_tick)
                else:
                    f, c, l = clear_file(p, dry)
                freed += f
                files += c
                locked += l
                base_c[0] += c
        res.freed += freed
        res.files += files
        res.locked += locked
        if svc and not dry:
            _svc("start", svc)
        res.items.append((t.tier, t.name, t.where, freed, files))
        item_cb(t.name, freed, files, locked)
        thr.tick()

    pg.finish("清理完成")
    return res


def delete_user_files(paths, label="文件", safety=None, dry=False,
                      on_progress=None, should_stop=None):
    """删除用户在列表里逐个勾选的文件（大文件 / 明细列表）。

    只走 check_dup_file 护栏：Windows、Program Files、ProgramData 等系统目录一律拒绝，
    被占用或权限不足的文件跳过并计入 locked，不会中断整批操作。
    """
    safety = safety or Safety()
    prog = on_progress or (lambda pct, text: None)
    stop = should_stop or (lambda: False)
    res = CleanResult(dry=dry)
    total = max(len(paths), 1)
    thr = Throttle(15, 0.001)
    for i, p in enumerate(paths):
        if stop():
            break
        if i % 10 == 0:
            prog(int(i * 100 / total), "删除%s %d/%d" % (label, i + 1, total))
        if not safety.check_dup_file(p):
            res.refused += 1
            continue
        f, c, l = clear_file(p, dry)
        res.freed += f
        res.files += c
        res.locked += l
        res.items.append((0, label, p, f, c))
        thr.tick()
    prog(100, "完成")
    return res


def delete_dup_files(paths, safety=None, dry=False, on_progress=None, should_stop=None):
    """删除用户勾选的重复文件（每组至少保留一份由界面保证）。"""
    return delete_user_files(paths, label="重复文件", safety=safety, dry=dry,
                             on_progress=on_progress, should_stop=should_stop)


# ======================================================================
#  命令行入口（便于自动化 / 自测）
# ======================================================================
# ======================================================================
#  物理内存清理（工作集 + 待机列表 + 文件缓存）
# ======================================================================
class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.c_ulong),
        ("cntUsage", ctypes.c_ulong),
        ("th32ProcessID", ctypes.c_ulong),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", ctypes.c_ulong),
        ("cntThreads", ctypes.c_ulong),
        ("th32ParentProcessID", ctypes.c_ulong),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.c_ulong),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", ctypes.c_ulong), ("HighPart", ctypes.c_long)]


class _LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Luid", _LUID), ("Attributes", ctypes.c_ulong)]


class _TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [("PrivilegeCount", ctypes.c_ulong),
                ("Privileges", _LUID_AND_ATTRIBUTES * 1)]


_MEM_CACHE = {"at": 0.0, "val": (0, 0, 0)}


def mem_status(fresh=False):
    """返回 (总物理内存, 可用物理内存, 使用率%)；失败返回 (0, 0, 0)。

    同一次界面刷新里概览内存条和小窗内存条都会调用它，用 200ms 短缓存
    合并成一次系统调用，读数照样实时。清理前后需要精确读数时传 fresh=True
    跳过缓存。
    """
    now = time.time()
    if not fresh and now - _MEM_CACHE["at"] < 0.2:
        return _MEM_CACHE["val"]
    try:
        st = _MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            val = (0, 0, 0)
        else:
            val = (int(st.ullTotalPhys), int(st.ullAvailPhys), int(st.dwMemoryLoad))
    except Exception:
        val = (0, 0, 0)
    _MEM_CACHE["at"] = now
    _MEM_CACHE["val"] = val
    return val


def _iter_pids():
    """枚举进程 (pid, 映像名)，Win7 可用的 Toolhelp32。"""
    TH32CS_SNAPPROCESS = 0x00000002
    try:
        k32 = ctypes.windll.kernel32
        k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        invalid = (None, 0, -1, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF)
        if snap in invalid:
            return
        try:
            pe = _PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            if not k32.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(pe)):
                return
            while True:
                yield int(pe.th32ProcessID), pe.szExeFile
                if not k32.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(pe)):
                    break
        finally:
            k32.CloseHandle(ctypes.c_void_p(snap))
    except Exception:
        return


def _enable_privilege(name):
    """启用当前进程的某个令牌特权（管理员下才有效）。"""
    from ctypes import wintypes
    TOKEN_ADJUST_PRIVILEGES, TOKEN_QUERY, SE_PRIVILEGE_ENABLED = 0x0020, 0x0008, 0x0002
    try:
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.GetCurrentProcess.argtypes = []
        adv.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                         ctypes.POINTER(wintypes.HANDLE)]
        adv.OpenProcessToken.restype = wintypes.BOOL
        adv.LookupPrivilegeValueW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR,
                                              ctypes.POINTER(_LUID)]
        adv.LookupPrivilegeValueW.restype = wintypes.BOOL
        adv.AdjustTokenPrivileges.argtypes = [wintypes.HANDLE, wintypes.BOOL,
                                              ctypes.POINTER(_TOKEN_PRIVILEGES),
                                              wintypes.DWORD, ctypes.c_void_p,
                                              ctypes.c_void_p]
        adv.AdjustTokenPrivileges.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]

        h = wintypes.HANDLE()
        if not adv.OpenProcessToken(k32.GetCurrentProcess(),
                                    TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
                                    ctypes.byref(h)):
            return False
        try:
            luid = _LUID()
            if not adv.LookupPrivilegeValueW(None, name, ctypes.byref(luid)):
                return False
            tp = _TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED
            ctypes.set_last_error(0)
            if not adv.AdjustTokenPrivileges(h, False, ctypes.byref(tp), 0, None, None):
                return False
            # 1300 = ERROR_NOT_ALL_ASSIGNED，说明当前令牌根本没这个特权
            return ctypes.get_last_error() == 0
        finally:
            k32.CloseHandle(h)
    except Exception:
        return False


# NT 系统信息类编号（ntdll 内部定义）
_SYSINFO_MEMORY_LIST = 80
_SYSINFO_FILE_CACHE_EX = 81
_SYSINFO_COMBINE_MEMORY = 130
_SYSINFO_REGISTRY_RECONCILE = 155

# NtSetSystemInformation(SystemMemoryListInformation) 命令
_MEMCMD_EMPTY_WORKING_SETS = 2
_MEMCMD_FLUSH_MODIFIED_LIST = 3
_MEMCMD_PURGE_STANDBY_LIST = 4
_MEMCMD_PURGE_LOW_STANDBY_LIST = 5


class _SYSTEM_FILECACHE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("CurrentSize", ctypes.c_size_t),
        ("PeakSize", ctypes.c_size_t),
        ("PageFaultCount", ctypes.c_ulong),
        ("MinimumWorkingSet", ctypes.c_size_t),
        ("MaximumWorkingSet", ctypes.c_size_t),
        ("CurrentSizeIncludingTransitionInPages", ctypes.c_size_t),
        ("PeakSizeIncludingTransitionInPages", ctypes.c_size_t),
        ("TransitionRePurposeCount", ctypes.c_ulong),
        ("Flags", ctypes.c_ulong),
    ]


class _MEMORY_COMBINE_INFORMATION_EX(ctypes.Structure):
    _fields_ = [
        ("Handle", ctypes.c_void_p),
        ("PagesCombined", ctypes.c_size_t),
        ("Flags", ctypes.c_ulong),
    ]


def _win_version():
    """返回 (major, minor, build)；取不到返回 (0, 0, 0)。"""
    try:
        v = sys.getwindowsversion()
        return (int(v.major), int(v.minor), int(v.build))
    except Exception:
        return (0, 0, 0)


def _nt_set_system_information(info_class, buf=None, size=0):
    """调用 ntdll.NtSetSystemInformation；NT_SUCCESS 即 status >= 0。"""
    try:
        ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
        fn = ntdll.NtSetSystemInformation
        fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        fn.restype = ctypes.c_long
        ptr = ctypes.cast(ctypes.byref(buf), ctypes.c_void_p) if buf is not None else None
        return fn(info_class, ptr, size) >= 0
    except Exception:
        return False


def _system_memory_command(cmd):
    """NtSetSystemInformation(SystemMemoryListInformation=80) 的通用调用。

    cmd: 2=清空所有工作集 3=刷新修改页列表 4=清空待机列表 5=清空低优先级待机列表
    需要 SeProfileSingleProcessPrivilege。
    """
    if not _enable_privilege("SeProfileSingleProcessPrivilege"):
        return False
    c = ctypes.c_int(cmd)
    return _nt_set_system_information(_SYSINFO_MEMORY_LIST, c, ctypes.sizeof(c))


def _purge_standby_list(do_low=True, do_full=True):
    """清空待机列表：先低优先级，再全量，尽量多还一点。"""
    low = _system_memory_command(_MEMCMD_PURGE_LOW_STANDBY_LIST) if do_low else False
    full = _system_memory_command(_MEMCMD_PURGE_STANDBY_LIST) if do_full else False
    return bool(low or full)


def _empty_all_working_sets():
    """系统级清空进程工作集（比逐个 EmptyWorkingSet 更彻底，覆盖打不开的进程）。"""
    return _system_memory_command(_MEMCMD_EMPTY_WORKING_SETS)


def _flush_modified_list():
    """把修改页列表刷回磁盘，释放这部分脏页占用的物理内存。"""
    return _system_memory_command(_MEMCMD_FLUSH_MODIFIED_LIST)


def _flush_file_cache():
    """裁剪系统文件缓存工作集，需 SeIncreaseQuotaPrivilege。

    优先用 NtSetSystemInformation(SystemFileCacheInformationEx) 把缓存的
    工作集上下限都设为最大值，让系统立刻回收文件缓存；失败再退回
    SetSystemFileCacheSize。
    """
    if not _enable_privilege("SeIncreaseQuotaPrivilege"):
        return False
    try:
        sfci = _SYSTEM_FILECACHE_INFORMATION()
        sfci.MinimumWorkingSet = ctypes.c_size_t(-1).value
        sfci.MaximumWorkingSet = ctypes.c_size_t(-1).value
        if _nt_set_system_information(_SYSINFO_FILE_CACHE_EX, sfci,
                                      ctypes.sizeof(sfci)):
            return True
    except Exception:
        pass
    try:
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.SetSystemFileCacheSize.argtypes = [ctypes.c_size_t, ctypes.c_size_t,
                                               wintypes.DWORD]
        k32.SetSystemFileCacheSize.restype = wintypes.BOOL
        minus1 = ctypes.c_size_t(-1).value
        return bool(k32.SetSystemFileCacheSize(minus1, minus1, 0))
    except Exception:
        return False


def _flush_volume_cache():
    """刷新本地卷的写入缓存（FlushFileBuffers），把脏数据落盘。"""
    from ctypes import wintypes
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                                    wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, wintypes.DWORD,
                                    wintypes.HANDLE]
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        k32.FlushFileBuffers.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
        k32.GetDriveTypeW.restype = wintypes.UINT
        k32.GetLogicalDrives.restype = wintypes.DWORD

        mask = k32.GetLogicalDrives()
        ok = False
        for i in range(26):
            if not (mask & (1 << i)):
                continue
            letter = chr(65 + i)
            if k32.GetDriveTypeW("%s:\\" % letter) not in (2, 3):
                continue  # 只处理可移动盘和固定盘
            h = k32.CreateFileW("\\\\.\\%s:" % letter, 0x40000000, 3, None, 3, 0, None)
            if h in (None, 0, -1, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF):
                continue
            try:
                if k32.FlushFileBuffers(h):
                    ok = True
            finally:
                k32.CloseHandle(h)
        return ok
    except Exception:
        return False


def _flush_registry_cache():
    """刷新注册表配置单元缓存（Windows 8.1+）。"""
    if _win_version() < (6, 3, 9600):
        return False
    _enable_privilege("SeProfileSingleProcessPrivilege")
    return _nt_set_system_information(_SYSINFO_REGISTRY_RECONCILE, None, 0)


def _combine_memory_lists():
    """合并物理内存列表（Windows 10+）。"""
    if _win_version() < (10, 0, 10240):
        return False
    _enable_privilege("SeProfileSingleProcessPrivilege")
    try:
        info = _MEMORY_COMBINE_INFORMATION_EX()
        return _nt_set_system_information(_SYSINFO_COMBINE_MEMORY, info,
                                          ctypes.sizeof(info))
    except Exception:
        return False


class _EmptyWorkingSet(object):
    """EmptyWorkingSet 句柄，psapi 在 XP 起就有；优先原地调用避免重复加载。"""
    def __init__(self):
        self.fn = None
        try:
            self.fn = ctypes.windll.psapi.EmptyWorkingSet
        except Exception:
            try:
                self.fn = ctypes.windll.kernel32.K32EmptyWorkingSet
            except Exception:
                self.fn = None

    def __call__(self, handle):
        if self.fn is None:
            return False
        try:
            return bool(self.fn(handle))
        except Exception:
            return False


@dataclass
class MemResult:
    total: int = 0
    avail_before: int = 0
    avail_after: int = 0
    procs: int = 0          # 成功清空工作集的进程数
    failed: int = 0         # 权限不足 / 系统进程，跳过
    standby: bool = False   # 待机列表是否清空
    filecache: bool = False # 文件缓存是否刷新
    sysws: bool = False     # 系统级清空全部工作集
    modified: bool = False  # 修改页列表是否刷回磁盘
    volume: bool = False    # 卷写入缓存是否刷新
    registry: bool = False  # 注册表缓存是否刷新
    combine: bool = False   # 物理内存列表是否合并
    admin: bool = False

    @property
    def freed(self) -> int:
        return max(self.avail_after - self.avail_before, 0)

    @property
    def load_before(self) -> int:
        return int((self.total - self.avail_before) * 100 / self.total) if self.total else 0

    @property
    def load_after(self) -> int:
        return int((self.total - self.avail_after) * 100 / self.total) if self.total else 0


# 这些进程的工作集不值得清（清了对系统没好处，还容易被安全软件拦）
_MEM_SKIP = {"system", "system idle process", "registry", "memory compression",
             "msmpeng.exe", "csrss.exe", "wininit.exe", "smss.exe", "lsass.exe",
             "services.exe", "fontdrvhost.exe", "dwm.exe"}


def clean_memory(on_progress=None, should_stop=None,
                 do_standby=True, do_filecache=True, skip_self=True,
                 do_processes=True, do_sysws=True, do_modified=True,
                 do_volume=True, do_low_standby=True,
                 do_registry=True, do_combine=True) -> MemResult:
    """
    清理物理内存占用（极限模式）：
      1) 逐个进程 EmptyWorkingSet —— 把工作集交还系统，不结束任何进程
      2) 系统级 MemoryEmptyWorkingSets —— 连打不开的系统进程一起交还
      3) 裁剪系统文件缓存工作集
      4) 刷新本地卷写入缓存
      5) MemoryFlushModifiedList —— 修改页刷回磁盘
      6) 清空低优先级 + 全部待机列表
      7) 刷新注册表缓存（Win8.1+）
      8) 合并物理内存列表（Win10+）
    全部是「让出缓存」，不关程序、不丢数据；代价是随后首次访问稍慢。
    """
    prog = on_progress or (lambda pct, text: None)
    stop = should_stop or (lambda: False)
    total, avail0, _ = mem_status(fresh=True)
    res = MemResult(total=total, avail_before=avail0,
                    admin=bool(getattr(ctypes.windll.shell32, "IsUserAnAdmin", None)
                               and ctypes.windll.shell32.IsUserAnAdmin()))
    empty = _EmptyWorkingSet()
    mypid = os.getpid()
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_QUERY_INFORMATION = 0x0400
    PROCESS_SET_QUOTA = 0x0100
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p

    pids = []
    if do_processes:
        for pid, name in _iter_pids():
            if pid in (0, 4) or (name or "").lower() in _MEM_SKIP:
                continue
            if skip_self and pid == mypid:
                continue
            pids.append((pid, name))

    n = max(len(pids), 1)
    for i, (pid, name) in enumerate(pids):
        if stop():
            break
        if i % 5 == 0:
            prog(int(i * 58 / n), "释放进程内存：%s" % (name or pid))
        h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_SET_QUOTA
                            | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            res.failed += 1
            continue
        try:
            if empty(h):
                res.procs += 1
            else:
                res.failed += 1
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))

    if do_sysws and not stop():
        prog(62, "交还系统级工作集…")
        res.sysws = _empty_all_working_sets()
    if do_filecache and not stop():
        prog(68, "裁剪系统文件缓存…")
        res.filecache = _flush_file_cache()
    if do_volume and not stop():
        prog(74, "刷新卷缓存…")
        res.volume = _flush_volume_cache()
    if do_modified and not stop():
        prog(80, "刷新修改页缓存…")
        res.modified = _flush_modified_list()
    if (do_standby or do_low_standby) and not stop():
        prog(86, "清空系统待机缓存…")
        res.standby = _purge_standby_list(do_low=do_low_standby, do_full=do_standby)
    if do_registry and not stop():
        prog(91, "刷新注册表缓存…")
        res.registry = _flush_registry_cache()
    if do_combine and not stop():
        prog(96, "合并内存列表…")
        res.combine = _combine_memory_lists()

    prog(100, "完成")
    _, avail1, _ = mem_status(fresh=True)
    res.avail_after = avail1
    return res


# ======================================================================
#  磁盘工具：介质类型 / 碎片整理 / 分区 / 健康 / 深度清理
# ======================================================================
CREATE_NO_WINDOW = 0x08000000


def _ps(script, timeout=40):
    """跑一段 PowerShell，返回 UTF-8 文本（失败返回空串，不抛异常）。"""
    import subprocess
    pre = ("$OutputEncoding=[Console]::OutputEncoding="
           "[Text.Encoding]::UTF8;$ProgressPreference='SilentlyContinue';"
           "$ErrorActionPreference='SilentlyContinue';")
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive",
                            "-ExecutionPolicy", "Bypass", "-Command", pre + script],
                           creationflags=CREATE_NO_WINDOW, timeout=timeout,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return p.stdout.decode("utf-8", "replace")
    except Exception:
        return ""


def _ps_json(script, timeout=40):
    import json
    txt = _ps(script, timeout).strip()
    if not txt:
        return []
    try:
        d = json.loads(txt)
    except Exception:
        return []
    if isinstance(d, dict):
        return [d]
    return d if isinstance(d, list) else []


def _run_capture(args, timeout=180):
    """静默跑一条命令，返回合并后的输出文本（按本地代码页解码）。"""
    import subprocess
    try:
        p = subprocess.run(args, creationflags=CREATE_NO_WINDOW, timeout=timeout,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.stdout.decode("mbcs", "replace")
    except Exception:
        return ""


def disk_health():
    """物理盘健康：名称 / 介质 / 总线 / 容量 / 健康状态 / 温度 / 通电时间 / 磨损。

    走 PowerShell 的 Get-PhysicalDisk + Get-StorageReliabilityCounter：
    SATA 与 NVMe 都能读，比自己拼 IOCTL_SMART_RECEIVE_DRIVE_DATA 稳，
    而且不用区分 ATA / NVMe 两套协议。
    """
    script = (
        "Get-PhysicalDisk | ForEach-Object { $d=$_; "
        "$c = $d | Get-StorageReliabilityCounter; "
        "[pscustomobject]@{ "
        "name=$d.FriendlyName; media=[string]$d.MediaType; bus=[string]$d.BusType; "
        "size=$d.Size; health=[string]$d.HealthStatus; op=[string]$d.OperationalStatus; "
        "serial=$d.SerialNumber; "
        "temp=$c.Temperature; hours=$c.PowerOnHours; wear=$c.Wear; "
        "rdErr=$c.ReadErrorsUncorrected; wrErr=$c.WriteErrorsUncorrected; "
        "startStop=$c.StartStopCycleCount } } | ConvertTo-Json -Compress")
    out = []
    for d in _ps_json(script, 40):
        def num(k):
            v = d.get(k)
            try:
                return int(v)
            except (TypeError, ValueError):
                return None
        out.append(dict(name=str(d.get("name") or "—"),
                        media=str(d.get("media") or ""),
                        bus=str(d.get("bus") or ""),
                        size=num("size") or 0,
                        health=str(d.get("health") or ""),
                        op=str(d.get("op") or ""),
                        serial=str(d.get("serial") or "").strip(),
                        temp=num("temp"), hours=num("hours"),
                        wear=num("wear"), rdErr=num("rdErr"),
                        wrErr=num("wrErr"), startStop=num("startStop")))
    return out


def partition_layout():
    """分区表：每块物理盘下的所有分区（含无盘符的 EFI / 恢复分区）。"""
    script = (
        "Get-Partition | ForEach-Object { $p=$_; $v = $p | Get-Volume; "
        "[pscustomobject]@{ "
        "disk=$p.DiskNumber; num=$p.PartitionNumber; "
        "letter=([string]$p.DriveLetter).Trim(); size=$p.Size; off=$p.Offset; "
        "type=[string]$p.Type; label=[string]$v.FileSystemLabel; "
        "fs=[string]$v.FileSystem; free=$v.SizeRemaining; "
        "vtype=[string]$v.DriveType } } | ConvertTo-Json -Compress")
    out = []
    for d in _ps_json(script, 40):
        def num(k):
            v = d.get(k)
            try:
                return int(v)
            except (TypeError, ValueError):
                return None
        out.append(dict(disk=num("disk") or 0,
                        num=num("num") or 0,
                        letter=(d.get("letter") or "").strip(),
                        size=num("size") or 0,
                        off=num("off") or 0,
                        type=str(d.get("type") or ""),
                        label=str(d.get("label") or ""),
                        fs=str(d.get("fs") or ""),
                        free=num("free") if num("free") is not None else None,
                        vtype=str(d.get("vtype") or "")))
    out.sort(key=lambda x: (x["disk"], x["off"]))
    return out


def disk_map():
    """物理盘编号 -> 概况，给分区页的盘头用。"""
    m = {}
    for i, d in enumerate(disk_health()):
        m[i] = d
    return m


def is_ssd_media(media):
    return "SSD" in (media or "").upper() or "Solid" in (media or "")


def drive_media():
    """盘符 -> 物理盘信息（介质类型、总线、型号），给碎片整理页判断 SSD/HDD。"""
    try:
        parts = partition_layout()
        disks = disk_map()
    except Exception:
        return {}
    out = {}
    for p in parts:
        L = (p.get("letter") or "").strip().strip("\x00")
        if not L:
            continue
        d = disks.get(p.get("disk"), {})
        out[L] = dict(media=d.get("media", "") or "",
                      bus=d.get("bus", "") or "",
                      name=d.get("name", "") or "",
                      fs=p.get("fs", "") or "",
                      size=p.get("size", 0),
                      free=p.get("free"))
    return out


def dism_analyze(on_line=None, should_stop=None):
    """Dism 分析组件存储，返回 (可回收字节, 退出码)。"""
    import subprocess
    cb = on_line or (lambda s: None)
    stop = should_stop or (lambda: False)
    freed = 0
    try:
        p = subprocess.Popen(["Dism.exe", "/Online", "/Cleanup-Image", "/AnalyzeComponentStore"],
                             creationflags=CREATE_NO_WINDOW,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except Exception as e:
        cb("Dism 启动失败：%s" % e)
        return 0, -1
    buf = b""
    import re as _re
    while True:
        if stop():
            try:
                p.kill()
            except Exception:
                pass
            return 0, -2
        chunk = p.stdout.read(512)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf or b"\r" in buf:
            j = min([x for x in (buf.find(b"\n"), buf.find(b"\r")) if x >= 0])
            line, buf = buf[:j], buf[j + 1:]
            s = line.decode("mbcs", "replace").strip()
            if not s or set(s) <= set("=- "):
                continue
            cb(s)
            m = _re.search(r"([\d.,]+)\s*(GB|MB|KB)", s)
            if m and ("回收" in s or "Reclaimable" in s or "可回收" in s):
                try:
                    v = float(m.group(1).replace(",", ""))
                except ValueError:
                    v = 0
                unit = m.group(2)
                mul = {"GB": GB, "MB": MB, "KB": KB}[unit]
                freed = max(freed, int(v * mul))
    try:
        p.wait(timeout=5)
    except Exception:
        pass
    return freed, p.returncode


def set_volume_label(letter, label):
    """改卷标（不需要格式化，只改名字）。"""
    ok = ctypes.windll.kernel32.SetVolumeLabelW("%s:\\" % letter, label)
    return bool(ok)


def set_drive_letter(old, new):
    """改盘符：走 mountvol / PowerShell Set-Partition。"""
    out = _ps("Set-Partition -DriveLetter %s -NewDriveLetter %s -ErrorAction Stop; 'OK'"
              % (old, new), 40)
    return "OK" in out


def chkdsk_scan(letter, on_line=None):
    """只读检查文件系统（/scan，不改任何东西）。"""
    import subprocess
    cb = on_line or (lambda s: None)
    try:
        p = subprocess.Popen(["chkdsk.exe", "%s:" % letter, "/scan"],
                             creationflags=CREATE_NO_WINDOW,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except Exception as e:
        cb("chkdsk 启动失败：%s" % e)
        return -1
    buf = b""
    while True:
        chunk = p.stdout.read(512)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            j = buf.find(b"\n")
            s = buf[:j].decode("mbcs", "replace").strip()
            buf = buf[j + 1:]
            if s:
                cb(s)
    try:
        p.wait(timeout=5)
    except Exception:
        pass
    return p.returncode


def defrag_analyze(letter, timeout=240):
    """分析碎片率。机械盘有意义，固态盘只用来确认是否需要 retrim。"""
    txt = _run_capture(["defrag.exe", "%s:" % letter, "/A"], timeout)
    pct = None
    import re as _re
    for m in _re.finditer(r"(\d{1,3})\s*%", txt):
        v = int(m.group(1))
        if 0 <= v <= 100:
            pct = v if pct is None else max(pct, v)
    return pct, txt


def defrag_run(letter, on_line=None, should_stop=None, ssd=False):
    """执行优化：固态盘走 /L（retrim），机械盘走 /O（碎片整理）。

    命令行工具没法给百分比，这里把每行输出透传给界面当日志。
    """
    import subprocess
    cb = on_line or (lambda s: None)
    stop = should_stop or (lambda: False)
    args = ["defrag.exe", "%s:" % letter, "/L" if ssd else "/O", "/V"]
    try:
        p = subprocess.Popen(args, creationflags=CREATE_NO_WINDOW,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except Exception as e:
        cb("启动失败：%s" % e)
        return -1
    buf = b""
    try:
        while True:
            if stop():
                try:
                    p.kill()
                except Exception:
                    pass
                cb("已取消")
                return -2
            chunk = p.stdout.read(256)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf or b"\r" in buf:
                i = min([x for x in (buf.find(b"\n"), buf.find(b"\r")) if x >= 0])
                line, buf = buf[:i], buf[i + 1:]
                s = line.decode("mbcs", "replace").strip()
                if s:
                    cb(s)
    finally:
        try:
            p.wait(timeout=5)
        except Exception:
            pass
    return p.returncode


# ---------------- 深度清理 ----------------
DEEP_TARGETS = [
    # id, 名称, 说明, 风险等级(1 安全 / 2 注意 / 3 不可回退), 建议
    ("updcache", "Windows 更新缓存",
     "已下载的更新包，清掉后需要时会自动重新下载（SoftwareDistribution\\Download）", 1, "推荐"),
    ("thumbcache", "缩略图缓存",
     "Explorer 生成的图片/视频缩略图，清掉后打开文件夹会重新生成", 1, "推荐"),
    ("errorreports", "Windows 错误报告",
     "程序崩溃时系统收集的错误日志和转储摘要，对日常使用无影响", 1, "推荐"),
    ("minidump", "崩溃转储文件",
     "蓝屏/程序崩溃时写下的 Minidump 和 MEMORY.DMP，仅供事后排查", 1, "推荐"),
    ("deliveryopt", "传递优化缓存",
     "P2P 分发的更新缓存，清掉不影响已装更新", 1, "推荐"),
    ("hiber", "休眠文件 hiberfil.sys",
     "关掉休眠与快速启动，立刻释放约内存 40% 的空间；随时可以再打开", 2, "推荐"),
    ("winsxs", "组件存储（WinSxS）",
     "Dism 清理被新版本取代的旧组件，通常能腾出 1–5 GB；清理后无法卸载已装的更新", 3, "谨慎"),
    ("winold", "旧系统 Windows.old",
     "升级前的完整系统备份，删除后无法回退到上一个 Windows 版本", 3, "谨慎"),
    ("prefetch", "预读取缓存 Prefetch",
     "程序启动加速缓存，清掉后前几次打开程序会变慢，系统会重新学习", 3, "不推荐"),
    ("installer", "Windows Installer 缓存",
     "已安装软件的补丁/卸载包，清掉后修复和卸载可能失败", 3, "不推荐"),
]


def deep_sizes():
    """深度清理项的体积（能快速算的算，算不了的返回 None）。"""
    out = {}
    win = os.environ.get("SystemDrive", "C:") + "\\"
    try:
        old = os.path.join(win, "Windows.old")
        out["winold"] = dir_stat(old)[0] if os.path.isdir(old) else 0
    except Exception:
        out["winold"] = 0
    try:
        d = os.path.join(win, "Windows", "SoftwareDistribution", "Download")
        out["updcache"] = dir_stat(d)[0] if os.path.isdir(d) else 0
    except Exception:
        out["updcache"] = 0
    try:
        f = os.path.join(win, "hiberfil.sys")
        out["hiber"] = os.path.getsize(f) if os.path.exists(f) else 0
    except Exception:
        out["hiber"] = 0
    # 缩略图缓存
    try:
        d = os.path.join(win, "Users")
        total = 0
        if os.path.isdir(d):
            for u in os.listdir(d):
                td = os.path.join(d, u, "AppData", "Local", "Microsoft",
                                  "Windows", "Explorer")
                if os.path.isdir(td):
                    for fn in os.listdir(td):
                        if fn.startswith("thumbcache_"):
                            try:
                                total += os.path.getsize(os.path.join(td, fn))
                            except OSError:
                                pass
        out["thumbcache"] = total
    except Exception:
        out["thumbcache"] = 0
    # 错误报告
    try:
        d = os.path.join(win, "ProgramData", "Microsoft", "Windows", "WER")
        out["errorreports"] = dir_stat(d)[0] if os.path.isdir(d) else 0
    except Exception:
        out["errorreports"] = 0
    # 崩溃转储
    try:
        total = 0
        md = os.path.join(win, "Windows", "Minidump")
        if os.path.isdir(md):
            total += dir_stat(md)[0]
        mf = os.path.join(win, "Windows", "MEMORY.DMP")
        if os.path.exists(mf):
            total += os.path.getsize(mf)
        out["minidump"] = total
    except Exception:
        out["minidump"] = 0
    # 传递优化
    try:
        d = os.path.join(win, "Windows", "SoftwareDistribution", "DeliveryOptimization")
        out["deliveryopt"] = dir_stat(d)[0] if os.path.isdir(d) else 0
    except Exception:
        out["deliveryopt"] = 0
    # 预读取
    try:
        d = os.path.join(win, "Windows", "Prefetch")
        out["prefetch"] = dir_stat(d)[0] if os.path.isdir(d) else 0
    except Exception:
        out["prefetch"] = 0
    # Installer 缓存（只算大小，不建议清）
    try:
        d = os.path.join(win, "Windows", "Installer")
        out["installer"] = dir_stat(d)[0] if os.path.isdir(d) else 0
    except Exception:
        out["installer"] = 0
    out["winsxs"] = None      # 需要 Dism 分析，交给按钮
    return out


def run_deep(ids, on_line=None, on_progress=None, should_stop=None):
    """执行深度清理。ids 来自 DEEP_TARGETS。返回 (释放字节, 说明列表)。"""
    import subprocess
    cb = on_line or (lambda s: None)
    prog = on_progress or (lambda p, t: None)
    stop = should_stop or (lambda: False)
    freed = 0
    notes = []
    win = os.environ.get("SystemDrive", "C:") + "\\"
    total = max(len(ids), 1)

    for i, key in enumerate(ids):
        if stop():
            break
        prog(int(i * 100 / total), key)
        if key == "winsxs":
            cb("> Dism /Online /Cleanup-Image /StartComponentCleanup")
            try:
                p = subprocess.Popen(
                    ["Dism.exe", "/Online", "/Cleanup-Image", "/StartComponentCleanup"],
                    creationflags=CREATE_NO_WINDOW,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                buf = b""
                while True:
                    if stop():
                        try:
                            p.kill()
                        except Exception:
                            pass
                        break
                    chunk = p.stdout.read(256)
                    if not chunk:
                        break
                    buf += chunk
                    while b"\n" in buf or b"\r" in buf:
                        j = min([x for x in (buf.find(b"\n"), buf.find(b"\r")) if x >= 0])
                        line, buf = buf[:j], buf[j + 1:]
                        s = line.decode("mbcs", "replace").strip()
                        # Dism 的进度条是一行行刷 \r 的，只留带百分号的
                        if s and ("%" in s or "Error" in s or "错误" in s):
                            cb(s)
                p.wait(timeout=5)
                notes.append(("winsxs", p.returncode == 0))
            except Exception as e:
                cb("Dism 失败：%s" % e)
                notes.append(("winsxs", False))

        elif key == "winold":
            old = os.path.join(win, "Windows.old")
            if not os.path.isdir(old):
                cb("没有 Windows.old，跳过")
                continue
            cb("> 接管权限并删除 %s" % old)
            _run_capture(["takeown", "/F", old, "/R", "/A", "/D", "Y"], 1800)
            _run_capture(["icacls", old, "/grant", "*S-1-5-32-544:F", "/T", "/C", "/Q"], 1800)
            _run_capture(["cmd", "/c", "rd", "/s", "/q", old], 1800)
            left = dir_stat(old)[0] if os.path.isdir(old) else 0
            freed += 0
            notes.append(("winold", left == 0))
            cb("Windows.old 已删除" if left == 0 else "部分文件被占用，未能完全删除")

        elif key == "updcache":
            d = os.path.join(win, "Windows", "SoftwareDistribution", "Download")
            before = dir_stat(d)[0] if os.path.isdir(d) else 0
            cb("> 停止 wuauserv / bits 并清空更新缓存")
            _svc("stop", "wuauserv")
            _svc("stop", "bits")
            clear_dir(d)
            _svc("start", "wuauserv")
            _svc("start", "bits")
            after = dir_stat(d)[0] if os.path.isdir(d) else 0
            freed += max(0, before - after)
            notes.append(("updcache", after < before or before == 0))
            cb("更新缓存已清空")

        elif key == "hiber":
            f = os.path.join(win, "hiberfil.sys")
            before = os.path.getsize(f) if os.path.exists(f) else 0
            cb("> powercfg /h off")
            ok = run_hidden("powercfg /h off")
            after = os.path.getsize(f) if os.path.exists(f) else 0
            freed += max(0, before - after)
            notes.append(("hiber", ok))
            cb("休眠已关闭，hiberfil.sys 已释放" if after == 0 else "关闭失败（可能已被关闭）")

        elif key == "thumbcache":
            d = os.path.join(win, "Users")
            before = 0
            deleted = 0
            cb("> 清理缩略图缓存")
            for u in (os.listdir(d) if os.path.isdir(d) else []):
                td = os.path.join(d, u, "AppData", "Local", "Microsoft",
                                  "Windows", "Explorer")
                if not os.path.isdir(td):
                    continue
                for fn in os.listdir(td):
                    if not fn.startswith("thumbcache_"):
                        continue
                    fp = os.path.join(td, fn)
                    try:
                        sz = os.path.getsize(fp)
                        os.remove(fp)
                        before += sz
                        deleted += 1
                    except OSError:
                        pass
            freed += before
            notes.append(("thumbcache", deleted > 0 or before == 0))
            cb("已删除 %d 个缩略图缓存文件" % deleted)

        elif key == "errorreports":
            d = os.path.join(win, "ProgramData", "Microsoft", "Windows", "WER")
            before = dir_stat(d)[0] if os.path.isdir(d) else 0
            cb("> 清理 Windows 错误报告")
            clear_dir(d)
            after = dir_stat(d)[0] if os.path.isdir(d) else 0
            freed += max(0, before - after)
            notes.append(("errorreports", after < before or before == 0))
            cb("错误报告已清空")

        elif key == "minidump":
            before = 0
            deleted = 0
            cb("> 清理崩溃转储")
            md = os.path.join(win, "Windows", "Minidump")
            if os.path.isdir(md):
                for fn in os.listdir(md):
                    fp = os.path.join(md, fn)
                    try:
                        sz = os.path.getsize(fp)
                        os.remove(fp)
                        before += sz
                        deleted += 1
                    except OSError:
                        pass
            mf = os.path.join(win, "Windows", "MEMORY.DMP")
            if os.path.exists(mf):
                try:
                    sz = os.path.getsize(mf)
                    os.remove(mf)
                    before += sz
                    deleted += 1
                except OSError:
                    pass
            freed += before
            notes.append(("minidump", deleted > 0 or before == 0))
            cb("已删除 %d 个转储文件" % deleted)

        elif key == "deliveryopt":
            d = os.path.join(win, "Windows", "SoftwareDistribution", "DeliveryOptimization")
            before = dir_stat(d)[0] if os.path.isdir(d) else 0
            cb("> 清理传递优化缓存")
            clear_dir(d)
            after = dir_stat(d)[0] if os.path.isdir(d) else 0
            freed += max(0, before - after)
            notes.append(("deliveryopt", after < before or before == 0))
            cb("传递优化缓存已清空")

        elif key == "prefetch":
            d = os.path.join(win, "Windows", "Prefetch")
            before = dir_stat(d)[0] if os.path.isdir(d) else 0
            cb("> 清理预读取缓存")
            clear_dir(d)
            after = dir_stat(d)[0] if os.path.isdir(d) else 0
            freed += max(0, before - after)
            notes.append(("prefetch", after < before or before == 0))
            cb("预读取缓存已清空（前几次启动程序会变慢）")

        elif key == "installer":
            cb("Windows Installer 缓存不建议清理，跳过（如确认要清请手动操作）")
            notes.append(("installer", False))

    prog(100, "完成")
    return freed, notes


def _cli():
    import argparse
    ap = argparse.ArgumentParser(description="磁盘清理大师 引擎")
    ap.add_argument("--scan", action="store_true", help="只扫描并输出结论")
    ap.add_argument("--clean", action="store_true", help="扫描后清理 T1+T2")
    ap.add_argument("--tier3", action="store_true", help="清理时包含 T3")
    ap.add_argument("--dry", action="store_true", help="演练，不实际删除")
    ap.add_argument("--drives", default="", help="指定盘符，如 CD")
    ap.add_argument("--no-dup", action="store_true", help="跳过重复文件检测")
    ap.add_argument("--min-size", type=int, default=1, help="去重最小体积(MB)")
    ap.add_argument("--mem", action="store_true", help="只清理物理内存后退出")
    args = ap.parse_args()

    if args.mem:
        t, a, l = mem_status()
        print("清理前: 可用 %s / 共 %s, 占用 %d%%" % (fmt_size(a), fmt_size(t), l))
        r = clean_memory(on_progress=lambda p, s: None)
        print("进程 %d 个 | 待机列表 %s | 文件缓存 %s | 卷缓存 %s | 注册表 %s | 内存列表 %s"
              % (r.procs, "已清空" if r.standby else "未清空",
                 "已裁剪" if r.filecache else "未裁剪",
                 "已刷新" if r.volume else "未刷新",
                 "已刷新" if r.registry else "未刷新",
                 "已合并" if r.combine else "未合并"))
        print("释放 %s，占用 %d%% -> %d%%"
              % (fmt_size(r.freed), r.load_before, r.load_after))
        return

    drives = list(args.drives.upper()) if args.drives else fixed_drives()
    print("固定盘: %s" % " ".join(drives))
    sc = Scanner(drives=drives, deep=True, dup=not args.no_dup,
                 min_size=max(args.min_size, 1) * MB,
                 on_progress=lambda p, t: None,
                 on_log=lambda t: print("  · %s" % t))
    s = sc.run()
    print("\n扫描文件 %s / %s，用时 %.1fs" %
          (fmt_num(s.total_files), fmt_size(s.total_bytes), s.elapsed))
    print("T1 %s | T2 %s | T3 %s" % (fmt_size(s.sum_t1), fmt_size(s.sum_t2), fmt_size(s.sum_t3)))
    print("重复 %d 组 / 浪费 %s" % (len(s.dup_groups), fmt_size(s.dup_wasted)))
    print("健康分 %d" % s.score)
    for t in sc._dyn[:10]:
        print("  动态缓存 %-22s %10s  %s" % (t.name[:22], t.size_text, t.path))
    if args.clean:
        todo = [t for t in s.targets if t.tier <= (3 if args.tier3 else 2)]
        r = clean_targets(todo, dry=args.dry, on_item=lambda n, f, c, l: None)
        print("清理%s: %s / %s 文件" % ("（演练）" if args.dry else "", fmt_size(r.freed), fmt_num(r.files)))


if __name__ == "__main__":
    _cli()
