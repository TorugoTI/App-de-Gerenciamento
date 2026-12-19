declare const process: {
  env: Record<string, string | undefined>;
};

// Acesso estatico a process.env para que o Metro/Babel do Expo SDK 52
// faça o inline correto das variaveis EXPO_PUBLIC_* no Web, iOS e Android.
export const ENV = {
  SYNC_API_KEY:
    process.env.EXPO_PUBLIC_SYNC_API_KEY ||
    process.env.FIREBASE_API_KEY ||
    '',
  SYNC_PROJECT_ID:
    process.env.EXPO_PUBLIC_SYNC_PROJECT_ID ||
    process.env.FIREBASE_PROJECT_ID ||
    '',
  SYNC_NS: process.env.EXPO_PUBLIC_SYNC_NS || 'state_vault',
};
