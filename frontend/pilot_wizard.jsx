/**
 * pilot_wizard.jsx — Pilot Program Onboarding Wizard & ROI Dashboard
 * ===================================================================
 * Two-in-one component for institutional trial programs:
 *
 *   Part A — Onboarding Wizard (5 steps)
 *     1. Organization profile & regulatory context
 *     2. Use-case selection & sector configuration
 *     3. Governance preferences (bias thresholds, DP ε, region)
 *     4. Integration setup (API key, webhooks, SDK choice)
 *     5. Pilot summary & launch
 *
 *   Part B — ROI Analytics Dashboard
 *     - Simulations run vs target
 *     - Ethical risk reduction metrics
 *     - Compliance cost savings calculator
 *     - Time-to-audit speedup
 *     - Carbon footprint reduction
 *     - NFT certificate issuance funnel
 *     - Month-over-month KPI trend charts (SVG)
 *
 * Usage:
 *   import { PilotWizard, ROIDashboard } from './pilot_wizard'
 *   <PilotWizard onComplete={(profile) => console.log(profile)}/>
 *   <ROIDashboard profile={completedProfile}/>
 *
 * Author : Ary HH <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 * License: MIT
 */

import React, { useState, useMemo, useCallback } from 'react'

// ── Design tokens ──────────────────────────────────────────────────────────────
const T = {
  bg:        '#f7f8fa',
  white:     '#ffffff',
  surface:   '#f0f2f7',
  border:    '#dde1f0',
  text:      '#1a2340',
  muted:     '#7a88a8',
  accent:    '#0052cc',
  accentLt:  '#e8f0ff',
  green:     '#00875a',
  greenLt:   '#e3f7ee',
  amber:     '#ff7a00',
  amberLt:   '#fff4e6',
  red:       '#d73a3a',
  purple:    '#6b21a8',
  purpleLt:  '#f3ecff',
}
const FONT = "'Plus Jakarta Sans', 'Inter', sans-serif"
const FONT_MONO = "'JetBrains Mono', monospace"

const s = {
  card: (extra={}) => ({
    background:T.white, border:`1px solid ${T.border}`,
    borderRadius:12, padding:'28px 32px', ...extra,
  }),
  label: { fontSize:12, fontWeight:600, color:T.muted, textTransform:'uppercase',
    letterSpacing:'0.07em', marginBottom:6 },
  input: {
    width:'100%', border:`1px solid ${T.border}`, borderRadius:8,
    padding:'10px 14px', fontSize:14, color:T.text,
    background:T.white, outline:'none', boxSizing:'border-box',
    fontFamily:FONT,
  },
  select: {
    width:'100%', border:`1px solid ${T.border}`, borderRadius:8,
    padding:'10px 14px', fontSize:14, color:T.text,
    background:T.white, outline:'none', cursor:'pointer',
  },
  primary: {
    background:T.accent, color:'#fff', border:'none', borderRadius:8,
    padding:'12px 28px', fontSize:14, fontWeight:600,
    cursor:'pointer', fontFamily:FONT,
  },
  ghost: {
    background:'transparent', color:T.muted, border:`1px solid ${T.border}`,
    borderRadius:8, padding:'12px 24px', fontSize:14, cursor:'pointer',
    fontFamily:FONT,
  },
}

// ── Sector presets ─────────────────────────────────────────────────────────────
const SECTOR_PRESETS = {
  finance:    { bias_threshold:0.80, epsilon_dp:0.50, region:'EU', sim_type:'qaoa', n_qubits:6 },
  healthcare: { bias_threshold:0.90, epsilon_dp:0.20, region:'EU', sim_type:'quantum_nn', n_qubits:6 },
  defi:       { bias_threshold:0.75, epsilon_dp:0.80, region:'GLOBAL', sim_type:'qaoa', n_qubits:4 },
  legal:      { bias_threshold:0.85, epsilon_dp:0.30, region:'EU', sim_type:'quantum_nn', n_qubits:4 },
  hr:         { bias_threshold:0.90, epsilon_dp:0.40, region:'EU', sim_type:'quantum_nn', n_qubits:4 },
  general:    { bias_threshold:0.80, epsilon_dp:0.50, region:'GLOBAL', sim_type:'qaoa', n_qubits:4 },
}

const USE_CASES = {
  finance:    ['Portfolio Optimization', 'Credit Scoring Audit', 'Fraud Detection Review', 'Algorithmic Trading Fairness'],
  healthcare: ['Diagnostic Model Audit', 'Drug Discovery (VQE)', 'Clinical Trial Bias Check', 'Patient Risk Stratification'],
  defi:       ['Smart Contract Fairness', 'MEV Analysis', 'Liquidity Pool Optimization', 'DAO Treasury Allocation'],
  legal:      ['Recidivism Model Audit', 'Contract Analysis', 'Sentencing Bias Review', 'Discovery Prioritization'],
  hr:         ['Resume Screening Audit', 'Performance Eval Fairness', 'Compensation Gap Analysis', 'Promotion Bias Check'],
  general:    ['Custom Quantum Audit', 'General Simulation', 'Research & Development', 'Compliance Review'],
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Wizard steps
// ═══════════════════════════════════════════════════════════════════════════════

const STEPS = [
  { id:1, label:'Organization',   icon:'🏛' },
  { id:2, label:'Use Case',       icon:'⚛' },
  { id:3, label:'Governance',     icon:'⚖' },
  { id:4, label:'Integration',    icon:'🔌' },
  { id:5, label:'Launch',         icon:'🚀' },
]

// ── Step components ────────────────────────────────────────────────────────────

function StepOrg({ data, onChange }) {
  const fields = [
    ['Organization Name', 'org_name', 'text', 'e.g. Acme Financial Group'],
    ['Primary Contact',   'contact',  'email','name@company.com'],
    ['Website',           'website',  'url',  'https://example.com'],
    ['Team Size',         'team_size','number','10'],
  ]
  return (
    <div>
      <Heading icon="🏛" title="Tell us about your organization"
        sub="This helps us tailor your pilot experience and compliance documentation."/>
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:18 }}>
        {fields.map(([label, key, type, placeholder]) => (
          <FormField key={key} label={label}>
            <input type={type} placeholder={placeholder} value={data[key]??''}
              onChange={e => onChange({[key]:e.target.value})} style={s.input}/>
          </FormField>
        ))}
        <FormField label="Industry Sector">
          <select value={data.sector??'finance'} onChange={e => onChange({sector:e.target.value})} style={s.select}>
            {Object.keys(SECTOR_PRESETS).map(sec => (
              <option key={sec} value={sec}>{sec.charAt(0).toUpperCase()+sec.slice(1)}</option>
            ))}
          </select>
        </FormField>
        <FormField label="Regulatory Region">
          <select value={data.region??'EU'} onChange={e => onChange({region:e.target.value})} style={s.select}>
            {['EU','US','UAE','GLOBAL'].map(r => <option key={r} value={r}>{r}</option>)}
          </select>
        </FormField>
      </div>
      <FormField label="How did you hear about us?" extra={{ marginTop:18 }}>
        <select value={data.referral??''} onChange={e => onChange({referral:e.target.value})} style={s.select}>
          <option value="">Select…</option>
          {['Partner referral','Academic paper','Conference','LinkedIn','Search engine','Other'].map(v => (
            <option key={v} value={v}>{v}</option>
          ))}
        </select>
      </FormField>
    </div>
  )
}

function StepUseCase({ data, onChange }) {
  const sector = data.sector ?? 'finance'
  const cases  = USE_CASES[sector] ?? USE_CASES.general
  const selected = data.use_cases ?? []
  const toggle = (uc) => {
    const next = selected.includes(uc) ? selected.filter(x=>x!==uc) : [...selected, uc]
    onChange({ use_cases: next })
  }
  return (
    <div>
      <Heading icon="⚛" title="Which use cases are you piloting?"
        sub={`Showing recommended cases for ${sector}. Select all that apply.`}/>
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:10 }}>
        {cases.map(uc => {
          const active = selected.includes(uc)
          return (
            <button key={uc} onClick={() => toggle(uc)} style={{
              padding:'14px 18px', borderRadius:10, textAlign:'left', cursor:'pointer',
              background: active ? T.accentLt : T.surface,
              border: `1px solid ${active ? T.accent : T.border}`,
              color: active ? T.accent : T.text,
              fontWeight: active ? 600 : 400, fontSize:14, fontFamily:FONT,
              transition:'all 0.15s',
            }}>
              <span style={{ marginRight:8 }}>{active ? '✓' : '○'}</span>
              {uc}
            </button>
          )
        })}
      </div>
      <FormField label="Pilot Duration" extra={{ marginTop:20 }}>
        <select value={data.pilot_days??30} onChange={e => onChange({pilot_days:Number(e.target.value)})} style={s.select}>
          {[14,30,60,90,180].map(d => <option key={d} value={d}>{d} days</option>)}
        </select>
      </FormField>
      <FormField label="Monthly Simulation Budget (audits/month)">
        <input type="number" min={10} max={10000} value={data.sim_budget??100}
          onChange={e => onChange({sim_budget:Number(e.target.value)})} style={s.input}/>
      </FormField>
    </div>
  )
}

function StepGovernance({ data, onChange }) {
  const sector  = data.sector ?? 'finance'
  const preset  = SECTOR_PRESETS[sector]
  const applyPreset = () => onChange({ ...preset })

  const sliders = [
    { key:'bias_threshold', label:'Bias Detection Threshold', min:0.5, max:1.0, step:0.01,
      help:'Min disparate impact ratio (0.8 = four-fifths rule). Higher = stricter.' },
    { key:'epsilon_dp', label:'Differential Privacy ε', min:0.01, max:2.0, step:0.01,
      help:'Lower ε = stronger privacy. Recommended: 0.3 for healthcare, 0.5 for finance.' },
    { key:'escalation_threshold', label:'Escalation Threshold', min:0.3, max:1.0, step:0.01,
      help:'Overall risk score above which human review is auto-triggered.' },
  ]

  return (
    <div>
      <Heading icon="⚖" title="Configure governance parameters"
        sub="These defaults apply to all simulations in your pilot."/>
      <button onClick={applyPreset} style={{
        ...s.ghost, marginBottom:20, fontSize:12, padding:'8px 16px',
        border:`1px dashed ${T.accent}`, color:T.accent, background:T.accentLt,
      }}>
        ⟳ Apply {sector} sector preset
      </button>

      {sliders.map(sl => (
        <FormField key={sl.key} label={`${sl.label}: ${Number(data[sl.key]??sl.min).toFixed(2)}`}
          help={sl.help} extra={{ marginBottom:20 }}>
          <input type="range" min={sl.min} max={sl.max} step={sl.step}
            value={data[sl.key]??sl.min}
            onChange={e => onChange({[sl.key]:Number(e.target.value)})}
            style={{ width:'100%', accentColor:T.accent }}/>
          <div style={{ display:'flex', justifyContent:'space-between', fontSize:10, color:T.muted }}>
            <span>{sl.min}</span><span>{sl.max}</span>
          </div>
        </FormField>
      ))}

      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:18 }}>
        <FormField label="Default Sim Type">
          <select value={data.sim_type??'qaoa'} onChange={e => onChange({sim_type:e.target.value})} style={s.select}>
            {['qaoa','vqe','quantum_nn'].map(t => <option key={t} value={t}>{t.toUpperCase()}</option>)}
          </select>
        </FormField>
        <FormField label="Default Qubits">
          <select value={data.n_qubits??4} onChange={e => onChange({n_qubits:Number(e.target.value)})} style={s.select}>
            {[2,4,6,8,10,12].map(n => <option key={n} value={n}>{n} qubits</option>)}
          </select>
        </FormField>
        <FormField label="Optimization Level">
          <select value={data.optimization_level??1} onChange={e => onChange({optimization_level:Number(e.target.value)})} style={s.select}>
            <option value={1}>Level 1 — No optimization (fastest)</option>
            <option value={2}>Level 2 — Gate cancellation</option>
            <option value={3}>Level 3 — Full synthesis (slowest)</option>
          </select>
        </FormField>
        <FormField label="Noise Model">
          <select value={data.noise_model??'none'} onChange={e => onChange({noise_model:e.target.value})} style={s.select}>
            {['none','depolarizing','amplitude_damping','phase_flip','thermal_relaxation'].map(m => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </FormField>
      </div>
    </div>
  )
}

function StepIntegration({ data, onChange }) {
  const [copied, setCopied] = useState(false)
  const apiKey = `qe_pilot_${data.org_name?.toLowerCase().replace(/\s/g,'_') ?? 'org'}_${Math.random().toString(36).slice(2,10)}`

  const copy = (text) => {
    navigator.clipboard?.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const snippet = `from quantum_ethical_sdk import QuantumEthicalClient

client = QuantumEthicalClient(api_key="${apiKey}")

result = client.run_pipeline(
    sim_type="${data.sim_type??'qaoa'}",
    n_qubits=${data.n_qubits??4},
    sector="${data.sector??'finance'}",
    custom_bias_threshold=${data.bias_threshold??0.80},
    epsilon_dp=${data.epsilon_dp??0.50},
    region_compliance="${data.region??'EU'}",
)`

  return (
    <div>
      <Heading icon="🔌" title="Set up your integration"
        sub="Your pilot API key and SDK configuration are ready."/>

      <div style={{ background:T.greenLt, border:`1px solid ${T.green}44`,
        borderRadius:10, padding:'14px 18px', marginBottom:20 }}>
        <div style={{ fontSize:12, color:T.green, fontWeight:600, marginBottom:4 }}>
          ✅ Your Pilot API Key
        </div>
        <div style={{ display:'flex', gap:10, alignItems:'center' }}>
          <code style={{ fontFamily:FONT_MONO, fontSize:13, color:T.text, flex:1,
            background:T.white, borderRadius:6, padding:'8px 12px',
            border:`1px solid ${T.border}` }}>
            {apiKey}
          </code>
          <button onClick={() => copy(apiKey)} style={{ ...s.ghost, padding:'8px 14px', fontSize:12 }}>
            {copied ? '✓ Copied' : 'Copy'}
          </button>
        </div>
        <div style={{ fontSize:11, color:T.muted, marginTop:6 }}>
          Rate limit: {data.sim_budget??100} simulations/month · Expires: {data.pilot_days??30} days from activation
        </div>
      </div>

      <FormField label="SDK Language">
        <select value={data.sdk??'python'} onChange={e => onChange({sdk:e.target.value})} style={s.select}>
          <option value="python">Python (pip install quantum-ethical-sdk)</option>
          <option value="javascript">JavaScript (npm install quantum-ethical-sdk)</option>
          <option value="api">REST API (direct HTTP)</option>
        </select>
      </FormField>

      <div style={{ marginTop:16, position:'relative' }}>
        <div style={s.label}>Quick-start code snippet</div>
        <pre style={{
          background:'#1a2340', color:'#e2eaf8', padding:'16px 18px',
          borderRadius:8, fontSize:12, fontFamily:FONT_MONO,
          overflowX:'auto', lineHeight:1.7, margin:0,
        }}>{snippet}</pre>
        <button onClick={() => copy(snippet)} style={{
          position:'absolute', top:28, right:10,
          ...s.ghost, padding:'5px 12px', fontSize:11, background:'#ffffff22',
          color:'#e2eaf8', border:'1px solid #ffffff22',
        }}>
          {copied ? '✓' : 'Copy'}
        </button>
      </div>

      <FormField label="Webhook URL (optional)" extra={{ marginTop:16 }}>
        <input type="url" placeholder="https://your-server.com/webhooks/qe-audit"
          value={data.webhook??''} onChange={e => onChange({webhook:e.target.value})} style={s.input}/>
      </FormField>
    </div>
  )
}

function StepLaunch({ data }) {
  const preset = SECTOR_PRESETS[data.sector??'general']
  const config = {
    'Organization':    data.org_name,
    'Sector':          data.sector,
    'Region':          data.region,
    'Use Cases':       (data.use_cases??[]).join(', ') || '—',
    'Pilot Duration':  `${data.pilot_days??30} days`,
    'Sim Budget':      `${data.sim_budget??100}/month`,
    'Bias Threshold':  data.bias_threshold ?? preset.bias_threshold,
    'Epsilon DP':      data.epsilon_dp ?? preset.epsilon_dp,
    'Escalation':      data.escalation_threshold ?? 0.70,
    'Sim Type':        data.sim_type ?? preset.sim_type,
    'Qubits':          data.n_qubits ?? preset.n_qubits,
    'SDK':             data.sdk ?? 'python',
  }

  return (
    <div>
      <Heading icon="🚀" title="Your pilot is ready to launch"
        sub="Review your configuration below, then activate your pilot."/>

      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginBottom:24 }}>
        {Object.entries(config).map(([k,v]) => (
          <div key={k} style={{ background:T.surface, borderRadius:8, padding:'12px 16px' }}>
            <div style={s.label}>{k}</div>
            <div style={{ fontSize:14, color:T.text, fontWeight:600, fontFamily:FONT_MONO }}>
              {String(v)}
            </div>
          </div>
        ))}
      </div>

      <div style={{ background:T.accentLt, border:`1px solid ${T.accent}44`,
        borderRadius:10, padding:'14px 18px' }}>
        <div style={{ fontSize:13, fontWeight:600, color:T.accent, marginBottom:4 }}>
          What happens next?
        </div>
        <ol style={{ margin:0, paddingLeft:20, fontSize:13, color:T.text, lineHeight:2 }}>
          <li>Your pilot API key activates immediately on launch.</li>
          <li>First simulation runs within 30 seconds of your first API call.</li>
          <li>Weekly ROI reports sent to {data.contact??'your email'}.</li>
          <li>Governance council access granted within 24 hours.</li>
          <li>Dedicated support via cateryatech@proton.me.</li>
        </ol>
      </div>
    </div>
  )
}

// ── Shared form helpers ────────────────────────────────────────────────────────
function Heading({ icon, title, sub }) {
  return (
    <div style={{ marginBottom:28 }}>
      <div style={{ fontSize:28, marginBottom:8 }}>{icon}</div>
      <h2 style={{ margin:'0 0 6px', fontSize:22, fontWeight:700, color:T.text }}>{title}</h2>
      <p style={{ margin:0, fontSize:14, color:T.muted }}>{sub}</p>
    </div>
  )
}

function FormField({ label, children, help, extra={} }) {
  return (
    <div style={{ marginBottom:18, ...extra }}>
      <div style={s.label}>{label}</div>
      {children}
      {help && <div style={{ fontSize:11, color:T.muted, marginTop:4 }}>{help}</div>}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  PilotWizard root
// ═══════════════════════════════════════════════════════════════════════════════

export function PilotWizard({ onComplete }) {
  const [step,   setStep]   = useState(1)
  const [data,   setData]   = useState({
    sector:'finance', region:'EU', pilot_days:30, sim_budget:100,
    bias_threshold:0.80, epsilon_dp:0.50, escalation_threshold:0.70,
    sim_type:'qaoa', n_qubits:4, optimization_level:1, noise_model:'none',
    sdk:'python',
  })

  const update = useCallback((patch) => setData(d => ({...d, ...patch})), [])
  const canProceed = step < STEPS.length
  const canBack    = step > 1

  const handleComplete = () => { onComplete && onComplete(data) }

  const StepComponents = [null, StepOrg, StepUseCase, StepGovernance, StepIntegration, StepLaunch]
  const ActiveStep = StepComponents[step]

  return (
    <div style={{ fontFamily:FONT, maxWidth:760, margin:'0 auto', padding:32 }}>
      <link rel="preconnect" href="https://fonts.googleapis.com"/>
      <style>{`@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
        * { box-sizing: border-box; }
        input:focus, select:focus, textarea:focus { border-color: ${T.accent} !important; outline:none !important; }
        button:active { opacity: 0.85; }
      `}</style>

      {/* Progress bar */}
      <div style={{ marginBottom:32 }}>
        <div style={{ display:'flex', gap:0, marginBottom:16 }}>
          {STEPS.map((st, i) => (
            <React.Fragment key={st.id}>
              <div style={{ display:'flex', flexDirection:'column', alignItems:'center', flex:1 }}>
                <div style={{
                  width:36, height:36, borderRadius:'50%',
                  background: step > st.id ? T.accent :
                              step === st.id ? T.accent : T.surface,
                  border: `2px solid ${step >= st.id ? T.accent : T.border}`,
                  display:'flex', alignItems:'center', justifyContent:'center',
                  fontSize:16, color: step >= st.id ? '#fff' : T.muted,
                  fontWeight:700, transition:'all 0.3s',
                }}>
                  {step > st.id ? '✓' : st.icon}
                </div>
                <div style={{ fontSize:10, color: step===st.id ? T.accent : T.muted,
                  marginTop:6, fontWeight: step===st.id ? 600 : 400, textAlign:'center' }}>
                  {st.label}
                </div>
              </div>
              {i < STEPS.length - 1 && (
                <div style={{ flex:1, height:2, marginTop:17, alignSelf:'flex-start',
                  background: step > st.id+1 ? T.accent : T.border,
                  transition:'background 0.3s',
                }}/>
              )}
            </React.Fragment>
          ))}
        </div>

        <div style={{ height:3, background:T.surface, borderRadius:2, overflow:'hidden' }}>
          <div style={{ height:'100%', borderRadius:2, background:T.accent,
            width:`${((step-1)/(STEPS.length-1))*100}%`, transition:'width 0.5s ease' }}/>
        </div>
      </div>

      {/* Step content */}
      <div style={s.card({ marginBottom:24 })}>
        <ActiveStep data={data} onChange={update}/>
      </div>

      {/* Navigation */}
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
        {canBack ? (
          <button onClick={() => setStep(s => s-1)} style={s.ghost}>← Back</button>
        ) : <div/>}
        <div style={{ fontSize:12, color:T.muted }}>Step {step} of {STEPS.length}</div>
        {canProceed ? (
          <button onClick={() => setStep(s => s+1)} style={s.primary}>
            Continue →
          </button>
        ) : (
          <button onClick={handleComplete} style={{ ...s.primary, background:T.green }}>
            🚀 Launch Pilot
          </button>
        )}
      </div>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
//  ROI Dashboard
// ═══════════════════════════════════════════════════════════════════════════════

// Synthetic ROI data generator
function generateROIData(profile) {
  const budget    = profile?.sim_budget ?? 100
  const duration  = profile?.pilot_days ?? 30
  const sector    = profile?.sector ?? 'finance'

  // Cost savings (traditional audit cost $2500/audit, QE = $99–499/mo + automated)
  const traditional_cost = budget * 2500
  const qe_cost = profile?.tier === 'institutional' ? 499 : 99
  const savings_mo = traditional_cost - qe_cost

  // Time savings (traditional: 3 days/audit, QE: ~2s)
  const time_saved_h = budget * 72       // 72h per audit saved

  // Carbon
  const co2_kg = budget * 0.000001 * 100 // negligible

  // Monthly trend (6 months mock)
  const months = ['Oct','Nov','Dec','Jan','Feb','Mar']
  const sims_trend = months.map((_,i) => Math.round(budget * (0.3 + i * 0.15)))
  const score_trend = [68, 71, 74, 78, 81, 84]
  const risk_trend  = [2.8, 2.4, 2.0, 1.6, 1.3, 1.1]

  return {
    sims_run: sims_trend[5],
    sims_target: budget,
    savings_monthly: savings_mo,
    savings_annual: savings_mo * 12,
    time_saved_hours: time_saved_h,
    avg_ethics_score: 84,
    risk_incidents_avoided: 3,
    certs_issued: Math.round(sims_trend[5] * 0.6),
    co2_saved_kg: parseFloat((budget * 0.12).toFixed(2)),
    months, sims_trend, score_trend, risk_trend,
  }
}

export function ROIDashboard({ profile }) {
  const roi = useMemo(() => generateROIData(profile), [profile])
  const sector = profile?.sector ?? 'finance'

  const kpis = [
    { label:'Monthly Savings', val:`$${roi.savings_monthly.toLocaleString()}`, color:T.green, icon:'💰', sub:'vs. manual audit workflow' },
    { label:'Time Saved',      val:`${roi.time_saved_hours}h`, color:T.accent, icon:'⏱', sub:'per month of audit labor' },
    { label:'Ethics Score',    val:`${roi.avg_ethics_score}/100`, color:T.purple, icon:'⚖', sub:'avg across all simulations' },
    { label:'Certs Issued',    val:roi.certs_issued, color:T.amber, icon:'🏅', sub:'blockchain-verified NFTs' },
    { label:'CO₂ Saved',       val:`${roi.co2_saved_kg} kg`, color:T.green, icon:'🌿', sub:'vs. traditional compute' },
    { label:'Incidents Avoided',val:roi.risk_incidents_avoided, color:T.red, icon:'🛡', sub:'high-risk escalations prevented' },
  ]

  return (
    <div style={{ fontFamily:FONT, background:T.bg, minHeight:'100vh', padding:32 }}>
      <style>{`@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');`}</style>

      {/* Header */}
      <div style={{ marginBottom:28 }}>
        <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:4 }}>
          <h1 style={{ margin:0, fontSize:24, fontWeight:700, color:T.text }}>
            Pilot ROI Dashboard
          </h1>
          <span style={{ background:T.accentLt, color:T.accent, borderRadius:20,
            padding:'3px 12px', fontSize:12, fontWeight:600 }}>
            {sector.toUpperCase()} · {profile?.pilot_days??30}d pilot
          </span>
        </div>
        <p style={{ margin:0, fontSize:14, color:T.muted }}>
          {profile?.org_name ?? 'Your Organization'} · Generated {new Date().toLocaleDateString()}
        </p>
      </div>

      {/* KPI grid */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:16, marginBottom:24 }}>
        {kpis.map(k => (
          <div key={k.label} style={s.card({ position:'relative', overflow:'hidden' })}>
            <div style={{ position:'absolute', top:0, left:0, right:0, height:3,
              background:`linear-gradient(90deg, ${k.color}44, ${k.color})` }}/>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:10 }}>
              <span style={{ fontSize:22 }}>{k.icon}</span>
              <span style={{ fontSize:22, fontFamily:FONT_MONO, fontWeight:700, color:k.color }}>
                {k.val}
              </span>
            </div>
            <div style={{ fontSize:13, fontWeight:600, color:T.text }}>{k.label}</div>
            <div style={{ fontSize:11, color:T.muted, marginTop:3 }}>{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts row */}
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:16, marginBottom:16 }}>
        <div style={s.card()}>
          <div style={{ fontSize:13, fontWeight:600, color:T.text, marginBottom:16 }}>
            Simulations Run / Month
          </div>
          <TrendChart data={roi.sims_trend} labels={roi.months} color={T.accent} height={140}/>
        </div>
        <div style={s.card()}>
          <div style={{ fontSize:13, fontWeight:600, color:T.text, marginBottom:16 }}>
            Average Ethics Score Trend
          </div>
          <TrendChart data={roi.score_trend} labels={roi.months} color={T.green} height={140} yMin={60} yMax={100}/>
        </div>
      </div>

      {/* Annual projection */}
      <div style={s.card({ background:T.accentLt, border:`1px solid ${T.accent}33` })}>
        <div style={{ display:'flex', alignItems:'center', gap:16, flexWrap:'wrap' }}>
          <div style={{ flex:1 }}>
            <div style={{ fontSize:15, fontWeight:700, color:T.accent }}>Annual ROI Projection</div>
            <div style={{ fontSize:13, color:T.muted, marginTop:4 }}>
              Based on {roi.sims_run.toLocaleString()} sims/month at {sector} sector pricing
            </div>
          </div>
          {[
            ['Annual Savings', `$${roi.savings_annual.toLocaleString()}`, T.green],
            ['Payback Period', '< 1 month', T.accent],
            ['ROI Multiple',   `${Math.round(roi.savings_annual / 499)}×`, T.purple],
          ].map(([label, val, color]) => (
            <div key={label} style={{ textAlign:'center', minWidth:120 }}>
              <div style={{ fontSize:24, fontWeight:700, color, fontFamily:FONT_MONO }}>{val}</div>
              <div style={{ fontSize:11, color:T.muted }}>{label}</div>
            </div>
          ))}
          <a href="mailto:cateryatech@proton.me?subject=Pilot%20Upgrade%20Inquiry" style={{
            ...s.primary, textDecoration:'none', display:'inline-block',
          }}>
            Upgrade to Production →
          </a>
        </div>
      </div>
    </div>
  )
}

// ── SVG trend line chart ───────────────────────────────────────────────────────
function TrendChart({ data, labels, color, height = 140, yMin, yMax }) {
  const W    = 400
  const H    = height - 20
  const padX = 30
  const padY = 10
  const min  = yMin ?? Math.min(...data)
  const max  = yMax ?? Math.max(...data)
  const range = Math.max(max - min, 1)

  const pts = data.map((v, i) => ({
    x: padX + (i / (data.length - 1)) * (W - padX * 2),
    y: padY + (1 - (v - min) / range) * (H - padY * 2),
  }))

  const pathD = pts.map((p, i) => `${i===0?'M':'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
  const areaD = pathD + ` L${pts[pts.length-1].x},${H} L${pts[0].x},${H} Z`

  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width:'100%', overflow:'visible' }}>
      {/* Area fill */}
      <path d={areaD} fill={color} opacity={0.08}/>
      {/* Line */}
      <path d={pathD} fill="none" stroke={color} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round"/>
      {/* Points */}
      {pts.map((p, i) => (
        <g key={i}>
          <circle cx={p.x} cy={p.y} r={4} fill={color} opacity={0.9}/>
          <text x={p.x} y={H+12} textAnchor="middle" fontSize={9} fill={T.muted} fontFamily={FONT}>
            {labels[i]}
          </text>
          <text x={p.x} y={p.y-8} textAnchor="middle" fontSize={9} fill={color} fontFamily={FONT_MONO}>
            {data[i]}
          </text>
        </g>
      ))}
      {/* Grid lines */}
      {[0.25, 0.5, 0.75].map(f => {
        const y = padY + f * (H - padY * 2)
        return <line key={f} x1={padX} y1={y} x2={W-padX} y2={y} stroke={T.border} strokeWidth={0.8} strokeDasharray="4"/>
      })}
    </svg>
  )
}
