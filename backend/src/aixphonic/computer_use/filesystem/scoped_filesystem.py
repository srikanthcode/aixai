"""Scoped filesystem tools for computer-use agents (workspace-confined)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from aixphonic.computer_use.security.permission_broker import ComputerUsePermissionBroker


class ScopedFilesystem:
    def __init__(self, workspace_root: Path, broker: ComputerUsePermissionBroker | None = None):
        self.root = workspace_root.resolve()
        self.broker = broker or ComputerUsePermissionBroker()

    def _resolve(self, rel: str) -> tuple[Path | None, Dict[str, Any] | None]:
        check = self.broker.check_path(self.root, self.root / rel)
        if not check["allowed"]:
            return None, {"ok": False, "blocked": True, "reason": check["reason"]}
        return Path(check["path"]), None

    def read(self, rel: str, max_bytes: int = 200_000) -> Dict[str, Any]:
        path, err = self._resolve(rel)
        if err:
            return err
        if not path.exists() or not path.is_file():
            return {"ok": False, "error": "file_not_found"}
        return {"ok": True, "path": str(path), "content": path.read_text(encoding="utf-8", errors="replace")[:max_bytes]}

    def write(self, rel: str, value: str) -> Dict[str, Any]:
        path, err = self._resolve(rel)
        if err:
            return err
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return {"ok": True, "path": str(path), "bytes": len(value.encode("utf-8"))}
