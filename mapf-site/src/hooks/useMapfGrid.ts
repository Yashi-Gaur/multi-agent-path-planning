import { useState, useCallback, useEffect } from 'react'
import type { Agent, EditorMode } from '../types/mapf'

export function cellKey(r: number, c: number, cols: number) {
  return r * cols + c
}

export function useMapfGrid(rows: number, cols: number) {
  const [walls,  setWalls]  = useState<Set<number>>(new Set())
  const [agents, setAgents] = useState<Agent[]>([])
  const [mode,   setMode]   = useState<EditorMode>('wall')

  // clear everything when grid dimensions change
  useEffect(() => {
    setWalls(new Set())
    setAgents([])
    setMode('wall')
  }, [rows, cols])

  const addWall = useCallback((r: number, c: number) => {
    setWalls(prev => { const n = new Set(prev); n.add(cellKey(r, c, cols)); return n })
  }, [cols])

  const removeWall = useCallback((r: number, c: number) => {
    setWalls(prev => { const n = new Set(prev); n.delete(cellKey(r, c, cols)); return n })
  }, [cols])

  const clearWalls = useCallback(() => setWalls(new Set()), [])

  const addAgent = useCallback((r: number, c: number) => {
    setAgents(prev => {
      if (prev.some(a => a.start[0] === r && a.start[1] === c)) return prev
      const id = prev.length
      return [...prev, { id, name: `agent${id}`, start: [r, c], goal: [r, c] }]
    })
  }, [])

  const setAgentGoal = useCallback((agentId: number, r: number, c: number) => {
    setAgents(prev => prev.map(a => a.id === agentId ? { ...a, goal: [r, c] } : a))
  }, [])

  const removeAgent = useCallback((id: number) => {
    setAgents(prev => {
      const filtered = prev.filter(a => a.id !== id)
      return filtered.map((a, i) => ({ ...a, id: i, name: `agent${i}` }))
    })
  }, [])

  const eraseCell = useCallback((r: number, c: number) => {
    const k = cellKey(r, c, cols)
    setWalls(prev => { const n = new Set(prev); n.delete(k); return n })
    setAgents(prev => {
      const filtered = prev.filter(
        a => !(a.start[0] === r && a.start[1] === c) && !(a.goal[0] === r && a.goal[1] === c)
      )
      return filtered.map((a, i) => ({ ...a, id: i, name: `agent${i}` }))
    })
  }, [cols])

  const clearAll = useCallback(() => {
    setWalls(new Set())
    setAgents([])
    setMode('wall')
  }, [])

  const pendingGoalAgent = agents.find(a =>
    a.start[0] === a.goal[0] && a.start[1] === a.goal[1]
  ) ?? null

  return {
    rows, cols,
    walls, agents, mode, setMode,
    addWall, removeWall, clearWalls,
    addAgent, setAgentGoal, removeAgent,
    eraseCell, clearAll,
    pendingGoalAgent,
  }
}
