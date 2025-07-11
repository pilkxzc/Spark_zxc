import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// GET /api/profile/all
export async function GET(req: NextRequest) {
  // Перевірка авторизації через cookie
  const userId = req.cookies.get("userId")?.value;
  if (!userId) {
    return NextResponse.json({ success: false, message: "Not authenticated" }, { status: 401 });
  }
  const user = db.prepare("SELECT * FROM users WHERE id = ?").get(userId);
  if (!user || user.role !== 'admin') {
    return NextResponse.json({ success: false, message: "Access denied" }, { status: 403 });
  }
  const users = db.prepare("SELECT * FROM users").all();
  const result = users.map((user: any) => {
    const { password, ...profile } = user;
    const balance = {
      usdt: user.balance_usdt,
      spark: user.balance_spark,
      btc: user.balance_btc,
      eth: user.balance_eth,
    };
    return { ...profile, balance };
  });
  return NextResponse.json({ success: true, users: result });
} 