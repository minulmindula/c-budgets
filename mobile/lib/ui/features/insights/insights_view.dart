import 'package:flutter/material.dart';

import '../../../core/utils/money.dart';
import '../../../domain/models/models.dart';
import '../../core/app_theme.dart';
import '../../core/widgets/month_selector_bar.dart';
import '../app_view_model.dart';

class InsightsView extends StatelessWidget {
  const InsightsView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final bundle = viewModel.insights;
    if (bundle == null) {
      return const Center(
        child: Text('Connect a bank account to generate PII-redacted insights.'),
      );
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        MonthSelectorBar(
          label: viewModel.selectedMonthLabel,
          isBusy: viewModel.isBusy,
          onPrevious: () => viewModel.changeSelectedMonth(-1),
          onNext: () => viewModel.changeSelectedMonth(1),
        ),
        Card(
          color: const Color(0xFFF0FDFA),
          child: const ListTile(
            leading: Icon(Icons.verified_user, color: AppTheme.primaryEmerald),
            title: Text(
              'PII-Redacted Zero-Retention AI',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            subtitle: Text(
              'Account numbers, sort codes, names, and receipt images never leave UK/EU servers.',
            ),
          ),
        ),
        const SizedBox(height: 12),
        if (bundle.recurringCharges.isNotEmpty) ...[
          const Text(
            'Detected Recurring Charges (28–32d SQL Window)',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          ...bundle.recurringCharges.map(
            (r) => Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                title: Text(r.merchant),
                subtitle: Text(
                  'Every ${r.cadenceDays} days • Prev: ${r.previousAmount.format()}',
                ),
                trailing: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      r.currentAmount.format(),
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    if (r.priceIncreased)
                      Text(
                        '+${r.priceDelta.format()} hike',
                        style: const TextStyle(
                          color: AppTheme.dangerRed,
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 12),
        ],
        const Text(
          'Citation-Backed Saving Tips',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        ...bundle.savingTips.map(
          (tip) => Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          tip.title,
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      Chip(
                        visualDensity: VisualDensity.compact,
                        label: Text(
                          'Save ${tip.estimatedMonthlySaving.format()}',
                          style: const TextStyle(fontSize: 11),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(tip.recommendation),
                  if (tip.transactionIds.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    TextButton.icon(
                      onPressed: () => _showCitationsSheet(context, tip),
                      icon: const Icon(Icons.fact_check_outlined, size: 18),
                      label: Text(
                        'Verify Math (${tip.transactionIds.length} cited transactions)',
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        if (bundle.creditTips.isNotEmpty) ...[
          const Text(
            'Credit Score Improvement Tips',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          ...bundle.creditTips.map(
            (ct) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Text(
                            ct.title,
                            style: const TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                        Chip(
                          visualDensity: VisualDensity.compact,
                          label: Text(
                            '${ct.impact.toUpperCase()} IMPACT',
                            style: const TextStyle(fontSize: 10),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(ct.recommendation),
                  ],
                ),
              ),
            ),
          ),
        ],
      ],
    );
  }

  void _showCitationsSheet(BuildContext context, SavingTip tip) {
    final cited = viewModel.transactionsByIds(tip.transactionIds);
    final total = cited.fold<Money>(
      Money.zero,
      (sum, t) => sum + t.amount.abs(),
    );

    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Cited Transactions (${tip.transactionIds.length})',
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 4),
            Text(
              'Verified exact sum: ${total.format()}',
              style: const TextStyle(
                color: AppTheme.primaryEmerald,
                fontWeight: FontWeight.w600,
              ),
            ),
            const Divider(),
            if (cited.isEmpty)
              const Text('Cited IDs are outside the active bucket filter.')
            else
              ...cited.map(
                (t) => ListTile(
                  dense: true,
                  contentPadding: EdgeInsets.zero,
                  title: Text(t.merchant),
                  subtitle: Text(t.id, style: const TextStyle(fontSize: 10)),
                  trailing: Text(t.amount.format()),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
