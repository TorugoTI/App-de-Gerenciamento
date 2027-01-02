from __future__ import annotations

import secrets
import string
import sys
from datetime import datetime, timezone
from pathlib import Path

from packaging import version
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core import sync_p2p
from core.atualizador import aplicar_atualizacao_launcher, baixar_atualizacao
from core.config import MODULOS_DISPONIVEIS, VERSAO_APP, obter_admin_email
from core.paths import caminho_banco
from core.sessao import Sessao
from core.sync_live import configurar_sync_ativo
from data.database import BancoDeDados
from ui.cadastro_central import TelaCadastroCentral
from ui.dashboard import TelaDashboard
from ui.estoque import TelaEstoque
from ui.financeiro import TelaFinanceiro
from ui.gerenciamento_cadastros import GerenciamentoCadastrosWidget
from ui.modulos.pessoal import ModuloPessoalWidget
from ui.modulos.pilates import ModuloPilatesWidget
from ui.modulos.psicanalise import ModuloPsicanaliseWidget
from ui.perfil import TelaPerfil
from ui.theme import (
    ajustar_janela_na_tela,
    alternar_tema,
    carregar_icone_app,
    carregar_pixmap_logo,
    cores_tema,
    envolver_em_scroll,
    obter_geometria_tela_disponivel,
    registrar_listener_tema,
    remover_listener_tema,
    rotulo_botao_tema,
)
from ui.util import RodarTarefa


class MenuPrincipalWindow(QMainWindow):
    sair_da_conta = pyqtSignal()
    sync_remoto_recebido = pyqtSignal(str)

    def __init__(self, sessao: Sessao | None = None, modo_demo: bool = False, backend_sync=None):
        super().__init__()
        self.sessao = sessao
        self.modo_demo = modo_demo
        self.backend_sync = backend_sync
        self.modulo_atual = sessao.modulo_ativo if sessao else "petshop"
        self.bancos_por_modulo: dict[str, BancoDeDados] = {}
        self.servidor_p2p: sync_p2p.ServidorSyncP2P | None = None
        self._tarefa_update: RodarTarefa | None = None
        self._indice_tela_atual = 0

        self.sync_remoto_recebido.connect(self._ao_receber_sync_remoto)
        registrar_listener_tema(self._ao_mudar_tema)

        self.setWindowTitle(f"App de Gerenciamento — v{VERSAO_APP}")
        self.setWindowIcon(carregar_icone_app())

        self.banco = self._obter_banco(self.modulo_atual)
        self._iniciar_servidor_p2p()

        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        self.layout_principal = QHBoxLayout(widget_central)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.criar_menu_lateral()

        self.area_conteudo = QStackedWidget()
        self.layout_principal.addWidget(self.area_conteudo, stretch=1)

        self.montar_telas_modulo()

        # Verifica o monitor disponível (descontando barra de tarefas e DPI) para não estourar telas menores
        ajustar_janela_na_tela(
            self,
            1240,
            740,
            min_w=820,
            min_h=520,
            maximizar_em_tela_pequena=True,
        )

    def _obter_banco(self, modulo: str) -> BancoDeDados:
        if modulo not in self.bancos_por_modulo:
            if self.modo_demo or self.sessao is None:
                self.bancos_por_modulo[modulo] = BancoDeDados(modo_demonstracao=True, modulo=modulo)
            else:
                self.bancos_por_modulo[modulo] = BancoDeDados(
                    caminho=caminho_banco(self.sessao.uid, modulo), modulo=modulo
                )
        return self.bancos_por_modulo[modulo]

    def _iniciar_servidor_p2p(self):
        if self.servidor_p2p:
            self.servidor_p2p.parar()
            self.servidor_p2p = None
        if self.sessao and not self.modo_demo:
            try:
                self.servidor_p2p = sync_p2p.ServidorSyncP2P(
                    uid=self.sessao.uid,
                    modulo=self.modulo_atual,
                    chave_cliente=self.sessao.perfil.chave,
                    obter_snapshot_fn=lambda: self.banco.exportar_snapshot(),
                    aplicar_snapshot_fn=self._receber_snapshot_p2p,
                )
                self.servidor_p2p.iniciar()
            except OSError:
                self.servidor_p2p = None

    def _receber_snapshot_p2p(self, dados: bytes):
        self.banco.restaurar_de_bytes(dados)
        self.recarregar_telas()

    def notificar_sync_remoto(self, modulo: str):
        """Thread-safe: chamado pelo BackendSyncEmbutido quando chegam dados do Expo."""
        self.sync_remoto_recebido.emit(modulo)

    def _ao_receber_sync_remoto(self, modulo: str):
        if modulo.lower() == self.modulo_atual.lower():
            self.recarregar_telas()

    def _criar_dashboard(self) -> TelaDashboard:
        perfil = getattr(self.sessao, "perfil", None)
        email = (
            getattr(self.sessao, "email", None)
            or getattr(perfil, "email", None)
            or ("demonstracao@local" if self.modo_demo else "usuario@local")
        )
        cargo = getattr(perfil, "cargo", None) or ("Demonstração" if self.modo_demo else "Usuário")
        return TelaDashboard(
            self.banco,
            email,
            cargo,
            VERSAO_APP,
            sessao=self.sessao,
        )

    def criar_menu_lateral(self):
        avail = obter_geometria_tela_disponivel(self)
        largura_sidebar = 215 if avail.width() <= 1366 else 248

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(largura_sidebar)
        layout_sidebar_externo = QVBoxLayout(self.sidebar)
        layout_sidebar_externo.setContentsMargins(0, 0, 0, 0)
        layout_sidebar_externo.setSpacing(0)

        # Envolve a barra lateral em scroll para nunca cortar botões em monitores mais baixos
        conteudo_sidebar = QWidget()
        conteudo_sidebar.setStyleSheet("background: transparent;")
        self.layout_sidebar = QVBoxLayout(conteudo_sidebar)
        self.layout_sidebar.setContentsMargins(12, 16, 12, 16)
        self.layout_sidebar.setSpacing(8)

        logo_pix = carregar_pixmap_logo(48)
        if logo_pix is not None:
            lbl_logo_img = QLabel()
            lbl_logo_img.setPixmap(logo_pix)
            lbl_logo_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.layout_sidebar.addWidget(lbl_logo_img)

        lbl_logo = QLabel("App de Gerenciamento")
        lbl_logo.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout_sidebar.addWidget(lbl_logo)

        badge_row = QHBoxLayout()
        badge_row.addStretch()
        lbl_ver = QLabel(f"v{VERSAO_APP}")
        lbl_ver.setObjectName("lblVersaoBadge")
        badge_row.addWidget(lbl_ver)
        badge_row.addStretch()
        self.layout_sidebar.addLayout(badge_row)

        self.cb_seletor_sistema = QComboBox()
        self._atualizar_opcoes_sistemas()
        self.cb_seletor_sistema.currentIndexChanged.connect(self._trocar_sistema)
        self.layout_sidebar.addWidget(self.cb_seletor_sistema)

        if self.modo_demo:
            lbl_demo = QLabel("MODO DEMONSTRAÇÃO\n(Troque de sistema acima)")
            lbl_demo.setObjectName("lblErro")
            lbl_demo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_demo.setWordWrap(True)
            self.layout_sidebar.addWidget(lbl_demo)
        elif self.sessao is not None:
            lbl_email = QLabel(self.sessao.email)
            lbl_email.setObjectName("lblMuted")
            lbl_email.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_email.setWordWrap(True)
            self.layout_sidebar.addWidget(lbl_email)

        self.layout_sidebar.addSpacing(6)

        self.container_botoes_nav = QVBoxLayout()
        self.container_botoes_nav.setSpacing(6)
        self.layout_sidebar.addLayout(self.container_botoes_nav)
        self.layout_sidebar.addStretch()

        self.btn_tema = QPushButton(rotulo_botao_tema())
        self.btn_tema.setStyleSheet(self.estilo_botao_menu(False))
        self.btn_tema.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tema.clicked.connect(self._alternar_tema)
        self.layout_sidebar.addWidget(self.btn_tema)

        self.btn_perfil = QPushButton("👤  Conta, Sistemas && Backup")
        self.btn_perfil.setStyleSheet(self.estilo_botao_menu(False))
        self.btn_perfil.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_perfil.clicked.connect(self._abrir_perfil)
        self.layout_sidebar.addWidget(self.btn_perfil)

        self.btn_atualizar = QPushButton("🔄  Verificar Atualizações")
        self.btn_atualizar.setStyleSheet(self.estilo_botao_menu(False))
        self.btn_atualizar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_atualizar.clicked.connect(self._verificar_atualizacoes)
        self.layout_sidebar.addWidget(self.btn_atualizar)

        self.btn_gerar_convite = None
        admin_email = obter_admin_email()
        if (
            self.sessao
            and not self.modo_demo
            and admin_email
            and (self.sessao.email or "").lower() == admin_email
        ):
            self.btn_gerar_convite = QPushButton("🎟️  Gerar Convites (Admin)")
            self.btn_gerar_convite.setStyleSheet(self.estilo_botao_menu(False))
            self.btn_gerar_convite.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_gerar_convite.clicked.connect(self._abrir_gerador_convites)
            self.layout_sidebar.addWidget(self.btn_gerar_convite)

        self.btn_sair_menu = QPushButton("🚪  Sair do Sistema")
        self.btn_sair_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sair_menu.clicked.connect(self.sair_da_conta.emit)
        self._estilizar_botao_sair()
        self.layout_sidebar.addWidget(self.btn_sair_menu)

        scroll_sidebar = envolver_em_scroll(conteudo_sidebar)
        scroll_sidebar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout_sidebar_externo.addWidget(scroll_sidebar)

        self.layout_principal.addWidget(self.sidebar)

    def _estilizar_botao_sair(self):
        c = cores_tema()
        self.btn_sair_menu.setStyleSheet(
            f"""
            QPushButton {{
                background-color: transparent;
                color: {c['danger']};
                font-weight: bold;
                font-size: 13px;
                text-align: left;
                padding: 10px 12px;
                border-radius: 6px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {c['sair_hover']};
            }}
            """
        )

    def _alternar_tema(self):
        alternar_tema()

    def _ao_mudar_tema(self, _tema: str):
        if hasattr(self, "btn_tema"):
            self.btn_tema.setText(rotulo_botao_tema())
            self.btn_tema.setStyleSheet(self.estilo_botao_menu(False))
        if hasattr(self, "btn_atualizar"):
            self.btn_atualizar.setStyleSheet(self.estilo_botao_menu(False))
        if getattr(self, "btn_gerar_convite", None) is not None:
            self.btn_gerar_convite.setStyleSheet(self.estilo_botao_menu(False))
        if hasattr(self, "btn_sair_menu"):
            self._estilizar_botao_sair()
        if hasattr(self, "botoes_nav"):
            eh_perfil = (
                hasattr(self, "tela_perfil_wrapper")
                and self.area_conteudo.currentWidget() is self.tela_perfil_wrapper
            )
            for i, btn in enumerate(self.botoes_nav):
                btn.setStyleSheet(self.estilo_botao_menu(not eh_perfil and i == self._indice_tela_atual))
            if hasattr(self, "btn_perfil"):
                self.btn_perfil.setStyleSheet(self.estilo_botao_menu(eh_perfil))

    def _atualizar_opcoes_sistemas(self):
        self.cb_seletor_sistema.blockSignals(True)
        self.cb_seletor_sistema.clear()
        if self.modo_demo or self.sessao is None:
            mods = list(MODULOS_DISPONIVEIS.keys())
        else:
            mods = self.sessao.perfil.modulos_habilitados
        for m in mods:
            self.cb_seletor_sistema.addItem(MODULOS_DISPONIVEIS.get(m, m), m)
        idx = self.cb_seletor_sistema.findData(self.modulo_atual)
        if idx >= 0:
            self.cb_seletor_sistema.setCurrentIndex(idx)
        self.cb_seletor_sistema.setVisible(len(mods) > 1 or self.modo_demo)
        self.cb_seletor_sistema.blockSignals(False)

    def _trocar_sistema(self):
        novo_mod = self.cb_seletor_sistema.currentData()
        if not novo_mod or novo_mod == self.modulo_atual:
            return
        self.modulo_atual = novo_mod
        self.banco = self._obter_banco(novo_mod)
        if self.sessao:
            self.sessao.modulo_ativo = novo_mod
            self.sessao.backup.modulo = novo_mod
            configurar_sync_ativo(self.sessao.firebase, self.sessao.uid, novo_mod)
            if self.backend_sync is not None:
                self.backend_sync.modulo = novo_mod
                self.backend_sync.db_path = str(caminho_banco(self.sessao.uid, novo_mod))
        self._iniciar_servidor_p2p()
        self.montar_telas_modulo()

    def montar_telas_modulo(self):
        while self.area_conteudo.count():
            w = self.area_conteudo.widget(0)
            self.area_conteudo.removeWidget(w)
            w.deleteLater()

        while self.container_botoes_nav.count():
            item = self.container_botoes_nav.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.botoes_nav: list[QPushButton] = []
        self._widgets_reais: list[QWidget] = []

        if self.modulo_atual == "petshop":
            self.tela_dashboard = self._criar_dashboard()
            self.tela_cadastros = TelaCadastroCentral(self.banco)
            self.tela_gerenciamento = GerenciamentoCadastrosWidget(self.banco)
            self.tela_estoque = TelaEstoque(self.banco)
            self.tela_financeiro = TelaFinanceiro(self.banco)

            telas = [
                ("🏠  Início && Agenda", self.tela_dashboard),
                ("➕  Novo Cadastro", self.tela_cadastros),
                ("📋  Gerenciar Cadastros", self.tela_gerenciamento),
                ("📦  Estoque && Produtos", self.tela_estoque),
                ("💰  Financeiro && Gastos", self.tela_financeiro),
            ]
        elif self.modulo_atual == "psicanalise":
            self.tela_mod = ModuloPsicanaliseWidget(self.banco, self.sessao)
            telas = [("🛋️  Clínica && Sessões", self.tela_mod)]
        elif self.modulo_atual == "pilates":
            self.tela_mod = ModuloPilatesWidget(self.banco, self.sessao)
            telas = [("🧘  Estúdio de Pilates", self.tela_mod)]
        elif self.modulo_atual == "pessoal":
            self.tela_mod = ModuloPessoalWidget(self.banco, self.sessao)
            telas = [("💼  Contador Pessoal", self.tela_mod)]
        else:
            self.tela_dashboard = self._criar_dashboard()
            telas = [("🏠  Início", self.tela_dashboard)]

        for idx, (rotulo, widget) in enumerate(telas):
            self._widgets_reais.append(widget)
            self.area_conteudo.addWidget(envolver_em_scroll(widget))
            btn = QPushButton(rotulo)
            btn.setStyleSheet(self.estilo_botao_menu(idx == 0))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, i=idx: self.mudar_tela(i))
            self.container_botoes_nav.addWidget(btn)
            self.botoes_nav.append(btn)

        self.tela_perfil = TelaPerfil(self.sessao, self.banco)
        if self.sessao is not None:
            self.tela_perfil.banco_restaurado.connect(self.recarregar_telas)
            self.tela_perfil.sair_solicitado.connect(self.sair_da_conta.emit)
            self.tela_perfil.modulos_atualizados.connect(self._atualizar_opcoes_sistemas)
        self.tela_perfil_wrapper = envolver_em_scroll(self.tela_perfil)
        self._widgets_reais.append(self.tela_perfil)
        self.area_conteudo.addWidget(self.tela_perfil_wrapper)

        self.mudar_tela(0)

    def _abrir_perfil(self):
        idx_perfil = self.area_conteudo.indexOf(self.tela_perfil_wrapper)
        if idx_perfil < 0:
            return
        self.area_conteudo.setCurrentIndex(idx_perfil)
        for btn in self.botoes_nav:
            btn.setStyleSheet(self.estilo_botao_menu(False))
        self.btn_perfil.setStyleSheet(self.estilo_botao_menu(True))

    def _abrir_gerador_convites(self):
        if not self.sessao or self.modo_demo:
            return
        dlg = DialogoGerarConviteAdmin(self.sessao.firebase, self)
        dlg.exec()

    def _verificar_atualizacoes(self):
        if self.sessao is None or self.modo_demo:
            QMessageBox.information(
                self,
                "Sistema",
                f"Versão atual: {VERSAO_APP}\nVerificação remota de atualização disponível em conta autenticada.",
            )
            return

        if not getattr(sys, "frozen", False):
            # Ainda permite checar versão publicada mesmo em modo dev
            pass

        try:
            dados = self.sessao.firebase.doc_get("app_config/versao")
            if not dados:
                QMessageBox.information(self, "Sistema", "Nenhuma informação de versão publicada.")
                return
            remota = str(dados.get("versao_recente", "")).lstrip("v").strip()
            if not remota or version.parse(remota) <= version.parse(str(VERSAO_APP).lstrip("v")):
                QMessageBox.information(
                    self, "Sistema", f"Você já está na versão mais recente ({VERSAO_APP})."
                )
                return

            url = str(dados.get("url_download", "")).strip()
            sha = str(dados.get("sha256", "")).strip()
            if not url:
                QMessageBox.warning(
                    self, "Atualização", "URL de download não configurada em app_config/versao."
                )
                return

            if not getattr(sys, "frozen", False):
                QMessageBox.information(
                    self,
                    "Nova versão disponível",
                    f"Versão {remota} disponível (atual: {VERSAO_APP}).\n\n"
                    "A substituição automática funciona apenas no executável compilado (.exe).",
                )
                return

            resp = QMessageBox.question(
                self,
                "Atualização disponível",
                f"Nova versão {remota} disponível (atual: {VERSAO_APP}).\n\n"
                "Deseja baixar e atualizar o aplicativo automaticamente agora?",
            )
            if resp != QMessageBox.StandardButton.Yes:
                return

            # Baixa e valida integridade (SHA-256 + cabeçalho PE) em background SEM fechar bancos antes
            self.btn_atualizar.setEnabled(False)
            self.btn_atualizar.setText("⏳ Baixando atualização...")
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)

            def _concluido(tmp_exe: Path):
                QApplication.restoreOverrideCursor()
                self.btn_atualizar.setText("🔄 Aplicando atualização...")
                # Só encerra conexões e threads DEPOIS que o download e o hash foram validados
                if self.backend_sync:
                    try:
                        self.backend_sync.parar()
                    except Exception:
                        pass
                if self.servidor_p2p:
                    self.servidor_p2p.parar()
                    self.servidor_p2p = None
                for b in self.bancos_por_modulo.values():
                    b.fechar_conexao()
                try:
                    aplicar_atualizacao_launcher(tmp_exe)
                except Exception as exc:
                    self.btn_atualizar.setEnabled(True)
                    self.btn_atualizar.setText("🔄  Verificar Atualizações")
                    QMessageBox.warning(self, "Atualização", f"Não foi possível aplicar: {exc}")

            def _falhou(exc: Exception):
                QApplication.restoreOverrideCursor()
                self.btn_atualizar.setEnabled(True)
                self.btn_atualizar.setText("🔄  Verificar Atualizações")
                QMessageBox.warning(self, "Atualização", f"Falha ao baixar atualização:\n{exc}")

            self._tarefa_update = RodarTarefa(lambda: baixar_atualizacao(url, sha), self)
            self._tarefa_update.concluido.connect(_concluido)
            self._tarefa_update.falhou.connect(_falhou)
            self._tarefa_update.start()
        except Exception as e:
            QMessageBox.warning(self, "Atualização", f"Não foi possível verificar atualizações: {e}")

    def estilo_botao_menu(self, ativo: bool) -> str:
        c = cores_tema()
        if ativo:
            return f"""
                QPushButton {{
                    background-color: {c['accent']};
                    color: {c['text_on_accent']};
                    font-weight: bold;
                    font-size: 13px;
                    text-align: left;
                    padding: 10px 12px;
                    border-radius: 6px;
                    border: none;
                }}
            """
        return f"""
            QPushButton {{
                background-color: transparent;
                color: {c['text']};
                font-size: 13px;
                font-weight: normal;
                text-align: left;
                padding: 10px 12px;
                border-radius: 6px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {c['nav_hover']};
            }}
        """

    def _widget_real_atual(self) -> QWidget | None:
        idx = self.area_conteudo.currentIndex()
        if 0 <= idx < len(self._widgets_reais):
            return self._widgets_reais[idx]
        return self.area_conteudo.currentWidget()

    def mudar_tela(self, indice: int):
        self._indice_tela_atual = indice
        self.area_conteudo.setCurrentIndex(indice)
        for i, btn in enumerate(self.botoes_nav):
            btn.setStyleSheet(self.estilo_botao_menu(i == indice))
        if hasattr(self, "btn_perfil"):
            eh_perfil = self.area_conteudo.widget(indice) is self.tela_perfil_wrapper
            self.btn_perfil.setStyleSheet(self.estilo_botao_menu(eh_perfil))

        atual = self._widget_real_atual()
        if hasattr(atual, "recarregar_tudo"):
            atual.recarregar_tudo()
        if hasattr(atual, "atualizar_dados_dashboard"):
            atual.atualizar_dados_dashboard()
        if hasattr(atual, "carregar_combos"):
            atual.carregar_combos()
        if hasattr(atual, "carregar_servicos_lista"):
            atual.carregar_servicos_lista()
        if hasattr(atual, "atualizar_dados_financeiros"):
            atual.atualizar_dados_financeiros()
        if hasattr(atual, "atualizar_financeiro"):
            atual.atualizar_financeiro()
        if hasattr(atual, "atualizar_tabela_estoque"):
            atual.atualizar_tabela_estoque()
        if hasattr(atual, "carregar_produtos"):
            atual.carregar_produtos()

    def recarregar_telas(self):
        atual = self._widget_real_atual()
        if hasattr(atual, "recarregar_tudo"):
            atual.recarregar_tudo()
        elif hasattr(self, "tela_dashboard"):
            self.tela_dashboard.atualizar_dados_dashboard()
            if hasattr(self, "tela_gerenciamento"):
                self.tela_gerenciamento.recarregar_tudo()
            if hasattr(self, "tela_estoque"):
                self.tela_estoque.atualizar_tabela_estoque()
            if hasattr(self, "tela_financeiro"):
                self.tela_financeiro.atualizar_dados_financeiros()

    def closeEvent(self, event):
        remover_listener_tema(self._ao_mudar_tema)
        if self.servidor_p2p:
            self.servidor_p2p.parar()
        for b in self.bancos_por_modulo.values():
            b.fechar_conexao()
        super().closeEvent(event)


_ALFABETO_CONVITE = "".join(c for c in string.ascii_uppercase + string.digits if c not in "O0I1L")


class DialogoGerarConviteAdmin(QDialog):
    def __init__(self, fb, parent=None):
        super().__init__(parent)
        self.fb = fb
        self.setWindowTitle("Gerar Código de Convite (Admin)")
        self._montar()
        ajustar_janela_na_tela(self, 450, 320, min_w=350, min_h=260)

    def _montar(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(10)

        form = QFormLayout()
        self.cb_plano = QComboBox()
        self.cb_plano.addItem("Plano Especial / Multi-Sistemas", "multi")
        self.cb_plano.addItem("Plano Individual (1 Sistema)", "simples")
        self.cb_plano.currentIndexChanged.connect(self._ao_mudar_plano)

        self.cb_modulo = QComboBox()
        for k, nome in MODULOS_DISPONIVEIS.items():
            self.cb_modulo.addItem(nome, k)

        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, len(MODULOS_DISPONIVEIS))
        self.spin_max.setValue(len(MODULOS_DISPONIVEIS))

        self.txt_nota = QLineEdit()
        self.txt_nota.setPlaceholderText("Ex: Cliente / Conta Admin")

        form.addRow("Plano:", self.cb_plano)
        form.addRow("Módulo inicial:", self.cb_modulo)
        form.addRow("Máx. sistemas:", self.spin_max)
        form.addRow("Observação:", self.txt_nota)
        lay.addLayout(form)

        self.chk_copiar = QCheckBox("Copiar código automaticamente")
        self.chk_copiar.setChecked(True)
        lay.addWidget(self.chk_copiar)

        self.txt_codigo_gerado = QLineEdit()
        self.txt_codigo_gerado.setReadOnly(True)
        self.txt_codigo_gerado.setPlaceholderText("Código gerado aparecerá aqui")
        lay.addWidget(self.txt_codigo_gerado)

        btn_gerar = QPushButton("Gerar e Salvar no Firestore")
        btn_gerar.setObjectName("btnAccent")
        btn_gerar.clicked.connect(self._gerar)
        lay.addWidget(btn_gerar)
        self._ao_mudar_plano()

    def _ao_mudar_plano(self):
        eh_multi = self.cb_plano.currentData() == "multi"
        self.spin_max.setEnabled(eh_multi)
        self.spin_max.setValue(len(MODULOS_DISPONIVEIS) if eh_multi else 1)
        self.cb_modulo.setEnabled(not eh_multi)

    def _gerar(self):
        bruto = "".join(secrets.choice(_ALFABETO_CONVITE) for _ in range(16))
        formatado = "-".join(bruto[i : i + 4] for i in range(0, 16, 4))
        plano = self.cb_plano.currentData()
        max_s = self.spin_max.value() if plano == "multi" else 1
        modulo = "multi" if plano == "multi" else self.cb_modulo.currentData()

        try:
            self.fb.doc_set(
                f"convites/{bruto}",
                {
                    "usado": False,
                    "plano": plano,
                    "modulo": modulo,
                    "max_sistemas": max_s,
                    "modulos_permitidos": list(MODULOS_DISPONIVEIS.keys()),
                    "nota": self.txt_nota.text().strip(),
                    "criado_em": datetime.now(timezone.utc).isoformat(),
                },
            )
        except Exception as e:
            QMessageBox.warning(self, "Erro", f"Não foi possível salvar o convite: {e}")
            return

        self.txt_codigo_gerado.setText(formatado)
        if self.chk_copiar.isChecked():
            QApplication.clipboard().setText(formatado)
        QMessageBox.information(self, "Convite criado", f"Código gerado: {formatado}")
