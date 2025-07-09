import { supabase } from './supabaseClient';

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
    const { data, error } = await supabase.from('profiles').update(updates).eq('id', userId).select().single();
    if (error) return { success: false, message: error.message };
    return { success: true, user: data };
  }

  // Отримати всі профілі користувачів (для адмінки)
  async getAllProfiles() {
    const { data, error } = await supabase.from('profiles').select('*');
    return { data, error };
  }
}

export const authService = new AuthService();
