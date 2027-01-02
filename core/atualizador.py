from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable


def calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest().lower()


def _validar_url(url: str) -> str:
    limpa = (url or "").strip()
    parsed = urllib.parse.urlparse(limpa)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL de download inválida (use http:// ou https://).")
    return limpa


def _pasta_gravavel(pasta: Path) -> bool:
    try:
        teste = pasta / f".upd_write_test_{os.getpid()}.tmp"
        teste.write_bytes(b"ok")
        teste.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def validar_executavel_baixado(caminho: Path, sha256_esperado: str = "") -> str:
    if not caminho.is_file() or caminho.stat().st_size < 1024:
        raise ValueError("Arquivo baixado está vazio ou incompleto.")

    # No Windows, garante que não baixamos uma página HTML de erro/redirect no lugar do .exe
    if sys.platform.startswith("win"):
        with caminho.open("rb") as f:
            cabecalho = f.read(2)
        if cabecalho != b"MZ":
            raise ValueError(
                "O arquivo baixado não é um executável Windows válido (.exe). "
                "Verifique se a URL em app_config/versao aponta para download direto."
            )

    sha_baixado = calcular_sha256(caminho)
    esperado = (sha256_esperado or "").strip().lower()
    if esperado and sha_baixado != esperado:
        raise ValueError(
            f"SHA-256 inválido (esperado {esperado}, obtido {sha_baixado})."
        )
    return sha_baixado


def baixar_atualizacao(
    url_download: str,
    sha256_esperado: str = "",
    progresso_cb: Callable[[int, int], None] | None = None,
) -> Path:
    """Baixa o novo executável para pasta temporária e valida integridade antes de tocar no atual."""
    url = _validar_url(url_download)
    temp_dir = Path(tempfile.mkdtemp(prefix="appcontrole_upd_"))
    tmp_exe = temp_dir / "AppDeGerenciamento.new.exe"

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AppDeGerenciamento-Updater/2.1",
            "Accept": "application/octet-stream,*/*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp, tmp_exe.open("wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            baixado = 0
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                baixado += len(chunk)
                if progresso_cb:
                    progresso_cb(baixado, total)

        validar_executavel_baixado(tmp_exe, sha256_esperado)
        return tmp_exe
    except Exception:
        tmp_exe.unlink(missing_ok=True)
        try:
            temp_dir.rmdir()
        except OSError:
            pass
        raise


def _ps_escape(valor: str) -> str:
    return valor.replace("'", "''")


def gerar_script_ps1_atualizacao(
    pid_atual: int,
    pid_pai: int,
    tmp_exe: Path,
    exe_atual: Path,
    temp_dir: Path,
    reiniciar: bool = True,
) -> str:
    """Gera script PowerShell UTF-8 silencioso (sem find.exe nem timeout.exe, seguro para PyInstaller onefile)."""
    src = _ps_escape(str(tmp_exe))
    dst = _ps_escape(str(exe_atual))
    tmp = _ps_escape(str(temp_dir))
    relaunch_line = (
        "    Get-ChildItem Env: | Where-Object { $_.Name -like '_PYI_*' -or $_.Name -like '_MEIPASS*' -or ($_.Name -ne 'PATH' -and $_.Value -like '*\\_MEI*') } | ForEach-Object { Remove-Item \"Env:$($_.Name)\" -ErrorAction SilentlyContinue }\n"
        "    Start-Process -FilePath $TargetExe -WorkingDirectory (Split-Path -Parent $TargetExe) -WindowStyle Normal"
        if reiniciar
        else "    # Reinicio desabilitado (modo teste)"
    )

    return f"""$ErrorActionPreference = 'SilentlyContinue'
$ChildPid = {int(pid_atual)}
$ParentPid = {int(pid_pai)}
$SourceExe = '{src}'
$TargetExe = '{dst}'
$TempDir = '{tmp}'
$BackupExe = "$TargetExe.bak"
$LogFile = Join-Path $env:TEMP 'AppDeGerenciamento_last_update.log'
$TargetProcName = [System.IO.Path]::GetFileNameWithoutExtension($TargetExe)

function Write-Log($msg) {{
    try {{ Add-Content -Path $LogFile -Value ("[" + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + "] " + $msg) -Encoding UTF8 }} catch {{}}
}}

Write-Log "Iniciando atualizacao: SRC=$SourceExe DST=$TargetExe ChildPid=$ChildPid ParentPid=$ParentPid"

if ($ChildPid -gt 0) {{
    try {{
        $p = Get-Process -Id $ChildPid -ErrorAction SilentlyContinue
        if ($p) {{ $p.WaitForExit(30000) | Out-Null }}
    }} catch {{}}
}}

if ($ParentPid -gt 0) {{
    try {{
        $pp = Get-Process -Id $ParentPid -ErrorAction SilentlyContinue
        if ($pp -and $pp.ProcessName -eq $TargetProcName) {{
            $pp.WaitForExit(30000) | Out-Null
        }}
    }} catch {{}}
}}

Start-Sleep -Milliseconds 500

$ok = $false
for ($i = 0; $i -lt 30; $i++) {{
    try {{
        if (Test-Path -LiteralPath $TargetExe) {{
            Copy-Item -LiteralPath $TargetExe -Destination $BackupExe -Force -ErrorAction SilentlyContinue
        }}
        Copy-Item -LiteralPath $SourceExe -Destination $TargetExe -Force -ErrorAction Stop
        $ok = $true
        break
    }} catch {{
        Write-Log ("Tentativa " + ($i + 1) + " falhou: " + $_.Exception.Message)
        Start-Sleep -Milliseconds 500
    }}
}}

if ($ok) {{
    Write-Log "Executavel substituido com sucesso."
    Remove-Item -LiteralPath $BackupExe -Force -ErrorAction SilentlyContinue
{relaunch_line}
}} else {{
    Write-Log "Falha ao substituir executavel; restaurando backup."
    if (Test-Path -LiteralPath $BackupExe) {{
        Copy-Item -LiteralPath $BackupExe -Destination $TargetExe -Force -ErrorAction SilentlyContinue
    }}
}}

Start-Sleep -Seconds 2
Remove-Item -LiteralPath $TempDir -Recurse -Force -ErrorAction SilentlyContinue
"""


def _obter_pid_bootloader_pyinstaller() -> int:
    """Em executáveis PyInstaller --onefile, o processo pai é o bootloader que bloqueia o .exe."""
    if not getattr(sys, "frozen", False):
        return 0
    try:
        ppid = os.getppid()
        return int(ppid) if ppid and ppid != os.getpid() else 0
    except Exception:
        return 0


def _ambiente_limpo_para_reinicio(
    env_base: dict[str, str] | None = None,
    meipass: str | None = None,
) -> dict[str, str]:
    """Remove variáveis injetadas pelo bootloader/rthooks do PyInstaller (--onefile).

    Se herdadas pelo PowerShell e repassadas ao novo .exe, o novo bootloader tenta
    carregar python3XX.dll da pasta _MEI antiga que já foi apagada ao encerrar.
    """
    origem = dict(os.environ if env_base is None else env_base)
    pasta_mei = meipass if meipass is not None else getattr(sys, "_MEIPASS", "")
    mei_norm = os.path.normcase(os.path.normpath(pasta_mei)) if pasta_mei else ""

    limpo: dict[str, str] = {}
    for chave, valor in origem.items():
        chave_upper = chave.upper()
        if chave_upper.startswith("_PYI_") or chave_upper.startswith("_MEIPASS"):
            continue
        if chave_upper == "PATH":
            if mei_norm:
                partes = [
                    p
                    for p in valor.split(os.pathsep)
                    if p and mei_norm not in os.path.normcase(os.path.normpath(p))
                ]
                limpo[chave] = os.pathsep.join(partes)
            else:
                limpo[chave] = valor
            continue
        if mei_norm and mei_norm in os.path.normcase(os.path.normpath(valor)):
            continue
        if mei_norm and mei_norm in os.path.normcase(valor):
            continue
        limpo[chave] = valor
    return limpo


def _caminho_powershell() -> str:
    sys_root = os.environ.get("SystemRoot") or r"C:\Windows"
    candidato = Path(sys_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(candidato) if candidato.is_file() else "powershell.exe"


def aplicar_atualizacao_launcher(tmp_exe: Path) -> None:
    """Agenda a substituição silenciosa via PowerShell e encerra o processo para reinício automático."""
    if not getattr(sys, "frozen", False):
        raise RuntimeError(
            "A auto-substituição só funciona no executável compilado (.exe)."
        )

    exe_atual = Path(sys.executable).resolve()
    if not _pasta_gravavel(exe_atual.parent):
        raise PermissionError(
            f"Sem permissão de escrita na pasta do aplicativo ({exe_atual.parent}). "
            "Execute como administrador ou mova o .exe para uma pasta do usuário."
        )

    temp_dir = tmp_exe.parent
    ps1_path = temp_dir / "apply_update.ps1"
    ps1_conteudo = gerar_script_ps1_atualizacao(
        pid_atual=os.getpid(),
        pid_pai=_obter_pid_bootloader_pyinstaller(),
        tmp_exe=tmp_exe,
        exe_atual=exe_atual,
        temp_dir=temp_dir,
        reiniciar=True,
    )
    # UTF-8 com BOM garante que Windows PowerShell 5.1 leia caminhos com acentos corretamente
    ps1_path.write_text(ps1_conteudo, encoding="utf-8-sig", newline="\r\n")

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    subprocess.Popen(
        [
            _caminho_powershell(),
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-WindowStyle",
            "Hidden",
            "-File",
            str(ps1_path),
        ],
        cwd=str(temp_dir),
        env=_ambiente_limpo_para_reinicio(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
        close_fds=True,
    )
    os._exit(0)


def baixar_e_substituir_launcher(url_download: str, sha256_esperado: str = "") -> None:
    """Fluxo completo (compatibilidade): baixa, valida e substitui o executável atual."""
    if not getattr(sys, "frozen", False):
        raise RuntimeError(
            "A auto-substituição só funciona no executável compilado (.exe)."
        )
    exe_atual = Path(sys.executable).resolve()
    if not _pasta_gravavel(exe_atual.parent):
        raise PermissionError(
            f"Sem permissão de escrita na pasta do aplicativo ({exe_atual.parent}). "
            "Execute como administrador ou mova o .exe para uma pasta do usuário."
        )
    tmp_exe = baixar_atualizacao(url_download, sha256_esperado)
    aplicar_atualizacao_launcher(tmp_exe)
