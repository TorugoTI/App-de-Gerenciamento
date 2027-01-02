import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import backend_sync
from core import sync_items
from data.database import BancoDeDados


class FakeFirebase:
    """Fake em memória para validar sincronização bidirecional .exe <-> Expo."""

    def __init__(self):
        self.docs: dict[str, dict] = {}

    def doc_set(self, caminho: str, dados: dict) -> None:
        self.docs[caminho] = dict(dados)

    def doc_get(self, caminho: str, autenticado: bool = True) -> dict | None:
        d = self.docs.get(caminho)
        return dict(d) if d is not None else None

    def doc_list(self, colecao: str) -> list[tuple[str, dict]]:
        prefixo = colecao.rstrip("/") + "/"
        saida = []
        for k, v in self.docs.items():
            if k.startswith(prefixo) and "/" not in k[len(prefixo):]:
                saida.append((k[len(prefixo):], dict(v)))
        return saida


class TestBidirectionalSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.prev_dir = os.environ.get("PSC_DATA_DIR")
        os.environ["PSC_DATA_DIR"] = self.tmp.name
        self.uid = "user_test_123"
        self.fb = FakeFirebase()

        # Inicializa os 4 bancos SQLite isolados
        for mod in ("petshop", "pilates", "psicanalise", "pessoal"):
            db_path = Path(self.tmp.name) / "contas" / self.uid / f"dados_{mod}.db"
            db = BancoDeDados(caminho=db_path, modulo=mod)
            db.fechar_conexao()

        self.notificados: list[str] = []
        self.sync = backend_sync.BackendSyncEmbutido(
            db_path=Path(self.tmp.name) / "contas" / self.uid / "dados_petshop.db",
            fb_client=self.fb,
            uid=self.uid,
            modulo="petshop",
            on_remote_change=self.notificados.append,
        )

    def tearDown(self):
        if self.prev_dir is None:
            os.environ.pop("PSC_DATA_DIR", None)
        else:
            os.environ["PSC_DATA_DIR"] = self.prev_dir
        self.tmp.cleanup()

    def test_exe_para_expo_e_expo_para_exe_petshop(self):
        # 1. .exe cria tutor, pet e atendimento no SQLite
        db_path = Path(self.tmp.name) / "contas" / self.uid / "dados_petshop.db"
        conn = sqlite3.connect(db_path)
        conn.execute("INSERT INTO tutores (nome, telefone) VALUES ('Maria', '27999990000')")
        tid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("INSERT INTO pets (tutor_id, nome, especie, raca) VALUES (?, 'Thor', 'Cão', 'Labrador')", (tid,))
        pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute(
            "INSERT INTO atendimentos (pet_id, servico, data_atendimento, hora_atendimento, valor, status, forma_pagamento) "
            "VALUES (?, 'Banho e Tosa', '2026-12-29', '10:00', 95.0, 'Agendado', 'Pix')",
            (pid,),
        )
        aid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        conn.close()

        # 2. Push .exe -> Firestore
        alterados = self.sync.sincronizar_agora("petshop")
        self.assertGreater(alterados, 0)

        remotos = sync_items.listar_itens_remotos(self.fb, self.uid, "petshop")
        atend_remoto = next(i for i in remotos if i["tipo"] == "atendimento")
        self.assertEqual(atend_remoto["cliente"], "Maria")
        self.assertEqual(atend_remoto["pet"], "Thor")
        self.assertEqual(atend_remoto["status"], "Agendado")

        # 3. Sem alterações novas -> zero echo loop
        self.assertEqual(self.sync.sincronizar_agora("petshop"), 0)

        # 4. Expo altera o atendimento para Concluído e cria um gasto novo
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "petshop",
            aid,
            tipo="atendimento",
            cliente="Maria",
            pet="Thor",
            servico="Banho e Tosa",
            data="2026-12-29",
            hora="10:00",
            valor=95.0,
            pagamento="Cartão",
            status="Concluído",
            aba="agenda",
            origem="web",
            extra={"pet_id": pid},
        )
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "petshop",
            "1735449999000",
            tipo="gasto",
            servico="Ração Premium",
            data="2026-12-29",
            valor=180.0,
            status="Saída",
            aba="financeiro",
            origem="android",
            extra={"descricao": "Ração Premium", "categoria": "Estoque"},
        )

        # 5. Pull Expo -> .exe SQLite
        aplicados = self.sync.puxar_remotos_agora("petshop")
        self.assertEqual(aplicados, 2)
        self.assertIn("petshop", self.notificados)

        conn = sqlite3.connect(db_path)
        st, pgto = conn.execute("SELECT status, forma_pagamento FROM atendimentos WHERE id = ?", (aid,)).fetchone()
        self.assertEqual(st, "Concluído")
        self.assertEqual(pgto, "Cartão")
        gasto = conn.execute("SELECT descricao, valor FROM gastos WHERE descricao = 'Ração Premium'").fetchone()
        self.assertIsNotNone(gasto)
        self.assertAlmostEqual(gasto[1], 180.0)
        conn.close()

        # 6. Garante que não há echo loop após pull
        self.assertEqual(self.sync.sincronizar_agora("petshop"), 0)

    def test_expo_para_exe_pilates_psicanalise_pessoal_e_exclusao(self):
        # Pilates: cria presença vinda do Expo com aluno ainda não existente (auto-cria FK aluno_id)
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "pilates",
            "1735450000111",
            tipo="presenca_pilates",
            cliente="João Pilates",
            servico="Reformer",
            data="2026-12-29",
            hora="08:30",
            status="Presente",
            aba="presenca",
            origem="ios",
            extra={"tipo_aula": "Reformer", "observacao": "Aula experimental"},
        )
        self.assertEqual(self.sync.puxar_remotos_agora("pilates"), 1)

        db_pil = Path(self.tmp.name) / "contas" / self.uid / "dados_pilates.db"
        conn = sqlite3.connect(db_pil)
        row = conn.execute("SELECT tipo_aula, status_presenca FROM presencas_pilates").fetchone()
        self.assertEqual(row, ("Reformer", "Presente"))
        conn.close()

        # Psicanálise: cria sessão vinda do Expo
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "psicanalise",
            "1735450000222",
            tipo="sessao_psicanalise",
            cliente="Ana Analisanda",
            servico="Online",
            data="2026-12-29",
            hora="15:00",
            valor=200.0,
            pagamento="Pix",
            status="Verificado",
            aba="agenda_comprovantes",
            origem="web",
            extra={"modalidade": "Online", "status_sessao": "Realizada", "status_pagamento": "Verificado"},
        )
        self.assertEqual(self.sync.puxar_remotos_agora("psicanalise"), 1)

        # Pessoal: cria movimentação vinda do Expo e depois exclui via tombstone
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "pessoal",
            "1735450000333",
            tipo="movimentacao_pessoal",
            cliente="Nubank",
            servico="Mercado",
            data="2026-12-29",
            valor=250.5,
            pagamento="Cartão de Crédito",
            status="Saída",
            aba="movimentacoes",
            origem="android",
            extra={"banco": "Nubank", "categoria": "Alimentação", "descricao": "Mercado", "tipo": "Saída"},
        )
        self.assertEqual(self.sync.puxar_remotos_agora("pessoal"), 1)

        db_pes = Path(self.tmp.name) / "contas" / self.uid / "dados_pessoal.db"
        conn = sqlite3.connect(db_pes)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM movimentacoes_pessoal").fetchone()[0], 1)
        conn.close()

        # Exclusão vinda do Expo propaga para o SQLite do .exe
        sync_items.excluir_item_remoto(
            self.fb,
            self.uid,
            "pessoal",
            "1735450000333",
            tipo="movimentacao_pessoal",
            origem="android",
        )
        self.assertEqual(self.sync.puxar_remotos_agora("pessoal"), 1)
        conn = sqlite3.connect(db_pes)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM movimentacoes_pessoal").fetchone()[0], 0)
        conn.close()

        # Pessoal: gasto mensal fixo (Aluguel) criado no Expo -> SQLite do .exe -> atualizado no .exe -> volta para nuvem
        sync_items.publicar_item(
            self.fb,
            self.uid,
            "pessoal",
            "1735450000444",
            tipo="gasto_mensal_pessoal",
            servico="Aluguel",
            data="2027-01-05",
            valor=1800.0,
            pagamento="Pix / Débito",
            status="Pendente",
            aba="gastos_mensais",
            origem="web",
            extra={
                "descricao": "Aluguel",
                "categoria": "Moradia",
                "valor_previsto": 1800.0,
                "dia_vencimento": 5,
                "competencia": "2027-01",
                "status": "Pendente",
                "forma_pagamento": "Pix / Débito",
            },
        )
        self.assertEqual(self.sync.puxar_remotos_agora("pessoal"), 1)
        conn = sqlite3.connect(db_pes)
        row_gm = conn.execute(
            "SELECT descricao, categoria, valor_previsto, dia_vencimento, competencia, status FROM gastos_mensais_pessoal"
        ).fetchone()
        self.assertEqual(row_gm, ("Aluguel", "Moradia", 1800.0, 5, "2027-01", "Pendente"))
        conn.execute("UPDATE gastos_mensais_pessoal SET status = 'Pago'")
        conn.commit()
        conn.close()
        self.assertGreaterEqual(self.sync.sincronizar_agora("pessoal"), 1)
        itens_pes_nuvem = sync_items.listar_itens_remotos(self.fb, self.uid, "pessoal")
        gm_nuvem = next(i for i in itens_pes_nuvem if i.get("tipo") == "gasto_mensal_pessoal")
        self.assertEqual(gm_nuvem["status"], "Pago")
        self.assertEqual(gm_nuvem["valor"], 1800.0)

    def test_http_local_bidirecional(self):
        import json
        import time
        import urllib.request

        srv = backend_sync.BackendSyncEmbutido(
            db_path=Path(self.tmp.name) / "contas" / self.uid / "dados_petshop.db",
            fb_client=self.fb,
            uid=self.uid,
            modulo="petshop",
            porta_http=18789,
            on_remote_change=self.notificados.append,
        )
        srv.iniciar()
        time.sleep(0.25)
        try:
            payload = {
                "modulo": "petshop",
                "item": {
                    "id": "atendimento_1735451234567",
                    "tipo": "atendimento",
                    "cliente": "Joao HTTP",
                    "pet": "Bolt",
                    "servico": "Banho",
                    "data": "2026-12-29",
                    "hora": "11:00",
                    "valor": 75.0,
                    "pagamento": "Pix",
                    "status": "Agendado",
                    "origem": "web",
                },
            }
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            req = urllib.request.Request(
                "http://127.0.0.1:18789/items",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(req, timeout=5) as resp:
                r1 = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(r1["status"], "ok")

            with opener.open("http://127.0.0.1:18789/items?modulo=petshop", timeout=5) as resp:
                r2 = json.loads(resp.read().decode("utf-8"))
            atends = [i for i in r2["itens"] if i["tipo"] == "atendimento"]
            self.assertEqual(len(atends), 1)
            self.assertEqual(atends[0]["cliente"], "Joao HTTP")
            self.assertEqual(atends[0]["pet"], "Bolt")

            # Deleta via HTTP POST /items/delete
            req_del = urllib.request.Request(
                "http://127.0.0.1:18789/items/delete",
                data=json.dumps({
                    "modulo": "petshop",
                    "id": "atendimento_1735451234567",
                    "tipo": "atendimento",
                    "origem": "web",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(req_del, timeout=5) as resp:
                r3 = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(r3["status"], "ok")

            with opener.open("http://127.0.0.1:18789/items?modulo=petshop", timeout=5) as resp:
                r4 = json.loads(resp.read().decode("utf-8"))
            self.assertEqual([i for i in r4["itens"] if i["tipo"] == "atendimento"], [])
        finally:
            srv.parar()


if __name__ == "__main__":
    unittest.main()
