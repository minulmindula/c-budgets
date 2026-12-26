import 'package:cbudgets_mobile/core/security/secure_token_storage.dart';
import 'package:cbudgets_mobile/core/utils/money.dart';
import 'package:cbudgets_mobile/data/repositories/budget_repository.dart';
import 'package:cbudgets_mobile/data/services/api_client.dart';
import 'package:cbudgets_mobile/domain/models/models.dart';
import 'package:cbudgets_mobile/main.dart';
import 'package:cbudgets_mobile/ui/features/app_view_model.dart';
import 'package:flutter_test/flutter_test.dart';

class _FakeBudgetRepository extends BudgetRepository {
  _FakeBudgetRepository()
    : super(
        apiClient: ApiClient(tokenStorage: SecureTokenStorage()),
        tokenStorage: SecureTokenStorage(),
      );

  @override
  Future<String?> restoreSessionEmail() async => null;

  @override
  Future<bool> isBiometricEnabled() async => false;

  @override
  Future<List<BankAccount>> getAccounts() async => const [
    BankAccount(
      id: 'acc-1',
      displayName: 'UK Current Account',
      accountType: 'TRANSACTION',
      currency: 'GBP',
      balance: Money(245000),
    ),
  ];

  @override
  Future<List<BudgetTransaction>> getTransactions({
    String? bucket,
    String? startDate,
    String? endDate,
  }) async => [
    BudgetTransaction(
      id: 'tx-1',
      accountId: 'acc-1',
      merchant: 'NETFLIX UK',
      normalizedMerchant: 'netflix',
      amount: const Money(-1599),
      currency: 'GBP',
      txnDate: DateTime(2026, 12, 26),
      category: 'Subscriptions',
      bucket: 'want',
      source: 'open_banking',
    ),
  ];

  @override
  Future<List<UploadedReceipt>> getUploads() async => const [];

  @override
  Future<List<GdprConsent>> getConsents() async => const [];

  @override
  Future<List<BudgetCategory>> getCategories() async => const [
    BudgetCategory(
      id: 'cat-1',
      name: 'Entertainment',
      bucket: 'want',
      isDefault: true,
    ),
  ];

  @override
  Future<List<SalaryRule>> getSalaryRules() async => const [];

  @override
  Future<InsightsBundle> getInsights({String? month}) async => const InsightsBundle(
    asOf: '2026-12-26',
    piiRedacted: true,
    safeToSave: SafeToSave(
      currency: 'GBP',
      currentBalance: Money(245000),
      upcomingRecurringBills: Money(125000),
      safePool: Money(120000),
      daysRemaining: 6,
      dailySafeToSpend: Money(20000),
      suggestedSafeToSave: Money(24000),
    ),
    bucketSplit: BucketSplit(
      needTotal: Money(130000),
      wantTotal: Money(15000),
      saveTotal: Money(35000),
      totalSpend: Money(180000),
      needPct: '72.2',
      wantPct: '8.3',
      savePct: '19.4',
    ),
    paceMessages: [],
    anomalyMessages: [],
    recurringCharges: [],
    savingTips: [
      SavingTip(
        id: 'tip-1',
        title: 'Review Netflix hike',
        recommendation: 'Netflix increased by £5.00.',
        estimatedMonthlySaving: Money(500),
        severity: 'warning',
        source: 'deterministic_coach',
        transactionIds: ['tx-1'],
      ),
    ],
  );
}

void main() {
  test('Money parses and computes exact minor units without float drift', () {
    final a = Money.parse('0.10');
    final b = Money.parse('0.20');
    expect((a + b).toDecimalString(), '0.30');
    expect(Money.parse('-60.00').format(), '-£60.00');
    expect(Money.parse('2450.5').format(), '£2,450.50');
  });

  test('AppViewModel resolves cited transaction IDs accurately', () async {
    final vm = AppViewModel(repository: _FakeBudgetRepository());
    await vm.refreshAll();
    expect(vm.insights?.savingTips.first.transactionIds, ['tx-1']);
    final cited = vm.transactionsByIds(['tx-1']);
    expect(cited.length, 1);
    expect(cited.first.merchant, 'NETFLIX UK');
  });

  testWidgets('AuthGateView renders GDPR consent checkboxes', (tester) async {
    final vm = AppViewModel(repository: _FakeBudgetRepository());
    await tester.pumpWidget(CBudgetsApp(viewModel: vm));
    expect(find.text('C-Budgets Secure'), findsOneWidget);
    expect(find.text('Explicit GDPR Consents (Art. 7)'), findsOneWidget);
    expect(find.text('Sign In with OAuth2 + PKCE'), findsOneWidget);
  });
}
