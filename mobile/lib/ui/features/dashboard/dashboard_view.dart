import 'package:flutter/material.dart';

import '../../core/app_theme.dart';
import '../../core/widgets/month_selector_bar.dart';
import '../app_view_model.dart';

class DashboardView extends StatelessWidget {
  const DashboardView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final insights = viewModel.insights;
    final monthly = insights?.monthlySummary;
    final safe = insights?.safeToSave;
    final split = insights?.bucketSplit;
    final credit = insights?.creditHealth;
    final categories = insights?.categoryBreakdown ?? const [];

    return RefreshIndicator(
      onRefresh: viewModel.refreshAll,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          MonthSelectorBar(
            label: viewModel.selectedMonthLabel,
            isBusy: viewModel.isBusy,
            onPrevious: () => viewModel.changeSelectedMonth(-1),
            onNext: () => viewModel.changeSelectedMonth(1),
          ),
          if (monthly != null)
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [AppTheme.deepPine, AppTheme.primaryEmerald],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'Total Income (Salary)',
                        style: TextStyle(color: Colors.white70, fontSize: 13),
                      ),
                      TextButton.icon(
                        style: TextButton.styleFrom(
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 8),
                          visualDensity: VisualDensity.compact,
                        ),
                        onPressed: () => _openSalaryRuleSheet(context),
                        icon: const Icon(Icons.edit_outlined, size: 15),
                        label: const Text(
                          'Salary rule',
                          style: TextStyle(fontSize: 12),
                        ),
                      ),
                    ],
                  ),
                  Text(
                    monthly.totalIncome.format(),
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 34,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 14),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      _heroStat('Expenses', monthly.totalExpenses.format()),
                      _heroStat(
                        'Transfers In',
                        monthly.totalTransfersIn.format(),
                      ),
                      _heroStat(
                        'Safe/Day',
                        safe != null ? safe.dailySafeToSpend.format() : '£0.00',
                      ),
                    ],
                  ),
                ],
              ),
            )
          else
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    const Text(
                      'No Monthly Data Yet',
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Link your bank accounts from the Privacy & Settings tab to track income, expenses, and categories.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: Colors.grey.shade600),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 16),
          if (credit != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'Credit Score',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        Chip(
                          visualDensity: VisualDensity.compact,
                          backgroundColor: AppTheme.primaryEmerald.withValues(
                            alpha: 0.12,
                          ),
                          label: Text(
                            credit.rating,
                            style: const TextStyle(
                              color: AppTheme.primaryEmerald,
                              fontWeight: FontWeight.w700,
                              fontSize: 12,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.baseline,
                      textBaseline: TextBaseline.alphabetic,
                      children: [
                        Text(
                          '${credit.score}',
                          style: const TextStyle(
                            fontSize: 32,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                        Text(
                          ' / ${credit.maxScore}',
                          style: TextStyle(
                            color: Colors.grey.shade600,
                            fontSize: 15,
                          ),
                        ),
                        const Spacer(),
                        Text(
                          '${credit.creditCardCount} card(s)',
                          style: TextStyle(
                            color: Colors.grey.shade600,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    _BucketBar(
                      label: 'Credit Utilization',
                      amount:
                          '${credit.totalCreditBalance.format()} / ${credit.totalCreditLimit.format()}',
                      pct: double.tryParse(credit.utilizationPct) ?? 0,
                      color: (double.tryParse(credit.utilizationPct) ?? 0) > 30
                          ? AppTheme.dangerRed
                          : AppTheme.primaryEmerald,
                    ),
                    Text(
                      'Estimated from linked Open Banking accounts & credit cards.',
                      style: TextStyle(
                        color: Colors.grey.shade600,
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],
          if (split != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Needs / Wants / Savings (50/30/20)',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 12),
                    _BucketBar(
                      label: 'Needs',
                      amount: split.needTotal.format(),
                      pct: double.tryParse(split.needPct) ?? 0,
                      color: AppTheme.needColor,
                    ),
                    _BucketBar(
                      label: 'Wants',
                      amount: split.wantTotal.format(),
                      pct: double.tryParse(split.wantPct) ?? 0,
                      color: AppTheme.wantColor,
                    ),
                    _BucketBar(
                      label: 'Savings',
                      amount: split.saveTotal.format(),
                      pct: double.tryParse(split.savePct) ?? 0,
                      color: AppTheme.saveColor,
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Expenses by Category',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
              ),
              TextButton.icon(
                onPressed: () => _openAddCategoryDialog(context),
                icon: const Icon(Icons.add, size: 18),
                label: const Text('Add'),
              ),
            ],
          ),
          if (categories.isEmpty)
            const Card(
              child: ListTile(
                leading: Icon(Icons.category_outlined),
                title: Text('No expenses recorded for this month.'),
              ),
            )
          else
            Card(
              child: Column(
                children: categories
                    .map(
                      (c) => ListTile(
                        dense: true,
                        leading: CircleAvatar(
                          radius: 14,
                          backgroundColor: _bucketColor(
                            c.bucket,
                          ).withValues(alpha: 0.14),
                          child: Icon(
                            Icons.label_outline,
                            size: 15,
                            color: _bucketColor(c.bucket),
                          ),
                        ),
                        title: Text(
                          c.category,
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        subtitle: Text(
                          '${c.bucket.toUpperCase()} • ${c.transactionCount} txn • ${c.pctOfSpend}%',
                        ),
                        trailing: Text(
                          c.total.format(),
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                      ),
                    )
                    .toList(),
              ),
            ),
          const SizedBox(height: 16),
          const Text(
            'Connected Accounts',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          if (viewModel.accounts.isEmpty)
            const Card(
              child: ListTile(
                leading: Icon(Icons.info_outline),
                title: Text(
                  'Open Privacy → Bank Connections to link your UK bank accounts.',
                ),
              ),
            )
          else
            ...viewModel.accounts.map(
              (a) => Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: const CircleAvatar(
                    backgroundColor: Color(0xFFCCFBF1),
                    child: Icon(
                      Icons.account_balance,
                      color: AppTheme.primaryEmerald,
                    ),
                  ),
                  title: Text(a.displayName),
                  subtitle: Text(
                    a.creditLimit != null
                        ? '${a.accountType} • Limit ${a.creditLimit!.format()}'
                        : '${a.accountType} • ${a.currency}',
                  ),
                  trailing: Text(
                    a.balance.format(),
                    style: const TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 16,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Color _bucketColor(String bucket) => switch (bucket) {
    'need' => AppTheme.needColor,
    'save' => AppTheme.saveColor,
    _ => AppTheme.wantColor,
  };

  Widget _heroStat(String label, String value) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(label, style: const TextStyle(color: Colors.white60, fontSize: 11)),
      Text(
        value,
        style: const TextStyle(
          color: Colors.white,
          fontWeight: FontWeight.w700,
          fontSize: 14,
        ),
      ),
    ],
  );

  void _openSalaryRuleSheet(BuildContext context) {
    final controller = TextEditingController();
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.only(
          left: 20,
          right: 20,
          top: 20,
          bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Identify Salary Transaction',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            Text(
              'Matching money-in transactions are saved as Income. All other credits are treated as normal Transfers In.',
              style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              decoration: const InputDecoration(
                labelText: 'Salary transaction name',
                hintText: 'e.g. ACME UK LTD PAYROLL',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: () {
                final text = controller.text.trim();
                if (text.length < 2) return;
                Navigator.pop(ctx);
                viewModel.addSalaryRule(text);
              },
              child: const Text('Save Salary Rule'),
            ),
          ],
        ),
      ),
    );
  }

  void _openAddCategoryDialog(BuildContext context) {
    final controller = TextEditingController();
    var bucket = 'want';
    showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setState) => AlertDialog(
          title: const Text('New Category'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: controller,
                decoration: const InputDecoration(
                  labelText: 'Category name',
                  hintText: 'e.g. Entertainment, Pets',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'need', label: Text('Need')),
                  ButtonSegment(value: 'want', label: Text('Want')),
                  ButtonSegment(value: 'save', label: Text('Save')),
                ],
                selected: {bucket},
                onSelectionChanged: (s) => setState(() => bucket = s.first),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                final name = controller.text.trim();
                if (name.isEmpty) return;
                Navigator.pop(ctx);
                viewModel.addCategory(name: name, bucket: bucket);
              },
              child: const Text('Add'),
            ),
          ],
        ),
      ),
    );
  }
}

class _BucketBar extends StatelessWidget {
  const _BucketBar({
    required this.label,
    required this.amount,
    required this.pct,
    required this.color,
  });

  final String label;
  final String amount;
  final double pct;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: const TextStyle(fontWeight: FontWeight.w600)),
              Text('$amount (${pct.toStringAsFixed(1)}%)'),
            ],
          ),
          const SizedBox(height: 4),
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: LinearProgressIndicator(
              value: (pct / 100).clamp(0.0, 1.0),
              minHeight: 8,
              color: color,
              backgroundColor: color.withValues(alpha: 0.14),
            ),
          ),
        ],
      ),
    );
  }
}
