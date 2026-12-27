"""Tailscale bez instalacji: sidecar ts-proxy.exe (tsnet, SOCKS5 na 127.0.0.1)
albo ręczne proxy SOCKS5/HTTP. Czysty Python nie łączy się z tailnetem
bez sidecara/proxy — ten moduł tego nie udaje."""
import os
import shutil
import subprocess

from core.paths import app_root, data_dir, sub_dir

_process = None
SOCKS_PORT = 1055


def sidecar_path() -> str:
    return os.path.join(app_root(), "bin", "ts-proxy.exe")


def state_dir() -> str:
    return sub_dir("ts")


def status(manual_proxy: str = "") -> dict:
    auth_file = os.path.join(state_dir(), "auth-url.txt")
    auth_url = ""
    if os.path.exists(auth_file):
        with open(auth_file, encoding="utf-8") as fh:
            auth_url = fh.read().strip()
    running = _process is not None and _process.poll() is None
    return {
        "mode": "sidecar_socks5" if os.path.exists(sidecar_path()) else "manual_proxy",
        "sidecar_present": os.path.exists(sidecar_path()),
        "sidecar_running": running,
        "connected": running or bool(manual_proxy),
        "socks5": f"127.0.0.1:{SOCKS_PORT}" if running else manual_proxy,
        "auth_url": auth_url,
        "warning": "Kto ma folder PLIKI-dane, ma dostęp do sieci Tailscale. "
                   "Chroń go jak klucz.",
    }


def start_sidecar(device_name: str = "pliki") -> dict:
    global _process
    if not os.path.exists(sidecar_path()):
        raise FileNotFoundError(
            "Brak bin\\ts-proxy.exe — zbuduj sidecar z bin\\ts-proxy (Go) "
            "albo ustaw ręczne proxy SOCKS5.")
    if _process is not None and _process.poll() is None:
        return status()
    _process = subprocess.Popen(
        [sidecar_path(), "--state", state_dir(), "--hostname", device_name,
         "--socks5", f"127.0.0.1:{SOCKS_PORT}"],
        cwd=app_root())
    return status()


def stop_sidecar() -> None:
    global _process
    if _process is not None and _process.poll() is None:
        _process.terminate()
    _process = None


def logout_and_wipe() -> None:
    """Wyloguj i usuń klucze: zatrzymuje sidecar i kasuje PLIKI-dane\\ts."""
    stop_sidecar()
    shutil.rmtree(os.path.join(data_dir(), "ts"), ignore_errors=True)


def proxy_address(manual_proxy: str = "") -> str:
    """Adres SOCKS5 do użycia przez SFTP: sidecar albo ręczny."""
    if _process is not None and _process.poll() is None:
        return f"127.0.0.1:{SOCKS_PORT}"
    return manual_proxy.strip()
