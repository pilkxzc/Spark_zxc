"use client";
import { Canvas, useFrame } from "@react-three/fiber";
import { useRef, useMemo } from "react";
import * as THREE from "three";
// @ts-ignore
import { SVGLoader } from "three/examples/jsm/loaders/SVGLoader";
import { Group, Shape } from "three";

function LightningBolt() {
  // Emoji-style lightning bolt shape from SVG
  const meshRef = useRef<Group>(null);
  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y += 0.01;
    }
  });
  // SVG path from emoji
  const svgPath = `M4984 12573 c-120 -180 -143 -218 -104 -173 l22 25 -14 -25 c-9 -14
-21 -25 -28 -25 -8 0 -15 -6 -18 -14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5
-14 -9 -19 -9 -6 0 -13 -6 -16 -14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5 -14
-9 -19 -9 -6 0 -13 -6 -16 -14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5 -13 -9
-18 -9 -7 0 -269 -381 -269 -392 0 -2 5 -1 12 3 7 4 8 3 4 -5 -4 -6 -11 -9
-15 -6 -11 6 -303 -433 -296 -445 3 -5 0 -12 -6 -16 -8 -5 -9 -3 -4 7 8 12 6
12 -8 0 -20 -16 -23 -36 -4 -25 7 4 9 3 4 -2 -5 -5 -14 -9 -20 -9 -5 0 -12 -6
-15 -14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5 -14 -9 -20 -9 -5 0 -12 -6 -15
-14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5 -14 -9 -20 -9 -5 0 -12 -6 -15 -14
-3 -9 0 -11 9 -6 8 5 11 4 6 -1 -5 -5 -13 -9 -17 -9 -9 0 -290 -412 -290 -424
0 -3 10 5 21 19 l21 25 -14 -25 c-9 -14 -21 -25 -27 -25 -15 0 -283 -403 -276
-415 3 -5 0 -12 -6 -16 -8 -5 -10 -2 -5 7 4 8 -2 3 -14 -10 -11 -13 -19 -30
-16 -37 3 -7 0 -16 -6 -20 -7 -5 -8 -2 -3 7 8 12 6 12 -8 0 -20 -16 -23 -36
-4 -25 7 4 9 3 4 -2 -5 -5 -14 -9 -19 -9 -6 0 -13 -6 -16 -14 -3 -9 0 -11 9
-6 8 5 11 4 6 -1 -5 -5 -13 -9 -17 -9 -9 0 -330 -472 -330 -484 0 -3 10 5 21
19 l21 25 -14 -25 c-9 -14 -21 -25 -27 -25 -15 0 -283 -403 -276 -415 3 -5 0
-12 -6 -16 -8 -5 -9 -3 -4 7 8 12 6 12 -8 0 -20 -16 -23 -36 -4 -25 7 4 9 3 4
-2 -5 -5 -14 -9 -19 -9 -6 0 -13 -6 -16 -14 -3 -9 0 -11 9 -6 8 5 11 4 6 -1
-5 -5 -13 -9 -17 -9 -9 0 -330 -472 -330 -484 0 -3 10 5 21 19 l21 25 -14 -25
c-9 -14 -20 -25 -26 -25 -13 0 -41 -35 -41 -50 -1 -5 9 1 20 15 l21 25 -14
-25 c-9 -14 -21 -25 -27 -25 -15 0 -283 -403 -276 -415 3 -5 0 -12 -6 -16 -8
-5 -9 -3 -4 7 8 12 6 12 -8 0 -20 -16 -23 -36 -5 -25 8 4 10 3 5 -2 -5 -5 -13
-9 -18 -9 -8 0 -369 -532 -369 -544 0 -3 10 5 21 19 l21 25 -14 -25 c-9 -14
-21 -25 -27 -25 -15 0 -283 -403 -276 -415 3 -5 0 -12 -6 -16 -8 -4 -9 -3 -5
4 4 7 5 12 2 12 -6 0 -369 -538 -374 -555 -2 -5 6 1 18 15 l22 25 -14 -25 c-9
-14 -21 -25 -27 -25 -15 0 -303 -433 -296 -445 3 -5 0 -12 -6 -16 -8 -5 -9 -3
-4 7 8 12 6 12 -8 0 -20 -16 -23 -36 -4 -25 7 4 9 3 4 -2 -5 -5 -13 -9 -18 -9
-8 0 -329 -473 -329 -484 0 -3 10 5 21 19 l21 25 -14 -25 c-9 -14 -20 -25 -26
-25 -13 0 -41 -35 -41 -50 -1 -5 9 1 20 15 l21 25 -14 -25 c-9 -14 -21 -25
-27 -25 -15 0 -283 -403 -276 -415 3 -5 0 -12 -6 -16 -8 -5 -9 -3 -4 7 8 12 6
12 -8 0 -20 -16 -23 -36 -5 -25 8 4 10 3 5 -2 -5 -5 -14 -9 -19 -9 -6 0 -13
-6 -16 -14 -3 -9 0 -11 8 -6 9 5 11 4 6 -4 -4 -6 -11 -9 -15 -6 -8 4 -19 -10
-74 -95 l-16 -25 1334 3 c1162 2 1335 0 1335 -12 0 -14 -19 -90 -106 -423 -89
-344 -106 -409 -144 -558 -23 -88 -54 -209 -70 -270 -16 -60 -52 -200 -80
-310 -28 -110 -65 -251 -81 -312 -16 -62 -42 -164 -58 -225 -16 -62 -53 -203
-81 -313 -28 -110 -65 -251 -81 -312 -16 -62 -42 -164 -58 -225 -16 -62 -53
-203 -81 -313 -28 -110 -64 -249 -80 -310 -16 -60 -45 -172 -64 -247 -20 -76
-51 -198 -70 -270 -19 -73 -62 -239 -95 -368 -34 -129 -84 -322 -111 -428 -28
-107 -48 -197 -45 -202 3 -5 0 -10 -6 -12 -7 -2 -10 -10 -8 -16 2 -7 55 59
117 148 62 88 110 165 107 170 -3 5 0 12 6 16 8 4 9 3 5 -4 -4 -7 -5 -12 -3
-12 11 0 448 631 442 639 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 11
0 307 431 302 440 -3 5 0 12 6 16 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 11 0 378
531 371 539 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 11 0 378 531
372 539 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 11 0 377 531 371
539 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 6 0 147 199 147 206 0 3
-6 2 -12 -2 -8 -4 -10 -3 -5 2 5 5 13 9 17 9 14 0 232 314 225 324 -3 5 0 13
6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 6 0 147 199 147 206 0 3 -6 2 -12 -2
-8 -4 -10 -3 -5 2 5 5 13 9 17 9 14 0 232 314 225 324 -3 5 0 13 6 17 8 4 9 3
5 -4 -4 -7 -5 -12 -3 -12 6 0 147 199 147 206 0 3 -6 2 -12 -2 -8 -4 -10 -3
-5 2 5 5 13 9 17 9 14 0 232 314 225 324 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7
-5 -12 -3 -12 10 0 116 161 111 170 -3 5 0 12 6 16 8 4 9 3 5 -4 -4 -7 -5 -12
-3 -12 11 0 258 361 252 369 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12
10 0 116 161 111 170 -3 5 0 12 6 16 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 11 0
258 361 252 369 -3 5 0 13 6 17 8 4 9 3 5 -4 -4 -7 -5 -12 -3 -12 10 0 116
161 111 170 -3 5 0 12 6 16 8 5 10 2 5 -7 -12 -24 29 30 113 149 l80 112 -1365
0 c-1295 0 -1364 1 -1364 18 0 9 20 98 44 197 25 99 70 281 100 405 30 124 82
338 116 475 153 626 183 745 240 980 57 235 87 354 240 980 34 138 86 350 116
473 233 955 265 1085 359 1466 47 192 84 351 82 353 -2 2 -57 -77 -123 -174z`;
  const shapes: Shape[] = useMemo(() => {
    const loader = new SVGLoader();
    const svgData = loader.parse(`<svg><path d='${svgPath}'/></svg>`);
    return svgData.paths[0].toShapes(true) as Shape[];
  }, []);
  const extrudeSettings = useMemo(
    () => ({
      steps: 1,
      depth: 0.3, // thicker bolt
      bevelEnabled: true,
      bevelThickness: 0.04,
      bevelSize: 0.03,
      bevelSegments: 2,
    }),
    [],
  );
  return (
    // Adjust scale and position as needed for visibility
    <group
      ref={meshRef}
      position={[0, -1, 0]}
      scale={[0.0004, 0.0005, 0.0004]}
      castShadow
      receiveShadow
    >
      {shapes.map((shape: Shape, i: number) => (
        <mesh key={i}>
          <extrudeGeometry args={[shape, extrudeSettings]} />
          <meshStandardMaterial
            color="#a855f7"
            emissive="#a855f7"
            emissiveIntensity={0.7}
            metalness={0.7}
            roughness={0.2}
          />
        </mesh>
      ))}
    </group>
  );
}

function Sparks() {
  // Animated sparks: small spheres flying away and fading
  const groupRef = useRef<THREE.Group>(null);
  const sparks = useMemo(
    () =>
      Array.from({ length: 10 }, (_, i) => ({
        angle: Math.random() * Math.PI * 2,
        speed: 0.008 + Math.random() * 0.012,
        radius: 0.18 + Math.random() * 0.12,
        ySpeed: 0.01 + Math.random() * 0.01,
        phase: Math.random() * Math.PI * 2,
        size: 0.03 + Math.random() * 0.02,
        color: "#e9d5ff",
      })),
    [],
  );
  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (groupRef.current) {
      groupRef.current.children.forEach((child, i) => {
        const s = sparks[i];
        const r = s.radius + Math.sin(t * 2 + s.phase) * 0.03;
        const x = Math.cos(s.angle) * r;
        const z = Math.sin(s.angle) * r;
        const y =
          0.5 + Math.abs(Math.sin(t * 2 + s.phase)) * 0.3 + s.ySpeed * t;
        child.position.set(x, y, z);
        const fade = 0.7 + 0.3 * Math.abs(Math.sin(t * 2 + s.phase));
        const mat = (child as THREE.Mesh).material as THREE.Material;
        if ("opacity" in mat) {
          (mat as any).opacity = fade;
        }
      });
    }
  });
  return (
    <group ref={groupRef}>
      {sparks.map((s, i) => (
        <mesh key={i} position={[0, 0.5, 0]}>
          <sphereGeometry args={[s.size, 12, 12]} />
          <meshStandardMaterial
            color={s.color}
            transparent
            opacity={0.8}
            emissive="#a855f7"
            emissiveIntensity={0.8}
          />
        </mesh>
      ))}
    </group>
  );
}

export default function SparkLogo3D() {
  return (
    <div
      style={{
        width: 40,
        height: 70,
        minWidth: 40,
        minHeight: 70,
        marginTop: 45,
      }}
      className="relative"
    >
      <Canvas camera={{ position: [0, 0.7, 12], fov: 40 }} shadows>
        <ambientLight intensity={0.7} />
        <directionalLight
          position={[2, 3, 2]}
          intensity={1.2}
          color="#a855f7"
          castShadow
        />

        <LightningBolt />
        <Sparks />
      </Canvas>
    </div>
  );
}
