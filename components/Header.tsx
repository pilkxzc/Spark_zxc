"use client";

import { Zap } from "lucide-react";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { usePathname } from "next/navigation";
import SparkLogo3D from "@/components/SparkLogo3D";

interface HeaderProps {
  onOpenAuth?: (mode: "login" | "register") => void;
}

export default function Header({ onOpenAuth }: HeaderProps) {
  const { user } = useAuth();
  const pathname = usePathname();
  return (
    <header className="fixed top-0 left-0 right-0 z-50 glass-effect">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <div className="flex items-center space-x-2">
            <Link href="/" className="flex items-center space-x-2">
              <SparkLogo3D />
              <span className="text-xl font-bold text-white">Spark</span>
            </Link>
          </div>

          {/* Navigation */}
          <nav className="hidden md:flex items-center space-x-8">
            {[
              { href: "/market", label: "Markets" },
              { href: "/trading", label: "Trading" },
              { href: "/about", label: "About" },
              user ? { href: "/mining", label: "Mining" } : null,
              user ? { href: "/portfolio", label: "Portfolio" } : null,
              user ? { href: "/deposit", label: "Deposit" } : null,
              user && user.role === 'admin' ? { href: "/admin", label: "Admin Panel", admin: true } : null,
            ]
              .filter((item): item is { href: string; label: string; admin?: boolean } => Boolean(item))
              .map((item, idx) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className={
                    `relative flex flex-col items-center transition-colors ` +
                    (pathname === item.href
                      ? "text-purple-400 font-bold"
                      : item.admin
                      ? "text-purple-400 hover:text-white font-bold"
                      : "text-gray-300 hover:text-white")
                  }
                >
                  {item.label}
                  {pathname === item.href && (
                    <span className="mt-1 w-2 h-2 rounded-full bg-purple-400 animate-pulse shadow-lg" />
                  )}
                </Link>
              ))}
          </nav>

          {/* User or Auth Buttons */}
          <div className="flex items-center space-x-4">
            {user ? (
              <Link
                href="/profile"
                className="flex items-center space-x-2 group"
              >
                <img
                  src={user.avatar || "/default-avatar.png"}
                  alt="Avatar"
                  className="w-9 h-9 rounded-full object-cover border border-white group-hover:shadow-lg transition"
                />

                <span className="text-white font-medium group-hover:underline transition">
                  {user.nickname || user.full_name || (user.firstName && user.lastName ? user.firstName + ' ' + user.lastName : user.email)}
                </span>
                <span className="ml-2 text-green-400 font-bold text-sm">${user.balance?.usdt ?? 0}</span>
              </Link>
            ) : (
              <>
            <button
                  onClick={() => onOpenAuth && onOpenAuth("login")}
              className="text-gray-300 hover:text-white transition-colors px-4 py-2"
            >
              Login
            </button>
            <button
                  onClick={() => onOpenAuth && onOpenAuth("register")}
              className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200"
            >
              Sign Up
            </button>
              </>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
