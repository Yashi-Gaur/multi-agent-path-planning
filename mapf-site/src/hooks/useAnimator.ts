import { useState, useRef, useCallback } from 'react'
import { useAnimationFrame } from 'framer-motion'
import type { Schedule } from '../types/mapf'

export function useAnimator(schedule: Schedule | null, maxT: number) {
  const [playing, setPlaying] = useState(false)
  const [speed,   setSpeed]   = useState(300)   // ms per step
  const [tFloat,  setTFloat]  = useState(0)     // float — triggers re-render every frame

  const tFloatRef  = useRef(0)
  const speedRef   = useRef(150)
  const maxTRef    = useRef(maxT)
  const playingRef = useRef(false)

  speedRef.current = speed
  maxTRef.current  = maxT

  // framer-motion drives this every frame while mounted
  useAnimationFrame((_time, delta) => {
    if (!playingRef.current) return
    const next = tFloatRef.current + delta / speedRef.current
    if (next >= maxTRef.current) {
      tFloatRef.current = maxTRef.current
      playingRef.current = false
      setPlaying(false)
      setTFloat(maxTRef.current)
      return
    }
    tFloatRef.current = next
    setTFloat(next)
  })

  const play = useCallback(() => {
    if (!schedule) return
    playingRef.current = true
    setPlaying(true)
  }, [schedule])

  const stop = useCallback(() => {
    playingRef.current = false
    setPlaying(false)
  }, [])

  const reset = useCallback(() => {
    playingRef.current = false
    setPlaying(false)
    tFloatRef.current = 0
    setTFloat(0)
  }, [])

  const scrub = useCallback((val: number) => {
    playingRef.current = false
    setPlaying(false)
    tFloatRef.current = val
    setTFloat(val)
  }, [])

  const step = useCallback((delta: number) => {
    playingRef.current = false
    setPlaying(false)
    const next = Math.max(0, Math.min(maxTRef.current, Math.floor(tFloatRef.current) + delta))
    tFloatRef.current = next
    setTFloat(next)
  }, [])

  // Linearly interpolate between the two surrounding timesteps
  const getPositions = useCallback((): Record<string, { x: number; y: number }> => {
    if (!schedule) return {}
    const tf   = tFloatRef.current
    const t0   = Math.floor(tf)
    const frac = tf - t0
    const out: Record<string, { x: number; y: number }> = {}
    for (const [name, steps] of Object.entries(schedule)) {
      const a = steps[Math.min(t0,     steps.length - 1)]
      const b = steps[Math.min(t0 + 1, steps.length - 1)]
      out[name] = {
        x: a.x + (b.x - a.x) * frac,
        y: a.y + (b.y - a.y) * frac,
      }
    }
    return out
  }, [schedule])

  return { t: Math.floor(tFloat), playing, speed, setSpeed, play, stop, reset, scrub, step, getPositions }
}
