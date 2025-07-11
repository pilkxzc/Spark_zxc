"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  ReactNode,
} from "react";
import { authService } from "@/lib/auth";
import { useRouter, usePathname } from "next/navigation";

interface AuthContextType {
  user: any;
  isAuthenticated: boolean;
  login: (
    email: string,
    password: string,
  ) => Promise<{ success: boolean; message: string }>;
  register: (data: {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
  }) => Promise<{ success: boolean; message: string }>;
  logout: () => Promise<void>;
  updateProfile: (updates: any) => Promise<{ success: boolean; user?: any }>;
  loading: boolean;
  generate2FASecret: (
    userId: string,
  ) => Promise<{ secret: string; otpauth: string; qr: string }>;
  enable2FA: (
    secret: string,
  ) => Promise<{ success: boolean; message?: string }>;
  verify2FACode: (
    code: string,
  ) => Promise<{ success: boolean; message?: string }>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    // Перевірка авторизації при завантаженні
    authService.getCurrentUser().then(async (u) => {
      if (u) {
        const profile = await authService.getProfile(u.id);
        setUser({ ...u, ...profile });
      } else {
        setUser(null);
        // Якщо користувач не авторизований і знаходиться на захищеній сторінці,
        // зберігаємо поточний шлях для повернення після авторизації
        if (
          pathname !== "/" &&
          pathname !== "/login" &&
          pathname !== "/register"
        ) {
          if (typeof window !== "undefined") {
            localStorage.setItem("redirectAfterLogin", pathname);
          }
        }
      }
      setLoading(false);
    });
  }, [pathname]);

  const login = async (email: string, password: string) => {
    const result = await authService.login(email, password);
    if (result.success && result.user) {
      const profile = await authService.getProfile(result.user.id);
      setUser({ ...result.user, ...profile });

      // Перевіряємо, чи є збережений шлях для перенаправлення
      if (typeof window !== "undefined") {
        const savedRedirect = localStorage.getItem("redirectAfterLogin");
        if (savedRedirect && savedRedirect !== pathname) {
          localStorage.removeItem("redirectAfterLogin");
          router.push(savedRedirect);
        }
      }
    }
    return { success: result.success, message: result.message };
  };

  const register = async (data: {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
  }) => {
    const result = await authService.register(data);
    if (result.success && result.user) {
      const profile = await authService.getProfile(result.user.id);
      setUser({ ...result.user, ...profile });

      // Перевіряємо, чи є збережений шлях для перенаправлення
      if (typeof window !== "undefined") {
        const savedRedirect = localStorage.getItem("redirectAfterLogin");
        if (savedRedirect && savedRedirect !== pathname) {
          localStorage.removeItem("redirectAfterLogin");
          router.push(savedRedirect);
        }
      }
    }
    return { success: result.success, message: result.message };
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
    // Очищаємо збережений шлях при виході
    if (typeof window !== "undefined") {
      localStorage.removeItem("redirectAfterLogin");
    }
  };

  const updateProfile = async (updates: any) => {
    if (!user) return { success: false };
    const result = await authService.updateProfile(user.id, updates);
    if (result.success) {
      const profile = await authService.getProfile(user.id);
      setUser((prev: any) => ({ ...prev, ...profile }));
    }
    return result;
  };

  const generate2FASecret = async (userId: string) => {
    return await authService.generate2FASecret(userId);
  };

  const enable2FA = async (secret: string) => {
    if (!user) return { success: false, message: "Not authenticated" };
    return await authService.enable2FA(user.id, secret);
  };

  const verify2FACode = async (code: string) => {
    if (!user) return { success: false, message: "Not authenticated" };
    return await authService.verify2FACode(user.id, code);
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
        generate2FASecret,
        enable2FA,
        verify2FACode,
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
