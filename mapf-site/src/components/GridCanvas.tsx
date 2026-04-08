import { useRef, useEffect, useCallback, useState } from 'react'
import type { Agent } from '../types/mapf'
import type { EditorMode } from '../types/mapf'
import { cellKey } from '../hooks/useMapfGrid'

interface GridCanvasProps {
  rows: number
  cols: number
  walls: Set<number>
  agents: Agent[]
  mode: EditorMode
  pendingGoalAgent: Agent | null
  animPositions: Record<string, { x: number; y: number }> | null
  onWall: (r: number, c: number) => void
  onRemoveWall: (r: number, c: number) => void
  onAgentPlace: (r: number, c: number) => void
  onGoalPlace: (r: number, c: number) => void
  onErase: (r: number, c: number) => void
}

export default function GridCanvas({
  rows, cols,
  walls, agents, mode, pendingGoalAgent,
  animPositions, onWall, onRemoveWall, onAgentPlace, onGoalPlace, onErase
}: GridCanvasProps) {
  const canvasRef  = useRef<HTMLCanvasElement>(null)
  const wrapperRef = useRef<HTMLDivElement>(null)
  const [cs, setCs] = useState(300)

  const mouseDown  = useRef(false)
  const hasDragged = useRef(false)
  const dragAddWall = useRef(true)

  // cs = largest cell size that fits all rows AND cols into the fixed container
  useEffect(() => {
    const wrapper = wrapperRef.current
    if (!wrapper) return
    const compute = () => {
      const { width, height } = wrapper.getBoundingClientRect()
      setCs(Math.min(width / cols, height / rows))
    }
    const ro = new ResizeObserver(compute)
    ro.observe(wrapper)
    compute()
    return () => ro.disconnect()
  }, [rows, cols])

  const draw = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const dpr = window.devicePixelRatio || 1
    const W = cols * cs
    const H = rows * cs
    const physW = Math.round(W * dpr)
    const physH = Math.round(H * dpr)

    if (canvas.width !== physW || canvas.height !== physH) {
      canvas.width  = physW
      canvas.height = physH
    }
    // scale so logical coords are in CSS pixels (0..W × 0..H)
    ctx.setTransform(physW / W, 0, 0, physH / H, 0, 0)
    ctx.clearRect(0, 0, W, H)

    // background
    ctx.fillStyle = '#0f0f12'
    ctx.fillRect(0, 0, W, H)

    // grid lines
    ctx.strokeStyle = 'rgba(255,255,255,0.04)'
    ctx.lineWidth = 1
    for (let r = 0; r <= rows; r++) {
      ctx.beginPath(); ctx.moveTo(0, r * cs); ctx.lineTo(W, r * cs); ctx.stroke()
    }
    for (let c = 0; c <= cols; c++) {
      ctx.beginPath(); ctx.moveTo(c * cs, 0); ctx.lineTo(c * cs, H); ctx.stroke()
    }

    // walls
    for (const k of walls) {
      const r = Math.floor(k / cols), c = k % cols
      ctx.fillStyle = '#2a2a32'
      ctx.fillRect(c * cs + 1, r * cs + 1, cs - 2, cs - 2)
      ctx.strokeStyle = 'rgba(255,255,255,0.04)'
      ctx.lineWidth = 0.5
      ctx.strokeRect(c * cs + 1.5, r * cs + 1.5, cs - 3, cs - 3)
    }

    // sizing scales with cell size
    const radius   = cs * 0.36
    const fontSize = Math.floor(cs * 0.33)
    const pad      = Math.floor(cs * 0.15)

    // goals (squares)
    for (const a of agents) {
      const [gr, gc] = a.goal
      if (gr === a.start[0] && gc === a.start[1]) continue
      const px = gc * cs, py = gr * cs
      ctx.strokeStyle = '#e8ff47'
      ctx.lineWidth = 1.5
      ctx.strokeRect(px + pad, py + pad, cs - pad * 2, cs - pad * 2)
      ctx.font = `bold ${fontSize}px 'DM Mono', monospace`
      ctx.fillStyle = '#e8ff47'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(String(a.id), px + cs / 2, py + cs / 2)
    }

    // agents
    const drawAgent = (px: number, py: number, label: string) => {
      ctx.beginPath()
      ctx.arc(px, py, radius, 0, Math.PI * 2)
      ctx.fillStyle = '#f0efe8'
      ctx.fill()
      ctx.font = `bold ${fontSize}px 'DM Mono', monospace`
      ctx.fillStyle = '#0a0a0b'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(label, px, py)
    }

    if (animPositions) {
      for (const a of agents) {
        const pos = animPositions[a.name]
        if (!pos) continue
        drawAgent(pos.y * cs + cs / 2, pos.x * cs + cs / 2, String(a.id))
      }
    } else {
      for (const a of agents) {
        const [sr, sc] = a.start
        drawAgent(sc * cs + cs / 2, sr * cs + cs / 2, String(a.id))
      }
    }

    // hint label for pending goal
    if (mode === 'goal' && pendingGoalAgent) {
      ctx.font = `11px 'DM Mono', monospace`
      ctx.fillStyle = '#e8ff47'
      ctx.textAlign = 'left'
      ctx.textBaseline = 'top'
      ctx.fillText(`set goal for agent ${pendingGoalAgent.id}`, 6, 6)
    }
  }, [rows, cols, cs, walls, agents, mode, pendingGoalAgent, animPositions])

  useEffect(() => { draw() }, [draw])

  const cellAt = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return null
    const rect = canvas.getBoundingClientRect()
    // rect is in CSS pixels; cs is also in CSS pixels — divide directly
    const c = Math.floor((e.clientX - rect.left) / (rect.width  / cols))
    const r = Math.floor((e.clientY - rect.top)  / (rect.height / rows))
    if (r < 0 || r >= rows || c < 0 || c >= cols) return null
    return { r, c }
  }

  const paintCell = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const cell = cellAt(e)
    if (!cell) return
    const { r, c } = cell
    const k = cellKey(r, c, cols)
    const onAgent = agents.some(a => a.start[0] === r && a.start[1] === c)
    if (mode === 'wall' && !onAgent) {
      if (dragAddWall.current && !walls.has(k)) onWall(r, c)
      else if (!dragAddWall.current && walls.has(k)) onRemoveWall(r, c)
    } else if (mode === 'erase') {
      onErase(r, c)
    }
  }

  const handleDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    mouseDown.current = true
    hasDragged.current = false
    const cell = cellAt(e)
    if (cell) dragAddWall.current = !walls.has(cellKey(cell.r, cell.c, cols))
  }

  const handleMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!mouseDown.current) return
    hasDragged.current = true
    paintCell(e)
  }

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (hasDragged.current) return
    const cell = cellAt(e)
    if (!cell) return
    const { r, c } = cell
    const k = cellKey(r, c, cols)
    const onAgent = agents.some(a => a.start[0] === r && a.start[1] === c)

    if (mode === 'agent' && !walls.has(k) && !onAgent) {
      onAgentPlace(r, c)
    } else if (mode === 'goal' && pendingGoalAgent && !walls.has(k)) {
      onGoalPlace(r, c)
    } else if (mode === 'wall' && !onAgent) {
      if (walls.has(k)) onRemoveWall(r, c)
      else onWall(r, c)
    } else if (mode === 'erase') {
      onErase(r, c)
    }
  }

  return (
    <div ref={wrapperRef} style={{ width: '100%', height: '100%' }}>
      <canvas
        ref={canvasRef}
        width={cols * cs}
        height={rows * cs}
        style={{ display: 'block', width: cols * cs, height: rows * cs, border: '1px solid rgba(255,255,255,0.08)', borderRadius: 4 }}
        onMouseDown={handleDown}
        onMouseMove={handleMove}
        onMouseUp={(e) => { paintCell(e); mouseDown.current = false }}
        onMouseLeave={() => { mouseDown.current = false }}
        onClick={handleClick}
      />
    </div>
  )
}
