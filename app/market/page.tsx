"use client";
import Header from "@/components/Header";
import { useAuth } from "@/contexts/AuthContext";
import { useState } from "react";

const demoCoins = [
  { symbol: "BTC", name: "Bitcoin", price: 67000, change: 2.1, icon: "🟠" },
  { symbol: "ETH", name: "Ethereum", price: 3500, change: -1.3, icon: "🟣" },
  { symbol: "USDT", name: "Tether", price: 1, change: 0.0, icon: "🟢" },
  { symbol: "SPARK", name: "Spark", price: 1, change: 0.0, icon: "⚡" }, // Додаємо SPARK
];

export default function MarketPage() {
  const { user, updateProfile } = useAuth();
  const [mode, setMode] = useState<'buy' | 'sell'>('buy');
  const [amount, setAmount] = useState("");
  const SPARK_TO_USDT = 1; // 1 SPARK = 1 USDT
  const [showSparkModal, setShowSparkModal] = useState(false);

  const handleExchange = async () => {
    const value = parseFloat(amount);
    if (!user || isNaN(value) || value <= 0) return;
    if (mode === 'buy') {
      if (user.balance.usdt < value * SPARK_TO_USDT) {
        alert("Недостатньо USDT для купівлі!");
        return;
      }
      const newSpark = +(user.balance.spark + value).toFixed(3);
      const newUsdt = +(user.balance.usdt - value * SPARK_TO_USDT).toFixed(2);
      await updateProfile({ balance: { ...user.balance, spark: newSpark, usdt: newUsdt } });
    } else {
      if (user.balance.spark < value) {
        alert("Недостатньо SPARK для продажу!");
        return;
      }
      const newSpark = +(user.balance.spark - value).toFixed(3);
      const newUsdt = +(user.balance.usdt + value * SPARK_TO_USDT).toFixed(2);
      await updateProfile({ balance: { ...user.balance, spark: newSpark, usdt: newUsdt } });
    }
    setAmount("");
  };

  return (
    <main className="min-h-screen">
      <Header onOpenAuth={() => {}} />
      <div className="max-w-3xl mx-auto pt-24 p-6">
        <div className="mb-8 flex items-center space-x-4">
          <span className="text-4xl">💹</span>
          <div>
            <h1 className="text-3xl font-bold text-white mb-1">Market</h1>
            <p className="text-gray-400">
              Track top cryptocurrencies and trade instantly
            </p>
          </div>
        </div>
        {/* Видалено стару форму купівлі/продажу SPARK */}
        <div className="space-y-4">
          {demoCoins.map((coin) => (
            <div
              key={coin.symbol}
              className="bg-white/5 rounded-xl p-6 flex items-center justify-between shadow cursor-pointer hover:bg-white/10 transition"
              onClick={() => {
                if (coin.symbol !== "SPARK") {
                  window.location.href = `/market/${coin.symbol.toLowerCase()}`;
                }
              }}
            >
              <div className="flex items-center space-x-4">
                <span className="text-3xl">{coin.icon}</span>
                <div>
                  <div className="text-lg font-bold text-white">{coin.name}</div>
                  <div className="text-gray-400 text-sm">{coin.symbol}</div>
                </div>
              </div>
              <div className="flex flex-col items-end">
                <div className="text-xl font-bold text-white">${coin.price.toLocaleString()}</div>
                <div className={
                  coin.change > 0
                    ? "text-green-400 font-bold"
                    : coin.change < 0
                    ? "text-red-400 font-bold"
                    : "text-gray-400 font-bold"
                }>
                  {coin.change > 0 ? "+" : ""}{coin.change}%
                </div>
                {coin.symbol === "SPARK" && (
                  <button
                    onClick={e => { e.stopPropagation(); setShowSparkModal(true); }}
                    className="mt-2 spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200"
                  >
                    Buy/Sell
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
        {/* Модальне вікно для обміну SPARK */}
        {showSparkModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
            <div className="bg-gray-900 rounded-xl p-8 max-w-xs w-full flex flex-col items-center relative">
              <button
                onClick={() => setShowSparkModal(false)}
                className="absolute top-2 right-2 text-gray-400 hover:text-white text-2xl"
                title="Закрити"
              >
                ×
              </button>
              <div className="flex space-x-2 mb-4">
                <button
                  onClick={() => setMode('buy')}
                  className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === 'buy' ? 'spark-gradient text-white' : 'bg-white/10 text-gray-300 hover:bg-white/20'}`}
                >Buy SPARK</button>
                <button
                  onClick={() => setMode('sell')}
                  className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === 'sell' ? 'spark-gradient text-white' : 'bg-white/10 text-gray-300 hover:bg-white/20'}`}
                >Sell SPARK</button>
              </div>
              <input
                type="number"
                min="0"
                step="0.001"
                value={amount}
                onChange={e => setAmount(e.target.value)}
                className="w-full mb-2 px-3 py-2 rounded bg-black text-white border border-purple-400"
                placeholder={mode === 'buy' ? 'How much SPARK to buy?' : 'How much SPARK to sell?'}
                disabled={!user}
              />
              <button
                onClick={async () => { await handleExchange(); setShowSparkModal(false); }}
                disabled={!user || !amount}
                className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-60"
              >
                {mode === 'buy' ? 'Buy' : 'Sell'}
              </button>
              <div className="text-xs text-gray-400 mt-2">
                Rate: 1 SPARK = {SPARK_TO_USDT} USDT
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
