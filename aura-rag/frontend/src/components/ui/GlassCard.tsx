"use client";

import { motion } from "framer-motion";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  glow?: boolean;
  floatDelay?: number;
  hoverTilt?: boolean;
}

export function GlassCard({
  children,
  className,
  glow = true,
  floatDelay = 0,
  hoverTilt = false,
}: GlassCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, delay: floatDelay }}
      whileHover={hoverTilt ? { y: -4, scale: 1.01 } : undefined}
      className={cn(
        "glass-panel rounded-2xl p-5 transition-shadow duration-300",
        glow && "glass-panel-glow",
        className
      )}
    >
      {children}
    </motion.div>
  );
}
