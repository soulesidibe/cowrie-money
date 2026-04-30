import subprocess
import tempfile
from pathlib import Path


class MaestroDriverError(RuntimeError):
    pass


class MaestroDriver:
    def __init__(self, device_id: str | None = None):
        self.device_id = device_id

    def launch_app(self, app_id: str) -> None:
        cmd = ["adb"]
        if self.device_id:
            cmd += ["-s", self.device_id]
        cmd += [
            "shell", "monkey",
            "-p", app_id,
            "-c", "android.intent.category.LAUNCHER",
            "1",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise MaestroDriverError(
                f"adb monkey failed for {app_id}: {result.stderr.strip() or result.stdout.strip()}"
            )

    def inspect_hierarchy(self) -> str:
        cmd = ["maestro"]
        if self.device_id:
            cmd += ["--udid", self.device_id]
        cmd += ["hierarchy", "--compact", "--no-ansi"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise MaestroDriverError(
                f"maestro hierarchy failed: {result.stderr.strip() or result.stdout.strip()}"
            )
        return result.stdout

    def tap(self, text: str) -> None:
        flow = (
            "appId: any\n"
            "---\n"
            "- tapOn:\n"
            f"    text: {_yaml_quote(text)}\n"
        )
        self._run_flow(flow)

    def scroll(self) -> None:
        flow = "appId: any\n---\n- scroll\n"
        self._run_flow(flow)

    def swipe(self, direction: str = "UP") -> None:
        flow = (
            "appId: any\n"
            "---\n"
            "- swipe:\n"
            f"    direction: {direction.upper()}\n"
        )
        self._run_flow(flow)

    def back(self) -> None:
        flow = "appId: any\n---\n- pressKey: BACK\n"
        self._run_flow(flow)

    def _run_flow(self, flow_yaml: str) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(flow_yaml)
            flow_path = Path(f.name)
        try:
            cmd = ["maestro"]
            if self.device_id:
                cmd += ["--udid", self.device_id]
            cmd += ["test", "--no-ansi", str(flow_path)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise MaestroDriverError(
                    f"maestro test failed:\n{result.stdout}\n{result.stderr}"
                )
        finally:
            flow_path.unlink(missing_ok=True)


def _yaml_quote(s: str) -> str:
    escaped = s.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
