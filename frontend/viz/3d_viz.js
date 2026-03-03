/**
 * 3d_viz.js — 3D Quantum Circuit Visualization
 * =============================================
 * Interactive Three.js visualization for quantum circuit states.
 * Exports a React component that renders:
 *   - 3D Bloch sphere per qubit with state vector arrows
 *   - Entanglement lines between correlated qubits
 *   - Gate application animation (CNOT, H, Rx, Ry, Rz)
 *   - Probability histogram bars in 3D space
 *   - Particle system for quantum noise visualization
 *   - Orbit controls (drag to rotate, scroll to zoom)
 *
 * Usage:
 *   import QuantumCircuit3D from './viz/3d_viz'
 *   <QuantumCircuit3D simResult={result} width={800} height={500}/>
 *
 * Deps: three (r128+), bundled via CDN fallback if not installed.
 *
 * Author : Ary HH <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 * License: MIT
 */

import React, {
  useRef, useEffect, useCallback, useState, useMemo
} from 'react'

// ── Lazy-load Three.js (works with npm install or CDN) ─────────────────────────
let THREE = null

async function loadThree() {
  if (THREE) return THREE
  if (typeof window !== 'undefined') {
    // Try npm import first
    try {
      THREE = await import('three')
      return THREE
    } catch (_) {}
    // CDN fallback
    await new Promise((resolve, reject) => {
      const s = document.createElement('script')
      s.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'
      s.onload = () => { THREE = window.THREE; resolve() }
      s.onerror = reject
      document.head.appendChild(s)
    })
  }
  return THREE
}

// ── Colour palette ─────────────────────────────────────────────────────────────
const PALETTE = {
  bg:          0x080c14,
  sphere:      0x0d1420,
  sphereEdge:  0x1a2440,
  arrow:       0x00d4ff,
  arrowGlow:   0x0096b4,
  entangle:    0xa855f7,
  gate_h:      0x00ff88,
  gate_cnot:   0xffaa00,
  gate_r:      0xff3d5e,
  bar_base:    0x00d4ff,
  bar_high:    0x00ff88,
  noise:       0x5a7a9a,
  axis_x:      0xff3d5e,
  axis_y:      0x00ff88,
  axis_z:      0x00d4ff,
  grid:        0x1a2440,
  qubit_label: 0xe2eaf8,
}

// ── Scene builder ──────────────────────────────────────────────────────────────

function buildScene(T, canvas, simResult) {
  const { n_qubits = 4, state_probabilities = [], sim_type = 'qaoa',
          fidelity = 0.9, noise_model = 'none', error_rate = 0 } = simResult || {}

  // Renderer
  const renderer = new T.WebGLRenderer({ canvas, antialias:true, alpha:true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.setSize(canvas.clientWidth, canvas.clientHeight)
  renderer.setClearColor(PALETTE.bg, 1)

  // Scene + camera
  const scene  = new T.Scene()
  const camera = new T.PerspectiveCamera(
    55, canvas.clientWidth / canvas.clientHeight, 0.1, 500
  )
  const nq = Math.min(n_qubits, 8)
  camera.position.set(nq * 1.5, nq * 1.2, nq * 2.5)
  camera.lookAt(nq * 0.7, 0, 0)

  // Soft ambient + directional
  scene.add(new T.AmbientLight(0x334466, 0.8))
  const dir = new T.DirectionalLight(0x00d4ff, 0.6)
  dir.position.set(5, 8, 5)
  scene.add(dir)

  // ── Helpers ──────────────────────────────────────────────────────────────────

  function makeBlochSphere(cx, cy, cz) {
    const group = new T.Group()

    // Wireframe sphere
    const sGeo  = new T.SphereGeometry(0.8, 16, 16)
    const sMat  = new T.MeshBasicMaterial({
      color:PALETTE.sphere, wireframe:true, transparent:true, opacity:0.18 })
    group.add(new T.Mesh(sGeo, sMat))

    // Equator ring
    const rGeo = new T.RingGeometry(0.8, 0.82, 64)
    const rMat = new T.MeshBasicMaterial({ color:PALETTE.sphereEdge, side:T.DoubleSide })
    group.add(new T.Mesh(rGeo, rMat))

    // Axes
    const axDirs = [[1,0,0,PALETTE.axis_x],[0,1,0,PALETTE.axis_y],[0,0,1,PALETTE.axis_z]]
    axDirs.forEach(([x,y,z,col]) => {
      const geo  = new T.CylinderGeometry(0.012, 0.012, 1.8, 6)
      const mat  = new T.MeshBasicMaterial({ color:col, transparent:true, opacity:0.4 })
      const mesh = new T.Mesh(geo, mat)
      // Align with direction
      mesh.position.set(x*0.9, y*0.9, z*0.9)
      if (x) mesh.rotation.z = Math.PI / 2
      if (z) mesh.rotation.x = Math.PI / 2
      group.add(mesh)
    })

    group.position.set(cx, cy, cz)
    return group
  }

  function makeStateArrow(theta, phi, length, color) {
    const dir = new T.Vector3(
      Math.sin(theta) * Math.cos(phi),
      Math.cos(theta),
      Math.sin(theta) * Math.sin(phi),
    ).normalize()
    const arrow = new T.ArrowHelper(dir, new T.Vector3(0,0,0), length, color, 0.18, 0.10)
    return arrow
  }

  function makeEntangleLine(posA, posB) {
    const points = []
    const mid = new T.Vector3().lerpVectors(posA, posB, 0.5)
    mid.y += 0.8
    const curve = new T.QuadraticBezierCurve3(posA, mid, posB)
    for (let i=0; i<=30; i++) points.push(curve.getPoint(i/30))
    const geo = new T.BufferGeometry().setFromPoints(points)
    const mat = new T.LineBasicMaterial({
      color:PALETTE.entangle, transparent:true, opacity:0.5,
      linewidth:1,
    })
    return new T.Line(geo, mat)
  }

  function makeProbBar(x, z, height, color) {
    const h = Math.max(0.04, height * 4)
    const geo = new T.BoxGeometry(0.4, h, 0.4)
    const mat = new T.MeshStandardMaterial({
      color, transparent:true, opacity:0.85, emissive:color, emissiveIntensity:0.2,
    })
    const mesh = new T.Mesh(geo, mat)
    mesh.position.set(x, h/2 - 1.6, z)
    return mesh
  }

  function makeNoiseParticles(count, spread) {
    const positions = new Float32Array(count * 3)
    for (let i = 0; i < count * 3; i++) {
      positions[i] = (Math.random() - 0.5) * spread
    }
    const geo = new T.BufferGeometry()
    geo.setAttribute('position', new T.BufferAttribute(positions, 3))
    const mat = new T.PointsMaterial({
      color:PALETTE.noise, size:0.03, transparent:true, opacity:0.4,
    })
    return new T.Points(geo, mat)
  }

  // ── Build qubits ──────────────────────────────────────────────────────────

  const spherePositions = []
  const sphereGroups    = []
  const arrows          = []

  for (let i = 0; i < nq; i++) {
    const cx = i * 2.2
    const cy = 0
    const cz = 0

    spherePositions.push(new T.Vector3(cx, cy, cz))
    const group = makeBlochSphere(cx, cy, cz)
    scene.add(group)
    sphereGroups.push(group)

    // State arrow: use probabilities to derive pseudo Bloch angles
    const pBase = state_probabilities[i] ?? (1 / nq)
    const theta = Math.acos(2 * pBase - 1)   // ∈ [0, π]
    const phi   = (i * 1.3 + (simResult?.circuit_params?.gamma ?? 0) * 2) % (2 * Math.PI)
    const arrowColor = new T.Color(PALETTE.arrow).lerp(new T.Color(PALETTE.gate_h), pBase)
    const arrow = makeStateArrow(theta, phi, 0.72, arrowColor.getHex())
    group.add(arrow)
    arrows.push({ arrow, theta, phi, speed: 0.003 + i * 0.001 })
  }

  // ── Entanglement lines ────────────────────────────────────────────────────
  const fid = simResult?.fidelity ?? 0.9
  for (let i = 0; i < nq - 1; i++) {
    if (fid > 0.7 || i === 0) {   // draw entanglement if high fidelity
      const line = makeEntangleLine(spherePositions[i], spherePositions[i+1])
      scene.add(line)
    }
  }

  // ── Probability histogram ──────────────────────────────────────────────────
  const probs = state_probabilities.slice(0, Math.min(16, nq * 2))
  const probMax = Math.max(...probs, 0.01)
  probs.forEach((p, idx) => {
    const color = p === probMax ? PALETTE.bar_high : PALETTE.bar_base
    const bar = makeProbBar(idx * 0.55 - probs.length * 0.27, nq * 2.4, p / probMax, color)
    scene.add(bar)
  })

  // ── Noise particles ────────────────────────────────────────────────────────
  if (noise_model !== 'none' && error_rate > 0) {
    const particleCount = Math.round(error_rate * 2000)
    const particles = makeNoiseParticles(particleCount, nq * 3)
    particles.position.set(nq * 0.9, 0, 0)
    scene.add(particles)
  }

  // ── Grid floor ────────────────────────────────────────────────────────────
  const gridHelper = new T.GridHelper(nq * 4, nq * 2, PALETTE.grid, PALETTE.grid)
  gridHelper.position.y = -1.8
  gridHelper.material.transparent = true
  gridHelper.material.opacity = 0.4
  scene.add(gridHelper)

  // ── Simple orbit control (no OrbitControls import needed) ─────────────────
  let isPointerDown = false
  let prevPointer   = { x:0, y:0 }
  let azimuth = 0, elevation = 0.3
  const radius = camera.position.length()
  const target = new T.Vector3(nq * 0.8, 0, 0)

  function updateCamera() {
    camera.position.x = target.x + radius * Math.cos(elevation) * Math.sin(azimuth)
    camera.position.y = target.y + radius * Math.sin(elevation)
    camera.position.z = target.z + radius * Math.cos(elevation) * Math.cos(azimuth)
    camera.lookAt(target)
  }

  canvas.addEventListener('pointerdown', e => {
    isPointerDown = true
    prevPointer = { x:e.clientX, y:e.clientY }
  })
  canvas.addEventListener('pointermove', e => {
    if (!isPointerDown) return
    azimuth   -= (e.clientX - prevPointer.x) * 0.006
    elevation  = Math.max(-1.2, Math.min(1.2, elevation + (e.clientY - prevPointer.y) * 0.006))
    prevPointer = { x:e.clientX, y:e.clientY }
    updateCamera()
  })
  canvas.addEventListener('pointerup', () => { isPointerDown = false })
  canvas.addEventListener('wheel', e => {
    // zoom
    const newR = Math.max(4, Math.min(50, radius + e.deltaY * 0.02))
    camera.position.normalize().multiplyScalar(newR)
    updateCamera()
  }, { passive:true })

  // ── Animation loop ────────────────────────────────────────────────────────
  let rafId = 0
  let t = 0

  function animate() {
    rafId = requestAnimationFrame(animate)
    t += 0.01

    // Rotate Bloch sphere groups gently
    sphereGroups.forEach((g, i) => {
      g.rotation.y = Math.sin(t * 0.3 + i * 0.8) * 0.05
    })

    // Precess state arrows
    arrows.forEach(({ arrow, theta, speed }, i) => {
      arrow.rotation.y += speed
    })

    renderer.render(scene, camera)
  }
  animate()

  // ── Resize handler ─────────────────────────────────────────────────────────
  function resize() {
    if (!canvas.parentElement) return
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
  }
  window.addEventListener('resize', resize)

  // Cleanup function
  return () => {
    cancelAnimationFrame(rafId)
    window.removeEventListener('resize', resize)
    renderer.dispose()
    scene.traverse(obj => {
      if (obj.geometry) obj.geometry.dispose()
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach(m => m.dispose())
        else obj.material.dispose()
      }
    })
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
//  React component
// ═══════════════════════════════════════════════════════════════════════════════

export default function QuantumCircuit3D({
  simResult = null,
  width     = '100%',
  height    = 480,
  className = '',
  style     = {},
}) {
  const canvasRef    = useRef(null)
  const cleanupRef   = useRef(null)
  const [loaded, setLoaded] = useState(false)
  const [error,  setError]  = useState(null)

  const nq = simResult?.n_qubits ?? 4

  const initScene = useCallback(async () => {
    const canvas = canvasRef.current
    if (!canvas) return

    // Cleanup previous scene
    if (cleanupRef.current) { cleanupRef.current(); cleanupRef.current = null }

    try {
      const T = await loadThree()
      if (!T) throw new Error('Three.js unavailable')
      setLoaded(true)
      cleanupRef.current = buildScene(T, canvas, simResult)
    } catch (e) {
      console.error('3D viz error:', e)
      setError(e.message)
    }
  }, [simResult])

  useEffect(() => {
    initScene()
    return () => { if (cleanupRef.current) cleanupRef.current() }
  }, [initScene])

  const meta = useMemo(() => {
    if (!simResult) return null
    const { sim_type, n_qubits, fidelity, noise_model, error_rate, entanglement_entropy } = simResult
    return [
      { label:'Sim Type',    val: sim_type?.toUpperCase() ?? '—'         },
      { label:'Qubits',      val: n_qubits ?? '—'                        },
      { label:'Fidelity',    val: fidelity  ? `${(fidelity*100).toFixed(1)}%` : '—' },
      { label:'Noise',       val: noise_model ?? 'none'                  },
      { label:'Error Rate',  val: error_rate ? `${(error_rate*100).toFixed(3)}%` : '0%' },
      { label:'VN Entropy',  val: entanglement_entropy?.toFixed(4) ?? '—' },
    ]
  }, [simResult])

  return (
    <div style={{
      position:'relative', background:'#080c14',
      borderRadius:10, overflow:'hidden',
      border:'1px solid #1a2440',
      width, height, ...style,
    }} className={className}>

      {/* Canvas */}
      <canvas ref={canvasRef} style={{ width:'100%', height:'100%', display:'block' }}/>

      {/* Loading overlay */}
      {!loaded && !error && (
        <div style={{
          position:'absolute', inset:0, display:'flex',
          alignItems:'center', justifyContent:'center',
          background:'#080c14ee', flexDirection:'column', gap:12,
        }}>
          <div style={{
            width:40, height:40, border:'2px solid #1a2440',
            borderTop:'2px solid #00d4ff', borderRadius:'50%',
            animation:'spin 0.8s linear infinite',
          }}/>
          <span style={{ fontSize:12, color:'#5a7a9a', fontFamily:'monospace' }}>
            Loading quantum scene…
          </span>
          <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
        </div>
      )}

      {/* Error state */}
      {error && (
        <div style={{
          position:'absolute', inset:0, display:'flex',
          alignItems:'center', justifyContent:'center',
          background:'#080c14ee', flexDirection:'column', gap:8, padding:24,
        }}>
          <div style={{ fontSize:24, marginBottom:8 }}>⚠️</div>
          <div style={{ fontSize:13, color:'#ff3d5e', fontWeight:600 }}>3D renderer unavailable</div>
          <div style={{ fontSize:11, color:'#5a7a9a', textAlign:'center', maxWidth:280 }}>
            {error}. Install Three.js: <code>npm install three</code>
          </div>
          <FallbackChart simResult={simResult}/>
        </div>
      )}

      {/* HUD overlay — top-left */}
      <div style={{
        position:'absolute', top:14, left:14,
        background:'rgba(8,12,20,0.85)', borderRadius:6, padding:'8px 12px',
        border:'1px solid #1a2440', backdropFilter:'blur(8px)',
      }}>
        <div style={{ fontSize:9, color:'#00d4ff', letterSpacing:'0.15em',
          textTransform:'uppercase', marginBottom:6, fontFamily:'monospace' }}>
          Quantum State Visualizer
        </div>
        {meta && (
          <div style={{ display:'grid', gridTemplateColumns:'auto auto', gap:'2px 16px' }}>
            {meta.map(m => (
              <React.Fragment key={m.label}>
                <span style={{ fontSize:9, color:'#5a7a9a', textTransform:'uppercase' }}>
                  {m.label}
                </span>
                <span style={{ fontSize:10, color:'#e2eaf8', fontFamily:'monospace' }}>
                  {m.val}
                </span>
              </React.Fragment>
            ))}
          </div>
        )}
      </div>

      {/* Controls hint — bottom right */}
      <div style={{
        position:'absolute', bottom:10, right:12, fontSize:9, color:'#2a4060',
        fontFamily:'monospace', textAlign:'right',
      }}>
        drag to rotate · scroll to zoom
      </div>

      {/* Legend */}
      <div style={{
        position:'absolute', top:14, right:14,
        background:'rgba(8,12,20,0.85)', borderRadius:6, padding:'8px 12px',
        border:'1px solid #1a2440', backdropFilter:'blur(8px)',
      }}>
        {[
          ['◉ Qubit',           '#00d4ff'],
          ['↗ State Vector',    '#00d4ff'],
          ['⌇ Entanglement',    '#a855f7'],
          ['▪ Prob. Bar',       '#00ff88'],
          ['· Noise Particles', '#5a7a9a'],
        ].map(([label, color]) => (
          <div key={label} style={{ display:'flex', alignItems:'center', gap:6, marginBottom:3 }}>
            <div style={{ width:8, height:8, borderRadius:'50%',
              background:color, boxShadow:`0 0 4px ${color}` }}/>
            <span style={{ fontSize:9, color:'#5a7a9a' }}>{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Fallback: 2D canvas chart when Three.js fails ─────────────────────────────
function FallbackChart({ simResult }) {
  const canvasRef = useRef(null)
  const probs = simResult?.state_probabilities ?? []

  useEffect(() => {
    const c = canvasRef.current
    if (!c || !probs.length) return
    const ctx = c.getContext('2d')
    const W = c.width, H = c.height
    ctx.clearRect(0,0,W,H)
    ctx.fillStyle = '#080c14'
    ctx.fillRect(0,0,W,H)
    const barW = (W - 40) / probs.length
    const max  = Math.max(...probs, 0.001)
    probs.forEach((p, i) => {
      const h = Math.round((p / max) * (H - 30))
      const hue = 180 + i * 20
      ctx.fillStyle = `hsl(${hue},100%,60%)`
      ctx.fillRect(20 + i * barW, H - 20 - h, barW - 2, h)
    })
    ctx.fillStyle = '#5a7a9a'
    ctx.font = '10px monospace'
    ctx.fillText('State Probabilities', 20, 14)
  }, [probs])

  return (
    <canvas ref={canvasRef} width={320} height={160}
      style={{ borderRadius:4, border:'1px solid #1a2440', marginTop:8 }}/>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Gate timeline strip (secondary component)
// ═══════════════════════════════════════════════════════════════════════════════

export function GateTimeline({ simResult, height = 80 }) {
  if (!simResult) return null
  const { sim_type, n_qubits = 4, circuit_params = {} } = simResult

  // Derive a gate list from sim metadata
  const gates = useMemo(() => {
    const g = []
    const nq = Math.min(n_qubits, 8)
    // Always: H gates on all qubits first
    for (let i = 0; i < nq; i++) g.push({ type:'H', qubit:i, step:0 })
    if (sim_type === 'qaoa') {
      // CNOT chain
      for (let i = 0; i < nq-1; i++) g.push({ type:'CX', qubit:i, target:i+1, step:1 })
      // Rz (problem unitary)
      for (let i = 0; i < nq; i++) g.push({ type:'Rz', qubit:i, step:2, angle:circuit_params.gamma?.toFixed(2) })
      // Rx (mixer)
      for (let i = 0; i < nq; i++) g.push({ type:'Rx', qubit:i, step:3, angle:circuit_params.beta?.toFixed(2) })
    } else if (sim_type === 'quantum_nn') {
      const layers = circuit_params.layers ?? 2
      for (let l = 0; l < layers; l++) {
        for (let q = 0; q < nq; q++) g.push({ type:'Ry', qubit:q, step:l*2+1 })
        for (let q = 0; q < nq-1; q++) g.push({ type:'CX', qubit:q, target:q+1, step:l*2+2 })
      }
    }
    return g
  }, [sim_type, n_qubits, circuit_params])

  const maxStep = Math.max(...gates.map(g => g.step), 1)
  const nq = Math.min(n_qubits, 8)
  const GATE_COLORS = { H:'#00ff88', CX:'#ffaa00', Rz:'#ff3d5e', Rx:'#00d4ff', Ry:'#a855f7' }
  const W_STEP = 56

  return (
    <div style={{
      background:'#0d1420', border:'1px solid #1a2440', borderRadius:8,
      padding:'12px 16px', overflowX:'auto',
    }}>
      <div style={{ fontSize:10, color:'#5a7a9a', marginBottom:8,
        textTransform:'uppercase', letterSpacing:'0.1em', fontFamily:'monospace' }}>
        Circuit Gate Timeline — {sim_type?.toUpperCase()} ({nq}q)
      </div>
      <svg width={W_STEP * (maxStep + 2)} height={height}>
        {/* Qubit lines */}
        {Array.from({length:nq}, (_,i) => (
          <g key={i}>
            <line x1={20} y1={14 + i*((height-20)/nq)}
              x2={W_STEP * (maxStep + 1.5)} y2={14 + i*((height-20)/nq)}
              stroke="#1a2440" strokeWidth={1}/>
            <text x={10} y={18 + i*((height-20)/nq)} fill="#5a7a9a"
              fontSize={9} fontFamily="monospace" textAnchor="middle">
              q{i}
            </text>
          </g>
        ))}

        {/* Gates */}
        {gates.map((g, idx) => {
          const x = 30 + g.step * W_STEP
          const y = 14 + g.qubit * ((height-20)/nq)
          const color = GATE_COLORS[g.type] ?? '#00d4ff'

          return (
            <g key={idx}>
              {g.type === 'CX' && g.target !== undefined ? (
                <>
                  <circle cx={x} cy={y} r={5} fill={color} opacity={0.9}/>
                  <line x1={x} y1={y} x2={x} y2={14+g.target*((height-20)/nq)}
                    stroke={color} strokeWidth={1.5} opacity={0.6}/>
                  <text x={x} y={14+g.target*((height-20)/nq)+4}
                    fill={color} fontSize={11} textAnchor="middle">⊕</text>
                </>
              ) : (
                <>
                  <rect x={x-12} y={y-8} width={24} height={14} rx={3}
                    fill={color+'22'} stroke={color} strokeWidth={0.8}/>
                  <text x={x} y={y+4} fill={color} fontSize={8}
                    textAnchor="middle" fontFamily="monospace">
                    {g.angle ? `${g.type}(${g.angle})` : g.type}
                  </text>
                </>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}
