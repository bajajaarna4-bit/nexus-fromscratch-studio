"use client";

import React from "react";
import { LearnedSkillItem, LessonItem, MemoryCounts } from "@/lib/api";
import { Brain, Database, Lightbulb, Wrench, Layers, History } from "lucide-react";

interface BrainViewProps {
  counts?: MemoryCounts;
  lessons: LessonItem[];
  skills: LearnedSkillItem[];
}

export function BrainView({ counts, lessons, skills }: BrainViewProps) {
  const stats = [
    { label: "Short-Term", value: counts?.short_term ?? 0, icon: Layers, color: "text-cyan-300", border: "border-cyan-500/30" },
    { label: "Semantic Vectors", value: counts?.semantic ?? 0, icon: Database, color: "text-indigo-300", border: "border-indigo-500/30" },
    { label: "Episodic Tasks", value: counts?.episodic ?? 0, icon: History, color: "text-purple-300", border: "border-purple-500/30" },
    { label: "Lessons", value: counts?.lessons ?? 0, icon: Lightbulb, color: "text-amber-300", border: "border-amber-500/30" },
    { label: "Learned Skills", value: counts?.skills ?? 0, icon: Wrench, color: "text-emerald-300", border: "border-emerald-500/30" },
  ];

  return (
    <div className="rounded-2xl bg-slate-900/60 backdrop-blur-md border border-indigo-500/20 p-5 space-y-5 shadow-[0_0_30px_rgba(99,102,241,0.06)]">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-indigo-500/15 border border-indigo-400/30 flex items-center justify-center">
            <Brain className="w-4 h-4 text-indigo-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide">Agent Brain & Memory</h3>
            <p className="text-[11px] text-slate-400">Three-tier memory counts, distilled lessons, and verified skills</p>
          </div>
        </div>
      </div>

      {/* Memory Counters */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {stats.map((s) => {
          const Icon = s.icon;
          return (
            <div
              key={s.label}
              className={`rounded-xl bg-slate-950/70 border ${s.border} p-3 flex flex-col justify-between transition-transform hover:-translate-y-0.5`}
            >
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>{s.label}</span>
                <Icon className={`w-3.5 h-3.5 ${s.color}`} />
              </div>
              <div className={`text-2xl font-extrabold mt-1 ${s.color}`}>{s.value}</div>
            </div>
          );
        })}
      </div>

      {/* Lessons + Skills Split */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Recent Lessons */}
        <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300 flex items-center gap-1.5">
              <Lightbulb className="w-3.5 h-3.5" />
              <span>Recent Lessons</span>
            </h4>
            <span className="text-[10px] text-slate-500">{lessons.length} shown</span>
          </div>
          {lessons.length === 0 ? (
            <p className="text-xs text-slate-500 py-4 text-center">No reflection lessons recorded yet.</p>
          ) : (
            <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
              {lessons.map((l) => (
                <div key={l.id} className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1">
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="font-mono text-amber-300">{l.task_type}</span>
                    <span className={l.success ? "text-emerald-400" : "text-rose-400"}>
                      {l.success ? "SUCCESS" : "FAILURE LESSON"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-200 leading-snug">{l.concrete_lesson}</p>
                  {l.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {l.tags.slice(0, 4).map((t) => (
                        <span key={t} className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                          #{t}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Learned Skills */}
        <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300 flex items-center gap-1.5">
              <Wrench className="w-3.5 h-3.5" />
              <span>Learned Skills</span>
            </h4>
            <span className="text-[10px] text-slate-500">{skills.length} active</span>
          </div>
          {skills.length === 0 ? (
            <p className="text-xs text-slate-500 py-4 text-center">No extracted skills in library yet.</p>
          ) : (
            <div className="space-y-2.5 max-h-56 overflow-y-auto pr-1">
              {skills.map((sk) => (
                <div key={sk.id} className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800/80 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono font-semibold text-emerald-300">{sk.name}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                      v{sk.active_version} · {Math.round(sk.success_rate * 100)}%
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-300 line-clamp-2">{sk.description}</p>
                  <div className="w-full h-1 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-500 to-cyan-400 transition-all duration-500"
                      style={{ width: `${Math.round(sk.success_rate * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
