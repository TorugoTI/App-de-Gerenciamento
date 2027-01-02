from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

VERSAO_ESQUEMA = 2


class BancoDeDados:
    def __init__(self, modo_demonstracao: bool = False, caminho=None, modulo: str = "petshop"):
        self.modo_demonstracao = modo_demonstracao
        self.modulo = modulo
        self.caminho = Path(caminho) if caminho else None
        if not modo_demonstracao and self.caminho is None:
            raise ValueError("Informe o caminho do banco para o modo normal.")
        self.conexao: sqlite3.Connection | None = None

        self.conectar()
        self.criar_tabelas_padrao()
        self.inicializar_servicos_padrao()

    def conectar(self):
        if self.modo_demonstracao:
            self.conexao = sqlite3.connect(":memory:")
            self.conexao.execute("PRAGMA foreign_keys = ON;")
            self.criar_tabelas_padrao()
            self.inicializar_servicos_padrao()
            self.injetar_dados_demonstracao()
        else:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            novo_banco = not self.caminho.exists()
            self.conexao = sqlite3.connect(self.caminho)
            self.conexao.execute("PRAGMA foreign_keys = ON;")
            if novo_banco:
                self.criar_tabelas_padrao()
                self.inicializar_servicos_padrao()
        return self.conexao

    def criar_tabelas_padrao(self):
        cursor = self.conexao.cursor()

        # ---------------- MÓDULO 1: PETSHOP ----------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tutores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cpf TEXT,
                telefone TEXT,
                email TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tutor_id INTEGER,
                nome TEXT NOT NULL,
                especie TEXT,
                raca TEXT,
                FOREIGN KEY (tutor_id) REFERENCES tutores(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS atendimentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pet_id INTEGER,
                servico TEXT,
                data_atendimento TEXT,
                hora_atendimento TEXT,
                valor REAL,
                status TEXT,
                forma_pagamento TEXT,
                FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE SET NULL
            )
        """)
        try:
            cursor.execute("ALTER TABLE atendimentos ADD COLUMN forma_pagamento TEXT")
        except sqlite3.OperationalError:
            pass

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gastos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                valor REAL,
                data_gasto TEXT,
                categoria TEXT DEFAULT 'Geral'
            )
        """)
        try:
            cursor.execute("ALTER TABLE gastos ADD COLUMN categoria TEXT DEFAULT 'Geral'")
        except sqlite3.OperationalError:
            pass

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                quantidade INTEGER NOT NULL DEFAULT 0,
                preco_custo REAL NOT NULL DEFAULT 0.0,
                preco_venda REAL NOT NULL DEFAULT 0.0
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT UNIQUE NOT NULL,
                preco REAL NOT NULL
            )
        """)

        # ---------------- MÓDULO 2: PSICANÁLISE ----------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pacientes_psicanalise (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cpf TEXT,
                telefone TEXT,
                email TEXT,
                valor_sessao REAL NOT NULL DEFAULT 150.0,
                frequencia TEXT DEFAULT 'Semanal',
                observacoes_clinicas TEXT DEFAULT ''
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessoes_psicanalise (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER,
                data_sessao TEXT NOT NULL,
                hora_sessao TEXT NOT NULL,
                modalidade TEXT DEFAULT 'Presencial',
                valor REAL NOT NULL DEFAULT 0.0,
                status_sessao TEXT DEFAULT 'Agendada',
                status_pagamento TEXT DEFAULT 'Pendente',
                forma_pagamento TEXT DEFAULT '',
                caminho_comprovante TEXT,
                hash_comprovante TEXT,
                FOREIGN KEY (paciente_id) REFERENCES pacientes_psicanalise(id) ON DELETE CASCADE
            )
        """)

        # ---------------- MÓDULO 3: PILATES ----------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alunos_pilates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cpf TEXT,
                telefone TEXT,
                email TEXT,
                data_inicio TEXT NOT NULL,
                tipo_modalidade TEXT NOT NULL,
                tipo_aula TEXT NOT NULL,
                plano_frequencia TEXT DEFAULT '2x na semana',
                valor_mensalidade REAL NOT NULL DEFAULT 0.0,
                dia_vencimento INTEGER DEFAULT 10,
                ativo INTEGER DEFAULT 1,
                observacoes TEXT DEFAULT ''
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mensalidades_pilates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_id INTEGER NOT NULL,
                competencia TEXT NOT NULL,
                data_vencimento TEXT,
                data_pagamento TEXT,
                valor REAL NOT NULL DEFAULT 0.0,
                status TEXT DEFAULT 'Pendente',
                forma_pagamento TEXT DEFAULT '',
                FOREIGN KEY (aluno_id) REFERENCES alunos_pilates(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS presencas_pilates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_id INTEGER NOT NULL,
                data_aula TEXT NOT NULL,
                hora_aula TEXT NOT NULL,
                tipo_aula TEXT NOT NULL,
                status_presenca TEXT NOT NULL,
                eh_reposicao INTEGER DEFAULT 0,
                data_referencia_falta TEXT,
                observacao TEXT DEFAULT '',
                FOREIGN KEY (aluno_id) REFERENCES alunos_pilates(id) ON DELETE CASCADE
            )
        """)

        # ---------------- MÓDULO 4: CONTADOR PESSOAL ----------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contas_bancarias_pessoal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                instituicao TEXT NOT NULL,
                tipo_conta TEXT NOT NULL,
                ultimos_digitos TEXT,
                limite_cartao REAL DEFAULT 0.0,
                saldo_atual REAL DEFAULT 0.0,
                status_conexao TEXT DEFAULT 'Conectado (Local)'
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conexoes_bancarias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conta_id INTEGER,
                provedor TEXT,
                token_acesso TEXT,
                status TEXT DEFAULT 'Desconectado',
                ultima_sincronizacao TEXT,
                FOREIGN KEY (conta_id) REFERENCES contas_bancarias_pessoal(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movimentacoes_pessoal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conta_id INTEGER,
                tipo TEXT NOT NULL,
                meio_pagamento TEXT NOT NULL,
                categoria TEXT NOT NULL,
                descricao TEXT NOT NULL,
                valor REAL NOT NULL,
                data_movimentacao TEXT NOT NULL,
                parcela_atual INTEGER DEFAULT 1,
                total_parcelas INTEGER DEFAULT 1,
                FOREIGN KEY (conta_id) REFERENCES contas_bancarias_pessoal(id) ON DELETE SET NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gastos_mensais_pessoal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                categoria TEXT NOT NULL DEFAULT 'Moradia',
                valor_previsto REAL NOT NULL DEFAULT 0.0,
                dia_vencimento INTEGER DEFAULT 10,
                competencia TEXT NOT NULL,
                status TEXT DEFAULT 'Pendente',
                forma_pagamento TEXT DEFAULT 'Pix / Débito'
            )
        """)

        self.conexao.commit()
        self._migrar_esquema()

    def _migrar_esquema(self):
        versao = self.conexao.execute("PRAGMA user_version").fetchone()[0]
        if versao < 1:
            self.conexao.execute("DROP TABLE IF EXISTS usuarios")
            self.conexao.execute("DROP TABLE IF EXISTS codigos_convite")
        self.conexao.execute(f"PRAGMA user_version = {VERSAO_ESQUEMA}")
        self.conexao.commit()

    def inicializar_servicos_padrao(self):
        if not self.conexao:
            return
        cursor = self.conexao.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS meta_control (chave TEXT PRIMARY KEY)")
        cursor.execute("SELECT 1 FROM meta_control WHERE chave = 'servicos_padrao_init'")
        if cursor.fetchone():
            return
        defaults = [
            ("Banho Simples", 50.0),
            ("Banho e Tosa", 80.0),
            ("Consulta Veterinária", 120.0),
            ("Tosa Higiênica", 40.0),
        ]
        cursor.executemany("INSERT OR IGNORE INTO servicos (nome, preco) VALUES (?, ?)", defaults)
        cursor.execute("INSERT OR IGNORE INTO meta_control (chave) VALUES ('servicos_padrao_init')")
        self.conexao.commit()

    def injetar_dados_demonstracao(self):
        cursor = self.conexao.cursor()
        hoje = datetime.now()
        d0 = hoje.strftime("%Y-%m-%d")
        d1 = (hoje + timedelta(days=1)).strftime("%Y-%m-%d")
        d7 = (hoje + timedelta(days=7)).strftime("%Y-%m-%d")
        mes_atual = hoje.strftime("%Y-%m")

        if self.modulo == "petshop":
            cursor.execute("INSERT INTO tutores (nome, telefone, email) VALUES ('Carlos Silva', '(27) 99988-1122', 'carlos@exemplo.com')")
            tid = cursor.lastrowid
            cursor.execute("INSERT INTO pets (tutor_id, nome, especie, raca) VALUES (?, 'Rex', 'Cão', 'Pastor Alemão')", (tid,))
            pid = cursor.lastrowid
            cursor.executemany(
                "INSERT INTO atendimentos (pet_id, servico, data_atendimento, hora_atendimento, valor, status) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (pid, "Banho e Tosa", d0, "14:00", 90.00, "Agendado"),
                    (pid, "Consulta Veterinária", d1, "15:30", 150.00, "Agendado"),
                    (pid, "Banho e Tosa", d7, "14:00", 90.00, "Agendado"),
                ],
            )
            cursor.execute("INSERT INTO gastos (descricao, valor, data_gasto, categoria) VALUES ('Shampoos e Insumos', 240.00, ?, 'Estoque')", (d0,))

        elif self.modulo == "psicanalise":
            cursor.executemany(
                "INSERT INTO pacientes_psicanalise (nome, telefone, email, valor_sessao, frequencia, observacoes_clinicas) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("Mariana Costa", "(27) 99811-2233", "mariana@exemplo.com", 180.00, "Semanal", "Atendimento às terças."),
                    ("Rafael Mendes", "(27) 99744-5566", "rafael@exemplo.com", 200.00, "Quinzenal", "Sessões online."),
                ],
            )
            cursor.executemany(
                """INSERT INTO sessoes_psicanalise
                   (paciente_id, data_sessao, hora_sessao, modalidade, valor, status_sessao, status_pagamento, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (1, d0, "10:00", "Presencial", 180.00, "Agendada", "Verificado", "Pix"),
                    (2, d1, "16:00", "Online", 200.00, "Agendada", "Aguardando Comprovante", "Pix"),
                ],
            )
            cursor.execute("INSERT INTO gastos (descricao, valor, data_gasto, categoria) VALUES ('Sublocação Consultório', 650.00, ?, 'Consultório')", (d0,))

        elif self.modulo == "pilates":
            cursor.executemany(
                """INSERT INTO alunos_pilates
                   (nome, telefone, data_inicio, tipo_modalidade, tipo_aula, plano_frequencia, valor_mensalidade, dia_vencimento)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("Fernanda Lima", "(27) 99912-3456", d0, "Pilates Clínico / Reabilitação", "Aparelho", "2x na semana", 320.00, 10),
                    ("Lucas Oliveira", "(27) 99876-5432", d0, "Condicionamento Físico", "Solo", "3x na semana", 280.00, 15),
                ],
            )
            cursor.executemany(
                "INSERT INTO mensalidades_pilates (aluno_id, competencia, data_vencimento, valor, status, forma_pagamento) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (1, mes_atual, f"{mes_atual}-10", 320.00, "Pago", "Pix"),
                    (2, mes_atual, f"{mes_atual}-15", 280.00, "Pendente", ""),
                ],
            )
            cursor.executemany(
                "INSERT INTO presencas_pilates (aluno_id, data_aula, hora_aula, tipo_aula, status_presenca, eh_reposicao, observacao) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (1, d0, "08:00", "Aparelho", "Presente", 0, "Reformer e Cadillac"),
                    (2, d0, "09:00", "Solo", "Falta Justificada", 0, "Agendar reposição"),
                ],
            )

        elif self.modulo == "pessoal":
            cursor.executemany(
                "INSERT INTO contas_bancarias_pessoal (instituicao, tipo_conta, ultimos_digitos, limite_cartao, saldo_atual, status_conexao) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("Nubank", "Conta Corrente + Cartão", "4821", 5000.00, 4250.00, "Conectado (Sessão Local)"),
                    ("Itaú", "Conta Corrente", "9012", 0.00, 3100.00, "Conectado (Sessão Local)"),
                ],
            )
            cursor.executemany(
                """INSERT INTO movimentacoes_pessoal
                   (conta_id, tipo, meio_pagamento, categoria, descricao, valor, data_movimentacao)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (1, "Entrada", "Pix / Transferência", "Salário / Honorários", "Recebimento Mensal", 6500.00, d0),
                    (1, "Saída", "Cartão de Crédito", "Alimentação", "Supermercado", 480.50, d0),
                    (2, "Saída", "Débito / Pix", "Moradia", "Condomínio", 620.00, d0),
                ],
            )
            cursor.executemany(
                """INSERT INTO gastos_mensais_pessoal
                   (descricao, categoria, valor_previsto, dia_vencimento, competencia, status, forma_pagamento)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("Aluguel", "Moradia", 1800.00, 5, mes_atual, "Pago", "Pix / Débito"),
                    ("Energia Elétrica (Luz)", "Água / Luz / Internet", 240.00, 10, mes_atual, "Pendente", "Boleto"),
                    ("Água & Saneamento", "Água / Luz / Internet", 110.00, 12, mes_atual, "Pendente", "Boleto"),
                    ("Comida / Supermercado do Mês", "Alimentação / Comida", 1200.00, 15, mes_atual, "Pendente", "Cartão de Crédito"),
                    ("Internet & Celular", "Água / Luz / Internet", 150.00, 20, mes_atual, "Pago", "Débito Automático"),
                ],
            )

        self.conexao.commit()

    # ---------------- MÉTODOS AUXILIARES PETSHOP ----------------
    def contar_clientes(self):
        try:
            return self.conexao.execute("SELECT COUNT(*) FROM tutores").fetchone()[0]
        except Exception:
            return 0

    def buscar_atendimentos_futuros(self):
        hoje = datetime.now().strftime("%Y-%m-%d")
        query = """
            SELECT a.id, COALESCE(t.nome, 'Não vinculado'), COALESCE(p.nome, 'Não vinculado'),
                a.servico, a.data_atendimento, a.hora_atendimento, a.valor, COALESCE(a.forma_pagamento, '')
            FROM atendimentos a
            LEFT JOIN pets p ON a.pet_id = p.id
            LEFT JOIN tutores t ON p.tutor_id = t.id
            WHERE a.data_atendimento >= ?
            AND (a.status != 'Concluído' OR a.status IS NULL OR a.status = '')
            ORDER BY a.data_atendimento, a.hora_atendimento
        """
        return self.conexao.execute(query, (hoje,)).fetchall()

    # ---------------- BACKUP E RESTAURAÇÃO ----------------
    def exportar_snapshot(self) -> bytes:
        fd, tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            destino = sqlite3.connect(tmp)
            try:
                self.conexao.backup(destino)
            finally:
                destino.close()
            return Path(tmp).read_bytes()
        finally:
            Path(tmp).unlink(missing_ok=True)

    def backup_local(self, pasta, manter=10):
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        destino = pasta / f"backup_{self.modulo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        destino.write_bytes(self.exportar_snapshot())
        antigos = sorted(pasta.glob(f"backup_{self.modulo}_*.db"))[:-manter]
        for a in antigos:
            a.unlink(missing_ok=True)
        return destino

    def restaurar_de_bytes(self, dados: bytes):
        if self.modo_demonstracao:
            raise RuntimeError("Restauração indisponível no modo demonstração.")
        fd, tmp = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            Path(tmp).write_bytes(dados)
            teste = sqlite3.connect(tmp)
            try:
                if teste.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("O arquivo de backup está corrompido.")
                teste.execute("SELECT name FROM sqlite_master LIMIT 1").fetchall()
            except sqlite3.DatabaseError as exc:
                raise ValueError("O arquivo não é um banco de dados válido.") from exc
            finally:
                teste.close()

            self.conexao.close()
            if self.caminho.exists():
                shutil.copy2(self.caminho, self.caminho.with_suffix(".antes_restauracao"))
            shutil.move(tmp, self.caminho)
        finally:
            Path(tmp).unlink(missing_ok=True)
            self.conexao = sqlite3.connect(self.caminho)
            self.conexao.execute("PRAGMA foreign_keys = ON;")
            self.criar_tabelas_padrao()
            self.inicializar_servicos_padrao()

    def _aplicar_estado_remoto_no_banco(self, remoto: dict | None):
        if not remoto or not self.banco or not self.banco.conexao:
            return
        itens = remoto.get("atendimentos")
        if not isinstance(itens, list):
            return

        cursor = self.banco.conexao.cursor()
        try:
            ids_remotos = []
            for item in itens:
                if not isinstance(item, dict) or item.get("id") is None:
                    continue
                atend_id = item["id"]
                ids_remotos.append(atend_id)

                if "forma_pagamento" in item:
                    cursor.execute(
                        "UPDATE atendimentos SET forma_pagamento = ? WHERE id = ?",
                        (item.get("forma_pagamento"), atend_id),
                    )
                if "status" in item and item.get("status"):
                    cursor.execute(
                        "UPDATE atendimentos SET status = ? WHERE id = ?",
                        (item.get("status"), atend_id),
                    )

            if ids_remotos:
                placeholders = ",".join("?" for _ in ids_remotos)
                cursor.execute(
                    f"""
                    UPDATE atendimentos
                    SET status = 'Concluído'
                    WHERE id NOT IN ({placeholders})
                      AND (status IS NULL OR status = '' OR status != 'Concluído')
                    """,
                    ids_remotos,
                )

            self.banco.conexao.commit()
        except Exception as e:
            self.banco.conexao.rollback()
            print(f"[SYNC APLICAR SQL IGNORADO] {e}")

    def fechar_conexao(self):
        if self.conexao:
            self.conexao.close()
            self.conexao = None
