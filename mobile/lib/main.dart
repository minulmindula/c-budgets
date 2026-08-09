import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/presentation/login_screen.dart';
import 'features/dashboard/presentation/dashboard_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: CBudgetsApp()));
}

class CBudgetsApp extends ConsumerWidget {
  const CBudgetsApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authToken = ref.watch(authStateProvider);

    return MaterialApp(
      title: 'CBudgets',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.darkTheme,
      home: authToken == null
          ? LoginScreen(
              onLoginSuccess: () {
                // Navigation handled reactively by authStateProvider
              },
            )
          : DashboardScreen(
              onLogout: () {
                ref.read(authStateProvider.notifier).state = null;
              },
            ),
    );
  }
}
