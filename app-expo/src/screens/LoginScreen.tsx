import React, { useEffect, useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
} from 'react-native';

export interface SessaoLoginExpo {
  email: string;
  uid: string;
  idToken: string;
  refreshToken?: string;
}

interface LoginScreenProps {
  onLoginSuccess: (sessao: SessaoLoginExpo) => void;
  onPressConvite?: () => void;
  onPressEsqueciSenha?: () => void;
  onPressDemo?: () => void;
  emailInicial?: string;
}

import { ENV } from '../config/env';

const API_KEY = ENV.SYNC_API_KEY;

export function LoginScreen({
  onLoginSuccess,
  onPressConvite,
  onPressEsqueciSenha,
  onPressDemo,
  emailInicial = '',
}: LoginScreenProps) {
  const [email, setEmail] = useState(emailInicial);
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');
  const [carregando, setCarregando] = useState(false);

  useEffect(() => {
    if (emailInicial && !email) {
      setEmail(emailInicial);
    }
  }, [emailInicial, email]);

  const handleEntrar = async () => {
    if (!email.trim() || !senha.trim()) {
      setErro('Informe e-mail e senha para entrar.');
      return;
    }
    if (!API_KEY) {
      setErro('Configuração de autenticação não encontrada no ambiente.');
      return;
    }

    setErro('');
    setCarregando(true);

    try {
      const resp = await fetch(
        `https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${API_KEY}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: email.trim(),
            password: senha,
            returnSecureToken: true,
          }),
        }
      );

      const data = await resp.json();
      if (!resp.ok) {
        const codigoErro = data?.error?.message || 'INVALID_LOGIN_CREDENTIALS';
        if (
          codigoErro.includes('INVALID_LOGIN_CREDENTIALS') ||
          codigoErro.includes('INVALID_PASSWORD') ||
          codigoErro.includes('EMAIL_NOT_FOUND')
        ) {
          setErro('E-mail ou senha incorretos.');
        } else {
          setErro(`Falha ao entrar (${codigoErro}).`);
        }
        return;
      }

      onLoginSuccess({
        email: data.email || email.trim(),
        uid: data.localId,
        idToken: data.idToken,
        refreshToken: data.refreshToken,
      });
    } catch {
      setErro('Sem conexão com o servidor de autenticação.');
    } finally {
      setCarregando(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <View style={styles.card}>
        <Text style={styles.titulo}>Bem-vindo ao Sistema</Text>

        <TextInput
          style={styles.input}
          placeholder="E-mail"
          placeholderTextColor="#8B857B"
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          editable={!carregando}
        />

        <TextInput
          style={styles.input}
          placeholder="Senha"
          placeholderTextColor="#8B857B"
          secureTextEntry
          value={senha}
          onChangeText={setSenha}
          editable={!carregando}
          onSubmitEditing={handleEntrar}
        />

        {erro ? <Text style={styles.erro}>{erro}</Text> : null}

        <TouchableOpacity
          style={[styles.btnEntrar, carregando && styles.btnDesabilitado]}
          onPress={handleEntrar}
          disabled={carregando}
        >
          {carregando ? (
            <ActivityIndicator color="#2F2D29" />
          ) : (
            <Text style={styles.btnEntrarTexto}>Entrar</Text>
          )}
        </TouchableOpacity>

        <View style={styles.linksRow}>
          <TouchableOpacity onPress={onPressConvite} disabled={carregando}>
            <Text style={styles.link}>Tenho um código de convite</Text>
          </TouchableOpacity>

          <TouchableOpacity onPress={onPressEsqueciSenha} disabled={carregando}>
            <Text style={styles.link}>Esqueci minha senha</Text>
          </TouchableOpacity>
        </View>

        {onPressDemo ? (
          <TouchableOpacity
            style={[styles.btnDemo, carregando && styles.btnDesabilitado]}
            onPress={onPressDemo}
            disabled={carregando}
          >
            <Text style={styles.btnDemoTexto}>
              Entrar em Modo Demonstração (todos os sistemas)
            </Text>
          </TouchableOpacity>
        ) : null}
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F3EFE6',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  card: {
    width: '100%',
    maxWidth: 420,
    backgroundColor: '#F3EFE6',
    padding: 24,
  },
  titulo: {
    fontSize: 22,
    fontWeight: '700',
    color: '#2F2D29',
    textAlign: 'center',
    marginBottom: 28,
  },
  input: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#D4CEC2',
    borderRadius: 6,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
    color: '#2F2D29',
    marginBottom: 14,
  },
  erro: {
    color: '#C62828',
    fontSize: 13,
    marginBottom: 10,
    textAlign: 'center',
  },
  btnEntrar: {
    backgroundColor: '#C9C0B1',
    borderRadius: 6,
    paddingVertical: 13,
    alignItems: 'center',
    marginTop: 10,
  },
  btnDemo: {
    backgroundColor: '#D1C7BD',
    borderRadius: 6,
    paddingVertical: 12,
    paddingHorizontal: 10,
    alignItems: 'center',
    marginTop: 14,
  },
  btnDesabilitado: {
    opacity: 0.7,
  },
  btnEntrarTexto: {
    color: '#2F2D29',
    fontSize: 15,
    fontWeight: '700',
  },
  btnDemoTexto: {
    color: '#3A3530',
    fontSize: 13,
    fontWeight: '700',
    textAlign: 'center',
  },
  linksRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 18,
  },
  link: {
    color: '#4F4B45',
    fontSize: 13,
    textDecorationLine: 'underline',
  },
});