"use client";

import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { authService } from "@/lib/auth";

interface AuthContextType {
  user: any;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<{ success: boolean; message: string }>;
  register: (data: { email: string; password: string; firstName: string; lastName: string }) => Promise<{ success: boolean; message: string }>;
  logout: () => Promise<void>;
  updateProfile: (updates: any) => Promise<{ success: boolean; user?: any }>;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Перевірка авторизації при завантаженні
    authService.getCurrentUser().then(async (u) => {
      if (u) {
        const profile = await authService.getProfile(u.id);
        setUser({ ...u, ...profile });
      } else {
        setUser(null);
      }
      setLoading(false);
    });
  }, []);

  const login = async (email: string, password: string) => {
    const result = await authService.login(email, password);
    if (result.success && result.user) {
      const profile = await authService.getProfile(result.user.id);
      setUser({ ...result.user, ...profile });
    }
    return { success: result.success, message: result.message };
  };

  const register = async (data: { email: string; password: string; firstName: string; lastName: string }) => {
    const result = await authService.register(data);
    if (result.success && result.user) {
      const profile = await authService.getProfile(result.user.id);
      setUser({ ...result.user, ...profile });
    }
    return { success: result.success, message: result.message };
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
  };

  const updateProfile = async (updates: any) => {
    if (!user) return { success: false };
    const result = await authService.updateProfile(user.id, updates);
    if (result.success && result.user) {
      setUser((prev: any) => ({ ...prev, ...result.user }));
    }
    return result;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        login,
        register,
        logout,
        updateProfile,
        loading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
