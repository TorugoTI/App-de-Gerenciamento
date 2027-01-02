import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Image,
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';

import { ENV } from '../config/env';
import { buscarPerfilLicencaUsuario } from '../services/userProfileService';
import { ModuloId } from '../types/modulos';

const LOGO_APP = require('../../assets/logo.png');

export interface SessaoLoginExpo {
  email: string;
  uid: string;
  idToken: string;
  refreshToken?: string;
  moduloPrincipal: ModuloId;
  modulosHabilitados: ModuloId[];
  plano: 'simples' | 'multi';
  maxSistemas: number;
}

interface LoginScreenProps {
  onLoginSuccess: (sessao: SessaoLoginExpo) => void;
  onPressConvite?: () => void;
  onPressEsqueciSenha?: () => void;
  onPressDemo?: () => void;
  emailInicial?: string;
}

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

      const licenca = await buscarPerfilLicencaUsuario(data.localId, data.idToken);

      onLoginSuccess({
        email: data.email || email.trim(),
        uid: data.localId,
        idToken: data.idToken,
        refreshToken: data.refreshToken,
        moduloPrincipal: licenca.moduloPrincipal,
        modulosHabilitados: licenca.modulosHabilitados,
        plano: licenca.plano,
        maxSistemas: licenca.maxSistemas,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : '';
      if (msg.includes('SEM_LICENCA')) {
        setErro('Esta conta não possui licença ativa. Peça um código de convite ao administrador.');
      } else if (msg) {
        setErro(msg);
      } else {
        setErro('Sem conexão com o servidor de autenticação.');
      }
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
        <Image source={LOGO_APP} style={styles.logoImg} resizeMode="contain" />
        <Text style={styles.titulo}>App de Gerenciamento</Text>
        <View style={styles.badge}>
          <Text style={styles.badgeTexto}>Gestão Multi-Negócios • v2.1.0</Text>
        </View>

        <TextInput
          style={styles.input}
          placeholder="E-mail"
          placeholderTextColor="#64748B"
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          editable={!carregando}
        />

        <TextInput
          style={styles.input}
          placeholder="Senha"
          placeholderTextColor="#64748B"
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
            <ActivityIndicator color="#FFFFFF" />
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
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  card: {
    width: '100%',
    maxWidth: 420,
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#E2E8F0',
    padding: 28,
    alignItems: 'stretch',
  },
  logoImg: {
    width: 78,
    height: 78,
    alignSelf: 'center',
    marginBottom: 12,
  },
  titulo: {
    fontSize: 22,
    fontWeight: '800',
    color: '#0F172A',
    textAlign: 'center',
    marginBottom: 6,
  },
  badge: {
    alignSelf: 'center',
    backgroundColor: '#CCFBF1',
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 4,
    marginBottom: 22,
  },
  badgeTexto: {
    color: '#115E59',
    fontSize: 12,
    fontWeight: '700',
  },
  input: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
    color: '#0F172A',
    marginBottom: 14,
  },
  erro: {
    color: '#DC2626',
    fontSize: 13,
    marginBottom: 10,
    textAlign: 'center',
    fontWeight: '600',
  },
  btnEntrar: {
    backgroundColor: '#0D9488',
    borderRadius: 8,
    paddingVertical: 13,
    alignItems: 'center',
    marginTop: 8,
  },
  btnDemo: {
    backgroundColor: '#E2E8F0',
    borderRadius: 8,
    paddingVertical: 12,
    paddingHorizontal: 10,
    alignItems: 'center',
    marginTop: 14,
  },
  btnDesabilitado: {
    opacity: 0.7,
  },
  btnEntrarTexto: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '700',
  },
  btnDemoTexto: {
    color: '#0F172A',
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
    color: '#2563EB',
    fontSize: 13,
    fontWeight: '600',
    textDecorationLine: 'underline',
  },
});