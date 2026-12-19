import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
  useWindowDimensions,
} from 'react-native';
import { ModulosOperacionaisView } from '../components/ModulosOperacionaisView';
import { PerfilModal } from '../components/PerfilModal';
import { PetShopModulosView } from '../components/PetShopModulosView';
import { MODULOS_ORDER } from '../mocks/demoData';
import { carregarDadosModulo } from '../services/dashboardService';
import {
  DadosModulo,
  ModuloId,
  SUBMENUS_POR_MODULO,
  SubmenuModulo,
} from '../types/modulos';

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
  onSalvarCodigoUsuario?: (novoCodigo: string) => void;
}

export function DashboardScreen({
  usuarioEmail = 'usuario@local',
  uid = 'default',
  codigoUsuario = '',
  idToken,
  onLogout,
  onSalvarCodigoUsuario,
}: DashboardScreenProps) {
  const [moduloAtivo, setModuloAtivo] = useState<ModuloId>('petshop');
  const [submenuAtivo, setSubmenuAtivo] = useState<SubmenuModulo>(
    SUBMENUS_POR_MODULO.petshop[0].id
  );
  const [codigoSync, setCodigoSync] = useState<string>(codigoUsuario);
  const [perfilAberto, setPerfilAberto] = useState<boolean>(false);
  const [dados, setDados] = useState<DadosModulo | null>(null);
  const [carregando, setCarregando] = useState<boolean>(false);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const { width } = useWindowDimensions();
  const isWide = width >= 820;

  useEffect(() => {
    setCodigoSync(codigoUsuario);
  }, [codigoUsuario]);

  const handleSelecionarModulo = (modulo: ModuloId) => {
    setModuloAtivo(modulo);
    setSubmenuAtivo(SUBMENUS_POR_MODULO[modulo][0].id);
  };

  const handleSalvarCodigo = (novoCodigo: string) => {
    setCodigoSync(novoCodigo);
    onSalvarCodigoUsuario?.(novoCodigo);
  };

  const buscarDados = useCallback(
    async (modulo: ModuloId) => {
      setCarregando(true);
      setErroCarga(null);
      try {
        const resultado = await carregarDadosModulo(
          modulo,
          uid,
          codigoSync,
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
    [uid, codigoSync, idToken]
  );

  useEffect(() => {
    buscarDados(moduloAtivo);
  }, [moduloAtivo, buscarDados]);

  const submenusAtuais = SUBMENUS_POR_MODULO[moduloAtivo];
  const submenuLabelAtual =
    submenusAtuais.find((s) => s.id === submenuAtivo)?.label ?? 'Atividades';

  const atividadesFiltradas = useMemo(() => {
    if (!dados) return [];
    const temAbaDefinida = dados.atividadesRecentes.some((item) => item.aba);
    if (!temAbaDefinida) return dados.atividadesRecentes;
    return dados.atividadesRecentes.filter((item) => item.aba === submenuAtivo);
  }, [dados, submenuAtivo]);

  const isPetShopOperacional =
  moduloAtivo === 'petshop' && submenuAtivo !== 'agenda';

  const isModuloOperacional =
    (moduloAtivo === 'pilates' &&
      (submenuAtivo === 'mensalidades' || submenuAtivo === 'matriculas')) ||
    (moduloAtivo === 'psicanalise' &&
      (submenuAtivo === 'analisandos' || submenuAtivo === 'gastos')) ||
    (moduloAtivo === 'pessoal' && submenuAtivo === 'conexoes');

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

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.submenuRow}
      >
        {submenusAtuais.map((sub) => {
          const ativa = sub.id === submenuAtivo;
          return (
            <TouchableOpacity
              key={sub.id}
              onPress={() => setSubmenuAtivo(sub.id)}
              style={[styles.submenuBtn, ativa && styles.submenuBtnAtivo]}
            >
              <Text
                style={[styles.submenuText, ativa && styles.submenuTextAtivo]}
              >
                {sub.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </ScrollView>

      {erroCarga ? (
        <View style={styles.avisoBox}>
          <Text style={styles.avisoTitulo}>Sem conexão com dados reais</Text>
          <Text style={styles.avisoTexto}>{erroCarga}</Text>
        </View>
      ) : null}

      {isPetShopOperacional ? (
        <PetShopModulosView
          submenu={
            submenuAtivo as
              | 'novo_cadastro'
              | 'cadastros'
              | 'estoque'
              | 'financeiro'
          }
          isDemo={uid === 'demo' || uid === 'default'}
          onAgendarServico={(novo) =>
            setDados((prev) =>
              prev
                ? {
                    ...prev,
                    atividadesRecentes: [novo, ...prev.atividadesRecentes],
                  }
                : prev
            )
          }
        />
      ) : isModuloOperacional ? (
        <ModulosOperacionaisView
          modulo={moduloAtivo as 'pilates' | 'psicanalise' | 'pessoal'}
          submenu={submenuAtivo}
          isDemo={uid === 'demo' || uid === 'default'}
        />
      ) : (
        dados && (
    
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
              <Text style={styles.sectionTitle}>{submenuLabelAtual}</Text>
              {atividadesFiltradas.length === 0 ? (
                <Text style={styles.vazioTexto}>
                  Nenhuma atividade encontrada para esta aba.
                </Text>
              ) : (
                atividadesFiltradas.map((item) => (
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
        )
      )}

      <Text style={styles.footer}>
        App-Controle Multi • Desktop (.exe) + Mobile & Web (Expo)
      </Text>
    </ScrollView>
  );

  return (
    <SafeAreaView style={styles.safe}>
      <View style={[styles.shell, isWide && styles.shellWide]}>
        <View
          style={[
            styles.sidebar,
            isWide ? styles.sidebarWide : styles.sidebarMobile,
          ]}
        >
          <View>
            <Text style={styles.logo}>GESTÃO MULTI</Text>
            <Text style={styles.usuarioEmail} numberOfLines={1}>
              {usuarioEmail}
            </Text>

            <TouchableOpacity
              style={styles.btnPerfil}
              onPress={() => setPerfilAberto(true)}
            >
              <Text style={styles.btnPerfilTexto}>👤 Conta, Sistemas & Backup</Text>
            </TouchableOpacity>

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
                    onPress={() => handleSelecionarModulo(id)}
                    style={[
                      styles.navBtn,
                      !isWide && styles.navBtnMobile,
                      ativo && styles.navBtnAtivo,
                    ]}
                  >
                    <Text
                      style={[
                        styles.navBtnText,
                        ativo && styles.navBtnTextAtivo,
                      ]}
                    >
                      {label}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          </View>

          {onLogout ? (
            <TouchableOpacity style={styles.btnSair} onPress={onLogout}>
              <Text style={styles.btnSairTexto}>🚪 Sair do Sistema</Text>
            </TouchableOpacity>
          ) : null}
        </View>

        <View style={styles.contentArea}>{renderConteudoPrincipal()}</View>
      </View>

      <PerfilModal
        visivel={perfilAberto}
        usuarioEmail={usuarioEmail}
        uid={uid}
        codigoUsuarioAtual={codigoSync}
        onFechar={() => setPerfilAberto(false)}
        onSalvarCodigo={handleSalvarCodigo}
        onLogout={onLogout}
      />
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
    marginBottom: 10,
  },
  btnPerfil: {
    backgroundColor: '#E6DFD5',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    paddingVertical: 9,
    paddingHorizontal: 10,
    marginBottom: 12,
    alignItems: 'center',
  },
  btnPerfilTexto: {
    color: '#3A3530',
    fontSize: 12,
    fontWeight: '700',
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
    marginBottom: 14,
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
  submenuRow: {
    gap: 8,
    marginBottom: 16,
    paddingVertical: 2,
  },
  submenuBtn: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    paddingVertical: 8,
    paddingHorizontal: 12,
  },
  submenuBtnAtivo: {
    backgroundColor: '#3A3530',
    borderColor: '#3A3530',
  },
  submenuText: {
    color: '#3A3530',
    fontSize: 12,
    fontWeight: '600',
  },
  submenuTextAtivo: {
    color: '#F3EFE6',
    fontWeight: '700',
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