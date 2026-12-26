import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../core/app_theme.dart';
import '../app_view_model.dart';

class UploadsView extends StatelessWidget {
  const UploadsView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  String _sampleTescoReceipt() {
    final yesterday = DateFormat('yyyy-MM-dd')
        .format(DateTime.now().subtract(const Duration(days: 1)));
    return 'TESCO EXPRESS UK\n'
        '$yesterday\n'
        'Chicken breast and rice 28.00\n'
        'Fresh milk bread eggs 20.00\n'
        'Chocolate crisps snacks 12.00\n'
        'TOTAL 60.00\n';
  }

  String _sampleCsvStatement() {
    final today = DateFormat('yyyy-MM-dd').format(DateTime.now());
    return 'date,merchant,amount,currency\n'
        '$today,ALDI STORES UK,-34.25,GBP\n'
        '$today,COSTA COFFEE LONDON,-4.80,GBP\n';
  }

  @override
  Widget build(BuildContext context) {
    final last = viewModel.lastUploadResult;
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  '4-Step Pre-Signed Upload Pipeline',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  'Files upload directly to private encrypted S3/R2 storage via 5-minute pre-signed URLs, then OCR extracts line items and reconciles without double-counting.',
                  style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
                ),
                const SizedBox(height: 14),
                FilledButton.icon(
                  onPressed: viewModel.isBusy
                      ? null
                      : () => viewModel.uploadAndProcessDocument(
                            filename: 'tesco_receipt.txt',
                            contentType: 'text/plain',
                            documentKind: 'receipt',
                            contentText: _sampleTescoReceipt(),
                          ),
                  icon: const Icon(Icons.receipt_long_outlined),
                  label: const Text('Upload Sample £60 Tesco Receipt'),
                ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: viewModel.isBusy
                      ? null
                      : () => viewModel.uploadAndProcessDocument(
                            filename: 'bank_statement.csv',
                            contentType: 'text/csv',
                            documentKind: 'statement',
                            contentText: _sampleCsvStatement(),
                          ),
                  icon: const Icon(Icons.table_chart_outlined),
                  label: const Text('Import Sample CSV Statement'),
                ),
              ],
            ),
          ),
        ),
        if (last != null) ...[
          const SizedBox(height: 12),
          Card(
            color: const Color(0xFFECFDF5),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Last Upload: ${last.status.toUpperCase()}',
                    style: const TextStyle(
                      fontWeight: FontWeight.w700,
                      color: AppTheme.deepPine,
                    ),
                  ),
                  if (last.matchedTransactionId != null)
                    Text(
                      'Matched transaction: ${last.matchedTransactionId} (score ${last.matchScore})',
                    ),
                  if (last.transactionsImported > 0)
                    Text('Imported ${last.transactionsImported} new transactions.'),
                ],
              ),
            ),
          ),
        ],
        const SizedBox(height: 16),
        const Text(
          'Processed Documents',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        ...viewModel.uploads.map(
          (u) => Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              leading: Icon(
                u.documentKind == 'receipt'
                    ? Icons.receipt_long
                    : Icons.description_outlined,
                color: AppTheme.primaryEmerald,
              ),
              title: Text(u.merchant ?? u.filename),
              subtitle: Text(
                '${u.status} • ${u.lineItems.length} line items',
              ),
              trailing: u.total != null
                  ? Text(
                      u.total!.format(),
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    )
                  : null,
            ),
          ),
        ),
      ],
    );
  }
}
