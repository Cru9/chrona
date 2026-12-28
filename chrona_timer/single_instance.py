"""Windows single-instance mutex guard and existing-window activation signal."""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

MUTEX_NAME = "Local\\ChronaStudyTimerSingleInstance_v1"
ACTIVATE_MESSAGE_NAME = "ChronaStudyTimer_ActivateExisting_v1"

ERROR_ALREADY_EXISTS = 183
HWND_BROADCAST = 0xFFFF


def get_activate_message_id() -> int:
    """Return the registered Win32 message ID used to bring an existing instance to front."""
    if sys.platform != "win32":
        return 0
    try:
        user32 = ctypes.windll.user32
        user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
        user32.RegisterWindowMessageW.restype = wintypes.UINT
        return int(user32.RegisterWindowMessageW(ACTIVATE_MESSAGE_NAME))
    except Exception:
        return 0


def extract_win32_message_id(native_message: object) -> int | None:
    """Safely extract the Win32 MSG.message field from a Qt nativeEvent pointer."""
    if sys.platform != "win32":
        return None
    try:
        ptr = int(native_message)  # type: ignore[arg-type]
        if ptr <= 0:
            return None
        msg = wintypes.MSG.from_address(ptr)
        return int(msg.message)
    except Exception:
        return None


class SingleInstanceGuard:
    """Prevents multiple concurrent Chrona instances from sharing settings/DB state."""

    def __init__(
        self,
        mutex_name: str = MUTEX_NAME,
        activate_message_name: str = ACTIVATE_MESSAGE_NAME,
    ) -> None:
        self.mutex_name = mutex_name
        self.activate_message_name = activate_message_name
        self._handle: int | None = None

    def acquire(self) -> bool:
        """Acquire the per-user named mutex. Returns False if another instance is running."""
        if sys.platform != "win32" or os.environ.get("CHRONA_ALLOW_MULTI") == "1":
            return True

        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
            kernel32.CreateMutexW.restype = wintypes.HANDLE
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL

            handle = kernel32.CreateMutexW(None, False, self.mutex_name)
            last_error = ctypes.get_last_error()
            if not handle:
                return True

            if last_error == ERROR_ALREADY_EXISTS:
                kernel32.CloseHandle(handle)
                return False

            self._handle = int(handle)
            return True
        except Exception:
            return True

    def notify_existing(self) -> None:
        """Signal the already-running Chrona window to restore and come to the foreground."""
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
            user32.RegisterWindowMessageW.restype = wintypes.UINT
            user32.PostMessageW.argtypes = [
                wintypes.HWND,
                wintypes.UINT,
                wintypes.WPARAM,
                wintypes.LPARAM,
            ]
            user32.PostMessageW.restype = wintypes.BOOL

            msg_id = int(user32.RegisterWindowMessageW(self.activate_message_name))
            if msg_id:
                user32.PostMessageW(HWND_BROADCAST, msg_id, 0, 0)
        except Exception:
            pass

    def release(self) -> None:
        """Release and close the Win32 mutex handle."""
        if self._handle is None or sys.platform != "win32":
            self._handle = None
            return
        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle.restype = wintypes.BOOL
            kernel32.CloseHandle(self._handle)
        except Exception:
            pass
        finally:
            self._handle = None
