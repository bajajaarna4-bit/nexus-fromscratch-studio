/** Type definitions for the NEXUS-ReAct Planning Agent Platform */

export type AgentState = 'OBSERVE' | 'THINK' | 'ACT' | 'REFLECT' | 'FINISH' | 'DEGRADE';

export type DegradationLevel =
  | 'LEVEL_0_NOMINAL'
  | 'LEVEL_1_RETRY'
  | 'LEVEL_2_FALLBACK'
  | 'LEVEL_3_SIMPLIFY'
  | 'LEVEL_4_PARTIAL';

export type SubGoalStatus = 'PENDING' | 'IN_PROGRESS' | 'COMPLETED' | 'FAILED' | 'SKIPPED';

export type ActionType = 'TOOL_CALL' | 'FINISH' | 'SIMPLIFY_PLAN' | 'ASK_CLARIFICATION';

export interface SubGoal {
  id: string;
  description: string;
  status: SubGoalStatus;
  result_summary?: string;
}

export interface ActionCall {
  action_type: ActionType;
  tool_name?: string;
  arguments: Record<string, any>;
  rationale: string;
  final_answer?: string;
}

export interface PlanOutput {
  goal_analysis: string;
  sub_goals: SubGoal[];
  next_action: ActionCall;
  confidence: number;
  estimated_remaining_steps: number;
}

export interface CriticEvaluation {
  correctness: number;
  completeness: number;
  grounding: number;
  overall_score: number;
  passed: boolean;
  feedback: string;
  force_replan: boolean;
}

export interface StepTrace {
  step_index: number;
  state: AgentState;
  timestamp: string;
  latency_ms: number;
  tokens_used: number;
  cost_usd: number;
  thought?: PlanOutput;
  action?: ActionCall;
  observation?: Record<string, any>;
  reflection?: CriticEvaluation;
  degradation_level: DegradationLevel;
  status_message?: string;
}

export interface AgentExecutionResult {
  task_id: string;
  status: 'COMPLETED' | 'DEGRADED_PARTIAL' | 'TIMED_OUT' | 'STALL_TERMINATED' | 'FAILED';
  final_answer: string;
  confidence: number;
  sub_goals: SubGoal[];
  total_iterations: number;
  total_tool_calls: number;
  total_tokens: number;
  total_cost_usd: number;
  total_duration_seconds: number;
  degradation_level: DegradationLevel;
  degradation_history: Array<Record<string, any>>;
  trace: StepTrace[];
  missing_elements: string[];
  explanation_of_partial: string;
}

export interface AgentTaskConfig {
  max_iterations: number;
  max_token_budget: number;
  max_wall_clock_timeout_seconds: number;
  max_tool_calls: number;
  critic_threshold: number;
  stall_detection_window: number;
  auto_degrade: boolean;
}

export interface AgentTaskRequest {
  task_id: string;
  goal: string;
  context?: Record<string, any>;
  config?: Partial<AgentTaskConfig>;
  attached_dataset_ids?: string[];
}
