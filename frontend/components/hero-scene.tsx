"use client";

import { Line, Float } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";

const orbitNodes = [
  [-1.15, 0.53, 0.2], [-0.76, 1.03, -0.15], [0.02, 1.19, 0.1],
  [0.92, 0.77, -0.1], [1.13, -0.18, 0.2], [0.55, -0.88, -0.15],
  [-0.52, -0.98, 0.12], [-1.1, -0.35, -0.12],
] as [number, number, number][];

function InfrastructureCore({ reducedMotion }: { reducedMotion: boolean }) {
  const group = useRef<THREE.Group>(null);
  useFrame(({ pointer, clock }) => {
    if (!group.current || reducedMotion) return;
    group.current.rotation.y = pointer.x * 0.12 + Math.sin(clock.elapsedTime * 0.16) * 0.08;
    group.current.rotation.x = -pointer.y * 0.08 + Math.cos(clock.elapsedTime * 0.13) * 0.04;
    group.current.position.y = Math.sin(clock.elapsedTime * 0.35) * 0.045;
  });
  const particles = useMemo(() => Array.from({ length: 42 }, (_, index) => {
    const theta = index * 2.399;
    const radius = 1.28 + (index % 7) * 0.105;
    return [Math.cos(theta) * radius, Math.sin(theta) * radius * 0.76, ((index % 5) - 2) * 0.12] as [number, number, number];
  }), []);
  return (
    <group ref={group} scale={0.92}>
      <Float speed={reducedMotion ? 0 : 1.1} rotationIntensity={0} floatIntensity={reducedMotion ? 0 : 0.16}>
        <mesh>
          <icosahedronGeometry args={[0.52, 1]} />
          <meshPhysicalMaterial color="#8178ee" roughness={0.23} metalness={0.18} transparent opacity={0.78} clearcoat={0.85} />
        </mesh>
        <mesh rotation={[0.2, 0.4, 0.15]}>
          <icosahedronGeometry args={[0.72, 1]} />
          <meshBasicMaterial color="#7266dd" wireframe transparent opacity={0.25} />
        </mesh>
      </Float>
      <mesh rotation={[Math.PI / 2.9, 0.1, -0.28]}>
        <torusGeometry args={[1.3, 0.012, 8, 120]} />
        <meshStandardMaterial color="#8379ed" emissive="#6f63e8" emissiveIntensity={0.6} transparent opacity={0.52} />
      </mesh>
      <mesh rotation={[0.35, 0.7, Math.PI / 3.2]}>
        <torusGeometry args={[1.57, 0.007, 6, 100]} />
        <meshStandardMaterial color="#48a9c7" emissive="#48a9c7" emissiveIntensity={0.5} transparent opacity={0.33} />
      </mesh>
      <Line points={[...orbitNodes, orbitNodes[0]]} color="#8379ed" transparent opacity={0.3} lineWidth={1} />
      {orbitNodes.map((position, index) => (
        <group key={index} position={position}>
          <mesh>
            <sphereGeometry args={[index % 3 === 0 ? 0.095 : 0.067, 18, 18]} />
            <meshStandardMaterial
              color={index % 3 === 0 ? "#65d6c1" : index % 2 === 0 ? "#9b8cff" : "#62b9e8"}
              emissive={index % 3 === 0 ? "#65d6c1" : "#8178ee"}
              emissiveIntensity={0.55}
              roughness={0.3}
            />
          </mesh>
          <mesh>
            <sphereGeometry args={[0.16, 16, 16]} />
            <meshBasicMaterial color="#7b73e8" transparent opacity={0.08} />
          </mesh>
        </group>
      ))}
      <points>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[new Float32Array(particles.flat()), 3]} />
        </bufferGeometry>
        <pointsMaterial color="#9289f0" size={0.023} transparent opacity={0.58} sizeAttenuation />
      </points>
    </group>
  );
}

export default function HeroScene() {
  const [webgl, setWebgl] = useState<boolean | null>(null);
  const [reducedMotion, setReducedMotion] = useState(false);
  useEffect(() => {
    try {
      const canvas = document.createElement("canvas");
      setWebgl(Boolean(window.WebGLRenderingContext && (canvas.getContext("webgl2") || canvas.getContext("webgl"))));
    } catch {
      setWebgl(false);
    }
    setReducedMotion(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }, []);

  if (webgl === false) {
    return <div className="hero-scene" role="img" aria-label="Abstract cloud infrastructure illustration"><div className="scene-fallback"><div className="scene-fallback-orbit" /></div></div>;
  }
  if (webgl === null) return <div className="hero-scene" aria-hidden="true"><div className="scene-fallback"><div className="scene-fallback-orbit" /></div></div>;
  return (
    <div className="hero-scene" role="img" aria-label="Abstract floating cloud infrastructure with connected compute nodes">
      <div className="scene-wash" />
      <Canvas dpr={[1, 1.35]} camera={{ position: [0, 0, 5.2], fov: 40 }} gl={{ alpha: true, antialias: false, powerPreference: "low-power" }}>
        <ambientLight intensity={1.3} />
        <pointLight position={[3, 2, 4]} intensity={3} color="#d3d0ff" />
        <pointLight position={[-3, -1, 2]} intensity={1.5} color="#68c9ce" />
        <InfrastructureCore reducedMotion={reducedMotion} />
      </Canvas>
    </div>
  );
}
