import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';
import { NextRequest, NextResponse } from "next/server";

// Зберігаємо використані коди в пам'яті (в продакшені краще використовувати Redis або базу даних)
const usedCodes = new Set<string>();

// Очищаємо старі коди кожні 5 хвилин
setInterval(() => {
  usedCodes.clear();
  console.log('DISCORD API: Cleared used codes cache');
}, 5 * 60 * 1000);

export async function POST(req: NextRequest) {
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    { cookies: cookies() }
  );

  // Дістаємо токен з Authorization header
  const authHeader = req.headers.get('authorization');
  const token = authHeader?.split(' ')[1];
  const { data: { user }, error } = await supabase.auth.getUser(token);
  console.log('DISCORD API: user', user);
  console.log('DISCORD API: cookies', cookies().getAll());
  if (!user) {
    return NextResponse.json({ success: false, message: "Not authenticated" }, { status: 401 });
  }

  const { code } = await req.json();
  console.log('DISCORD API: code', code);
  if (!code) {
    return NextResponse.json({ success: false, message: "No code provided" }, { status: 400 });
  }

  // Перевіряємо, чи код вже використовувався
  if (usedCodes.has(code)) {
    console.log('DISCORD API: Code already used:', code);
    return NextResponse.json({ success: false, message: "Code already used" }, { status: 400 });
  }

  // Позначаємо код як використаний
  usedCodes.add(code);

  // 2. Обміняти code на access_token у Discord
  const params = new URLSearchParams({
    client_id: process.env.DISCORD_CLIENT_ID!,
    client_secret: process.env.DISCORD_CLIENT_SECRET!,
    grant_type: "authorization_code",
    code: code,
    redirect_uri: "http://localhost:3000/profile",
  });

  console.log('DISCORD API: params', params.toString());
  console.log('DISCORD API: client_id', process.env.DISCORD_CLIENT_ID);
  console.log('DISCORD API: client_secret', process.env.DISCORD_CLIENT_SECRET ? '***' : 'MISSING');

  const tokenResponse = await fetch("https://discord.com/api/oauth2/token", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: params,
  });

  console.log('DISCORD API: tokenResponse status', tokenResponse.status);
  const tokenData = await tokenResponse.text();
  console.log('DISCORD API: tokenData', tokenData);

  if (!tokenResponse.ok) {
    // Якщо помилка, видаляємо код з використаних
    usedCodes.delete(code);
    return NextResponse.json(
      { success: false, message: "Failed to exchange code for token", error: tokenData },
      { status: 400 }
    );
  }
  
  const tokenJson = JSON.parse(tokenData);
  const access_token = tokenJson.access_token;

  // 3. Отримати профіль Discord
  console.log('DISCORD API: Getting user profile with token:', access_token.substring(0, 20) + '...');
  const userRes = await fetch("https://discord.com/api/users/@me", {
    headers: { Authorization: `Bearer ${access_token}` },
  });
  console.log('DISCORD API: User response status:', userRes.status);
  if (!userRes.ok) {
    const errorText = await userRes.text();
    console.log('DISCORD API: User response error:', errorText);
    // Якщо помилка, видаляємо код з використаних
    usedCodes.delete(code);
    return NextResponse.json({ success: false, message: "Failed to get Discord user" }, { status: 400 });
  }
  const discord = await userRes.json();
  console.log('DISCORD API: Discord user data:', discord);

  // 4. Перевірити, чи discord_id вже привʼязаний до іншого акаунта
  console.log('DISCORD API: Checking for existing Discord ID:', discord.id);
  const { data: existing, error: findError } = await supabase.from("profiles").select("id").eq("discord_id", discord.id).neq("id", user.id).single();
  console.log('DISCORD API: Existing check result:', { existing, findError });
  if (existing) {
    console.log('DISCORD API: Discord already linked to another account');
    // Якщо помилка, видаляємо код з використаних
    usedCodes.delete(code);
    return NextResponse.json({ success: false, message: "This Discord is already linked to another account." }, { status: 409 });
  }

  // 5. Оновити профіль користувача у Supabase
  console.log('DISCORD API: Updating profile for user:', user.id);
  console.log('DISCORD API: Update data:', {
    discord_id: discord.id,
    discord_username: discord.username + (discord.discriminator ? "#" + discord.discriminator : ""),
    discord_avatar: discord.avatar,
  });
  
  const { error: updateError } = await supabase.from("profiles").update({
    discord_id: discord.id,
    discord_username: discord.username + (discord.discriminator ? "#" + discord.discriminator : ""),
    discord_avatar: discord.avatar,
  }).eq("id", user.id);

  console.log('DISCORD API: Update result:', { updateError });
  if (updateError) {
    console.log('DISCORD API: Update error:', updateError);
    // Якщо помилка, видаляємо код з використаних
    usedCodes.delete(code);
    return NextResponse.json({ success: false, message: updateError.message }, { status: 500 });
  }

  return NextResponse.json({ success: true, discord_id: discord.id, discord_username: discord.username });
}

export async function DELETE(req: NextRequest) {
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    { cookies: cookies() }
  );
  const { data: { user }, error } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ success: false, message: "Not authenticated" }, { status: 401 });
  }
  const { error: updateError } = await supabase.from("profiles").update({
    discord_id: null,
    discord_username: null,
    discord_avatar: null,
  }).eq("id", user.id);
  if (updateError) {
    return NextResponse.json({ success: false, message: updateError.message }, { status: 500 });
  }
  return NextResponse.json({ success: true });
} 