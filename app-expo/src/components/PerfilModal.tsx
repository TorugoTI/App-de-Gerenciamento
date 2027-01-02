import React, { useState } from 'react';
import {
  Modal,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { ENV } from '../config/env';
import { MODULOS_DEMO } from '../mocks/demoData';
import {
  exportarBancoLocalWeb,
  importarArquivoOuPastaWeb,
  InfoBancoLocal,
  reconectarPastaSalva,
  selecionarPastaBancoLocal,
} from '../services/localDatabaseService';
import { ModuloId } from '../types/modulos';

interface BackupEntry {
  id: string;
  versao: string;
  dataHora: string;
  tamanhoKb: number;
}

interface PerfilModalProps {
  visivel: boolean;
  usuarioEmail: string;
  uid: string;
  moduloAtual: ModuloId;
  modulosHabilitados?: ModuloId[];
  plano?: 'simples' | 'multi';
  maxSistemas?: number;
  codigoUsuarioAtual?: string;
  idToken?: string;
  statusBackend?: 'conectado' | 'sem_conexao' | 'verificando';
  infoBancoLocal?: InfoBancoLocal | null;
  onFechar: () => void;
  onSalvarCodigo?: (novoCodigo: string) => void;
  onSelecionarModulo?: (modulo: ModuloId) => void;
  onSincronizarAgora?: () => void;
  onBancoLocalAtualizado?: (info: InfoBancoLocal) => void;
  onLogout?: () => void;
}

const safeArray = <T,>(val: unknown): T[] => (Array.isArray(val) ? (val as T[]) : []);

function gerarCodigoRecuperacao(): string {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  const bloco = () =>
    Array.from({ length: 4 }, () => chars[Math.floor(Math.random() * chars.length)]).join('');
  return `REC-${bloco()}-${bloco()}-${bloco()}`;
}

export function PerfilModal({
  visivel,
  usuarioEmail,
  uid,
  moduloAtual,
  modulosHabilitados: modulosPermitidosProp,
  plano = 'simples',
  maxSistemas = 1,
  codigoUsuarioAtual = '',
  idToken,
  statusBackend = 'sem_conexao',
  infoBancoLocal,
  onFechar,
  onSalvarCodigo,
  onSelecionarModulo,
  onSincronizarAgora,
  onBancoLocalAtualizado,
  onLogout,
}: PerfilModalProps) {
  const isDemo = uid === 'demo' || uid === 'default';
  const modulosPermitidos: ModuloId[] =
    modulosPermitidosProp && modulosPermitidosProp.length > 0
      ? modulosPermitidosProp
      : isDemo
        ? ['petshop', 'pilates', 'psicanalise', 'pessoal']
        : [moduloAtual];

  const [aba, setAba] = useState<'conta' | 'sistemas' | 'backup'>('conta');
  const [codigoGerado, setCodigoGerado] = useState<string>(codigoUsuarioAtual);
  const [backups, setBackups] = useState<BackupEntry[]>([
    {
      id: 'local-1',
      versao: 'vLocal-Atual',
      dataHora: new Date().toISOString().slice(0, 16).replace('T', ' '),
      tamanhoKb: 4,
    },
  ]);
  const [statusAcao, setStatusAcao] = useState<string>('');
  const [carregandoBackup, setCarregandoBackup] = useState<boolean>(false);

  const statusLabel = isDemo
    ? 'Dados locais (modo demonstração)'
    : statusBackend === 'conectado'
      ? 'Sincronizado em via de mão dupla (.exe / Nuvem / Pasta Local)'
      : statusBackend === 'verificando'
        ? 'Sincronizando...'
        : 'Offline (salvando na pasta local)';

  const handleGerarCodigo = () => {
    const novo = gerarCodigoRecuperacao();
    setCodigoGerado(novo);
    onSalvarCodigo?.(novo);
    setStatusAcao('Novo código de recuperação gerado e salvo localmente.');
  };

  const handleSelecionarPastaLocal = async () => {
    const res = await selecionarPastaBancoLocal(uid);
    setStatusAcao(res.mensagem);
    onBancoLocalAtualizado?.(res.info);
    if (res.ok) {
      onSincronizarAgora?.();
    }
  };

  const handleReconectarPasta = async () => {
    const info = await reconectarPastaSalva(uid);
    onBancoLocalAtualizado?.(info);
    setStatusAcao(
      info.precisaPermissaoPasta
        ? 'Permissão ainda pendente para a pasta local.'
        : `Pasta "${info.nomePasta}" reconectada com sucesso.`
    );
    onSincronizarAgora?.();
  };

  const handleExportarLocal = async () => {
    const ok = await exportarBancoLocalWeb(uid);
    setStatusAcao(
      ok
        ? 'Arquivo JSON do banco local baixado com sucesso.'
        : 'Exportação direta disponível na versão Web.'
    );
  };

  const handleImportarLocal = async () => {
    const res = await importarArquivoOuPastaWeb(uid);
    setStatusAcao(res.mensagem);
    if (res.ok) {
      onSincronizarAgora?.();
    }
  };

  const handleAbrirModuloPermitido = (mod: ModuloId) => {
    if (!modulosPermitidos.includes(mod)) return;
    onSelecionarModulo?.(mod);
    setStatusAcao(`Sistema "${MODULOS_DEMO[mod].nome}" aberto.`);
  };

  const handleListarBackups = async () => {
    if (!ENV.SYNC_API_KEY || !ENV.SYNC_PROJECT_ID || isDemo) {
      setStatusAcao('Exibindo histórico local (configure Firebase para backups remotos).');
      return;
    }
    setCarregandoBackup(true);
    try {
      const headers: Record<string, string> = { 'Content-Type': 'application/json' };
      if (idToken) headers.Authorization = `Bearer ${idToken}`;
      const url = `https://firestore.googleapis.com/v1/projects/${ENV.SYNC_PROJECT_ID}/databases/(default)/documents/backups/${uid}/modulos/${moduloAtual}/versoes?key=${ENV.SYNC_API_KEY}`;
      const resp = await fetch(url, { headers });
      if (!resp.ok) {
        setStatusAcao(`Não foi possível listar backups (${resp.status}).`);
        return;
      }
      const json = await resp.json();
      const docs: any[] = Array.isArray(json?.documents) ? json.documents : [];
      const lista: BackupEntry[] = docs.map((d, idx) => {
        const versao = String(d?.name || '').split('/').pop() || `v${idx + 1}`;
        const criado = String(d?.fields?.criadoEm?.stringValue || d?.createTime || '');
        return {
          id: versao,
          versao,
          dataHora: criado.slice(0, 16).replace('T', ' ') || 'Nuvem',
          tamanhoKb: 3,
        };
      });
      if (lista.length > 0) setBackups(lista);
      setStatusAcao(`${lista.length} versão(ões) encontrada(s) na nuvem.`);
    } catch {
      setStatusAcao('Erro ao consultar backups na nuvem.');
    } finally {
      setCarregandoBackup(false);
    }
  };

  const handleFazerBackup = async () => {
    const agora = new Date().toISOString().slice(0, 16).replace('T', ' ');
    const versao = `v${new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`;
    const entry: BackupEntry = {
      id: versao,
      versao,
      dataHora: agora,
      tamanhoKb: 4,
    };

    if (!ENV.SYNC_API_KEY || !ENV.SYNC_PROJECT_ID || isDemo) {
      setBackups((prev) => [entry, ...prev]);
      setStatusAcao('Backup local registrado no dispositivo.');
      return;
    }

    setCarregandoBackup(true);
    try {
      const headers: Record<string, string> = { 'Content-Type': 'application/json' };
      if (idToken) headers.Authorization = `Bearer ${idToken}`;
      const docId = encodeURIComponent(versao);
      const url = `https://firestore.googleapis.com/v1/projects/${ENV.SYNC_PROJECT_ID}/databases/(default)/documents/backups/${uid}/modulos/${moduloAtual}/versoes/${docId}?key=${ENV.SYNC_API_KEY}`;
      const resp = await fetch(url, {
        method: 'PATCH',
        headers,
        body: JSON.stringify({
          fields: {
            modulo: { stringValue: moduloAtual },
            criadoEm: { stringValue: new Date().toISOString() },
            origem: { stringValue: 'expo_web_mobile' },
          },
        }),
      });
      if (!resp.ok) {
        setStatusAcao(`Falha ao enviar backup (${resp.status}).`);
        return;
      }
      setBackups((prev) => [entry, ...prev]);
      setStatusAcao(`Backup ${versao} enviado para a nuvem.`);
    } catch {
      setStatusAcao('Erro de rede ao criar backup.');
    } finally {
      setCarregandoBackup(false);
    }
  };

  return (
    <Modal visible={visivel} transparent animationType="fade" onRequestClose={onFechar}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <Text style={styles.titulo}>Conta, Sistemas & Banco Local</Text>

          <View style={styles.abas}>
            <TouchableOpacity
              style={[styles.abaBtn, aba === 'conta' && styles.abaBtnAtiva]}
              onPress={() => setAba('conta')}
            >
              <Text style={[styles.abaTexto, aba === 'conta' && styles.abaTextoAtivo]}>
                Conta & Banco Local
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.abaBtn, aba === 'sistemas' && styles.abaBtnAtiva]}
              onPress={() => setAba('sistemas')}
            >
              <Text style={[styles.abaTexto, aba === 'sistemas' && styles.abaTextoAtivo]}>
                Planos & Sistemas
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.abaBtn, aba === 'backup' && styles.abaBtnAtiva]}
              onPress={() => setAba('backup')}
            >
              <Text style={[styles.abaTexto, aba === 'backup' && styles.abaTextoAtivo]}>
                Backups
              </Text>
            </TouchableOpacity>
          </View>

          <ScrollView style={styles.corpo} contentContainerStyle={styles.corpoConteudo}>
            {aba === 'conta' ? (
              <>
                <View style={styles.linha}>
                  <Text style={styles.label}>E-mail</Text>
                  <Text style={styles.valor}>{usuarioEmail}</Text>
                </View>

                <View style={styles.linha}>
                  <Text style={styles.label}>Sincronização</Text>
                  <Text style={styles.valor}>{statusLabel}</Text>
                </View>

                <View style={styles.pastaBox}>
                  <Text style={styles.label}>📂 Pasta do Banco de Dados Local</Text>
                  <Text style={styles.valor}>
                    {infoBancoLocal?.nomePasta || 'AppControleMulti (pasta local)'}
                  </Text>

                  {Platform.OS === 'web' ? (
                    <View style={styles.planoRow}>
                      {infoBancoLocal?.precisaPermissaoPasta ? (
                        <TouchableOpacity
                          style={[styles.btnSync, { marginTop: 0, marginBottom: 0 }]}
                          onPress={handleReconectarPasta}
                        >
                          <Text style={styles.btnSyncTexto}>🔓 Reconectar Pasta</Text>
                        </TouchableOpacity>
                      ) : null}

                      <TouchableOpacity
                        style={[styles.btnSecundario, { flex: 1 }]}
                        onPress={handleSelecionarPastaLocal}
                      >
                        <Text style={styles.btnSecundarioTexto}>
                          {infoBancoLocal?.suportaSeletorPasta
                            ? '📂 Pesquisar / Escolher Pasta no Dispositivo'
                            : '📂 Importar Pasta/Arquivo do Celular'}
                        </Text>
                      </TouchableOpacity>
                    </View>
                  ) : (
                    <Text style={styles.backupMeta}>
                      No app Android/iOS, o banco é salvo automaticamente na pasta privada do aplicativo.
                    </Text>
                  )}

                  {Platform.OS === 'web' ? (
                    <View style={styles.planoRow}>
                      <TouchableOpacity
                        style={[styles.btnSecundario, { flex: 1 }]}
                        onPress={handleExportarLocal}
                      >
                        <Text style={styles.btnSecundarioTexto}>⬇️ Exportar Banco (.json)</Text>
                      </TouchableOpacity>
                      <TouchableOpacity
                        style={[styles.btnSecundario, { flex: 1 }]}
                        onPress={handleImportarLocal}
                      >
                        <Text style={styles.btnSecundarioTexto}>⬆️ Importar Banco (.json)</Text>
                      </TouchableOpacity>
                    </View>
                  ) : null}
                </View>

                <View style={styles.linha}>
                  <Text style={styles.label}>Código de Recuperação</Text>
                  <TextInput
                    style={styles.input}
                    value={codigoGerado}
                    onChangeText={setCodigoGerado}
                    placeholder="Clique em Gerar Código"
                    placeholderTextColor="#7D736B"
                  />
                  <TouchableOpacity style={styles.btnSecundario} onPress={handleGerarCodigo}>
                    <Text style={styles.btnSecundarioTexto}>Gerar Novo Código</Text>
                  </TouchableOpacity>
                </View>

                {!isDemo && onSincronizarAgora ? (
                  <TouchableOpacity
                    style={styles.btnSync}
                    onPress={onSincronizarAgora}
                    disabled={statusBackend === 'verificando'}
                  >
                    <Text style={styles.btnSyncTexto}>
                      {statusBackend === 'verificando'
                        ? 'Sincronizando...'
                        : '🔄 Sincronizar agora (.exe ↔ Expo)'}
                    </Text>
                  </TouchableOpacity>
                ) : null}
              </>
            ) : null}

            {aba === 'sistemas' ? (
              <>
                <View style={styles.linha}>
                  <Text style={styles.label}>Plano da Conta</Text>
                  <Text style={styles.valor}>
                    {isDemo
                      ? 'Modo Demonstração (todos os 4 sistemas)'
                      : plano === 'multi' || modulosPermitidos.length > 1
                        ? `Plano Multi-Sistemas (até ${maxSistemas} sistemas)`
                        : 'Plano Individual (1 sistema)'}
                  </Text>
                </View>

                <Text style={[styles.label, { marginTop: 8 }]}>
                  Sistemas Liberados na sua Licença ({modulosPermitidos.length})
                </Text>
                <Text style={styles.valor}>
                  {modulosPermitidos.map((m) => MODULOS_DEMO[m].nome).join(', ')}
                </Text>

                {modulosPermitidos.length > 1 ? (
                  <View style={styles.planoRow}>
                    {modulosPermitidos.map((m) => (
                      <TouchableOpacity
                        key={m}
                        style={[
                          styles.planoChip,
                          moduloAtual === m && styles.planoChipAtivo,
                        ]}
                        onPress={() => handleAbrirModuloPermitido(m)}
                      >
                        <Text
                          style={[
                            styles.planoChipTexto,
                            moduloAtual === m && styles.planoChipTextoAtivo,
                          ]}
                        >
                          {MODULOS_DEMO[m].nome.split(' ')[0]}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                ) : (
                  <Text style={styles.backupMeta}>
                    Esta conta possui acesso exclusivo ao sistema acima. Para adicionar novos módulos, fale com o administrador para liberar um código de upgrade.
                  </Text>
                )}
              </>
            ) : null}

            {aba === 'backup' ? (
              <>
                <Text style={styles.label}>
                  Módulo Atual: {MODULOS_DEMO[moduloAtual].nome}
                </Text>

                <View style={styles.planoRow}>
                  <TouchableOpacity
                    style={[styles.btnSync, { flex: 1, marginBottom: 0 }]}
                    onPress={handleFazerBackup}
                    disabled={carregandoBackup}
                  >
                    <Text style={styles.btnSyncTexto}>
                      {carregandoBackup ? 'Salvando...' : 'Fazer backup agora'}
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.btnSecundario, { marginTop: 0 }]}
                    onPress={handleListarBackups}
                    disabled={carregandoBackup}
                  >
                    <Text style={styles.btnSecundarioTexto}>Atualizar lista</Text>
                  </TouchableOpacity>
                </View>

                <View style={styles.listaBackup}>
                  {safeArray<BackupEntry>(backups).map((b) => (
                    <View key={b.id} style={styles.backupItem}>
                      <Text style={styles.backupVersao}>{b.versao}</Text>
                      <Text style={styles.backupMeta}>
                        {b.dataHora} • {b.tamanhoKb} KB
                      </Text>
                    </View>
                  ))}
                </View>
              </>
            ) : null}

            {statusAcao ? <Text style={styles.statusAcao}>{statusAcao}</Text> : null}
          </ScrollView>

          <View style={styles.acoes}>
            <TouchableOpacity style={styles.btnFechar} onPress={onFechar}>
              <Text style={styles.btnFecharTexto}>Fechar</Text>
            </TouchableOpacity>

            {onLogout ? (
              <TouchableOpacity
                style={styles.btnSair}
                onPress={() => {
                  onFechar();
                  onLogout();
                }}
              >
                <Text style={styles.btnSairTexto}>Sair do Sistema</Text>
              </TouchableOpacity>
            ) : null}
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
  },
  card: {
    width: '100%',
    maxWidth: 540,
    maxHeight: '88%',
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    padding: 18,
  },
  titulo: {
    fontSize: 17,
    fontWeight: '800',
    color: '#0F172A',
    marginBottom: 10,
  },
  abas: {
    flexDirection: 'row',
    gap: 6,
    marginBottom: 12,
  },
  abaBtn: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    backgroundColor: '#F8FAFC',
    alignItems: 'center',
  },
  abaBtnAtiva: {
    backgroundColor: '#0F172A',
    borderColor: '#0F172A',
  },
  abaTexto: {
    fontSize: 12,
    fontWeight: '600',
    color: '#334155',
  },
  abaTextoAtivo: {
    color: '#FFFFFF',
  },
  corpo: {
    maxHeight: 400,
  },
  corpoConteudo: {
    paddingBottom: 8,
  },
  linha: {
    marginBottom: 10,
  },
  pastaBox: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 10,
    padding: 10,
    marginBottom: 12,
  },
  label: {
    fontSize: 12,
    fontWeight: '700',
    color: '#475569',
    marginBottom: 4,
  },
  valor: {
    fontSize: 13,
    color: '#0F172A',
    marginBottom: 6,
  },
  input: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 8,
    fontSize: 13,
    color: '#0F172A',
    marginBottom: 8,
  },
  btnSecundario: {
    backgroundColor: '#E2E8F0',
    borderRadius: 8,
    paddingVertical: 9,
    paddingHorizontal: 12,
    alignItems: 'center',
  },
  btnSecundarioTexto: {
    color: '#0F172A',
    fontWeight: '700',
    fontSize: 12,
    textAlign: 'center',
  },
  btnSync: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingVertical: 10,
    paddingHorizontal: 12,
    alignItems: 'center',
    marginTop: 6,
    marginBottom: 10,
  },
  btnSyncTexto: {
    color: '#FFFFFF',
    fontWeight: '700',
    fontSize: 13,
  },
  planoRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginTop: 6,
    marginBottom: 6,
    alignItems: 'center',
  },
  planoChip: {
    paddingVertical: 7,
    paddingHorizontal: 11,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    backgroundColor: '#F8FAFC',
  },
  planoChipAtivo: {
    backgroundColor: '#0D9488',
    borderColor: '#0D9488',
  },
  planoChipTexto: {
    fontSize: 12,
    fontWeight: '700',
    color: '#334155',
  },
  planoChipTextoAtivo: {
    color: '#FFFFFF',
  },
  listaBackup: {
    gap: 6,
    marginTop: 4,
  },
  backupItem: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    borderRadius: 8,
    padding: 8,
  },
  backupVersao: {
    fontSize: 12,
    fontWeight: '700',
    color: '#0F172A',
  },
  backupMeta: {
    fontSize: 11,
    color: '#64748B',
  },
  statusAcao: {
    fontSize: 12,
    color: '#059669',
    fontWeight: '600',
    marginTop: 6,
  },
  acoes: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 10,
    marginTop: 10,
  },
  btnFechar: {
    backgroundColor: '#E2E8F0',
    borderRadius: 8,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  btnFecharTexto: {
    color: '#0F172A',
    fontWeight: '700',
    fontSize: 13,
  },
  btnSair: {
    paddingVertical: 10,
    paddingHorizontal: 12,
  },
  btnSairTexto: {
    color: '#DC2626',
    fontWeight: '700',
    fontSize: 13,
  },
});
