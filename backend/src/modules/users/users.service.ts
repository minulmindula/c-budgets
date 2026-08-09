import { Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';

@Injectable()
export class UsersService {
  constructor(private prisma: PrismaService) {}

  async getProfile(userId: string) {
    return this.prisma.user.findUnique({
      where: { id: userId },
      include: {
        accounts: true,
      },
    });
  }

  async updateCurrency(userId: string, currency: string) {
    return this.prisma.user.update({
      where: { id: userId },
      data: { currency },
    });
  }
}
