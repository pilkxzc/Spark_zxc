"use client";
import { useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

const coins = [
  { symbol: "BTCUSDT", name: "Bitcoin", icon: "🟠" },
  { symbol: "ETHUSDT", name: "Ethereum", icon: "🟣" },
  { symbol: "SOLUSDT", name: "Solana", icon: "🟩" },
];

const timeframes = [
  { label: "1m", value: "1" },
  { label: "5m", value: "5" },
  { label: "1h", value: "60" },
  { label: "1d", value: "D" },
];

export default function TradingPage() {
  const { user } = useAuth();
  const [selectedCoin, setSelectedCoin] = useState(coins[0].symbol);
  const [selectedTf, setSelectedTf] = useState(timeframes[2].value);
  const [amount, setAmount] = useState("");

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner />;
  }

  const selectedCoinObj = coins.find((c) => c.symbol === selectedCoin);

  return (
    <main className="min-h-screen relative">
      <PurpleSpaceBackground />
      <div className="h-24"></div>
      <div className="max-w-7xl mx-auto pt-[112px] p-0 sm:p-6">
        <div className="mb-8 flex items-center space-x-4 px-6">
          <span className="text-4xl">📈</span>
          <div>
            <h1 className="text-3xl font-bold text-white mb-1">Trading</h1>
            <p className="text-gray-400">
              Trade any available cryptocurrency with live charts and instant
              actions
            </p>
          </div>
        </div>
        <div className="relative w-full h-[70vh] min-h-[400px] rounded-2xl overflow-hidden shadow-2xl mt-12">
          {/* Chart Fullscreen */}
          <div className="w-full h-full">
            <iframe
              src={`https://s.tradingview.com/widgetembed/?symbol=BINANCE:${selectedCoin}&interval=${selectedTf}&theme=dark&style=1&locale=en&toolbar_bg=1a1b23&enable_publishing=false&hide_top_toolbar=true&hide_legend=true&save_image=false&studies=[]`}
              style={{ width: "100%", height: "100%", border: "none" }}
              allowFullScreen
              title="Trading Chart"
            />

            {/* Overlay Controls (only over chart) */}
            <div
              className="absolute top-0 left-0 w-full z-10 flex flex-col sm:flex-row sm:items-center sm:justify-between p-4 gap-4 bg-gradient-to-b from-black/60 via-black/30 to-transparent pointer-events-none"
              style={{ paddingTop: "2.5rem" }}
            >
              <div className="flex items-center space-x-4 pointer-events-auto">
                <div className="flex items-center bg-white/10 rounded-lg px-4 py-2 backdrop-blur-sm">
                  <span className="text-2xl mr-2">{selectedCoinObj?.icon}</span>
                  <select
                    value={selectedCoin}
                    onChange={(e) => setSelectedCoin(e.target.value)}
                    className="bg-transparent text-white font-bold text-lg focus:outline-none"
                  >
                    {coins.map((coin) => (
                      <option key={coin.symbol} value={coin.symbol}>
                        {coin.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="flex space-x-2 ml-2">
                  {timeframes.map((tf) => (
                    <button
                      key={tf.value}
                      onClick={() => setSelectedTf(tf.value)}
                      className={`px-4 py-2 rounded-lg font-medium text-sm transition-all duration-200 border border-white/20 backdrop-blur-sm ${selectedTf === tf.value ? "spark-gradient text-white shadow-lg" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
                    >
                      {tf.label}
                    </button>
                  ))}
                </div>
              </div>
              <div className="flex items-center space-x-2 pointer-events-auto">
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  placeholder="Amount"
                  className="bg-white/10 border border-white/20 rounded-lg px-4 py-2 text-white w-32 focus:outline-none backdrop-blur-sm"
                />

                <span className="text-gray-400 font-medium">
                  {selectedCoin.replace("USDT", "")}
                </span>
                <button className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-bold transition-all duration-200 text-base shadow-lg hover:scale-105 ml-4 backdrop-blur-sm opacity-90">
                  Buy
                </button>
                <button className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-bold transition-all duration-200 text-base shadow-lg hover:scale-105 backdrop-blur-sm opacity-90">
                  Sell
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
