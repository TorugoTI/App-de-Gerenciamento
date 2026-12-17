# App-Controle Multi-Negócios (v2.0)

Aplicativo desktop em Python/PyQt6 com arquitetura multi-módulo, isolamento de dados por cliente e sincronização direta P2P.

## Módulos Disponíveis
1. **Pet Shop & Clínica**: Tutores, pets, agendamentos, serviços, estoque e fluxo financeiro.
2. **Pilates & Estúdio**: Matrículas (data de início, modalidade, tipo de aula Solo/Aparelho), controle de pagamento mensal, chamada de presença e saldo automático de reposição de aulas.
3. **Psicanálise & Psicologia**: Cadastro de analisandos, agenda de sessões (presencial/online), verificação de pagamentos com anexo e hash de comprovantes, e levantamento de ganhos e gastos.
4. **Contador Pessoal & Finanças**: Gestão de contas bancárias, cartões de crédito, importação de extrato CSV, entradas, saídas e faturas.

## Privacidade, Criptografia e Sincronização
- **Chave Exclusiva do Cliente (AES-256-GCM)**: Cada conta gera sua própria chave local exportável em arquivo `.json` e código de recuperação. Nem o administrador possui acesso aos dados em claro.
- **Anonimização Irreversível em Nuvem**: Dados identificáveis de pacientes (Psicanálise) e alunos (Pilates) são pseudonimizados localmente com HMAC-SHA256 antes da criptografia do backup.
- **Credenciais Bancárias Apenas Locais**: Tokens e sessões bancárias do Contador Pessoal nunca são enviados para a nuvem.
- **Sincronização Direta P2P**: Permite sincronizar o banco SQLite criptografado diretamente entre dispositivos do mesmo cliente na rede local sem passar por servidores externos.
- **Convites Simples ou Multi-Sistemas**: O administrador pode gerar códigos individuais ou convites especiais que permitem ao cliente habilitar e alternar entre múltiplos sistemas na mesma conta.

## Execução
```bash
pip install -r requirements.txt
cp config/firebase_public.example.json config/firebase_public.json
python main.py
```


## Cliente Multiplataforma (Expo + React Native + Web) — `app-expo/`
O diretório `app-expo/` contém a interface em **React Native + Expo + React Native Web** com suporte a **Android**, **iOS** e **Web** (ideal para portfólio com **Modo Demo**).

### Como rodar
```bash
cd app-expo
npm install
npm run web      # Abre no navegador (Web / Portfólio)
npm run android  # Abre no emulador/dispositivo Android
npm run ios      # Abre no simulador/dispositivo iOS (macOS)
```
