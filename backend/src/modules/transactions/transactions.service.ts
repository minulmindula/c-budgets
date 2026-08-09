import { Injectable, BadRequestException } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { TransactionType } from '@prisma/client';

@Injectable()
export class TransactionsService {
  constructor(private prisma: PrismaService) {}

  async getUserTransactions(userId: string, limit = 50) {
    return this.prisma.transaction.findMany({
      where: { userId },
      include: {
        account: true,
        category: true,
      },
      orderBy: { date: 'desc' },
      take: limit,
    });
  }

  async createTransaction(
    userId: string,
    data: {
      accountId: string;
      categoryId: string;
      amount: number;
      type: TransactionType;
      date?: string;
      note?: string;
    },
  ) {
    if (data.amount <= 0) {
      throw new BadRequestException('Transaction amount must be greater than 0');
    }

    const transactionDate = data.date ? new Date(data.date) : new Date();

    // Execute atomic transaction: create entry + update account balance
    return this.prisma.$transaction(async (tx) => {
      const transaction = await tx.transaction.create({
        data: {
          userId,
          accountId: data.accountId,
          categoryId: data.categoryId,
          amount: data.amount,
          type: data.type,
          date: transactionDate,
          note: data.note,
        },
        include: {
          account: true,
          category: true,
        },
      });

      const balanceChange = data.type === TransactionType.INCOME ? data.amount : -data.amount;

      await tx.account.update({
        where: { id: data.accountId },
        data: {
          balance: {
            increment: balanceChange,
          },
        },
      });

      return transaction;
    });
  }

  // SQL Analytics Aggregations: Monthly Summary (Income vs Expense)
  async getMonthlySummary(userId: string, year: number, month: number) {
    const startDate = new Date(year, month - 1, 1);
    const endDate = new Date(year, month, 0, 23, 59, 59);

    const aggregates = await this.prisma.transaction.groupBy({
      by: ['type'],
      where: {
        userId,
        date: {
          gte: startDate,
          lte: endDate,
        },
      },
      _sum: {
        amount: true,
      },
    });

    let totalIncome = 0;
    let totalExpense = 0;

    for (const item of aggregates) {
      if (item.type === TransactionType.INCOME) {
        totalIncome = item._sum.amount ?? 0;
      } else if (item.type === TransactionType.EXPENSE) {
        totalExpense = item._sum.amount ?? 0;
      }
    }

    return {
      year,
      month,
      totalIncome,
      totalExpense,
      netSavings: totalIncome - totalExpense,
    };
  }

  // SQL Analytics Aggregations: Spending by Category for Pie Chart
  async getCategoryBreakdown(userId: string, year: number, month: number) {
    const startDate = new Date(year, month - 1, 1);
    const endDate = new Date(year, month, 0, 23, 59, 59);

    const aggregates = await this.prisma.transaction.groupBy({
      by: ['categoryId'],
      where: {
        userId,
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

    const categoryIds = aggregates.map((a) => a.categoryId);
    const categories = await this.prisma.category.findMany({
      where: { id: { in: categoryIds } },
    });

    const categoryMap = new Map<string, (typeof categories)[0]>(
      categories.map((c) => [c.id, c]),
    );

    const breakdown = aggregates.map((item) => {
      const cat = categoryMap.get(item.categoryId);
      return {
        categoryId: item.categoryId,
        categoryName: cat?.name ?? 'Unknown',
        icon: cat?.icon ?? 'category',
        color: cat?.color ?? '#9E9E9E',
        totalAmount: item._sum.amount ?? 0,
      };
    });

    return breakdown.sort((a, b) => b.totalAmount - a.totalAmount);
  }
}
