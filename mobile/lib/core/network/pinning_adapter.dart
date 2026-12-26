import 'package:dio/dio.dart';

import 'pinning_adapter_stub.dart'
    if (dart.library.io) 'pinning_adapter_io.dart'
    as impl;

/// Configure TLS SHA-256 certificate pinning on native platforms (no-op on Web).
void configureSslPinning(
  Dio dio, {
  required bool enforcePinning,
  required Set<String> allowedSha256Pins,
}) {
  impl.configureSslPinning(
    dio,
    enforcePinning: enforcePinning,
    allowedSha256Pins: allowedSha256Pins,
  );
}
