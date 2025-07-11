"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { coinService } from "@/lib/coins";
import { useRouter } from "next/navigation";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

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
        ...data.filter((c) => !staticCoins.some((s) => s.symbol === c.symbol)),
      ];

      setCoins(all);
    })();
  }, []);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner data-oid="58kvtj_" />;
  }

  const handleDeposit = async () => {
    setSuccess("");
    if (!user || !amount || isNaN(Number(amount)) || Number(amount) <= 0)
      return;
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
    <main
      className="min-h-screen relative flex flex-col items-center justify-start bg-black text-white pt-24 px-4"
      data-oid="dc:fcij"
    >
      <PurpleSpaceBackground data-oid="8fk5r0z" />
      <h1 className="text-3xl font-bold mb-8 tracking-tight" data-oid="1ha.ejx">
        Deposit
      </h1>
      <div
        className="w-full max-w-md bg-white/10 rounded-xl p-8 shadow-xl border border-white/10 flex flex-col items-center"
        data-oid="p84kdil"
      >
        <label className="w-full mb-4" data-oid="89vfnq-">
          <span className="block mb-1 text-gray-300" data-oid="1n5ai6o">
            Select currency
          </span>
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
            className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400"
            data-oid="mfvofun"
          >
            {coins.map((coin) => (
              <option key={coin.symbol} value={coin.symbol} data-oid="2vb06ec">
                {coin.icon ? `${coin.icon} ` : ""}
                {coin.symbol} - {coin.name}
              </option>
            ))}
          </select>
        </label>
        <label className="w-full mb-4" data-oid="mpj_kp9">
          <span className="block mb-1 text-gray-300" data-oid="32bq3x3">
            Amount
          </span>
          <input
            type="number"
            min="0"
            step="any"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400"
            placeholder="Enter amount"
            data-oid="4y8e6q."
          />
        </label>
        <label className="w-full mb-4" data-oid="8_5plhp">
          <span className="block mb-1 text-gray-300" data-oid="b_wm7hy">
            Deposit method
          </span>
          <select
            value={method}
            onChange={(e) => setMethod(e.target.value)}
            className="w-full rounded px-3 py-2 bg-black text-white border border-purple-400"
            data-oid="vs3wtxp"
          >
            <option value="card" data-oid="pej:g4b">
              Bank Card
            </option>
            <option value="crypto" data-oid="6k-3n3x">
              Crypto Wallet
            </option>
            <option value="other" data-oid="z7ykzir">
              Other
            </option>
          </select>
        </label>
        <button
          onClick={handleDeposit}
          disabled={loading || !amount}
          className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 disabled:opacity-60 w-full mb-2"
          data-oid="24jdg:m"
        >
          {loading ? "Processing..." : "Deposit"}
        </button>
        {success && (
          <div className="text-green-400 mt-2" data-oid="8zk0sq:">
            {success}
          </div>
        )}
        <button
          onClick={() => router.push("/portfolio")}
          className="mt-4 text-purple-400 underline"
          data-oid="mueo4ep"
        >
          Back to Portfolio
        </button>
      </div>
    </main>
  );
}
