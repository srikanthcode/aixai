"""Argument-based isolated terminal execution engine (no unsafe shell interpolation)."""
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker
from security.secrets.secret_redaction import redact_secrets

ALLOWED_BINARIES = {"python", "pytest", "git", "node", "npm", "ls", "dir"}


class SecureTerminalExecutor:
    def __init__(self, workspace_root: Path, broker: ComputerUsePermissionBroker | None = None):
        self.workspace_root = workspace_root.resolve()
        self.broker = broker or ComputerUsePermissionBroker()

    def run(self, argv: List[str], cwd: Path | None = None, timeout_seconds: int = 30) -> Dict[str, Any]:
        if not argv or argv[0] not in ALLOWED_BINARIES:
            return {"ok": False, "blocked": True, "reason": "binary_not_allowlisted"}

        target_dir = (cwd or self.workspace_root).resolve()
        path_check = self.broker.check_path(self.workspace_root, target_dir)
        if not path_check["allowed"]:
            return {"ok": False, "blocked": True, "reason": path_check["reason"]}

        proc = subprocess.run(
            argv,
            cwd=str(target_dir),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            shell=False,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": redact_secrets(proc.stdout[-4000:]),
            "stderr": redact_secrets(proc.stderr[-2000:]),
        }
