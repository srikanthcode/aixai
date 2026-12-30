"""Windows desktop inspection adapter via PowerShell UIAutomation."""
from __future__ import annotations

import json
import subprocess
import sys
from typing import Any, Dict


class WindowsUIAdapter:
    def supported(self) -> bool:
        return sys.platform.startswith("win")

    def list_windows(self) -> Dict[str, Any]:
        if not self.supported():
            return {"ok": False, "error": "windows_only"}
        script = r"""
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Window)
$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)
$out = @()
foreach ($w in $wins) {
  $name = $w.Current.Name
  if ($name) { $out += @{title=$name; pid=$w.Current.ProcessId} }
}
$out | ConvertTo-Json -Depth 4 -Compress
"""
        proc = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, timeout=20)
        if proc.returncode != 0:
            return {"ok": False, "error": (proc.stderr or proc.stdout)[-400:]}
        try:
            data = json.loads(proc.stdout.strip() or "[]")
        except Exception:
            data = []
        if isinstance(data, dict):
            data = [data]
        return {"ok": True, "windows": data[:100]}


# Backward-compatible name
WindowsUIADriver = WindowsUIAdapter
WindowsUIAAdapter = WindowsUIAdapter
