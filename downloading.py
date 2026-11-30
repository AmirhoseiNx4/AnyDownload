import os
import sys
import json
import ctypes
from ctypes import wintypes
import threading
import shutil
import subprocess
import tempfile
import tkinter as tk
import tkinter.font as tkfont
import winreg
import webbrowser
from urllib.parse import urlparse
import pystray
from PIL import Image
from tkinter import (ttk, filedialog, messagebox)
import yt_dlp
APP_NAME = 'AnyDownload'
APP_VERSION = '5.0'
AUDIO_QUALITY_OPTIONS = ('320 kbps', '256 kbps', '192 kbps', '128 kbps', 'Original')
BG = '#0C131F'
CARD = '#162336'
FIELD = '#1B2B40'
PANEL = '#132033'
ROW = '#142238'
LINE = '#27384E'
TEXT = '#EBF2FA'
MUTED = '#8FA1B8'
ACCENT = '#27BEAB'
GREEN = '#27BE87'
RED = '#DC5B68'
AMBER = '#D9A54B'
VIOLET = '#7168F5'

def app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _downloads_root():
    override = os.environ.get('ANYDOWNLOAD_DOWNLOADS_DIR')
    if override:
        return os.path.abspath(os.path.expandvars(os.path.expanduser(override)))
    # Use this Windows account's local Downloads folder; do not integrate with cloud folders.
    return os.path.abspath(os.path.join(os.path.expanduser('~'), 'Downloads'))

def _merge_legacy_downloads(source, target):
    try:
        os.makedirs(target, exist_ok=True)
        for name in os.listdir(source):
            source_item = os.path.join(source, name)
            target_item = os.path.join(target, name)
            if os.path.exists(target_item):
                stem, suffix = os.path.splitext(name)
                index = 2
                while os.path.exists(target_item):
                    target_item = os.path.join(target, f'{stem} ({index}){suffix}')
                    index += 1
            shutil.move(source_item, target_item)
        if not os.listdir(source):
            os.rmdir(source)
    except Exception:
        pass

def default_download_dir():
    downloads = _downloads_root()
    target = os.path.join(downloads, 'AnyDownload')
    os.makedirs(downloads, exist_ok=True)

    # Migrate older folder names without overwriting any existing downloads.
    for legacy_name in ('Any Download', 'Downloading'):
        legacy = os.path.join(downloads, legacy_name)
        if not os.path.isdir(legacy) or os.path.normcase(legacy) == os.path.normcase(target):
            continue
        if not os.path.exists(target):
            try:
                os.rename(legacy, target)
                continue
            except OSError:
                pass
        _merge_legacy_downloads(legacy, target)

    os.makedirs(target, exist_ok=True)
    return target

def resource_path(name):
    base = getattr(sys, '_MEIPASS', app_dir())
    return os.path.join(base, name)

def settings_path():
    base = os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming')
    folder = os.path.join(base, 'AnyDownload')
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, 'settings.json')

    # Migrate the old portable Data\Roaming settings file to per-user AppData.
    legacy = os.path.join(app_dir(), 'Data', 'Roaming', 'AnyDownload', 'settings.json')
    if os.path.isfile(legacy) and os.path.normcase(os.path.abspath(legacy)) != os.path.normcase(os.path.abspath(target)):
        migrated = False
        try:
            if os.path.isfile(target):
                with open(legacy, 'r', encoding='utf-8') as stream:
                    old_data = json.load(stream)
                with open(target, 'r', encoding='utf-8') as stream:
                    current_data = json.load(stream)
                if isinstance(old_data, dict) and isinstance(current_data, dict):
                    merged = dict(current_data)
                    merged.update(old_data)
                    temp = target + '.migration.tmp'
                    with open(temp, 'w', encoding='utf-8') as stream:
                        json.dump(merged, stream, ensure_ascii=False, indent=2)
                    os.replace(temp, target)
                migrated = True
            else:
                shutil.copy2(legacy, target)
                migrated = True
        except Exception:
            migrated = False

        if migrated:
            try:
                os.remove(legacy)
            except OSError:
                pass
            for directory in (
                os.path.dirname(legacy),
                os.path.dirname(os.path.dirname(legacy)),
                os.path.join(app_dir(), 'Data'),
            ):
                try:
                    os.rmdir(directory)
                except OSError:
                    pass

    return target

def load_app_settings():
    default_dir = default_download_dir()
    try:
        with open(settings_path(), 'r', encoding='utf-8') as stream:
            data = json.load(stream)
        if not isinstance(data, dict):
            return {}

        saved_dir = data.get('save_dir')
        if saved_dir:
            raw = str(saved_dir).strip()
            downloads = _downloads_root()
            token = '%DOWNLOADS%'
            position = raw.upper().find(token)
            if position >= 0:
                raw = raw[:position] + downloads + raw[position + len(token):]
            saved_dir = os.path.abspath(os.path.expandvars(os.path.expanduser(raw)))

            home = os.path.abspath(os.path.expanduser('~'))
            _drive, tail = os.path.splitdrive(os.path.normpath(saved_dir))
            parts = [part for part in tail.split(os.sep) if part]
            current_user = os.path.basename(home).lower()
            belongs_to_other_user = (
                len(parts) >= 2
                and parts[0].lower() == 'users'
                and parts[1].lower() != current_user
            )
            is_old_download_folder = (
                os.path.basename(saved_dir).casefold() == 'any download'
                and os.path.basename(os.path.dirname(saved_dir)).casefold() == 'downloads'
            )
            if belongs_to_other_user or is_old_download_folder:
                saved_dir = default_dir
            data['save_dir'] = saved_dir
        return data
    except Exception:
        return {}

def ffmpeg_path():
    candidates = (
        resource_path('ffmpeg.exe'),
        os.path.join(app_dir(), 'ffmpeg.exe'),
        shutil.which('ffmpeg'),
    )
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None

def node_runtime_path():
    found = shutil.which('node')
    if found:
        return found
    program_files = os.environ.get('ProgramFiles', 'C:\\Program Files')
    candidate = os.path.join(program_files, 'nodejs', 'node.exe')
    if os.path.exists(candidate):
        return candidate

def youtube_compat_options():
    opts = {'remote_components': ['ejs:github']}
    node = node_runtime_path()
    if node:
        opts['js_runtimes'] = {'node': {'path': node}}
    return opts

class PublicOnlyError(Exception):
    '''Raised when a YouTube URL cannot be verified as public.'''

def human_size(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return '—'
    if value <= 0:
        return '0 B'
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if value < 1024 or unit == 'TB':
            return f'{value:.0f} {unit}' if unit == 'B' else f'{value:.1f} {unit}'
        value /= 1024

_SINGLE_INSTANCE_MUTEX = None
_SINGLE_INSTANCE_EVENT = None
_SINGLE_INSTANCE_KERNEL = None
_SINGLE_INSTANCE_MUTEX_NAME = 'Local\\AnyDownload_SingleInstance'
_SINGLE_INSTANCE_EVENT_NAME = 'Local\\AnyDownload_ShowMain'
_SINGLE_INSTANCE_ERROR_ALREADY_EXISTS = 183

def acquire_single_instance():
    global _SINGLE_INSTANCE_KERNEL, _SINGLE_INSTANCE_MUTEX, _SINGLE_INSTANCE_EVENT
    if os.name != 'nt':
        return True
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.SetEvent.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
    kernel.ReleaseMutex.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.Sleep.argtypes = [wintypes.DWORD]
    kernel.Sleep.restype = None
    event_handle = kernel.CreateEventW(None, False, False, _SINGLE_INSTANCE_EVENT_NAME)
    if not event_handle:
        raise OSError(ctypes.get_last_error(), 'Could not create app notification event')
    ctypes.set_last_error(0)
    mutex_handle = kernel.CreateMutexW(None, True, _SINGLE_INSTANCE_MUTEX_NAME)
    error = ctypes.get_last_error()
    if not mutex_handle:
        kernel.CloseHandle(event_handle)
        raise OSError(error, 'Could not create app single-instance mutex')
    if error == _SINGLE_INSTANCE_ERROR_ALREADY_EXISTS:
        kernel.SetEvent(event_handle)
        activate_existing_instance_window(kernel)
        kernel.CloseHandle(mutex_handle)
        kernel.CloseHandle(event_handle)
        return False
    _SINGLE_INSTANCE_KERNEL = kernel
    _SINGLE_INSTANCE_MUTEX = mutex_handle
    _SINGLE_INSTANCE_EVENT = event_handle
    return True

def release_single_instance():
    global _SINGLE_INSTANCE_MUTEX, _SINGLE_INSTANCE_EVENT, _SINGLE_INSTANCE_KERNEL
    kernel = _SINGLE_INSTANCE_KERNEL
    if kernel is not None:
        if _SINGLE_INSTANCE_MUTEX:
            try:
                kernel.ReleaseMutex(_SINGLE_INSTANCE_MUTEX)
            except Exception:
                pass
            try:
                kernel.CloseHandle(_SINGLE_INSTANCE_MUTEX)
            except Exception:
                pass
        if _SINGLE_INSTANCE_EVENT:
            try:
                kernel.CloseHandle(_SINGLE_INSTANCE_EVENT)
            except Exception:
                pass
    _SINGLE_INSTANCE_MUTEX = None
    _SINGLE_INSTANCE_EVENT = None
    _SINGLE_INSTANCE_KERNEL = None

def activate_existing_instance_window(kernel):
    '''Restore and foreground the existing app when a user launches a second copy.'''

    if '--tray' in sys.argv:
        return
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
    user32.AllowSetForegroundWindow.restype = wintypes.BOOL
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.FlashWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
    user32.FlashWindow.restype = wintypes.BOOL
    user32.GetForegroundWindow.restype = wintypes.HWND
    enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [enum_proc_type, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    target_title = f'{APP_NAME} v{APP_VERSION}'
    found = []
    for _ in range(12):
        found.clear()
        @enum_proc_type
        def enum_window(hwnd, _lparam):
            title = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, title, 512)
            if title.value == target_title:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                found.append((hwnd, pid.value))
            return True

        user32.EnumWindows(enum_window, 0)
        if found:
            break
        kernel.Sleep(100)
    if not found:
        return
    hwnd, pid = found[0]
    try:
        user32.AllowSetForegroundWindow(pid)
    except Exception:
        pass
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    if user32.GetForegroundWindow() != hwnd:
        user32.FlashWindow(hwnd, True)

class RoundedPanel(tk.Canvas):
    def __init__(self, parent, bg, border=LINE, radius=18, padding=8):
        parent_bg = parent.cget('bg')
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0, relief='flat', takefocus=0)
        self.panel_bg = bg
        self.panel_border = border
        self.radius = radius
        self.padding = padding
        self.content = tk.Frame(self, bg=bg, bd=0, highlightthickness=0, relief='flat')
        self._window = self.create_window((padding, padding), window=self.content, anchor='nw', tags=('panel-content',))
        self._sync_pending = False
        self._last_window_width = None
        self._last_canvas_height = None
        self.bind('<Configure>', self._on_canvas_configure, add='+')
        self.content.bind('<Configure>', self._on_content_configure, add='+')
        self.after_idle(self._sync_panel)

    @staticmethod
    def _rounded_points(x1, y1, x2, y2, r):
        r = max(2, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
        return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]

    def _on_canvas_configure(self, _event=None):
        self._schedule_sync()

    def _on_content_configure(self, _event=None):
        self._schedule_sync()

    def _schedule_sync(self):
        if not self._sync_pending:
            self._sync_pending = True
            self.after_idle(self._sync_panel)

    def _sync_panel(self):
        self._sync_pending = False
        if not self.winfo_exists():
            return
        pad = self.padding
        width = max(40, self.winfo_width())
        content_height = max(1, self.content.winfo_reqheight())
        height = max(42, content_height + pad * 2)
        window_width = max(1, width - pad * 2)
        if self._last_window_width != window_width:
            self._last_window_width = window_width
            self.itemconfigure(self._window, width=window_width)
        self.coords(self._window, pad, pad)
        if self._last_canvas_height != height:
            self._last_canvas_height = height
            if abs(self.winfo_height() - height) > 2:
                self.configure(height=height)
        self.delete('panel-background')
        if width < 30 or height < 30:
            return
        points = self._rounded_points(1, 2, width - 2, height - 2, self.radius)
        self.create_polygon(points, smooth=True, splinesteps=20, fill='#050B14', outline='', tags=('panel-background',))
        points = self._rounded_points(1, 1, width - 2, height - 4, self.radius)
        self.create_polygon(points, smooth=True, splinesteps=20, fill=self.panel_bg, outline=self.panel_border, width=1, tags=('panel-background',))
        self.tag_lower('panel-background')


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, bg, fg, hover_bg, width=None, padx=8, pady=5):
        self._text = text
        self._command = command
        self._base_bg = bg
        self._hover_bg = hover_bg
        self._fg = fg
        self._disabled_fg = MUTED
        self._state = 'normal'
        self._hovered = False
        self._padx = padx
        self._pady = pady
        self._char_width = width
        self._font = tkfont.Font(root=parent, family='Segoe UI', size=8, weight='bold')
        self._requested_width = self._measure_width()
        self._requested_height = self._font.metrics('linespace') + pady * 2 + 12
        parent_bg = parent.cget('bg')
        super().__init__(parent, width=self._requested_width, height=self._requested_height, bg=parent_bg, bd=0, highlightthickness=0, relief='flat', cursor='hand2', takefocus=1)
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
        self.bind('<Button-1>', self._on_click)
        self.bind('<FocusIn>', (lambda _e: self._draw(True)))
        self.bind('<FocusOut>', (lambda _e: self._draw(False)))
        self._button_ready = True
        self._draw()

    def _measure_width(self):
        measured = self._font.measure(self._text)
        if self._char_width:
            measured = max(measured, self._font.measure('0' * int(self._char_width)))
        return measured + self._padx * 2 + 20

    def _on_enter(self, _event=None):
        if self._state == 'normal':
            self._hovered = True
            self._draw()

    def _on_leave(self, _event=None):
        self._hovered = False
        self._draw()

    def _on_click(self, _event=None):
        if self._state == 'normal':
            if callable(self._command):
                self._command()

    def _points(self, x1, y1, x2, y2, radius):
        r = max(2, min(radius, (x2 - x1) // 2, (y2 - y1) // 2))
        return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]

    def _draw(self, focused=False):
        if not self.winfo_exists():
            return
        self.delete('all')
        width = max(self._requested_width, self.winfo_width())
        height = max(self._requested_height, self.winfo_height())
        if width < 10 or height < 10:
            return
        disabled = self._state == 'disabled'
        bg = '#12243A' if disabled else self._hover_bg if self._hovered or focused else self._base_bg
        fg = self._disabled_fg if disabled else self._fg
        if not disabled:
            pass
        border = ACCENT if self._base_bg == ACCENT else LINE
        self.create_polygon(self._points(2, 4, width - 2, height - 1, 11), smooth=True, splinesteps=18, fill='#050B14', outline='')
        self.create_polygon(self._points(1, 1, width - 2, height - 4, 11), smooth=True, splinesteps=18, fill=bg, outline=border, width=1)
        if not disabled:
            if self._base_bg == ACCENT:
                self.create_line(13, 2, max(13, width - 13), 2, fill='#74E8FA', width=1, capstyle=tk.ROUND)
        self.create_text(width / 2, height / 2 - 1, text=self._text, fill=fg, font=self._font, anchor='center')

    def configure(self, cnf=None, **kwargs):
        if not getattr(self, '_button_ready', False):
            return super().configure(cnf, **kwargs)
        kwargs = dict(kwargs)
        redraw = False
        if 'text' in kwargs:
            self._text = kwargs.pop('text')
            self._requested_width = self._measure_width()
            super().configure(width=self._requested_width)
            redraw = True
        if 'bg' in kwargs:
            self._base_bg = kwargs.pop('bg')
            redraw = True
        if 'fg' in kwargs:
            self._fg = kwargs.pop('fg')
            redraw = True
        if 'activebackground' in kwargs:
            self._hover_bg = kwargs.pop('activebackground')
            redraw = True
        if 'disabledforeground' in kwargs:
            self._disabled_fg = kwargs.pop('disabledforeground')
            redraw = True
        if 'state' in kwargs:
            self._state = kwargs.pop('state')
            redraw = True
        if 'font' in kwargs:
            self._font = tkfont.Font(root=self, font=kwargs.pop('font'))
            redraw = True
        if 'width' in kwargs:
            self._char_width = kwargs.pop('width')
            self._requested_width = self._measure_width()
            super().configure(width=self._requested_width)
            redraw = True
        if 'padx' in kwargs:
            self._padx = kwargs.pop('padx')
            self._requested_width = self._measure_width()
            super().configure(width=self._requested_width)
            redraw = True
        if 'pady' in kwargs:
            self._pady = kwargs.pop('pady')
            self._requested_height = self._font.metrics('linespace') + self._pady * 2 + 12
            super().configure(height=self._requested_height)
            redraw = True
        result = super().configure(cnf, **kwargs)
        if redraw:
            self._draw()
        return result

    config = configure

class AnyDownloadApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f'{APP_NAME} v{APP_VERSION}')
        self.geometry('560x400')
        self.overrideredirect(True)
        self.resizable(False, False)
        self.configure(bg=BG)
        ico = resource_path('AnyDownload.ico')
        if os.path.exists(ico):
            try:
                self.iconbitmap(ico)
            except Exception:
                pass
        self.settings = load_app_settings()
        self.start_with_windows_var = tk.BooleanVar(value=bool(self.settings.get('start_with_windows', False)))
        self.minimize_to_tray_var = tk.BooleanVar(value=bool(self.settings.get('minimize_to_tray', True)))
        self.pin_var = tk.BooleanVar(value=bool(self.settings.get('pin_on_top', False)))
        browser_choice = str(self.settings.get('youtube_browser', 'chrome')).strip().lower()
        if browser_choice not in ('firefox', 'chrome', 'edge', 'opera'):
            browser_choice = 'chrome'
        self.youtube_browser_var = tk.StringVar(value=browser_choice.title())
        self.url = tk.StringVar()
        self.mode = tk.StringVar(value='video')
        self.video_quality = tk.StringVar(value=self.settings.get('video_quality', '720p'))
        self.audio_quality = tk.StringVar(value=self.settings.get('audio_quality', '320 kbps'))
        if self.video_quality.get() not in ('Original', '1080p', '720p', '480p'):
            self.video_quality.set('720p')
        if self.audio_quality.get() not in AUDIO_QUALITY_OPTIONS:
            self.audio_quality.set('320 kbps')
        self.quality = tk.StringVar(value=self.video_quality.get())
        saved_dir = (self.settings.get('save_dir') or '').strip()
        if not saved_dir:
            saved_dir = default_download_dir()
        try:
            os.makedirs(saved_dir, exist_ok=True)
        except Exception:
            saved_dir = default_download_dir()
        self.save_dir = tk.StringVar(value=saved_dir)
        self.status = tk.StringVar(value='')
        self.size_text = tk.StringVar(value='Est. size —')
        self.progress = tk.DoubleVar(value=0)
        self.progress_percent_text = tk.StringVar(value='0%')
        self.status_badge_text = tk.StringVar(value='READY')
        self.pause_event = threading.Event()
        self.pause_event.set()
        self.stop_event = threading.Event()
        self.download_state = 'idle'
        self.download_thread = None
        self.active_partial_path = ''
        self.metadata = None
        self.meta_job = None
        self.tray_icon = None
        self.settings_popup = None
        self._exit_pending = False
        self._rounding_job = None
        self._instance_listener_stop = threading.Event()
        self._instance_listener_thread = None
        self.build_ui()
        self.attributes('-topmost', bool(self.pin_var.get()))
        self.protocol('WM_DELETE_WINDOW', self.minimize_to_tray)
        self.url.trace_add('write', self.schedule_metadata)
        self.after(140, self.apply_window_rounding)
        self.after(180, self.apply_taskbar_presence)
        self.after(450, self.apply_startup_setting)
        if '--tray' in sys.argv:
            if self.minimize_to_tray_var.get():
                self.after(650, self.minimize_to_tray)

    def build_ui(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Dark.Horizontal.TProgressbar', troughcolor=FIELD, background=ACCENT, borderwidth=0, lightcolor=ACCENT, darkcolor=ACCENT, thickness=8)
        style.configure('Browser.TCombobox', fieldbackground=FIELD, background=FIELD, foreground=TEXT, arrowcolor=ACCENT, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, padding=4)
        style.map('Browser.TCombobox', fieldbackground=[('readonly', FIELD), ('focus', FIELD)], foreground=[('readonly', TEXT)], selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', TEXT)])
        self.build_titlebar()
        shell = tk.Frame(self, bg=BG)
        shell.pack(fill='both', expand=True, padx=12, pady=(0, 10))
        card = RoundedPanel(shell, bg=CARD, border='#1D4161', radius=24, padding=10)
        card.pack(fill='both', expand=True)
        card_body = card.content
        tk.Label(card_body, text='SOURCE LINK', font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=CARD).pack(anchor='w', padx=15, pady=(12, 5))
        link_row = tk.Frame(card_body, bg=CARD)
        link_row.pack(fill='x', padx=15)
        link_field = RoundedPanel(link_row, bg=FIELD, border='#234B68', radius=11, padding=2)
        link_field.pack(side='left', fill='x', expand=True)
        self.link_entry = tk.Entry(link_field.content, textvariable=self.url, font=('Segoe UI', 9), bg=FIELD, fg=TEXT, insertbackground=ACCENT, relief='flat', bd=0, highlightthickness=0)
        self.link_entry.pack(fill='x', expand=True, ipady=7, padx=6)
        self.link_entry.bind('<Return>', (lambda _e: self.start_metadata_fetch()))
        self.paste_btn = self.make_button(link_row, 'Paste', self.paste_clipboard, bg=ACCENT, fg='#041522', hover_bg='#6AE5F7', width=7, padx=8, pady=5)
        self.paste_btn.pack(side='left', padx=(7, 0))
        options = tk.Frame(card_body, bg=CARD)
        options.pack(fill='x', padx=15, pady=(10, 0))
        left = tk.Frame(options, bg=CARD)
        left.pack(side='left', anchor='nw')
        right = tk.Frame(options, bg=CARD)
        right.pack(side='right', fill='x', expand=True, padx=(12, 0))
        tk.Label(left, text='FORMAT', font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=CARD).pack(anchor='w')
        mode_row = tk.Frame(left, bg=CARD)
        mode_row.pack(anchor='w', pady=(4, 0))
        self.mode_video = self.make_button(mode_row, 'VIDEO', (lambda: self.set_mode('video')), bg=ACCENT, fg='#041522', hover_bg='#6AE5F7', width=7, padx=8, pady=5)
        self.mode_video.pack(side='left', padx=(0, 5))
        self.mode_audio = self.make_button(mode_row, 'AUDIO', (lambda: self.set_mode('audio')), bg=FIELD, fg=MUTED, hover_bg='#1D4964', width=7, padx=8, pady=5)
        self.mode_audio.pack(side='left')
        self.quality_label = tk.Label(right, text='VIDEO QUALITY', font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=CARD)
        self.quality_label.pack(anchor='w')
        self.quality_options_frame = tk.Frame(right, bg=CARD)
        self.quality_options_frame.pack(fill='x', pady=(4, 0))
        self.quality_buttons = []
        progress_panel = RoundedPanel(card_body, bg=PANEL, border='#1B3C59', radius=16, padding=7)
        progress_panel.pack(fill='x', padx=13, pady=(11, 0))
        progress_body = progress_panel.content
        progress_head = tk.Frame(progress_body, bg=PANEL)
        progress_head.pack(fill='x', padx=10, pady=(8, 4))
        tk.Label(progress_head, text='DOWNLOAD PROGRESS', font=('Segoe UI', 9, 'bold'), fg=TEXT, bg=PANEL).pack(side='left')
        tk.Label(progress_head, textvariable=self.progress_percent_text, font=('Segoe UI', 10, 'bold'), fg=ACCENT, bg=PANEL).pack(side='right')
        self.progress_bar = ttk.Progressbar(progress_body, variable=self.progress, maximum=100, style='Dark.Horizontal.TProgressbar')
        self.progress_bar.pack(fill='x', padx=10, pady=(0, 6))
        progress_foot = tk.Frame(progress_body, bg=PANEL)
        progress_foot.pack(fill='x', padx=10, pady=(0, 8))
        self.status_icon_label = tk.Label(progress_foot, text='', width=2, font=('Segoe UI Symbol', 9, 'bold'), fg=MUTED, bg=PANEL)
        self.status_icon_label.pack(side='left')
        tk.Label(progress_foot, textvariable=self.status, font=('Segoe UI', 9), fg=TEXT, bg=PANEL, anchor='w').pack(side='left', fill='x', expand=True)
        tk.Label(progress_foot, textvariable=self.size_text, font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=PANEL, anchor='e').pack(side='right')
        actions = tk.Frame(card_body, bg=CARD)
        actions.pack(fill='x', padx=15, pady=(9, 7))
        self.download_btn = self.make_button(actions, 'Download', self.start_download, bg=ACCENT, fg='#041522', hover_bg='#6AE5F7', width=11, padx=7, pady=5)
        self.download_btn.pack(side='left')
        self.pause_btn = self.make_button(actions, 'Pause', self.pause_download, bg=FIELD, fg=TEXT, hover_bg='#1D4964', width=8, padx=6, pady=5)
        self.pause_btn.pack(side='left', padx=(6, 0))
        self.stop_btn = self.make_button(actions, 'Stop', self.stop_download, bg='#40283A', fg='#FFE5ED', hover_bg='#653449', width=7, padx=6, pady=5)
        self.stop_btn.pack(side='left', padx=(6, 0))
        self.folder_btn = self.make_button(actions, 'Folder', self.open_folder, bg=FIELD, fg=TEXT, hover_bg='#1D4964', width=8, padx=6, pady=5)
        self.folder_btn.pack(side='right')
        self.set_download_controls(active=False)
        self.refresh_mode(initial=True)

    def make_button(self, parent, text, command, bg, fg, hover_bg, width=None, padx=8, pady=5):
        return RoundedButton(parent, text, command, bg, fg, hover_bg, width=width, padx=padx, pady=pady)

    def set_status_badge(self, state):
        palette = {'READY': ('#203B43', ACCENT), 'PREPARING': ('#243B50', '#A8DCE8'), 'DOWNLOADING': ('#203B43', ACCENT), 'PAUSED': ('#40371F', AMBER), 'STOPPING': ('#402B36', RED), 'CANCELLED': ('#40371F', AMBER), 'COMPLETE': ('#173B31', GREEN), 'ERROR': ('#402B36', RED)}
        bg, fg = palette.get(state, ('#243B50', TEXT))
        self.status_badge_text.set(state)
        if hasattr(self, 'header_badge'):
            self.header_badge.config(text=state, bg=bg, fg=fg)

    def make_title_icon_button(self, parent, kind, command, surface_bg=BG):
        base_bg = surface_bg or BG
        button = tk.Canvas(parent, width=32, height=30, bg=base_bg, bd=0, highlightthickness=0, cursor='hand2')
        def draw(hover=False):
            active = kind == 'pin' and bool(self.pin_var.get())
            bg = base_bg
            fg = TEXT
            if active:
                bg = '#183B49'
                fg = ACCENT
            elif hover:
                bg = '#26364D'
            if kind == 'close' and hover:
                bg = '#653449'
                fg = '#FFE5ED'
            button.configure(bg=bg)
            button.delete('all')
            if kind == 'pin':
                button.create_polygon(11, 4, 21, 4, 23, 10, 18, 15, 14, 15, 9, 10, fill=fg, outline=fg)
                button.create_line(16, 15, 16, 20, fill=fg, width=2, capstyle=tk.ROUND)
                button.create_line(11, 19, 21, 19, fill=fg, width=2, capstyle=tk.ROUND)
                button.create_line(16, 20, 16, 27, fill=fg, width=2, capstyle=tk.ROUND)
                button.create_line(16, 27, 13, 24, fill=fg, width=2, capstyle=tk.ROUND)
                return
            if kind == 'settings':
                ticks = ((16, 3, 16, 7), (16, 23, 16, 27), (3, 15, 7, 15), (25, 15, 29, 15), (6, 6, 9, 9), (23, 21, 26, 24), (6, 24, 9, 21), (23, 9, 26, 6))
                for x1, y1, x2, y2 in ticks:
                    button.create_line(x1, y1, x2, y2, fill=fg, width=2, capstyle=tk.ROUND)
                button.create_oval(8, 7, 24, 23, outline=fg, width=2)
                button.create_oval(13, 12, 19, 18, outline=fg, width=2)
                return
            if kind == 'min':
                button.create_line(10, 15, 22, 15, fill=fg, width=2, capstyle=tk.ROUND)
                return
            if kind == 'close':
                button.create_line(11, 10, 21, 20, fill=fg, width=2, capstyle=tk.ROUND)
                button.create_line(21, 10, 11, 20, fill=fg, width=2, capstyle=tk.ROUND)

        button._draw = draw
        button.bind('<Enter>', (lambda _e: draw(True)))
        button.bind('<Leave>', (lambda _e: draw(False)))
        button.bind('<Button-1>', (lambda _e: command()))
        draw(False)
        return button

    def build_titlebar(self):
        bar = tk.Frame(self, bg=BG, height=58, bd=0, highlightthickness=0)
        bar.pack(fill='x', side='top')
        bar.pack_propagate(False)
        try:
            self._title_logo_source = tk.PhotoImage(file=resource_path('AnyDownload.png'))
            self._title_logo = self._title_logo_source.subsample(6, 6)
            tk.Label(bar, image=self._title_logo, bg=BG, bd=0).place(x=12, y=7, width=44, height=44)
        except Exception:
            self._title_logo_source = None
            self._title_logo = None
        tk.Label(bar, text=APP_NAME, font=('Segoe UI Semibold', 14, 'bold'), fg=TEXT, bg=BG).place(x=66, y=17)
        self.settings_btn = self.make_title_icon_button(bar, 'settings', self.toggle_settings_popup, surface_bg=BG)
        self.settings_btn.place(relx=1.0, x=-188, y=14, width=32, height=30, anchor='ne')
        self.pin_btn = self.make_title_icon_button(bar, 'pin', self.toggle_pin, surface_bg=BG)
        self.pin_btn.place(relx=1.0, x=-142, y=14, width=32, height=30, anchor='ne')
        self.min_btn = self.make_title_icon_button(bar, 'min', self.minimize_window, surface_bg=BG)
        self.min_btn.place(relx=1.0, x=-96, y=14, width=32, height=30, anchor='ne')
        self.close_btn = self.make_title_icon_button(bar, 'close', self.minimize_to_tray, surface_bg=BG)
        self.close_btn.place(relx=1.0, x=-50, y=14, width=32, height=30, anchor='ne')
        self.bind_all('<ButtonPress-1>', self.start_move, add='+')
        self.bind_all('<B1-Motion>', self.do_move, add='+')
        self.bind('<Map>', self.restore_borderless)

    def start_move(self, event):
        if event.widget.winfo_class() in {'Entry', 'Button', 'Canvas', 'TEntry', 'TButton', 'TCombobox', 'Checkbutton', 'Radiobutton', 'TCheckbutton'}:
            self._drag_origin = None
            return
        self._drag_origin = event.x_root, event.y_root, self.winfo_x(), self.winfo_y()

    def do_move(self, event):
        if not getattr(self, '_drag_origin', None):
            return
        x0, y0, wx, wy = self._drag_origin
        self.geometry(f'+{wx + event.x_root - x0}+{wy + event.y_root - y0}')
        self.after_idle(self.apply_window_rounding)

    def minimize_window(self):
        if self.minimize_to_tray_var.get():
            self.minimize_to_tray()
            return
        self.overrideredirect(False)
        self.iconify()

    def restore_borderless(self, _event=None):
        if self.state() == 'normal':
            self.after(30, self._restore_window_style)

    def _restore_window_style(self):
        if not self.winfo_exists():
            return
        self.overrideredirect(True)
        self.attributes('-topmost', bool(self.pin_var.get()))
        self.apply_taskbar_presence()
        self.lift()
        self.apply_window_rounding()

    def apply_taskbar_presence(self):
        '''Make the visible borderless main window appear in the Windows taskbar.'''

        if sys.platform != 'win32' or not self.winfo_exists():
            return
        try:
            if self.state() == 'withdrawn':
                return
            self.update_idletasks()
            user32 = ctypes.windll.user32
            hwnd = user32.GetAncestor(self.winfo_id(), 2) or self.winfo_id()
            get_long = getattr(user32, 'GetWindowLongPtrW', None)
            set_long = getattr(user32, 'SetWindowLongPtrW', None)
            if get_long is None:
                get_long = user32.GetWindowLongW
                set_long = user32.SetWindowLongW
            get_long.argtypes = [ctypes.c_void_p, ctypes.c_int]
            get_long.restype = ctypes.c_ssize_t
            set_long.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            set_long.restype = ctypes.c_ssize_t
            GWL_EXSTYLE = -20
            WS_EX_TOOLWINDOW = 128
            WS_EX_APPWINDOW = 262144
            style = get_long(hwnd, GWL_EXSTYLE)
            new_style = (style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            if new_style != style:
                set_long(hwnd, GWL_EXSTYLE, new_style)
            SWP_NOSIZE = 1
            SWP_NOMOVE = 2
            SWP_NOZORDER = 4
            SWP_NOACTIVATE = 16
            SWP_FRAMECHANGED = 32
            user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)
            return
        except Exception:
            return

    def apply_window_rounding(self):
        if sys.platform != 'win32' or not self.winfo_exists():
            return
        try:
            self.update_idletasks()
            user32 = ctypes.windll.user32
            client_hwnd = self.winfo_id()
            hwnd = user32.GetAncestor(client_hwnd, 2) or client_hwnd
            class RECT(ctypes.Structure):
                _fields_ = [('left', ctypes.c_long), ('top', ctypes.c_long), ('right', ctypes.c_long), ('bottom', ctypes.c_long)]

            rect = RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                width = rect.right - rect.left
                height = rect.bottom - rect.top
            else:
                width, height = self.winfo_width(), self.winfo_height()
            if width < 50 or height < 50:
                return
            region = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, 28, 28)
            result = user32.SetWindowRgn(hwnd, region, True)
            if not result:
                ctypes.windll.gdi32.DeleteObject(region)
        except Exception:
            return
        try:
            try:
                preference = ctypes.c_int(2)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
                border_color = ctypes.c_uint(4294967294)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_color), ctypes.sizeof(border_color))
                return
            except Exception:
                return
        except Exception:
            return

    def toggle_pin(self):
        enabled = not self.pin_var.get()
        self.pin_var.set(enabled)
        self.attributes('-topmost', enabled)
        self.save_settings()
        if hasattr(self, 'pin_btn'):
            self.pin_btn._draw(False)

    def minimize_to_tray(self):
        self.ensure_tray_icon()
        if self.tray_icon is None:
            self.status.set('System tray is unavailable')
            self.overrideredirect(False)
            self.iconify()
            return
        self.withdraw()

    def stop_tray_icon(self):
        icon = self.tray_icon
        self.tray_icon = None
        if icon is not None:
            try:
                icon.stop()
                return
            except Exception:
                pass

    def restore_from_tray(self):
        if not self.winfo_exists():
            return
        self.deiconify()
        self.stop_tray_icon()
        self.after(40, self._restore_window_style)
        self.after(100, self.activate_window)
        self.focus_force()

    def activate_window(self):
        if not self.winfo_exists():
            return
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.GetAncestor(self.winfo_id(), 2) or self.winfo_id()
            user32.ShowWindow(hwnd, 9)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            return
        except Exception:
            return

    def ensure_tray_icon(self):
        if self.tray_icon is not None:
            return
        try:
            tray_image = Image.open(resource_path('AnyDownload.png')).convert('RGBA')
            tray_image.thumbnail((64, 64), Image.Resampling.LANCZOS)
            def open_from_tray(_icon, _item):
                try:
                    self.after(0, self.restore_from_tray)
                    return
                except Exception:
                    return

            def exit_from_tray(_icon, _item):
                try:
                    self.after(0, self.exit_app)
                    return
                except Exception:
                    return

            menu = pystray.Menu(pystray.MenuItem('Open', open_from_tray, default=True), pystray.MenuItem('Exit', exit_from_tray))
            self.tray_icon = pystray.Icon('AnyDownload', tray_image, APP_NAME, menu=menu)
            self.tray_icon.run_detached()
            return
        except Exception:
            self.tray_icon = None

    def start_single_instance_listener(self):
        if _SINGLE_INSTANCE_EVENT is None or self._instance_listener_thread:
            return
        self._instance_listener_stop.clear()
        def watch_for_restore():
            kernel = _SINGLE_INSTANCE_KERNEL
            event_handle = _SINGLE_INSTANCE_EVENT
            while not self._instance_listener_stop.is_set():
                result = kernel.WaitForSingleObject(event_handle, 250)
                if self._instance_listener_stop.is_set():
                    return
                if result == 0:
                    try:
                        self.after(0, self.restore_from_tray)
                    except Exception:
                        return
                elif result == 4294967295:
                    return

        self._instance_listener_thread = threading.Thread(target=watch_for_restore, daemon=True, name='AnyDownloadSingleInstance')
        self._instance_listener_thread.start()

    def stop_single_instance_listener(self):
        self._instance_listener_stop.set()
        if _SINGLE_INSTANCE_KERNEL is not None and _SINGLE_INSTANCE_EVENT:
            try:
                _SINGLE_INSTANCE_KERNEL.SetEvent(_SINGLE_INSTANCE_EVENT)
            except Exception:
                pass
        thread = self._instance_listener_thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=0.6)
        self._instance_listener_thread = None

    def exit_app(self):
        if self.download_state in ('downloading', 'paused', 'stopping'):
            self.restore_from_tray()
            if not messagebox.askyesno(APP_NAME, 'A download is still active. Cancel it and exit?'):
                return
            self.stop_download()
            self._exit_pending = True
            self.after(150, self._exit_when_idle)
            return
        self._final_exit()

    def _exit_when_idle(self):
        if not self.winfo_exists():
            return
        if self.download_state != 'idle':
            self.after(150, self._exit_when_idle)
            return
        self._final_exit()

    def _final_exit(self):
        self.stop_single_instance_listener()
        self.stop_tray_icon()
        self.destroy()
        release_single_instance()

    def set_mode(self, value):
        self.mode.set(value)
        self.refresh_mode()

    def refresh_mode(self, initial=False):
        video_active = self.mode.get() == 'video'
        if video_active:
            self.quality_label.config(text='VIDEO QUALITY')
            self.quality.set(self.video_quality.get())
            options = ('Original', '1080p', '720p', '480p')
        else:
            self.quality_label.config(text='AUDIO QUALITY')
            self.quality.set(self.audio_quality.get())
            options = AUDIO_QUALITY_OPTIONS
        self.mode_video._base_bg = ACCENT if video_active else FIELD
        self.mode_video._hover_bg = '#6AE5F7' if video_active else '#1D4964'
        self.mode_video.config(bg=self.mode_video._base_bg, fg='#041522' if video_active else MUTED)
        self.mode_audio._base_bg = ACCENT if not video_active else FIELD
        self.mode_audio._hover_bg = '#6AE5F7' if not video_active else '#1D4964'
        self.mode_audio.config(bg=self.mode_audio._base_bg, fg='#041522' if not video_active else MUTED)
        for child in self.quality_options_frame.winfo_children():
            child.destroy()
        self.quality_buttons = []
        for value in options:
            selected = value == self.quality.get()
            width = 8 if value in AUDIO_QUALITY_OPTIONS else 5
            button = self.make_button(self.quality_options_frame, value, (lambda q=value: self.select_quality(q)), bg=ACCENT if selected else FIELD, fg='#041522' if selected else TEXT, hover_bg='#6AE5F7' if selected else '#1D4964', width=width, padx=3, pady=5)
            button.pack(side='left', padx=(0, 4))
            self.quality_buttons.append((value, button))
        self.update_estimate()

    def select_quality(self, value):
        self.quality.set(value)
        if self.mode.get() == 'video':
            self.video_quality.set(value)
        else:
            self.audio_quality.set(value)
        self.save_settings()
        self.refresh_mode()

    def paste_clipboard(self):
        try:
            self.url.set(self.clipboard_get().strip())
            return
        except tk.TclError:
            return

    def schedule_metadata(self, *_args):
        if self.meta_job:
            try:
                self.after_cancel(self.meta_job)
            except Exception:
                pass
        self.metadata = None
        self.size_text.set('Est. size —')
        url = self.url.get().strip()
        if url.startswith('http'):
            self.meta_job = self.after(700, self.start_metadata_fetch)

    def start_metadata_fetch(self):
        url = self.url.get().strip()
        if not url.startswith('http'):
            return
        self.meta_job = None
        self.size_text.set('Checking size…')
        threading.Thread(target=self.metadata_worker, args=(url,), daemon=True).start()

    def choose_folder(self):
        current = self.save_dir.get().strip()
        if not os.path.isdir(current):
            current = default_download_dir()
        path = filedialog.askdirectory(parent=self, title='Choose download folder', initialdir=current, mustexist=True)
        if path:
            self.save_dir.set(path)
            self.commit_save_location()

    def commit_save_location(self):
        path = os.path.expandvars(os.path.expanduser(self.save_dir.get().strip()))
        if not path:
            path = default_download_dir()
        try:
            os.makedirs(path, exist_ok=True)
            self.save_dir.set(path)
            self.save_settings()
            return
        except Exception:
            self.save_dir.set(default_download_dir())
            self.save_settings()

    def open_folder(self):
        os.makedirs(self.save_dir.get(), exist_ok=True)
        os.startfile(self.save_dir.get())

    def save_settings(self):
        raw_dir = self.save_dir.get().strip()
        resolved_dir = os.path.abspath(os.path.expandvars(os.path.expanduser(raw_dir))) if raw_dir else default_download_dir()
        home = os.path.abspath(os.path.expanduser('~'))
        downloads = os.path.abspath(_downloads_root())

        def relative_inside(path, base):
            try:
                relative = os.path.relpath(path, base)
                if relative == os.curdir:
                    return ''
                if relative != os.pardir and not relative.startswith(os.pardir + os.sep):
                    return relative
            except Exception:
                pass
            return None

        download_relative = relative_inside(resolved_dir, downloads)
        if download_relative is not None:
            stored_dir = '%DOWNLOADS%' + (os.sep + download_relative if download_relative else '')
        else:
            home_relative = relative_inside(resolved_dir, home)
            if home_relative is not None:
                stored_dir = '%USERPROFILE%' + (os.sep + home_relative if home_relative else '')
            else:
                stored_dir = resolved_dir

        data = {
            'start_with_windows': bool(self.start_with_windows_var.get()),
            'minimize_to_tray': bool(self.minimize_to_tray_var.get()),
            'pin_on_top': bool(self.pin_var.get()),
            'video_quality': self.video_quality.get(),
            'audio_quality': self.audio_quality.get(),
            'save_dir': stored_dir,
            'youtube_browser': self.youtube_browser_var.get().strip().lower(),
        }
        path = settings_path()
        temp = path + '.tmp'
        try:
            with open(temp, 'w', encoding='utf-8') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            os.replace(temp, path)
        except Exception:
            try:
                if os.path.exists(temp):
                    os.remove(temp)
            except OSError:
                pass

    def apply_startup_setting(self):
        run_key = r'Software\Microsoft\Windows\CurrentVersion\Run'
        key = None
        try:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_key)
            try:
                winreg.DeleteValue(key, 'Any Download')
            except FileNotFoundError:
                pass

            if self.start_with_windows_var.get():
                if getattr(sys, 'frozen', False):
                    launcher = sys.executable
                    command = f'"{launcher}"'
                else:
                    launcher = sys.executable
                    if os.path.basename(launcher).lower() == 'python.exe':
                        pythonw = os.path.join(os.path.dirname(launcher), 'pythonw.exe')
                        if os.path.isfile(pythonw):
                            launcher = pythonw
                    command = f'"{launcher}" "{os.path.abspath(__file__)}"'
                if self.minimize_to_tray_var.get():
                    command += ' --tray'
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        except Exception:
            pass
        finally:
            if key is not None:
                try:
                    winreg.CloseKey(key)
                except Exception:
                    pass

    def on_settings_changed(self):
        self.save_settings()
        try:
            self.apply_startup_setting()
            return
        except Exception as exc:
            messagebox.showerror(APP_NAME, f'Could not update Windows startup:\n{exc}')

    def toggle_settings_popup(self):
        popup = self.settings_popup
        if popup is not None:
            try:
                if popup.winfo_exists():
                    self.close_settings_popup()
                    return
            except Exception:
                pass
        self.open_settings_popup()

    def close_settings_popup(self):
        popup = self.settings_popup
        self.settings_popup = None
        if popup is not None:
            try:
                if popup.winfo_exists():
                    popup.destroy()
                    return
            except Exception:
                pass

    def open_settings_popup(self):
        popup = RoundedPanel(self, PANEL, '#1B3C59', 17, 9)
        self.settings_popup = popup
        popup.place(relx=1.0, x=-372, y=52, width=360)
        body = popup.content
        header = tk.Frame(body, bg=PANEL)
        header.pack(fill='x', padx=7, pady=(5, 5))
        tk.Label(header, text='SETTINGS', font=('Segoe UI', 9, 'bold'), fg=ACCENT, bg=PANEL).pack(side='left')
        close_btn = self.make_title_icon_button(header, 'close', self.close_settings_popup, surface_bg=PANEL)
        close_btn.pack(side='right')
        toggles = tk.Frame(body, bg=PANEL)
        toggles.pack(fill='x', padx=7, pady=(0, 5))
        self.startup_check = tk.Checkbutton(toggles, text='Start with Windows', variable=self.start_with_windows_var, command=self.on_settings_changed, bg=PANEL, fg=TEXT, selectcolor=FIELD, activebackground=PANEL, activeforeground=TEXT, font=('Segoe UI', 8), relief='flat', bd=0, highlightthickness=0, cursor='hand2')
        self.startup_check.pack(anchor='w', pady=(0, 3))
        self.tray_check = tk.Checkbutton(toggles, text='Minimize to tray', variable=self.minimize_to_tray_var, command=self.on_settings_changed, bg=PANEL, fg=TEXT, selectcolor=FIELD, activebackground=PANEL, activeforeground=TEXT, font=('Segoe UI', 8), relief='flat', bd=0, highlightthickness=0, cursor='hand2')
        self.tray_check.pack(anchor='w')
        browser_wrap = tk.Frame(body, bg=PANEL)
        browser_wrap.pack(fill='x', padx=7, pady=(5, 6))
        tk.Label(browser_wrap, text='PUBLIC YOUTUBE VERIFICATION', font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=PANEL).pack(anchor='w', pady=(0, 4))
        browser_panel = RoundedPanel(browser_wrap, FIELD, '#234B68', 9, 2)
        browser_panel.pack(fill='x')
        self.browser_combo = ttk.Combobox(browser_panel.content, textvariable=self.youtube_browser_var, values=('Firefox', 'Chrome', 'Edge', 'Opera'), state='readonly', style='Browser.TCombobox', font=('Segoe UI', 9))
        self.browser_combo.pack(fill='x', expand=True, padx=3, pady=1)
        self.browser_combo.bind('<<ComboboxSelected>>', (lambda _e: self.on_settings_changed()))
        tk.Label(browser_wrap, text='Used only when YouTube blocks anonymous access.', font=('Segoe UI', 7), fg=MUTED, bg=PANEL).pack(anchor='w', pady=(3, 0))
        tk.Label(body, text='SAVE LOCATION', font=('Segoe UI', 8, 'bold'), fg=MUTED, bg=PANEL).pack(anchor='w', padx=7, pady=(2, 2))
        path_row = tk.Frame(body, bg=PANEL)
        path_row.pack(fill='x', padx=7, pady=(0, 4))
        path_panel = RoundedPanel(path_row, FIELD, '#234B68', 9, 1)
        path_panel.pack(side='left', fill='x', expand=True)
        self.settings_path_entry = tk.Entry(path_panel.content, textvariable=self.save_dir, font=('Segoe UI', 8), bg=FIELD, fg=TEXT, insertbackground=TEXT, relief='flat', bd=0, highlightthickness=0)
        self.settings_path_entry.pack(fill='x', expand=True, ipady=3, padx=4)
        self.settings_path_entry.bind('<Return>', (lambda _e: self.commit_save_location()))
        self.settings_path_entry.bind('<FocusOut>', (lambda _e: self.commit_save_location()))
        self.settings_browse_btn = self.make_button(path_row, 'Browse', self.choose_folder, bg=FIELD, fg=TEXT, hover_bg='#1D4964', width=6, padx=0, pady=3)
        self.settings_browse_btn.pack(side='right', padx=(6, 0))
        footer = tk.Frame(body, bg=PANEL)
        footer.pack(fill='x', padx=8, pady=(1, 5))
        brand_row = tk.Frame(footer, bg=PANEL)
        brand_row.pack(fill='x', pady=(0, 2))
        try:
            self._settings_logo_source = tk.PhotoImage(file=resource_path('AnyDownload.png'))
            self._settings_logo = self._settings_logo_source.subsample(8, 8)
            tk.Label(brand_row, image=self._settings_logo, bg=PANEL, bd=0).pack(side='left')
        except Exception:
            self._settings_logo_source = None
            self._settings_logo = None
        tk.Label(brand_row, text=f'{APP_NAME}  v{APP_VERSION}', font=('Segoe UI Semibold', 9, 'bold'), fg=TEXT, bg=PANEL).pack(side='left', padx=(8, 0))
        github_link = tk.Label(footer, text='GitHub', font=('Segoe UI', 8, 'bold'), fg='#FFFFFF', bg=PANEL, cursor='hand2')
        github_link.pack(anchor='w')
        github_link.bind('<Button-1>', (lambda _e: webbrowser.open('https://github.com/AmirhoseiNx4/AnyDownload')))
        github_link.bind('<Enter>', (lambda _e: github_link.config(fg=ACCENT)))
        github_link.bind('<Leave>', (lambda _e: github_link.config(fg='#FFFFFF')))
        popup.lift()
        popup.after_idle(popup._schedule_sync)
        self.bind('<Escape>', (lambda _e: self.close_settings_popup()))

    def set_status_icon(self, state):
        if state == 'ok':
            self.status_icon_label.config(text='✓', fg=GREEN)
            return
        if state == 'error':
            self.status_icon_label.config(text='×', fg=RED)
            return
        if state == 'cancelled':
            self.status_icon_label.config(text='■', fg=AMBER)
            return
        self.status_icon_label.config(text='', fg=MUTED)

    def format_selector(self):
        if self.mode.get() == 'audio':
            return 'bestaudio/best'
        q = self.quality.get()
        if q == '1080p':
            return 'bestvideo*[height<=1080]+bestaudio/best[height<=1080]'
        if q == '720p':
            return 'bestvideo*[height<=720]+bestaudio/best[height<=720]'
        if q == '480p':
            return 'bestvideo*[height<=480]+bestaudio/best[height<=480]'
        return 'bestvideo*+bestaudio/best'

    def is_login_related_error(self, error):
        text = str(error).lower()
        keys = ('login required', 'sign in', 'sign-in', 'private', 'authentication', 'cookies', 'logged in', 'log in', 'login to', 'followers only', 'members-only', 'members only', 'requires authentication', "confirm you're not a bot", 'confirm you are not a bot', 'age-restricted')
        return any((key in text for key in keys))

    def is_youtube_url(self, url):
        try:
            host = (urlparse(url).hostname or '').lower()
        except Exception:
            return False
        return host == 'youtube.com' or host.endswith('.youtube.com') or host == 'youtu.be' or host.endswith('.youtu.be')

    def format_download_error(self, error):
        if isinstance(error, PublicOnlyError):
            return str(error)
        text = str(error).strip()
        lower = text.lower()
        if 'cookie' in lower and any(marker in lower for marker in ('could not copy', 'could not find', 'failed to load', 'database')):
            return 'Could not read cookies from the selected browser. Close that browser and check its profile, or choose another supported browser in Settings.'
        if self.is_login_related_error(text):
            return 'The platform requested sign-in or verification. Only public content is supported. For YouTube, select a supported browser in Settings; the app checks that the video is public before using that browser session.'
        if 'unsupported url' in lower:
            return 'This link type is not supported by the downloader.'
        return text[:900] or 'Download failed. Check the public link and try again.'

    def metadata_options(self, browser=None):
        opts = {'quiet': True, 'no_warnings': True, 'noplaylist': True, 'skip_download': True}
        opts.update(youtube_compat_options())
        if browser:
            opts['cookiesfrombrowser'] = (browser,)
        return opts

    def metadata_worker(self, url):
        info = None
        try:
            try:
                with yt_dlp.YoutubeDL(self.metadata_options()) as ydl:
                    info = ydl.extract_info(url, download=False)
            except Exception as exc:
                if not (self.is_youtube_url(url) and self.is_login_related_error(exc)):
                    raise
                info = self.fetch_public_youtube_info(url)
        except Exception:
            info = None
        if self.url.get().strip() != url:
            return
        self.metadata = info if isinstance(info, dict) else None
        self.after(0, self.update_estimate)

    def format_bytes(self, fmt, duration):
        if not isinstance(fmt, dict):
            return 0
        size = fmt.get('filesize') or fmt.get('filesize_approx') or 0
        if size:
            return float(size)
        rate = fmt.get('tbr') or fmt.get('abr') or fmt.get('vbr') or 0
        if rate and duration:
            return float(rate) * 1000 / 8 * float(duration)
        return 0

    def best_audio_format(self, formats):
        audio = [f for f in formats
             if f.get('acodec') not in (None, 'none')
             if f.get('vcodec') in (None, 'none')]
        if not audio:
            audio = [f for f in formats if f.get('acodec') not in (None, 'none')]
        return max(audio, key=(lambda f: (f.get('abr') or 0, f.get('tbr') or 0, f.get('filesize') or f.get('filesize_approx') or 0)), default=None)

    def video_estimate_bytes(self, formats, duration):
        limit = None
        if self.quality.get().endswith('p'):
            try:
                limit = int(self.quality.get()[:-1])
            except Exception:
                limit = None

        videos = [item for item in formats if item.get('vcodec') not in (None, 'none')]
        if limit:
            limited = [item for item in videos if item.get('height') and item.get('height') <= limit]
            if limited:
                videos = limited

        best_video = max(
            videos,
            key=lambda item: (item.get('height') or 0, item.get('fps') or 0, item.get('tbr') or item.get('vbr') or 0),
            default=None,
        )
        total = self.format_bytes(best_video, duration)
        if best_video and best_video.get('acodec') in (None, 'none'):
            total += self.format_bytes(self.best_audio_format(formats), duration)
        return total

    def update_estimate(self):
        info = self.metadata
        if not isinstance(info, dict):
            self.size_text.set('Est. size —')
            return
        duration = info.get('duration') or 0
        formats = info.get('formats') or []
        total = 0
        if self.mode.get() == 'audio':
            quality = str(self.quality.get()).strip().lower()
            if quality.endswith('kbps') and duration:
                try:
                    bitrate = int(quality.split()[0])
                    total = float(duration) * bitrate * 1000 / 8
                except Exception:
                    total = 0
            if not total:
                total = self.format_bytes(self.best_audio_format(formats), duration)
        else:
            total = self.video_estimate_bytes(formats, duration)
        if total:
            self.size_text.set(f'Est. ~{human_size(total)}')
            return
        self.size_text.set('Est. size unavailable')

    def set_download_controls(self, active=False, paused=False, stopping=False):
        self.download_btn._base_bg = '#28483f' if active else ACCENT
        self.download_btn._hover_bg = '#315b50' if active else '#6AE5F7'
        self.download_btn.config(
            state='disabled' if active else 'normal',
            bg=self.download_btn._base_bg,
            fg=MUTED if active else '#041522',
        )

        pause_bg = ACCENT if paused else FIELD
        pause_hover = '#6AE5F7' if paused else '#1D4964'
        self.pause_btn._base_bg = pause_bg
        self.pause_btn._hover_bg = pause_hover
        pause_active = active and not stopping
        self.pause_btn.config(
            text='Resume' if paused else 'Pause',
            state='normal' if pause_active else 'disabled',
            bg=pause_bg if pause_active else FIELD,
            fg='#041522' if paused and pause_active else TEXT if pause_active else MUTED,
        )

        stop_active = active and not stopping
        stop_bg = '#40283A' if stop_active else FIELD
        self.stop_btn._base_bg = stop_bg
        self.stop_btn._hover_bg = '#653449' if stop_active else FIELD
        self.stop_btn.config(
            state='normal' if stop_active else 'disabled',
            bg=stop_bg,
            fg='#FFE5ED' if stop_active else MUTED,
        )

    def pause_download(self):
        if self.download_state == 'downloading':
            self.pause_event.clear()
            self.download_state = 'paused'
            self.set_download_controls(active=True, paused=True)
            self.status.set('Paused  •  Press Resume to continue')
            self.set_status_badge('PAUSED')
            return
        if self.download_state == 'paused':
            self.pause_event.set()
            self.download_state = 'downloading'
            self.set_download_controls(active=True, paused=False)
            self.status.set('Resuming…')
            self.set_status_badge('DOWNLOADING')

    def stop_download(self):
        if self.download_state not in ('downloading', 'paused'):
            return
        self.download_state = 'stopping'
        self.stop_event.set()
        self.pause_event.set()
        self.set_download_controls(active=True, stopping=True)
        self.status.set('Stopping download…')
        self.set_status_badge('STOPPING')

    def _check_download_control(self):
        if self.stop_event.is_set():
            raise yt_dlp.utils.DownloadCancelled('Download cancelled by user.')
        while not self.pause_event.is_set():
            if self.stop_event.is_set():
                raise yt_dlp.utils.DownloadCancelled('Download cancelled by user.')
            self.pause_event.wait(0.15)
        if self.stop_event.is_set():
            raise yt_dlp.utils.DownloadCancelled('Download cancelled by user.')

    def cleanup_partial_file(self):
        candidate = (self.active_partial_path or '').strip()
        if not candidate:
            return
        candidates = set()
        if candidate.lower().endswith('.part'):
            candidates.add(candidate)
            candidates.add(candidate[:-5] + '.ytdl')
        elif candidate.lower().endswith('.ytdl'):
            candidates.add(candidate)
        else:
            candidates.add(candidate + '.part')
            candidates.add(candidate + '.ytdl')
        for path in candidates:
            try:
                if os.path.isfile(path):
                    os.remove(path)
            except Exception:
                continue

    def _record_cancelled(self):
        self.cleanup_partial_file()
        self.after(0, (lambda: self.status.set('Download cancelled')))
        self.after(0, (lambda: self.set_status_badge('CANCELLED')))
        self.after(0, (lambda: self.set_status_icon('cancelled')))

    def finish_download_ui(self):
        self.download_state = 'idle'
        self.pause_event.set()
        self.stop_event.clear()
        self.active_partial_path = ''
        self.set_download_controls(active=False)

    def start_download(self):
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning(APP_NAME, 'Paste a link first.')
            return
        if self.download_state != 'idle':
            return
        os.makedirs(self.save_dir.get(), exist_ok=True)
        self.pause_event.set()
        self.stop_event.clear()
        self.active_partial_path = ''
        self.download_state = 'downloading'
        self.progress.set(0)
        self.progress_percent_text.set('0%')
        self.status.set('Preparing download…')
        self.set_status_badge('PREPARING')
        self.set_status_icon('')
        self.set_download_controls(active=True)
        self.download_thread = threading.Thread(target=self.download_worker, args=(url, self.youtube_browser_var.get().strip().lower()), daemon=True)
        self.download_thread.start()

    def progress_hook(self, data):
        state = data.get('status')
        if state == 'downloading':
            self._check_download_control()
            temp_name = data.get('tmpfilename')
            if temp_name:
                self.active_partial_path = str(temp_name)
            elif data.get('filename'):
                self.active_partial_path = str(data['filename']) + '.part'

            total = data.get('total_bytes') or data.get('total_bytes_estimate') or 0
            done = data.get('downloaded_bytes') or 0
            percent = min(100.0, max(0.0, done * 100 / total)) if total else 0.0
            speed = data.get('speed') or 0
            speed_mb = speed / 1048576 if speed else 0
            eta = data.get('eta')
            try:
                eta = max(0, int(float(eta))) if eta is not None else None
            except (TypeError, ValueError):
                eta = None

            if eta is not None:
                hours, remainder = divmod(eta, 3600)
                minutes, seconds = divmod(remainder, 60)
                eta_text = f'{hours:02d}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:02d}:{seconds:02d}'
            else:
                eta_text = ''

            details = []
            if speed_mb:
                details.append(f'{speed_mb:.1f} MB/s')
            if eta_text:
                details.append(f'ETA {eta_text}')
            status_text = 'Downloading'
            if details:
                status_text += '  ·  ' + '  ·  '.join(details)

            self.after(0, lambda p=percent, has_total=bool(total): self.progress_percent_text.set(f'{p:.1f}%' if has_total else '—'))
            self.after(0, lambda p=percent: self.progress.set(p))
            self.after(0, lambda text=status_text: self.status.set(text))
            if total:
                self.after(0, lambda size=total: self.size_text.set(f'Size {human_size(size)}'))
            return

        if state == 'finished':
            self._check_download_control()
            self.after(0, lambda: self.progress.set(100))
            self.after(0, lambda: self.progress_percent_text.set('100%'))
            self.after(0, lambda: self.status.set('Finalizing file…'))

    def build_options(self, browser=None):
        opts = {'outtmpl': os.path.join(self.save_dir.get(), '%(title).180B [%(id)s].%(ext)s'), 'noplaylist': True, 'progress_hooks': [self.progress_hook], 'continuedl': True, 'nopart': False, 'ffmpeg_location': ffmpeg_path(), 'windowsfilenames': True, 'quiet': True, 'no_warnings': True, 'format': self.format_selector()}
        opts.update(youtube_compat_options())
        if browser:
            opts['cookiesfrombrowser'] = (browser,)
        if self.mode.get() == 'video':
            opts['merge_output_format'] = 'mp4'
            return opts
        quality = str(self.quality.get()).strip().lower()
        if quality != 'original':
            digits = ''.join((ch for ch in quality if ch.isdigit()))
            bitrate = digits or '320'
            opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': bitrate}]
        return opts

    def attempt_download(self, url, browser=None):
        with yt_dlp.YoutubeDL(self.build_options(browser)) as ydl:
            return ydl.extract_info(url, download=True)

    def download_worker(self, url, browser=None):
        try:
            self._check_download_control()
            self.after(0, lambda: self.status.set('Downloading…'))
            self.after(0, lambda: self.set_status_badge('DOWNLOADING'))

            try:
                info = self.attempt_download(url)
            except yt_dlp.utils.DownloadCancelled:
                raise
            except Exception as anonymous_error:
                if not (self.is_youtube_url(url) and self.is_login_related_error(anonymous_error)):
                    raise

                self.cleanup_partial_file()
                self.active_partial_path = ''
                self.after(0, lambda: self.status.set('Checking public YouTube access…'))
                selected_browser = (browser or 'chrome').strip().lower()
                if selected_browser not in ('firefox', 'chrome', 'edge', 'opera'):
                    selected_browser = 'chrome'
                public_info = self.fetch_public_youtube_info(url, selected_browser)
                self._check_download_control()
                self.after(0, lambda: self.status.set('Downloading public video…'))
                info = self.attempt_download(url, selected_browser)

                if isinstance(info, dict):
                    availability = str(info.get('availability') or public_info.get('availability') or '').lower()
                    if availability != 'public' or info.get('is_private') is True or info.get('is_unlisted') is True:
                        raise PublicOnlyError('Only public YouTube videos are supported. This link could not be confirmed as public.')

            self._check_download_control()
            total = (info.get('filesize') or info.get('filesize_approx')) if isinstance(info, dict) else None
            self.after(0, lambda: self.progress.set(100))
            self.after(0, lambda: self.progress_percent_text.set('Done'))
            self.after(0, lambda: self.status.set('Downloaded successfully'))
            self.after(0, lambda: self.set_status_badge('COMPLETE'))
            self.after(0, lambda: self.set_status_icon('ok'))
            if total:
                self.after(0, lambda size=total: self.size_text.set(f'Size {human_size(size)}'))

        except yt_dlp.utils.DownloadCancelled:
            self._record_cancelled()
        except Exception as exc:
            if self.stop_event.is_set():
                self._record_cancelled()
            else:
                error_text = self.format_download_error(exc)
                is_public_block = isinstance(exc, PublicOnlyError) or self.is_login_related_error(exc)
                status_text = 'Public link unavailable' if is_public_block else 'Download failed'
                self.after(0, lambda text=status_text: self.status.set(text))
                self.after(0, lambda: self.set_status_badge('ERROR'))
                self.after(0, lambda: self.set_status_icon('error'))
                self.after(0, lambda e=error_text: messagebox.showerror(APP_NAME, e))
        finally:
            try:
                self.after(0, self.finish_download_ui)
            except Exception:
                pass



def initialize_user_data():
    settings_path()
    default_download_dir()
    return 0

def run_self_test():
    report = {'app': APP_NAME, 'version': APP_VERSION, 'assets': {}}
    success = True

    for name in ('AnyDownload.ico', 'AnyDownload.png'):
        path = resource_path(name)
        exists = os.path.isfile(path)
        report['assets'][name] = {'exists': exists, 'size': os.path.getsize(path) if exists else 0}
        success = success and exists

    binary = ffmpeg_path()
    report['ffmpeg_path'] = binary
    report['ffmpeg_ok'] = False
    if binary and os.path.isfile(binary):
        try:
            version = subprocess.run([binary, '-version'], capture_output=True, text=True, timeout=30, check=True)
            report['ffmpeg_version'] = version.stdout.splitlines()[0] if version.stdout else 'unknown'
            report['ffmpeg_ok'] = True

            with tempfile.TemporaryDirectory(prefix='AnyDownload-selftest-') as folder:
                audio = os.path.join(folder, 'audio-test.mp3')
                video = os.path.join(folder, 'video-test.mp4')
                subprocess.run(
                    [binary, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=1000:duration=1', '-c:a', 'libmp3lame', '-b:a', '128k', audio],
                    capture_output=True, text=True, timeout=30, check=True,
                )
                subprocess.run(
                    [binary, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=black:s=32x32:d=1', '-f', 'lavfi', '-i', 'sine=frequency=1000:duration=1', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', video],
                    capture_output=True, text=True, timeout=30, check=True,
                )
                report['audio_encode_ok'] = os.path.isfile(audio) and os.path.getsize(audio) > 0
                report['video_mux_ok'] = os.path.isfile(video) and os.path.getsize(video) > 0
                success = success and report['audio_encode_ok'] and report['video_mux_ok']
        except Exception as exc:
            report['ffmpeg_error'] = str(exc)
            success = False
    else:
        report['ffmpeg_error'] = 'Bundled ffmpeg.exe was not found.'
        success = False

    report['success'] = bool(success)
    output = os.environ.get('ANYDOWNLOAD_SELFTEST_FILE')
    if output:
        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
        with open(output, 'w', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if success else 2

if __name__ == '__main__':
    if '--self-test' in sys.argv:
        raise SystemExit(run_self_test())
    if '--initialize' in sys.argv:
        raise SystemExit(initialize_user_data())
    if acquire_single_instance():
        app = AnyDownloadApp()
        app.start_single_instance_listener()
        try:
            app.mainloop()
        finally:
            release_single_instance()
# WARNING: Decompyle incomplete
