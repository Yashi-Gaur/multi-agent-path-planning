export interface Agent {
    id: number
    name: string
    start: [number, number]  // [row, col]
    goal: [number, number]
  }
  
  export interface ScheduleStep {
    t: number
    x: number
    y: number
  }
  
  export type Schedule = Record<string, ScheduleStep[]>
  
  export interface SolveResponse {
    cost: number
    makespan: number
    schedule: Schedule
  }
  
  export type EditorMode = 'wall' | 'agent' | 'goal' | 'erase'