import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { TransactionType } from '@prisma/client';

@Injectable()
export class CategoriesService {
  constructor(private prisma: PrismaService) {}

  async getCategories(userId: string) {
    // Return global categories (userId == null) + user custom categories
    return this.prisma.category.findMany({
      where: {
        OR: [{ userId: null }, { userId }],
      },
      orderBy: { name: 'asc' },
    });
  }

  async createCategory(userId: string, data: { name: string; icon?: string; color?: string; type?: TransactionType }) {
    return this.prisma.category.create({
      data: {
        userId,
        name: data.name,
        icon: data.icon ?? 'category',
        color: data.color ?? '#4CAF50',
        type: data.type ?? TransactionType.EXPENSE,
      },
    });
  }

  async seedDefaultCategories() {
    const defaults = [
      { name: 'Food & Dining', icon: 'restaurant', color: '#FF5722', type: TransactionType.EXPENSE },
      { name: 'Shopping', icon: 'shopping_bag', color: '#E91E63', type: TransactionType.EXPENSE },
      { name: 'Housing & Rent', icon: 'home', color: '#9C27B0', type: TransactionType.EXPENSE },
      { name: 'Transportation', icon: 'directions_bus', color: '#2196F3', type: TransactionType.EXPENSE },
      { name: 'Entertainment', icon: 'movie', color: '#3F51B5', type: TransactionType.EXPENSE },
      { name: 'Bills & Utilities', icon: 'receipt', color: '#00BCD4', type: TransactionType.EXPENSE },
      { name: 'Salary', icon: 'attach_money', color: '#4CAF50', type: TransactionType.INCOME },
      { name: 'Investments', icon: 'trending_up', color: '#8BC34A', type: TransactionType.INCOME },
      { name: 'Freelance', icon: 'work', color: '#FFC107', type: TransactionType.INCOME },
    ];

    for (const cat of defaults) {
      const exists = await this.prisma.category.findFirst({
        where: { name: cat.name, userId: null },
      });
      if (!exists) {
        await this.prisma.category.create({ data: cat });
      }
    }
  }
}
