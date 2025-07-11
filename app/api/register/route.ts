import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";
import { randomUUID } from "crypto";

// POST /api/register { email, password, nickname }
export async function POST(req: NextRequest) {
  try {
    const { email, password, nickname } = await req.json();
    if (!email || !password) {
      return NextResponse.json({ success: false, message: "Email and password required" }, { status: 400 });
    }

    // Перевірка наявності користувача
    const exists = db.prepare("SELECT 1 FROM users WHERE email = ?").get(email);
    if (exists) {
      return NextResponse.json({ success: false, message: "User already exists" }, { status: 409 });
    }

    const id = randomUUID();
    db.prepare(`INSERT INTO users (id, email, password, nickname, role, balance_usdt, balance_spark, balance_btc, balance_eth)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`)
      .run(id, email, password, nickname || '', 'user', 0, 0, 0, 0);

    const user: any = db.prepare("SELECT * FROM users WHERE id = ?").get(id);
    const balance = {
      usdt: user.balance_usdt,
      spark: user.balance_spark,
      btc: user.balance_btc,
      eth: user.balance_eth,
    };
    const { password: _, ...profile } = user;
    return NextResponse.json({ success: true, user: { ...profile, balance } });
  } catch (e: any) {
    console.error("REGISTER ERROR:", e);
    return NextResponse.json({ success: false, message: e?.message || "Registration error" }, { status: 500 });
  }
} 