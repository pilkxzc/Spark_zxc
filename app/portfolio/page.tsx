"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { coinService } from "@/lib/coins";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";
import { X } from "lucide-react";

export default function PortfolioPage() {
  const { user } = useAuth();
  const [coins, setCoins] = useState<any[]>([]);
  const [showFull, setShowFull] = useState<{ [key: string]: boolean }>({});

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
    const dbCoin = coins.find((c) => c.symbol === symbol);
    if (
      dbCoin &&
      typeof dbCoin.price === "number" &&
      !isNaN(dbCoin.price) &&
      dbCoin.price !== 0
    )
      return dbCoin.price;
    const staticCoin = staticCoins.find((c) => c.symbol === symbol);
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
    ...coins.filter((c) => !staticCoins.some((s) => s.symbol === c.symbol)),
  ];

  // Підрахунок загальної вартості портфеля
  const totalUSD = allCoins.reduce((sum, coin) => {
    const bal = getBalance(coin.symbol);
    const price = getPrice(coin.symbol);
    return sum + bal * price;
  }, 0);

  // Категорії для вкладок
  const categories = [
    { key: "all", label: "All Assets", filter: () => true },
    {
      key: "stable",
      label: "Stablecoins",
      filter: (c: any) => ["USDT"].includes(c.symbol),
    },
    {
      key: "crypto",
      label: "Crypto",
      filter: (c: any) => ["BTC", "ETH", "SPARK"].includes(c.symbol),
    },
  ];

  const [activeTab, setActiveTab] = useState<string>("all");
  const [closedTabs, setClosedTabs] = useState<string[]>([]);
  const [tabHover, setTabHover] = useState<string | null>(null);
  const [tabContentHover, setTabContentHover] = useState(false);

  const visibleTabs = categories.filter((cat) => !closedTabs.includes(cat.key));
  const currentTab =
    visibleTabs.find((cat) => cat.key === (tabHover || activeTab)) ||
    visibleTabs[0];

  return (
    <main className="min-h-screen relative flex flex-col items-center justify-start bg-black text-white pt-24 px-4">
      <PurpleSpaceBackground />
      <h1 className="text-3xl font-bold mb-8 tracking-tight">Portfolio</h1>
      {/* Tabs */}
      <div className="flex space-x-2 mb-6 select-none">
        {visibleTabs.map((tab) => (
          <div
            key={tab.key}
            className={`relative group px-5 py-2 rounded-xl font-semibold cursor-pointer transition-all duration-200 border-2 ${(tabHover || activeTab) === tab.key ? "bg-purple-800/80 border-purple-400 text-white shadow-lg scale-105 z-10" : "bg-black/40 border-purple-700/30 text-purple-200 hover:bg-purple-900/40"} flex items-center`}
            onMouseEnter={() => setTabHover(tab.key)}
            onMouseLeave={() => setTabHover(null)}
            onClick={() => setActiveTab(tab.key)}
          >
            <span>{tab.label}</span>
            {visibleTabs.length > 1 && (
              <button
                className="ml-2 p-1 rounded hover:bg-purple-900/40 transition"
                onClick={(e) => {
                  e.stopPropagation();
                  setClosedTabs((tabs) => [...tabs, tab.key]);
                  if (activeTab === tab.key)
                    setActiveTab(
                      visibleTabs.find((t) => t.key !== tab.key)?.key || "all",
                    );
                }}
                title="Close tab"
              >
                <X className="w-4 h-4 text-purple-300" />
              </button>
            )}
          </div>
        ))}
      </div>
      {/* Tab Content (coins) */}
      <div
        className="w-full max-w-2xl grid grid-cols-1 md:grid-cols-4 gap-6 mb-8"
        onMouseEnter={() => setTabContentHover(true)}
        onMouseLeave={() => setTabContentHover(false)}
        style={{ zIndex: 20 }}
      >
        {allCoins.filter(currentTab.filter).map((coin) => {
          const fullBalance = getBalance(coin.symbol);
          const roundedBalance = Number(fullBalance).toFixed(4);
          const isTruncated = fullBalance.toString().length > 8;
          return (
            <div
              key={coin.symbol}
              className="bg-white/5 rounded-xl p-6 shadow-lg border border-white/10 flex flex-col items-center"
            >
              <span className="text-gray-400 text-sm mb-2">{coin.symbol}</span>
              <span
                className={`text-2xl font-bold mb-1 cursor-pointer select-none rounded-lg px-2 py-1 transition relative ${showFull[coin.symbol] ? "bg-black/80 text-white/80 font-extrabold opacity-80" : "bg-black/30 hover:bg-purple-900/30 text-white"}`}
                title={
                  showFull[coin.symbol] ? "" : "Click to show full balance"
                }
                onClick={() =>
                  setShowFull((s) => ({ ...s, [coin.symbol]: !s[coin.symbol] }))
                }
                style={{
                  letterSpacing: showFull[coin.symbol] ? "0.5px" : "normal",
                }}
              >
                {showFull[coin.symbol] ? (
                  fullBalance
                ) : (
                  <>
                    {roundedBalance}
                    {isTruncated && (
                      <span
                        className="text-purple-400 animate-pulse font-extrabold ml-0.5"
                        style={{
                          fontSize: "1.1em",
                          verticalAlign: "middle",
                          opacity: 0.85,
                        }}
                      >
                        …
                      </span>
                    )}
                  </>
                )}
              </span>
              <span className="text-purple-400 font-semibold">
                {getPrice(coin.symbol)
                  ? `$${(getBalance(coin.symbol) * getPrice(coin.symbol)).toLocaleString()}`
                  : "-"}
              </span>
              {isTruncated && !showFull[coin.symbol] && (
                <span className="text-xs text-purple-300 mt-1 animate-pulse">
                  Click to show full
                </span>
              )}
            </div>
          );
        })}
      </div>
      {/* Якщо всі вкладки закриті — кнопка відновити */}
      {visibleTabs.length === 0 && (
        <button
          className="mt-8 px-6 py-3 rounded-xl bg-purple-700 text-white font-bold shadow-lg"
          onClick={() => setClosedTabs([])}
        >
          Restore Tabs
        </button>
      )}
      <div className="w-full max-w-2xl bg-white/10 rounded-xl p-8 shadow-xl border border-white/10 flex flex-col items-center">
        <span className="text-gray-300 text-lg mb-2">
          Total Portfolio Value
        </span>
        <span className="text-3xl font-extrabold text-purple-400 drop-shadow">
          ${totalUSD.toLocaleString(undefined, { maximumFractionDigits: 2 })}
        </span>
      </div>
    </main>
  );
}
