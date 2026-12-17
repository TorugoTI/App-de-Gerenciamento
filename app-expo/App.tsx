import React, { useState } from 'react';
import { LoginScreen, SessaoLoginExpo } from './src/screens/LoginScreen';
import { DashboardScreen } from './src/screens/DashboardScreen';

export default function App() {
  const [sessao, setSessao] = useState<SessaoLoginExpo | null>(null);

  if (!sessao) {
    return (
      <LoginScreen
        onLoginSuccess={(dadosSessao) => setSessao(dadosSessao)}
        onPressConvite={() => {}}
        onPressEsqueciSenha={() => {}}
      />
    );
  }

  return (
    <DashboardScreen
      usuarioEmail={sessao.email}
      uid={sessao.uid}
      codigoUsuario={sessao.codigoUsuario}
      idToken={sessao.idToken}
      onLogout={() => setSessao(null)}
    />
  );
}