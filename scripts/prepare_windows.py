"""Prepare the Windows manifest and the pinned CPR packager in a CI workspace."""
import json
from pathlib import Path
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TARGET = "x86_64-pc-windows-msvc"
SDK = ROOT / ".cache" / "cpr-sdk"
PIN = tomllib.loads((ROOT / "backend/Cargo.toml").read_text(encoding="utf-8"))["dependencies"]["gateway-plugin-sdk"]["rev"]

def prepare():
    actual = subprocess.check_output(["git", "-C", str(SDK), "rev-parse", "HEAD"], text=True).strip()
    if actual != PIN:
        raise RuntimeError(f"Unexpected CPR SDK revision: {actual}")
    manifest_path = ROOT / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["main"] != "bin/modeltrace-health":
        raise RuntimeError("Expected original portable manifest")
    manifest["main"] = "bin/modeltrace-health.exe"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cli = SDK / "backend/apps/plugin-cli/src/main.rs"
    text = cli.read_text(encoding="utf-8")
    anchor = '            "aarch64-apple-darwin" => Ok(Self {'
    if text.count(anchor) != 1:
        raise RuntimeError("Unexpected official packager source")
    text = text.replace(anchor, '''            "x86_64-pc-windows-msvc" => Ok(Self {
                os: "windows",
                architecture: "x86_64",
            }),
''' + anchor, 1)
    cli.write_text(text, encoding="utf-8")

if __name__ == "__main__":
    prepare()
