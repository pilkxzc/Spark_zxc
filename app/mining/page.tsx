"use client";
import { useAuth } from "@/contexts/AuthContext";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Float, SoftShadows } from "@react-three/drei";
import { useState, useEffect, useRef } from "react";
import { authService } from "@/lib/auth";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

function getInitialSpark(user: any) {
  if (user && user.balance && typeof user.balance.spark === "number")
    return user.balance.spark;
  return 0;
}

function MiningShapes() {
  return (
    <>
      <ambientLight intensity={0.5} />
      <directionalLight
        position={[5, 10, 7]}
        intensity={1.2}
        castShadow
        shadow-mapSize-width={1024}
        shadow-mapSize-height={1024}
        shadow-bias={-0.0001}
        color="#a855f7"
      />

      <SoftShadows size={30} samples={40} focus={0.9} />
      <Float
        speed={2}
        rotationIntensity={1.2}
        floatIntensity={2}
      >
        <mesh position={[-2, 0, 0]} castShadow receiveShadow>
          <boxGeometry args={[1.2, 1.2, 1.2]} />
          <meshStandardMaterial
            color="#a855f7"
            roughness={0.3}
            metalness={0.7}
          />
        </mesh>
      </Float>
      <Float
        speed={1.5}
        rotationIntensity={1.5}
        floatIntensity={1.5}
      >
        <mesh position={[2, 0, 0]} castShadow receiveShadow>
          <sphereGeometry args={[0.8, 32, 32]} />
          <meshStandardMaterial
            color="#a855f7"
            roughness={0.2}
            metalness={0.8}
          />
        </mesh>
      </Float>
      <Float
        speed={1.8}
        rotationIntensity={1.1}
        floatIntensity={2.2}
      >
        <mesh
          position={[0, 1.5, 0]}
          castShadow
          receiveShadow
        >
          <coneGeometry args={[0.8, 1.4, 32]} />
          <meshStandardMaterial
            color="#a855f7"
            roughness={0.25}
            metalness={0.7}
          />
        </mesh>
      </Float>
      <mesh
        receiveShadow
        rotation-x={-Math.PI / 2}
        position={[0, -1.2, 0]}
      >
        <planeGeometry args={[10, 10]} />
        <shadowMaterial opacity={0.3} />
      </mesh>
      <OrbitControls enablePan={false} enableZoom={false} />
    </>
  );
}

export default function MiningPage() {
  const { user, updateProfile } = useAuth();
  // Видаляю локальний стан spark, використовую тільки user.balance.spark
  const [mining, setMining] = useState(false);
  const [pendingSpark, setPendingSpark] = useState(0);
  const miningInterval = useRef<NodeJS.Timeout | null>(null);
  const [exchangeAmount, setExchangeAmount] = useState("");
  const [leaders, setLeaders] = useState<any[]>([]);
  const SPARK_TO_USDT = 1; // 1 SPARK = 1 USDT

  // Лідерборд: отримати топ-10 користувачів за SPARK
  useEffect(() => {
    async function fetchLeaders() {
      const { users } = await authService.getAllProfiles();
      if (users) {
        const sorted = [...users]
          .filter((u) => u.balance && typeof u.balance.spark === "number")
          .sort((a, b) => b.balance.spark - a.balance.spark)
          .slice(0, 10);
        setLeaders(sorted);
      }
    }
    fetchLeaders();
  }, [user]);

  // Start mining: increment pendingSpark every second
  useEffect(() => {
    if (mining && user) {
      miningInterval.current = setInterval(async () => {
        setPendingSpark((prev) => {
          const next = +(prev + 0.001).toFixed(3);
          // Оновлюємо баланс у базі (додаємо до поточного балансу SPARK)
          const newSpark = +((user.balance.spark ?? 0) + next).toFixed(3);
          updateProfile({ balance: { ...user.balance, spark: newSpark } });
          return next;
        });
      }, 1000);
    } else {
      if (miningInterval.current) {
        clearInterval(miningInterval.current);
        miningInterval.current = null;
      }
    }
    return () => {
      if (miningInterval.current) {
        clearInterval(miningInterval.current);
        miningInterval.current = null;
      }
    };
  }, [mining, user, updateProfile]);

  // If user leaves or reloads, pendingSpark is lost
  useEffect(() => {
    const handleBeforeUnload = () => {
      setPendingSpark(0);
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => {
      window.removeEventListener("beforeunload", handleBeforeUnload);
    };
  }, []);

  // Stop mining if user logs out or leaves
  useEffect(() => {
    if (!user) {
      setMining(false);
      setPendingSpark(0);
    }
  }, [user]);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner />;
  }

  const handleStart = () => {
    setMining(true);
    setPendingSpark(0);
  };
  const handleStop = () => {
    setMining(false);
  };
  const handleCollect = async () => {
    if (!user || pendingSpark === 0) return;
    const newSpark = +((user.balance.spark ?? 0) + pendingSpark).toFixed(3);
    setPendingSpark(0);
    await updateProfile({ balance: { ...user.balance, spark: newSpark } });
    setMining(false);
  };

  const handleExchange = async () => {
    const amount = parseFloat(exchangeAmount);
    if (!user || isNaN(amount) || amount <= 0) return;
    if (user.balance.spark < amount) {
      alert("Недостатньо SPARK для обміну!");
      return;
    }
    const newSpark = +(user.balance.spark - amount).toFixed(3);
    const newUsdt = +(user.balance.usdt + amount * SPARK_TO_USDT).toFixed(2);
    await updateProfile({
      balance: { ...user.balance, spark: newSpark, usdt: newUsdt },
    });
    setExchangeAmount("");
  };

  return (
    <main
      className="relative min-h-screen flex flex-col items-center justify-center bg-black text-white overflow-hidden"
    >
      <div className="fixed inset-0 w-full h-full z-0" data-oid="_0e2-uz">
        <Canvas
          shadows
          camera={{ position: [0, 2, 6], fov: 50 }}
        >
          <MiningShapes />
        </Canvas>
      </div>
      <div
        className="relative z-10 flex flex-col items-center justify-center pt-32 pb-16"
      >
        <h1
          className="text-4xl font-bold mb-6 tracking-tight"
        >
          Mining SPARK
        </h1>
        <div className="mb-4 text-lg text-gray-300">
          Your SPARK balance:{" "}
          <span className="text-purple-400 font-bold">
            {user.balance?.spark ?? 0}
          </span>
        </div>
        {pendingSpark > 0 && (
          <div className="mb-4 text-md text-purple-300">
            Pending:{" "}
            <span className="font-bold">
              +{pendingSpark} SPARK
            </span>
          </div>
        )}
        {/* Форма обміну SPARK на USDT видалена */}
        <div className="flex space-x-4 mb-6">
          {!mining && (
            <button
              onClick={handleStart}
              disabled={!user}
              className="spark-gradient spark-gradient-hover text-white px-8 py-3 rounded-2xl font-bold text-lg shadow-lg transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
            >
              Start Mining
            </button>
          )}
          {mining && (
            <>
              <button
                onClick={handleStop}
                className="bg-gray-800 hover:bg-gray-700 text-white px-6 py-3 rounded-2xl font-bold text-lg shadow transition-all duration-200"
              >
                Stop Mining
              </button>
              <button
                onClick={handleCollect}
                disabled={pendingSpark === 0}
                className="spark-gradient spark-gradient-hover text-white px-8 py-3 rounded-2xl font-bold text-lg shadow-lg transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
              >
                Collect
              </button>
            </>
          )}
        </div>
        <div
          className="text-xs text-gray-400 max-w-xs text-center mt-2"
        >
          If you leave or reload the page without collecting, pending tokens
          will be{" "}
          <span className="text-red-400 font-semibold">
            lost
          </span>{" "}
          (burned).
        </div>
        {!user && (
          <div className="mt-6 text-red-400">
            Login to start mining!
          </div>
        )}
      </div>
      {/* Лідерборд */}
      <div
        className="relative z-10 w-full max-w-xl mx-auto mt-8"
      >
        <h2
          className="text-2xl font-bold mb-4 text-center text-purple-400"
        >
          SPARK Leaderboard
        </h2>
        <div
          className="bg-white/10 rounded-xl p-6 shadow-lg"
        >
          <table className="w-full text-left">
            <thead>
              <tr className="text-purple-300">
                <th className="py-2 px-4">
                  #
                </th>
                <th className="py-2 px-4">
                  User
                </th>
                <th className="py-2 px-4">
                  SPARK
                </th>
              </tr>
            </thead>
            <tbody>
              {leaders.map((u, i) => (
                <tr
                  key={u.id}
                  className={
                    "border-b border-white/10 " +
                    (user && u.id === user.id ? "bg-purple-900/30" : "")
                  }
                >
                  <td className="py-2 px-4 font-bold">
                    {i + 1}
                  </td>
                  <td className="py-2 px-4">
                    {u.nickname || u.full_name || u.email}
                  </td>
                  <td
                    className="py-2 px-4 text-purple-300 font-mono font-bold"
                  >
                    {u.balance.spark}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </main>
  );
}
