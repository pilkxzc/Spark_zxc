"use client";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Float, SoftShadows } from "@react-three/drei";
import { useRef, useEffect, useState } from "react";
import { Group } from "three";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

function AnimatedShapes({ mouse }: { mouse: { x: number; y: number } }) {
  // Група для анімації всіх фігур разом
  const group = useRef<Group | null>(null);
  useFrame(() => {
    if (group.current) {
      // Легкий паралакс/нахил за курсором
      group.current.rotation.y = (mouse.x / window.innerWidth - 0.5) * 0.7;
      group.current.rotation.x = (mouse.y / window.innerHeight - 0.5) * 0.4;
    }
  });
  return (
    <group ref={group}>
      <Float
        speed={2}
        rotationIntensity={1.2}
        floatIntensity={2}
      >
        <mesh
          position={[-2.2, 0.2, 0]}
          castShadow
          receiveShadow
        >
          <torusGeometry args={[0.8, 0.28, 32, 64]} />
          <meshStandardMaterial
            color="#a855f7"
            roughness={0.2}
            metalness={0.8}
          />
        </mesh>
      </Float>
      <Float
        speed={1.5}
        rotationIntensity={1.5}
        floatIntensity={1.5}
      >
        <mesh
          position={[2.2, 0.5, 0.2]}
          castShadow
          receiveShadow
        >
          <icosahedronGeometry args={[0.9, 0]} />
          <meshStandardMaterial
            color="#f472b6"
            roughness={0.15}
            metalness={0.9}
          />
        </mesh>
      </Float>
      <Float
        speed={1.8}
        rotationIntensity={1.1}
        floatIntensity={2.2}
      >
        <mesh
          position={[0, 1.7, 0]}
          castShadow
          receiveShadow
        >
          <dodecahedronGeometry args={[0.7, 0]} />
          <meshStandardMaterial
            color="#a78bfa"
            roughness={0.18}
            metalness={0.7}
          />
        </mesh>
      </Float>
      <Float
        speed={2.2}
        rotationIntensity={1.3}
        floatIntensity={1.7}
      >
        <mesh
          position={[0, -0.7, 0.7]}
          castShadow
          receiveShadow
        >
          <torusKnotGeometry args={[0.5, 0.18, 100, 16]} />
          <meshStandardMaterial
            color="#818cf8"
            roughness={0.22}
            metalness={0.85}
          />
        </mesh>
      </Float>
    </group>
  );
}

function About3D() {
  const [mouse, setMouse] = useState<{ x: number; y: number }>({
    x: window.innerWidth / 2,
    y: window.innerHeight / 2,
  });
  // Слухаємо рух миші для анімації
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) =>
      setMouse({ x: e.clientX, y: e.clientY });
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);
  return (
    <div
      className="absolute top-0 left-0 w-full h-[520px] md:h-[600px] z-0 pointer-events-none select-none"
    >
      <Canvas
        shadows
        camera={{ position: [0, 0.5, 7], fov: 50 }}
      >
        <ambientLight intensity={0.6} />
        <directionalLight
          position={[5, 10, 7]}
          intensity={1.3}
          castShadow
          shadow-mapSize-width={1024}
          shadow-mapSize-height={1024}
          shadow-bias={-0.0001}
          color="#a855f7"
        />

        <SoftShadows size={30} samples={40} focus={0.9} />
        <AnimatedShapes mouse={mouse} />
        <mesh
          receiveShadow
          rotation-x={-Math.PI / 2}
          position={[0, -1.2, 0]}
        >
          <planeGeometry args={[12, 12]} />
          <shadowMaterial opacity={0.22} />
        </mesh>
      </Canvas>
    </div>
  );
}

export default function AboutPage() {
  return (
    <main
      className="min-h-screen relative overflow-hidden bg-gradient-to-b from-black via-[#1e1932] to-black"
    >
      <PurpleSpaceBackground />
      <About3D />
      <div
        className="relative z-10 max-w-3xl mx-auto pt-[420px] md:pt-[500px] pb-16 px-6 flex flex-col items-center"
      >
        <h1
          className="text-5xl font-extrabold text-white mb-6 text-center drop-shadow-lg"
        >
          About Spark
        </h1>
        <p
          className="mb-6 text-lg text-gray-300 text-center max-w-2xl"
        >
          <b className="text-purple-400">
            Spark
          </b>{" "}
          is a next-generation cryptocurrency exchange platform designed for
          speed, security, and an unforgettable user experience. With a focus on
          minimalistic black & white design, volumetric purple shadows, and
          stunning 3D graphics, Spark brings the future of trading to your
          fingertips.
        </p>
        <div
          className="grid md:grid-cols-2 gap-8 w-full mb-10"
        >
          <div
            className="bg-white/10 rounded-2xl p-6 shadow-xl flex flex-col items-center"
          >
            <h2
              className="text-2xl font-bold text-purple-400 mb-2"
            >
              Key Features
            </h2>
            <ul
              className="list-disc pl-6 text-gray-300 space-y-2 text-left"
            >
              <li>Lightning-fast trading experience</li>
              <li>
                Modern, minimalistic UI with 3D animated elements
              </li>
              <li>
                Portfolio management with real-time balances
              </li>
              <li>
                Mining SPARK tokens with interactive 3D scenes
              </li>
              <li>
                Admin panel for advanced platform management
              </li>
              <li>
                Secure authentication and user profiles
              </li>
              <li>
                Animated purple accents and volumetric shadows
              </li>
              <li>
                Instant buy/sell, live charts, and more
              </li>
            </ul>
          </div>
          <div
            className="bg-white/10 rounded-2xl p-6 shadow-xl flex flex-col items-center"
          >
            <h2
              className="text-2xl font-bold text-purple-400 mb-2"
            >
              Technologies
            </h2>
            <ul
              className="list-disc pl-6 text-gray-300 space-y-2 text-left"
            >
              <li>
                <b>Next.js</b> (React, SSR)
              </li>
              <li>
                <b>Tailwind CSS</b> (utility-first styling)
              </li>
              <li>
                <b>@react-three/fiber</b> &{" "}
                <b>@react-three/drei</b> (3D graphics)
              </li>
              <li>
                <b>Supabase</b> (Postgres, Auth, Storage)
              </li>
              <li>
                <b>TypeScript</b> (type safety)
              </li>
            </ul>
          </div>
        </div>
        <div
          className="w-full flex flex-col md:flex-row items-center justify-center gap-6 mb-10"
        >
          <a
            href="https://x.com/spark_zxc"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center space-x-2 bg-black/60 hover:bg-purple-700 transition px-6 py-3 rounded-xl shadow-lg border border-purple-400"
          >
            <svg
              width="28"
              height="28"
              viewBox="0 0 32 32"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                d="M26.5 5.5L5.5 26.5M5.5 5.5L26.5 26.5"
                stroke="#a855f7"
                strokeWidth="3"
                strokeLinecap="round"
              />
            </svg>
            <span className="text-white font-bold text-lg">
              Follow us on Twitter
            </span>
          </a>
          <a
            href="https://discord.gg/YVnEFUVb5j"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center space-x-2 bg-black/60 hover:bg-purple-700 transition px-6 py-3 rounded-xl shadow-lg border border-purple-400"
          >
            <svg
              width="28"
              height="28"
              viewBox="0 0 32 32"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
            >
              <circle
                cx="16"
                cy="16"
                r="14"
                stroke="#a855f7"
                strokeWidth="3"
              />

              <path
                d="M10 20C10 20 11.5 18.5 16 18.5C20.5 18.5 22 20 22 20"
                stroke="#a855f7"
                strokeWidth="2"
                strokeLinecap="round"
              />

              <circle
                cx="12.5"
                cy="14.5"
                r="1.5"
                fill="#a855f7"
              />

              <circle
                cx="19.5"
                cy="14.5"
                r="1.5"
                fill="#a855f7"
              />
            </svg>
            <span className="text-white font-bold text-lg">
              Join our Discord
            </span>
          </a>
        </div>
        <div
          className="bg-white/5 rounded-2xl p-8 shadow-xl text-center text-gray-300 max-w-2xl mx-auto"
        >
          <h2
            className="text-2xl font-bold text-purple-400 mb-4"
          >
            Our Mission
          </h2>
          <p>
            Spark aims to make crypto accessible, beautiful, and fun for
            everyone. Whether you are a seasoned trader or just starting your
            journey, Spark provides the tools, security, and experience to help
            you thrive in the world of digital assets.
          </p>
        </div>
      </div>
    </main>
  );
}
