import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

from core import atualizador
from ui import theme


class TestAtualizadorLauncher(unittest.TestCase):
    def test_validar_executavel_rejeita_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "falso.exe"
            arq.write_bytes(b"<html><body>Erro 404</body></html>" * 100)
            with self.assertRaises(ValueError):
                atualizador.validar_executavel_baixado(arq)

    def test_validar_executavel_pe_e_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "valido.exe"
            conteudo = b"MZ" + (b"\x90" * 4096)
            arq.write_bytes(conteudo)
            sha_ok = hashlib.sha256(conteudo).hexdigest()

            obtido = atualizador.validar_executavel_baixado(arq, sha_ok.upper())
            self.assertEqual(obtido, sha_ok)

            with self.assertRaises(ValueError):
                atualizador.validar_executavel_baixado(arq, "0" * 64)

    def test_script_ps1_e_substituicao_real_windows(self):
        import subprocess
        import time

        with tempfile.TemporaryDirectory() as tmp_root:
            base = Path(tmp_root)
            pasta_destino = base / "Usuários João"
            pasta_destino.mkdir(parents=True)
            exe_alvo = pasta_destino / "AppDeGerenciamento.exe"
            exe_alvo.write_bytes(b"MZ_VERSAO_ANTIGA_" + b"A" * 2048)

            pasta_upd = base / "upd_tmp"
            pasta_upd.mkdir(parents=True)
            exe_novo = pasta_upd / "AppDeGerenciamento.new.exe"
            conteudo_novo = b"MZ_VERSAO_NOVA_2_1_0_" + b"B" * 2048
            exe_novo.write_bytes(conteudo_novo)

            ps1 = atualizador.gerar_script_ps1_atualizacao(
                pid_atual=0,
                pid_pai=0,
                tmp_exe=exe_novo,
                exe_atual=exe_alvo,
                temp_dir=pasta_upd,
                reiniciar=False,
            )
            self.assertIn("WaitForExit", ps1)
            self.assertNotIn("find ", ps1)
            self.assertNotIn("timeout /t", ps1)

            ps1_path = pasta_upd / "apply_update.ps1"
            ps1_path.write_text(ps1, encoding="utf-8-sig", newline="\r\n")

            if sys.platform.startswith("win"):
                proc = subprocess.run(
                    [
                        atualizador._caminho_powershell(),
                        "-NoProfile",
                        "-NonInteractive",
                        "-ExecutionPolicy",
                        "Bypass",
                        "-WindowStyle",
                        "Hidden",
                        "-File",
                        str(ps1_path),
                    ],
                    cwd=str(base),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=20,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0)
                time.sleep(0.2)
                self.assertEqual(exe_alvo.read_bytes(), conteudo_novo)
                self.assertFalse(pasta_upd.exists())

    def test_ambiente_limpo_remove_variaveis_pyinstaller_mei(self):
        mei = r"C:\Users\Victor\AppData\Local\Temp\_MEI000062c42"
        env_sujo = {
            "SystemRoot": r"C:\Windows",
            "TEMP": r"C:\Users\Victor\AppData\Local\Temp",
            "_PYI_APPLICATION_HOME_DIR": mei,
            "_PYI_ARCHIVE_FILE": r"C:\Users\Victor\Desktop\AppDeGerenciamento.exe",
            "_PYI_PARENT_PROCESS_LEVEL": "1",
            "_MEIPASS2": mei,
            "QT_PLUGIN_PATH": mei + r"\PyQt6\Qt6\plugins",
            "PATH": mei + r";C:\Windows\System32;C:\Windows",
        }
        limpo = atualizador._ambiente_limpo_para_reinicio(env_sujo, meipass=mei)
        self.assertEqual(limpo["SystemRoot"], r"C:\Windows")
        self.assertEqual(limpo["TEMP"], r"C:\Users\Victor\AppData\Local\Temp")
        self.assertNotIn("_PYI_APPLICATION_HOME_DIR", limpo)
        self.assertNotIn("_PYI_ARCHIVE_FILE", limpo)
        self.assertNotIn("_PYI_PARENT_PROCESS_LEVEL", limpo)
        self.assertNotIn("_MEIPASS2", limpo)
        self.assertNotIn("QT_PLUGIN_PATH", limpo)
        self.assertNotIn("_MEI000062c42", limpo["PATH"])
        self.assertIn(r"C:\Windows\System32", limpo["PATH"])

    def test_aplicar_em_modo_dev_retorna_erro_claro(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "ok.exe"
            arq.write_bytes(b"MZ" + b"\x00" * 2048)
            if not getattr(sys, "frozen", False):
                with self.assertRaises(RuntimeError):
                    atualizador.aplicar_atualizacao_launcher(arq)


class TestTemaETela(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.prev_dir = os.environ.get("PSC_DATA_DIR")
        os.environ["PSC_DATA_DIR"] = self.tmp.name

    def tearDown(self):
        if self.prev_dir is None:
            os.environ.pop("PSC_DATA_DIR", None)
        else:
            os.environ["PSC_DATA_DIR"] = self.prev_dir
        self.tmp.cleanup()

    def test_calculo_geometria_monitores_menores(self):
        # Monitor notebook 1366x768 (available ~ 1366x720 com barra de tarefas)
        w, h, pequena = theme.calcular_geometria_segura(1366, 720, 1240, 740)
        self.assertLessEqual(w, 1366)
        self.assertLessEqual(h, 648)
        self.assertTrue(pequena)

        # Monitor 1280x720 com escala 125% (available ~ 1024x540)
        w2, h2, pequena2 = theme.calcular_geometria_segura(1024, 540, 1240, 740)
        self.assertLessEqual(w2, int(1024 * 0.94))
        self.assertLessEqual(h2, int(540 * 0.90))
        self.assertTrue(pequena2)

        # Monitor Full HD 1920x1040 -> não força maximizar
        w3, h3, pequena3 = theme.calcular_geometria_segura(1920, 1040, 1240, 740)
        self.assertEqual((w3, h3), (1240, 740))
        self.assertFalse(pequena3)

    def test_persistencia_e_contraste_temas_claro_escuro(self):
        theme.salvar_tema("escuro")
        self.assertEqual(theme.carregar_tema_salvo(), "escuro")

        theme.salvar_tema("claro")
        self.assertEqual(theme.carregar_tema_salvo(), "claro")

        qss_claro = theme.construir_qss_global("claro")
        qss_escuro = theme.construir_qss_global("escuro")
        self.assertIn("#0F172A", qss_claro)
        self.assertIn("#F8FAFC", qss_escuro)
        self.assertIn("QTableWidget", qss_claro)
        self.assertIn("QMessageBox", qss_escuro)

    def test_smoke_ui_offscreen_claro_e_escuro(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication
        from ui.login import TelaLogin
        from ui.menu import MenuPrincipalWindow

        app = QApplication.instance() or QApplication([])
        self.assertEqual(theme.aplicar_tema(app, "claro", salvar=True), "claro")

        login = TelaLogin(servico_conta=None)
        self.assertLessEqual(login.height(), 768)
        login.close()

        win = MenuPrincipalWindow(modo_demo=True)
        # Alterna para modo escuro e volta para claro sem erro
        self.assertEqual(theme.alternar_tema(app), "escuro")
        self.assertIn("Claro", win.btn_tema.text())
        self.assertEqual(theme.alternar_tema(app), "claro")
        self.assertIn("Escuro", win.btn_tema.text())

        # Testa troca por todos os 4 módulos no modo demo
        for idx in range(win.cb_seletor_sistema.count()):
            win.cb_seletor_sistema.setCurrentIndex(idx)
        win.close()


if __name__ == "__main__":
    unittest.main()
