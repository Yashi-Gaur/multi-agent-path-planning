import { useState, useCallback } from 'react'
import GridCanvas from './GridCanvas'
import { useMapfGrid } from '../hooks/useMapfGrid'
import { useAnimator } from '../hooks/useAnimator'
import type { Schedule, SolveResponse } from '../types/mapf'
import './MAPFVisualizer.css'

const SPEED_OPTIONS = [
  { label: 'slow',   value: 500 },
  { label: 'normal', value: 300 },
  { label: 'fast',   value: 150 },
  { label: 'max',    value: 60  },
]

export default function MAPFVisualizer() {
  const [rows, setRows] = useState(() => {
    const availH = window.innerHeight * 0.75
    return Math.max(2, Math.round(availH / 32))
  })
  const [cols, setCols] = useState(() => {
    const availW = window.innerWidth - 260   // subtract sidebar + gaps
    return Math.max(2, Math.round(availW / 32))
  })
  const [rowsInput, setRowsInput] = useState(() => String(Math.max(2, Math.round(window.innerHeight * 0.75 / 32))))
  const [colsInput, setColsInput] = useState(() => String(Math.max(2, Math.round((window.innerWidth - 260) / 32))))

  const grid = useMapfGrid(rows, cols)
  const [schedule, setSchedule] = useState<Schedule | null>(null)
  const [maxT, setMaxT] = useState(0)
  const [solveStatus, setSolveStatus] = useState<'idle' | 'solving' | 'done' | 'error'>('idle')
  const [statusMsg, setStatusMsg] = useState('draw walls · add agents · set goals')
  const [showImport, setShowImport] = useState(false)
  const [importText, setImportText] = useState('')
  const [cost, setCost] = useState<number | null>(null)

  const anim = useAnimator(schedule, maxT)

  const applyGridSize = useCallback(() => {
    const r = Math.max(2, Math.min(50, parseInt(rowsInput) || rows))
    const c = Math.max(2, Math.min(50, parseInt(colsInput) || cols))
    setRowsInput(String(r))
    setColsInput(String(c))
    setRows(r)
    setCols(c)
    setSchedule(null)
    anim.reset()
  }, [rowsInput, colsInput, rows, cols, anim])

  const handleSolve = useCallback(async () => {
    if (!grid.agents.length) { setStatusMsg('add at least one agent first'); return }
    if (grid.pendingGoalAgent) { setStatusMsg(`set goal for agent ${grid.pendingGoalAgent.id} first`); return }

    setSolveStatus('solving')
    setStatusMsg('solving...')
    setSchedule(null)
    anim.reset()

    const body = {
      dimensions: [rows, cols],
      obstacles: [...grid.walls].map(k => {
        const r = Math.floor(k / cols), c = k % cols
        return [r, c]
      }),
      agents: grid.agents.map(a => ({
        name: a.name,
        start: a.start,
        goal: a.goal,
      })),
      algorithm: 'cbs',
    }

    try {
      const res = await fetch('http://localhost:8000/solve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'solver error')
      }
      const data: SolveResponse = await res.json()
      setSchedule(data.schedule)
      setMaxT(data.makespan)
      setCost(data.cost)
      setSolveStatus('done')
      setStatusMsg(`solved · cost ${data.cost} · makespan ${data.makespan}`)
    } catch (e: unknown) {
      setSolveStatus('error')
      setStatusMsg(`error: ${e instanceof Error ? e.message : 'unknown'}`)
    }
  }, [grid, anim, rows, cols])

  const handleImport = useCallback(() => {
    try {
      const lines = importText.split('\n')
      const result: Schedule = {}
      let curAgent: string | null = null
      let inSchedule = false

      for (const line of lines) {
        if (line.trim() === 'schedule:') { inSchedule = true; continue }
        if (!inSchedule) continue
        const agentMatch = line.match(/^\s{2}(\w+):\s*$/)
        if (agentMatch) { curAgent = agentMatch[1]; result[curAgent] = []; continue }
        if (curAgent) {
          if (line.match(/^\s{2}-\s+t:/)) { result[curAgent].push({ t: 0, x: 0, y: 0 }); continue }
          const steps = result[curAgent]
          const last = steps[steps.length - 1]
          if (!last) continue
          const tm = line.match(/t:\s*(\d+)/), xm = line.match(/x:\s*(\d+)/), ym = line.match(/y:\s*(\d+)/)
          if (tm) last.t = parseInt(tm[1])
          if (xm) last.x = parseInt(xm[1])
          if (ym) last.y = parseInt(ym[1])
        }
      }

      if (!Object.keys(result).length) throw new Error('no schedule found')

      const mt = Math.max(...Object.values(result).map(s => s[s.length - 1]?.t ?? 0))
      setSchedule(result)
      setMaxT(mt)
      setSolveStatus('done')
      setStatusMsg(`schedule loaded · ${Object.keys(result).length} agents · makespan ${mt}`)
      setShowImport(false)
      setImportText('')
      anim.reset()

      if (!grid.agents.length) {
        Object.values(result).forEach((steps, i) => {
          const first = steps[0], last = steps[steps.length - 1]
          grid.addAgent(first.y, first.x)
          grid.setAgentGoal(i, last.y, last.x)
        })
      }
    } catch (e: unknown) {
      setStatusMsg(`parse error: ${e instanceof Error ? e.message : 'unknown'}`)
    }
  }, [importText, anim, grid])

  const handleExport = useCallback(() => {
    const doc = [
      'map:',
      `  dimensions: [${rows}, ${cols}]`,
      '  obstacles:',
      ...[...grid.walls].map(k => {
        const r = Math.floor(k / cols), c = k % cols
        return `    - !!python/tuple [${r}, ${c}]`
      }),
      '',
      'agents:',
      ...grid.agents.map(a =>
        `-   goal: [${a.goal[0]}, ${a.goal[1]}]\n    name: ${a.name}\n    start: [${a.start[0]}, ${a.start[1]}]`
      ),
    ].join('\n')

    const blob = new Blob([doc], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url; a.download = 'input.yaml'; a.click()
    URL.revokeObjectURL(url)
  }, [grid, rows, cols])

  const animPositions = schedule ? anim.getPositions() : null

  return (
    <div className="viz">
      {/* toolbar */}
      <div className="viz__toolbar">
        <div className="viz__modes">
          {(['wall', 'agent', 'goal', 'erase'] as const).map(m => (
            <button
              key={m}
              className={`viz__mode-btn ${grid.mode === m ? 'viz__mode-btn--active' : ''}`}
              onClick={() => grid.setMode(m)}
            >
              {m}
            </button>
          ))}
        </div>

        <div className="viz__toolbar-sep" />

        <button className="viz__btn" onClick={grid.clearWalls}>clear walls</button>
        <button className="viz__btn" onClick={grid.clearAll}>clear all</button>

        <div className="viz__toolbar-sep" />

        <div className="viz__grid-size">
          <input
            className="viz__size-input"
            type="number"
            min={2} max={50}
            value={rowsInput}
            onChange={e => setRowsInput(e.target.value)}
            onBlur={applyGridSize}
            onKeyDown={e => e.key === 'Enter' && applyGridSize()}
            title="rows"
          />
          <span className="viz__size-sep">×</span>
          <input
            className="viz__size-input"
            type="number"
            min={2} max={50}
            value={colsInput}
            onChange={e => setColsInput(e.target.value)}
            onBlur={applyGridSize}
            onKeyDown={e => e.key === 'Enter' && applyGridSize()}
            title="cols"
          />
        </div>

        <div className="viz__toolbar-sep" />

        <button className="viz__btn" onClick={handleExport}>export yaml</button>
        <button className="viz__btn" onClick={() => setShowImport(v => !v)}>
          {showImport ? 'cancel' : 'load schedule'}
        </button>

        <button
          className={`viz__solve-btn ${solveStatus === 'solving' ? 'viz__solve-btn--loading' : ''}`}
          onClick={handleSolve}
          disabled={solveStatus === 'solving'}
        >
          {solveStatus === 'solving' ? 'solving...' : 'run solver'}
        </button>
      </div>

      {/* import panel */}
      {showImport && (
        <div className="viz__import">
          <textarea
            className="viz__import-ta"
            placeholder="paste output yaml here..."
            value={importText}
            onChange={e => setImportText(e.target.value)}
          />
          <button className="viz__btn viz__btn--accent" onClick={handleImport}>parse &amp; animate</button>
        </div>
      )}

      {/* main: canvas + sidebar */}
      <div className="viz__main">
        <div className="viz__canvas-wrap">
          <GridCanvas
            rows={rows}
            cols={cols}
            walls={grid.walls}
            agents={grid.agents}
            mode={grid.mode}
            pendingGoalAgent={grid.pendingGoalAgent}
            animPositions={animPositions}
            onWall={grid.addWall}
            onRemoveWall={grid.removeWall}
            onAgentPlace={(r, c) => { grid.addAgent(r, c); grid.setMode('goal') }}
            onGoalPlace={(r, c) => {
              if (!grid.pendingGoalAgent) return
              grid.setAgentGoal(grid.pendingGoalAgent.id, r, c)
              const stillPending = grid.agents.find(a =>
                a.id !== grid.pendingGoalAgent!.id &&
                a.start[0] === a.goal[0] && a.start[1] === a.goal[1]
              )
              if (!stillPending) grid.setMode('wall')
            }}
            onErase={grid.eraseCell}
          />
        </div>

        {/* sidebar: status + playback + agents */}
        <div className="viz__sidebar">
          <div className="viz__status">
            <span className={`viz__status-dot viz__status-dot--${solveStatus}`} />
            <span className="viz__status-msg">{statusMsg}</span>
            {cost !== null && solveStatus === 'done' && (
              <span className="viz__cost">cost: {cost}</span>
            )}
          </div>

          <div className="viz__playback">
            <div className="viz__playback-btns">
              <button
                className="viz__play-btn"
                onClick={anim.playing ? anim.stop : anim.play}
                disabled={!schedule}
              >
                {anim.playing ? '⏸' : '▶'}
              </button>
              <button className="viz__step-btn" onClick={() => anim.step(-1)} disabled={!schedule}>−1</button>
              <button className="viz__step-btn" onClick={() => anim.step(1)}  disabled={!schedule}>+1</button>
              <button className="viz__step-btn" onClick={anim.reset}          disabled={!schedule}>↺</button>
              <select
                className="viz__speed"
                value={anim.speed}
                onChange={e => anim.setSpeed(+e.target.value)}
              >
                {SPEED_OPTIONS.map(o => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div className="viz__playback-timeline">
              <input
                type="range"
                className="viz__timeline"
                min={0}
                max={maxT || 0}
                value={anim.t}
                onChange={e => anim.scrub(+e.target.value)}
                disabled={!schedule}
              />
              <span className="viz__t-label">t={anim.t}{maxT ? `/${maxT}` : ''}</span>
            </div>
          </div>

          {grid.agents.length > 0 && (
            <div className="viz__agents">
              {grid.agents.map(a => (
                <div key={a.id} className="viz__agent-row">
                  <span className="viz__agent-num">{a.id}</span>
                  <span className="viz__agent-info">
                    [{a.start[0]},{a.start[1]}]
                    <span className="viz__agent-arrow">→</span>
                    {a.goal[0] === a.start[0] && a.goal[1] === a.start[1]
                      ? <span className="viz__agent-nogoal">no goal</span>
                      : `[${a.goal[0]},${a.goal[1]}]`}
                  </span>
                  <button className="viz__agent-del" onClick={() => grid.removeAgent(a.id)}>×</button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
