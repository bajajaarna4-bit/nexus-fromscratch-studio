/** Central Zustand store for the NEXUS-ReAct Mission Control */

import { create } from 'zustand';
import {
  ActionCall,
  AgentExecutionResult,
  AgentState,
  CriticEvaluation,
  DegradationLevel,
  PlanOutput,
  StepTrace,
  SubGoal,
} from '../types/agent';
import { getRunDetails, startAgentRun } from '../services/api';

export type PageId =
  | 'landing'
  | 'dashboard'
  | 'console'
  | 'replay'
  | 'tools'
  | 'datasets'
  | 'evaluation'
  | 'settings'
  | 'admin';

interface AgentStoreState {
  activePage: PageId;
  setActivePage: (page: PageId) => void;

  // Live Run State
  currentTaskId: string;
  goalInput: string;
  lastContext: Record<string, any>;
  setGoalInput: (goal: string) => void;
  isRunning: boolean;
  currentState: AgentState;
  iteration: number;
  confidence: number;
  tokensUsed: number;
  costUsd: number;
  degradationLevel: DegradationLevel;
  degradationHistory: any[];
  subGoals: SubGoal[];
  currentThought: PlanOutput | null;
  currentAction: ActionCall | null;
  currentObservation: any | null;
  currentReflection: CriticEvaluation | null;
  liveSteps: StepTrace[];
  finalResult: AgentExecutionResult | null;

  // Replay
  selectedRunForReplay: AgentExecutionResult | null;
  replayStepIndex: number;
  setReplayStepIndex: (index: number) => void;
  loadRunForReplay: (taskId: string) => Promise<void>;

  // Actions
  startNewRun: (goal: string, context?: Record<string, any>) => Promise<string>;
  handleStreamEvent: (event: any) => void;
  resetRun: () => void;
}

export const useAgentStore = create<AgentStoreState>((set, get) => ({
  activePage: 'landing',
  setActivePage: (activePage) => set({ activePage }),

  currentTaskId: '',
  goalInput: 'Analyze quarterly sales dataset, compute Q4 total global revenue, and summarize regional performance.',
  lastContext: {},
  setGoalInput: (goalInput) => set({ goalInput }),
  isRunning: false,
  currentState: 'OBSERVE',
  iteration: 0,
  confidence: 1.0,
  tokensUsed: 0,
  costUsd: 0.0,
  degradationLevel: 'LEVEL_0_NOMINAL',
  degradationHistory: [],
  subGoals: [],
  currentThought: null,
  currentAction: null,
  currentObservation: null,
  currentReflection: null,
  liveSteps: [],
  finalResult: null,

  selectedRunForReplay: null,
  replayStepIndex: 0,
  setReplayStepIndex: (replayStepIndex) => set({ replayStepIndex }),

  loadRunForReplay: async (taskId: string) => {
    try {
      const details = await getRunDetails(taskId);
      set({
        selectedRunForReplay: details,
        replayStepIndex: details.trace.length > 0 ? details.trace.length - 1 : 0,
        activePage: 'replay',
      });
    } catch (err) {
      console.error('Failed to load replay:', err);
    }
  },

  startNewRun: async (goal: string, context: Record<string, any> = {}) => {
    const taskId = `run-${Date.now().toString().slice(-6)}`;
    set({
      currentTaskId: taskId,
      goalInput: goal,
      lastContext: context,
      isRunning: true,
      currentState: 'OBSERVE',
      iteration: 0,
      confidence: 1.0,
      tokensUsed: 0,
      costUsd: 0.0,
      degradationLevel: 'LEVEL_0_NOMINAL',
      degradationHistory: [],
      subGoals: [],
      currentThought: null,
      currentAction: null,
      currentObservation: null,
      currentReflection: null,
      liveSteps: [],
      finalResult: null,
      activePage: 'console',
    });

    await startAgentRun({
      task_id: taskId,
      goal,
      context,
    });

    return taskId;
  },

  handleStreamEvent: (event: any) => {
    if (!event) return;

    if (event.event === 'started') {
      set({ isRunning: true, currentState: 'OBSERVE' });
    } else if (event.event === 'state_transition') {
      const state = event.state as AgentState;
      const updates: Partial<AgentStoreState> = {
        currentState: state,
        iteration: event.step ?? get().iteration,
      };

      if (event.degradation_level) {
        updates.degradationLevel = event.degradation_level;
      }
      if (event.tokens_used !== undefined) {
        updates.tokensUsed = event.tokens_used;
      }
      if (event.cost_usd !== undefined) {
        updates.costUsd = event.cost_usd;
      }

      if (state === 'OBSERVE') {
        updates.currentObservation = event.data;
      } else if (state === 'THINK') {
        updates.currentThought = event.thought;
        updates.currentAction = event.thought?.next_action;
        updates.subGoals = event.thought?.sub_goals || get().subGoals;
        updates.confidence = event.confidence ?? get().confidence;
      } else if (state === 'ACT') {
        updates.currentObservation = event.tool_result;
      } else if (state === 'REFLECT') {
        updates.currentReflection = event.reflection;
      }

      set(updates);
    } else if (event.event === 'finished') {
      const result = event.result as AgentExecutionResult;
      set({
        isRunning: false,
        currentState: 'FINISH',
        finalResult: result,
        liveSteps: result.trace || [],
        confidence: result.confidence,
        tokensUsed: result.total_tokens,
        costUsd: result.total_cost_usd,
        degradationLevel: result.degradation_level,
      });
    } else if (event.event === 'error') {
      set({ isRunning: false, currentState: 'DEGRADE' });
    }
  },

  resetRun: () => {
    set({
      isRunning: false,
      currentState: 'OBSERVE',
      iteration: 0,
      confidence: 1.0,
      tokensUsed: 0,
      costUsd: 0.0,
      degradationLevel: 'LEVEL_0_NOMINAL',
      degradationHistory: [],
      subGoals: [],
      currentThought: null,
      currentAction: null,
      currentObservation: null,
      currentReflection: null,
      liveSteps: [],
      finalResult: null,
    });
  },
}));
