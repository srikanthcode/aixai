import asyncio
import os
import shlex
import subprocess
from typing import Any, Dict
import httpx


class InstaBoxWorker:
    """Wakes the InstaBox VM via its public URL and runs OpenCode over SSH."""

    def __init__(self):
        self.wake_url = os.getenv(
            "INSTABOX_WAKE_URL",
            "https://11434-agri7byqw3h2gnep47f6jvpesu.instabox.tech/",
        )
        self.ssh_host = os.getenv("INSTABOX_SSH_HOST", "ssh.instabox.sh")
        self.ssh_port = int(os.getenv("INSTABOX_SSH_PORT", "2222"))
        self.ssh_user = os.getenv("INSTABOX_SSH_USER", "ibssh_bzmrwvk3sezo2updffuzbmdjxe")
        self.wake_wait_seconds = int(os.getenv("INSTABOX_WAKE_WAIT_SECONDS", "7"))

    async def wake_vm(self) -> Dict[str, Any]:
        """Ping the public InstaBox URL to wake the VM, then wait."""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(self.wake_url)
            await asyncio.sleep(self.wake_wait_seconds)
            return {"woken": True, "status_code": resp.status_code}
        except Exception as exc:
            return {"woken": False, "error": str(exc)}

    async def run_opencode(self, prompt: str, workdir: str = "~/workspace") -> Dict[str, Any]:
        """Wake the VM and execute `opencode run` over SSH."""
        wake_result = await self.wake_vm()
        if not wake_result.get("woken"):
            return {"ok": False, "stage": "wake_vm", "detail": wake_result}

        remote_cmd = f"cd {shlex.quote(workdir)} && opencode run {shlex.quote(prompt)}"
        ssh_cmd = [
            "ssh",
            "-o", "StrictHostKeyChecking=no",
            "-o", "ConnectTimeout=15",
            "-p", str(self.ssh_port),
            f"{self.ssh_user}@{self.ssh_host}",
            remote_cmd,
        ]
        try:
            proc = subprocess.run(ssh_cmd, capture_output=True, text=True, timeout=300)
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": proc.stdout[-4000:],
                "stderr": proc.stderr[-2000:],
            }
        except Exception as exc:
            return {"ok": False, "stage": "ssh_exec", "error": str(exc)}
