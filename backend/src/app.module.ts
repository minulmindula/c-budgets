import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { PrismaModule } from './database/prisma.module';
import { CategoriesModule } from './modules/categories/categories.module';
import { AccountsModule } from './modules/accounts/accounts.module';
import { TransactionsModule } from './modules/transactions/transactions.module';
import { BudgetsModule } from './modules/budgets/budgets.module';
import { UsersModule } from './modules/users/users.module';
import { IncomeSourcesModule } from './modules/income-sources/income-sources.module';
import { RecurringExpensesModule } from './modules/recurring-expenses/recurring-expenses.module';
import { AiAdvisorModule } from './modules/ai-advisor/ai-advisor.module';
import { AppController } from './app.controller';
import { AppService } from './app.service';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true }),
    PrismaModule,
    CategoriesModule,
    AccountsModule,
    TransactionsModule,
    BudgetsModule,
    UsersModule,
    IncomeSourcesModule,
    RecurringExpensesModule,
    AiAdvisorModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
