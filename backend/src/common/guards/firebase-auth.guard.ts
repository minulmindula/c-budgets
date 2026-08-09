import { Injectable, CanActivate, ExecutionContext, UnauthorizedException } from '@nestjs/common';
import * as admin from 'firebase-admin';
import { PrismaService } from '../../database/prisma.service';

@Injectable()
export class FirebaseAuthGuard implements CanActivate {
  constructor(private prisma: PrismaService) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest();
    const authHeader = request.headers.authorization;

    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      throw new UnauthorizedException('Authorization header missing or invalid format (Bearer token expected)');
    }

    const token = authHeader.split('Bearer ')[1];

    let uid: string;
    let email: string;
    let name: string;

    // Dev Fallback for local testing if Firebase Admin is not initialized with key file
    if (process.env.NODE_ENV === 'development' && token.startsWith('dev_token_')) {
      uid = token;
      email = `${token}@dev.cbudgets.local`;
      name = `Dev User (${token})`;
    } else {
      try {
        if (!admin.apps.length) {
          admin.initializeApp();
        }
        const decodedToken = await admin.auth().verifyIdToken(token);
        uid = decodedToken.uid;
        email = decodedToken.email ?? `${uid}@user.cbudgets.local`;
        name = decodedToken.name ?? 'CBudgets User';
      } catch (error) {
        throw new UnauthorizedException('Invalid or expired Firebase Authentication token');
      }
    }

    // Auto-sync or retrieve User record from PostgreSQL cbudgets_db
    let user = await this.prisma.user.findUnique({
      where: { firebaseUid: uid },
    });

    if (!user) {
      user = await this.prisma.user.create({
        data: {
          firebaseUid: uid,
          email,
          name,
        },
      });

      // Seed default account for new user
      await this.prisma.account.create({
        data: {
          userId: user.id,
          name: 'Main Checking Account',
          type: 'BANK',
          balance: 1000.0,
        },
      });
    }

    request.user = user;
    return true;
  }
}
