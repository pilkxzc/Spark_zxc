"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";

const COIN_PRICES = {
  BTC: 65000, // Example static price, replace with real API if needed
  ETH: 3500,
  USDT: 1,
  SPARK: 0, // No price for SPARK yet
};

export default function PortfolioPage() {
  const { user } = useAuth();
  const [balances, setBalances] = useState({ btc: 0, eth: 0, usdt: 0, spark: 0 });

  useEffect(() => {
    if (user && user.balance) {
      setBalances({
        btc: user.balance.btc ?? 0,
        eth: user.balance.eth ?? 0,
        usdt: user.balance.usdt ?? 0,
        spark: user.balance.spark ?? 0,
      });
    } else {
      // fallback: try localStorage
      const u = JSON.parse(localStorage.getItem("user") || "null");
      if (u && u.balance) setBalances({
        btc: u.balance.btc ?? 0,
        eth: u.balance.eth ?? 0,
        usdt: u.balance.usdt ?? 0,
        spark: u.balance.spark ?? 0,
      });
    }
  }, [user]);

  const totalUSD =
    (balances.btc || 0) * COIN_PRICES.BTC +
    (balances.eth || 0) * COIN_PRICES.ETH +
    (balances.usdt || 0) * COIN_PRICES.USDT;
    // SPARK is not included in totalUSD

  return (
    <main className="min-h-screen flex flex-col items-center justify-start bg-black text-white pt-24 px-4">
      <h1 className="text-3xl font-bold mb-8 tracking-tight">Portfolio</h1>
      <div className="w-full max-w-2xl grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        {/* BTC */}
        <div className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center">
          <span className="text-gray-400 text-sm mb-2">BTC</span>
          <span className="text-2xl font-bold text-white mb-1">{balances.btc}</span>
          <span className="text-purple-400 font-semibold">${(balances.btc * COIN_PRICES.BTC).toLocaleString()}</span>
        </div>
        {/* ETH */}
        <div className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center">
          <span className="text-gray-400 text-sm mb-2">ETH</span>
          <span className="text-2xl font-bold text-white mb-1">{balances.eth}</span>
          <span className="text-purple-400 font-semibold">${(balances.eth * COIN_PRICES.ETH).toLocaleString()}</span>
        </div>
        {/* USDT */}
        <div className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center">
          <span className="text-gray-400 text-sm mb-2">USDT</span>
          <span className="text-2xl font-bold text-white mb-1">{balances.usdt}</span>
          <span className="text-purple-400 font-semibold">${(balances.usdt * COIN_PRICES.USDT).toLocaleString()}</span>
        </div>
        {/* SPARK */}
        <div className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center">
          <span className="text-gray-400 text-sm mb-2">SPARK</span>
          <span className="text-2xl font-bold text-white mb-1">{balances.spark}</span>
          <span className="text-purple-400 font-semibold">+0.001 per mine</span>
        </div>
      </div>
      <div className="w-full max-w-2xl bg-white/10 rounded-xl p-8 shadow-xl border border-white/10 flex flex-col items-center">
        <span className="text-gray-300 text-lg mb-2">Total Portfolio Value</span>
        <span className="text-3xl font-extrabold text-purple-400 drop-shadow">${totalUSD.toLocaleString(undefined, {maximumFractionDigits:2})}</span>
      </div>
    </main>
  );
} 