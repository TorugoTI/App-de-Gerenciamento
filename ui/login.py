from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core import crypto
from core.config import VERSAO_APP
from core.contas import ChaveIndisponivel, PerfilUsuario, SemLicenca, ServicoConta
from core.firebase_rest import ErroFirebase
from core.sessao_local import carregar_email_sessao, salvar_email_sessao
from ui.components import BotaoPrincipal
from ui.recuperar_senha import JanelaRecuperacao
from ui.registro import TelaRegistro
from ui.theme import (
    ajustar_janela_na_tela,
    alternar_tema,
    carregar_pixmap_logo,
    envolver_em_scroll,
    rotulo_botao_tema,
)
from ui.util import RodarTarefa


class TelaLogin(QDialog):
    autenticado = pyqtSignal(object)  # PerfilUsuario | None (modo demo)

    def __init__(self, servico_conta: ServicoConta | None, erro_config: str | None = None, parent=None):
        super().__init__(parent)
        self.servico = servico_conta
        self.erro_config = erro_config
        self._tarefa: RodarTarefa | None = None
        self.setWindowTitle(f"App de Gerenciamento — v{VERSAO_APP}")
        self._montar()
        ajustar_janela_na_tela(self, 450, 560, min_w=350, min_h=430)

    def _montar(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        conteudo = QWidget()
        lay = QVBoxLayout(conteudo)
        lay.setContentsMargins(32, 22, 32, 24)
        lay.setSpacing(12)

        topo_tema = QHBoxLayout()
        topo_tema.addStretch()
        self.btn_tema = QPushButton(rotulo_botao_tema())
        self.btn_tema.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tema.clicked.connect(self._alternar_tema)
        topo_tema.addWidget(self.btn_tema)
        lay.addLayout(topo_tema)

        logo_pix = carregar_pixmap_logo(76)
        if logo_pix is not None:
            lbl_logo_img = QLabel()
            lbl_logo_img.setPixmap(logo_pix)
            lbl_logo_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(lbl_logo_img)

        titulo = QLabel("App de Gerenciamento")
        titulo.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titulo)

        sub_row = QHBoxLayout()
        sub_row.addStretch()
        lbl_versao = QLabel(f"Gestão Multi-Negócios  •  v{VERSAO_APP}")
        lbl_versao.setObjectName("lblVersaoBadge")
        lbl_versao.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_row.addWidget(lbl_versao)
        sub_row.addStretch()
        lay.addLayout(sub_row)

        self.txt_email = QLineEdit()
        self.txt_email.setPlaceholderText("E-mail")

        self.txt_senha = QLineEdit()
        self.txt_senha.setPlaceholderText("Senha")
        self.txt_senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_senha.returnPressed.connect(self._entrar)

        lay.addWidget(self.txt_email)
        lay.addWidget(self.txt_senha)

        sessao = carregar_email_sessao()
        if sessao.get("email"):
            self.txt_email.setText(sessao["email"])
            self.txt_senha.setFocus()

        self.lbl_erro = QLabel(self.erro_config or "")
        self.lbl_erro.setObjectName("lblErro")
        self.lbl_erro.setWordWrap(True)
        lay.addWidget(self.lbl_erro)

        self.btn_entrar = BotaoPrincipal("Entrar")
        self.btn_entrar.setObjectName("btnAccent")
        self.btn_entrar.clicked.connect(self._entrar)
        self.btn_entrar.setEnabled(self.servico is not None)
        lay.addWidget(self.btn_entrar)

        links = QHBoxLayout()
        btn_criar = QPushButton("Tenho um código de convite")
        btn_criar.setObjectName("btnLink")
        btn_criar.setFlat(True)
        btn_criar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_criar.clicked.connect(self._abrir_registro)
        btn_criar.setEnabled(self.servico is not None)

        btn_esqueci = QPushButton("Esqueci minha senha")
        btn_esqueci.setObjectName("btnLink")
        btn_esqueci.setFlat(True)
        btn_esqueci.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_esqueci.clicked.connect(self._esqueci_senha)
        btn_esqueci.setEnabled(self.servico is not None)

        links.addWidget(btn_criar)
        links.addStretch()
        links.addWidget(btn_esqueci)
        lay.addLayout(links)

        btn_demo = QPushButton("Entrar em Modo Demonstração (todos os sistemas)")
        btn_demo.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_demo.clicked.connect(self._entrar_demo)
        lay.addWidget(btn_demo)
        lay.addStretch()

        root.addWidget(envolver_em_scroll(conteudo))

    def _alternar_tema(self):
        alternar_tema()
        self.btn_tema.setText(rotulo_botao_tema())

    def _entrar(self):
        self.lbl_erro.setText("")
        email = self.txt_email.text().strip()
        senha = self.txt_senha.text()
        if not email or not senha:
            self.lbl_erro.setText("Informe e-mail e senha.")
            return
        self.btn_entrar.setEnabled(False)
        self.btn_entrar.setText("Entrando...")
        self._tarefa = RodarTarefa(lambda: self.servico.entrar(email, senha), self)
        self._tarefa.concluido.connect(self._entrou)
        self._tarefa.falhou.connect(self._falhou)
        self._tarefa.start()

    def _entrou(self, perfil: PerfilUsuario):
        self.btn_entrar.setEnabled(True)
        self.btn_entrar.setText("Entrar")
        refresh_token = (
            getattr(perfil, "refresh_token", None)
            or getattr(getattr(self.servico, "fb", None), "refresh_token", None)
        )
        salvar_email_sessao(perfil.email, refresh_token=refresh_token, lembrar_sessao=True)
        self.autenticado.emit(perfil)
        self.accept()

    def _falhou(self, err: Exception):
        self.btn_entrar.setEnabled(True)
        self.btn_entrar.setText("Entrar")
        if isinstance(err, ChaveIndisponivel):
            self._recuperar_chave(err.uid)
        elif isinstance(err, (SemLicenca, ErroFirebase)):
            self.lbl_erro.setText(str(err))
        else:
            QMessageBox.critical(self, "Erro", f"Falha ao conectar:\n{err}")

    def _recuperar_chave(self, uid: str):
        resp = QMessageBox.question(
            self,
            "Chave de Criptografia Necessária",
            "Sua senha foi redefinida ou você está em um novo aparelho.\n"
            "Deseja selecionar seu Arquivo de Chave (.json) agora?\n"
            "(Clique em 'Não' para digitar o código de recuperação manualmente.)",
        )
        origem = ""
        if resp == QMessageBox.StandardButton.Yes:
            arq, _ = QFileDialog.getOpenFileName(
                self, "Selecionar Arquivo de Chave", "", "Arquivo de Chave (*.json *.txt)"
            )
            if not arq:
                return
            origem = arq
        else:
            codigo, ok = QInputDialog.getText(
                self,
                "Código de recuperação",
                "Digite seu código de recuperação exclusivo:",
            )
            if not ok or not codigo.strip():
                return
            origem = codigo.strip()

        try:
            chave = self.servico.recuperar_chave(uid, origem, self.txt_senha.text())
        except (crypto.ErroCripto, ErroFirebase, OSError) as e:
            self.lbl_erro.setText(str(e))
            return
        self.autenticado.emit(
            PerfilUsuario(uid=uid, email=self.txt_email.text().strip(), modulo="petshop", chave=chave)
        )
        self.accept()

    def _abrir_registro(self):
        dlg = TelaRegistro(self.servico, self)
        dlg.registrado.connect(self._entrou)
        dlg.exec()

    def _esqueci_senha(self):
        JanelaRecuperacao(self.servico.fb, self.txt_email.text().strip(), self).exec()

    def _entrar_demo(self):
        self.autenticado.emit(None)
        self.accept()
