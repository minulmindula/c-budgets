import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';

import '../../core/config/app_config.dart';
import '../../core/network/pinning_adapter.dart';
import '../../core/security/secure_token_storage.dart';

/// Stateless HTTP service wrapping the dedicated FastAPI backend exclusively.
class ApiClient {
  ApiClient({
    required this._tokenStorage,
    Dio? dio,
    String? baseUrl,
  }) : _dio =
           dio ??
           Dio(
             BaseOptions(
               baseUrl: baseUrl ?? AppConfig.apiBaseUrl,
               connectTimeout: const Duration(seconds: 15),
               receiveTimeout: const Duration(seconds: 25),
               headers: {'Accept': 'application/json'},
             ),
           ) {
    configureSslPinning(
      _dio,
      enforcePinning: AppConfig.enforceSslPinning,
      allowedSha256Pins: AppConfig.allowedCertSha256Pins,
    );
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          if (!options.extra.containsKey('skipAuth')) {
            final token = await _tokenStorage.readAccessToken();
            if (token != null && token.isNotEmpty) {
              options.headers['Authorization'] = 'Bearer $token';
            }
          }
          handler.next(options);
        },
      ),
    );
  }

  final SecureTokenStorage _tokenStorage;
  final Dio _dio;

  /// Performs OAuth2 PKCE (S256) against the dev issuer and stores tokens in Keychain/Keystore.
  Future<String> signInWithDevPkce(String email) async {
    final rng = Random.secure();
    final verifierBytes = List<int>.generate(48, (_) => rng.nextInt(256));
    final codeVerifier = base64UrlEncode(verifierBytes).replaceAll('=', '');
    final challengeDigest = sha256.convert(ascii.encode(codeVerifier)).bytes;
    final codeChallenge = base64UrlEncode(challengeDigest).replaceAll('=', '');

    final authResp = await _dio.post<Map<String, dynamic>>(
      '/v1/auth/dev/pkce/authorize',
      data: {
        'email': email,
        'code_challenge': codeChallenge,
        'code_challenge_method': 'S256',
      },
      options: Options(extra: {'skipAuth': true}),
    );
    final code = authResp.data!['code'] as String;

    final tokenResp = await _dio.post<Map<String, dynamic>>(
      '/v1/auth/dev/pkce/token',
      data: {'code': code, 'code_verifier': codeVerifier},
      options: Options(extra: {'skipAuth': true}),
    );
    final data = tokenResp.data!;
    await _tokenStorage.saveSession(
      accessToken: data['access_token'] as String,
      refreshToken: data['refresh_token'] as String,
      email: data['email'] as String,
    );
    return data['email'] as String;
  }

  Future<Map<String, dynamic>> post(
    String path, {
    Object? data,
  }) async {
    final resp = await _dio.post<Map<String, dynamic>>(path, data: data);
    return resp.data ?? const {};
  }

  Future<dynamic> get(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) async {
    final resp = await _dio.get<dynamic>(path, queryParameters: queryParameters);
    return resp.data;
  }

  Future<Map<String, dynamic>> patch(
    String path, {
    Object? data,
  }) async {
    final resp = await _dio.patch<Map<String, dynamic>>(path, data: data);
    return resp.data ?? const {};
  }

  Future<Map<String, dynamic>> delete(String path) async {
    final resp = await _dio.delete<Map<String, dynamic>>(path);
    return resp.data ?? const {};
  }

  /// Direct PUT to a short-lived pre-signed S3/R2 URL (bypasses API auth & memory).
  Future<void> putPresignedBytes({
    required String uploadUrl,
    required List<int> bytes,
    required Map<String, String> headers,
  }) async {
    final uploadDio = Dio();
    await uploadDio.put<void>(
      uploadUrl,
      data: Stream.fromIterable([bytes]),
      options: Options(
        headers: {...headers, 'Content-Length': bytes.length.toString()},
      ),
    );
  }
}
