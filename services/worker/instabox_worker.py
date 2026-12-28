"""Non-blocking InstaBox VM wake-up + SSH OpenCode runner.

Never blocks the FastAPI event loop and never embeds raw SSH credentials in
source code. Configure INSTABOX_SSH_USER and INSTABOX_WAKE_URL in .env.
"""
from __future__ import annotations

import asyncio
import os
import shlex
import subprocess
from typing import Any, Dict

import httpx

try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except ImportError:
    pass


class InstaBoxWorker:
    """Wakes the InstaBox VM via its public URL and runs OpenCode over SSH."""

    def __init__(self) -> None:
        self.wake_url = os.getenv(
            "INSTABOX_WAKE_URL",
            "https://11434-agri7byqw3h2gnep47f6jvpesu.instabox.tech/",
        )
        self.ssh_host = os.getenv("INSTABOX_SSH_HOST", "ssh.instabox.sh")
        self.ssh_port = int(os.getenv("INSTABOX_SSH_PORT", "2222"))
        self.ssh_user = os.getenv("INSTABOX_SSH_USER", "")
        self.wake_wait_seconds = int(os.getenv("INSTABOX_WAKE_WAIT_SECONDS", "7"))
        self.opencode_timeout = int(os.getenv("OPENCODE_TIMEOUT", "300"))
        self._build_lock = asyncio.Lock()

    def status(self) -> Dict[str, Any]:
        return {
            "wake_url": self.wake_url,
            "ssh_host": self.ssh_host,
            "ssh_port": self.ssh_port,
            "ssh_user_configured": bool(self.ssh_user),
            "wake_wait_seconds": self.wake_wait_seconds,
            "max_concurrent_heavy_builds": 1,
            "busy": self._build_lock.locked(),
        }

    async def wake_vm(self) -> Dict[str, Any]:
        """Ping the public InstaBox URL to wake the VM, then wait asynchronously."""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(self.wake_url)
            if self.wake_wait_seconds > 0:
                await asyncio.sleep(self.wake_wait_seconds)
            return {"woken": True, "status_code": resp.status_code}
        except Exception as exc:
            return {"woken": False, "error": str(exc)}

    async def run_opencode(self, prompt: str, workdir: str = "~/workspace") -> Dict[str, Any]:
        """Wake the VM and execute `opencode run` over SSH without blocking asyncio."""
        if not self.ssh_user:
            return {
                "ok": False,
                "blocked": True,
                "stage": "credentials",
                "reason": "missing_env:INSTABOX_SSH_USER",
            }
        if not prompt or not prompt.strip():
            return {"ok": False, "stage": "validation", "error": "empty_prompt"}

        async with self._build_lock:
            wake_result = await self.wake_vm()
            if not wake_result.get("woken"):
                return {"ok": False, "stage": "wake_vm", "detail": wake_result}

            remote_cmd = f"cd {shlex.quote(workdir)} && opencode run {shlex.quote(prompt)}"
            ssh_cmd = [
                "ssh",
                "-o", "StrictHostKeyChecking=no",
                "-o", "BatchMode=yes",
                "-o", "ConnectTimeout=15",
                "-p", str(self.ssh_port),
                f"{self.ssh_user}@{self.ssh_host}",
                remote_cmd,
            ]
            try:
                proc = await asyncio.to_thread(
                    subprocess.run,
                    ssh_cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.opencode_timeout,
                )
                return {
                    "ok": proc.returncode == 0,
                    "returncode": proc.returncode,
                    "stdout": proc.stdout[-4000:],
                    "stderr": proc.stderr[-2000:],
                }
            except Exception as exc:
                return {"ok": False, "stage": "ssh_exec", "error": str(exc)}
