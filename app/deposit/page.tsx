"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { coinService } from "@/lib/coins";
import { useRouter } from "next/navigation";
import LoadingSpinner from "@/components/LoadingSpinner";

const staticCoins = [
  { symbol: "SPARK", name: "Spark", icon: "⚡" },
  { symbol: "USDT", name: "Tether", icon: "🟢" },
  { symbol: "BTC", name: "Bitcoin", icon: "🟠" },
  { symbol: "ETH", name: "Ethereum", icon: "🟣" },
];

export default function DepositPage() {
  const { user, updateProfile } = useAuth();
  const [coins, setCoins] = useState<any[]>([]);
  const [selected, setSelected] = useState("USDT");
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("card");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState("");
  const router = useRouter();

  useEffect(() => {
    (async () => {
      const data = await coinService.getCoins();
      const all = [
        ...staticCoins,
        ...data.filter(c => !staticCoins.some(s => s.symbol === c.symbol)),
      ];
      setCoins(all);
    })();
  }, []);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner />;
  }

  const handleDeposit = async () => {
    setSuccess("");
    if (!user || !amount || isNaN(Number(amount)) || Number(amount) <= 0) return;
    setLoading(true);
    const symbol = selected.toLowerCase();
    const prev = user.balance?.[symbol] ?? 0;
    const newBal = +(prev + Number(amount));
    await updateProfile({ balance: { ...user.balance, [symbol]: newBal } });
    setLoading(false);
    setSuccess(`Successfully deposited ${amount} ${selected}!`);
    setAmount("");
  };

  return (
    <main className="min-h-screen flex flex-col items-center justify-start bg-black text-white pt-24 px-4">
      <h1 className="text-3xl font-bold mb-8 tracking-tight">Deposit</h1>
      <div className="w-full max-w-md bg-white/10 rounded-xl p-8 shadow-xl border border-white/10 flex flex-col items-center">
        <label className="w-full mb-4">
          <span className="block mb-1 text-gray-300">Select currency</span>
          <select value={selected} onChange={e => setSelected(e.target.value)} className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400">
            {coins.map(coin => (
              <option key={coin.symbol} value={coin.symbol}>{coin.icon ? `${coin.icon} ` : ""}{coin.symbol} - {coin.name}</option>
            ))}
          </select>
        </label>
        <label className="w-full mb-4">
          <span className="block mb-1 text-gray-300">Amount</span>
          <input type="number" min="0" step="any" value={amount} onChange={e => setAmount(e.target.value)} className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400" placeholder="Enter amount" />
        </label>
        <label className="w-full mb-4">
          <span className="block mb-1 text-gray-300">Deposit method</span>
          <select value={method} onChange={e => setMethod(e.target.value)} className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400">
            <option value="card">Bank Card</option>
            <option value="crypto">Crypto Wallet</option>
            <option value="other">Other</option>
          </select>
        </label>
        <button onClick={handleDeposit} disabled={loading || !amount} className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-60 w-full mb-2">
          {loading ? "Processing..." : "Deposit"}
        </button>
        {success && <div className="text-green-400 mt-2">{success}</div>}
        <button onClick={() => router.push("/portfolio")} className="mt-4 text-purple-400 underline">Back to Portfolio</button>
      </div>
    </main>
  );
} 