"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { coinService } from "@/lib/coins";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

export default function MarketPage() {
  const { user, updateProfile } = useAuth();
  const [mode, setMode] = useState<"buy" | "sell">("buy");
  const [tradeAmount, setTradeAmount] = useState("");
  const [coins, setCoins] = useState<any[]>([]);
  const SPARK_TO_USDT = 1; // 1 SPARK = 1 USDT
  const [showSparkModal, setShowSparkModal] = useState(false);

  // Статичні монети, які завжди мають бути у маркеті
  const staticCoins = [
    { symbol: "SPARK", name: "Spark", price: 1, change: 0, icon: "⚡" },
    { symbol: "USDT", name: "Tether", price: 1, change: 0, icon: "🟢" },
    { symbol: "BTC", name: "Bitcoin", price: 65000, change: 0, icon: "🟠" },
    { symbol: "ETH", name: "Ethereum", price: 3500, change: 0, icon: "🟣" },
  ];

  useEffect(() => {
    (async () => {
      const data = await coinService.getCoins();
      // Фільтруємо, щоб не дублювати стандартні монети
      const filtered = data.filter(
        (c: any) => !staticCoins.some((s) => s.symbol === c.symbol),
      );
      setCoins([...staticCoins, ...filtered]);
    })();
  }, []);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner data-oid="h5oy1ox" />;
  }

  const handleExchange = async () => {
    const value = parseFloat(tradeAmount);
    if (!user || isNaN(value) || value <= 0) return;
    if (mode === "buy") {
      if (user.balance.usdt < value * SPARK_TO_USDT) {
        alert("Недостатньо USDT для купівлі!");
        return;
      }
      const newSpark = +(user.balance.spark + value).toFixed(3);
      const newUsdt = +(user.balance.usdt - value * SPARK_TO_USDT).toFixed(2);
      await updateProfile({
        balance: { ...user.balance, spark: newSpark, usdt: newUsdt },
      });
    } else {
      if (user.balance.spark < value) {
        alert("Недостатньо SPARK для продажу!");
        return;
      }
      const newSpark = +(user.balance.spark - value).toFixed(3);
      const newUsdt = +(user.balance.usdt + value * SPARK_TO_USDT).toFixed(2);
      await updateProfile({
        balance: { ...user.balance, spark: newSpark, usdt: newUsdt },
      });
    }
    setTradeAmount("");
  };

  return (
    <main className="min-h-screen relative" data-oid="9lm8l7k">
      <PurpleSpaceBackground data-oid="2e2.qgv" />
      <div className="max-w-3xl mx-auto pt-24 p-6" data-oid="cm-cfy1">
        <div className="mb-8 flex items-center space-x-4" data-oid="xcrmfhc">
          <span className="text-4xl" data-oid="0fnwoya">
            💹
          </span>
          <div data-oid="rb77ew:">
            <h1
              className="text-3xl font-bold text-white mb-1"
              data-oid="fbjt9x9"
            >
              Market
            </h1>
            <p className="text-gray-400" data-oid="7fg4h8_">
              Track top cryptocurrencies and trade instantly
            </p>
          </div>
        </div>
        {/* Видалено стару форму купівлі/продажу SPARK */}
        <div className="space-y-4" data-oid="0yo0-ct">
          {coins.map((coin) => {
            // Для стандартних монет coinAmount беремо з user.balance
            let coinAmount = undefined;
            if (user && user.balance) {
              if (coin.symbol === "SPARK") coinAmount = user.balance.spark ?? 0;
              if (coin.symbol === "USDT") coinAmount = user.balance.usdt ?? 0;
              if (coin.symbol === "BTC") coinAmount = user.balance.btc ?? 0;
              if (coin.symbol === "ETH") coinAmount = user.balance.eth ?? 0;
            }
            return (
              <div
                key={coin.symbol}
                className="bg-white/5 rounded-xl p-6 flex items-center justify-between shadow cursor-pointer hover:bg-white/10 transition"
                onClick={() => {
                  if (coin.symbol === "SPARK") {
                    setShowSparkModal(true);
                  } else {
                    window.location.href = `/market/${coin.symbol.toLowerCase()}`;
                  }
                }}
                data-oid="m00_9ag"
              >
                <div className="flex items-center space-x-4" data-oid="4.l1jqy">
                  {coin.logo_url ? (
                    <img
                      src={coin.logo_url}
                      alt={coin.symbol}
                      className="w-8 h-8 rounded-full object-cover border inline-block align-middle"
                      data-oid="r_px._e"
                    />
                  ) : (
                    <span className="text-3xl" data-oid="6mm6v2m">
                      {coin.icon || "🪙"}
                    </span>
                  )}
                  <div data-oid="2b.onvn">
                    <div
                      className="text-lg font-bold text-white"
                      data-oid="vf300ob"
                    >
                      {coin.name}
                    </div>
                    <div className="text-gray-400 text-sm" data-oid="jh9zt9_">
                      {coin.symbol}
                    </div>
                  </div>
                </div>
                <div className="flex flex-col items-end" data-oid="xqx9c.p">
                  <div
                    className="text-xl font-bold text-white"
                    data-oid="ao-9vga"
                  >
                    {coin.price ? `$${coin.price}` : "-"}
                  </div>
                  <div
                    className={
                      coin.change > 0
                        ? "text-green-400 font-bold"
                        : coin.change < 0
                          ? "text-red-400 font-bold"
                          : "text-gray-400 font-bold"
                    }
                    data-oid="rmdo171"
                  >
                    {coin.change > 0 ? "+" : ""}
                    {coin.change ?? 0}%
                  </div>
                  {/* Відображення кількості та вартості для стандартних монет */}
                  {coinAmount !== undefined && (
                    <>
                      <div
                        className="text-purple-300 text-sm mt-2"
                        data-oid="mag-q.e"
                      >
                        {coinAmount} {coin.symbol}
                      </div>
                      <div
                        className="text-green-300 text-sm"
                        data-oid="pf2nh2_"
                      >
                        ${(coinAmount * coin.price).toLocaleString()}
                      </div>
                    </>
                  )}
                  {coin.symbol === "SPARK" && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setShowSparkModal(true);
                      }}
                      className="mt-2 spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200"
                      data-oid="82jxjtr"
                    >
                      Buy/Sell
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
        {/* Модальне вікно для обміну SPARK */}
        {showSparkModal && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
            data-oid="0dhnesz"
          >
            <div
              className="bg-gray-900 rounded-xl p-8 max-w-xs w-full flex flex-col items-center relative"
              data-oid="-ooxsf."
            >
              <button
                onClick={() => setShowSparkModal(false)}
                className="absolute top-2 right-2 text-gray-400 hover:text-white text-2xl"
                title="Закрити"
                data-oid=":gizb08"
              >
                ×
              </button>
              <div className="flex space-x-2 mb-4" data-oid=":3imwq7">
                <button
                  onClick={() => setMode("buy")}
                  className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === "buy" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
                  data-oid="2nlggo."
                >
                  Buy SPARK
                </button>
                <button
                  onClick={() => setMode("sell")}
                  className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === "sell" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
                  data-oid="7hdd:8."
                >
                  Sell SPARK
                </button>
              </div>
              <input
                type="number"
                min="0"
                step="0.001"
                value={tradeAmount}
                onChange={(e) => setTradeAmount(e.target.value)}
                className="w-full mb-2 px-3 py-2 rounded bg-black text-white border border-purple-400"
                placeholder={
                  mode === "buy"
                    ? "How much SPARK to buy?"
                    : "How much SPARK to sell?"
                }
                disabled={!user}
                data-oid="xeui3ow"
              />

              <button
                onClick={async () => {
                  await handleExchange();
                  setShowSparkModal(false);
                }}
                disabled={!user || !tradeAmount}
                className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-60"
                data-oid="vpac_.m"
              >
                {mode === "buy" ? "Buy" : "Sell"}
              </button>
              <div className="text-xs text-gray-400 mt-2" data-oid="-hlr-ya">
                Rate: 1 SPARK = {SPARK_TO_USDT} USDT
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
