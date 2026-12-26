import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';
import 'package:dio/io.dart';

void configureSslPinning(
  Dio dio, {
  required bool enforcePinning,
  required Set<String> allowedSha256Pins,
}) {
  if (!enforcePinning || allowedSha256Pins.isEmpty) {
    return;
  }
  dio.httpClientAdapter = IOHttpClientAdapter(
    createHttpClient: () => HttpClient(),
    validateCertificate: (X509Certificate? cert, String host, int port) {
      if (cert == null) return false;
      final digest = sha256.convert(cert.der).toString().toUpperCase();
      return allowedSha256Pins.contains(digest);
    },
  );
}
