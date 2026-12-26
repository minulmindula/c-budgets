import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/config/app_config.dart';
import '../../../domain/models/models.dart';
import '../../core/app_theme.dart';
import '../app_view_model.dart';

class PrivacyView extends StatelessWidget {
  const PrivacyView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text(
          'Bank Connections (Open Banking)',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  '${viewModel.accounts.length} account(s) connected via TrueLayer.',
                  style: TextStyle(color: Colors.grey.shade700, fontSize: 13),
                ),
                const SizedBox(height: 10),
                FilledButton.icon(
                  onPressed:
                      viewModel.isBusy ? null : viewModel.connectSandboxBank,
                  icon: const Icon(Icons.account_balance_outlined),
                  label: const Text('Connect UK Bank (TrueLayer Sandbox)'),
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
              'Income & Salary Rules',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
            ),
            TextButton.icon(
              onPressed: () => _openAddSalaryRuleDialog(context),
              icon: const Icon(Icons.add, size: 18),
              label: const Text('Add'),
            ),
          ],
        ),
        if (viewModel.salaryRules.isEmpty)
          const Card(
            child: ListTile(
              dense: true,
              leading: Icon(Icons.payments_outlined),
              title: Text(
                'Using default payroll keywords. Add your exact salary transaction name here.',
              ),
            ),
          )
        else
          ...viewModel.salaryRules.map(
            (r) => Card(
              margin: const EdgeInsets.only(bottom: 6),
              child: ListTile(
                dense: true,
                leading: const Icon(
                  Icons.payments_outlined,
                  color: AppTheme.primaryEmerald,
                ),
                title: Text(r.displayName),
                subtitle: Text('Pattern: ${r.merchantPattern}'),
                trailing: IconButton(
                  icon: const Icon(Icons.delete_outline, size: 20),
                  onPressed: () => viewModel.deleteSalaryRule(r.id),
                ),
              ),
            ),
          ),
        const SizedBox(height: 16),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text(
              'Manage Categories',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
            ),
            TextButton.icon(
              onPressed: () => _openCategoryDialog(context),
              icon: const Icon(Icons.add, size: 18),
              label: const Text('Add'),
            ),
          ],
        ),
        Card(
          child: Column(
            children: viewModel.categories
                .map(
                  (c) => ListTile(
                    dense: true,
                    title: Text(c.name),
                    subtitle: Text(c.bucket.toUpperCase()),
                    trailing: const Icon(Icons.edit_outlined, size: 18),
                    onTap: () => _openCategoryDialog(context, existing: c),
                  ),
                )
                .toList(),
          ),
        ),
        const SizedBox(height: 16),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(
                  Icons.security,
                  color: AppTheme.primaryEmerald,
                ),
                title: const Text('TLS Certificate Pinning'),
                subtitle: Text(
                  AppConfig.enforceSslPinning
                      ? 'Enforced'
                      : 'Dev mode (enable in release)',
                ),
              ),
              SwitchListTile(
                secondary: const Icon(Icons.fingerprint),
                title: const Text('Biometric Lock on Resume'),
                value: viewModel.biometricEnabled,
                onChanged: viewModel.setBiometricEnabled,
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        const Text(
          'GDPR Consent Audit Trail',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 8),
        ...viewModel.consents.map(
          (c) => Card(
            margin: const EdgeInsets.only(bottom: 6),
            child: ListTile(
              dense: true,
              leading: const Icon(
                Icons.check_circle,
                color: AppTheme.primaryEmerald,
              ),
              title: Text(c.consentType),
              subtitle: Text(
                'v${c.policyVersion} • ${DateFormat('dd MMM yyyy HH:mm').format(c.grantedAt.toLocal())}',
              ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        FilledButton.tonalIcon(
          onPressed: viewModel.isBusy ? null : viewModel.exportGdprData,
          icon: const Icon(Icons.download_outlined),
          label: const Text('Export My Data (GDPR Art. 20)'),
        ),
        if (viewModel.exportedJson != null) ...[
          const SizedBox(height: 10),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: SelectableText(
                viewModel.exportedJson!.substring(
                  0,
                  viewModel.exportedJson!.length.clamp(0, 800),
                ),
                style: const TextStyle(fontFamily: 'monospace', fontSize: 11),
              ),
            ),
          ),
        ],
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: viewModel.isBusy ? null : viewModel.signOut,
          icon: const Icon(Icons.logout),
          label: const Text('Sign Out'),
        ),
        const SizedBox(height: 12),
        FilledButton.icon(
          style: FilledButton.styleFrom(backgroundColor: AppTheme.dangerRed),
          onPressed: viewModel.isBusy ? null : () => _confirmErase(context),
          icon: const Icon(Icons.delete_forever_outlined),
          label: const Text('Delete Account & Purge Data (Art. 17)'),
        ),
      ],
    );
  }

  void _openAddSalaryRuleDialog(BuildContext context) {
    final controller = TextEditingController();
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Add Salary Transaction Name'),
        content: TextField(
          controller: controller,
          decoration: const InputDecoration(
            labelText: 'Merchant / reference name',
            hintText: 'e.g. ACME UK LTD PAYROLL',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final text = controller.text.trim();
              if (text.length < 2) return;
              Navigator.pop(ctx);
              viewModel.addSalaryRule(text);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }

  void _openCategoryDialog(BuildContext context, {BudgetCategory? existing}) {
    final controller = TextEditingController(text: existing?.name ?? '');
    var bucket = existing?.bucket ?? 'want';
    showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setState) => AlertDialog(
          title: Text(existing == null ? 'New Category' : 'Edit Category'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: controller,
                decoration: const InputDecoration(
                  labelText: 'Category name',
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
                if (existing == null) {
                  viewModel.addCategory(name: name, bucket: bucket);
                } else {
                  viewModel.updateCategory(
                    categoryId: existing.id,
                    name: name,
                    bucket: bucket,
                  );
                }
              },
              child: Text(existing == null ? 'Add' : 'Update'),
            ),
          ],
        ),
      ),
    );
  }

  void _confirmErase(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Permanent GDPR Erasure'),
        content: const Text(
          'This revokes all Open Banking tokens, purges stored receipt files, and permanently deletes your database records.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppTheme.dangerRed),
            onPressed: () {
              Navigator.pop(ctx);
              viewModel.eraseAccount();
            },
            child: const Text('Erase Everything'),
          ),
        ],
      ),
    );
  }
}
