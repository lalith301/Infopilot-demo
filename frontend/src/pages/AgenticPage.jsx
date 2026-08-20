import { useState } from 'react'
import { sendAgenticGoal } from '../api'
import { useAuth } from '../context/AuthContext'
import { Send, Workflow, Loader2, Route, Thermometer, BookOpen, CheckCircle2, AlertCircle } from 'lucide-react'

const SUGGESTIONS = [
  "Plan a 2 hour road trip and get the cabin ready for arrival",
  "I'm heading out in the cold — plan my route and warm up the car",
  "Plan a trip to the coast and explain how pre-conditioning works",
]

const AGENT_META = {
  coordinator: { icon: Workflow,    color: '#7C3AED', label: 'Coordinator' },
  trip:        { icon: Route,       color: '#2563EB', label: 'Trip Agent' },
  climate:     { icon: Thermometer, color: '#059669', label: 'Climate Agent' },
  manual:      { icon: BookOpen,    color: '#D97706', label: 'Manual Agent' },
}

function StepCard({ step, index }) {
  const meta = AGENT_META[step.agent] || AGENT_META.coordinator
  const Icon = meta.icon
  return (
    <div className="fade-up" style={{ display:'flex', gap:12, alignItems:'flex-start' }}>
      <div style={{ display:'flex', flexDirection:'column', alignItems:'center', flexShrink:0 }}>
        <div style={{ width:32,height:32,borderRadius:9,background:meta.color+'20',border:`1px solid ${meta.color}44`,display:'flex',alignItems:'center',justifyContent:'center' }}>
          <Icon size={15} color={meta.color}/>
        </div>
        <div style={{ width:1, flex:1, background:'var(--border)', marginTop:4, minHeight:16 }}/>
      </div>
      <div style={{ flex:1, minWidth:0, paddingBottom:8 }}>
        <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:6 }}>
          <span style={{ fontSize:11, fontWeight:700, color:meta.color, textTransform:'uppercase', letterSpacing:'0.05em' }}>
            Step {index+1} · {meta.label}
          </span>
          <span style={{ fontSize:11, color:'var(--dim)' }}>{step.action}</span>
        </div>
        <div style={{ background:'var(--surface)', border:'1px solid var(--border)', borderRadius:10, padding:'12px 14px' }}>
          <pre style={{ margin:0, fontSize:12, color:'var(--sub)', whiteSpace:'pre-wrap', wordBreak:'break-word', fontFamily:'ui-monospace, monospace', lineHeight:1.6 }}>
            {JSON.stringify(step.output, null, 2)}
          </pre>
        </div>
      </div>
    </div>
  )
}

export default function AgenticPage() {
  const [goal, setGoal]       = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult]   = useState(null)
  const [error, setError]     = useState('')
  const { updateTokens } = useAuth()

  const run = async (text) => {
    const g = (text || goal).trim()
    if (!g || loading) return
    setLoading(true); setError(''); setResult(null)
    try {
      const data = await sendAgenticGoal(g)
      if (data.error) { setError(data.error); return }
      setResult(data)
      if (data.tokens_remaining != null) updateTokens(data.tokens_remaining)
    } catch (e) {
      setError(e.response?.data?.error || e.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth:760, margin:'0 auto', padding:'32px 24px 60px' }}>
      <div style={{ marginBottom:28 }}>
        <div style={{ display:'inline-flex',alignItems:'center',gap:7,background:'rgba(124,58,237,0.1)',border:'1px solid rgba(124,58,237,0.3)',borderRadius:9999,padding:'5px 14px',marginBottom:16,fontSize:12,color:'#7C3AED',fontWeight:700 }}>
          <Workflow size={12}/>Agentic AI — Multi-Agent Demo
        </div>
        <h1 style={{ fontFamily:'"Fraunces"',fontWeight:700,fontSize:26,letterSpacing:'-0.02em',color:'var(--text)',marginBottom:8 }}>
          One goal, several cooperating agents
        </h1>
        <p style={{ fontSize:14,color:'var(--sub)',lineHeight:1.6,maxWidth:560 }}>
          This is different from the chat page. A coordinator breaks your goal into sub-goals,
          dispatches them to specialist agents (Trip, Climate, Manual), and later agents use
          earlier agents' outputs as their own input — that hand-off is what makes it agentic,
          not just one model answering one question.
        </p>
      </div>

      <div style={{ display:'flex', gap:8, marginBottom:12 }}>
        <input value={goal} onChange={e=>setGoal(e.target.value)}
          onKeyDown={e=>{ if (e.key==='Enter') run() }}
          placeholder="e.g. Plan a 2 hour road trip and get the cabin ready for arrival"
          disabled={loading}
          style={{ flex:1, background:'var(--muted)', border:'1px solid var(--border)', borderRadius:10, padding:'11px 14px', fontSize:14, color:'var(--text)', fontFamily:'"Plus Jakarta Sans"', outline:'none' }}/>
        <button onClick={()=>run()} disabled={!goal.trim()||loading}
          style={{ height:44,padding:'0 20px',borderRadius:10,background:goal.trim()&&!loading?'#7C3AED':'var(--muted)',color:goal.trim()&&!loading?'white':'var(--dim)',border:'none',fontFamily:'"Plus Jakarta Sans"',fontWeight:700,fontSize:13,cursor:goal.trim()&&!loading?'pointer':'not-allowed',display:'flex',alignItems:'center',gap:7,flexShrink:0 }}>
          {loading ? <Loader2 size={14} className="spin"/> : <Send size={14}/>}
          Run
        </button>
      </div>

      <div style={{ display:'flex', gap:8, flexWrap:'wrap', marginBottom:28 }}>
        {SUGGESTIONS.map(s => (
          <button key={s} onClick={()=>{ setGoal(s); run(s) }} disabled={loading}
            style={{ fontSize:12, color:'var(--sub)', background:'var(--surface)', border:'1px solid var(--border)', borderRadius:9999, padding:'6px 12px', cursor:'pointer' }}>
            {s}
          </button>
        ))}
      </div>

      {error && (
        <div style={{ display:'flex',alignItems:'center',gap:7,fontSize:13,color:'#DC2626',background:'rgba(220,38,38,0.08)',border:'1px solid rgba(220,38,38,0.2)',borderRadius:9,padding:'10px 14px',marginBottom:20 }}>
          <AlertCircle size={14}/>{error}
        </div>
      )}

      {loading && !result && (
        <div style={{ display:'flex', alignItems:'center', gap:10, color:'var(--dim)', fontSize:13, padding:'20px 0' }}>
          <Loader2 size={16} className="spin"/> Coordinator is planning sub-agents…
        </div>
      )}

      {result && (
        <div>
          <div style={{ marginBottom:20 }}>
            {result.trace.map((step, i) => <StepCard key={i} step={step} index={i}/>)}
          </div>
          <div style={{ display:'flex',alignItems:'flex-start',gap:8, background:'var(--greenLight)', border:'1px solid rgba(16,185,129,0.3)', borderRadius:10, padding:'14px 16px' }}>
            <CheckCircle2 size={16} color="var(--green)" style={{ flexShrink:0, marginTop:1 }}/>
            <div>
              <p style={{ fontSize:11, fontWeight:700, color:'var(--green)', textTransform:'uppercase', letterSpacing:'0.05em', marginBottom:4 }}>Final Combined Result</p>
              <p style={{ fontSize:14, color:'var(--text)', lineHeight:1.6, margin:0 }}>{result.final_summary}</p>
            </div>
          </div>
        </div>
      )}

      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </div>
  )
}
