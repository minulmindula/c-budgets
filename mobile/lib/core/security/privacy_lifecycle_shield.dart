import 'dart:async';
import 'dart:ui';

import 'package:flutter/material.dart';

import 'biometric_service.dart';

/// Wraps the application root to blur financial data on backgrounding or inactivity
/// and gate cold launch / resume behind Android BiometricPrompt or iOS Face ID / Touch ID.
class PrivacyLifecycleShield extends StatefulWidget {
  const PrivacyLifecycleShield({
    super.key,
    required this.child,
    required this.biometricEnabled,
    this.lockOnStart = false,
    this.inactivityTimeout = const Duration(minutes: 2),
  });

  final Widget child;
  final bool biometricEnabled;
  final bool lockOnStart;
  final Duration inactivityTimeout;

  @override
  State<PrivacyLifecycleShield> createState() => _PrivacyLifecycleShieldState();
}

class _PrivacyLifecycleShieldState extends State<PrivacyLifecycleShield>
    with WidgetsBindingObserver {
  final BiometricService _biometrics = BiometricService();
  Timer? _inactivityTimer;
  bool _blurred = false;
  bool _locked = false;
  bool _isAuthenticating = false;
  String? _authMessage;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    if (widget.lockOnStart && widget.biometricEnabled) {
      _blurred = true;
      _locked = true;
      WidgetsBinding.instance.addPostFrameCallback((_) => _unlock());
    } else {
      _resetInactivityTimer();
    }
  }

  @override
  void didUpdateWidget(covariant PrivacyLifecycleShield oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.lockOnStart &&
        widget.biometricEnabled &&
        (!oldWidget.lockOnStart || !oldWidget.biometricEnabled)) {
      setState(() {
        _blurred = true;
        _locked = true;
      });
      WidgetsBinding.instance.addPostFrameCallback((_) => _unlock());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _inactivityTimer?.cancel();
    super.dispose();
  }

  void _resetInactivityTimer() {
    _inactivityTimer?.cancel();
    _inactivityTimer = Timer(widget.inactivityTimeout, () {
      if (!mounted) return;
      setState(() {
        _blurred = true;
        if (widget.biometricEnabled) _locked = true;
      });
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused) {
      // Ignore transient inactive state caused by the OS biometric prompt itself.
      if (_isAuthenticating) return;
      setState(() {
        _blurred = true;
        if (widget.biometricEnabled) _locked = true;
      });
    } else if (state == AppLifecycleState.resumed) {
      if (_locked && widget.biometricEnabled) {
        _unlock();
      } else if (!_locked) {
        setState(() => _blurred = false);
        _resetInactivityTimer();
      }
    }
  }

  Future<void> _unlock() async {
    if (_isAuthenticating) return;
    if (!widget.biometricEnabled) {
      setState(() {
        _blurred = false;
        _locked = false;
        _authMessage = null;
      });
      _resetInactivityTimer();
      return;
    }

    setState(() {
      _isAuthenticating = true;
      _authMessage = null;
    });
    final didAuth = await _biometrics.authenticate(
      reason: 'Unlock your secure C-Budgets data',
    );
    if (!mounted) return;
    setState(() {
      _isAuthenticating = false;
      if (didAuth) {
        _blurred = false;
        _locked = false;
        _authMessage = null;
        _resetInactivityTimer();
      } else {
        _authMessage = 'Authentication cancelled. Tap below to try again.';
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Listener(
      onPointerDown: (_) {
        if (!_blurred && !_locked) _resetInactivityTimer();
      },
      child: Stack(
        children: [
          widget.child,
          if (_blurred || _locked)
            Positioned.fill(
              child: BackdropFilter(
                filter: ImageFilter.blur(sigmaX: 18, sigmaY: 18),
                child: ColoredBox(
                  color: const Color(0xCC064E3B),
                  child: Center(
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(
                            Icons.lock_outline_rounded,
                            size: 56,
                            color: Colors.white,
                          ),
                          const SizedBox(height: 16),
                          Text(
                            _locked ? 'Session Locked' : 'Privacy Shield Active',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.w600,
                              decoration: TextDecoration.none,
                            ),
                          ),
                          if (_authMessage != null) ...[
                            const SizedBox(height: 10),
                            Text(
                              _authMessage!,
                              textAlign: TextAlign.center,
                              style: const TextStyle(
                                color: Colors.white70,
                                fontSize: 13,
                                decoration: TextDecoration.none,
                              ),
                            ),
                          ],
                          const SizedBox(height: 20),
                          FilledButton.icon(
                            onPressed: _isAuthenticating ? null : _unlock,
                            icon: Icon(
                              widget.biometricEnabled
                                  ? Icons.fingerprint
                                  : Icons.visibility_outlined,
                            ),
                            label: Text(
                              widget.biometricEnabled
                                  ? 'Unlock with Biometrics'
                                  : 'Resume Session',
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
