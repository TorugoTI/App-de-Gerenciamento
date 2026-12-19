from __future__ import annotations
from core.atualizador import baixar_e_substituir_launcher
import secrets
import string
from datetime import datetime, timezone
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from packaging import version
from PyQt6.QtWidgets import QApplication

from core import sync_p2p
from core.config import MODULOS_DISPONIVEIS, VERSAO_APP
from core.paths import caminho_banco
from core.sessao import Sessao
from data.database import BancoDeDados
from ui.cadastro_central import TelaCadastroCentral
from ui.components import COR_BEGE_FUNDO, COR_TEXTO_ESCURO
from ui.dashboard import TelaDashboard
from ui.estoque import TelaEstoque
from ui.financeiro import TelaFinanceiro
from ui.gerenciamento_cadastros import GerenciamentoCadastrosWidget
from ui.modulos.pessoal import ModuloPessoalWidget
from ui.modulos.pilates import ModuloPilatesWidget
from ui.modulos.psicanalise import ModuloPsicanaliseWidget
from ui.perfil import TelaPerfil


class MenuPrincipalWindow(QMainWindow):
    sair_da_conta = pyqtSignal()

    def __init__(self, sessao: Sessao | None = None, modo_demo: bool = False):
        super().__init__()
        self.sessao = sessao
        self.modo_demo = modo_demo
        self.modulo_atual = sessao.modulo_ativo if sessao else "petshop"
        self.bancos_por_modulo: dict[str, BancoDeDados] = {}
        self.servidor_p2p: sync_p2p.ServidorSyncP2P | None = None

        self.setWindowTitle("Sistema de Gestão Multi-Negócios")
        self.resize(1240, 740)
        self.setStyleSheet(f"background-color: {COR_BEGE_FUNDO};")

        self.banco = self._obter_banco(self.modulo_atual)
        self._iniciar_servidor_p2p()

        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        self.layout_principal = QHBoxLayout(widget_central)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.criar_menu_lateral()

        self.area_conteudo = QStackedWidget()
        self.layout_principal.addWidget(self.area_conteudo)

        self.montar_telas_modulo()

    def _obter_banco(self, modulo: str) -> BancoDeDados:
        if modulo not in self.bancos_por_modulo:
            if self.modo_demo or self.sessao is None:
                self.bancos_por_modulo[modulo] = BancoDeDados(modo_demonstracao=True, modulo=modulo)
            else:
                self.bancos_por_modulo[modulo] = BancoDeDados(caminho=caminho_banco(self.sessao.uid, modulo), modulo=modulo)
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

    def _criar_dashboard(self) -> TelaDashboard:
        perfil = getattr(self.sessao, "perfil", None)
        email = (
            getattr(self.sessao, "email", None)
            or getattr(perfil, "email", None)
            or ("demonstracao@local" if self.modo_demo else "usuario@local")
        )
        cargo = (
            getattr(perfil, "cargo", None)
            or ("Demonstração" if self.modo_demo else "Usuário")
        )
        return TelaDashboard(
            self.banco,
            email,
            cargo,
            VERSAO_APP,
            sessao=self.sessao,
        )

    def criar_menu_lateral(self):
        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(250)
        self.sidebar.setStyleSheet(f"background-color: {COR_BEGE_FUNDO}; border-right: 1px solid #D1C7BD;")
        self.layout_sidebar = QVBoxLayout(self.sidebar)
        self.layout_sidebar.setContentsMargins(15, 22, 15, 22)
        self.layout_sidebar.setSpacing(10)

        lbl_logo = QLabel("GESTÃO MULTI")
        lbl_logo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        lbl_logo.setStyleSheet(f"color: {COR_TEXTO_ESCURO}; border: none;")
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout_sidebar.addWidget(lbl_logo)

        self.cb_seletor_sistema = QComboBox()
        self.cb_seletor_sistema.setStyleSheet(
            "background: white; color: #3A3530; font-weight: bold; padding: 7px; border: 1px solid #8CA485; border-radius: 6px;"
        )
        self._atualizar_opcoes_sistemas()
        self.cb_seletor_sistema.currentIndexChanged.connect(self._trocar_sistema)
        self.layout_sidebar.addWidget(self.cb_seletor_sistema)

        if self.modo_demo:
            lbl_demo = QLabel("MODO DEMONSTRAÇÃO(Troque de sistema acima)")
            lbl_demo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_demo.setStyleSheet("color: #BA3C2A; font-weight: bold; font-size: 10px; border: none;")
            self.layout_sidebar.addWidget(lbl_demo)
        elif self.sessao is not None:
            lbl_email = QLabel(self.sessao.email)
            lbl_email.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_email.setStyleSheet("color: #5C534E; font-size: 10px; border: none;")
            self.layout_sidebar.addWidget(lbl_email)

        self.layout_sidebar.addSpacing(10)

        self.container_botoes_nav = QVBoxLayout()
        self.container_botoes_nav.setSpacing(8)
        self.layout_sidebar.addLayout(self.container_botoes_nav)
        self.layout_sidebar.addStretch()

        self.btn_perfil = QPushButton("👤  Conta, Sistemas & Backup")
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
        if self.sessao and not self.modo_demo and (self.sessao.email or "").lower() == "victor.ti.pereira@gmail.com":
            self.btn_gerar_convite = QPushButton("🎟️  Gerar Convites (Admin)")
            self.btn_gerar_convite.setStyleSheet(self.estilo_botao_menu(False))
            self.btn_gerar_convite.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_gerar_convite.clicked.connect(self._abrir_gerador_convites)
            self.layout_sidebar.addWidget(self.btn_gerar_convite)

        self.btn_sair_menu = QPushButton("🚪  Sair do Sistema")
        self.btn_sair_menu.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                color: #BA3C2A;
                font-weight: bold;
                font-size: 13px;
                text-align: left;
                padding: 12px 15px;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background-color: #F5E6E3;
            }
            """
        )
        self.btn_sair_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sair_menu.clicked.connect(self.sair_da_conta.emit)
        self.layout_sidebar.addWidget(self.btn_sair_menu)

        self.layout_principal.addWidget(self.sidebar)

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

        if self.modulo_atual == "petshop":
            self.tela_dashboard = self._criar_dashboard()
            self.tela_cadastros = TelaCadastroCentral(self.banco)
            self.tela_gerenciamento = GerenciamentoCadastrosWidget(self.banco)
            self.tela_estoque = TelaEstoque(self.banco)
            self.tela_financeiro = TelaFinanceiro(self.banco)

            telas = [
                ("🏠  Início & Agenda", self.tela_dashboard),
                ("➕  Novo Cadastro", self.tela_cadastros),
                ("📋  Gerenciar Cadastros", self.tela_gerenciamento),
                ("📦  Estoque & Produtos", self.tela_estoque),
                ("💰  Financeiro & Gastos", self.tela_financeiro),
            ]
        elif self.modulo_atual == "psicanalise":
            self.tela_mod = ModuloPsicanaliseWidget(self.banco, self.sessao)
            telas = [("🛋️  Clínica & Sessões", self.tela_mod)]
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
            self.area_conteudo.addWidget(widget)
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
        self.area_conteudo.addWidget(self.tela_perfil)

        self.mudar_tela(0)

    def _abrir_perfil(self):
        idx_perfil = self.area_conteudo.indexOf(self.tela_perfil)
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
        try:
            dados = self.sessao.firebase.doc_get("app_config/versao")
            if not dados:
                QMessageBox.information(self, "Sistema", "Nenhuma informação de versão publicada.")
                return
            remota = str(dados.get("versao_recente", "")).lstrip("v")
            if version.parse(remota) <= version.parse(str(VERSAO_APP).lstrip("v")):
                QMessageBox.information(self, "Sistema", f"Você já está na versão mais recente ({VERSAO_APP}).")
                return

            url = str(dados.get("url_download", "")).strip()
            sha = str(dados.get("sha256", "")).strip()
            if not url:
                QMessageBox.warning(self, "Atualização", "URL de download não configurada em app_config/versao.")
                return

            resp = QMessageBox.question(
                self,
                "Atualização disponível",
                f"Nova versão {remota} disponível (atual: {VERSAO_APP}).\n\nDeseja baixar e substituir o aplicativo agora?",
            )
            if resp != QMessageBox.StandardButton.Yes:
                return

            if self.servidor_p2p:
                self.servidor_p2p.parar()
                self.servidor_p2p = None
            for b in self.bancos_por_modulo.values():
                b.fechar_conexao()

            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                baixar_e_substituir_launcher(url, sha)
            finally:
                QApplication.restoreOverrideCursor()
        except SystemExit:
            raise
        except Exception as e:
            QMessageBox.warning(self, "Atualização", f"Não foi possível atualizar: {e}")

    def estilo_botao_menu(self, ativo: bool) -> str:
        if ativo:
            return f"""
                QPushButton {{
                    background-color: #8CA485;
                    color: {COR_TEXTO_ESCURO};
                    font-weight: bold;
                    font-size: 13px;
                    text-align: left;
                    padding: 12px 15px;
                    border-radius: 6px;
                    border: none;
                }}
            """
        return f"""
            QPushButton {{
                background-color: transparent;
                color: {COR_TEXTO_ESCURO};
                font-size: 13px;
                text-align: left;
                padding: 12px 15px;
                border-radius: 6px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #DFD7CE;
            }}
        """

    def mudar_tela(self, indice: int):
        self.area_conteudo.setCurrentIndex(indice)
        for i, btn in enumerate(self.botoes_nav):
            btn.setStyleSheet(self.estilo_botao_menu(i == indice))
        if hasattr(self, "btn_perfil"):
            eh_perfil = self.area_conteudo.widget(indice) is self.tela_perfil
            self.btn_perfil.setStyleSheet(self.estilo_botao_menu(eh_perfil))

        atual = self.area_conteudo.currentWidget()
        if hasattr(atual, "recarregar_tudo"):
            atual.recarregar_tudo()
        if hasattr(atual, "atualizar_dados_dashboard"):
            atual.atualizar_dados_dashboard()
        if hasattr(atual, "carregar_combos"):
            atual.carregar_combos()
        if hasattr(atual, "carregar_servicos_lista"):
            atual.carregar_servicos_lista()
        if hasattr(atual, "atualizar_financeiro"):
            atual.atualizar_financeiro()
        if hasattr(atual, "carregar_produtos"):
            atual.carregar_produtos()

    def recarregar_telas(self):
        atual = self.area_conteudo.currentWidget()
        if hasattr(atual, "recarregar_tudo"):
            atual.recarregar_tudo()
        elif hasattr(self, "tela_dashboard"):
            self.tela_dashboard.atualizar_dados_dashboard()
            self.tela_gerenciamento.recarregar_tudo()
            self.tela_estoque.carregar_produtos()
            self.tela_financeiro.atualizar_financeiro()

    def closeEvent(self, event):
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
        self.resize(440, 290)
        self.setStyleSheet(f"background-color: {COR_BEGE_FUNDO}; color: {COR_TEXTO_ESCURO};")
        self._montar()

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
        formatado = "-".join(bruto[i:i + 4] for i in range(0, 16, 4))
        plano = self.cb_plano.currentData()
        max_s = self.spin_max.value() if plano == "multi" else 1
        modulo = "multi" if plano == "multi" else self.cb_modulo.currentData()

        try:
            self.fb.doc_set(f"convites/{bruto}", {
                "usado": False,
                "plano": plano,
                "modulo": modulo,
                "max_sistemas": max_s,
                "modulos_permitidos": list(MODULOS_DISPONIVEIS.keys()),
                "nota": self.txt_nota.text().strip(),
                "criado_em": datetime.now(timezone.utc).isoformat(),
            })
        except Exception as e:
            QMessageBox.warning(self, "Erro", f"Não foi possível salvar o convite: {e}")
            return

        self.txt_codigo_gerado.setText(formatado)
        if self.chk_copiar.isChecked():
            QApplication.clipboard().setText(formatado)
        QMessageBox.information(self, "Convite criado", f"Código gerado: {formatado}")
