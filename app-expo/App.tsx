import React, { useState } from 'react';
import { deveAbrirEmModoDemoPortfolio } from './src/config/env';
import { LoginScreen, SessaoLoginExpo } from './src/screens/LoginScreen';
import { DashboardScreen } from './src/screens/DashboardScreen';

const SESSAO_DEMO: SessaoLoginExpo = {
  email: 'demonstracao@portfolio',
  uid: 'demo',
  idToken: '',
  moduloPrincipal: 'petshop',
  modulosHabilitados: ['petshop', 'pilates', 'psicanalise', 'pessoal'],
  plano: 'multi',
  maxSistemas: 4,
};

export default function App() {
  const [sessao, setSessao] = useState<SessaoLoginExpo | null>(() =>
    deveAbrirEmModoDemoPortfolio() ? SESSAO_DEMO : null
  );
  const [chavesPorUid, setChavesPorUid] = useState<Record<string, string>>({});

  if (!sessao) {
    return (
      <LoginScreen
        onLoginSuccess={(dadosSessao) => setSessao(dadosSessao)}
        onPressDemo={() => setSessao(SESSAO_DEMO)}
        onPressConvite={() => {}}
        onPressEsqueciSenha={() => {}}
      />
    );
  }

  const codigoAtual = chavesPorUid[sessao.uid] ?? '';

  return (
    <DashboardScreen
      usuarioEmail={sessao.email}
      uid={sessao.uid}
      codigoUsuario={codigoAtual}
      idToken={sessao.idToken}
      moduloInicial={sessao.moduloPrincipal}
      modulosHabilitados={sessao.modulosHabilitados}
      plano={sessao.plano}
      maxSistemas={sessao.maxSistemas}
      onSalvarCodigoUsuario={(novoCodigo) =>
        setChavesPorUid((prev) => ({ ...prev, [sessao.uid]: novoCodigo }))
      }
      onLogout={() => setSessao(null)}
    />
  );
}
