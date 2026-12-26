import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Stores short-lived JWT access/refresh tokens exclusively in platform Keychain/Keystore.
class SecureTokenStorage {
  SecureTokenStorage({FlutterSecureStorage? storage})
    : _storage =
          storage ??
          const FlutterSecureStorage(
            aOptions: AndroidOptions(),
            iOptions: IOSOptions(
              accessibility: KeychainAccessibility.first_unlock_this_device,
            ),
          );

  static const _kAccessToken = 'cbudgets_access_token';
  static const _kRefreshToken = 'cbudgets_refresh_token';
  static const _kUserEmail = 'cbudgets_user_email';
  static const _kBiometricEnabled = 'cbudgets_biometric_enabled';

  final FlutterSecureStorage _storage;

  Future<void> saveSession({
    required String accessToken,
    required String refreshToken,
    required String email,
  }) async {
    await Future.wait([
      _storage.write(key: _kAccessToken, value: accessToken),
      _storage.write(key: _kRefreshToken, value: refreshToken),
      _storage.write(key: _kUserEmail, value: email),
    ]);
  }

  Future<String?> readAccessToken() => _storage.read(key: _kAccessToken);

  Future<String?> readRefreshToken() => _storage.read(key: _kRefreshToken);

  Future<String?> readUserEmail() => _storage.read(key: _kUserEmail);

  Future<void> setBiometricEnabled(bool enabled) =>
      _storage.write(key: _kBiometricEnabled, value: enabled ? 'true' : 'false');

  Future<bool> isBiometricEnabled() async {
    final val = await _storage.read(key: _kBiometricEnabled);
    return val == 'true';
  }

  Future<void> clearAll() => _storage.deleteAll();
}
