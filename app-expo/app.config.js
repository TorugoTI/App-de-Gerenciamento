const baseConfig = require('./app.json');

module.exports = () => {
  const rawBaseUrl = (process.env.EXPO_WEB_BASE_URL || '').trim();
  const baseUrl = rawBaseUrl
    ? '/' + rawBaseUrl.replace(/^\/+|\/+$/g, '')
    : '';

  return {
    ...baseConfig.expo,
    ...(baseUrl
      ? {
          experiments: {
            ...(baseConfig.expo.experiments || {}),
            baseUrl,
          },
        }
      : {}),
  };
};
