import { NextRequest, NextResponse } from "next/server";

export async function GET(req: NextRequest) {
  // In a real app, you would get the user from a database or session
  // For demo, return a mock user
  return NextResponse.json({
    user: {
      id: "1",
      email: "demo@example.com",
      firstName: "Demo",
      lastName: "User",
      nickname: "demouser",
      bio: "This is a demo user.",
      avatar: "",
      joinDate: new Date().toISOString(),
      isVerified: true,
      balance: { btc: 0, eth: 0, usdt: 1000 },
    },
  });
} 