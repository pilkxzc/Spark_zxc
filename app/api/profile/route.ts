import { NextRequest, NextResponse } from "next/server";
import db from "@/lib/sqlite";

// GET /api/profile?id=... або /api/profile?email=...
export async function GET(req: NextRequest) {
  const { searchParams } = new URL(req.url);
  const id = searchParams.get("id");
  const email = searchParams.get("email");

  // Додаємо логування для дебагу
  console.log("[PROFILE GET] id:", id, "email:", email, "cookie userId:", req.cookies.get("userId")?.value);

  let user: any;
  if (id) {
    user = db.prepare("SELECT * FROM users WHERE id = ?").get(id);
  } else if (email) {
    user = db.prepare("SELECT * FROM users WHERE email = ?").get(email);
  } else {
    // Спробувати отримати userId з cookie (для getCurrentUser)
    const userId = req.cookies.get("userId")?.value;
    if (userId) {
      user = db.prepare("SELECT * FROM users WHERE id = ?").get(userId);
    } else {
      console.log("[PROFILE GET] No id, email or session. 401");
      return NextResponse.json({ success: false, user: null, message: "No id, email or session" }, { status: 401 });
    }
  }

  if (!user) {
    console.log("[PROFILE GET] User not found");
    return NextResponse.json({ success: false, user: null, message: "User not found" }, { status: 404 });
  }

  // Формуємо баланс як об'єкт
  const balance = {
    usdt: user.balance_usdt,
    spark: user.balance_spark,
    btc: user.balance_btc,
    eth: user.balance_eth,
  };

  // Віддаємо профіль без пароля
  const { password, ...profile } = user;
  console.log("[PROFILE GET] Success, user:", { ...profile, balance });
  return NextResponse.json({ success: true, user: { ...profile, balance } });
}

// PATCH /api/profile { userId, updates }
export async function PATCH(req: NextRequest) {
  const body = await req.json();
  console.log("[PROFILE PATCH] body:", body);

  const { userId, updates } = body;
  if (!userId || !updates || typeof updates !== 'object') {
    console.log("[PROFILE PATCH] Invalid data", { userId, updates });
    return NextResponse.json({ success: false, message: "Invalid data" }, { status: 400 });
  }

  // Перевірка авторизації через cookie
  const sessionUserId = req.cookies.get("userId")?.value;
  if (!sessionUserId) {
    return NextResponse.json({ success: false, message: "Not authenticated" }, { status: 401 });
  }
  const sessionUser = db.prepare("SELECT * FROM users WHERE id = ?").get(sessionUserId);
  if (!sessionUser) {
    return NextResponse.json({ success: false, message: "Not authenticated" }, { status: 401 });
  }

  // Якщо оновлюється поле role — дозволити лише адмінам
  if ("role" in updates && sessionUser.role !== 'admin') {
    return NextResponse.json({ success: false, message: "Only admin can change role" }, { status: 403 });
  }

  // Дозволяємо оновлювати всі основні поля профілю
  const allowed = [
    "firstName", "lastName", "bio", "avatar", "nickname", "role",
    "balance_spark", "balance_usdt", "balance_btc", "balance_eth"
  ];
  const setParts = [];
  const values = [];
  for (const key of allowed) {
    if (key in updates) {
      setParts.push(`${key} = ?`);
      values.push(updates[key]);
    }
  }
  if (setParts.length === 0) {
    return NextResponse.json({ success: false, message: "No valid fields to update" }, { status: 400 });
  }
  values.push(userId);
  db.prepare(`UPDATE users SET ${setParts.join(", ")} WHERE id = ?`).run(...values);

  // Повертаємо оновлений профіль
  const user: any = db.prepare("SELECT * FROM users WHERE id = ?").get(userId);
  const balance = {
    usdt: user.balance_usdt,
    spark: user.balance_spark,
    btc: user.balance_btc,
    eth: user.balance_eth,
  };
  const { password, ...profile } = user;
  return NextResponse.json({ success: true, user: { ...profile, balance } });
} 