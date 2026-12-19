import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request


def calcular_sha256(caminho: Path) -> str:
  h = hashlib.sha256()
  with caminho.open("rb") as f:
    for bloco in iter(lambda: f.read(1024 * 1024), b""):
      h.update(bloco)
  return h.hexdigest().lower()


def baixar_e_substituir_launcher(url_download: str, sha256_esperado: str) -> None:
  if not getattr(sys, "frozen", False):
    raise RuntimeError(
        "Auto-substituição só se aplica ao executável compilado."
    )

  exe_atual = Path(sys.executable).resolve()
  pid_atual = os.getpid()

  temp_dir = Path(tempfile.mkdtemp(prefix="petshop_upd_"))
  tmp_exe = temp_dir / "PetShopControl.new"
  bat_path = temp_dir / "apply_update.bat"

  req = urllib.request.Request(url_download, headers={"User-Agent": "Mozilla/5.0"})
  with urllib.request.urlopen(req, timeout=60) as resp, tmp_exe.open("wb") as out:
    while True:
      chunk = resp.read(1024 * 1024)
      if not chunk:
        break
      out.write(chunk)

  sha_baixado = calcular_sha256(tmp_exe)
  if sha256_esperado and sha_baixado != sha256_esperado.strip().lower():
    tmp_exe.unlink(missing_ok=True)
    raise ValueError(
        f"SHA-256 inválido (esperado {sha256_esperado}, obtido {sha_baixado})."
    )

  bat_conteudo = f"""@echo off
setlocal
set "PID={pid_atual}"
set "SRC={tmp_exe}"
set "DST={exe_atual}"
set "TMPDIR={temp_dir}"

:waitloop
tasklist /FI "PID eq %PID%" 2>NUL | find "%PID%" >NUL
if not errorlevel 1 (
    timeout /t 1 /nobreak >NUL
    goto waitloop
)

set /a tries=0
:moveloop
move /Y "%SRC%" "%DST%" >NUL 2>&1
if errorlevel 1 (
    set /a tries+=1
    if %tries% LSS 20 (
        timeout /t 1 /nobreak >NUL
        goto moveloop
    )
    goto cleanup
)

start "" "%DST%"

:cleanup
timeout /t 2 /nobreak >NUL
rmdir /S /Q "%TMPDIR%" >NUL 2>&1
"""
  bat_path.write_text(bat_conteudo, encoding="utf-8")

  creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
      subprocess, "DETACHED_PROCESS", 0
  )
  subprocess.Popen(
      ["cmd.exe", "/c", str(bat_path)],
      creationflags=creationflags,
      close_fds=True,
  )
  sys.exit(0)