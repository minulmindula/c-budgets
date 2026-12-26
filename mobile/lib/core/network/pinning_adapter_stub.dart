import 'package:dio/dio.dart';

/// Web browsers manage TLS verification via the OS trust store; no-op stub for dart.library.html.
void configureSslPinning(
  Dio dio, {
  required bool enforcePinning,
  required Set<String> allowedSha256Pins,
}) {}
