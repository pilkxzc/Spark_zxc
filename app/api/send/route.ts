import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// POST /api/send { senderId, recipientEmail, coin, amount }
export async function POST(req: NextRequest) {
  try {
    const { senderId, recipientEmail, coin, amount } = await req.json();
    if (!senderId || !recipientEmail || !coin || !amount || isNaN(amount) || amount <= 0) {
      return NextResponse.json({ success: false, message: "Invalid data" }, { status: 400 });
    }

    // Знайти отримувача
    const recipient: any = db.prepare("SELECT * FROM users WHERE email = ?").get(recipientEmail);
    if (!recipient) {
      return NextResponse.json({ success: false, message: "Recipient not found" }, { status: 404 });
    }

    // Знайти відправника
    const sender: any = db.prepare("SELECT * FROM users WHERE id = ?").get(senderId);
    if (!sender) {
      return NextResponse.json({ success: false, message: "Sender not found" }, { status: 404 });
    }

    const coinKey = coin.toLowerCase();
    const senderBalance = sender[`balance_${coinKey}`] ?? 0;
    if (senderBalance < amount) {
      return NextResponse.json({ success: false, message: "Insufficient balance" }, { status: 400 });
    }

    // Оновити баланс відправника
    db.prepare(`UPDATE users SET balance_${coinKey} = balance_${coinKey} - ? WHERE id = ?`).run(amount, senderId);
    // Оновити баланс отримувача
    db.prepare(`UPDATE users SET balance_${coinKey} = balance_${coinKey} + ? WHERE id = ?`).run(amount, recipient.id);

    // Логування транзакції
    db.prepare(`INSERT INTO transactions (type, coin, amount, sender_id, recipient_id, timestamp)
      VALUES (?, ?, ?, ?, ?, ?)`)
      .run('send', coinKey, amount, senderId, recipient.id, new Date().toISOString());

    return NextResponse.json({ success: true });
  } catch (e) {
    return NextResponse.json({ success: false, message: "Server error" }, { status: 500 });
  }
} 