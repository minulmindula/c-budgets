import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class BudgetsTab extends StatelessWidget {
  const BudgetsTab({super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Monthly Budgets',
                style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              FloatingActionButton.small(
                onPressed: () {},
                backgroundColor: const Color(0xFF00E676),
                child: const Icon(Icons.add, color: Colors.black),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'August 2026 Targets',
            style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 14),
          ),
          const SizedBox(height: 20),
          Expanded(
            child: ListView(
              children: [
                _buildBudgetCard('Food & Dining', '\$450.00 spent', '\$600.00 limit', 0.75, const Color(0xFFFF5722), Icons.restaurant),
                _buildBudgetCard('Shopping', '\$280.00 spent', '\$300.00 limit', 0.93, const Color(0xFFE91E63), Icons.shopping_bag),
                _buildBudgetCard('Transportation', '\$90.00 spent', '\$200.00 limit', 0.45, const Color(0xFF2196F3), Icons.directions_bus),
                _buildBudgetCard('Entertainment', '\$120.00 spent', '\$150.00 limit', 0.80, const Color(0xFF3F51B5), Icons.movie),
                _buildBudgetCard('Bills & Utilities', '\$85.00 spent', '\$250.00 limit', 0.34, const Color(0xFF00BCD4), Icons.receipt),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBudgetCard(
    String categoryName,
    String spentText,
    String limitText,
    double progress,
    Color color,
    IconData icon,
  ) {
    final isWarning = progress >= 0.9;
    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(
                  backgroundColor: color.withOpacity(0.2),
                  child: Icon(icon, color: color),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(categoryName, style: GoogleFonts.inter(fontWeight: FontWeight.bold, fontSize: 16, color: Colors.white)),
                      Text('$spentText of $limitText', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
                    ],
                  ),
                ),
                Text(
                  '${(progress * 100).toInt()}%',
                  style: GoogleFonts.outfit(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: isWarning ? const Color(0xFFFF5252) : const Color(0xFF00E676),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: LinearProgressIndicator(
                value: progress,
                minHeight: 8,
                backgroundColor: const Color(0xFF0F172A),
                valueColor: AlwaysStoppedAnimation<Color>(
                  isWarning ? const Color(0xFFFF5252) : color,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
