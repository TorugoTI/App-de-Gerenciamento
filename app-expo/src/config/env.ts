declare const process: {
  env: Record<string, string | undefined>;
};

export const ENV = {
  SYNC_API_URL:
    process.env.EXPO_PUBLIC_SYNC_API_URL ||
    process.env.SYNC_API_URL ||
    '',
  SYNC_API_KEY:
    process.env.EXPO_PUBLIC_SYNC_API_KEY ||
    process.env.FIREBASE_API_KEY ||
    '',
  SYNC_PROJECT_ID:
    process.env.EXPO_PUBLIC_SYNC_PROJECT_ID ||
    process.env.FIREBASE_PROJECT_ID ||
    '',
  SYNC_NS: process.env.EXPO_PUBLIC_SYNC_NS || 'state_vault',
  FIREBASE_AUTH_DOMAIN:
    process.env.EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN ||
    process.env.FIREBASE_AUTH_DOMAIN ||
    '',
  FIREBASE_DATABASE_URL:
    process.env.EXPO_PUBLIC_FIREBASE_DATABASE_URL ||
    process.env.FIREBASE_DATABASE_URL ||
    '',
  FIREBASE_APP_ID:
    process.env.EXPO_PUBLIC_FIREBASE_APP_ID ||
    process.env.FIREBASE_APP_ID ||
    '',
  DEMO_MODE_DEFAULT:
    process.env.EXPO_PUBLIC_DEMO_MODE === '1' ||
    process.env.EXPO_PUBLIC_DEMO_MODE === 'true',
};

export function deveAbrirEmModoDemoPortfolio(): boolean {
  if (ENV.DEMO_MODE_DEFAULT) return true;
  if (typeof window === 'undefined' || !window.location) return false;
  try {
    const params = new URLSearchParams(window.location.search);
    const q = (params.get('demo') || params.get('portfolio') || '').toLowerCase();
    if (q === '1' || q === 'true' || q === 'sim') return true;
    const hash = (window.location.hash || '').toLowerCase();
    if (hash === '#demo' || hash === '#portfolio') return true;
  } catch {
  }
  return false;
}
