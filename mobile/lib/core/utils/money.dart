import 'package:intl/intl.dart';

/// Exact integer minor-unit (pence/cents) monetary value — zero floating-point math.
class Money implements Comparable<Money> {
  const Money(this.minorUnits, {this.currency = 'GBP'});

  final int minorUnits;
  final String currency;

  static const Money zero = Money(0);

  /// Parse canonical decimal strings from the backend API (e.g. "-60.00", "2450.5", "12").
  factory Money.parse(String raw, {String currency = 'GBP'}) {
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return Money(0, currency: currency);

    final isNegative = trimmed.startsWith('-');
    final unsigned = isNegative ? trimmed.substring(1) : trimmed;
    final parts = unsigned.split('.');

    final whole = int.parse(parts[0].isEmpty ? '0' : parts[0]);
    var fracStr = parts.length > 1 ? parts[1] : '00';
    if (fracStr.length == 1) {
      fracStr = '${fracStr}0';
    } else if (fracStr.length > 2) {
      fracStr = fracStr.substring(0, 2);
    }
    final frac = int.parse(fracStr);
    final total = (whole * 100) + frac;
    return Money(isNegative ? -total : total, currency: currency);
  }

  Money operator +(Money other) =>
      Money(minorUnits + other.minorUnits, currency: currency);

  Money operator -(Money other) =>
      Money(minorUnits - other.minorUnits, currency: currency);

  Money abs() => Money(minorUnits.abs(), currency: currency);

  bool get isNegative => minorUnits < 0;
  bool get isZero => minorUnits == 0;

  String get symbol => switch (currency.toUpperCase()) {
    'EUR' => '€',
    'USD' => '\$',
    _ => '£',
  };

  /// Format with locale thousands separators while preserving exact minor digits.
  String format({bool showSign = false}) {
    final absUnits = minorUnits.abs();
    final whole = absUnits ~/ 100;
    final frac = (absUnits % 100).toString().padLeft(2, '0');
    final formattedWhole = NumberFormat('#,##0', 'en_GB').format(whole);
    final sign = isNegative
        ? '-'
        : (showSign && minorUnits > 0 ? '+' : '');
    return '$sign$symbol$formattedWhole.$frac';
  }

  String toDecimalString() {
    final absUnits = minorUnits.abs();
    final whole = absUnits ~/ 100;
    final frac = (absUnits % 100).toString().padLeft(2, '0');
    return '${isNegative ? '-' : ''}$whole.$frac';
  }

  @override
  int compareTo(Money other) => minorUnits.compareTo(other.minorUnits);

  @override
  bool operator ==(Object other) =>
      other is Money &&
      other.minorUnits == minorUnits &&
      other.currency == currency;

  @override
  int get hashCode => Object.hash(minorUnits, currency);

  @override
  String toString() => format();
}
