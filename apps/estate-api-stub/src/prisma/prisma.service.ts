import { Injectable, OnModuleInit } from '@nestjs/common';
import { PrismaClient } from '@prisma/client';
import { PrismaPg } from '@prisma/adapter-pg';
import * as dotenv from 'dotenv';
dotenv.config();

// Standard Postgres driver: works with the local docker database
// (docker-compose.yml), Prisma Postgres, Neon, Supabase, RDS, etc.
@Injectable()
export class PrismaService extends PrismaClient implements OnModuleInit {
  constructor() {
    const adapter = new PrismaPg({
      connectionString: process.env.DATABASE_URL || '',
    });
    super({ adapter });
  }

  async onModuleInit() {
    await this.$connect();
  }
}
