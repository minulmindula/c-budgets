import 'package:flutter/material.dart';

import '../../../core/config/app_config.dart';
import '../../core/app_theme.dart';
import '../app_view_model.dart';

class AuthGateView extends StatefulWidget {
  const AuthGateView({super.key, required this.viewModel});

  final AppViewModel viewModel;

  @override
  State<AuthGateView> createState() => _AuthGateViewState();
}

class _AuthGateViewState extends State<AuthGateView> {
  final _emailController = TextEditingController(text: 'alice@example.co.uk');
  bool _openBankingConsent = true;
  bool _ocrConsent = true;
  bool _aiConsent = true;

  @override
  void dispose() {
    _emailController.dispose();
    super.dispose();
  }

  bool get _canProceed => _openBankingConsent && _ocrConsent && _aiConsent;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Icon(
                        Icons.shield_outlined,
                        size: 48,
                        color: AppTheme.primaryEmerald,
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'C-Budgets Secure',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'UK/EU GDPR-compliant personal budgeting.\nZero direct database exposure.',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: Colors.grey.shade600),
                      ),
                      const SizedBox(height: 24),
                      TextField(
                        controller: _emailController,
                        keyboardType: TextInputType.emailAddress,
                        decoration: const InputDecoration(
                          labelText: 'Email address',
                          border: OutlineInputBorder(),
                          prefixIcon: Icon(Icons.email_outlined),
                        ),
                      ),
                      const SizedBox(height: 16),
                      const Text(
                        'Explicit GDPR Consents (Art. 7)',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                      CheckboxListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        value: _openBankingConsent,
                        onChanged: (v) =>
                            setState(() => _openBankingConsent = v ?? false),
                        title: const Text('TrueLayer Open Banking read-only sync'),
                      ),
                      CheckboxListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        value: _ocrConsent,
                        onChanged: (v) =>
                            setState(() => _ocrConsent = v ?? false),
                        title: const Text('Private S3 receipt OCR & line-item split'),
                      ),
                      CheckboxListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        value: _aiConsent,
                        onChanged: (v) =>
                            setState(() => _aiConsent = v ?? false),
                        title: const Text(
                          'PII-redacted zero-retention AI saving tips',
                        ),
                      ),
                      const SizedBox(height: 16),
                      if (widget.viewModel.error != null) ...[
                        Text(
                          '${widget.viewModel.error!}\n(API: ${AppConfig.apiBaseUrl})',
                          style: const TextStyle(color: AppTheme.dangerRed, fontSize: 12),
                        ),
                        const SizedBox(height: 12),
                      ],
                      FilledButton.icon(
                        onPressed: (!_canProceed || widget.viewModel.isBusy)
                            ? null
                            : () => widget.viewModel.signInDevPkce(
                                  _emailController.text.trim(),
                                  consents: const [
                                    'open_banking',
                                    'ocr_processing',
                                    'ai_insights',
                                  ],
                                ),
                        icon: const Icon(Icons.lock_open_rounded),
                        label: const Text('Sign In with OAuth2 + PKCE'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
