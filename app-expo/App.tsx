import React, { useState } from 'react';
import { LoginScreen, SessaoLoginExpo } from './src/screens/LoginScreen';
import { DashboardScreen } from './src/screens/DashboardScreen';

const SESSAO_DEMO: SessaoLoginExpo = {
  email: 'demonstracao@local',
  uid: 'demo',
  idToken: '',
};

export default function App() {
  const [sessao, setSessao] = useState<SessaoLoginExpo | null>(null);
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
      onSalvarCodigoUsuario={(novoCodigo) =>
        setChavesPorUid((prev) => ({ ...prev, [sessao.uid]: novoCodigo }))
      }
      onLogout={() => setSessao(null)}
    />
  );
}