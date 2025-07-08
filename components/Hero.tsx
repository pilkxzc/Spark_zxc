"use client";

import { TrendingUp, Shield, Zap } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

interface HeroProps {
  onOpenAuth: (mode: "login" | "register") => void;
}

export default function Hero({ onOpenAuth }: HeroProps) {
  const { user } = useAuth();
  return (
    <div className="pt-16 min-h-screen flex items-center">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          {/* Main Heading */}
          <h1 className="text-4xl md:text-6xl font-bold text-white mb-6">
            Trade Crypto with
          </h1>

          {/* Subtitle */}
          <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
            Experience the future of cryptocurrency trading with advanced tools,
            real-time analytics, and institutional-grade security.
          </p>

          {/* CTA Buttons */}
          {!user && (
            <div className="flex flex-col sm:flex-row gap-4 justify-center mb-16">
              <button
                onClick={() => onOpenAuth("register")}
                className="spark-gradient spark-gradient-hover text-white px-8 py-4 rounded-lg font-semibold text-lg transition-all duration-200 hover:scale-105"
              >
                Start Trading Now
              </button>
              <button
                onClick={() => onOpenAuth("login")}
                className="glass-effect text-white px-8 py-4 rounded-lg font-semibold text-lg transition-all duration-200 hover:bg-white hover:bg-opacity-10"
              >
                Login to Account
              </button>
            </div>
          )}

          {/* Features */}
          <div className="grid md:grid-cols-3 gap-8 max-w-4xl mx-auto">
            <div className="glass-effect p-6 rounded-xl">
              <TrendingUp className="w-12 h-12 spark-gradient p-2 rounded-lg mx-auto mb-4" />

              <h3 className="text-xl font-semibold text-white mb-2">
                Advanced Trading
              </h3>
              <p className="text-gray-300">
                Professional trading tools with real-time charts and analytics
              </p>
            </div>

            <div className="glass-effect p-6 rounded-xl">
              <Shield className="w-12 h-12 spark-gradient p-2 rounded-lg mx-auto mb-4" />

              <h3 className="text-xl font-semibold text-white mb-2">
                Bank-Grade Security
              </h3>
              <p className="text-gray-300">
                Your funds are protected with military-grade encryption
              </p>
            </div>

            <div className="glass-effect p-6 rounded-xl">
              <Zap className="w-12 h-12 spark-gradient p-2 rounded-lg mx-auto mb-4" />

              <h3 className="text-xl font-semibold text-white mb-2">
                Lightning Fast
              </h3>
              <p className="text-gray-300">
                Execute trades in milliseconds with our optimized engine
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
