"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";
import { useAuraStore } from "@/lib/store";
import type { AgentOrbState } from "@/types";

const STATE_COLORS: Record<AgentOrbState, number> = {
  idle: 0x22d3ee,
  retrieving: 0x06b6d4,
  reranking: 0x8b5cf6,
  generating: 0xec4899,
  fallback: 0xf59e0b,
  low_confidence: 0xf59e0b,
};

export function CosmicScene() {
  const containerRef = useRef<HTMLDivElement>(null);
  const orbState = useAuraStore((s) => s.orbState);
  const reducedMotion = useAuraStore((s) => s.reducedMotion);
  const stateRef = useRef<AgentOrbState>(orbState);
  const reducedRef = useRef<boolean>(reducedMotion);

  useEffect(() => {
    stateRef.current = orbState;
  }, [orbState]);

  useEffect(() => {
    reducedRef.current = reducedMotion;
  }, [reducedMotion]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let animationId = 0;
    let renderer: THREE.WebGLRenderer | null = null;

    try {
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(
        60,
        window.innerWidth / window.innerHeight,
        0.1,
        100
      );
      camera.position.z = 7;

      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      container.appendChild(renderer.domElement);

      // Neural Orb (wireframe icosahedron + inner core)
      const orbGeo = new THREE.IcosahedronGeometry(1.45, 2);
      const orbMat = new THREE.MeshBasicMaterial({
        color: STATE_COLORS.idle,
        wireframe: true,
        transparent: true,
        opacity: 0.35,
      });
      const orb = new THREE.Mesh(orbGeo, orbMat);
      orb.position.set(0, 0.2, 0);
      scene.add(orb);

      const coreGeo = new THREE.SphereGeometry(0.75, 24, 24);
      const coreMat = new THREE.MeshBasicMaterial({
        color: 0x8b5cf6,
        transparent: true,
        opacity: 0.14,
      });
      const core = new THREE.Mesh(coreGeo, coreMat);
      orb.add(core);

      // Particle cloud
      const particleCount = 1400;
      const positions = new Float32Array(particleCount * 3);
      for (let i = 0; i < particleCount; i++) {
        positions[i * 3] = (Math.random() - 0.5) * 22;
        positions[i * 3 + 1] = (Math.random() - 0.5) * 14;
        positions[i * 3 + 2] = (Math.random() - 0.5) * 12;
      }
      const pGeo = new THREE.BufferGeometry();
      pGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      const pMat = new THREE.PointsMaterial({
        color: 0x22d3ee,
        size: 0.045,
        transparent: true,
        opacity: 0.55,
      });
      const particles = new THREE.Points(pGeo, pMat);
      scene.add(particles);

      let mouseX = 0;
      let mouseY = 0;
      const onMouseMove = (e: MouseEvent) => {
        mouseX = (e.clientX / window.innerWidth - 0.5) * 0.6;
        mouseY = (e.clientY / window.innerHeight - 0.5) * 0.6;
      };
      window.addEventListener("mousemove", onMouseMove);

      const onResize = () => {
        if (!renderer) return;
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      };
      window.addEventListener("resize", onResize);

      const clock = new THREE.Clock();
      const targetColor = new THREE.Color(STATE_COLORS.idle);

      const animate = () => {
        animationId = requestAnimationFrame(animate);
        const dt = clock.getDelta();
        const elapsed = clock.getElapsedTime();
        const st = stateRef.current;

        targetColor.setHex(STATE_COLORS[st] ?? STATE_COLORS.idle);
        orbMat.color.lerp(targetColor, 0.08);
        pMat.color.lerp(targetColor, 0.05);

        if (!reducedRef.current) {
          const speedMult = st === "idle" ? 1 : st === "generating" ? 3.2 : 2.2;
          orb.rotation.y += dt * 0.25 * speedMult;
          orb.rotation.x += dt * 0.12 * speedMult;
          const pulse = 1 + Math.sin(elapsed * (st === "idle" ? 1.5 : 4.5)) * 0.05;
          orb.scale.set(pulse, pulse, pulse);

          particles.rotation.y += dt * 0.03 * speedMult;
          camera.position.x += (mouseX - camera.position.x) * 0.03;
          camera.position.y += (-mouseY - camera.position.y) * 0.03;
          camera.lookAt(0, 0, 0);
        }

        renderer?.render(scene, camera);
      };
      animate();

      return () => {
        cancelAnimationFrame(animationId);
        window.removeEventListener("mousemove", onMouseMove);
        window.removeEventListener("resize", onResize);
        orbGeo.dispose();
        orbMat.dispose();
        coreGeo.dispose();
        coreMat.dispose();
        pGeo.dispose();
        pMat.dispose();
        if (renderer) {
          renderer.dispose();
          if (renderer.domElement.parentNode === container) {
            container.removeChild(renderer.domElement);
          }
        }
      };
    } catch {
      // Graceful fallback on headless/non-WebGL devices
      return undefined;
    }
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-[radial-gradient(ellipse_at_top,_rgba(34,211,238,0.12),_transparent_55%),radial-gradient(ellipse_at_bottom_right,_rgba(139,92,246,0.14),_transparent_55%)]"
    />
  );
}
