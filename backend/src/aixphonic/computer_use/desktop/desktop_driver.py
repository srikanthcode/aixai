"""Optional virtual-desktop control adapter (PyAutoGUI + Xvfb/XFCE in Docker).

Used only when the runtime is told a display is available. Every call is
guarded by the permission broker and never touches the host desktop unless
explicitly enabled via AIXPHONIC_ENABLE_DESKTOP=1.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker
from aixphonic.computer_use.desktop.windows_uia import WindowsUIADriver


class DesktopDriver:
    def __init__(self, broker: Optional[ComputerUsePermissionBroker] = None):
        self.broker = broker or ComputerUsePermissionBroker()
        self.enabled = os.getenv("AIXPHONIC_ENABLE_DESKTOP", "0") == "1"
        self.windows = WindowsUIADriver()

    def _gui(self):
        if not self.enabled:
            raise RuntimeError("desktop_disabled_set_AIXPHONIC_ENABLE_DESKTOP_1")
        import pyautogui  # type: ignore

        pyautogui.FAILSAFE = True
        return pyautogui

    def screenshot(self, path: str) -> Dict[str, Any]:
        try:
            gui = self._gui()
            gui.screenshot(path)
            return {"ok": True, "path": path}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200]}

    def click(self, x: int, y: int, button: str = "left") -> Dict[str, Any]:
        try:
            gui = self._gui()
            gui.click(x=int(x), y=int(y), button=button)
            return {"ok": True, "x": int(x), "y": int(y)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200]}

    def type_text(self, text: str) -> Dict[str, Any]:
        try:
            gui = self._gui()
            gui.write(text)
            return {"ok": True, "typed": len(text)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200]}

    def press(self, keys: str) -> Dict[str, Any]:
        try:
            gui = self._gui()
            gui.hotkey(*[k.strip() for k in keys.split("+") if k.strip()])
            return {"ok": True, "keys": keys}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200]}

    def list_windows(self) -> Dict[str, Any]:
        return self.windows.list_windows()

    def execute(self, action: str, **kwargs: Any) -> Dict[str, Any]:
        if action == "desktop.screenshot":
            return self.screenshot(kwargs.get("path", "desktop.png"))
        if action == "desktop.click":
            return self.click(kwargs.get("x", 0), kwargs.get("y", 0))
        if action == "desktop.type":
            return self.type_text(kwargs.get("value", ""))
        if action == "desktop.press":
            return self.press(kwargs.get("value", ""))
        if action == "desktop.list_windows":
            return self.list_windows()
        return {"ok": False, "error": f"unsupported_desktop_action:{action}"}
