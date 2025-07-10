"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { coinService } from "@/lib/coins";
import LoadingSpinner from "@/components/LoadingSpinner";

export default function PortfolioPage() {
  const { user } = useAuth();
  const [coins, setCoins] = useState<any[]>([]);

  useEffect(() => {
    (async () => {
      const data = await coinService.getCoins();
      setCoins(data);
    })();
  }, []);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner />;
  }

  // Баланси користувача для всіх монет
  const getBalance = (symbol: string) => {
    if (!user || !user.balance) return 0;
    return user.balance[symbol.toLowerCase()] ?? 0;
  };

  // Функція для отримання ціни монети (з бази або зі статичних)
  const getPrice = (symbol: string) => {
    const dbCoin = coins.find(c => c.symbol === symbol);
    if (dbCoin && typeof dbCoin.price === 'number' && !isNaN(dbCoin.price) && dbCoin.price !== 0) return dbCoin.price;
    const staticCoin = staticCoins.find(c => c.symbol === symbol);
    return staticCoin ? staticCoin.price : 0;
  };

  // Статичні монети, які завжди мають бути у портфоліо
  const staticCoins = [
    { symbol: "SPARK", name: "Spark", price: 1, icon: "⚡" },
    { symbol: "USDT", name: "Tether", price: 1, icon: "🟢" },
    { symbol: "BTC", name: "Bitcoin", price: 65000, icon: "🟠" },
    { symbol: "ETH", name: "Ethereum", price: 3500, icon: "🟣" },
  ];

  // Обʼєднуємо статичні монети з монетами з бази (без дублікатів)
  const allCoins = [
    ...staticCoins,
    ...coins.filter(c => !staticCoins.some(s => s.symbol === c.symbol)),
  ];

  // Підрахунок загальної вартості портфеля
  const totalUSD = allCoins.reduce((sum, coin) => {
    const bal = getBalance(coin.symbol);
    const price = getPrice(coin.symbol);
    return sum + (bal * price);
  }, 0);

  return (
    <main className="min-h-screen flex flex-col items-center justify-start bg-black text-white pt-24 px-4">
      <h1 className="text-3xl font-bold mb-8 tracking-tight">Portfolio</h1>
      <div className="w-full max-w-2xl grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        {allCoins.map(coin => (
          <div key={coin.symbol} className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center">
            <span className="text-gray-400 text-sm mb-2">{coin.symbol}</span>
            <span className="text-2xl font-bold text-white mb-1">{getBalance(coin.symbol)}</span>
            <span className="text-purple-400 font-semibold">{getPrice(coin.symbol) ? `$${(getBalance(coin.symbol) * getPrice(coin.symbol)).toLocaleString()}` : '-'}</span>
          </div>
        ))}
      </div>
      <div className="w-full max-w-2xl bg-white/10 rounded-xl p-8 shadow-xl border border-white/10 flex flex-col items-center">
        <span className="text-gray-300 text-lg mb-2">Total Portfolio Value</span>
        <span className="text-3xl font-extrabold text-purple-400 drop-shadow">${totalUSD.toLocaleString(undefined, {maximumFractionDigits:2})}</span>
      </div>
    </main>
  );
} 