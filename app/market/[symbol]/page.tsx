"use client";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { useState, useEffect } from "react";
import { coinService } from "@/lib/coins";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

const demoCoins = [
  {
    symbol: "BTC",
    name: "Bitcoin",
    price: 67000,
    change: 2.1,
    icon: "🟠",
    description:
      "Bitcoin is the first and most popular cryptocurrency. It enables peer-to-peer transactions on a decentralized network. Founded by Satoshi Nakamoto in 2009, Bitcoin is often called digital gold.",
    marketCap: "$1.3T",
    volume: "$35B",
    supply: "19,700,000 BTC",
    website: "https://bitcoin.org",
  },
  {
    symbol: "ETH",
    name: "Ethereum",
    price: 3500,
    change: -1.3,
    icon: "🟣",
    description:
      "Ethereum is a decentralized platform for smart contracts and decentralized applications (dApps). It introduced the concept of programmable blockchain.",
    marketCap: "$420B",
    volume: "$18B",
    supply: "120,000,000 ETH",
    website: "https://ethereum.org",
  },
  {
    symbol: "USDT",
    name: "Tether",
    price: 1,
    change: 0.0,
    icon: "🟢",
    description:
      "Tether (USDT) is a stablecoin pegged to the US dollar. It is widely used for trading and as a store of value in the crypto ecosystem.",
    marketCap: "$110B",
    volume: "$50B",
    supply: "110,000,000,000 USDT",
    website: "https://tether.to",
  },
  {
    symbol: "SPARK",
    name: "Spark",
    price: 1,
    change: 0.0,
    icon: "⚡",
    description:
      "Spark is the native token of the Spark platform. You can mine, buy, or sell it. It powers all platform features and rewards.",
    marketCap: "$10M",
    volume: "$1M",
    supply: "10,000,000 SPARK",
    website: "https://spark.exchange",
  },
];

export default function CoinMarketPage() {
  const { symbol } = useParams();
  const router = useRouter();
  const { user, updateProfile } = useAuth();
  const [coin, setCoin] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [mode, setMode] = useState<"buy" | "sell">("buy");
  const [amount, setAmount] = useState("");
  const [success, setSuccess] = useState("");
  const SPARK_TO_USDT = 1;

  useEffect(() => {
    const s = String(symbol).toUpperCase();
    const demo = demoCoins.find((c) => c.symbol.toUpperCase() === s);
    if (demo) {
      setCoin(demo);
      setLoading(false);
    } else {
      (async () => {
        const coins = await coinService.getCoins();
        const found = coins.find((c: any) => c.symbol.toUpperCase() === s);
        setCoin(found || null);
        setLoading(false);
      })();
    }
  }, [symbol]);

  if (loading) {
    return (
      <main
        className="min-h-screen flex items-center justify-center"
      >
        <div className="text-white text-xl">
          Loading...
        </div>
      </main>
    );
  }

  if (!coin) {
    return (
      <main className="min-h-screen">
        <div
          className="max-w-2xl mx-auto pt-32 p-6 text-center text-white"
        >
          <h1 className="text-3xl font-bold mb-4">
            Coin not found
          </h1>
          <button
            onClick={() => router.push("/market")}
            className="mt-4 px-6 py-2 rounded bg-purple-600 text-white font-bold"
          >
            Back to Market
          </button>
        </div>
      </main>
    );
  }

  const isSpark = coin.symbol === "SPARK";
  const buyLabel = `Buy ${coin.symbol}`;
  const sellLabel = `Sell ${coin.symbol}`;
  const inputPlaceholder =
    mode === "buy"
      ? `How much ${coin.symbol} to buy?`
      : `How much ${coin.symbol} to sell?`;
  const actionLabel = mode === "buy" ? "Buy" : "Sell";
  const rateLabel = isSpark
    ? `Rate: 1 SPARK = 1 USDT`
    : `Rate: 1 ${coin.symbol} = $${coin.price}`;

  const handleExchange = async () => {
    const value = parseFloat(amount);
    if (!user || isNaN(value) || value <= 0) return;
    setSuccess("");
    if (isSpark) {
      if (mode === "buy") {
        console.log("[SPARK BUY] before:", user.balance);
        if ((user.balance.usdt ?? 0) < value * SPARK_TO_USDT) {
          alert("Not enough USDT to buy!");
          return;
        }
        const newSpark = +((user.balance.spark ?? 0) + value).toFixed(3);
        const newUsdt = +(
          (user.balance.usdt ?? 0) -
          value * SPARK_TO_USDT
        ).toFixed(2);
        console.log("[SPARK BUY] after:", {
          ...user.balance,
          spark: newSpark,
          usdt: newUsdt,
        });
        await updateProfile({
          balance: { ...user.balance, spark: newSpark, usdt: newUsdt },
        });
        setSuccess(`You bought ${value} SPARK!`);
      } else {
        if ((user.balance.spark ?? 0) < value) {
          alert("Not enough SPARK to sell!");
          return;
        }
        const newSpark = +((user.balance.spark ?? 0) - value).toFixed(3);
        const newUsdt = +(
          (user.balance.usdt ?? 0) +
          value * SPARK_TO_USDT
        ).toFixed(2);
        await updateProfile({
          balance: { ...user.balance, spark: newSpark, usdt: newUsdt },
        });
        setSuccess(`You sold ${value} SPARK!`);
      }
    } else {
      const coinKey = coin.symbol.toLowerCase();
      const currentCoin = user.balance[coinKey] || 0;
      if (mode === "buy") {
        if (user.balance.usdt < value * coin.price) {
          alert("Not enough USDT to buy!");
          return;
        }
        const newCoin = +(currentCoin + value).toFixed(6);
        const newUsdt = +(user.balance.usdt - value * coin.price).toFixed(2);
        await updateProfile({
          balance: { ...user.balance, [coinKey]: newCoin, usdt: newUsdt },
        });
        setSuccess(`You bought ${value} ${coin.symbol}!`);
      } else {
        if (currentCoin < value) {
          alert(`Not enough ${coin.symbol} to sell!`);
          return;
        }
        const newCoin = +(currentCoin - value).toFixed(6);
        const newUsdt = +(user.balance.usdt + value * coin.price).toFixed(2);
        await updateProfile({
          balance: { ...user.balance, [coinKey]: newCoin, usdt: newUsdt },
        });
        setSuccess(`You sold ${value} ${coin.symbol}!`);
      }
    }
    setAmount("");
  };

  // User balances
  const coinKey = coin.symbol.toLowerCase();
  const userCoinBalance = user?.balance?.[coinKey] ?? 0;
  const userUsdtBalance = user?.balance?.usdt ?? 0;
  const userSparkBalance = user?.balance?.spark ?? 0;

  return (
    <main className="min-h-screen relative">
      <PurpleSpaceBackground />
      <div className="max-w-3xl mx-auto pt-20 p-6">
        {/* Top Info */}
        <div
          className="flex flex-col md:flex-row md:items-center md:space-x-8 mb-8"
        >
          <div
            className="flex items-center space-x-6 mb-6 md:mb-0"
          >
            <span className="text-6xl">
              {coin.icon}
            </span>
            <div>
              <h1
                className="text-4xl font-bold text-white mb-1"
              >
                {coin.name}{" "}
                <span className="text-gray-400">
                  ({coin.symbol})
                </span>
              </h1>
              <div className="text-gray-300 text-lg mb-2">
                {coin.description}
              </div>
              <div
                className="flex space-x-4 text-sm text-gray-400"
              >
                <span>
                  <b>Market Cap:</b> {coin.marketCap}
                </span>
                <span>
                  <b>Volume:</b> {coin.volume}
                </span>
                <span>
                  <b>Supply:</b> {coin.supply}
                </span>
              </div>
              <div className="mt-2">
                <a
                  href={coin.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-purple-400 underline text-sm"
                >
                  Official Website
                </a>
              </div>
            </div>
          </div>
          <div className="flex flex-col items-end">
            <div className="text-3xl font-bold text-white">
              ${coin.price.toLocaleString()}
            </div>
            <div
              className={
                coin.change > 0
                  ? "text-green-400 font-bold"
                  : coin.change < 0
                    ? "text-red-400 font-bold"
                    : "text-gray-400 font-bold"
              }
            >
              {coin.change > 0 ? "+" : ""}
              {coin.change}%
            </div>
          </div>
        </div>
        {/* Buy/Sell Card */}
        <div
          className="bg-white/10 rounded-xl p-8 flex flex-col items-center max-w-md w-full mx-auto shadow-lg"
        >
          <div className="flex space-x-2 mb-4">
            <button
              onClick={() => setMode("buy")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === "buy" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
            >
              {buyLabel}
            </button>
            <button
              onClick={() => setMode("sell")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${mode === "sell" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
            >
              {sellLabel}
            </button>
          </div>
          <div
            className="flex justify-between w-full mb-2 text-sm text-gray-400"
          >
            <span>
              Your {coin.symbol} balance:{" "}
              <b className="text-white">
                {userCoinBalance}
              </b>
            </span>
            <span>
              Your USDT balance:{" "}
              <b className="text-white">
                {userUsdtBalance}
              </b>
            </span>
          </div>
          {isSpark && (
            <div
              className="w-full mb-2 text-sm text-gray-400 text-right"
            >
              <span>
                Your SPARK balance:{" "}
                <b className="text-white">
                  {userSparkBalance}
                </b>
              </span>
            </div>
          )}
          <input
            type="number"
            min="0"
            step="0.001"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className="w-full mb-2 px-3 py-2 rounded bg-black text-white border border-purple-400"
            placeholder={inputPlaceholder}
            disabled={!user}
          />

          <button
            onClick={handleExchange}
            disabled={!user || !amount}
            className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-60"
          >
            {actionLabel}
          </button>
          <div className="text-xs text-gray-400 mt-2">
            {rateLabel}
          </div>
          {success && (
            <div className="text-green-400 mt-2 font-bold">
              {success}
            </div>
          )}
        </div>
        {/* Price Chart Placeholder */}
        <div
          className="mt-12 bg-white/5 rounded-xl p-8 flex flex-col items-center max-w-2xl w-full mx-auto"
        >
          <div
            className="text-lg text-gray-300 mb-2 font-bold"
          >
            Price Chart (Demo)
          </div>
          <div
            className="w-full h-32 bg-gradient-to-r from-purple-400/30 to-black/30 rounded-lg flex items-end"
          >
            <div
              className="w-full h-2 bg-purple-400 rounded-b-lg animate-pulse"
            />
          </div>
          <div className="text-xs text-gray-500 mt-2">
            (Real chart integration coming soon)
          </div>
        </div>
      </div>
    </main>
  );
}
