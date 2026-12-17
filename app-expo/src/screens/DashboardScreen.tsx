import React, { useCallback, useEffect, useState } from 'react';
import {
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
  useWindowDimensions,
} from 'react-native';
import { MODULOS_ORDER } from '../mocks/demoData';
import { carregarDadosModulo } from '../services/dashboardService';
import { DadosModulo, ModuloId } from '../types/modulos';

const COR_DESTAQUE: Record<string, string> = {
  verde: '#2E7D32',
  azul: '#2980B9',
  ambar: '#B7791F',
  neutro: '#3A3530',
};

interface DashboardScreenProps {
  usuarioEmail?: string;
  uid?: string;
  codigoUsuario?: string;
  idToken?: string;
  onLogout?: () => void;
}

export function DashboardScreen({
  usuarioEmail = 'usuario@local',
  uid = 'default',
  codigoUsuario = '',
  idToken,
  onLogout,
}: DashboardScreenProps) {
  const [moduloAtivo, setModuloAtivo] = useState<ModuloId>('petshop');
  const [dados, setDados] = useState<DadosModulo | null>(null);
  const [carregando, setCarregando] = useState<boolean>(false);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const { width } = useWindowDimensions();
  const isWide = width >= 820;

  const buscarDados = useCallback(
    async (modulo: ModuloId) => {
      setCarregando(true);
      setErroCarga(null);
      try {
        const resultado = await carregarDadosModulo(
          modulo,
          uid,
          codigoUsuario,
          idToken
        );
        setDados(resultado);
      } catch (err) {
        setDados(null);
        setErroCarga(
          err instanceof Error
            ? err.message
            : 'Não foi possível carregar os dados do módulo.'
        );
      } finally {
        setCarregando(false);
      }
    },
    [uid, codigoUsuario, idToken]
  );

  useEffect(() => {
    buscarDados(moduloAtivo);
  }, [moduloAtivo, buscarDados]);

  const renderConteudoPrincipal = () => (
    <ScrollView contentContainerStyle={styles.mainContent}>
      <View style={styles.topBar}>
        <View style={styles.faturamentoCard}>
          <Text style={styles.faturamentoTitulo}>
            {dados ? `🟢 ${dados.nome}` : '🟢 Painel Operacional'}
          </Text>
          <Text style={styles.faturamentoSub}>
            {dados
              ? dados.descricao
              : 'Conecte o backend real para exibir os dados ao vivo'}
          </Text>
        </View>

        <TouchableOpacity
          style={styles.btnAtualizar}
          onPress={() => buscarDados(moduloAtivo)}
        >
          <Text style={styles.btnAtualizarTexto}>
            {carregando ? 'Atualizando...' : '🔄 Atualizar Dados'}
          </Text>
        </TouchableOpacity>
      </View>

      {erroCarga ? (
        <View style={styles.avisoBox}>
          <Text style={styles.avisoTitulo}>Sem conexão com dados reais</Text>
          <Text style={styles.avisoTexto}>{erroCarga}</Text>
        </View>
      ) : null}

      {dados && (
        <>
          <View style={styles.grid}>
            {dados.indicadores.map((ind) => (
              <View key={ind.label} style={styles.card}>
                <Text style={styles.cardLabel}>{ind.label}</Text>
                <Text
                  style={[
                    styles.cardValor,
                    { color: COR_DESTAQUE[ind.destaque || 'neutro'] },
                  ]}
                >
                  {ind.valor}
                </Text>
                <Text style={styles.cardDetalhe}>{ind.detalhe}</Text>
              </View>
            ))}
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Atividades Recentes</Text>
            {dados.atividadesRecentes.length === 0 ? (
              <Text style={styles.vazioTexto}>
                Nenhuma atividade encontrada para este módulo.
              </Text>
            ) : (
              dados.atividadesRecentes.map((item) => (
                <View key={item.id} style={styles.listItem}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.itemTitulo}>{item.titulo}</Text>
                    <Text style={styles.itemSubtitulo}>{item.subtitulo}</Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    {item.valor ? (
                      <Text style={styles.itemValor}>{item.valor}</Text>
                    ) : null}
                    <Text style={styles.itemStatus}>{item.status}</Text>
                  </View>
                </View>
              ))
            )}
          </View>
        </>
      )}

      <Text style={styles.footer}>
        App-Controle Multi • Desktop (.exe) + Mobile & Web (Expo)
      </Text>
    </ScrollView>
  );

  return (
    <SafeAreaView style={styles.safe}>
      <View style={[styles.shell, isWide && styles.shellWide]}>
        <View style={[styles.sidebar, isWide ? styles.sidebarWide : styles.sidebarMobile]}>
          <Text style={styles.logo}>GESTÃO MULTI</Text>
          <Text style={styles.usuarioEmail} numberOfLines={1}>
            {usuarioEmail}
          </Text>

          <ScrollView
            horizontal={!isWide}
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={isWide ? styles.navColumn : styles.navRow}
          >
            {MODULOS_ORDER.map((id) => {
              const ativo = id === moduloAtivo;
              const label =
                id === 'petshop'
                  ? 'Pet Shop'
                  : id === 'pilates'
                  ? 'Pilates'
                  : id === 'psicanalise'
                  ? 'Psicanálise'
                  : 'Pessoal';
              return (
                <TouchableOpacity
                  key={id}
                  onPress={() => setModuloAtivo(id)}
                  style={[
                    styles.navBtn,
                    !isWide && styles.navBtnMobile,
                    ativo && styles.navBtnAtivo,
                  ]}
                >
                  <Text
                    style={[styles.navBtnText, ativo && styles.navBtnTextAtivo]}
                  >
                    {label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </ScrollView>

          {onLogout ? (
            <TouchableOpacity style={styles.btnSair} onPress={onLogout}>
              <Text style={styles.btnSairTexto}>🚪 Sair do Sistema</Text>
            </TouchableOpacity>
          ) : null}
        </View>

        <View style={styles.contentArea}>{renderConteudoPrincipal()}</View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#EFECE6',
  },
  shell: {
    flex: 1,
    backgroundColor: '#EFECE6',
  },
  shellWide: {
    flexDirection: 'row',
  },
  sidebar: {
    backgroundColor: '#F3EFE6',
    borderColor: '#D1C7BD',
    padding: 14,
  },
  sidebarWide: {
    width: 245,
    borderRightWidth: 1,
    justifyContent: 'space-between',
  },
  sidebarMobile: {
    borderBottomWidth: 1,
  },
  logo: {
    fontSize: 16,
    fontWeight: '700',
    color: '#3A3530',
    textAlign: 'center',
    marginBottom: 4,
  },
  usuarioEmail: {
    fontSize: 12,
    color: '#5C534E',
    textAlign: 'center',
    marginBottom: 12,
  },
  navColumn: {
    gap: 8,
  },
  navRow: {
    gap: 8,
    paddingVertical: 2,
  },
  navBtn: {
    paddingVertical: 11,
    paddingHorizontal: 14,
    borderRadius: 6,
    backgroundColor: 'transparent',
  },
  navBtnMobile: {
    backgroundColor: '#E6DFD5',
  },
  navBtnAtivo: {
    backgroundColor: '#8CA485',
  },
  navBtnText: {
    color: '#3A3530',
    fontSize: 14,
    fontWeight: '600',
  },
  navBtnTextAtivo: {
    color: '#262320',
    fontWeight: '700',
  },
  btnSair: {
    marginTop: 12,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 6,
  },
  btnSairTexto: {
    color: '#BA3C2A',
    fontWeight: '700',
    fontSize: 13,
  },
  contentArea: {
    flex: 1,
    backgroundColor: '#EFECE6',
  },
  mainContent: {
    padding: 20,
    maxWidth: 1120,
    width: '100%',
    alignSelf: 'center',
  },
  topBar: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
    marginBottom: 18,
    alignItems: 'stretch',
  },
  faturamentoCard: {
    flex: 1,
    minWidth: 260,
    backgroundColor: '#8CA485',
    borderRadius: 10,
    padding: 16,
  },
  faturamentoTitulo: {
    fontSize: 16,
    fontWeight: '700',
    color: '#3A3530',
  },
  faturamentoSub: {
    fontSize: 13,
    color: '#3A3530',
    marginTop: 4,
  },
  btnAtualizar: {
    backgroundColor: '#D1C7BD',
    borderRadius: 10,
    paddingHorizontal: 18,
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: 54,
  },
  btnAtualizarTexto: {
    color: '#3A3530',
    fontWeight: '700',
    fontSize: 13,
  },
  avisoBox: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderLeftWidth: 4,
    borderLeftColor: '#BA3C2A',
    borderRadius: 8,
    padding: 14,
    marginBottom: 18,
  },
  avisoTitulo: {
    color: '#3A3530',
    fontWeight: '700',
    fontSize: 14,
    marginBottom: 4,
  },
  avisoTexto: {
    color: '#5C534E',
    fontSize: 13,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
    marginBottom: 18,
  },
  card: {
    flexGrow: 1,
    minWidth: 200,
    backgroundColor: '#FFFFFF',
    borderRadius: 8,
    padding: 14,
    borderWidth: 1,
    borderColor: '#D1C7BD',
  },
  cardLabel: {
    color: '#5C534E',
    fontSize: 12,
    fontWeight: '700',
  },
  cardValor: {
    fontSize: 22,
    fontWeight: '700',
    marginTop: 6,
  },
  cardDetalhe: {
    color: '#5C534E',
    fontSize: 12,
    marginTop: 4,
  },
  section: {
    backgroundColor: '#FFFFFF',
    borderRadius: 8,
    padding: 16,
    borderWidth: 1,
    borderColor: '#D1C7BD',
  },
  sectionTitle: {
    color: '#3A3530',
    fontSize: 16,
    fontWeight: '700',
    marginBottom: 10,
  },
  vazioTexto: {
    color: '#5C534E',
    fontSize: 13,
  },
  listItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: '#EAE4DC',
    gap: 10,
  },
  itemTitulo: {
    color: '#3A3530',
    fontSize: 14,
    fontWeight: '700',
  },
  itemSubtitulo: {
    color: '#5C534E',
    fontSize: 12,
    marginTop: 2,
  },
  itemValor: {
    color: '#2E7D32',
    fontSize: 14,
    fontWeight: '700',
  },
  itemStatus: {
    color: '#5C534E',
    fontSize: 12,
    marginTop: 2,
  },
  footer: {
    textAlign: 'center',
    color: '#5C534E',
    fontSize: 11,
    marginTop: 22,
    marginBottom: 10,
  },
});