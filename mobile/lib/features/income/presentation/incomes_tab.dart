import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class IncomesTab extends StatefulWidget {
  const IncomesTab({super.key});

  @override
  State<IncomesTab> createState() => _IncomesTabState();
}

class _IncomesTabState extends State<IncomesTab> {
  final List<Map<String, dynamic>> _incomes = [
    {'name': 'Job 1 (Tech Corp)', 'amount': 3200.0, 'payday': '25th of month', 'frequency': 'Monthly'},
    {'name': 'Job 2 (Freelance)', 'amount': 850.0, 'payday': 'Last day of month', 'frequency': 'Monthly'},
    {'name': 'Side Consulting', 'amount': 500.0, 'payday': 'Every 4 weeks', 'frequency': '4-Weekly'},
  ];

  @override
  Widget build(BuildContext context) {
    final totalIncome = _incomes.fold<double>(0, (sum, item) => sum + (item['amount'] as double));

    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Income Streams',
                style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
              ),
              FloatingActionButton.small(
                onPressed: () => _showAddIncomeModal(context),
                backgroundColor: const Color(0xFF00E676),
                child: const Icon(Icons.add, color: Colors.black),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Multiple Paydays & Schedules',
            style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 14),
          ),
          const SizedBox(height: 16),
          // Total Monthly Income Banner
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1E293B),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: const Color(0xFF00E676).withOpacity(0.4)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Total Expected Income', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
                    const SizedBox(height: 4),
                    Text('\$${totalIncome.toStringAsFixed(2)}', style: GoogleFonts.outfit(fontSize: 28, fontWeight: FontWeight.bold, color: const Color(0xFF00E676))),
                  ],
                ),
                const CircleAvatar(
                  backgroundColor: Color(0xFF00E676),
                  child: Icon(Icons.payments, color: Colors.black),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          Expanded(
            child: ListView.builder(
              itemCount: _incomes.length,
              itemBuilder: (context, index) {
                final inc = _incomes[index];
                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: ListTile(
                    leading: const CircleAvatar(
                      backgroundColor: Color(0xFF00E676),
                      child: Icon(Icons.work, color: Colors.black),
                    ),
                    title: Text(inc['name'], style: GoogleFonts.inter(fontWeight: FontWeight.bold, color: Colors.white)),
                    subtitle: Text('Payday: ${inc['payday']} • ${inc['frequency']}', style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 12)),
                    trailing: Text(
                      '+\$${(inc['amount'] as double).toStringAsFixed(2)}',
                      style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold, color: const Color(0xFF00E676)),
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

  void _showAddIncomeModal(BuildContext context) {
    final nameController = TextEditingController();
    final amountController = TextEditingController();
    final paydayController = TextEditingController();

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
            Text('Add Income Stream', style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white)),
            const SizedBox(height: 16),
            TextField(
              controller: nameController,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: 'Job / Source Name (e.g. Job 1)',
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
                labelText: 'Monthly Amount (\$)',
                prefixText: '\$ ',
                filled: true,
                fillColor: const Color(0xFF0F172A),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: paydayController,
              keyboardType: TextInputType.number,
              style: const TextStyle(color: Colors.white),
              decoration: InputDecoration(
                labelText: 'Payday Date (e.g. 25 for 25th of month)',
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
                    _incomes.add({
                      'name': nameController.text,
                      'amount': double.tryParse(amountController.text) ?? 0.0,
                      'payday': '${paydayController.text}th of month',
                      'frequency': 'Monthly',
                    });
                  });
                  Navigator.pop(context);
                }
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF00E676),
                padding: const EdgeInsets.symmetric(vertical: 14),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              child: Text('Save Income Source', style: GoogleFonts.inter(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 16)),
            ),
          ],
        ),
      ),
    );
  }
}
