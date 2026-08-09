import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AiInsightsTab extends StatelessWidget {
  const AiInsightsTab({super.key});

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.auto_awesome, color: Color(0xFFA855F7), size: 28),
              const SizedBox(width: 10),
              Text(
                'Gemini AI Advisor',
                style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
              ),
            ],
          ),
          Text(
            'Month-Ahead Cash Flow & Savings Prediction',
            style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 14),
          ),
          const SizedBox(height: 20),

          // Projected Net Savings Forecast Banner
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFF6366F1), Color(0xFFA855F7)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(24),
              boxShadow: [
                BoxShadow(
                  color: const Color(0xFFA855F7).withOpacity(0.3),
                  blurRadius: 16,
                  offset: const Offset(0, 8),
                ),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text('Projected Month-End Savings', style: GoogleFonts.inter(fontSize: 14, color: Colors.white70)),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(color: Colors.white.withOpacity(0.2), borderRadius: BorderRadius.circular(12)),
                      child: Text('August 2026', style: GoogleFonts.inter(fontSize: 12, color: Colors.white, fontWeight: FontWeight.bold)),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  '+\$1,865.00',
                  style: GoogleFonts.outfit(fontSize: 40, fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 12),
                Text(
                  'Based on 3 income streams (\$4,550.00) minus fixed bills (\$1,370.98), variable budgets (\$1,035.00), and unplanned payments (\$280.00).',
                  style: GoogleFonts.inter(fontSize: 13, color: Colors.white.withOpacity(0.9), height: 1.4),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),

          // Cashflow Risk Alerts
          Text(
            'Cash Flow Bottleneck Alerts',
            style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 12),
          _buildAlertCard(
            '⚠️ Payday vs Due Date Warning',
            'Your Rent of \$1,200.00 is due on the 1st, but Job 1 (\$3,200.00) pays on the 25th. Keep a minimum buffer of \$1,200.00 in Checking on the 1st to avoid overdraft.',
            const Color(0xFFFF9800),
          ),

          const SizedBox(height: 24),

          // Chronological Cash Flow Timeline
          Text(
            'Monthly Cash Flow Timeline',
            style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 12),
          _buildTimelineItem('Day 1', 'Apartment Rent Due', '-\$1,200.00', false, Colors.redAccent),
          _buildTimelineItem('Day 15', 'Netflix Subscription Due', '-\$15.99', false, Colors.redAccent),
          _buildTimelineItem('Day 18', 'Microsoft 365 Family Due', '-\$9.99', false, Colors.redAccent),
          _buildTimelineItem('Day 22', 'Car Insurance Due', '-\$145.00', false, Colors.redAccent),
          _buildTimelineItem('Day 25', 'Job 1 Payday', '+\$3,200.00', true, const Color(0xFF00E676)),
          _buildTimelineItem('Day 28', 'Side Consulting Payday', '+\$500.00', true, const Color(0xFF00E676)),
          _buildTimelineItem('Day 30', 'Job 2 Freelance Payday', '+\$850.00', true, const Color(0xFF00E676)),

          const SizedBox(height: 24),

          // AI Smart Optimization Recommendations
          Text(
            'AI Smart Recommendations',
            style: GoogleFonts.outfit(fontSize: 20, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 12),
          _buildRecommendationTile(
            'Optimize Subscription Renewal Dates',
            'Moving Netflix & Microsoft 365 due dates to after Job 1 payday (25th) will smooth your mid-month cashflow.',
            Icons.swap_horiz,
            const Color(0xFF38BDF8),
          ),
          _buildRecommendationTile(
            'Emergency Buffer Coverage',
            'You incurred \$280.00 in unplanned car repairs. Setting aside \$50/week from freelance income will build a \$600 emergency fund.',
            Icons.shield_outlined,
            const Color(0xFFA855F7),
          ),
        ],
      ),
    );
  }

  Widget _buildAlertCard(String title, String message, Color color) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color.withOpacity(0.15),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: color, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: GoogleFonts.inter(fontSize: 16, fontWeight: FontWeight.bold, color: color)),
          const SizedBox(height: 6),
          Text(message, style: GoogleFonts.inter(fontSize: 13, color: Colors.white70, height: 1.4)),
        ],
      ),
    );
  }

  Widget _buildTimelineItem(String day, String name, String amount, bool isIncome, Color color) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
            decoration: BoxDecoration(color: const Color(0xFF1E293B), borderRadius: BorderRadius.circular(8)),
            child: Text(day, style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: Colors.white, fontSize: 12)),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Text(name, style: GoogleFonts.inter(color: Colors.white, fontWeight: FontWeight.w500)),
          ),
          Text(
            amount,
            style: GoogleFonts.outfit(
              fontWeight: FontWeight.bold,
              color: isIncome ? const Color(0xFF00E676) : const Color(0xFFFF5252),
              fontSize: 15,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRecommendationTile(String title, String desc, IconData icon, Color color) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: CircleAvatar(backgroundColor: color.withOpacity(0.2), child: Icon(icon, color: color)),
        title: Text(title, style: GoogleFonts.inter(fontWeight: FontWeight.bold, color: Colors.white, fontSize: 15)),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4.0),
          child: Text(desc, style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 13, height: 1.3)),
        ),
      ),
    );
  }
}
