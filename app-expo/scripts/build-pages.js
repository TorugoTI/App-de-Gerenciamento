const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const rootDir = path.resolve(__dirname, '..');
const distDir = path.join(rootDir, 'dist');
const baseUrl = (process.env.EXPO_WEB_BASE_URL || '/App-de-Gerenciamento').trim();

const cleanEnv = {
  ...process.env,
  EXPO_NO_TELEMETRY: '1',
  EXPO_PUBLIC_DEMO_MODE: 'true',
  EXPO_WEB_BASE_URL: baseUrl,
  EXPO_PUBLIC_SYNC_API_URL: '',
  EXPO_PUBLIC_SYNC_API_KEY: '',
  EXPO_PUBLIC_SYNC_PROJECT_ID: '',
  EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN: '',
  EXPO_PUBLIC_FIREBASE_DATABASE_URL: '',
  EXPO_PUBLIC_FIREBASE_APP_ID: '',
  FIREBASE_API_KEY: '',
  FIREBASE_PROJECT_ID: '',
  FIREBASE_AUTH_DOMAIN: '',
  FIREBASE_DATABASE_URL: '',
  FIREBASE_APP_ID: '',
};

execSync('npx expo export -p web --clear', {
  cwd: rootDir,
  stdio: 'inherit',
  env: cleanEnv,
});

fs.writeFileSync(path.join(distDir, '.nojekyll'), '');

const indexHtml = path.join(distDir, 'index.html');
const notFoundHtml = path.join(distDir, '404.html');
if (fs.existsSync(indexHtml)) {
  fs.copyFileSync(indexHtml, notFoundHtml);
}

console.log(`Build GitHub Pages concluido em ${distDir} (baseUrl=${baseUrl})`);
