import { Controller, Get, Post, Delete, Body, Param, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { RecurringExpensesService } from './recurring-expenses.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';

@ApiTags('Recurring Expenses & Fixed Bills')
@ApiBearerAuth('bearer-auth')
@Controller('recurring-expenses')
@UseGuards(FirebaseAuthGuard)
export class RecurringExpensesController {
  constructor(private readonly recurringExpensesService: RecurringExpensesService) {}

  @Get()
  @ApiOperation({ summary: 'Get all fixed monthly subscriptions & bills with due dates' })
  @ApiResponse({ status: 200, description: 'List of recurring expenses returned.' })
  async getRecurringExpenses(@Req() req) {
    return this.recurringExpensesService.getUserRecurringExpenses(req.user.id);
  }

  @Post()
  @ApiOperation({ summary: 'Add a fixed monthly subscription (Rent, Netflix, Microsoft 365, Insurance)' })
  @ApiResponse({ status: 201, description: 'Recurring expense created.' })
  async createRecurringExpense(
    @Req() req,
    @Body()
    body: {
      name: string;
      amount: number;
      dueDate: number;
      categoryId: string;
      accountId?: string;
      autoPay?: boolean;
    },
  ) {
    return this.recurringExpensesService.createRecurringExpense(req.user.id, body);
  }

  @Delete(':id')
  @ApiOperation({ summary: 'Delete a fixed recurring subscription' })
  async deleteRecurringExpense(@Req() req, @Param('id') id: string) {
    return this.recurringExpensesService.deleteRecurringExpense(req.user.id, id);
  }
}
