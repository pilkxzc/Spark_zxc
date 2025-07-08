"use client";

import { useState } from "react";
import Header from "./Header";
import ProfileModal from "./ProfileModal";
import { useAuth } from "@/contexts/AuthContext";
import { TrendingUp, Wallet, Activity, Settings } from "lucide-react";

export default function Dashboard() {
  const { user } = useAuth();
  const [showProfile, setShowProfile] = useState(false);

  if (!user) return null;

  return (
    <div className="min-h-screen">
      <Header onOpenProfile={() => setShowProfile(true)} />

      <main className="pt-16 p-6">
        <div className="max-w-7xl mx-auto">
          {/* Welcome Section */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white mb-2">
              Вітаємо, {user.nickname || user.firstName}!
            </h1>
            <p className="text-gray-300">
              Керуйте своїми криптоактивами та торгуйте з впевненістю
            </p>
          </div>

          {/* Balance Cards */}
          <div className="grid md:grid-cols-3 gap-6 mb-8">
            <div className="glass-effect p-6 rounded-xl">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white">Bitcoin</h3>
                <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                  ₿
                </div>
              </div>
              <p className="text-2xl font-bold text-white">
                {user.balance.btc.toFixed(8)} BTC
              </p>
              <p className="text-gray-400 text-sm">
                ≈ ${(user.balance.btc * 45000).toLocaleString()}
              </p>
            </div>

            <div className="glass-effect p-6 rounded-xl">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white">Ethereum</h3>
                <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                  Ξ
                </div>
              </div>
              <p className="text-2xl font-bold text-white">
                {user.balance.eth.toFixed(6)} ETH
              </p>
              <p className="text-gray-400 text-sm">
                ≈ ${(user.balance.eth * 2500).toLocaleString()}
              </p>
            </div>

            <div className="glass-effect p-6 rounded-xl">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white">USDT</h3>
                <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                  $
                </div>
              </div>
              <p className="text-2xl font-bold text-white">
                {user.balance.usdt.toLocaleString()} USDT
              </p>
              <p className="text-gray-400 text-sm">
                ≈ ${user.balance.usdt.toLocaleString()}
              </p>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="grid md:grid-cols-4 gap-4 mb-8">
            <button className="glass-effect p-4 rounded-xl hover:bg-white hover:bg-opacity-10 transition-all">
              <TrendingUp className="w-8 h-8 text-spark-blue mx-auto mb-2" />

              <p className="text-white font-medium">Торгувати</p>
            </button>

            <button className="glass-effect p-4 rounded-xl hover:bg-white hover:bg-opacity-10 transition-all">
              <Wallet className="w-8 h-8 text-spark-blue mx-auto mb-2" />

              <p className="text-white font-medium">Гаманець</p>
            </button>

            <button className="glass-effect p-4 rounded-xl hover:bg-white hover:bg-opacity-10 transition-all">
              <Activity className="w-8 h-8 text-spark-blue mx-auto mb-2" />

              <p className="text-white font-medium">Історія</p>
            </button>

            <button
              onClick={() => setShowProfile(true)}
              className="glass-effect p-4 rounded-xl hover:bg-white hover:bg-opacity-10 transition-all"
            >
              <Settings className="w-8 h-8 text-spark-blue mx-auto mb-2" />

              <p className="text-white font-medium">Налаштування</p>
            </button>
          </div>

          {/* Recent Activity */}
          <div className="glass-effect p-6 rounded-xl">
            <h3 className="text-xl font-semibold text-white mb-4">
              Остання активність
            </h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between py-3 border-b border-gray-700">
                <div className="flex items-center space-x-3">
                  <div className="w-10 h-10 bg-green-500 rounded-full flex items-center justify-center">
                    +
                  </div>
                  <div>
                    <p className="text-white font-medium">
                      Бонус за реєстрацію
                    </p>
                    <p className="text-gray-400 text-sm">Сьогодні</p>
                  </div>
                </div>
                <p className="text-green-400 font-semibold">+1,000 USDT</p>
              </div>

              <div className="text-center py-8 text-gray-400">
                <p>Більше транзакцій з'являться тут після початку торгівлі</p>
              </div>
            </div>
          </div>
        </div>
      </main>

      {showProfile && <ProfileModal onClose={() => setShowProfile(false)} />}
    </div>
  );
}
