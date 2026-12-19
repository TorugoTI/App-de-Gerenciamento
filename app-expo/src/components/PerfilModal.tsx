import React from 'react';
import {
  Modal,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';

interface PerfilModalProps {
  visivel: boolean;
  usuarioEmail: string;
  uid: string;
  codigoUsuarioAtual?: string;
  statusBackend?: 'conectado' | 'sem_conexao' | 'verificando';
  onFechar: () => void;
  onSalvarCodigo?: (novoCodigo: string) => void;
  onSincronizarAgora?: () => void;
  onLogout?: () => void;
}

export function PerfilModal({
  visivel,
  usuarioEmail,
  uid,
  statusBackend = 'sem_conexao',
  onFechar,
  onSincronizarAgora,
  onLogout,
}: PerfilModalProps) {
  const isDemo = uid === 'demo' || uid === 'default';

  const statusLabel = isDemo
    ? 'Dados locais (modo demonstração)'
    : statusBackend === 'conectado'
      ? 'Sincronizado via backend'
      : statusBackend === 'verificando'
        ? 'Verificando conexão...'
        : 'Backend indisponível (sem conexão)';

  return (
    <Modal
      visible={visivel}
      transparent
      animationType="fade"
      onRequestClose={onFechar}
    >
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <Text style={styles.titulo}>Conta, Sistemas & Backup</Text>

          <View style={styles.linha}>
            <Text style={styles.label}>E-mail</Text>
            <Text style={styles.valor}>{usuarioEmail}</Text>
          </View>

          <View style={styles.linha}>
            <Text style={styles.label}>Modo</Text>
            <Text style={styles.valor}>
              {isDemo ? 'Demonstração (local)' : 'Conta sincronizada'}
            </Text>
          </View>

          <View style={styles.linha}>
            <Text style={styles.label}>Sincronização</Text>
            <Text style={styles.valor}>{statusLabel}</Text>
          </View>

          {!isDemo && onSincronizarAgora ? (
            <TouchableOpacity
              style={styles.btnSync}
              onPress={onSincronizarAgora}
              disabled={statusBackend === 'verificando'}
            >
              <Text style={styles.btnSyncTexto}>
                {statusBackend === 'verificando'
                  ? 'Conectando...'
                  : 'Testar / Sincronizar com backend'}
              </Text>
            </TouchableOpacity>
          ) : null}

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
    backgroundColor: 'rgba(38, 35, 32, 0.45)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  card: {
    width: '100%',
    maxWidth: 440,
    backgroundColor: '#F3EFE6',
    borderRadius: 10,
    borderWidth: 1,
    borderColor: '#D1C7BD',
    padding: 20,
  },
  titulo: {
    fontSize: 17,
    fontWeight: '700',
    color: '#3A3530',
    marginBottom: 14,
  },
  linha: {
    marginBottom: 10,
  },
  label: {
    fontSize: 12,
    fontWeight: '700',
    color: '#5C534E',
    marginBottom: 3,
  },
  valor: {
    fontSize: 14,
    color: '#3A3530',
  },
  btnSync: {
    backgroundColor: '#8CA485',
    borderRadius: 6,
    paddingVertical: 10,
    alignItems: 'center',
    marginTop: 6,
    marginBottom: 14,
  },
  btnSyncTexto: {
    color: '#262320',
    fontWeight: '700',
    fontSize: 13,
  },
  acoes: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 10,
    marginTop: 6,
  },
  btnFechar: {
    backgroundColor: '#D1C7BD',
    borderRadius: 6,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  btnFecharTexto: {
    color: '#3A3530',
    fontWeight: '700',
    fontSize: 13,
  },
  btnSair: {
    paddingVertical: 10,
    paddingHorizontal: 12,
  },
  btnSairTexto: {
    color: '#BA3C2A',
    fontWeight: '700',
    fontSize: 13,
  },
});