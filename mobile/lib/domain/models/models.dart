import '../../core/utils/money.dart';

class ReceiptLineItem {
  const ReceiptLineItem({
    required this.id,
    required this.description,
    required this.amount,
    required this.category,
    required this.bucket,
  });

  final String id;
  final String description;
  final Money amount;
  final String category;
  final String bucket;

  factory ReceiptLineItem.fromJson(Map<String, dynamic> json) => ReceiptLineItem(
    id: json['id'] as String,
    description: json['description'] as String,
    amount: Money.parse(json['amount'].toString()),
    category: json['category'] as String,
    bucket: json['bucket'] as String,
  );
}

class BankAccount {
  const BankAccount({
    required this.id,
    required this.displayName,
    required this.accountType,
    required this.currency,
    required this.balance,
    this.creditLimit,
  });

  final String id;
  final String displayName;
  final String accountType;
  final String currency;
  final Money balance;
  final Money? creditLimit;

  factory BankAccount.fromJson(Map<String, dynamic> json) {
    final currency = (json['currency'] as String?) ?? 'GBP';
    return BankAccount(
      id: json['id'] as String,
      displayName: json['display_name'] as String,
      accountType: json['account_type'] as String,
      currency: currency,
      balance: Money.parse(json['balance'].toString(), currency: currency),
      creditLimit: json['credit_limit'] != null
          ? Money.parse(json['credit_limit'].toString(), currency: currency)
          : null,
    );
  }
}

class BudgetTransaction {
  const BudgetTransaction({
    required this.id,
    required this.accountId,
    required this.merchant,
    required this.normalizedMerchant,
    required this.amount,
    required this.currency,
    required this.txnDate,
    required this.category,
    required this.bucket,
    required this.source,
    this.receiptId,
    this.lineItems = const [],
  });

  final String id;
  final String accountId;
  final String merchant;
  final String normalizedMerchant;
  final Money amount;
  final String currency;
  final DateTime txnDate;
  final String category;
  final String bucket;
  final String source;
  final String? receiptId;
  final List<ReceiptLineItem> lineItems;

  factory BudgetTransaction.fromJson(Map<String, dynamic> json) {
    final currency = (json['currency'] as String?) ?? 'GBP';
    final rawItems = (json['line_items'] as List<dynamic>?) ?? const [];
    return BudgetTransaction(
      id: json['id'] as String,
      accountId: json['account_id'] as String,
      merchant: json['merchant'] as String,
      normalizedMerchant: json['normalized_merchant'] as String,
      amount: Money.parse(json['amount'].toString(), currency: currency),
      currency: currency,
      txnDate: DateTime.parse(json['txn_date'] as String),
      category: json['category'] as String,
      bucket: json['bucket'] as String,
      source: json['source'] as String,
      receiptId: json['receipt_id'] as String?,
      lineItems: rawItems
          .map((e) => ReceiptLineItem.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class UploadedReceipt {
  const UploadedReceipt({
    required this.id,
    required this.filename,
    required this.documentKind,
    required this.status,
    this.merchant,
    this.total,
    this.lineItems = const [],
  });

  final String id;
  final String filename;
  final String documentKind;
  final String status;
  final String? merchant;
  final Money? total;
  final List<ReceiptLineItem> lineItems;

  factory UploadedReceipt.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['line_items'] as List<dynamic>?) ?? const [];
    return UploadedReceipt(
      id: json['id'] as String,
      filename: json['filename'] as String,
      documentKind: json['document_kind'] as String,
      status: json['status'] as String,
      merchant: json['merchant'] as String?,
      total: json['total'] != null ? Money.parse(json['total'].toString()) : null,
      lineItems: rawItems
          .map((e) => ReceiptLineItem.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class ProcessUploadResult {
  const ProcessUploadResult({
    required this.uploadId,
    required this.status,
    required this.documentKind,
    this.matchedTransactionId,
    this.matchScore,
    this.transactionsImported = 0,
    this.receipt,
  });

  final String uploadId;
  final String status;
  final String documentKind;
  final String? matchedTransactionId;
  final String? matchScore;
  final int transactionsImported;
  final UploadedReceipt? receipt;

  factory ProcessUploadResult.fromJson(Map<String, dynamic> json) =>
      ProcessUploadResult(
        uploadId: json['upload_id'] as String,
        status: json['status'] as String,
        documentKind: json['document_kind'] as String,
        matchedTransactionId: json['matched_transaction_id'] as String?,
        matchScore: json['match_score'] as String?,
        transactionsImported: (json['transactions_imported'] as int?) ?? 0,
        receipt: json['receipt'] != null
            ? UploadedReceipt.fromJson(json['receipt'] as Map<String, dynamic>)
            : null,
      );
}

class SafeToSave {
  const SafeToSave({
    required this.currency,
    required this.currentBalance,
    required this.upcomingRecurringBills,
    required this.safePool,
    required this.daysRemaining,
    required this.dailySafeToSpend,
    required this.suggestedSafeToSave,
  });

  final String currency;
  final Money currentBalance;
  final Money upcomingRecurringBills;
  final Money safePool;
  final int daysRemaining;
  final Money dailySafeToSpend;
  final Money suggestedSafeToSave;

  factory SafeToSave.fromJson(Map<String, dynamic> json) {
    final currency = (json['currency'] as String?) ?? 'GBP';
    return SafeToSave(
      currency: currency,
      currentBalance: Money.parse(
        json['current_balance'].toString(),
        currency: currency,
      ),
      upcomingRecurringBills: Money.parse(
        json['upcoming_recurring_bills'].toString(),
        currency: currency,
      ),
      safePool: Money.parse(json['safe_pool'].toString(), currency: currency),
      daysRemaining: json['days_remaining_in_month'] as int,
      dailySafeToSpend: Money.parse(
        json['daily_safe_to_spend'].toString(),
        currency: currency,
      ),
      suggestedSafeToSave: Money.parse(
        json['suggested_safe_to_save'].toString(),
        currency: currency,
      ),
    );
  }
}

class BucketSplit {
  const BucketSplit({
    required this.needTotal,
    required this.wantTotal,
    required this.saveTotal,
    required this.totalSpend,
    required this.needPct,
    required this.wantPct,
    required this.savePct,
  });

  final Money needTotal;
  final Money wantTotal;
  final Money saveTotal;
  final Money totalSpend;
  final String needPct;
  final String wantPct;
  final String savePct;

  factory BucketSplit.fromJson(Map<String, dynamic> json) => BucketSplit(
    needTotal: Money.parse(json['need_total'].toString()),
    wantTotal: Money.parse(json['want_total'].toString()),
    saveTotal: Money.parse(json['save_total'].toString()),
    totalSpend: Money.parse(json['total_spend'].toString()),
    needPct: json['need_pct'].toString(),
    wantPct: json['want_pct'].toString(),
    savePct: json['save_pct'].toString(),
  );
}

class SavingTip {
  const SavingTip({
    required this.id,
    required this.title,
    required this.recommendation,
    required this.estimatedMonthlySaving,
    required this.severity,
    required this.source,
    required this.transactionIds,
  });

  final String id;
  final String title;
  final String recommendation;
  final Money estimatedMonthlySaving;
  final String severity;
  final String source;
  final List<String> transactionIds;

  factory SavingTip.fromJson(Map<String, dynamic> json) => SavingTip(
    id: json['id'] as String,
    title: json['title'] as String,
    recommendation: json['recommendation'] as String,
    estimatedMonthlySaving: Money.parse(
      json['estimated_monthly_saving'].toString(),
    ),
    severity: json['severity'] as String,
    source: json['source'] as String,
    transactionIds: ((json['transaction_ids'] as List<dynamic>?) ?? const [])
        .map((e) => e.toString())
        .toList(),
  );
}

class RecurringCharge {
  const RecurringCharge({
    required this.merchant,
    required this.category,
    required this.currentAmount,
    required this.previousAmount,
    required this.cadenceDays,
    required this.priceIncreased,
    required this.priceDelta,
    required this.transactionIds,
  });

  final String merchant;
  final String category;
  final Money currentAmount;
  final Money previousAmount;
  final int cadenceDays;
  final bool priceIncreased;
  final Money priceDelta;
  final List<String> transactionIds;

  factory RecurringCharge.fromJson(Map<String, dynamic> json) =>
      RecurringCharge(
        merchant: json['merchant'] as String,
        category: json['category'] as String,
        currentAmount: Money.parse(json['current_amount'].toString()),
        previousAmount: Money.parse(json['previous_amount'].toString()),
        cadenceDays: json['cadence_days'] as int,
        priceIncreased: json['price_increased'] as bool,
        priceDelta: Money.parse(json['price_delta'].toString()),
        transactionIds:
            ((json['transaction_ids'] as List<dynamic>?) ?? const [])
                .map((e) => e.toString())
                .toList(),
      );
}

class MonthlySummary {
  const MonthlySummary({
    required this.periodMonth,
    required this.totalIncome,
    required this.totalTransfersIn,
    required this.totalExpenses,
    required this.netCashFlow,
  });

  final String periodMonth;
  final Money totalIncome;
  final Money totalTransfersIn;
  final Money totalExpenses;
  final Money netCashFlow;

  factory MonthlySummary.fromJson(Map<String, dynamic> json) => MonthlySummary(
    periodMonth: (json['period_month'] as String?) ?? '',
    totalIncome: Money.parse(json['total_income'].toString()),
    totalTransfersIn: Money.parse(json['total_transfers_in'].toString()),
    totalExpenses: Money.parse(json['total_expenses'].toString()),
    netCashFlow: Money.parse(json['net_cash_flow'].toString()),
  );
}

class CategorySpendItem {
  const CategorySpendItem({
    required this.category,
    required this.bucket,
    required this.total,
    required this.pctOfSpend,
    required this.transactionCount,
    required this.transactionIds,
  });

  final String category;
  final String bucket;
  final Money total;
  final String pctOfSpend;
  final int transactionCount;
  final List<String> transactionIds;

  factory CategorySpendItem.fromJson(Map<String, dynamic> json) =>
      CategorySpendItem(
        category: json['category'] as String,
        bucket: json['bucket'] as String,
        total: Money.parse(json['total'].toString()),
        pctOfSpend: json['pct_of_spend'].toString(),
        transactionCount: (json['transaction_count'] as int?) ?? 0,
        transactionIds:
            ((json['transaction_ids'] as List<dynamic>?) ?? const [])
                .map((e) => e.toString())
                .toList(),
      );
}

class BudgetCategory {
  const BudgetCategory({
    required this.id,
    required this.name,
    required this.bucket,
    required this.isDefault,
  });

  final String id;
  final String name;
  final String bucket;
  final bool isDefault;

  factory BudgetCategory.fromJson(Map<String, dynamic> json) => BudgetCategory(
    id: json['id'] as String,
    name: json['name'] as String,
    bucket: json['bucket'] as String,
    isDefault: (json['is_default'] as bool?) ?? false,
  );
}

class SalaryRule {
  const SalaryRule({
    required this.id,
    required this.merchantPattern,
    required this.displayName,
  });

  final String id;
  final String merchantPattern;
  final String displayName;

  factory SalaryRule.fromJson(Map<String, dynamic> json) => SalaryRule(
    id: json['id'] as String,
    merchantPattern: json['merchant_pattern'] as String,
    displayName: json['display_name'] as String,
  );
}

class CreditTip {
  const CreditTip({
    required this.id,
    required this.title,
    required this.recommendation,
    required this.impact,
    required this.transactionIds,
  });

  final String id;
  final String title;
  final String recommendation;
  final String impact;
  final List<String> transactionIds;

  factory CreditTip.fromJson(Map<String, dynamic> json) => CreditTip(
    id: json['id'] as String,
    title: json['title'] as String,
    recommendation: json['recommendation'] as String,
    impact: (json['impact'] as String?) ?? 'medium',
    transactionIds: ((json['transaction_ids'] as List<dynamic>?) ?? const [])
        .map((e) => e.toString())
        .toList(),
  );
}

class CreditHealth {
  const CreditHealth({
    required this.score,
    required this.maxScore,
    required this.rating,
    required this.source,
    required this.creditCardCount,
    required this.totalCreditBalance,
    required this.totalCreditLimit,
    required this.utilizationPct,
    required this.providerNote,
  });

  final int score;
  final int maxScore;
  final String rating;
  final String source;
  final int creditCardCount;
  final Money totalCreditBalance;
  final Money totalCreditLimit;
  final String utilizationPct;
  final String providerNote;

  factory CreditHealth.fromJson(Map<String, dynamic> json) => CreditHealth(
    score: json['score'] as int,
    maxScore: (json['max_score'] as int?) ?? 999,
    rating: json['rating'] as String,
    source: (json['source'] as String?) ?? 'estimated_from_open_banking',
    creditCardCount: (json['credit_card_count'] as int?) ?? 0,
    totalCreditBalance: Money.parse(json['total_credit_balance'].toString()),
    totalCreditLimit: Money.parse(json['total_credit_limit'].toString()),
    utilizationPct: json['utilization_pct'].toString(),
    providerNote: (json['provider_note'] as String?) ?? '',
  );
}

class InsightsBundle {
  const InsightsBundle({
    required this.asOf,
    this.periodMonth = '',
    required this.piiRedacted,
    this.monthlySummary,
    this.categoryBreakdown = const [],
    this.creditHealth,
    this.creditTips = const [],
    required this.safeToSave,
    required this.bucketSplit,
    required this.paceMessages,
    required this.anomalyMessages,
    required this.recurringCharges,
    required this.savingTips,
  });

  final String asOf;
  final String periodMonth;
  final bool piiRedacted;
  final MonthlySummary? monthlySummary;
  final List<CategorySpendItem> categoryBreakdown;
  final CreditHealth? creditHealth;
  final List<CreditTip> creditTips;
  final SafeToSave safeToSave;
  final BucketSplit bucketSplit;
  final List<String> paceMessages;
  final List<String> anomalyMessages;
  final List<RecurringCharge> recurringCharges;
  final List<SavingTip> savingTips;

  factory InsightsBundle.fromJson(Map<String, dynamic> json) => InsightsBundle(
    asOf: json['as_of'] as String,
    periodMonth: (json['period_month'] as String?) ?? '',
    piiRedacted: (json['pii_redacted'] as bool?) ?? true,
    monthlySummary: json['monthly_summary'] != null
        ? MonthlySummary.fromJson(
            json['monthly_summary'] as Map<String, dynamic>,
          )
        : null,
    categoryBreakdown:
        ((json['category_breakdown'] as List<dynamic>?) ?? const [])
            .map((e) => CategorySpendItem.fromJson(e as Map<String, dynamic>))
            .toList(),
    creditHealth: json['credit_health'] != null
        ? CreditHealth.fromJson(json['credit_health'] as Map<String, dynamic>)
        : null,
    creditTips: ((json['credit_tips'] as List<dynamic>?) ?? const [])
        .map((e) => CreditTip.fromJson(e as Map<String, dynamic>))
        .toList(),
    safeToSave: SafeToSave.fromJson(
      json['safe_to_save'] as Map<String, dynamic>,
    ),
    bucketSplit: BucketSplit.fromJson(
      json['bucket_split'] as Map<String, dynamic>,
    ),
    paceMessages: ((json['pace_alerts'] as List<dynamic>?) ?? const [])
        .map((e) => (e as Map<String, dynamic>)['message'].toString())
        .toList(),
    anomalyMessages: ((json['anomalies'] as List<dynamic>?) ?? const [])
        .map((e) => (e as Map<String, dynamic>)['message'].toString())
        .toList(),
    recurringCharges:
        ((json['recurring_charges'] as List<dynamic>?) ?? const [])
            .map((e) => RecurringCharge.fromJson(e as Map<String, dynamic>))
            .toList(),
    savingTips: ((json['saving_tips'] as List<dynamic>?) ?? const [])
        .map((e) => SavingTip.fromJson(e as Map<String, dynamic>))
        .toList(),
  );
}

class GdprConsent {
  const GdprConsent({
    required this.id,
    required this.consentType,
    required this.policyVersion,
    required this.grantedAt,
  });

  final String id;
  final String consentType;
  final String policyVersion;
  final DateTime grantedAt;

  factory GdprConsent.fromJson(Map<String, dynamic> json) => GdprConsent(
    id: json['id'] as String,
    consentType: json['consent_type'] as String,
    policyVersion: json['policy_version'] as String,
    grantedAt: DateTime.parse(json['granted_at'] as String),
  );
}
