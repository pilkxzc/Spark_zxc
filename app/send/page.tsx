"use client";
import React, { Suspense, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Float, Sparkles } from "@react-three/drei";
import { useAuth } from "@/contexts/AuthContext";

const staticCoins = [
  { symbol: "SPARK", name: "Spark", icon: "⚡" },
  { symbol: "USDT", name: "Tether", icon: "🟢" },
  { symbol: "BTC", name: "Bitcoin", icon: "🟠" },
  { symbol: "ETH", name: "Ethereum", icon: "🟣" },
];

function Coin() {
  const ref = useRef<any>();
  useFrame((state) => {
    if (ref.current) {
      ref.current.rotation.y += 0.03;
      ref.current.position.y = Math.sin(state.clock.getElapsedTime() * 2) * 0.2;
    }
  });
  return (
    <Float speed={2} rotationIntensity={2} floatIntensity={2}>
      <mesh ref={ref} scale={[1.2, 1.2, 0.2]} castShadow receiveShadow>
        <cylinderGeometry args={[1, 1, 0.2, 64]} />
        <meshStandardMaterial
          color="#a21caf"
          metalness={1}
          roughness={0.2}
          emissive="#c084fc"
          emissiveIntensity={0.25}
        />
      </mesh>
    </Float>
  );
}

export default function SendPage() {
  const { user } = useAuth();
  const [selected, setSelected] = useState("USDT");
  const [email, setEmail] = useState("");
  const [amount, setAmount] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuccess(null);
    setError(null);
    if (!user) {
      setError("You must be logged in to send coins.");
      return;
    }
    if (!email || !amount || isNaN(Number(amount)) || Number(amount) <= 0) {
      setError("Please enter a valid recipient and amount.");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch("/api/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          senderId: user.id,
          recipientEmail: email,
          coin: selected,
          amount: Number(amount),
        }),
      });
      const data = await res.json();
      if (data.success) {
        setSuccess("Coins sent successfully!");
        setEmail("");
        setAmount("");
      } else {
        setError(data.message || "Failed to send coins.");
      }
    } catch (e) {
      setError("Server error. Try again later.");
    }
    setLoading(false);
  };

  return (
    <main className="min-h-screen flex flex-col items-center justify-start bg-transparent pt-24 px-4 relative overflow-hidden">
      {/* 3D Canvas */}
      <div className="absolute inset-0 z-0 pointer-events-none opacity-60">
        <Canvas camera={{ position: [0, 0, 5], fov: 60 }} shadows>
          <ambientLight intensity={0.7} />
          <directionalLight position={[5, 5, 5]} intensity={1.2} castShadow />

          <Suspense fallback={null}>
            <group>
              <Coin />
              <group position={[2, 1, -1]}>
                <Coin />
              </group>
              <group position={[-2, -1, 1]}>
                <Coin />
              </group>
              <group position={[0, 2, 0]}>
                <Coin />
              </group>
            </group>
            <Sparkles
              count={60}
              scale={[8, 8, 8]}
              size={1.5}
              color="#c084fc"
              speed={0.7}
            />
          </Suspense>
          <OrbitControls
            enableZoom={false}
            enablePan={false}
            autoRotate
            autoRotateSpeed={1.2}
          />
        </Canvas>
      </div>

      {/* Glassmorphism card */}
      <div className="relative z-10 w-full max-w-md glass-effect rounded-xl p-8 shadow-xl flex flex-col items-center">
        <h1 className="text-3xl font-bold mb-8 tracking-tight text-white drop-shadow-lg text-center">
          Send Coins
        </h1>
        <form className="space-y-6 w-full" onSubmit={handleSubmit}>
          <div className="flex flex-col gap-2">
            <label className="text-gray-300 font-medium">Recipient Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded px-3 py-2 bg-black text-white border border-purple-500 focus:ring-2 focus:ring-purple-500 focus:outline-none transition-all shadow-inner placeholder:text-gray-400"
              placeholder="example@email.com"
              required
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-gray-300 font-medium">Coin</label>
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              className="w-full rounded px-3 py-2 bg-black text-white border border-purple-500 focus:ring-2 focus:ring-purple-500 focus:outline-none transition-all"
            >
              {staticCoins.map((coin) => (
                <option key={coin.symbol} value={coin.symbol}>
                  {coin.icon ? `${coin.icon} ` : ""}
                  {coin.symbol} - {coin.name}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-gray-300 font-medium">Amount</label>
            <input
              type="number"
              min="0.01"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="w-full rounded px-3 py-2 bg-black text-white border border-purple-500 focus:ring-2 focus:ring-purple-500 focus:outline-none transition-all shadow-inner placeholder:text-gray-400"
              placeholder="0.00"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-purple-500 via-purple-600 to-purple-700 hover:from-purple-400 hover:to-purple-600 text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow-xl hover:scale-105 active:scale-95 disabled:opacity-60"
          >
            {loading ? "Sending..." : "🚀 Send"}
          </button>
          {success && (
            <div className="text-green-400 text-center font-semibold mt-2">
              {success}
            </div>
          )}
          {error && (
            <div className="text-red-400 text-center font-semibold mt-2">
              {error}
            </div>
          )}
        </form>
      </div>
    </main>
  );
}
