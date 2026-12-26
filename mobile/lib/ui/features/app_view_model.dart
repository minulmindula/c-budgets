import 'package:flutter/foundation.dart';
import 'package:intl/intl.dart';

import '../../../core/security/biometric_service.dart';
import '../../../data/repositories/budget_repository.dart';
import '../../../domain/models/models.dart';

/// Shared application state coordinator following strict MVVM (ViewModel -> Repository).
class AppViewModel extends ChangeNotifier {
  AppViewModel({
    required BudgetRepository repository,
    BiometricService? biometricService,
  }) : _repo = repository,
       _biometrics = biometricService ?? BiometricService();

  final BudgetRepository _repo;
  final BiometricService _biometrics;

  String? _userEmail;
  String? get userEmail => _userEmail;
  bool get isAuthenticated => _userEmail != null;

  bool _biometricEnabled = false;
  bool get biometricEnabled => _biometricEnabled;

  bool _restoredWithBiometricLock = false;
  bool get lockOnStart => _restoredWithBiometricLock && isAuthenticated;

  bool _isBusy = false;
  bool get isBusy => _isBusy;

  String? _error;
  String? get error => _error;

  String? _statusMessage;
  String? get statusMessage => _statusMessage;

  DateTime _selectedMonth = DateTime(DateTime.now().year, DateTime.now().month);
  DateTime get selectedMonth => _selectedMonth;

  String get selectedMonthParam => DateFormat('yyyy-MM').format(_selectedMonth);
  String get selectedMonthLabel => DateFormat('MMMM yyyy').format(_selectedMonth);

  String get _monthStartParam => DateFormat('yyyy-MM-dd').format(
    DateTime(_selectedMonth.year, _selectedMonth.month, 1),
  );

  String get _monthEndParam => DateFormat('yyyy-MM-dd').format(
    DateTime(_selectedMonth.year, _selectedMonth.month + 1, 0),
  );

  List<BankAccount> _accounts = const [];
  List<BankAccount> get accounts => _accounts;

  List<BudgetTransaction> _transactions = const [];
  List<BudgetTransaction> get transactions => _transactions;

  List<BudgetCategory> _categories = const [];
  List<BudgetCategory> get categories => _categories;

  List<SalaryRule> _salaryRules = const [];
  List<SalaryRule> get salaryRules => _salaryRules;

  String? _selectedBucketFilter;
  String? get selectedBucketFilter => _selectedBucketFilter;

  List<UploadedReceipt> _uploads = const [];
  List<UploadedReceipt> get uploads => _uploads;

  ProcessUploadResult? _lastUploadResult;
  ProcessUploadResult? get lastUploadResult => _lastUploadResult;

  InsightsBundle? _insights;
  InsightsBundle? get insights => _insights;

  List<GdprConsent> _consents = const [];
  List<GdprConsent> get consents => _consents;

  String? _exportedJson;
  String? get exportedJson => _exportedJson;

  Future<void> bootstrap() async {
    _biometricEnabled = await _repo.isBiometricEnabled();
    _userEmail = await _repo.restoreSessionEmail();
    _restoredWithBiometricLock = _biometricEnabled && _userEmail != null;
    notifyListeners();
    if (_userEmail != null) {
      await refreshAll();
    }
  }

  Future<void> signInDevPkce(
    String email, {
    required List<String> consents,
  }) async {
    await _run(() async {
      _userEmail = await _repo.signInDevPkce(email, consents: consents);
      _statusMessage = 'Signed in securely via PKCE + Keychain/Keystore.';
      await _loadDashboardData();
    });
  }

  Future<void> connectSandboxBank() async {
    await _run(() async {
      final result = await _repo.connectSandboxBank();
      _statusMessage =
          'Connected UK bank (${result['transactions_synced']} transactions synced).';
      await _loadDashboardData();
    });
  }

  Future<void> refreshAll() async {
    await _run(_loadDashboardData);
  }

  Future<void> changeSelectedMonth(int deltaMonths) async {
    _selectedMonth = DateTime(
      _selectedMonth.year,
      _selectedMonth.month + deltaMonths,
    );
    notifyListeners();
    await _run(_loadDashboardData);
  }

  Future<void> _loadDashboardData() async {
    final results = await Future.wait<dynamic>([
      _repo.getAccounts(),
      _repo.getTransactions(
        bucket: _selectedBucketFilter,
        startDate: _monthStartParam,
        endDate: _monthEndParam,
      ),
      _repo.getUploads(),
      _repo.getInsights(month: selectedMonthParam),
      _repo.getConsents(),
      _repo.getCategories(),
      _repo.getSalaryRules(),
    ]);
    _accounts = results[0] as List<BankAccount>;
    _transactions = results[1] as List<BudgetTransaction>;
    _uploads = results[2] as List<UploadedReceipt>;
    _insights = results[3] as InsightsBundle;
    _consents = results[4] as List<GdprConsent>;
    _categories = results[5] as List<BudgetCategory>;
    _salaryRules = results[6] as List<SalaryRule>;
  }

  Future<void> setBucketFilter(String? bucket) async {
    _selectedBucketFilter = bucket;
    notifyListeners();
    await _run(() async {
      _transactions = await _repo.getTransactions(
        bucket: bucket,
        startDate: _monthStartParam,
        endDate: _monthEndParam,
      );
    });
  }

  Future<void> updateTransactionCategory({
    required String transactionId,
    required String category,
    required String bucket,
    required bool saveRule,
  }) async {
    await _run(() async {
      await _repo.updateTransactionCategory(
        transactionId: transactionId,
        category: category,
        bucket: bucket,
        saveRule: saveRule,
      );
      _statusMessage = saveRule
          ? 'Updated category & saved self-learning merchant rule.'
          : 'Updated transaction category.';
      await _loadDashboardData();
    });
  }

  Future<void> addCategory({
    required String name,
    required String bucket,
  }) async {
    await _run(() async {
      await _repo.createCategory(name: name, bucket: bucket);
      _statusMessage = 'Added category "$name" ($bucket).';
      await _loadDashboardData();
    });
  }

  Future<void> updateCategory({
    required String categoryId,
    required String name,
    required String bucket,
  }) async {
    await _run(() async {
      await _repo.updateCategory(
        categoryId: categoryId,
        name: name,
        bucket: bucket,
      );
      _statusMessage = 'Updated category "$name" ($bucket).';
      await _loadDashboardData();
    });
  }

  Future<void> addSalaryRule(String merchantName) async {
    await _run(() async {
      final res = await _repo.addSalaryRule(merchantName: merchantName);
      _statusMessage =
          'Saved salary rule "$merchantName" (${res['reclassified_to_income']} marked Income, ${res['reclassified_to_transfer']} marked Transfer In).';
      await _loadDashboardData();
    });
  }

  Future<void> deleteSalaryRule(String ruleId) async {
    await _run(() async {
      await _repo.deleteSalaryRule(ruleId);
      _statusMessage = 'Removed salary rule and reclassified credits.';
      await _loadDashboardData();
    });
  }

  Future<void> uploadAndProcessDocument({
    required String filename,
    required String contentType,
    required String documentKind,
    required String contentText,
  }) async {
    await _run(() async {
      final res = await _repo.uploadAndProcessDocument(
        filename: filename,
        contentType: contentType,
        documentKind: documentKind,
        contentText: contentText,
      );
      _lastUploadResult = res;
      if (res.matchedTransactionId != null) {
        _statusMessage =
            'Receipt reconciled (score ${res.matchScore}) — zero double-counting.';
      } else if (res.transactionsImported > 0) {
        _statusMessage =
            'Statement imported (${res.transactionsImported} new transactions).';
      } else {
        _statusMessage = 'Document processed (${res.status}).';
      }
      await _loadDashboardData();
    });
  }

  Future<void> setBiometricEnabled(bool enabled) async {
    if (enabled) {
      final available = await _biometrics.isAvailable();
      if (!available) {
        _error = 'Biometric hardware or device passcode is not set up on this device.';
        notifyListeners();
        return;
      }
      final verified = await _biometrics.authenticate(
        reason: 'Confirm biometrics to enable app lock',
      );
      if (!verified) {
        _statusMessage = 'Biometric lock was not enabled.';
        notifyListeners();
        return;
      }
      _statusMessage = 'Biometric unlock enabled (Android & iOS).';
    } else {
      _statusMessage = 'Biometric unlock disabled.';
    }
    _biometricEnabled = enabled;
    await _repo.setBiometricEnabled(enabled);
    notifyListeners();
  }

  Future<void> exportGdprData() async {
    await _run(() async {
      _exportedJson = await _repo.exportGdprJson();
      _statusMessage = 'GDPR Art. 20 data portability export generated.';
    });
  }

  Future<void> eraseAccount() async {
    await _run(() async {
      await _repo.eraseAccount();
      _userEmail = null;
      _accounts = const [];
      _transactions = const [];
      _categories = const [];
      _salaryRules = const [];
      _uploads = const [];
      _insights = null;
      _consents = const [];
      _exportedJson = null;
      _lastUploadResult = null;
      _statusMessage = 'Account & all stored data permanently erased.';
    });
  }

  Future<void> signOut() async {
    await _repo.signOut();
    _userEmail = null;
    _accounts = const [];
    _transactions = const [];
    _categories = const [];
    _salaryRules = const [];
    _insights = null;
    notifyListeners();
  }

  List<BudgetTransaction> transactionsByIds(List<String> ids) {
    final idSet = ids.toSet();
    return _transactions.where((t) => idSet.contains(t.id)).toList();
  }

  Future<void> _run(Future<void> Function() action) async {
    _isBusy = true;
    _error = null;
    notifyListeners();
    try {
      await action();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isBusy = false;
      notifyListeners();
    }
  }
}
