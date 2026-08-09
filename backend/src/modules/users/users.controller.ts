import { Controller, Get, Patch, Body, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { UsersService } from './users.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';

@ApiTags('Users')
@ApiBearerAuth('bearer-auth')
@Controller('users')
@UseGuards(FirebaseAuthGuard)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get('me')
  @ApiOperation({ summary: 'Get current user profile and accounts' })
  @ApiResponse({ status: 200, description: 'Profile details returned successfully.' })
  async getProfile(@Req() req) {
    return this.usersService.getProfile(req.user.id);
  }

  @Patch('currency')
  @ApiOperation({ summary: 'Update user primary currency preference' })
  @ApiResponse({ status: 200, description: 'Currency updated successfully.' })
  async updateCurrency(@Req() req, @Body('currency') currency: string) {
    return this.usersService.updateCurrency(req.user.id, currency);
  }
}
