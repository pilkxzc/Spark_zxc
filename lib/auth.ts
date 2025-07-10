import { supabase } from './supabaseClient';
import { authenticator } from 'otplib';
import QRCode from 'qrcode';

export class AuthService {
  // Реєстрація користувача через Supabase Auth
  async register({ email, password, firstName, lastName }: { email: string; password: string; firstName: string; lastName: string; }) {
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          full_name: `${firstName} ${lastName}`,
        },
      },
    });
    if (error) return { success: false, message: error.message };
    // Додаємо профіль у таблицю profiles
    if (data.user) {
      await supabase.from('profiles').upsert({
        id: data.user.id,
        email,
        full_name: `${firstName} ${lastName}`,
        avatar_url: '',
        is_admin: false,
        balance: {
          spark: 0,
          usdt: 0,
          btc: 0,
          eth: 0,
        },
      });
    }
    return { success: true, message: 'Реєстрація успішна!', user: data.user };
  }

  // Логін через Supabase Auth
  async login(email: string, password: string) {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) return { success: false, message: error.message };
    return { success: true, message: 'Успішний вхід!', user: data.user };
  }

  // Вихід
  async logout() {
    await supabase.auth.signOut();
  }

  // Отримати поточного користувача
  getCurrentUser() {
    return supabase.auth.getUser().then(({ data }) => data.user || null);
  }

  // Отримати профіль користувача
  async getProfile(userId: string) {
    const { data, error } = await supabase.from('profiles').select('*').eq('id', userId).single();
    if (error) return null;
    return data;
  }

  // Оновити профіль
  async updateProfile(userId: string, updates: any) {
    console.log('[updateProfile] userId:', userId, 'updates:', updates);
    const { data, error } = await supabase.from('profiles').update(updates).eq('id', userId).select().single();
    if (error) {
      console.error('[updateProfile] error:', error);
      return { success: false, message: error.message };
    }
    console.log('[updateProfile] result:', data);
    return { success: true, user: data };
  }

  // Отримати всі профілі користувачів (для адмінки)
  async getAllProfiles() {
    const { data, error } = await supabase.from('profiles').select('*');
    return { data, error };
  }

  // Згенерувати секрет і otpauth url для Google Authenticator
  async generate2FASecret(userId: string) {
    const secret = authenticator.generateSecret();
    const otpauth = authenticator.keyuri(userId, 'Spark Exchange', secret);
    const qr = await QRCode.toDataURL(otpauth);
    return { secret, otpauth, qr };
  }

  // Увімкнути 2FA (зберегти секрет у профілі)
  async enable2FA(userId: string, secret: string) {
    const { error } = await supabase.from('profiles').update({ twofa_secret: secret }).eq('id', userId);
    if (error) return { success: false, message: error.message };
    return { success: true };
  }

  // Перевірити 2FA код
  async verify2FACode(userId: string, code: string) {
    const { data, error } = await supabase.from('profiles').select('twofa_secret').eq('id', userId).single();
    if (error || !data?.twofa_secret) return { success: false, message: '2FA не налаштовано' };
    const valid = authenticator.check(code, data.twofa_secret);
    return { success: valid };
  }
}

export const authService = new AuthService();
