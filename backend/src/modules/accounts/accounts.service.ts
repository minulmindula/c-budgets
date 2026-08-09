import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { AccountType } from '@prisma/client';

@Injectable()
export class AccountsService {
  constructor(private prisma: PrismaService) {}

  async getUserAccounts(userId: string) {
    return this.prisma.account.findMany({
      where: { userId },
      orderBy: { createdAt: 'asc' },
    });
  }

  async createAccount(
    userId: string,
    data: { name: string; type?: AccountType; balance?: number; currency?: string; color?: string },
  ) {
    return this.prisma.account.create({
      data: {
        userId,
        name: data.name,
        type: data.type ?? AccountType.BANK,
        balance: data.balance ?? 0.0,
        currency: data.currency ?? 'USD',
        color: data.color ?? '#4CAF50',
      },
    });
  }
}
