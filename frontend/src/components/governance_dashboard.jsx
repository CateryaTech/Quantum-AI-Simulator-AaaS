/**
 * governance_dashboard.jsx — AI Governance Council Dashboard
 * ===========================================================
 * Institutional-tier governance interface for Quantum-Ethical AI AaaS.
 *
 * Panels:
 *   1. Overview — KPI cards, risk pulse, recent activity
 *   2. HITL Queue — Human-in-the-loop approval queue
 *   3. Policy Studio — Threshold management & compliance rules
 *   4. DAO Governance — On-chain proposal voting
 *   5. Agent Monitor — Real-time CrewAI agent status
 *   6. AIBOM — AI Bill of Materials transparency view
 *
 * Design: Dark command-center aesthetic. Monospace + geometric.
 * No external CSS frameworks — fully self-contained Tailwind + inline styles.
 *
 * Author : Ary HH <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 * License: MIT
 */

import React, {
  useState, useEffect, useCallback, useRef, useMemo
} from 'react'

// ─── Colour tokens ─────────────────────────────────────────────────────────────
const C = {
  bg:        '#080c14',
  surface:   '#0d1420',
  border:    '#1a2440',
  accent:    '#00d4ff',
  accentDim: '#0096b4',
  green:     '#00ff88',
  amber:     '#ffaa00',
  red:       '#ff3d5e',
  purple:    '#a855f7',
  text:      '#e2eaf8',
  muted:     '#5a7a9a',
  overlay:   'rgba(0,212,255,0.06)',
}

// ─── Inline style helpers ──────────────────────────────────────────────────────
const card  = (extra = {}) => ({
  background: C.surface,
  border: `1px solid ${C.border}`,
  borderRadius: 8,
  padding: '20px 24px',
  ...extra,
})
const pill = (color) => ({
  display: 'inline-block',
  padding: '2px 10px',
  borderRadius: 20,
  fontSize: 11,
  fontWeight: 600,
  letterSpacing: '0.05em',
  background: color + '22',
  color,
  border: `1px solid ${color}44`,
})

// ─── Fonts ─────────────────────────────────────────────────────────────────────
const FONT_MONO  = "'JetBrains Mono', 'Fira Code', monospace"
const FONT_LABEL = "'Syne', 'Space Grotesk', sans-serif"

// ═══════════════════════════════════════════════════════════════════════════════
//  Mock data  (replace with real API calls in production)
// ═══════════════════════════════════════════════════════════════════════════════

const MOCK_HITL_QUEUE = [
  { id:'hl-001', type:'deployment', title:'QAOA Portfolio Optimizer v2.3', risk:'HIGH',
    sector:'finance', submitted:'2026-03-01T09:12:00Z', submitter:'analyst@acmecorp.com',
    description:'EU AI Act Annex III — requires governance approval before production deploy.',
    sim_id:'sim-4892', score:64, details:{ bias:0.72, epsilon:0.35, n_qubits:10 } },
  { id:'hl-002', type:'parameter_change', title:'Raise bias threshold: 0.80 → 0.85', risk:'MEDIUM',
    sector:'healthcare', submitted:'2026-03-01T11:30:00Z', submitter:'compliance@healthtech.io',
    description:'Client requests stricter bias threshold for HIPAA conformance in diagnostic model.',
    sim_id:'sim-4901', score:78, details:{ old:0.80, new:0.85, reason:'HIPAA enhanced' } },
  { id:'hl-003', type:'certificate', title:'NFT Certificate — LiH Drug Discovery Model', risk:'LOW',
    sector:'healthcare', submitted:'2026-03-01T14:05:00Z', submitter:'researcher@pharmlab.de',
    description:'Automated certificate pending governance sign-off (Institutional tier).',
    sim_id:'sim-4877', score:91, details:{ chain:'base', token_id:2847 } },
  { id:'hl-004', type:'escalation', title:'Toxicity Alert — Quantum NN Output', risk:'CRITICAL',
    sector:'hr', submitted:'2026-03-02T07:44:00Z', submitter:'system@platform',
    description:'Anomaly detector flagged toxicity_level=0.72. Auto-escalated per policy.',
    sim_id:'sim-4910', score:31, details:{ toxicity:0.72, escalation_threshold:0.70 } },
]

const MOCK_DAO_PROPOSALS = [
  { id:1, category:'FeatureAddition', title:'Add GPT-4o integration to LLM audit layer',
    description:'Replace Groq Mixtral with GPT-4o for richer explainability in institutional tier.',
    state:'Active', for_votes:1840, against_votes:620, abstain_votes:180,
    end_time:'2026-03-08T00:00:00Z', ethics_impact:65, affected_sectors:'all',
    proposer:'0x3a2f...9c1b', ipfs_cid:'bafyrei4ab...' },
  { id:2, category:'ParameterUpdate', title:'Lower default epsilon_dp from 0.50 to 0.30',
    description:'Strengthen differential privacy default to align with GDPR 2026 guidelines.',
    state:'Active', for_votes:2200, against_votes:310, abstain_votes:90,
    end_time:'2026-03-07T00:00:00Z', ethics_impact:80, affected_sectors:'finance,healthcare',
    proposer:'0x9d1a...4e7f', ipfs_cid:'bafyrei7cd...' },
  { id:3, category:'ComplianceUpdate', title:'Add UAE PDPL compliance module',
    description:'New Gulf compliance module for institutional clients in UAE/GCC region.',
    state:'Succeeded', for_votes:1650, against_votes:200, abstain_votes:150,
    end_time:'2026-02-21T00:00:00Z', ethics_impact:55, affected_sectors:'general',
    proposer:'0x7c8b...2a3d', ipfs_cid:'bafyrei9ef...' },
  { id:4, category:'EthicsPolicy', title:'Mandatory adversarial testing for HR sector sims',
    description:'All HR quantum_nn simulations above 6 qubits must pass adversarial test.',
    state:'Queued', for_votes:990, against_votes:880, abstain_votes:130,
    end_time:'2026-02-28T00:00:00Z', ethics_impact:88, affected_sectors:'hr',
    proposer:'0x2e5c...8b1a', ipfs_cid:'bafyreia0gh...' },
]

const MOCK_AGENTS = [
  { id:'agt-sim', name:'Quantum Simulator', type:'simulation', status:'running',
    tasks_today:847, success_rate:99.4, last_active:'2s ago', memory_mb:312, cpu_pct:23 },
  { id:'agt-audit', name:'Ethical Auditor', type:'audit', status:'running',
    tasks_today:847, success_rate:98.8, last_active:'2s ago', memory_mb:218, cpu_pct:15 },
  { id:'agt-cert', name:'Certificate Agent', type:'blockchain', status:'running',
    tasks_today:124, success_rate:100, last_active:'18s ago', memory_mb:95, cpu_pct:4 },
  { id:'agt-llm', name:'LLM Analysis (Groq)', type:'llm', status:'running',
    tasks_today:389, success_rate:97.2, last_active:'5s ago', memory_mb:0, cpu_pct:0 },
  { id:'agt-anomaly', name:'Anomaly Detector', type:'monitoring', status:'idle',
    tasks_today:12, success_rate:100, last_active:'4m ago', memory_mb:156, cpu_pct:2 },
  { id:'agt-export', name:'Export Engine', type:'export', status:'idle',
    tasks_today:203, success_rate:99.0, last_active:'1m ago', memory_mb:88, cpu_pct:1 },
]

const MOCK_AIBOM = {
  system_id: 'qe-aas-prod-v2',
  version:   '2.0.0',
  created_at:'2026-01-15',
  components: [
    { id:'qsim-001', name:'Quantum Simulator (QuTiP)', category:'Model',
      version:'QuTiP 5.0 / Mock', risk:'Low', license:'MIT',
      bias_tested:true, privacy_reviewed:true, adversarial_tested:true,
      supplier:'Open Source', last_audit:'2026-02-01' },
    { id:'audit-001', name:'Ethical Auditor', category:'Service',
      version:'2.0.0', risk:'Medium', license:'Proprietary',
      bias_tested:true, privacy_reviewed:true, adversarial_tested:true,
      supplier:'CATERYA Tech', last_audit:'2026-02-15' },
    { id:'llm-001', name:'Groq Mixtral-8x7B', category:'LLM',
      version:'mixtral-8x7b-32768', risk:'Medium', license:'Apache 2.0',
      bias_tested:false, privacy_reviewed:true, adversarial_tested:false,
      supplier:'Groq Inc.', last_audit:'2026-01-20' },
    { id:'bc-001', name:'Web3.py / ERC-721', category:'Blockchain',
      version:'6.14.0', risk:'Low', license:'MIT',
      bias_tested:true, privacy_reviewed:false, adversarial_tested:false,
      supplier:'Ethereum Foundation', last_audit:'2026-01-10' },
    { id:'db-001', name:'PostgreSQL', category:'Database',
      version:'16.x', risk:'Low', license:'PostgreSQL License',
      bias_tested:false, privacy_reviewed:true, adversarial_tested:false,
      supplier:'PostgreSQL Global Dev Group', last_audit:'2026-01-05' },
    { id:'auth-001', name:'Auth0 / JWT', category:'Auth',
      version:'Auth0 SaaS', risk:'Low', license:'Commercial',
      bias_tested:false, privacy_reviewed:true, adversarial_tested:false,
      supplier:'Okta / Auth0', last_audit:'2026-01-12' },
  ],
}

const MOCK_POLICIES = [
  { id:'pol-001', name:'Global Bias Threshold',    key:'custom_bias_threshold', value:0.80, min:0.50, max:1.00, type:'float', last_changed:'2026-02-10', changed_by:'admin@caterya.com' },
  { id:'pol-002', name:'DP Epsilon Default',       key:'epsilon_dp',            value:0.50, min:0.01, max:2.00, type:'float', last_changed:'2026-01-28', changed_by:'compliance@caterya.com' },
  { id:'pol-003', name:'Escalation Threshold',     key:'escalation_threshold',  value:0.70, min:0.30, max:1.00, type:'float', last_changed:'2026-02-05', changed_by:'admin@caterya.com' },
  { id:'pol-004', name:'Max Qubits (Free Tier)',   key:'max_qubits_free',       value:6,    min:2,    max:8,    type:'int',   last_changed:'2025-12-01', changed_by:'admin@caterya.com' },
  { id:'pol-005', name:'Shots Default',            key:'shots_default',         value:1024, min:100,  max:10000,type:'int',   last_changed:'2025-11-15', changed_by:'admin@caterya.com' },
  { id:'pol-006', name:'Auto-certify Threshold',   key:'auto_cert_score',       value:80,   min:60,   max:100,  type:'int',   last_changed:'2026-01-03', changed_by:'admin@caterya.com' },
]

// ═══════════════════════════════════════════════════════════════════════════════
//  Sub-components
// ═══════════════════════════════════════════════════════════════════════════════

// ── Animated value ─────────────────────────────────────────────────────────────
function AnimVal({ value, prefix='', suffix='', color=C.accent }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    const target = Number(value)
    let cur = 0
    const step = target / 30
    const timer = setInterval(() => {
      cur += step
      if (cur >= target) { setDisplay(target); clearInterval(timer) }
      else setDisplay(Math.floor(cur))
    }, 16)
    return () => clearInterval(timer)
  }, [value])
  return (
    <span style={{ fontFamily: FONT_MONO, color, fontWeight: 700 }}>
      {prefix}{display.toLocaleString()}{suffix}
    </span>
  )
}

// ── Pulse dot ──────────────────────────────────────────────────────────────────
function PulseDot({ color = C.green, size = 8 }) {
  const [on, setOn] = useState(true)
  useEffect(() => {
    const t = setInterval(() => setOn(v => !v), 900)
    return () => clearInterval(t)
  }, [])
  return (
    <span style={{
      display: 'inline-block',
      width: size, height: size,
      borderRadius: '50%',
      background: on ? color : color + '44',
      boxShadow: on ? `0 0 8px ${color}` : 'none',
      transition: 'all 0.3s ease',
    }}/>
  )
}

// ── Risk badge ─────────────────────────────────────────────────────────────────
function RiskBadge({ risk }) {
  const map = {
    CRITICAL: C.red,  HIGH: C.amber,
    MEDIUM:   '#ff7a00', LOW: C.green, MINIMAL: C.green,
  }
  return <span style={pill(map[risk] || C.muted)}>{risk}</span>
}

// ── Progress bar ───────────────────────────────────────────────────────────────
function ProgressBar({ pct, color = C.accent, height = 4 }) {
  return (
    <div style={{ background: C.border, borderRadius: 2, height, overflow:'hidden' }}>
      <div style={{
        width: `${Math.min(100, pct)}%`, height: '100%',
        background: `linear-gradient(90deg, ${color}88, ${color})`,
        borderRadius: 2, transition:'width 0.8s ease',
      }}/>
    </div>
  )
}

// ── Score ring ─────────────────────────────────────────────────────────────────
function ScoreRing({ score, size = 48 }) {
  const color = score >= 80 ? C.green : score >= 60 ? C.amber : C.red
  const r = (size - 8) / 2
  const circ = 2 * Math.PI * r
  const dash = (score / 100) * circ
  return (
    <svg width={size} height={size}>
      <circle cx={size/2} cy={size/2} r={r} fill="none"
        stroke={C.border} strokeWidth={5}/>
      <circle cx={size/2} cy={size/2} r={r} fill="none"
        stroke={color} strokeWidth={5}
        strokeDasharray={`${dash} ${circ}`}
        strokeLinecap="round"
        transform={`rotate(-90 ${size/2} ${size/2})`}
        style={{ transition:'stroke-dasharray 1s ease' }}/>
      <text x={size/2} y={size/2+5} textAnchor="middle"
        fill={color} fontSize={12} fontFamily={FONT_MONO} fontWeight={700}>
        {score}
      </text>
    </svg>
  )
}

// ── Section header ─────────────────────────────────────────────────────────────
function SectionHead({ icon, title, count, color = C.accent }) {
  return (
    <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:20 }}>
      <span style={{ fontSize:20 }}>{icon}</span>
      <h2 style={{
        margin:0, fontSize:15, fontFamily: FONT_LABEL,
        fontWeight:700, color: C.text, letterSpacing:'0.08em', textTransform:'uppercase',
      }}>{title}</h2>
      {count !== undefined && (
        <span style={{
          ...pill(color), fontSize:10, marginLeft:'auto',
        }}>{count}</span>
      )}
    </div>
  )
}

// ─── Tabs ──────────────────────────────────────────────────────────────────────
const TABS = [
  { id:'overview',  icon:'◈',  label:'Overview'    },
  { id:'hitl',      icon:'⊕',  label:'HITL Queue'  },
  { id:'policy',    icon:'⋈',  label:'Policy'      },
  { id:'dao',       icon:'⬡',  label:'DAO Voting'  },
  { id:'agents',    icon:'⊙',  label:'Agents'      },
  { id:'aibom',     icon:'⊞',  label:'AIBOM'       },
]

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: Overview
// ═══════════════════════════════════════════════════════════════════════════════

function OverviewPanel({ hitlQueue, agents, daoProposals, userRole }) {
  const pending = hitlQueue.filter(h => h._status === 'pending').length
  const running = agents.filter(a => a.status === 'running').length
  const activeProposals = daoProposals.filter(d => d.state === 'Active').length
  const avgScore = Math.round(
    hitlQueue.reduce((s, h) => s + h.score, 0) / Math.max(hitlQueue.length, 1)
  )

  const kpis = [
    { label:'Pending Approvals', value:pending, color:C.amber,   suffix:'',    icon:'⊕' },
    { label:'Active Proposals',  value:activeProposals, color:C.purple, suffix:'', icon:'⬡' },
    { label:'Agents Online',     value:running, color:C.green,   suffix:'',    icon:'⊙' },
    { label:'Avg Ethics Score',  value:avgScore, color:C.accent,  suffix:'/100', icon:'◈' },
  ]

  const activity = [
    { time:'07:44', event:'CRITICAL escalation auto-triggered — sim-4910 toxicity=0.72', color:C.red },
    { time:'07:31', event:'DAO Proposal #2 passed quorum (2200 FOR vs 310 AGAINST)', color:C.purple },
    { time:'06:55', event:'Certificate NFT #2847 minted on Base — score 91/100', color:C.green },
    { time:'06:20', event:'Anomaly detector blocked user-8812 (rate abuse, 14 violations)', color:C.amber },
    { time:'05:50', event:'Policy change: epsilon_dp updated 0.50 → 0.50 (no change)', color:C.muted },
    { time:'04:10', event:'VQE LiH simulation approved by governance council', color:C.green },
  ]

  return (
    <div>
      {/* KPI row */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:16, marginBottom:24 }}>
        {kpis.map(k => (
          <div key={k.label} style={card({ position:'relative', overflow:'hidden' })}>
            <div style={{
              position:'absolute', top:0, left:0, right:0, height:2,
              background:`linear-gradient(90deg, transparent, ${k.color}, transparent)`
            }}/>
            <div style={{ fontSize:22, marginBottom:6 }}>{k.icon}</div>
            <div style={{ fontSize:28, fontFamily: FONT_MONO, color: k.color, fontWeight:700 }}>
              <AnimVal value={k.value} suffix={k.suffix} color={k.color}/>
            </div>
            <div style={{ fontSize:11, color:C.muted, marginTop:4, fontFamily:FONT_LABEL,
              textTransform:'uppercase', letterSpacing:'0.07em' }}>{k.label}</div>
          </div>
        ))}
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'1.4fr 1fr', gap:16 }}>
        {/* Activity feed */}
        <div style={card()}>
          <SectionHead icon="◉" title="Live Activity Feed"/>
          <div style={{ display:'flex', flexDirection:'column', gap:10 }}>
            {activity.map((a, i) => (
              <div key={i} style={{ display:'flex', gap:12, alignItems:'flex-start' }}>
                <span style={{ fontFamily:FONT_MONO, fontSize:11, color:C.muted,
                  minWidth:36, marginTop:1 }}>{a.time}</span>
                <div style={{ width:2, background: a.color + '66', borderRadius:1, minHeight:18 }}/>
                <span style={{ fontSize:12, color:C.text, lineHeight:1.5 }}>{a.event}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Agent health */}
        <div style={card()}>
          <SectionHead icon="⊙" title="Agent Health"/>
          <div style={{ display:'flex', flexDirection:'column', gap:14 }}>
            {agents.map(a => (
              <div key={a.id}>
                <div style={{ display:'flex', justifyContent:'space-between', marginBottom:4 }}>
                  <span style={{ fontSize:12, color:C.text }}>{a.name}</span>
                  <div style={{ display:'flex', alignItems:'center', gap:6 }}>
                    <PulseDot color={a.status==='running' ? C.green : C.muted} size={6}/>
                    <span style={{ fontSize:10, color: a.status==='running' ? C.green : C.muted }}>
                      {a.status}
                    </span>
                  </div>
                </div>
                <ProgressBar pct={a.success_rate} color={a.success_rate>97 ? C.green : C.amber}/>
                <div style={{ fontSize:10, color:C.muted, marginTop:3 }}>
                  {a.tasks_today.toLocaleString()} tasks · {a.success_rate}% success
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: HITL Queue
// ═══════════════════════════════════════════════════════════════════════════════

function HITLPanel({ queue, setQueue, userRole }) {
  const [selected, setSelected] = useState(null)
  const [note, setNote] = useState('')

  const canApprove = userRole === 'admin' || userRole === 'auditor'

  const act = useCallback((id, action) => {
    setQueue(prev => prev.map(item =>
      item.id === id
        ? { ...item, _status: action, _note: note, _actioned_by: userRole, _actioned_at: new Date().toISOString() }
        : item
    ))
    setSelected(null)
    setNote('')
  }, [note, userRole, setQueue])

  const pending = queue.filter(h => !h._status)
  const actioned = queue.filter(h => h._status)

  return (
    <div>
      <SectionHead icon="⊕" title="Human-in-the-Loop Approvals"
        count={`${pending.length} pending`} color={C.amber}/>

      {!canApprove && (
        <div style={{ ...card({ border:`1px solid ${C.amber}44`, background:`${C.amber}08` }),
          marginBottom:16, fontSize:12, color:C.amber }}>
          ⚠️ Your role ({userRole}) has view-only access. Approve/Reject requires admin or auditor.
        </div>
      )}

      {pending.map(item => (
        <div key={item.id} style={{
          ...card({ marginBottom:12, cursor:'pointer',
            border: selected?.id === item.id ? `1px solid ${C.accent}` : `1px solid ${C.border}` }),
        }} onClick={() => setSelected(selected?.id === item.id ? null : item)}>
          <div style={{ display:'flex', alignItems:'center', gap:12 }}>
            <ScoreRing score={item.score}/>
            <div style={{ flex:1 }}>
              <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:4 }}>
                <span style={{ fontSize:13, fontWeight:600, color:C.text }}>{item.title}</span>
                <RiskBadge risk={item.risk}/>
                <span style={pill(C.muted)}>{item.type}</span>
                <span style={pill(C.accentDim)}>{item.sector}</span>
              </div>
              <div style={{ fontSize:11, color:C.muted }}>
                {item.submitter} · {new Date(item.submitted).toLocaleString()}
              </div>
            </div>
          </div>

          {selected?.id === item.id && (
            <div style={{ marginTop:16, borderTop:`1px solid ${C.border}`, paddingTop:16 }}>
              <p style={{ fontSize:12, color:C.text, lineHeight:1.7, margin:'0 0 12px' }}>
                {item.description}
              </p>
              <div style={{ display:'flex', gap:8, flexWrap:'wrap', marginBottom:14 }}>
                {Object.entries(item.details).map(([k,v]) => (
                  <span key={k} style={{ fontFamily:FONT_MONO, fontSize:10,
                    color:C.accent, background:`${C.accent}11`, padding:'3px 8px', borderRadius:4 }}>
                    {k}: {String(v)}
                  </span>
                ))}
              </div>
              {canApprove && (
                <>
                  <textarea
                    value={note}
                    onChange={e => setNote(e.target.value)}
                    placeholder="Add governance note (optional)…"
                    rows={2}
                    style={{
                      width:'100%', background:C.bg, border:`1px solid ${C.border}`,
                      borderRadius:6, padding:'8px 12px', color:C.text, fontSize:12,
                      fontFamily:FONT_MONO, resize:'vertical', boxSizing:'border-box',
                      marginBottom:10, outline:'none',
                    }}
                  />
                  <div style={{ display:'flex', gap:10 }}>
                    <button onClick={e => { e.stopPropagation(); act(item.id, 'approved') }}
                      style={{ flex:1, padding:'9px 0', background:`${C.green}20`,
                        border:`1px solid ${C.green}44`, borderRadius:6, color:C.green,
                        fontSize:12, fontWeight:600, cursor:'pointer', letterSpacing:'0.05em' }}>
                      ✓ APPROVE
                    </button>
                    <button onClick={e => { e.stopPropagation(); act(item.id, 'rejected') }}
                      style={{ flex:1, padding:'9px 0', background:`${C.red}20`,
                        border:`1px solid ${C.red}44`, borderRadius:6, color:C.red,
                        fontSize:12, fontWeight:600, cursor:'pointer', letterSpacing:'0.05em' }}>
                      ✗ REJECT
                    </button>
                    <button onClick={e => { e.stopPropagation(); act(item.id, 'escalated') }}
                      style={{ padding:'9px 18px', background:`${C.amber}20`,
                        border:`1px solid ${C.amber}44`, borderRadius:6, color:C.amber,
                        fontSize:12, fontWeight:600, cursor:'pointer' }}>
                      ⬆ ESCALATE
                    </button>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      ))}

      {actioned.length > 0 && (
        <>
          <div style={{ fontSize:11, color:C.muted, margin:'20px 0 10px',
            textTransform:'uppercase', letterSpacing:'0.08em' }}>Actioned</div>
          {actioned.map(item => (
            <div key={item.id} style={card({ marginBottom:8, opacity:0.65 })}>
              <div style={{ display:'flex', alignItems:'center', gap:10 }}>
                <span style={{ fontSize:16 }}>
                  {item._status==='approved' ? '✅' : item._status==='rejected' ? '❌' : '⬆'}
                </span>
                <span style={{ fontSize:12, color:C.text }}>{item.title}</span>
                <span style={{ marginLeft:'auto', fontSize:10, color:C.muted }}>
                  {item._status} by {item._actioned_by}
                </span>
              </div>
            </div>
          ))}
        </>
      )}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: Policy Studio
// ═══════════════════════════════════════════════════════════════════════════════

function PolicyPanel({ userRole }) {
  const [policies, setPolicies] = useState(MOCK_POLICIES)
  const [editing, setEditing] = useState(null)
  const [tempVal, setTempVal] = useState('')
  const [saved, setSaved] = useState(null)

  const canEdit = userRole === 'admin'

  const save = (id) => {
    setPolicies(prev => prev.map(p =>
      p.id === id
        ? { ...p, value: Number(tempVal),
            last_changed: new Date().toISOString().split('T')[0],
            changed_by: `${userRole}@platform` }
        : p
    ))
    setSaved(id)
    setEditing(null)
    setTimeout(() => setSaved(null), 2500)
  }

  return (
    <div>
      <SectionHead icon="⋈" title="Platform Policy Studio" color={C.purple}/>

      {!canEdit && (
        <div style={{ ...card({ border:`1px solid ${C.border}`, marginBottom:16 }),
          fontSize:12, color:C.muted }}>
          View-only mode — admin role required to modify policies.
        </div>
      )}

      <div style={{ display:'flex', flexDirection:'column', gap:10 }}>
        {policies.map(pol => (
          <div key={pol.id} style={card({
            border: saved === pol.id ? `1px solid ${C.green}` : `1px solid ${C.border}`,
            transition:'border 0.4s',
          })}>
            <div style={{ display:'flex', alignItems:'center', gap:12 }}>
              <div style={{ flex:1 }}>
                <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                  <span style={{ fontSize:13, fontWeight:600, color:C.text }}>{pol.name}</span>
                  <span style={{ fontFamily:FONT_MONO, fontSize:10, color:C.muted }}>
                    {pol.key}
                  </span>
                  {saved === pol.id && (
                    <span style={{ fontSize:10, color:C.green }}>✓ saved</span>
                  )}
                </div>
                <div style={{ fontSize:10, color:C.muted, marginTop:3 }}>
                  Changed {pol.last_changed} by {pol.changed_by}
                </div>
              </div>

              {editing === pol.id ? (
                <div style={{ display:'flex', gap:6, alignItems:'center' }}>
                  <input
                    type="number" value={tempVal} min={pol.min} max={pol.max}
                    step={pol.type === 'float' ? 0.01 : 1}
                    onChange={e => setTempVal(e.target.value)}
                    style={{
                      width:90, background:C.bg, border:`1px solid ${C.accent}`,
                      borderRadius:4, padding:'4px 8px', color:C.accent,
                      fontFamily:FONT_MONO, fontSize:13, textAlign:'right',
                    }}
                  />
                  <button onClick={() => save(pol.id)} style={{
                    background:`${C.green}20`, border:`1px solid ${C.green}55`,
                    borderRadius:4, color:C.green, padding:'4px 10px',
                    fontSize:11, cursor:'pointer',
                  }}>Save</button>
                  <button onClick={() => setEditing(null)} style={{
                    background:'transparent', border:`1px solid ${C.border}`,
                    borderRadius:4, color:C.muted, padding:'4px 8px',
                    fontSize:11, cursor:'pointer',
                  }}>×</button>
                </div>
              ) : (
                <div style={{ display:'flex', alignItems:'center', gap:12 }}>
                  <span style={{ fontFamily:FONT_MONO, fontSize:18, color:C.accent, fontWeight:700 }}>
                    {pol.value}
                  </span>
                  <div style={{ fontSize:9, color:C.muted }}>
                    [{pol.min}–{pol.max}]
                  </div>
                  {canEdit && (
                    <button onClick={() => { setEditing(pol.id); setTempVal(String(pol.value)) }}
                      style={{ background:`${C.accent}15`, border:`1px solid ${C.accent}30`,
                        borderRadius:4, color:C.accent, padding:'4px 10px',
                        fontSize:11, cursor:'pointer' }}>
                      Edit
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* Visual slider */}
            <div style={{ marginTop:10 }}>
              <ProgressBar
                pct={((pol.value - pol.min) / (pol.max - pol.min)) * 100}
                color={C.purple} height={3}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: DAO Governance
// ═══════════════════════════════════════════════════════════════════════════════

function DAOPanel({ proposals, setProposals, userRole }) {
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState({ title:'', description:'', category:'FeatureAddition', ethics:50 })
  const [voted, setVoted] = useState({})

  const vote = (id, support) => {
    if (voted[id]) return
    setProposals(prev => prev.map(p => {
      if (p.id !== id) return p
      const update = { ...p }
      if (support === 1) update.for_votes += 100
      else if (support === 0) update.against_votes += 100
      else update.abstain_votes += 50
      return update
    }))
    setVoted(v => ({ ...v, [id]: support }))
  }

  const submit = () => {
    const newProp = {
      id: proposals.length + 1,
      ...form, state:'Active',
      for_votes:0, against_votes:0, abstain_votes:0,
      ethics_impact: form.ethics,
      affected_sectors:'general',
      proposer:`${userRole}@platform`,
      end_time: new Date(Date.now() + 7*24*3600*1000).toISOString(),
      ipfs_cid:`bafyrei${Math.random().toString(36).slice(2,10)}...`,
    }
    setProposals(prev => [newProp, ...prev])
    setShowCreate(false)
    setForm({ title:'', description:'', category:'FeatureAddition', ethics:50 })
  }

  const stateColor = { Active:C.green, Succeeded:C.accent, Queued:C.amber, Defeated:C.red, Executed:C.muted }

  return (
    <div>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
        <SectionHead icon="⬡" title="DAO Governance" color={C.purple}/>
        {(userRole === 'admin' || userRole === 'auditor') && (
          <button onClick={() => setShowCreate(!showCreate)} style={{
            background:`${C.purple}20`, border:`1px solid ${C.purple}44`,
            borderRadius:6, color:C.purple, padding:'8px 16px',
            fontSize:12, fontWeight:600, cursor:'pointer',
          }}>
            + New Proposal
          </button>
        )}
      </div>

      {showCreate && (
        <div style={card({ marginBottom:16, border:`1px solid ${C.purple}44` })}>
          <div style={{ fontSize:13, fontWeight:600, color:C.purple, marginBottom:14 }}>
            Create Governance Proposal
          </div>
          {[
            ['Title', 'title', 'text'],
            ['Description', 'description', 'textarea'],
          ].map(([label, key, type]) => (
            <div key={key} style={{ marginBottom:12 }}>
              <div style={{ fontSize:11, color:C.muted, marginBottom:4,
                textTransform:'uppercase', letterSpacing:'0.06em' }}>{label}</div>
              {type === 'textarea' ? (
                <textarea rows={3} value={form[key]}
                  onChange={e => setForm(f => ({ ...f, [key]:e.target.value }))}
                  style={{ width:'100%', background:C.bg, border:`1px solid ${C.border}`,
                    borderRadius:4, padding:'8px 10px', color:C.text, fontSize:12,
                    fontFamily:FONT_MONO, resize:'vertical', boxSizing:'border-box', outline:'none' }}/>
              ) : (
                <input type="text" value={form[key]}
                  onChange={e => setForm(f => ({ ...f, [key]:e.target.value }))}
                  style={{ width:'100%', background:C.bg, border:`1px solid ${C.border}`,
                    borderRadius:4, padding:'8px 10px', color:C.text, fontSize:12,
                    fontFamily:FONT_MONO, boxSizing:'border-box', outline:'none' }}/>
              )}
            </div>
          ))}
          <div style={{ display:'flex', gap:12, marginBottom:12 }}>
            <div style={{ flex:1 }}>
              <div style={{ fontSize:11, color:C.muted, marginBottom:4, textTransform:'uppercase' }}>
                Category
              </div>
              <select value={form.category} onChange={e => setForm(f => ({...f,category:e.target.value}))}
                style={{ width:'100%', background:C.bg, border:`1px solid ${C.border}`,
                  borderRadius:4, padding:'8px 10px', color:C.text, fontSize:12, outline:'none' }}>
                {['FeatureAddition','ParameterUpdate','FeeStructure','ComplianceUpdate','EthicsPolicy'].map(c => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div style={{ flex:1 }}>
              <div style={{ fontSize:11, color:C.muted, marginBottom:4, textTransform:'uppercase' }}>
                Ethics Impact (0–100)
              </div>
              <input type="number" min={0} max={100} value={form.ethics}
                onChange={e => setForm(f => ({...f,ethics:Number(e.target.value)}))}
                style={{ width:'100%', background:C.bg, border:`1px solid ${C.border}`,
                  borderRadius:4, padding:'8px 10px', color:C.accent, fontSize:12,
                  fontFamily:FONT_MONO, boxSizing:'border-box', outline:'none' }}/>
            </div>
          </div>
          <button onClick={submit} style={{
            background:`${C.purple}25`, border:`1px solid ${C.purple}55`,
            borderRadius:6, color:C.purple, padding:'9px 24px',
            fontSize:12, fontWeight:600, cursor:'pointer',
          }}>
            Submit Proposal On-Chain ⬡
          </button>
        </div>
      )}

      {proposals.map(prop => {
        const total = prop.for_votes + prop.against_votes + prop.abstain_votes || 1
        const forPct = Math.round((prop.for_votes / total) * 100)
        const againstPct = Math.round((prop.against_votes / total) * 100)
        const userVote = voted[prop.id]
        const daysLeft = Math.max(0, Math.round((new Date(prop.end_time) - Date.now()) / 86400000))

        return (
          <div key={prop.id} style={card({ marginBottom:14 })}>
            <div style={{ display:'flex', gap:10, marginBottom:12 }}>
              <div style={{ flex:1 }}>
                <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:4 }}>
                  <span style={{ fontSize:13, fontWeight:600, color:C.text }}>{prop.title}</span>
                  <span style={pill(stateColor[prop.state] || C.muted)}>{prop.state}</span>
                  <span style={pill(C.muted)}>{prop.category}</span>
                </div>
                <p style={{ fontSize:11, color:C.muted, margin:'0 0 8px', lineHeight:1.6 }}>
                  {prop.description}
                </p>
                <div style={{ fontSize:10, color:C.muted }}>
                  Proposer: <span style={{ fontFamily:FONT_MONO, color:C.accent }}>{prop.proposer}</span>
                  &nbsp;·&nbsp;Ethics Impact: <span style={{ color:C.amber }}>{prop.ethics_impact}</span>
                  &nbsp;·&nbsp;IPFS: <span style={{ fontFamily:FONT_MONO }}>{prop.ipfs_cid}</span>
                  {prop.state === 'Active' && <>&nbsp;·&nbsp;{daysLeft}d left</>}
                </div>
              </div>
            </div>

            {/* Vote bars */}
            <div style={{ marginBottom:12 }}>
              <div style={{ display:'flex', justifyContent:'space-between', marginBottom:4 }}>
                <span style={{ fontSize:10, color:C.green }}>FOR {prop.for_votes.toLocaleString()}</span>
                <span style={{ fontSize:10, color:C.muted }}>
                  {total.toLocaleString()} total votes
                </span>
                <span style={{ fontSize:10, color:C.red }}>AGAINST {prop.against_votes.toLocaleString()}</span>
              </div>
              <div style={{ display:'flex', height:6, borderRadius:3, overflow:'hidden', background:C.bg }}>
                <div style={{ width:`${forPct}%`, background:C.green, transition:'width 0.6s' }}/>
                <div style={{ width:`${100-forPct-againstPct}%`, background:C.amber+'66' }}/>
                <div style={{ width:`${againstPct}%`, background:C.red, transition:'width 0.6s' }}/>
              </div>
            </div>

            {/* Vote buttons */}
            {prop.state === 'Active' && (
              <div style={{ display:'flex', gap:8 }}>
                {[[1,'FOR',C.green],[0,'AGAINST',C.red],[2,'ABSTAIN',C.muted]].map(([s,label,color]) => (
                  <button key={s} onClick={() => vote(prop.id, s)}
                    disabled={userVote !== undefined}
                    style={{
                      flex:1, padding:'7px 0', background: userVote === s ? `${color}30` : `${color}10`,
                      border:`1px solid ${userVote === s ? color : color+'44'}`,
                      borderRadius:5, color, fontSize:11, fontWeight:600, cursor:'pointer',
                      opacity: userVote !== undefined && userVote !== s ? 0.5 : 1,
                      transition:'all 0.2s',
                    }}>
                    {userVote === s ? '✓ ' : ''}{label}
                  </button>
                ))}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: Agent Monitor
// ═══════════════════════════════════════════════════════════════════════════════

function AgentPanel({ agents }) {
  const [tick, setTick] = useState(0)
  // Simulate live counters
  useEffect(() => {
    const t = setInterval(() => setTick(v => v + 1), 3000)
    return () => clearInterval(t)
  }, [])

  return (
    <div>
      <SectionHead icon="⊙" title="Agent Monitor" color={C.green}/>
      <div style={{ display:'grid', gridTemplateColumns:'repeat(2,1fr)', gap:14 }}>
        {agents.map(agent => {
          const simTasks = agent.tasks_today + (agent.status==='running' ? tick : 0)
          return (
            <div key={agent.id} style={card({ position:'relative' })}>
              <div style={{
                position:'absolute', top:0, left:0, right:0, height:2,
                background: agent.status==='running'
                  ? `linear-gradient(90deg, ${C.green}00, ${C.green}, ${C.green}00)`
                  : 'transparent',
                animation: agent.status==='running' ? 'scan 2s linear infinite' : 'none',
              }}/>

              <div style={{ display:'flex', justifyContent:'space-between', marginBottom:12 }}>
                <div>
                  <div style={{ fontSize:13, fontWeight:600, color:C.text }}>{agent.name}</div>
                  <div style={{ fontSize:10, color:C.muted, marginTop:2 }}>{agent.type}</div>
                </div>
                <div style={{ display:'flex', alignItems:'center', gap:6 }}>
                  <PulseDot color={agent.status==='running' ? C.green : C.muted}/>
                  <span style={{ fontSize:11, color:agent.status==='running' ? C.green : C.muted }}>
                    {agent.status}
                  </span>
                </div>
              </div>

              <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:10 }}>
                {[
                  ['Tasks Today', simTasks.toLocaleString(), C.accent],
                  ['Success Rate', `${agent.success_rate}%`, agent.success_rate>97 ? C.green : C.amber],
                  ['Memory', `${agent.memory_mb} MB`, C.muted],
                  ['Last Active', agent.last_active, C.muted],
                ].map(([label,val,color]) => (
                  <div key={label}>
                    <div style={{ fontSize:9, color:C.muted, textTransform:'uppercase',
                      letterSpacing:'0.07em', marginBottom:2 }}>{label}</div>
                    <div style={{ fontSize:13, fontFamily:FONT_MONO, color, fontWeight:600 }}>
                      {val}
                    </div>
                  </div>
                ))}
              </div>

              <div style={{ marginTop:12 }}>
                <ProgressBar
                  pct={agent.success_rate}
                  color={agent.success_rate > 97 ? C.green : C.amber}
                  height={3}
                />
              </div>
            </div>
          )
        })}
      </div>

      <style>{`
        @keyframes scan {
          0% { backgroundPosition: -200% 0 }
          100% { backgroundPosition: 200% 0 }
        }
      `}</style>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Panel: AIBOM
// ═══════════════════════════════════════════════════════════════════════════════

function AIBOMPanel() {
  const { system_id, version, created_at, components } = MOCK_AIBOM
  const riskColor = { Low:C.green, Medium:C.amber, High:C.red }

  return (
    <div>
      <SectionHead icon="⊞" title="AI Bill of Materials" color={C.accent}/>

      <div style={card({ marginBottom:16, display:'flex', gap:24 })}>
        {[
          ['System ID', system_id],
          ['Version',   version],
          ['Created',   created_at],
          ['Components', components.length],
        ].map(([k,v]) => (
          <div key={k}>
            <div style={{ fontSize:9, color:C.muted, textTransform:'uppercase',
              letterSpacing:'0.07em', marginBottom:3 }}>{k}</div>
            <div style={{ fontSize:14, fontFamily:FONT_MONO, color:C.accent, fontWeight:600 }}>{v}</div>
          </div>
        ))}
        <div style={{ marginLeft:'auto', display:'flex', gap:12, alignItems:'center' }}>
          <span style={pill(C.green)}>
            {components.filter(c=>c.bias_tested).length}/{components.length} bias-tested
          </span>
          <span style={pill(C.accent)}>
            {components.filter(c=>c.privacy_reviewed).length}/{components.length} privacy-reviewed
          </span>
        </div>
      </div>

      <div style={{ overflowX:'auto' }}>
        <table style={{ width:'100%', borderCollapse:'collapse', fontSize:12 }}>
          <thead>
            <tr>
              {['Component','Category','Version','Risk','License','Bias Tested','Privacy','Adv Test','Supplier','Last Audit'].map(h => (
                <th key={h} style={{ padding:'8px 12px', textAlign:'left', borderBottom:`1px solid ${C.border}`,
                  fontSize:10, color:C.muted, textTransform:'uppercase', letterSpacing:'0.06em',
                  fontWeight:600, fontFamily:FONT_LABEL, whiteSpace:'nowrap' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {components.map((c, i) => (
              <tr key={c.id} style={{ background: i%2===0 ? 'transparent' : `${C.accent}04` }}>
                <td style={{ padding:'10px 12px', color:C.text, fontWeight:600 }}>{c.name}</td>
                <td style={{ padding:'10px 12px', color:C.muted }}>{c.category}</td>
                <td style={{ padding:'10px 12px', fontFamily:FONT_MONO, color:C.accent, fontSize:11 }}>
                  {c.version}
                </td>
                <td style={{ padding:'10px 12px' }}>
                  <span style={pill(riskColor[c.risk]||C.muted)}>{c.risk}</span>
                </td>
                <td style={{ padding:'10px 12px', color:C.muted, fontSize:11 }}>{c.license}</td>
                <td style={{ padding:'10px 12px', textAlign:'center' }}>
                  <span style={{ color: c.bias_tested ? C.green : C.red }}>
                    {c.bias_tested ? '✓' : '✗'}
                  </span>
                </td>
                <td style={{ padding:'10px 12px', textAlign:'center' }}>
                  <span style={{ color: c.privacy_reviewed ? C.green : C.red }}>
                    {c.privacy_reviewed ? '✓' : '✗'}
                  </span>
                </td>
                <td style={{ padding:'10px 12px', textAlign:'center' }}>
                  <span style={{ color: c.adversarial_tested ? C.green : C.amber }}>
                    {c.adversarial_tested ? '✓' : '—'}
                  </span>
                </td>
                <td style={{ padding:'10px 12px', color:C.muted, fontSize:11 }}>{c.supplier}</td>
                <td style={{ padding:'10px 12px', fontFamily:FONT_MONO, color:C.muted, fontSize:10 }}>
                  {c.last_audit}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Root component
// ═══════════════════════════════════════════════════════════════════════════════

export default function GovernanceDashboard({
  userRole = 'admin',     // 'admin' | 'auditor' | 'viewer'
  apiBase  = '/api/v1',   // base URL for live API calls
}) {
  const [activeTab, setActiveTab] = useState('overview')
  const [hitlQueue, setHitlQueue] = useState(
    MOCK_HITL_QUEUE.map(h => ({ ...h, _status: null }))
  )
  const [daoProposals, setDaoProposals] = useState(MOCK_DAO_PROPOSALS)
  const [agents] = useState(MOCK_AGENTS)

  const pending = hitlQueue.filter(h => !h._status).length

  const TAB_LABELS = useMemo(() => TABS.map(t => ({
    ...t,
    badge: t.id === 'hitl' ? pending : undefined,
  })), [pending])

  return (
    <div style={{
      minHeight: '100vh',
      background: C.bg,
      color: C.text,
      fontFamily: FONT_LABEL,
    }}>
      {/* Google Fonts */}
      <link rel="preconnect" href="https://fonts.googleapis.com"/>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; }
        ::-webkit-scrollbar { width: 4px; height: 4px; }
        ::-webkit-scrollbar-track { background: ${C.bg}; }
        ::-webkit-scrollbar-thumb { background: ${C.border}; border-radius:2px; }
        button:disabled { cursor: not-allowed; }
        input:focus, textarea:focus, select:focus { outline: 1px solid ${C.accent}55 !important; }
      `}</style>

      {/* Header */}
      <div style={{
        borderBottom: `1px solid ${C.border}`,
        background: C.surface,
        padding: '0 32px',
        position: 'sticky', top:0, zIndex:100,
      }}>
        <div style={{
          display:'flex', alignItems:'center', gap:16,
          height:56, maxWidth:1440, margin:'0 auto',
        }}>
          {/* Logo mark */}
          <div style={{
            width:30, height:30, background:`${C.accent}20`,
            border:`1px solid ${C.accent}55`, borderRadius:6,
            display:'flex', alignItems:'center', justifyContent:'center',
            fontSize:14, color:C.accent,
          }}>⬡</div>

          <div>
            <div style={{ fontSize:14, fontWeight:700, letterSpacing:'0.05em' }}>
              QUANTUM-ETHICAL AI
            </div>
            <div style={{ fontSize:9, color:C.muted, letterSpacing:'0.15em',
              textTransform:'uppercase' }}>
              Governance Council Dashboard
            </div>
          </div>

          {/* Tabs */}
          <div style={{ display:'flex', gap:4, marginLeft:32 }}>
            {TAB_LABELS.map(t => (
              <button key={t.id} onClick={() => setActiveTab(t.id)}
                style={{
                  padding:'6px 14px', borderRadius:6, border:'none',
                  background: activeTab === t.id ? `${C.accent}18` : 'transparent',
                  color: activeTab === t.id ? C.accent : C.muted,
                  fontSize:12, fontWeight: activeTab === t.id ? 600 : 400,
                  cursor:'pointer', display:'flex', alignItems:'center', gap:6,
                  transition:'all 0.2s', position:'relative',
                }}>
                <span style={{ fontSize:14 }}>{t.icon}</span>
                {t.label}
                {t.badge > 0 && (
                  <span style={{
                    background: C.amber, color:'#000', borderRadius:10,
                    fontSize:9, fontWeight:700, padding:'1px 5px', lineHeight:1.4,
                  }}>{t.badge}</span>
                )}
              </button>
            ))}
          </div>

          {/* Role badge */}
          <div style={{ marginLeft:'auto', display:'flex', alignItems:'center', gap:10 }}>
            <PulseDot color={C.green} size={6}/>
            <span style={{ fontSize:11, color:C.muted }}>Live</span>
            <span style={pill(
              userRole==='admin' ? C.accent :
              userRole==='auditor' ? C.purple : C.muted
            )}>{userRole}</span>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div style={{ maxWidth:1440, margin:'0 auto', padding:'28px 32px' }}>
        {activeTab === 'overview' && (
          <OverviewPanel
            hitlQueue={hitlQueue} agents={agents}
            daoProposals={daoProposals} userRole={userRole}
          />
        )}
        {activeTab === 'hitl' && (
          <HITLPanel queue={hitlQueue} setQueue={setHitlQueue} userRole={userRole}/>
        )}
        {activeTab === 'policy' && <PolicyPanel userRole={userRole}/>}
        {activeTab === 'dao' && (
          <DAOPanel proposals={daoProposals} setProposals={setDaoProposals} userRole={userRole}/>
        )}
        {activeTab === 'agents' && <AgentPanel agents={agents}/>}
        {activeTab === 'aibom' && <AIBOMPanel/>}
      </div>
    </div>
  )
}
