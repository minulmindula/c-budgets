import 'dart:convert';

import '../../core/security/secure_token_storage.dart';
import '../../domain/models/models.dart';
import '../services/api_client.dart';

/// Single source of truth mediating between ApiClient and MVVM ViewModels.
class BudgetRepository {
  BudgetRepository({
    required ApiClient apiClient,
    required SecureTokenStorage tokenStorage,
  }) : _api = apiClient,
       _storage = tokenStorage;

  final ApiClient _api;
  final SecureTokenStorage _storage;

  Future<String?> restoreSessionEmail() async {
    final token = await _storage.readAccessToken();
    if (token == null || token.isEmpty) return null;
    return _storage.readUserEmail();
  }

  Future<String> signInDevPkce(
    String email, {
    required List<String> consents,
  }) async {
    final verifiedEmail = await _api.signInWithDevPkce(email);
    for (final consentType in consents) {
      await _api.post(
        '/v1/consents',
        data: {'consent_type': consentType, 'policy_version': '1.0'},
      );
    }
    return verifiedEmail;
  }

  Future<void> signOut() => _storage.clearAll();

  Future<bool> isBiometricEnabled() => _storage.isBiometricEnabled();

  Future<void> setBiometricEnabled(bool enabled) =>
      _storage.setBiometricEnabled(enabled);

  Future<Map<String, dynamic>> connectSandboxBank() async {
    final link = await _api.post(
      '/v1/banking/link-token',
      data: {'provider': 'truelayer'},
    );
    final state = link['state'] as String;
    return _api.post(
      '/v1/banking/callback',
      data: {
        'code': 'flutter_sandbox_code',
        'state': state,
        'provider': 'truelayer',
      },
    );
  }

  Future<List<BankAccount>> getAccounts() async {
    final raw = await _api.get('/v1/accounts') as List<dynamic>;
    return raw
        .map((e) => BankAccount.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<BudgetTransaction>> getTransactions({
    String? bucket,
    String? startDate,
    String? endDate,
  }) async {
    final raw = await _api.get(
      '/v1/transactions',
      queryParameters: {
        'page_size': 100,
        if (bucket != null && bucket.isNotEmpty) 'bucket': bucket,
        'start_date': ?startDate,
        'end_date': ?endDate,
      },
    ) as Map<String, dynamic>;
    final items = (raw['items'] as List<dynamic>?) ?? const [];
    return items
        .map((e) => BudgetTransaction.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<BudgetCategory>> getCategories() async {
    final raw = await _api.get('/v1/categories') as List<dynamic>;
    return raw
        .map((e) => BudgetCategory.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<BudgetCategory> createCategory({
    required String name,
    required String bucket,
  }) async {
    final json = await _api.post(
      '/v1/categories',
      data: {'name': name, 'bucket': bucket},
    );
    return BudgetCategory.fromJson(json);
  }

  Future<BudgetCategory> updateCategory({
    required String categoryId,
    String? name,
    String? bucket,
    bool updateTransactions = true,
  }) async {
    final json = await _api.patch(
      '/v1/categories/$categoryId',
      data: {
        'name': ?name,
        'bucket': ?bucket,
        'update_transactions': updateTransactions,
      },
    );
    return BudgetCategory.fromJson(json);
  }

  Future<List<SalaryRule>> getSalaryRules() async {
    final raw = await _api.get('/v1/salary-rules') as List<dynamic>;
    return raw
        .map((e) => SalaryRule.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<Map<String, dynamic>> addSalaryRule({
    required String merchantName,
    bool reclassifyExisting = true,
  }) async {
    return _api.post(
      '/v1/salary-rules',
      data: {
        'merchant_name': merchantName,
        'reclassify_existing': reclassifyExisting,
      },
    );
  }

  Future<void> deleteSalaryRule(String ruleId) async {
    await _api.delete('/v1/salary-rules/$ruleId');
  }

  Future<BudgetTransaction> updateTransactionCategory({
    required String transactionId,
    required String category,
    required String bucket,
    bool saveRule = true,
  }) async {
    final json = await _api.patch(
      '/v1/transactions/$transactionId',
      data: {
        'category': category,
        'bucket': bucket,
        'save_rule': saveRule,
      },
    );
    return BudgetTransaction.fromJson(json);
  }

  /// 4-step Pre-Signed Direct Upload Pipeline: presign -> direct PUT -> process -> reconcile.
  Future<ProcessUploadResult> uploadAndProcessDocument({
    required String filename,
    required String contentType,
    required String documentKind,
    required String contentText,
  }) async {
    final bytes = utf8.encode(contentText);
    final presign = await _api.post(
      '/v1/uploads/presign',
      data: {
        'filename': filename,
        'content_type': contentType,
        'size_bytes': bytes.length,
        'document_kind': documentKind,
      },
    );
    final uploadId = presign['upload_id'] as String;
    final uploadUrl = presign['upload_url'] as String;
    final requiredHeaders = ((presign['required_headers'] as Map<String, dynamic>?) ??
            {'Content-Type': contentType})
        .map((k, v) => MapEntry(k, v.toString()));

    await _api.putPresignedBytes(
      uploadUrl: uploadUrl,
      bytes: bytes,
      headers: requiredHeaders,
    );

    final processed = await _api.post(
      '/v1/uploads/$uploadId/process',
      data: {'run_sync': true},
    );
    return ProcessUploadResult.fromJson(processed);
  }

  Future<List<UploadedReceipt>> getUploads() async {
    final raw = await _api.get('/v1/uploads') as List<dynamic>;
    return raw
        .map((e) => UploadedReceipt.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<InsightsBundle> getInsights({String? month}) async {
    final raw = await _api.get(
      '/v1/insights/saving-tips',
      queryParameters: {
        if (month != null && month.isNotEmpty) 'month': month,
      },
    ) as Map<String, dynamic>;
    return InsightsBundle.fromJson(raw);
  }

  Future<List<GdprConsent>> getConsents() async {
    final raw = await _api.get('/v1/consents') as List<dynamic>;
    return raw
        .map((e) => GdprConsent.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<String> exportGdprJson() async {
    final raw = await _api.get('/v1/users/me/export', queryParameters: {'format': 'json'});
    return const JsonEncoder.withIndent('  ').convert(raw);
  }

  Future<void> eraseAccount() async {
    await _api.delete('/v1/users/me');
    await _storage.clearAll();
  }
}
