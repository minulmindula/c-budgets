import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { IncomeFrequency } from '@prisma/client';

@Injectable()
export class IncomeSourcesService {
  constructor(private prisma: PrismaService) {}

  async getUserIncomeSources(userId: string) {
    return this.prisma.incomeSource.findMany({
      where: { userId },
      include: { account: true },
      orderBy: { paydayDay: 'asc' },
    });
  }

  async createIncomeSource(
    userId: string,
    data: {
      name: string;
      amount: number;
      frequency?: IncomeFrequency;
      paydayDay?: number;
      accountId?: string;
    },
  ) {
    return this.prisma.incomeSource.create({
      data: {
        userId,
        name: data.name,
        amount: data.amount,
        frequency: data.frequency ?? IncomeFrequency.MONTHLY_SPECIFIC_DAY,
        paydayDay: data.paydayDay ?? 1,
        accountId: data.accountId,
      },
    });
  }

  async deleteIncomeSource(userId: string, id: string) {
    return this.prisma.incomeSource.deleteMany({
      where: { id, userId },
    });
  }
}
