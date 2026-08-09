import { Controller, Get, Post, Body, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { AccountsService } from './accounts.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';
import { AccountType } from '@prisma/client';

@ApiTags('Accounts')
@ApiBearerAuth('bearer-auth')
@Controller('accounts')
@UseGuards(FirebaseAuthGuard)
export class AccountsController {
  constructor(private readonly accountsService: AccountsService) {}

  @Get()
  @ApiOperation({ summary: 'Get all financial accounts for logged-in user' })
  @ApiResponse({ status: 200, description: 'List of accounts returned successfully.' })
  async getAccounts(@Req() req) {
    return this.accountsService.getUserAccounts(req.user.id);
  }

  @Post()
  @ApiOperation({ summary: 'Create a new financial account (Bank, Cash, Credit Card, Savings)' })
  @ApiResponse({ status: 201, description: 'Account created successfully.' })
  async createAccount(
    @Req() req,
    @Body() body: { name: string; type?: AccountType; balance?: number; currency?: string; color?: string },
  ) {
    return this.accountsService.createAccount(req.user.id, body);
  }
}
