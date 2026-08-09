import { Controller, Get, Post, Body, Query, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { TransactionsService } from './transactions.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';
import { TransactionType } from '@prisma/client';

@ApiTags('Transactions')
@ApiBearerAuth('bearer-auth')
@Controller('transactions')
@UseGuards(FirebaseAuthGuard)
export class TransactionsController {
  constructor(private readonly transactionsService: TransactionsService) {}

  @Get()
  @ApiOperation({ summary: 'Get transaction history for user' })
  @ApiQuery({ name: 'limit', required: false, example: '50' })
  @ApiResponse({ status: 200, description: 'List of transactions returned.' })
  async getTransactions(@Req() req, @Query('limit') limit?: string) {
    return this.transactionsService.getUserTransactions(req.user.id, limit ? parseInt(limit, 10) : 50);
  }

  @Post()
  @ApiOperation({ summary: 'Create income or expense transaction and atomically update account balance' })
  @ApiResponse({ status: 201, description: 'Transaction created and balance updated.' })
  async createTransaction(
    @Req() req,
    @Body()
    body: {
      accountId: string;
      categoryId: string;
      amount: number;
      type: TransactionType;
      date?: string;
      note?: string;
    },
  ) {
    return this.transactionsService.createTransaction(req.user.id, body);
  }

  @Get('summary')
  @ApiOperation({ summary: 'Get SQL analytics monthly summary (Total Income, Total Expense, Net Savings)' })
  @ApiQuery({ name: 'year', required: false, example: '2026' })
  @ApiQuery({ name: 'month', required: false, example: '8' })
  @ApiResponse({ status: 200, description: 'Monthly financial summary returned.' })
  async getMonthlySummary(
    @Req() req,
    @Query('year') year?: string,
    @Query('month') month?: string,
  ) {
    const now = new Date();
    const y = year ? parseInt(year, 10) : now.getFullYear();
    const m = month ? parseInt(month, 10) : now.getMonth() + 1;
    return this.transactionsService.getMonthlySummary(req.user.id, y, m);
  }

  @Get('category-breakdown')
  @ApiOperation({ summary: 'Get SQL category spending breakdown aggregated for Pie Chart' })
  @ApiQuery({ name: 'year', required: false, example: '2026' })
  @ApiQuery({ name: 'month', required: false, example: '8' })
  @ApiResponse({ status: 200, description: 'Category breakdown array returned.' })
  async getCategoryBreakdown(
    @Req() req,
    @Query('year') year?: string,
    @Query('month') month?: string,
  ) {
    const now = new Date();
    const y = year ? parseInt(year, 10) : now.getFullYear();
    const m = month ? parseInt(month, 10) : now.getMonth() + 1;
    return this.transactionsService.getCategoryBreakdown(req.user.id, y, m);
  }
}
