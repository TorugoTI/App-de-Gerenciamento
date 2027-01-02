import logging
import os
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from core import keystore
from core.backup import ServicoBackup
from core.config import ConfigAusente, VERSAO_APP, carregar_config
from core.contas import PerfilUsuario, ServicoConta
from core.firebase_rest import FirebaseClient
from core.paths import bancos_legados, caminho_banco, pasta_backups_locais
from core.sessao import Sessao, backup_vencido, marcar_backup_feito
from data.database import BancoDeDados
from ui.codigo_recuperacao import DialogoCodigoRecuperacao
from ui.login import TelaLogin
from ui.menu import MenuPrincipalWindow
from ui.theme import aplicar_tema, carregar_icone_app
from backend_sync import BackendSyncEmbutido
from core.sync_live import configurar_sync_ativo, limpar_sync_ativo
from ui.util import RodarTarefa

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)


def _migrar_banco_legado(uid: str, modulo: str) -> None:
    if modulo != "petshop":
        return
    destino = caminho_banco(uid, modulo)
    if destino.exists():
        return
    for antigo in bancos_legados():
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            antigo.replace(destino)
            log.info("Banco legado migrado de %s para %s", antigo, destino)
            return
        except OSError as e:
            log.warning("Não foi possível migrar %s: %s", antigo, e)


def _backup_automatico(janela: MenuPrincipalWindow, sessao: Sessao) -> None:
    if not backup_vencido(sessao.uid, sessao.modulo_ativo):
        return
    blob = sessao.backup.preparar(janela.banco.exportar_snapshot())
    tarefa = RodarTarefa(lambda: sessao.backup.enviar_preparado(blob), janela)
    tarefa.concluido.connect(lambda _: marcar_backup_feito(sessao.uid, sessao.modulo_ativo))
    tarefa.falhou.connect(lambda e: log.warning("Backup automático falhou: %s", e))
    janela._tarefa_bkp = tarefa
    tarefa.start()


def _executar_demo(app: QApplication) -> bool:
    janela = MenuPrincipalWindow(modo_demo=True)
    sair_demo = [False]

    def _sair_demo():
        sair_demo[0] = True
        janela.close()

    janela.sair_da_conta.connect(_sair_demo)
    janela.show()
    app.exec()
    return sair_demo[0]


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AppDeGerenciamento")
    app.setWindowIcon(carregar_icone_app())
    aplicar_tema(app)
    modo_demo_direto = "--demo" in sys.argv or os.environ.get("PSC_DEMO") == "1"

    if modo_demo_direto:
        while True:
            if not _executar_demo(app):
                sys.exit(0)

    firebase = None
    servico_conta = None
    erro_config = None
    try:
        cfg = carregar_config()
        firebase = FirebaseClient(cfg)
        servico_conta = ServicoConta(firebase)
    except ConfigAusente as e:
        erro_config = str(e)

    while True:
        escolha: list[PerfilUsuario | None] = []
        login = TelaLogin(servico_conta, erro_config=erro_config)
        login.autenticado.connect(escolha.append)
        if not login.exec():
            sys.exit(0)

        perfil = escolha[0]
        if perfil is None:
            if not _executar_demo(app):
                sys.exit(0)
            continue
        
        if perfil.codigo_recuperacao_novo:
            DialogoCodigoRecuperacao(
                perfil.codigo_recuperacao_novo,
                email=perfil.email,
                uid=perfil.uid,
                chave=perfil.chave,
            ).exec()

        _migrar_banco_legado(perfil.uid, perfil.modulo)
        sessao = Sessao(
            perfil=perfil,
            firebase=firebase,
            contas=servico_conta,
            backup=ServicoBackup(firebase, perfil.uid, perfil.chave, VERSAO_APP, modulo=perfil.modulo),
            modulo_ativo=perfil.modulo,
        )

        configurar_sync_ativo(firebase, sessao.uid, sessao.modulo_ativo)
        backend_sync = BackendSyncEmbutido(
            db_path=caminho_banco(sessao.uid, sessao.modulo_ativo),
            fb_client=firebase,
            uid=sessao.uid,
            modulo=sessao.modulo_ativo,
        )

        janela = MenuPrincipalWindow(sessao=sessao, modo_demo=False, backend_sync=backend_sync)
        backend_sync.on_remote_change = janela.notificar_sync_remoto
        backend_sync.iniciar()
        _backup_automatico(janela, sessao)

        sair = [False]

        def _sair():
            sair[0] = True
            backend_sync.parar()
            limpar_sync_ativo()
            janela.banco.backup_local(pasta_backups_locais(sessao.uid))
            if os.environ.get("PSC_ESQUECER_CHAVE_AO_SAIR") == "1":
                keystore.remover_chave(sessao.uid)
            firebase.sair()
            janela.close()

        janela.sair_da_conta.connect(_sair)
        janela.show()
        app.exec()

        backend_sync.parar()
        limpar_sync_ativo()

        if not sair[0]:
            sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        QMessageBox.critical(None, "Erro inesperado", str(exc))
        raise