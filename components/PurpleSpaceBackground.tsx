"use client";
import React, { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { Sparkles } from "@react-three/drei";

export default function PurpleSpaceBackground() {
  return (
    <div className="fixed inset-0 -z-10 pointer-events-none opacity-70">
      <Canvas camera={{ position: [0, 0, 8], fov: 70 }}>
        <ambientLight intensity={0.5} />
        <Suspense fallback={null}>
          <Sparkles
            count={120}
            scale={[20, 20, 20]}
            size={3}
            color="#a21caf"
            speed={0.7}
          />
        </Suspense>
      </Canvas>
    </div>
  );
}
