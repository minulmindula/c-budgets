import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class TransactionsTab extends StatefulWidget {
  const TransactionsTab({super.key});

  @override
  State<TransactionsTab> createState() => _TransactionsTabState();
}

class _TransactionsTabState extends State<TransactionsTab> {
  String selectedFilter = 'All';

  final List<Map<String, dynamic>> _transactions = [
    {'title': 'Car Emergency Repair', 'category': 'Unplanned / Misc', 'amount': '-\$280.00', 'date': 'Aug 09, 2026', 'icon': Icons.warning_amber_rounded, 'color': const Color(0xFFFF9800), 'isUnplanned': true},
    {'title': 'Grocery Shopping', 'category': 'Food & Dining', 'amount': '-\$124.50', 'date': 'Aug 09, 2026', 'icon': Icons.shopping_bag, 'color': const Color(0xFFFF5722), 'isUnplanned': false},
    {'title': 'Monthly Salary (Job 1)', 'category': 'Income', 'amount': '+\$3,200.00', 'date': 'Aug 08, 2026', 'icon': Icons.attach_money, 'color': const Color(0xFF4CAF50), 'isUnplanned': false},
    {'title': 'Electric Bill', 'category': 'Bills & Utilities', 'amount': '-\$85.00', 'date': 'Aug 07, 2026', 'icon': Icons.receipt, 'color': const Color(0xFF00BCD4), 'isUnplanned': false},
  ];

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
                'Transaction History',
                style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              Row(
                children: [
                  OutlinedButton.icon(
                    onPressed: () => _showAddTransactionModal(context, isUnplanned: true),
                    icon: const Icon(Icons.warning_amber, color: Color(0xFFFF9800), size: 18),
                    label: Text('+ Misc', style: GoogleFonts.inter(color: const Color(0xFFFF9800), fontWeight: FontWeight.bold)),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                      side: const BorderSide(color: Color(0xFFFF9800)),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FloatingActionButton.small(
                    onPressed: () => _showAddTransactionModal(context, isUnplanned: false),
                    backgroundColor: const Color(0xFF00E676),
                    child: const Icon(Icons.add, color: Colors.black),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 16),
          // Filter Chips
          Row(
            children: ['All', 'Unplanned', 'Expense', 'Income'].map((filter) {
              final isSelected = selectedFilter == filter;
              return Padding(
                padding: const EdgeInsets.only(right: 8.0),
                child: ChoiceChip(
                  label: Text(filter),
                  selected: isSelected,
                  selectedColor: const Color(0xFF00E676),
                  labelStyle: TextStyle(
                    color: isSelected ? Colors.black : Colors.white,
                    fontWeight: FontWeight.w600,
                  ),
                  onSelected: (selected) {
                    if (selected) setState(() => selectedFilter = filter);
                  },
                ),
              );
            }).toList(),
          ),
          const SizedBox(height: 16),
          Expanded(
            child: ListView.builder(
              itemCount: _transactions.length,
              itemBuilder: (context, index) {
                final tx = _transactions[index];
                return _buildTransactionTile(
                  tx['title'],
                  tx['category'],
                  tx['amount'],
                  tx['date'],
                  tx['icon'],
                  tx['color'],
                  tx['isUnplanned'],
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTransactionTile(String title, String category, String amount, String date, IconData icon, Color color, bool isUnplanned) {
    final isIncome = amount.startsWith('+');
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withOpacity(0.2),
          child: Icon(icon, color: color),
        ),
        title: Row(
          children: [
            Expanded(child: Text(title, style: GoogleFonts.inter(fontWeight: FontWeight.w600, color: Colors.white))),
            if (isUnplanned)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(color: const Color(0xFFFF9800).withOpacity(0.2), borderRadius: BorderRadius.circular(4)),
                child: Text('UNPLANNED', style: GoogleFonts.inter(fontSize: 10, color: const Color(0xFFFF9800), fontWeight: FontWeight.bold)),
              ),
          ],
        ),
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

  void _showAddTransactionModal(BuildContext context, {required bool isUnplanned}) {
    final amountController = TextEditingController();
    final noteController = TextEditingController();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF1E293B),
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (context) => Padding(
        padding: EdgeInsets.only(
          left: 20, right: 20, top: 20,
          bottom: MediaQuery.of(context).viewInsets.bottom + 20,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              isUnplanned ? 'Add Unplanned / Misc Expense' : 'Add New Transaction',
              style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: isUnplanned ? const Color(0xFFFF9800) : Colors.white),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: amountController,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: 'Amount (\$)',
                prefixText: '\$ ',
                filled: true,
                fillColor: const Color(0xFF0F172A),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: noteController,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: isUnplanned ? 'Description (e.g. Car Repair, Medical)' : 'Note / Title',
                filled: true,
                fillColor: const Color(0xFF0F172A),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: () {
                if (amountController.text.isNotEmpty) {
                  setState(() {
                    _transactions.insert(0, {
                      'title': noteController.text.isNotEmpty ? noteController.text : (isUnplanned ? 'Unplanned Expense' : 'Expense'),
                      'category': isUnplanned ? 'Unplanned / Misc' : 'General Expense',
                      'amount': '-\$${double.tryParse(amountController.text)?.toStringAsFixed(2)}',
                      'date': 'Today',
                      'icon': isUnplanned ? Icons.warning_amber_rounded : Icons.shopping_bag,
                      'color': isUnplanned ? const Color(0xFFFF9800) : const Color(0xFFFF5722),
                      'isUnplanned': isUnplanned,
                    });
                  });
                  Navigator.pop(context);
                }
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: isUnplanned ? const Color(0xFFFF9800) : const Color(0xFF00E676),
                padding: const EdgeInsets.symmetric(vertical: 14),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              child: Text(
                isUnplanned ? 'Save Misc Expense' : 'Save Transaction',
                style: GoogleFonts.inter(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 16),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
