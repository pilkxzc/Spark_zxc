// Переписаний AuthService для роботи з локальними API (SQLite)
export class AuthService {
  async register({ email, password, nickname }: { email: string; password: string; nickname?: string }) {
    const res = await fetch('/api/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, nickname }),
    });
    return await res.json();
  }

  async login(email: string, password: string) {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    return await res.json();
  }

  async logout() {
    // Для локальної БД просто видаляємо користувача з контексту (реалізується у AuthContext)
    return { success: true };
  }

  async getProfile(userId: string) {
    const res = await fetch(`/api/profile?id=${userId}`);
    const data = await res.json();
    return data.user || null;
  }

  async updateProfile(userId: string, updates: any) {
    // Якщо updates містить balance, розгортаємо його у flat-поля
    let flatUpdates = { ...updates };
    if (updates.balance && typeof updates.balance === 'object') {
      if ('spark' in updates.balance) flatUpdates.balance_spark = updates.balance.spark;
      if ('usdt' in updates.balance) flatUpdates.balance_usdt = updates.balance.usdt;
      if ('btc' in updates.balance) flatUpdates.balance_btc = updates.balance.btc;
      if ('eth' in updates.balance) flatUpdates.balance_eth = updates.balance.eth;
      delete flatUpdates.balance;
    }
    const res = await fetch('/api/profile', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ userId, updates: flatUpdates }),
    });
    return await res.json();
  }

  async getCurrentUser() {
    // Отримати поточного користувача через API (наприклад, через cookie/session)
    const res = await fetch('/api/profile', {
      credentials: 'include',
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.user || null;
  }

  // Stub для getAllProfiles, 2FA тощо (можна додати за потреби)
  async getAllProfiles() {
    const res = await fetch('/api/profile/all'); // Додати окремий роут, якщо потрібно
    return await res.json();
  }
}

export const authService = new AuthService();
