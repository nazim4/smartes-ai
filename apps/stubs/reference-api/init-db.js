const { PrismaClient } = require('@prisma/client');
const { PrismaPostgresAdapter } = require('@prisma/adapter-ppg');
require('dotenv').config();

// This uses HTTP/WebSockets, bypassing the pg driver entirely
const adapter = new PrismaPostgresAdapter({
  connectionString: process.env.DATABASE_URL,
});
const prisma = new PrismaClient({ adapter });

const sql = `
CREATE TABLE IF NOT EXISTS "Estate" (
    "id" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "nightFrom" TEXT NOT NULL DEFAULT '22:00',
    "nightTo" TEXT NOT NULL DEFAULT '05:30',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,
    CONSTRAINT "Estate_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "Camera" (
    "id" TEXT NOT NULL,
    "estateId" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "streamUrl" TEXT NOT NULL,
    "zones" JSONB NOT NULL DEFAULT '[]',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,
    CONSTRAINT "Camera_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "SecurityAlert" (
    "id" TEXT NOT NULL,
    "estateId" TEXT NOT NULL,
    "cameraId" TEXT NOT NULL,
    "behaviour" TEXT NOT NULL,
    "severity" TEXT NOT NULL,
    "detectedAt" TIMESTAMP(3) NOT NULL,
    "description" TEXT,
    "aiCheckVerdict" TEXT,
    "aiCheckConfidence" DOUBLE PRECISION,
    "snapshots" TEXT[] NOT NULL,
    "clip" TEXT,
    "status" TEXT NOT NULL DEFAULT 'PENDING',
    "falseAlarmReason" TEXT,
    "acknowledgedAt" TIMESTAMP(3),
    "resolvedAt" TIMESTAMP(3),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,
    CONSTRAINT "SecurityAlert_pkey" PRIMARY KEY ("id")
);

ALTER TABLE "Camera" ADD CONSTRAINT "Camera_estateId_fkey" FOREIGN KEY ("estateId") REFERENCES "Estate"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "SecurityAlert" ADD CONSTRAINT "SecurityAlert_estateId_fkey" FOREIGN KEY ("estateId") REFERENCES "Estate"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "SecurityAlert" ADD CONSTRAINT "SecurityAlert_cameraId_fkey" FOREIGN KEY ("cameraId") REFERENCES "Camera"("id") ON DELETE CASCADE ON UPDATE CASCADE;
`;

async function main() {
  try {
    console.log('Connecting via Prisma Postgres Serverless Adapter...');
    await prisma.$executeRawUnsafe(sql);
    console.log('✅ Tables created successfully!');
  } catch (err) {
    console.error('❌ Error:', err.message);
  } finally {
    await prisma.$disconnect();
  }
}

main();