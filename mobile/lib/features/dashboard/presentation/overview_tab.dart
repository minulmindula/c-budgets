import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class OverviewTab extends StatelessWidget {
  const OverviewTab({super.key});

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Total Balance Card
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFF00E676), Color(0xFF00B0FF)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(24),
              boxShadow: [
                BoxShadow(
                  color: const Color(0xFF00E676).withOpacity(0.3),
                  blurRadius: 16,
                  offset: const Offset(0, 8),
                ),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Total Net Balance',
                  style: GoogleFonts.inter(fontSize: 14, color: Colors.black87, fontWeight: FontWeight.w500),
                ),
                const SizedBox(height: 8),
                Text(
                  '\$4,850.50',
                  style: GoogleFonts.outfit(fontSize: 36, fontWeight: FontWeight.bold, color: Colors.black),
                ),
                const SizedBox(height: 20),
                Row(
                  children: [
                    _buildBalanceBadge(Icons.arrow_upward, 'Income', '\$3,200.00', Colors.black87),
                    const SizedBox(width: 24),
                    _buildBalanceBadge(Icons.arrow_downward, 'Expenses', '\$1,349.50', Colors.black87),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 28),

          // Accounts Summary
          Text(
            'Your Financial Accounts',
            style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 12),
          _buildAccountTile(Icons.account_balance, 'Main Checking Account', 'Bank Account', '\$3,450.00', const Color(0xFF38BDF8)),
          _buildAccountTile(Icons.credit_card, 'Rewards Credit Card', 'Credit Card', '-\$450.00', const Color(0xFFFF5252)),
          _buildAccountTile(Icons.payments, 'Cash Wallet', 'Cash', '\$1,850.50', const Color(0xFF00E676)),

          const SizedBox(height: 28),

          // Recent Activity Header
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Recent Transactions',
                style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              TextButton(
                onPressed: () {},
                child: Text('See All', style: GoogleFonts.inter(color: const Color(0xFF00E676))),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _buildTransactionItem('Grocery Shopping', 'Food & Dining', '-\$124.50', 'Today, 2:30 PM', Icons.shopping_bag, const Color(0xFFFF5722)),
          _buildTransactionItem('Monthly Salary', 'Income', '+\$3,200.00', 'Yesterday', Icons.attach_money, const Color(0xFF4CAF50)),
          _buildTransactionItem('Electric Utility Bill', 'Bills & Utilities', '-\$85.00', 'Aug 07, 2026', Icons.receipt, const Color(0xFF00BCD4)),
        ],
      ),
    );
  }

  Widget _buildBalanceBadge(IconData icon, String label, String amount, Color textColor) {
    return Row(
      children: [
        CircleAvatar(
          radius: 14,
          backgroundColor: Colors.black.withOpacity(0.15),
          child: Icon(icon, size: 16, color: textColor),
        ),
        const SizedBox(width: 8),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: GoogleFonts.inter(fontSize: 12, color: textColor.withOpacity(0.8))),
            Text(amount, style: GoogleFonts.inter(fontSize: 14, fontWeight: FontWeight.bold, color: textColor)),
          ],
        )
      ],
    );
  }

  Widget _buildAccountTile(IconData icon, String title, String subtitle, String balance, Color color) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withOpacity(0.2),
          child: Icon(icon, color: color),
        ),
        title: Text(title, style: GoogleFonts.inter(fontWeight: FontWeight.w600, color: Colors.white)),
        subtitle: Text(subtitle, style: GoogleFonts.inter(color: const Color(0xFF94A3B8))),
        trailing: Text(
          balance,
          style: GoogleFonts.outfit(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.white),
        ),
      ),
    );
  }

  Widget _buildTransactionItem(String title, String category, String amount, String date, IconData icon, Color color) {
    final isIncome = amount.startsWith('+');
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withOpacity(0.2),
          child: Icon(icon, color: color),
        ),
        title: Text(title, style: GoogleFonts.inter(fontWeight: FontWeight.w600, color: Colors.white)),
        subtitle: Text('$category • $date', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
        trailing: Text(
          amount,
          style: GoogleFonts.outfit(
            fontSize: 16,
            fontWeight: FontWeight.bold,
            color: isIncome ? const Color(0xFF00E676) : const Color(0xFFFF5252),
          ),
        ),
      ),
    );
  }
}
