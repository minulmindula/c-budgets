import 'package:dio/dio.dart';

class ApiClient {
  // Use 10.0.2.2 for Android Emulator, or 127.0.0.1 for Desktop/Web
  static const String baseUrl = 'http://10.0.2.2:3000/api';

  final Dio _dio;

  ApiClient({String? authToken})
      : _dio = Dio(
          BaseOptions(
            baseUrl: baseUrl,
            connectTimeout: const Duration(seconds: 10),
            receiveTimeout: const Duration(seconds: 10),
            headers: {
              'Content-Type': 'application/json',
              if (authToken != null) 'Authorization': 'Bearer $authToken',
            },
          ),
        );

  Dio get client => _dio;
}
