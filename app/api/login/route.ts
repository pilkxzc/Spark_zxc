import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// POST /api/login { email, password }
export async function POST(req: NextRequest) {
  try {
    const { email, password } = await req.json();
    if (!email || !password) {
      return NextResponse.json({ success: false, message: "Email and password required" }, { status: 400 });
    }

    const user: any = db.prepare("SELECT * FROM users WHERE email = ?").get(email);
    if (!user || user.password !== password) {
      return NextResponse.json({ success: false, message: "Invalid email or password" }, { status: 401 });
    }

    const balance = {
      usdt: user.balance_usdt,
      spark: user.balance_spark,
      btc: user.balance_btc,
      eth: user.balance_eth,
    };
    const { password: _, ...profile } = user;
    const res = NextResponse.json({ success: true, user: { ...profile, balance } });
    res.cookies.set("userId", user.id, { httpOnly: true, path: "/", sameSite: "lax" });
    return res;
  } catch (e: any) {
    console.error("LOGIN ERROR:", e);
    return NextResponse.json({ success: false, message: e?.message || "Login error" }, { status: 500 });
  }
} 