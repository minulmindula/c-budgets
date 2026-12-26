/// Runtime environment configuration supplied via `--dart-define`.
class AppConfig {
  const AppConfig._();

  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  static const bool enforceSslPinning = bool.fromEnvironment(
    'ENFORCE_SSL_PINNING',
    defaultValue: false,
  );

  /// Comma-separated uppercase SHA-256 hex fingerprints of pinned leaf/intermediate certs.
  static const String rawCertPins = String.fromEnvironment(
    'ALLOWED_CERT_SHA256_PINS',
    defaultValue: '',
  );

  static Set<String> get allowedCertSha256Pins => rawCertPins
      .split(',')
      .map((s) => s.replaceAll(':', '').trim().toUpperCase())
      .where((s) => s.isNotEmpty)
      .toSet();
}
