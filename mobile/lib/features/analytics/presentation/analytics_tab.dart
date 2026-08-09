import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:google_fonts/google_fonts.dart';

class AnalyticsTab extends StatefulWidget {
  const AnalyticsTab({super.key});

  @override
  State<AnalyticsTab> createState() => _AnalyticsTabState();
}

class _AnalyticsTabState extends State<AnalyticsTab> {
  int touchedIndex = -1;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Spending Breakdown',
            style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          Text(
            'August 2026 Analytics',
            style: GoogleFonts.inter(color: const Color(0xFF94A3B8), fontSize: 14),
          ),
          const SizedBox(height: 24),
          // Pie Chart Visualization
          SizedBox(
            height: 220,
            child: PieChart(
              PieChartData(
                pieTouchData: PieTouchData(
                  touchCallback: (FlTouchEvent event, pieTouchResponse) {
                    setState(() {
                      if (!event.isInterestedForInteractions ||
                          pieTouchResponse == null ||
                          pieTouchResponse.touchedSection == null) {
                        touchedIndex = -1;
                        return;
                      }
                      touchedIndex = pieTouchResponse.touchedSection!.touchedSectionIndex;
                    });
                  },
                ),
                borderData: FlBorderData(show: false),
                sectionsSpace: 4,
                centerSpaceRadius: 40,
                sections: showingSections(),
              ),
            ),
          ),
          const SizedBox(height: 28),
          Text(
            'Category Details',
            style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 12),
          _buildLegendTile('Food & Dining', '\$450.00 (33%)', const Color(0xFFFF5722)),
          _buildLegendTile('Shopping', '\$280.00 (21%)', const Color(0xFFE91E63)),
          _buildLegendTile('Housing & Rent', '\$350.00 (26%)', const Color(0xFF9C27B0)),
          _buildLegendTile('Entertainment', '\$120.00 (9%)', const Color(0xFF3F51B5)),
          _buildLegendTile('Transportation', '\$90.00 (7%)', const Color(0xFF2196F3)),
          _buildLegendTile('Bills & Utilities', '\$85.00 (6%)', const Color(0xFF00BCD4)),
        ],
      ),
    );
  }

  List<PieChartSectionData> showingSections() {
    return List.generate(4, (i) {
      final isTouched = i == touchedIndex;
      final fontSize = isTouched ? 20.0 : 14.0;
      final radius = isTouched ? 65.0 : 55.0;
      switch (i) {
        case 0:
          return PieChartSectionData(
            color: const Color(0xFFFF5722),
            value: 33,
            title: '33%',
            radius: radius,
            titleStyle: GoogleFonts.inter(fontSize: fontSize, fontWeight: FontWeight.bold, color: Colors.white),
          );
        case 1:
          return PieChartSectionData(
            color: const Color(0xFFE91E63),
            value: 21,
            title: '21%',
            radius: radius,
            titleStyle: GoogleFonts.inter(fontSize: fontSize, fontWeight: FontWeight.bold, color: Colors.white),
          );
        case 2:
          return PieChartSectionData(
            color: const Color(0xFF9C27B0),
            value: 26,
            title: '26%',
            radius: radius,
            titleStyle: GoogleFonts.inter(fontSize: fontSize, fontWeight: FontWeight.bold, color: Colors.white),
          );
        case 3:
          return PieChartSectionData(
            color: const Color(0xFF3F51B5),
            value: 20,
            title: '20%',
            radius: radius,
            titleStyle: GoogleFonts.inter(fontSize: fontSize, fontWeight: FontWeight.bold, color: Colors.white),
          );
        default:
          throw Error();
      }
    });
  }

  Widget _buildLegendTile(String name, String amount, Color color) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6.0),
      child: Row(
        children: [
          Container(
            width: 16,
            height: 16,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 12),
          Text(name, style: GoogleFonts.inter(fontSize: 14, color: Colors.white, fontWeight: FontWeight.w500)),
          const Spacer(),
          Text(amount, style: GoogleFonts.inter(fontSize: 14, color: const Color(0xFF94A3B8), fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}
