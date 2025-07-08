"use client";
import Header from "@/components/Header";

const demoCoins = [
  { symbol: "BTC", name: "Bitcoin", price: 67000, change: 2.1, icon: "🟠" },
  { symbol: "ETH", name: "Ethereum", price: 3500, change: -1.3, icon: "🟣" },
  { symbol: "USDT", name: "Tether", price: 1, change: 0.0, icon: "🟢" },
];

export default function MarketPage() {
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
        <div className="space-y-4">
          {demoCoins.map((coin) => (
            <div
              key={coin.symbol}
              className="flex flex-col sm:flex-row sm:items-center justify-between glass-effect rounded-2xl p-6 shadow-lg hover:shadow-2xl transition group space-y-4 sm:space-y-0 sm:space-x-4"
            >
              <div className="flex items-center space-x-4 min-w-[180px]">
                <span className="text-3xl">{coin.icon}</span>
                <div>
                  <div className="text-xl font-bold text-white">
                    {coin.symbol}
                  </div>
                  <div className="text-gray-400 text-sm">{coin.name}</div>
                </div>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-8 w-full sm:w-auto">
                <div className="text-lg font-mono text-white whitespace-nowrap">
                  ${coin.price.toLocaleString()}
                </div>
                <div
                  className={`mt-2 sm:mt-0 px-3 py-1 rounded-full text-sm font-semibold ${coin.change > 0 ? "bg-green-900 text-green-400" : coin.change < 0 ? "bg-red-900 text-red-400" : "bg-gray-700 text-gray-300"}`}
                >
                  {coin.change > 0 ? "+" : ""}
                  {coin.change}%
                </div>
                <button className="mt-4 sm:mt-0 spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 text-sm shadow group-hover:scale-105 group-hover:shadow-xl">
                  Buy/Sell
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </main>
  );
}
