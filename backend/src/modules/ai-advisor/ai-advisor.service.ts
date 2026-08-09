import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';

export interface TimelineEvent {
  day: number;
  type: 'INCOME' | 'BILL';
  name: string;
  amount: number;
  isAutoPay?: boolean;
}

@Injectable()
export class AiAdvisorService {
  constructor(private prisma: PrismaService) {}

  async generateMonthlyPlanAndForecast(userId: string, year: number, month: number) {
    // 1. Fetch user data from PostgreSQL cbudgets_db
    const incomeSources = await this.prisma.incomeSource.findMany({
      where: { userId },
    });

    const recurringExpenses = await this.prisma.recurringExpense.findMany({
      where: { userId },
      include: { category: true },
    });

    const budgets = await this.prisma.budget.findMany({
      where: { userId },
      include: { category: true },
    });

    const startDate = new Date(year, month - 1, 1);
    const endDate = new Date(year, month, 0, 23, 59, 59);

    const unplannedTransactions = await this.prisma.transaction.findMany({
      where: {
        userId,
        isUnplanned: true,
        date: { gte: startDate, lte: endDate },
      },
    });

    // 2. Calculate Totals
    const totalExpectedIncome = incomeSources.reduce((sum, item) => sum + item.amount, 0);
    const totalFixedBills = recurringExpenses.reduce((sum, item) => sum + item.amount, 0);
    const totalVariableBudgets = budgets.reduce((sum, item) => sum + item.amountLimit, 0);
    const totalUnplannedSpent = unplannedTransactions.reduce((sum, item) => sum + item.amount, 0);

    const projectedNetSavings = totalExpectedIncome - totalFixedBills - totalVariableBudgets - totalUnplannedSpent;

    // 3. Build Chronological Cashflow Timeline Events (Day 1 - 31)
    const events: TimelineEvent[] = [];

    for (const inc of incomeSources) {
      events.push({
        day: inc.paydayDay ?? 1,
        type: 'INCOME',
        name: inc.name,
        amount: inc.amount,
      });
    }

    for (const exp of recurringExpenses) {
      events.push({
        day: exp.dueDate,
        type: 'BILL',
        name: exp.name,
        amount: exp.amount,
        isAutoPay: exp.autoPay,
      });
    }

    events.sort((a, b) => a.day - b.day);

    // 4. Analyze Cashflow Risks (Payday vs Due Date timing analysis)
    const riskAlerts: string[] = [];
    let runningBuffer = 0;

    for (const event of events) {
      if (event.type === 'INCOME') {
        runningBuffer += event.amount;
      } else {
        if (event.amount > runningBuffer) {
          const deficit = event.amount - runningBuffer;
          riskAlerts.push(
            `⚠️ Cashflow Risk on Day ${event.day}: "${event.name}" of $${event.amount.toFixed(
              2,
            )} is due before sufficient income arrives. Required buffer: $${deficit.toFixed(2)}.`,
          );
        } else {
          runningBuffer -= event.amount;
        }
      }
    }

    // 5. Generate Smart AI Recommendations
    const aiRecommendations: string[] = [
      `📊 Projected Month-End Net Savings: $${projectedNetSavings.toFixed(2)}.`,
    ];

    if (totalUnplannedSpent > 0) {
      aiRecommendations.push(
        `💡 You have $${totalUnplannedSpent.toFixed(
          2,
        )} in unplanned/spontaneous payments this month. Setting aside an emergency buffer will protect your savings target.`,
      );
    }

    if (totalFixedBills > totalExpectedIncome * 0.5) {
      aiRecommendations.push(
        `🚨 Fixed subscriptions and bills account for ${(
          (totalFixedBills / (totalExpectedIncome || 1)) *
          100
        ).toFixed(1)}% of your income. Consider reviewing recurring subscriptions like Netflix or Microsoft 365.`,
      );
    } else {
      aiRecommendations.push(
        `✨ Your fixed bills are well-balanced at ${(
          (totalFixedBills / (totalExpectedIncome || 1)) *
          100
        ).toFixed(1)}% of total income.`,
      );
    }

    return {
      year,
      month,
      summary: {
        totalExpectedIncome,
        totalFixedBills,
        totalVariableBudgets,
        totalUnplannedSpent,
        projectedNetSavings,
      },
      cashflowTimeline: events,
      cashflowRiskAlerts: riskAlerts,
      aiRecommendations,
    };
  }
}
