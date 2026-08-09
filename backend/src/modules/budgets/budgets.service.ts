import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { BudgetPeriod, TransactionType } from '@prisma/client';

@Injectable()
export class BudgetsService {
  constructor(private prisma: PrismaService) {}

  async getUserBudgets(userId: string, year: number, month: number) {
    const startDate = new Date(year, month - 1, 1);
    const endDate = new Date(year, month, 0, 23, 59, 59);

    const budgets = await this.prisma.budget.findMany({
      where: { userId },
      include: { category: true },
    });

    const result = [];
    for (const budget of budgets) {
      const spendingAgg = await this.prisma.transaction.aggregate({
        where: {
          userId,
          categoryId: budget.categoryId,
          type: TransactionType.EXPENSE,
          date: {
            gte: startDate,
            lte: endDate,
          },
        },
        _sum: {
          amount: true,
        },
      });

      const spent = spendingAgg._sum.amount ?? 0;
      const remaining = budget.amountLimit - spent;
      const percentageSpent = (spent / budget.amountLimit) * 100;

      result.push({
        id: budget.id,
        category: budget.category,
        amountLimit: budget.amountLimit,
        spent,
        remaining,
        percentageSpent: Math.min(percentageSpent, 100),
        period: budget.period,
      });
    }

    return result;
  }

  async createOrUpdateBudget(
    userId: string,
    data: { categoryId: string; amountLimit: number; period?: BudgetPeriod },
  ) {
    const existing = await this.prisma.budget.findFirst({
      where: { userId, categoryId: data.categoryId },
    });

    if (existing) {
      return this.prisma.budget.update({
        where: { id: existing.id },
        data: {
          amountLimit: data.amountLimit,
          period: data.period ?? BudgetPeriod.MONTHLY,
        },
      });
    }

    return this.prisma.budget.create({
      data: {
        userId,
        categoryId: data.categoryId,
        amountLimit: data.amountLimit,
        period: data.period ?? BudgetPeriod.MONTHLY,
      },
    });
  }
}
