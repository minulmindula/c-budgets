import { Controller, Get, Post, Delete, Body, Param, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { IncomeSourcesService } from './income-sources.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';
import { IncomeFrequency } from '@prisma/client';

@ApiTags('Income Sources')
@ApiBearerAuth('bearer-auth')
@Controller('income-sources')
@UseGuards(FirebaseAuthGuard)
export class IncomeSourcesController {
  constructor(private readonly incomeSourcesService: IncomeSourcesService) {}

  @Get()
  @ApiOperation({ summary: 'Get all multiple income streams & paydays for user' })
  @ApiResponse({ status: 200, description: 'List of income sources returned.' })
  async getIncomeSources(@Req() req) {
    return this.incomeSourcesService.getUserIncomeSources(req.user.id);
  }

  @Post()
  @ApiOperation({ summary: 'Add a new income stream (e.g. Job 1, Freelance, Side Hustle)' })
  @ApiResponse({ status: 201, description: 'Income source created.' })
  async createIncomeSource(
    @Req() req,
    @Body()
    body: {
      name: string;
      amount: number;
      frequency?: IncomeFrequency;
      paydayDay?: number;
      accountId?: string;
    },
  ) {
    return this.incomeSourcesService.createIncomeSource(req.user.id, body);
  }

  @Delete(':id')
  @ApiOperation({ summary: 'Delete an income source' })
  async deleteIncomeSource(@Req() req, @Param('id') id: string) {
    return this.incomeSourcesService.deleteIncomeSource(req.user.id, id);
  }
}
