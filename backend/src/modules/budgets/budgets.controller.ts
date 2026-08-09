import { Controller, Get, Post, Body, Query, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { BudgetsService } from './budgets.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';
import { BudgetPeriod } from '@prisma/client';

@ApiTags('Budgets')
@ApiBearerAuth('bearer-auth')
@Controller('budgets')
@UseGuards(FirebaseAuthGuard)
export class BudgetsController {
  constructor(private readonly budgetsService: BudgetsService) {}

  @Get()
  @ApiOperation({ summary: 'Get monthly budget target limits and actual spent vs remaining calculation' })
  @ApiQuery({ name: 'year', required: false, example: '2026' })
  @ApiQuery({ name: 'month', required: false, example: '8' })
  @ApiResponse({ status: 200, description: 'List of budgets with spending progress returned.' })
  async getBudgets(
    @Req() req,
    @Query('year') year?: string,
    @Query('month') month?: string,
  ) {
    const now = new Date();
    const y = year ? parseInt(year, 10) : now.getFullYear();
    const m = month ? parseInt(month, 10) : now.getMonth() + 1;
    return this.budgetsService.getUserBudgets(req.user.id, y, m);
  }

  @Post()
  @ApiOperation({ summary: 'Set or update a category budget limit' })
  @ApiResponse({ status: 201, description: 'Budget target created or updated.' })
  async setBudget(
    @Req() req,
    @Body() body: { categoryId: string; amountLimit: number; period?: BudgetPeriod },
  ) {
    return this.budgetsService.createOrUpdateBudget(req.user.id, body);
  }
}
