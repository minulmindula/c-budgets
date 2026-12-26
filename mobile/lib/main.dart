import 'package:flutter/material.dart';

import 'core/security/privacy_lifecycle_shield.dart';
import 'core/security/secure_token_storage.dart';
import 'data/repositories/budget_repository.dart';
import 'data/services/api_client.dart';
import 'ui/core/app_theme.dart';
import 'ui/features/app_view_model.dart';
import 'ui/features/auth/auth_gate_view.dart';
import 'ui/features/dashboard/dashboard_view.dart';
import 'ui/features/insights/insights_view.dart';
import 'ui/features/privacy/privacy_view.dart';
import 'ui/features/transactions/transactions_view.dart';
import 'ui/features/uploads/uploads_view.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final storage = SecureTokenStorage();
  final apiClient = ApiClient(tokenStorage: storage);
  final repository = BudgetRepository(
    apiClient: apiClient,
    tokenStorage: storage,
  );
  final viewModel = AppViewModel(repository: repository)..bootstrap();
  runApp(CBudgetsApp(viewModel: viewModel));
}

class CBudgetsApp extends StatelessWidget {
  const CBudgetsApp({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        return MaterialApp(
          title: 'C-Budgets Secure',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          home: PrivacyLifecycleShield(
            biometricEnabled: viewModel.biometricEnabled,
            lockOnStart: viewModel.lockOnStart,
            child: viewModel.isAuthenticated
                ? _HomeShell(viewModel: viewModel)
                : AuthGateView(viewModel: viewModel),
          ),
        );
      },
    );
  }
}

class _HomeShell extends StatefulWidget {
  const _HomeShell({required this.viewModel});

  final AppViewModel viewModel;

  @override
  State<_HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<_HomeShell> {
  int _tabIndex = 0;

  static const _titles = [
    'Overview',
    'Transactions',
    'Uploads & OCR',
    'AI Insights',
    'GDPR & Security',
  ];

  @override
  Widget build(BuildContext context) {
    final vm = widget.viewModel;
    final pages = [
      DashboardView(viewModel: vm),
      TransactionsView(viewModel: vm),
      UploadsView(viewModel: vm),
      InsightsView(viewModel: vm),
      PrivacyView(viewModel: vm),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(_titles[_tabIndex]),
        actions: [
          if (vm.isBusy)
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 16),
              child: Center(
                child: SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
              ),
            )
          else
            IconButton(
              onPressed: vm.refreshAll,
              icon: const Icon(Icons.refresh),
              tooltip: 'Refresh',
            ),
        ],
      ),
      body: Column(
        children: [
          if (vm.statusMessage != null)
            MaterialBanner(
              content: Text(vm.statusMessage!),
              leading: const Icon(Icons.check_circle_outline),
              actions: const [SizedBox.shrink()],
            ),
          Expanded(child: pages[_tabIndex]),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.dashboard_outlined),
            selectedIcon: Icon(Icons.dashboard),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.list_alt_outlined),
            selectedIcon: Icon(Icons.list_alt),
            label: 'Ledger',
          ),
          NavigationDestination(
            icon: Icon(Icons.document_scanner_outlined),
            selectedIcon: Icon(Icons.document_scanner),
            label: 'Upload',
          ),
          NavigationDestination(
            icon: Icon(Icons.auto_awesome_outlined),
            selectedIcon: Icon(Icons.auto_awesome),
            label: 'Tips',
          ),
          NavigationDestination(
            icon: Icon(Icons.shield_outlined),
            selectedIcon: Icon(Icons.shield),
            label: 'Privacy',
          ),
        ],
      ),
    );
  }
}
