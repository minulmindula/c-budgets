import 'package:flutter/material.dart';

class AppTheme {
  const AppTheme._();

  static const Color primaryEmerald = Color(0xFF0F766E);
  static const Color deepPine = Color(0xFF064E3B);
  static const Color surfaceSlate = Color(0xFFF4F7F6);
  static const Color needColor = Color(0xFF0D9488);
  static const Color wantColor = Color(0xFFD97706);
  static const Color saveColor = Color(0xFF2563EB);
  static const Color dangerRed = Color(0xFFDC2626);

  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: primaryEmerald,
      brightness: Brightness.light,
      surface: Colors.white,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: surfaceSlate,
      appBarTheme: const AppBarTheme(
        backgroundColor: surfaceSlate,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: Color(0xFF0F172A),
          fontSize: 20,
          fontWeight: FontWeight.w700,
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: Color(0xFFE2E8F0)),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: Colors.white,
        indicatorColor: primaryEmerald.withValues(alpha: 0.14),
      ),
    );
  }
}
