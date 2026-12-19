import React, { useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { ModuloId, SubmenuModulo } from '../types/modulos';
import {
  formatDataBR,
  formatDiaVencimento,
  formatInteiro,
  formatMoedaBRL,
  formatTelefone,
  isEmailValido,
  sanitizeEmail,
} from '../utils/masks';

interface MensalidadeItem {
  id: string;
  aluno: string;
  modalidade: string;
  competencia: string;
  vencimento: string;
  valor: number;
  status: 'Pago' | 'Pendente';
  formaPgto: string;
}

interface MatriculaItem {
  id: string;
  aluno: string;
  telefone: string;
  dataInicio: string;
  modalidade: string;
  tipoAula: string;
  frequencia: string;
  mensalidade: number;
  vencDia: number;
}

interface AnalisandoItem {
  id: string;
  nome: string;
  telefone: string;
  email: string;
  valorSessao: number;
  frequencia: string;
  notas: string;
}

interface GastoClinicoItem {
  id: string;
  descricao: string;
  categoria: string;
  data: string;
  valor: number;
}

interface ContaBancariaItem {
  id: string;
  instituicao: string;
  tipo: string;
  finalConta: string;
  limiteCartao: number;
  saldoAtual: number;
  status: string;
}

interface ModulosOperacionaisViewProps {
  modulo: Extract<ModuloId, 'pilates' | 'psicanalise' | 'pessoal'>;
  submenu: SubmenuModulo;
  isDemo?: boolean;
}

function formatBRL(valor: number): string {
  return `R$ ${valor.toFixed(2).replace('.', ',')}`;
}

export function parseMoeda(texto: string): number {
  const digitos = texto.replace(/\D/g, '');
  if (!digitos) return 0;
  const valor = parseInt(digitos, 10) / 100;
  return Number.isFinite(valor) && valor >= 0 ? valor : 0;
}

export function ModulosOperacionaisView({
  modulo,
  submenu,
  isDemo = true,
}: ModulosOperacionaisViewProps) {
  const [feedback, setFeedback] = useState('');

  const [mensalidades, setMensalidades] = useState<MensalidadeItem[]>(isDemo ? [
    {
      id: '1',
      aluno: 'Fernanda Lima',
      modalidade: 'Pilates Clínico',
      competencia: '2026-12',
      vencimento: '2026-12-10',
      valor: 320,
      status: 'Pago',
      formaPgto: 'Pix',
    },
    {
      id: '2',
      aluno: 'Lucas Oliveira',
      modalidade: 'Condicionamento',
      competencia: '2026-12',
      vencimento: '2026-12-15',
      valor: 280,
      status: 'Pendente',
      formaPgto: '',
    },
  ] : []);
  const [mensalidadeSelId, setMensalidadeSelId] = useState<string | null>(isDemo ? '2' : null);

  const [matriculas, setMatriculas] = useState<MatriculaItem[]>(isDemo ? [
    {
      id: '1',
      aluno: 'Fernanda Lima',
      telefone: '(27) 99900-1111',
      dataInicio: '2026-12-18',
      modalidade: 'Pilates Clássico',
      tipoAula: 'Aparelho',
      frequencia: '2x na semana',
      mensalidade: 320,
      vencDia: 10,
    },
    {
      id: '2',
      aluno: 'Lucas Oliveira',
      telefone: '(27) 99900-2222',
      dataInicio: '2026-12-18',
      modalidade: 'Condicionamento',
      tipoAula: 'Solo',
      frequencia: '3x na semana',
      mensalidade: 280,
      vencDia: 15,
    },
  ] : []);
  const [matriculaSelId, setMatriculaSelId] = useState<string | null>(null);
  const [matAluno, setMatAluno] = useState('');
  const [matTelefone, setMatTelefone] = useState('');
  const [matDataInicio, setMatDataInicio] = useState('18/12/2026');
  const [matModalidade, setMatModalidade] = useState('Pilates Clássico');
  const [matTipoAula, setMatTipoAula] = useState('Aparelho');
  const [matFrequencia, setMatFrequencia] = useState('1x na semana');
  const [matMensalidade, setMatMensalidade] = useState('R$ 300,00');
  const [matVencDia, setMatVencDia] = useState('10');

  const [analisandos, setAnalisandos] = useState<AnalisandoItem[]>(isDemo ? [
    {
      id: '1',
      nome: 'Mariana Costa',
      telefone: '(27) 99811-0001',
      email: 'mariana@exemplo.com',
      valorSessao: 180,
      frequencia: 'Semanal',
      notas: 'Atendimento presencial',
    },
    {
      id: '2',
      nome: 'Rafael Mendes',
      telefone: '(27) 99811-0002',
      email: 'rafael@exemplo.com',
      valorSessao: 200,
      frequencia: 'Quinzenal',
      notas: 'Sessões online',
    },
  ] : []);
  const [analisandoSelId, setAnalisandoSelId] = useState<string | null>(null);
  const [anaNome, setAnaNome] = useState('');
  const [anaTelefone, setAnaTelefone] = useState('');
  const [anaEmail, setAnaEmail] = useState('');
  const [anaValor, setAnaValor] = useState('R$ 150,00');
  const [anaFrequencia, setAnaFrequencia] = useState('Semanal');
  const [anaNotas, setAnaNotas] = useState('');

  const [gastos, setGastos] = useState<GastoClinicoItem[]>(isDemo ? [
    {
      id: '1',
      descricao: 'Sublocação de sala',
      categoria: 'Consultório / Sala',
      data: '2026-12-18',
      valor: 650,
    },
  ] : []);
  const [gastoSelId, setGastoSelId] = useState<string | null>(null);
  const [gastoDesc, setGastoDesc] = useState('');
  const [gastoCategoria, setGastoCategoria] = useState('Consultório / Sala');
  const [gastoValor, setGastoValor] = useState('R$ 0,00');
  const [gastoData, setGastoData] = useState('18/12/2026');

  const [contas, setContas] = useState<ContaBancariaItem[]>(isDemo ? [
    {
      id: '2',
      instituicao: 'Itaú',
      tipo: 'Conta Corrente',
      finalConta: '9012',
      limiteCartao: 0,
      saldoAtual: 3100,
      status: 'Conectado',
    },
    {
      id: '1',
      instituicao: 'Nubank',
      tipo: 'Conta Corrente + Cartão',
      finalConta: '4821',
      limiteCartao: 5000,
      saldoAtual: 4250,
      status: 'Conectado',
    },
  ] : []);
  const [contaSelId, setContaSelId] = useState<string | null>(null);
  const [instituicao, setInstituicao] = useState('');
  const [tipoConta, setTipoConta] = useState('Conta Corrente + Cartão');
  const [finalConta, setFinalConta] = useState('');
  const [limiteCartao, setLimiteCartao] = useState('R$ 0,00');
  const [saldoInicial, setSaldoInicial] = useState('R$ 0,00');

  const confirmarPagamentoMensal = () => {
    if (!mensalidadeSelId) return;
    setMensalidades((prev) =>
      prev.map((m) =>
        m.id === mensalidadeSelId
          ? { ...m, status: 'Pago', formaPgto: m.formaPgto || 'Pix' }
          : m
      )
    );
    setFeedback('Pagamento mensal confirmado.');
  };

  const gerarMensalidadesMes = () => {
    const existentes = new Set(mensalidades.map((m) => m.aluno));
    const novos: MensalidadeItem[] = matriculas
      .filter((mat) => !existentes.has(mat.aluno))
      .map((mat) => ({
        id: `${Date.now()}-${mat.id}`,
        aluno: mat.aluno,
        modalidade: mat.modalidade,
        competencia: '2026-12',
        vencimento: `2026-12-${String(mat.vencDia).padStart(2, '0')}`,
        valor: mat.mensalidade,
        status: 'Pendente',
        formaPgto: '',
      }));
    if (novos.length === 0) {
      setFeedback('Mensalidades de 2026-12 já geradas para os alunos ativos.');
      return;
    }
    setMensalidades((prev) => [...prev, ...novos]);
    setFeedback(`${novos.length} mensalidade(s) gerada(s).`);
  };

  const concluirMatricula = () => {
    if (!matAluno.trim()) {
      setFeedback('Informe o nome completo do aluno.');
      return;
    }
    const nova: MatriculaItem = {
      id: String(Date.now()),
      aluno: matAluno.trim(),
      telefone: formatTelefone(matTelefone),
      dataInicio: formatDataBR(matDataInicio) || '18/12/2026',
      modalidade: matModalidade,
      tipoAula: matTipoAula,
      frequencia: matFrequencia,
      mensalidade: parseMoeda(matMensalidade),
      vencDia: Math.min(28, Math.max(1, parseInt(matVencDia, 10) || 10)),
    };
    setMatriculas((prev) => [...prev, nova]);
    setMatAluno('');
    setMatTelefone('');
    setMatMensalidade('R$ 300,00');
    setFeedback(`Matrícula de "${nova.aluno}" concluída.`);
  };

  const cadastrarAnalisando = () => {
    if (!anaNome.trim()) {
      setFeedback('Informe o nome do analisando.');
      return;
    }
    const emailLimpo = anaEmail.trim().toLowerCase();
      if (!isEmailValido(emailLimpo)) {
        setFeedback('Informe um e-mail válido para o analisando (ex.: nome@dominio.com).');
        return;
      }

      const novo: AnalisandoItem = {
        id: String(Date.now()),
        nome: anaNome.trim(),
        telefone: formatTelefone(anaTelefone),
        email: emailLimpo,
        valorSessao: parseMoeda(anaValor),
        frequencia: anaFrequencia,
        notas: anaNotas.trim(),
      };
      setAnalisandos((prev) => [...prev, novo]);
      setAnaNome('');
      setAnaTelefone('');
      setAnaEmail('');
      setAnaNotas('');
      setFeedback(`Analisando "${novo.nome}" cadastrado.`);
  };

  const registrarGastoClinico = () => {
    if (!gastoDesc.trim()) {
      setFeedback('Informe a descrição do gasto.');
      return;
    }
    const nova: GastoClinicoItem = {
      id: String(Date.now()),
      descricao: gastoDesc.trim(),
      categoria: gastoCategoria,
      data: formatDataBR(gastoData) || '18/12/2026',
      valor: parseMoeda(gastoValor),
    };
    setGastos((prev) => [...prev, nova]);
    setGastoDesc('');
    setGastoValor('R$ 0,00');
    setFeedback('Gasto clínico registrado.');
  };

  const conectarConta = () => {
    if (!instituicao.trim()) {
      setFeedback('Informe a instituição financeira.');
      return;
    }
    const finalLimpo = finalConta.replace(/\D/g, '').slice(0, 4) || '0000';
    const nova: ContaBancariaItem = {
      id: String(Date.now()),
      instituicao: instituicao.trim(),
      tipo: tipoConta,
      finalConta: finalLimpo,
      limiteCartao: parseMoeda(limiteCartao),
      saldoAtual: parseMoeda(saldoInicial),
      status: 'Conectado',
    };
    setContas((prev) => [...prev, nova]);
    setInstituicao('');
    setFinalConta('');
    setLimiteCartao('R$ 0,00');
    setSaldoInicial('R$ 0,00');
    setFeedback(`Conta "${nova.instituicao}" adicionada na sessão local.`);
  };

  return (
    <View style={styles.wrapper}>
      {feedback ? (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackTexto}>
            {feedback} {isDemo ? '(estado local da demo)' : ''}
          </Text>
        </View>
      ) : null}

      {modulo === 'pilates' && submenu === 'mensalidades' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Pagamento Mensal — Pilates</Text>
          <View style={styles.actionsRow}>
            <TouchableOpacity style={styles.btnNeutro} onPress={gerarMensalidadesMes}>
              <Text style={styles.btnNeutroTexto}>
                Gerar Mensalidades do Mês Atual para Todos Ativos
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={styles.btnVerde}
              onPress={confirmarPagamentoMensal}
            >
              <Text style={styles.btnBrancoTexto}>
                Confirmar Pagamento Mensal Selecionado
              </Text>
            </TouchableOpacity>
          </View>

          {mensalidades.map((m) => {
            const sel = m.id === mensalidadeSelId;
            return (
              <TouchableOpacity
                key={m.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setMensalidadeSelId(m.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>
                    {m.aluno} • {m.modalidade}
                  </Text>
                  <Text style={styles.linhaSub}>
                    Comp.: {m.competencia} • Venc.: {m.vencimento} •{' '}
                    {m.formaPgto || 'Sem pgto'}
                  </Text>
                </View>
                <View style={{ alignItems: 'flex-end' }}>
                  <Text style={styles.linhaValor}>{formatBRL(m.valor)}</Text>
                  <Text
                    style={[
                      styles.linhaStatus,
                      { color: m.status === 'Pago' ? '#2E7D32' : '#BA3C2A' },
                    ]}
                  >
                    {m.status}
                  </Text>
                </View>
              </TouchableOpacity>
            );
          })}
        </View>
      )}

      {modulo === 'pilates' && submenu === 'matriculas' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Matrículas & Modalidades</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Nova Matrícula de Pilates</Text>
            <TextInput
              style={styles.input}
              placeholder="Nome completo do aluno"
              value={matAluno}
              onChangeText={setMatAluno}
            />
            <TextInput
              style={styles.input}
              placeholder="(00) 00000-0000"
              value={matTelefone}
              onChangeText={(text) => setMatTelefone(formatTelefone(text))}
              keyboardType="phone-pad"
            />
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={matDataInicio}
                onChangeText={(text) => setMatDataInicio(formatDataBR(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={matMensalidade}
                onChangeText={(text) => setMatMensalidade(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 80 }]}
                value={matVencDia}
                onChangeText={(text) => setMatVencDia(formatDiaVencimento(text))}
                keyboardType="numeric"
              />
            </View>
            <View style={styles.chips}>
              {['Pilates Clássico', 'Condicionamento'].map((mod) => (
                <TouchableOpacity
                  key={mod}
                  style={[styles.chip, matModalidade === mod && styles.chipAtivo]}
                  onPress={() => setMatModalidade(mod)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matModalidade === mod && styles.chipTextoAtivo,
                    ]}
                  >
                    {mod}
                  </Text>
                </TouchableOpacity>
              ))}
              {['Aparelho', 'Solo'].map((tipo) => (
                <TouchableOpacity
                  key={tipo}
                  style={[styles.chip, matTipoAula === tipo && styles.chipAtivo]}
                  onPress={() => setMatTipoAula(tipo)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matTipoAula === tipo && styles.chipTextoAtivo,
                    ]}
                  >
                    {tipo}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <View style={styles.chips}>
              {['1x na semana', '2x na semana', '3x na semana'].map((freq) => (
                <TouchableOpacity
                  key={freq}
                  style={[
                    styles.chip,
                    matFrequencia === freq && styles.chipAtivo,
                  ]}
                  onPress={() => setMatFrequencia(freq)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      matFrequencia === freq && styles.chipTextoAtivo,
                    ]}
                  >
                    {freq}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <TouchableOpacity style={styles.btnPrimario} onPress={concluirMatricula}>
              <Text style={styles.btnPrimarioTexto}>Concluir Matrícula</Text>
            </TouchableOpacity>
          </View>

          {matriculas.map((m) => {
            const sel = m.id === matriculaSelId;
            return (
              <TouchableOpacity
                key={m.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setMatriculaSelId(m.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{m.aluno}</Text>
                  <Text style={styles.linhaSub}>
                    {m.modalidade} • {m.tipoAula} • {m.frequencia} • Venc. dia{' '}
                    {m.vencDia}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(m.mensalidade)}</Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !matriculaSelId && styles.disabled]}
            disabled={!matriculaSelId}
            onPress={() => {
              setMatriculas((prev) =>
                prev.filter((item) => item.id !== matriculaSelId)
              );
              setMatriculaSelId(null);
              setFeedback('Matrícula excluída.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Matrícula</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'psicanalise' && submenu === 'analisandos' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Analisandos / Pacientes</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Novo Analisando</Text>
            <TextInput
              style={styles.input}
              placeholder="Nome completo"
              value={anaNome}
              onChangeText={setAnaNome}
            />
            <View style={styles.inline}>
              <TextInput
                style={styles.input}
                placeholder="(00) 00000-0000"
                value={anaTelefone}
                onChangeText={(text) => setAnaTelefone(formatTelefone(text))}
                keyboardType="phone-pad"
                maxLength={15}
              />
              <TextInput
                style={[styles.input, { flex: 1 }]}
                placeholder="email@exemplo.com"
                value={anaEmail}
                onChangeText={(text) => setAnaEmail(sanitizeEmail(text))}
                keyboardType="email-address"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { width: 130 }]}
                value={anaValor}
                onChangeText={(text) => setAnaValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              {['Semanal', 'Quinzenal'].map((freq) => (
                <TouchableOpacity
                  key={freq}
                  style={[styles.chip, anaFrequencia === freq && styles.chipAtivo]}
                  onPress={() => setAnaFrequencia(freq)}
                >
                  <Text
                    style={[
                      styles.chipTexto,
                      anaFrequencia === freq && styles.chipTextoAtivo,
                    ]}
                  >
                    {freq}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            <TextInput
              style={styles.input}
              placeholder="Observações iniciais"
              value={anaNotas}
              onChangeText={setAnaNotas}
            />
            <TouchableOpacity
              style={styles.btnPrimario}
              onPress={cadastrarAnalisando}
            >
              <Text style={styles.btnPrimarioTexto}>Cadastrar Analisando</Text>
            </TouchableOpacity>
          </View>

          {analisandos.map((a) => {
            const sel = a.id === analisandoSelId;
            return (
              <TouchableOpacity
                key={a.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setAnalisandoSelId(a.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{a.nome}</Text>
                  <Text style={styles.linhaSub}>
                    {a.frequencia} • {a.telefone} • {a.email}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(a.valorSessao)}</Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !analisandoSelId && styles.disabled]}
            disabled={!analisandoSelId}
            onPress={() => {
              setAnalisandos((prev) =>
                prev.filter((item) => item.id !== analisandoSelId)
              );
              setAnalisandoSelId(null);
              setFeedback('Analisando excluído.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Analisando</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'psicanalise' && submenu === 'gastos' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Levantamento de Gastos</Text>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Registrar Gasto Clínico</Text>
            <TextInput
              style={styles.input}
              placeholder="Ex: Aluguel sala, Supervisão"
              value={gastoDesc}
              onChangeText={setGastoDesc}
            />
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={gastoCategoria}
                onChangeText={setGastoCategoria}
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={gastoValor}
                onChangeText={(text) => setGastoValor(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                value={gastoData}
                onChangeText={(text) => setGastoData(formatDataBR(text))}
                keyboardType="numeric"
              />
            </View>
            <TouchableOpacity
              style={styles.btnPrimario}
              onPress={registrarGastoClinico}
            >
              <Text style={styles.btnPrimarioTexto}>Registrar Gasto</Text>
            </TouchableOpacity>
          </View>

          {gastos.map((g) => {
            const sel = g.id === gastoSelId;
            return (
              <TouchableOpacity
                key={g.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setGastoSelId(g.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>{g.descricao}</Text>
                  <Text style={styles.linhaSub}>
                    {g.categoria} • {g.data}
                  </Text>
                </View>
                <Text style={[styles.linhaValor, { color: '#BA3C2A' }]}>
                  {formatBRL(g.valor)}
                </Text>
              </TouchableOpacity>
            );
          })}

          <TouchableOpacity
            style={[styles.btnPerigo, !gastoSelId && styles.disabled]}
            disabled={!gastoSelId}
            onPress={() => {
              setGastos((prev) => prev.filter((item) => item.id !== gastoSelId));
              setGastoSelId(null);
              setFeedback('Gasto excluído.');
            }}
          >
            <Text style={styles.btnBrancoTexto}>Excluir Gasto</Text>
          </TouchableOpacity>
        </View>
      )}

      {modulo === 'pessoal' && submenu === 'conexoes' && (
        <View style={styles.card}>
          <Text style={styles.titulo}>Conexões Bancárias & Cartões</Text>
          <View style={styles.segurancaBox}>
            <Text style={styles.segurancaTexto}>
              Segurança Bancária: credenciais ficam apenas na sessão local deste
              dispositivo e nunca vão para o backup na nuvem.
            </Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.subtituloForm}>Adicionar Conta / Cartão</Text>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                placeholder="Ex: Nubank, Itaú, Inter"
                value={instituicao}
                onChangeText={setInstituicao}
              />
              <TextInput
                style={[styles.input, { width: 100 }]}
                placeholder="Final"
                value={finalConta}
                onChangeText={(text) => setFinalConta(formatInteiro(text, 4))}
                keyboardType="numeric"
              />
            </View>
            <View style={styles.inline}>
              <TextInput
                style={[styles.input, { flex: 1 }]}
                value={tipoConta}
                onChangeText={setTipoConta}
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                placeholder="Limite"
                value={limiteCartao}
                onChangeText={(text) => setLimiteCartao(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
              <TextInput
                style={[styles.input, { width: 120 }]}
                placeholder="Saldo"
                value={saldoInicial}
                onChangeText={(text) => setSaldoInicial(formatMoedaBRL(text))}
                keyboardType="numeric"
              />
            </View>
            <TouchableOpacity style={styles.btnPrimario} onPress={conectarConta}>
              <Text style={styles.btnPrimarioTexto}>Conectar Conta</Text>
            </TouchableOpacity>
          </View>

          {contas.map((c) => {
            const sel = c.id === contaSelId;
            return (
              <TouchableOpacity
                key={c.id}
                style={[styles.linha, sel && styles.linhaSel]}
                onPress={() => setContaSelId(c.id)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTitulo}>
                    {c.instituicao} • Final {c.finalConta}
                  </Text>
                  <Text style={styles.linhaSub}>
                    {c.tipo} • Limite: {formatBRL(c.limiteCartao)} • {c.status}
                  </Text>
                </View>
                <Text style={styles.linhaValor}>{formatBRL(c.saldoAtual)}</Text>
              </TouchableOpacity>
            );
          })}

          <View style={styles.actionsRow}>
            <TouchableOpacity
              style={styles.btnVerde}
              onPress={() => setFeedback('Sessão bancária renovada localmente.')}
            >
              <Text style={styles.btnBrancoTexto}>
                Conectar / Renovar Sessão Bancária
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.btnPerigo, !contaSelId && styles.disabled]}
              disabled={!contaSelId}
              onPress={() => {
                setContas((prev) => prev.filter((item) => item.id !== contaSelId));
                setContaSelId(null);
                setFeedback('Conta removida.');
              }}
            >
              <Text style={styles.btnBrancoTexto}>Remover Conta</Text>
            </TouchableOpacity>
          </View>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: 12 },
  feedbackBox: {
    backgroundColor: '#E8EFE6',
    borderWidth: 1,
    borderColor: '#8CA485',
    borderRadius: 8,
    padding: 10,
  },
  feedbackTexto: { color: '#262320', fontSize: 13, fontWeight: '600' },
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#D1C7BD',
    padding: 16,
  },
  titulo: { fontSize: 16, fontWeight: '700', color: '#3A3530', marginBottom: 12 },
  subtituloForm: { fontSize: 14, fontWeight: '700', color: '#3A3530' },
  segurancaBox: {
    backgroundColor: '#FAF8F4',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    padding: 10,
    marginBottom: 12,
  },
  segurancaTexto: { fontSize: 12, color: '#5C534E' },
  actionsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 12, marginTop: 8 },
  btnNeutro: { backgroundColor: '#7D9277', borderRadius: 6, paddingVertical: 10, paddingHorizontal: 14 },
  btnNeutroTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 12 },
  btnVerde: { backgroundColor: '#2E7D32', borderRadius: 6, paddingVertical: 10, paddingHorizontal: 14 },
  btnBrancoTexto: { color: '#FFFFFF', fontWeight: '700', fontSize: 13 },
  btnPrimario: { backgroundColor: '#C9C0B1', borderRadius: 6, paddingVertical: 12, alignItems: 'center', marginTop: 4 },
  btnPrimarioTexto: { color: '#2F2D29', fontWeight: '700', fontSize: 14 },
  btnPerigo: { backgroundColor: '#BA3C2A', borderRadius: 6, paddingVertical: 11, paddingHorizontal: 14, alignItems: 'center', marginTop: 10 },
  disabled: { opacity: 0.45 },
  form: { gap: 8, marginBottom: 14 },
  inline: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  input: {
    backgroundColor: '#FAF8F4',
    borderWidth: 1,
    borderColor: '#D1C7BD',
    borderRadius: 6,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: '#3A3530',
  },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: { backgroundColor: '#F3EFE6', borderRadius: 6, paddingVertical: 6, paddingHorizontal: 10, borderWidth: 1, borderColor: '#D1C7BD' },
  chipAtivo: { backgroundColor: '#3A3530', borderColor: '#3A3530' },
  chipTexto: { fontSize: 12, color: '#3A3530' },
  chipTextoAtivo: { color: '#F3EFE6', fontWeight: '700' },
  linha: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: '#EAE4DC',
    gap: 10,
  },
  linhaSel: { backgroundColor: '#F3EFE6', paddingHorizontal: 8 },
  linhaTitulo: { color: '#3A3530', fontSize: 14, fontWeight: '700' },
  linhaSub: { color: '#5C534E', fontSize: 12, marginTop: 2 },
  linhaValor: { color: '#2E7D32', fontSize: 14, fontWeight: '700' },
  linhaStatus: { fontSize: 12, marginTop: 2, fontWeight: '600' },
});