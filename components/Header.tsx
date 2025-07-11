"use client";

import {
  Zap,
  Menu,
  X,
  User,
  TrendingUp,
  Wallet,
  Activity,
  Send,
  Gem,
  Shield,
  Info,
  Coins,
} from "lucide-react";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { usePathname } from "next/navigation";
import SparkLogo3D from "@/components/SparkLogo3D";
import { useState } from "react";

interface HeaderProps {
  onOpenAuth?: (mode: "login" | "register") => void;
}

export default function Header({ onOpenAuth }: HeaderProps) {
  const { user } = useAuth();
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  // Замість tabHover, openDropdown, dropdownHover — один стан openTab
  const [openTab, setOpenTab] = useState<string | null>(null);

  // Категоризовані навігаційні пункти
  const navCategories = [
    {
      label: "Trading",
      items: [
        {
          href: "/market",
          label: "Markets",
          icon: <TrendingUp className="w-5 h-5 mr-1" />,
        },
        {
          href: "/trading",
          label: "Trading",
          icon: <Coins className="w-5 h-5 mr-1" />,
        },
      ],
    },
    {
      label: "Wallet",
      items: [
        user && {
          href: "/portfolio",
          label: "Portfolio",
          icon: <Wallet className="w-5 h-5 mr-1 text-green-400" />,
        },
        user && {
          href: "/deposit",
          label: "Deposit",
          icon: <Activity className="w-5 h-5 mr-1 text-yellow-400" />,
        },
        user && {
          href: "/send",
          label: "Send",
          icon: <Send className="w-5 h-5 mr-1 text-blue-400" />,
        },
      ].filter(Boolean),
    },
    {
      label: "Other",
      items: [
        {
          href: "/about",
          label: "About",
          icon: <Info className="w-5 h-5 mr-1" />,
        },
        user && {
          href: "/mining",
          label: "Mining",
          icon: <Gem className="w-5 h-5 mr-1 text-purple-400" />,
        },
        user &&
          user.role === "admin" && {
            href: "/admin",
            label: "Admin Panel",
            icon: <Shield className="w-5 h-5 mr-1 text-red-400" />,

            admin: true,
          },
      ].filter(Boolean),
    },
  ];

  return (
    <>
      <header
        className="sticky top-[3px] left-0 w-full z-50 bg-gradient-to-br from-purple-900/30 via-black/20 to-purple-800/30 border-2 border-purple-500/40 shadow-2xl drop-shadow-xl flex items-center justify-between transition-all duration-300 rounded-2xl"
      >
        <div className="w-full px-2 sm:px-4 flex flex-wrap md:flex-nowrap justify-between items-center h-auto gap-2">
          {/* Logo */}
          <div className="flex items-center space-x-2 flex-shrink-0">
            <Link href="/" className="flex items-center space-x-2 group">
              <SparkLogo3D />
              <span className="text-xl font-bold text-white tracking-wide group-hover:text-purple-400 transition">Spark</span>
            </Link>
          </div>

          {/* Desktop Navigation (dropdowns as tabs) */}
          <nav className="hidden md:flex items-center space-x-2 px-3 py-1">
            {navCategories.map((cat) => (
              <div
                key={cat.label}
                className="relative group"
                onMouseEnter={() => setOpenTab(cat.label)}
                onMouseLeave={() => setOpenTab(null)}
                style={{ display: "inline-block" }}
              >
                <button
                  className={`flex items-center px-4 py-2 mx-1 rounded-xl font-semibold transition-all duration-200 bg-transparent text-purple-200 hover:text-white focus:text-white focus:outline-none ${openTab === cat.label ? "text-white" : ""}`}
                  style={{
                    position: "relative",
                    zIndex: 10,
                    boxShadow: "none",
                    border: "none",
                  }}
                >
                  <span>{cat.label}</span>
                  <svg
                    className="ml-1 w-3 h-3"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M19 9l-7 7-7-7"
                    />
                  </svg>
                </button>
                {/* Dropdown */}
                {openTab === cat.label && cat.items.length > 0 && (
                  <div
                    className="absolute left-0 top-full min-w-[180px] bg-black/90 rounded-xl shadow-xl z-[9999] py-2 animate-fade-in"
                    style={{ marginTop: 0, border: "none" }}
                  >
                    {cat.items.map((item) => (
                      <Link
                        key={item.href}
                        href={item.href}
                        className={
                          `flex items-center px-4 py-2 rounded-lg font-medium transition-all duration-200 group bg-transparent ` +
                          (pathname === item.href
                            ? "text-white font-bold"
                            : item.admin
                              ? "text-purple-400 hover:text-white"
                              : "text-gray-300 hover:text-white")
                        }
                        style={{
                          boxShadow: "none",
                          border: "none",
                          background: "none",
                        }}
                      >
                        {item.icon}
                        <span>{item.label}</span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </nav>

          {/* Mobile Burger */}
          <button
            className="md:hidden flex items-center justify-center p-2 rounded-lg bg-black/30 border border-purple-700/30 hover:bg-purple-700/20 transition flex-shrink-0"
            onClick={() => setMobileOpen((v) => !v)}
          >
            {mobileOpen ? (
              <X className="w-7 h-7 text-purple-300" />
            ) : (
              <Menu className="w-7 h-7 text-purple-300" />
            )}
          </button>

          {/* User or Auth Buttons */}
          <div className="flex items-center min-w-0 flex-shrink gap-2">
            {user ? (
              <Link
                href="/profile"
                className="flex items-center min-w-0 space-x-3 group bg-black/30 rounded-2xl px-4 py-2 border border-purple-700/30 hover:bg-purple-700/20 transition shadow overflow-x-auto"
              >
                <div className="flex-shrink-0 w-11 h-11 rounded-full border-2 border-purple-400 bg-black overflow-hidden shadow-lg flex items-center justify-center">
                  <img
                    src={user.avatar || "/default-avatar.png"}
                    alt="Avatar"
                    className="w-full h-full object-cover rounded-full"
                  />
                </div>
                <div className="flex flex-col min-w-0">
                  <span className="text-white font-semibold leading-tight truncate group-hover:text-purple-300 transition">
                    {user.nickname ||
                      user.full_name ||
                      user.firstName ||
                      user.email}
                  </span>
                  {user.lastName && (
                    <span className="text-xs text-gray-400 leading-tight truncate">
                      {user.lastName}
                    </span>
                  )}
                </div>
                <span className="ml-2 text-green-400 font-bold text-sm whitespace-nowrap overflow-x-auto px-1 rounded bg-black/30 border border-green-700/30 flex-shrink-0 min-w-[60px] max-w-xs text-right truncate">
                  ${Number(user.balance?.usdt ?? 0).toFixed(5)}
                </span>
              </Link>
            ) : (
              <>
                <button
                  onClick={() => onOpenAuth && onOpenAuth("login")}
                  className="text-gray-300 hover:text-white transition-colors px-4 py-2 rounded-lg bg-black/20 border border-purple-700/30 hover:bg-purple-700/20 shadow"
                >
                  Login
                </button>
                <button
                  onClick={() => onOpenAuth && onOpenAuth("register")}
                  className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow-lg border border-purple-700/30"
                >
                  Sign Up
                </button>
              </>
            )}
          </div>
        </div>
      </header>
      {/* Mobile Navigation Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex flex-col items-end md:hidden animate-fade-in">
          <div className="w-72 bg-gradient-to-br from-purple-900/90 via-black/90 to-purple-800/90 h-full p-6 rounded-l-2xl shadow-2xl flex flex-col space-y-4">
            <button
              className="self-end mb-4"
              onClick={() => setMobileOpen(false)}
            >
              <X className="w-7 h-7 text-purple-300" />
            </button>
            {navCategories
              .flatMap((cat) => cat.items)
              .map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className={
                    `flex items-center px-4 py-3 rounded-xl font-semibold text-lg transition-all duration-200 group bg-transparent ` +
                    (pathname === item.href
                      ? "text-white font-bold"
                      : item.admin
                        ? "text-purple-400 hover:text-white"
                        : "text-gray-300 hover:text-white")
                  }
                  style={{
                    boxShadow: "none",
                    border: "none",
                    background: "none",
                  }}
                  onClick={() => setMobileOpen(false)}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </Link>
              ))}
            <div className="mt-8 border-t border-purple-700/30 pt-4">
              {user ? (
                <Link
                  href="/profile"
                  className="flex items-center space-x-2 group bg-black/30 rounded-xl px-3 py-2 border border-purple-700/30 hover:bg-purple-700/20 transition shadow"
                  onClick={() => setMobileOpen(false)}
                >
                  <img
                    src={user.avatar || "/default-avatar.png"}
                    alt="Avatar"
                    className="w-9 h-9 rounded-full object-cover border-2 border-purple-400 group-hover:shadow-xl transition"
                  />

                  <span className="text-white font-medium group-hover:text-purple-300 transition">
                    {user.nickname ||
                      user.full_name ||
                      (user.firstName && user.lastName
                        ? user.firstName + " " + user.lastName
                        : user.email)}
                  </span>
                  <span className="ml-2 text-green-400 font-bold text-sm">
                    $
                    {Number(user.balance?.usdt ?? 0).toLocaleString(undefined, {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })}
                  </span>
                </Link>
              ) : (
                <>
                  <button
                    onClick={() => {
                      onOpenAuth && onOpenAuth("login");
                      setMobileOpen(false);
                    }}
                    className="text-gray-300 hover:text-white transition-colors px-4 py-2 rounded-lg bg-black/20 border border-purple-700/30 hover:bg-purple-700/20 shadow w-full"
                  >
                    Login
                  </button>
                  <button
                    onClick={() => {
                      onOpenAuth && onOpenAuth("register");
                      setMobileOpen(false);
                    }}
                    className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow-lg border border-purple-700/30 w-full"
                  >
                    Sign Up
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
