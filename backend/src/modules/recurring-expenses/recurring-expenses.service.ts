import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';

@Injectable()
export class RecurringExpensesService {
  constructor(private prisma: PrismaService) {}

  async getUserRecurringExpenses(userId: string) {
    return this.prisma.recurringExpense.findMany({
      where: { userId },
      include: { category: true, account: true },
      orderBy: { dueDate: 'asc' },
    });
  }

  async createRecurringExpense(
    userId: string,
    data: {
      name: string;
      amount: number;
      dueDate: number;
      categoryId: string;
      accountId?: string;
      autoPay?: boolean;
    },
  ) {
    return this.prisma.recurringExpense.create({
      data: {
        userId,
        name: data.name,
        amount: data.amount,
        dueDate: data.dueDate,
        categoryId: data.categoryId,
        accountId: data.accountId,
        autoPay: data.autoPay ?? true,
      },
    });
  }

  async deleteRecurringExpense(userId: string, id: string) {
    return this.prisma.recurringExpense.deleteMany({
      where: { id, userId },
    });
  }
}
