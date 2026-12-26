import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../domain/models/models.dart';
import '../../core/app_theme.dart';
import '../../core/widgets/month_selector_bar.dart';
import '../app_view_model.dart';

class TransactionsView extends StatelessWidget {
  const TransactionsView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    final filter = viewModel.selectedBucketFilter;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
          child: MonthSelectorBar(
            label: viewModel.selectedMonthLabel,
            isBusy: viewModel.isBusy,
            onPrevious: () => viewModel.changeSelectedMonth(-1),
            onNext: () => viewModel.changeSelectedMonth(1),
          ),
        ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
          child: Row(
            children: [
              _chip('All', null, filter),
              const SizedBox(width: 8),
              _chip('Needs', 'need', filter),
              const SizedBox(width: 8),
              _chip('Wants', 'want', filter),
              const SizedBox(width: 8),
              _chip('Savings', 'save', filter),
            ],
          ),
        ),
        Expanded(
          child: viewModel.transactions.isEmpty
              ? const Center(
                  child: Text('No transactions yet. Connect a bank or upload a CSV.'),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: viewModel.transactions.length,
                  itemBuilder: (context, idx) {
                    final tx = viewModel.transactions[idx];
                    return Card(
                      margin: const EdgeInsets.only(bottom: 10),
                      child: ListTile(
                        onTap: () => _openEditSheet(context, tx),
                        title: Row(
                          children: [
                            Expanded(
                              child: Text(
                                tx.merchant,
                                style: const TextStyle(fontWeight: FontWeight.w600),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                            if (tx.lineItems.isNotEmpty)
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 6,
                                  vertical: 2,
                                ),
                                decoration: BoxDecoration(
                                  color: AppTheme.primaryEmerald.withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Text(
                                  '${tx.lineItems.length} items split',
                                  style: const TextStyle(
                                    fontSize: 10,
                                    color: AppTheme.primaryEmerald,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ),
                          ],
                        ),
                        subtitle: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${DateFormat('dd MMM yyyy').format(tx.txnDate)} • ${tx.category} • ${tx.bucket.toUpperCase()}',
                            ),
                            if (tx.lineItems.isNotEmpty)
                              Padding(
                                padding: const EdgeInsets.only(top: 6),
                                child: Wrap(
                                  spacing: 6,
                                  runSpacing: 4,
                                  children: tx.lineItems
                                      .map(
                                        (li) => Chip(
                                          visualDensity: VisualDensity.compact,
                                          label: Text(
                                            '${li.description}: ${li.amount.format()} [${li.bucket}]',
                                            style: const TextStyle(fontSize: 11),
                                          ),
                                        ),
                                      )
                                      .toList(),
                                ),
                              ),
                          ],
                        ),
                        trailing: Text(
                          tx.amount.format(showSign: true),
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            color: tx.amount.isNegative
                                ? const Color(0xFF0F172A)
                                : AppTheme.primaryEmerald,
                          ),
                        ),
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }

  Widget _chip(String label, String? value, String? current) {
    return ChoiceChip(
      label: Text(label),
      selected: value == current,
      onSelected: (_) => viewModel.setBucketFilter(value),
    );
  }

  void _openEditSheet(BuildContext context, BudgetTransaction tx) {
    final controller = TextEditingController(text: tx.category);
    var selectedBucket = tx.bucket;
    var saveRule = true;

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setState) => Padding(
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
              Text(
                'Categorize ${tx.merchant}',
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: controller,
                decoration: const InputDecoration(
                  labelText: 'Category',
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
                selected: {selectedBucket},
                onSelectionChanged: (s) =>
                    setState(() => selectedBucket = s.first),
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                value: saveRule,
                onChanged: (v) => setState(() => saveRule = v),
                title: const Text('Always apply this rule for merchant'),
              ),
              const SizedBox(height: 8),
              FilledButton(
                onPressed: () {
                  Navigator.pop(ctx);
                  viewModel.updateTransactionCategory(
                    transactionId: tx.id,
                    category: controller.text.trim(),
                    bucket: selectedBucket,
                    saveRule: saveRule,
                  );
                },
                child: const Text('Save Category'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
