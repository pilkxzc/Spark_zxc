export interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  nickname?: string;
  bio?: string;
  avatar?: string;
  joinDate: string;
  isVerified: boolean;
  balance: {
    btc: number;
    eth: number;
    usdt: number;
    spark?: number; // Add spark token, optional for backward compatibility
  };
  isBanned?: boolean;
  password?: string;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
}

class AuthService {
  private storageKey = "spark_auth";
  private usersKey = "spark_users";

  // Отримати поточного користувача
  getCurrentUser(): User | null {
    if (typeof window === "undefined") return null;

    const authData = localStorage.getItem(this.storageKey);
    if (!authData) return null;

    try {
      const { userId } = JSON.parse(authData);
      const users = this.getUsers();
      return users.find((user) => user.id === userId) || null;
    } catch {
      return null;
    }
  }

  // Отримати всіх користувачів
  getUsers(): User[] {
    if (typeof window === "undefined") return [];

    const users = localStorage.getItem(this.usersKey);
    return users ? JSON.parse(users) : [];
  }

  // Зберегти користувачів
  saveUsers(users: User[]): void {
    localStorage.setItem(this.usersKey, JSON.stringify(users));
  }

  // Реєстрація
  async register(data: {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
  }): Promise<{ success: boolean; message: string; user?: User }> {
    const users = this.getUsers();

    // Перевірка чи існує користувач
    if (users.find((user) => user.email === data.email)) {
      return { success: false, message: "Користувач з таким email вже існує" };
    }

    // Створення нового користувача
    const newUser: User = {
      id: Date.now().toString(),
      email: data.email,
      firstName: data.firstName,
      lastName: data.lastName,
      nickname: `${data.firstName}${data.lastName}`.toLowerCase(),
      bio: "",
      avatar: "",
      joinDate: new Date().toISOString(),
      isVerified: false,
      balance: {
        btc: 0,
        eth: 0,
        usdt: 1000, // Стартовий бонус
        spark: 0, // Start with 0 SPARK
      },
    };

    users.push(newUser);
    this.saveUsers(users);

    // Автоматичний логін після реєстрації
    localStorage.setItem(
      this.storageKey,
      JSON.stringify({
        userId: newUser.id,
        password: data.password, // В реальному проекті пароль треба хешувати!
      }),
    );

    return { success: true, message: "Реєстрація успішна!", user: newUser };
  }

  // Логін
  async login(
    email: string,
    password: string,
  ): Promise<{ success: boolean; message: string; user?: User }> {
    const users = this.getUsers();
    const user = users.find((u) => u.email === email);

    if (!user) {
      return { success: false, message: "Користувача не знайдено" };
    }

    // В реальному проекті тут має бути перевірка хешу пароля
    const authData = localStorage.getItem(this.storageKey);
    let storedPassword = "";

    if (authData) {
      try {
        const parsed = JSON.parse(authData);
        if (parsed.userId === user.id) {
          storedPassword = parsed.password;
        }
      } catch {}
    }

    // Простий спосіб для демо - в реальності використовуйте bcrypt
    if (password !== storedPassword && password !== "demo123") {
      return { success: false, message: "Невірний пароль" };
    }

    localStorage.setItem(
      this.storageKey,
      JSON.stringify({
        userId: user.id,
        password: password,
      }),
    );

    return { success: true, message: "Успішний вхід!", user };
  }

  // Оновлення профілю
  async updateProfile(
    updates: Partial<User>,
  ): Promise<{ success: boolean; message: string; user?: User }> {
    const currentUser = this.getCurrentUser();
    if (!currentUser) {
      return { success: false, message: "Користувач не авторизований" };
    }

    const users = this.getUsers();
    const userIndex = users.findIndex((u) => u.id === currentUser.id);

    if (userIndex === -1) {
      return { success: false, message: "Користувача не знайдено" };
    }

    // Перевірка унікальності нікнейму
    if (updates.nickname && updates.nickname !== currentUser.nickname) {
      const nicknameExists = users.some(
        (u) => u.id !== currentUser.id && u.nickname === updates.nickname,
      );
      if (nicknameExists) {
        return { success: false, message: "Цей нікнейм вже зайнятий" };
      }
    }

    const updatedUser = { ...users[userIndex], ...updates };
    users[userIndex] = updatedUser;
    this.saveUsers(users);

    return { success: true, message: "Профіль оновлено!", user: updatedUser };
  }

  // Вихід
  logout(): void {
    localStorage.removeItem(this.storageKey);
  }

  // Перевірка авторизації
  isAuthenticated(): boolean {
    return this.getCurrentUser() !== null;
  }
}

export const authService = new AuthService();
