import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class FixedBillsTab extends StatefulWidget {
  const FixedBillsTab({super.key});

  @override
  State<FixedBillsTab> createState() => _FixedBillsTabState();
}

class _FixedBillsTabState extends State<FixedBillsTab> {
  final List<Map<String, dynamic>> _bills = [
    {'name': 'Apartment Rent', 'amount': 1200.0, 'dueDate': 1, 'category': 'Housing', 'autoPay': true},
    {'name': 'Netflix Subscription', 'amount': 15.99, 'dueDate': 15, 'category': 'Entertainment', 'autoPay': true},
    {'name': 'Microsoft 365 Family', 'amount': 9.99, 'dueDate': 18, 'category': 'Subscriptions', 'autoPay': true},
    {'name': 'Car Insurance', 'amount': 145.0, 'dueDate': 22, 'category': 'Insurance', 'autoPay': true},
  ];

  @override
  Widget build(BuildContext context) {
    final totalFixed = _bills.fold<double>(0, (sum, item) => sum + (item['amount'] as double));

    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Fixed Monthly Bills',
                style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              FloatingActionButton.small(
                onPressed: () => _showAddBillModal(context),
                backgroundColor: const Color(0xFF38BDF8),
                child: const Icon(Icons.add, color: Colors.black),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Subscriptions & Due Dates',
            style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 14),
          ),
          const SizedBox(height: 16),
          // Total Fixed Bills Banner
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1E293B),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: const Color(0xFF38BDF8).withOpacity(0.4)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Total Fixed Bills', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
                    const SizedBox(height: 4),
                    Text('\$${totalFixed.toStringAsFixed(2)}', style: GoogleFonts.outfit(fontSize: 28, fontWeight: FontWeight.bold, color: const Color(0xFF38BDF8))),
                  ],
                ),
                const CircleAvatar(
                  backgroundColor: Color(0xFF38BDF8),
                  child: Icon(Icons.calendar_today, color: Colors.black),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          Expanded(
            child: ListView.builder(
              itemCount: _bills.length,
              itemBuilder: (context, index) {
                final bill = _bills[index];
                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: const Color(0xFF38BDF8).withOpacity(0.2),
                      child: const Icon(Icons.event_repeat, color: Color(0xFF38BDF8)),
                    ),
                    title: Text(bill['name'], style: GoogleFonts.inter(fontWeight: FontWeight.bold, color: Colors.white)),
                    subtitle: Text('Due: ${bill['dueDate']}st/th of month • ${bill['category']}', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
                    trailing: Text(
                      '-\$${(bill['amount'] as double).toStringAsFixed(2)}',
                      style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold, color: const Color(0xFFFF5252)),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  void _showAddBillModal(BuildContext context) {
    final nameController = TextEditingController();
    final amountController = TextEditingController();
    final dueDateController = TextEditingController();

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
            Text('Add Fixed Subscription / Bill', style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white)),
            const SizedBox(height: 16),
            TextField(
              controller: nameController,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: 'Bill Name (e.g. Rent, Netflix)',
                filled: true,
                fillColor: const Color(0xFF0F172A),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
            const SizedBox(height: 12),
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
              controller: dueDateController,
              keyboardType: TextInputType.number,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: 'Monthly Due Date (Day 1 - 31)',
                filled: true,
                fillColor: const Color(0xFF0F172A),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: () {
                if (nameController.text.isNotEmpty && amountController.text.isNotEmpty) {
                  setState(() {
                    _bills.add({
                      'name': nameController.text,
                      'amount': double.tryParse(amountController.text) ?? 0.0,
                      'dueDate': int.tryParse(dueDateController.text) ?? 1,
                      'category': 'Subscription',
                      'autoPay': true,
                    });
                  });
                  Navigator.pop(context);
                }
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF38BDF8),
                padding: const EdgeInsets.symmetric(vertical: 14),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              child: Text('Save Fixed Bill', style: GoogleFonts.inter(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 16)),
            ),
          ],
        ),
      ),
    );
  }
}
