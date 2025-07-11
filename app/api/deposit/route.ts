import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// POST /api/deposit { userId, coin, amount }
export async function POST(req: NextRequest) {
  const { userId, coin, amount } = await req.json();
  if (!userId || !coin || !amount || isNaN(amount) || amount <= 0) {
    return NextResponse.json({ success: false, message: "Invalid data" }, { status: 400 });
  }

  const user: any = db.prepare("SELECT * FROM users WHERE id = ?").get(userId);
  if (!user) {
    return NextResponse.json({ success: false, message: "User not found" }, { status: 404 });
  }

  const coinKey = coin.toLowerCase();
  db.prepare(`UPDATE users SET balance_${coinKey} = balance_${coinKey} + ? WHERE id = ?`).run(amount, userId);

  db.prepare(`INSERT INTO transactions (type, coin, amount, sender_id, recipient_id, timestamp)
    VALUES (?, ?, ?, ?, ?, ?)`)
    .run('deposit', coinKey, amount, null, userId, new Date().toISOString());

  return NextResponse.json({ success: true });
} 