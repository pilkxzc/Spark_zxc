import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// GET /api/transactions?userId=... або ?email=...
export async function GET(req: NextRequest) {
  const { searchParams } = new URL(req.url);
  const userId = searchParams.get("userId");
  const email = searchParams.get("email");

  let id = userId;
  if (!id && email) {
    const user: any = db.prepare("SELECT id FROM users WHERE email = ?").get(email);
    if (!user) {
      return NextResponse.json({ success: false, message: "User not found" }, { status: 404 });
    }
    id = user.id;
  }
  if (!id) {
    return NextResponse.json({ success: false, message: "No userId or email provided" }, { status: 400 });
  }

  // Всі транзакції, де користувач відправник або отримувач
  const txs = db.prepare(`SELECT * FROM transactions WHERE sender_id = ? OR recipient_id = ? ORDER BY timestamp DESC`).all(id, id);
  return NextResponse.json({ success: true, transactions: txs });
} 