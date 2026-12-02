"use client";

import React from "react";
import { TimelineTask } from "@/lib/api";
import { CheckCircle2, XCircle, Clock, Activity } from "lucide-react";

interface TaskTimelineProps {
  tasks: TimelineTask[];
}

export function TaskTimeline({ tasks }: TaskTimelineProps) {
  return (
    <div className="rounded-2xl bg-slate-900/50 backdrop-blur-md border border-purple-500/20 p-5 space-y-4 shadow-2xl">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-purple-500/15 border border-purple-500/30 flex items-center justify-center">
            <Activity className="w-4 h-4 text-purple-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white tracking-wide">Episodic Task Timeline</h3>
            <p className="text-[11px] text-slate-400">Chronological execution trace & outcome status</p>
          </div>
        </div>
        <span className="text-[11px] text-slate-400 font-mono">{tasks.length} tasks</span>
      </div>

      {tasks.length === 0 ? (
        <div className="py-10 text-center text-xs text-slate-500 border border-dashed border-slate-800 rounded-xl">
          No episodic tasks executed yet. Send a goal in Neural Command Chat to populate the timeline.
        </div>
      ) : (
        <div className="relative pl-5 space-y-4 max-h-[340px] overflow-y-auto pr-2">
          <div className="absolute left-2 top-2 bottom-2 w-px bg-gradient-to-b from-purple-500/60 via-indigo-500/30 to-transparent" />

          {tasks.map((task) => {
            const ok = task.outcome === "success";
            return (
              <div key={task.task_id} className="relative group">
                <span
                  className={`absolute -left-[18px] top-1.5 w-3 h-3 rounded-full border-2 border-slate-950 ${
                    ok ? "bg-emerald-400 shadow-[0_0_8px_#34d399]" : "bg-rose-400 shadow-[0_0_8px_#fb7185]"
                  }`}
                />
                <div className="rounded-xl bg-slate-950/75 border border-slate-800 group-hover:border-purple-500/35 p-3.5 transition-all">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center space-x-2">
                      {ok ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      ) : (
                        <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                      )}
                      <span className="text-xs font-semibold text-slate-100 line-clamp-1">{task.goal}</span>
                    </div>
                    <div className="flex items-center space-x-2 text-[10px]">
                      <span className="px-2 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800 font-mono">
                        {task.task_type}
                      </span>
                      <span className="inline-flex items-center space-x-1 text-slate-400">
                        <Clock className="w-3 h-3" />
                        <span>{task.duration}s</span>
                      </span>
                    </div>
                  </div>
                  {task.error_messages && (
                    <p className="mt-1.5 text-[11px] text-rose-300/90 bg-rose-950/30 border border-rose-500/20 rounded px-2 py-1 font-mono">
                      {task.error_messages}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
