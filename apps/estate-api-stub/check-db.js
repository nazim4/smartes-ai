const { PrismaClient } = require('@prisma/client');
const { PrismaPg } = require('@prisma/adapter-pg');
require('dotenv').config();

const adapter = new PrismaPg({ connectionString: process.env.DATABASE_URL });
const prisma = new PrismaClient({ adapter });

async function main() {
  const alerts = await prisma.securityAlert.findMany();
  console.log(`Found ${alerts.length} alert(s) in the database:\n`);
  for (const a of alerts) {
    console.log(`ID: ${a.id}`);
    console.log(`Behaviour: ${a.behaviour} (${a.severity})`);
    console.log(`Camera: ${a.cameraId}`);
    console.log(`Description: ${a.description}`);
    console.log(`Snapshots: ${a.snapshots.length} images`);
    console.log(`Clip: ${a.clip}`);
    console.log(`Status: ${a.status}\n`);
  }
}

main()
  .catch(console.error)
  .finally(() => prisma.$disconnect());