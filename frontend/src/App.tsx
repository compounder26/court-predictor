import {useCallback,useEffect,useRef,useState} from 'react';
import type {FormEvent} from 'react';
import {getJSON} from './api';
import type {Court,Family,Meta,Prediction} from './api';
import {ageInDays,checkpointsFor,shortName} from './domain';
import {caseLabel,courtLabel,provinceLabel,resolveCourt} from './labels';
import CourtMap from './Map';
import ProcessInputs from './ProcessInputs';
import Results from './Results';
import {fields} from './processFields';
import {syntheticExample} from './example';

const families = {cox:'Coxnet',rsf:'Survival forest',km:'Kaplan–Meier',loglogistic_aft:'Log-logistic AFT'};
const formatted = new Intl.NumberFormat('en-US');

export default function App() {
  const [meta,setMeta] = useState<Meta|null>(null);
  const [fatal,setFatal] = useState('');
  const [mode,setMode] = useState<'date'|'days'>('days');
  const [registered,setRegistered] = useState('');
  const [days,setDays] = useState('30');
  const [query,setQuery] = useState('');
  const [searching,setSearching] = useState(false);
  const [checkpoint,setCheckpoint] = useState(30);
  const [classification,setClassification] = useState('');
  const [values,setValues] = useState<Record<string,string>>({});
  const [family,setFamily] = useState<Family>('cox');
  const [windowDays,setWindowDays] = useState(90);
  const [result,setResult] = useState<Prediction|null>(null);
  const [loading,setLoading] = useState(false);
  const [error,setError] = useState('');
  const request = useRef<AbortController|null>(null);
  const generation = useRef(0);
  const examplePending = useRef(false);
  const formRef = useRef<HTMLFormElement>(null);
  const invalidate = useCallback(()=>{
    generation.current++;request.current?.abort();setLoading(false);setResult(null);setError('');
  },[]);
  useEffect(()=>{
    const abort = new AbortController();
    getJSON<Meta>('/api/meta',{signal:abort.signal}).then(setMeta).catch(e=>{if(e.name!=='AbortError')setFatal(e.message);});
    return ()=>abort.abort();
  },[]);
  useEffect(()=>{
    const refreshClock = ()=>{
      if(document.visibilityState==='hidden')return;
      getJSON<{today:string}>('/api/health').then(clock=>setMeta(old=>
        old && old.today!==clock.today ? {...old,today:clock.today} : old)).catch(()=>{});
    };
    const timer=setInterval(refreshClock,60000);
    window.addEventListener('focus',refreshClock);
    document.addEventListener('visibilitychange',refreshClock);
    return ()=>{clearInterval(timer);window.removeEventListener('focus',refreshClock);document.removeEventListener('visibilitychange',refreshClock);};
  },[]);
  const age = meta ? ageInDays(mode,registered,days,meta.today) : null;
  const court = meta ? resolveCourt(meta.courts,query) : undefined;
  const available = checkpointsFor(court?.supported_checkpoints || [],age);
  const training = court?.training[String(checkpoint)];
  const supported = !!training && available.includes(checkpoint);
  const model = meta?.models.find(m=>m.family===family && m.checkpoint===checkpoint && m.window===(family==='km'?0:windowDays));
  const targetSupport = model?.support[String(windowDays)];
  const supportedWindow = !!court && !!targetSupport?.ALL?.available && !!targetSupport?.[court.court_type]?.available;
  const searchWords = query.trim().toLowerCase().split(/\s+/);
  const matches = meta?.courts.filter(c=>searchWords.every(w=>`${c.court_name} ${courtLabel(c.court_name)}`.toLowerCase().includes(w))).slice(0,7) || [];
  const exampleCourt = meta?.courts.find(row => row.court_name === syntheticExample.courtName);
  const exampleSupport = meta?.models.find(row =>
    row.family === syntheticExample.family && row.checkpoint === syntheticExample.checkpoint && row.window === syntheticExample.window
  )?.support[String(syntheticExample.window)];
  const exampleAvailable = exampleCourt
    && exampleCourt.supported_checkpoints.includes(syntheticExample.checkpoint)
    && exampleCourt.training[String(syntheticExample.checkpoint)]?.classifications.includes(syntheticExample.classification)
    && exampleSupport?.ALL?.available
    && exampleSupport?.[exampleCourt.court_type]?.available;
  useEffect(()=>{
    if(examplePending.current)return;
    const list = court ? checkpointsFor(court.supported_checkpoints,age) : checkpointsFor([0,15,30,45,60],age);
    setCheckpoint(list.at(-1) ?? 0);
  },[court?.court_name,age]);
  useEffect(()=>{
    if(examplePending.current)return;
    setValues({});
    setClassification(previous=>training?.classifications.includes(previous)?previous:'');
  },[court?.court_name,checkpoint]);
  useEffect(()=>{
    invalidate();
  },[query,checkpoint,classification,values,family,windowDays,mode,registered,days,meta?.today,invalidate]);
  useEffect(()=>{
    if (!examplePending.current) return;
    // Wait until the example has reached the form before requesting native validation.
    if (court?.court_name !== syntheticExample.courtName || checkpoint !== syntheticExample.checkpoint
      || classification !== syntheticExample.classification || !supported || !supportedWindow
      || mode !== 'days' || age !== syntheticExample.checkpoint || family !== syntheticExample.family
      || windowDays !== syntheticExample.window || Object.entries(syntheticExample.values).some(([key, value]) => values[key] !== value)) return;
    examplePending.current = false;
    formRef.current?.requestSubmit();
  }, [court, checkpoint, classification, supported, supportedWindow, mode, age, family, windowDays, values]);
  useEffect(()=>()=>request.current?.abort(),[]);
  const selectCourt = (c:Court)=>{setQuery(courtLabel(c.court_name));setSearching(false);};
  const loadExample = ()=>{
    examplePending.current = true;
    setMode('days');
    setDays(String(syntheticExample.checkpoint));
    setRegistered('');
    setQuery(courtLabel(syntheticExample.courtName));
    setSearching(false);
    setCheckpoint(syntheticExample.checkpoint);
    setClassification(syntheticExample.classification);
    setValues({...syntheticExample.values});
    setFamily(syntheticExample.family);
    setWindowDays(syntheticExample.window);
  };
  const checkpointDate = mode==='date'&&age!==null ? new Date(Date.parse(registered+'T00:00:00Z')+checkpoint*86400000).toISOString().slice(0,10) : null;
  const cutoffLabel = checkpointDate ? new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(checkpointDate+'T00:00:00Z')) : null;
  async function submit(event:FormEvent) {
    event.preventDefault();if(!court||age===null)return;
    const id = ++generation.current;
    const abort = new AbortController();request.current?.abort();request.current=abort;
    setLoading(true);setError('');setResult(null);
    try {
      const prediction = await getJSON<Prediction>('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},signal:abort.signal,
        body:JSON.stringify({court_name:court.court_name,case_classification:classification,checkpoint,
          elapsed_days:age,registration_date:mode==='date'?registered:null,as_of_date:meta!.today,
          family,window:windowDays,pending:true,as_of_checkpoint:true,
          process:checkpoint===0?{}:Object.fromEntries(fields.map(({key})=>[key,values[key]?.trim()?Number(values[key]):null]))})});
      if(generation.current===id){setResult(prediction);setTimeout(()=>document.getElementById('results')?.scrollIntoView({behavior:'smooth',block:'start'}),100);}
    } catch(e) {if(generation.current===id && e instanceof Error && e.name!=='AbortError')setError(e.message);}
    finally {if(generation.current===id)setLoading(false);}
  }
  if(fatal) return <main className="startup"><h1>Span</h1><p role="alert">The court catalog could not be loaded: {fatal}</p><p>Check that the local service is running and the catalog is available.</p><button onClick={()=>location.reload()}>Reload</button></main>;
  if(!meta) return <main className="startup"><div className="spinner"/><p>Loading court coverage…</p></main>;
  return <>
    <main>
      <section className="hero">
        <div><h1>Court Judgment Time Prediction</h1><p>Enter a court and case details to estimate the time remaining until judgment.</p></div>
        {exampleAvailable && <div className="example-actions"><button type="button" onClick={loadExample}>Try a synthetic example</button></div>}
      </section>
      <div className="research-strip"><span><strong>928</strong> institutions in the directory</span><span><strong>{meta.coverage[String(checkpoint)]}</strong> courts at day {checkpoint}</span><span><strong>5</strong> research checkpoints</span><span className="strip-note">PA · PN · MS</span></div>
      <div className="workspace"><section className="input-panel card" id="prediction"><div className="section-title"><h2>Case Details</h2></div>
        <form ref={formRef} onSubmit={submit}>
          <div className="field-heading"><label htmlFor="clock-mode-date">Time since registration</label><div className="segmented"><button id="clock-mode-date" type="button" className={mode==='date'?'selected':''} onClick={()=>setMode('date')}>Date</button><button type="button" className={mode==='days'?'selected':''} onClick={()=>setMode('days')}>Elapsed days</button></div></div>
          {mode==='date'?<input aria-label="Registration date" type="date" value={registered} max={meta.today} required onInput={e=>setRegistered(e.currentTarget.value)} onChange={e=>setRegistered(e.target.value)}/>:<div className="input-suffix"><input aria-label="Days since registration" type="number" min="0" max="36525" step="1" required value={days} onChange={e=>setDays(e.target.value)}/><span>days</span></div>}
          <p className="help">{age===null?'Enter a valid registration date or a whole number of days.':`${age} days since registration · assessed on ${meta.today}`}</p>
          <div className="search-field"><label htmlFor="court-search">Court name</label><div className="search-input"><span aria-hidden="true">⌕</span><input id="court-search" role="combobox" aria-expanded={searching&&matches.length>0&&!court} aria-controls="court-options" autoComplete="off" placeholder="Type a court, e.g. Pengadilan Agama Karawang" value={query}
            onChange={e=>{setQuery(e.target.value);setSearching(true);}} onFocus={()=>setSearching(true)} onBlur={()=>setSearching(false)} onKeyDown={e=>{if(e.key==='Enter'&&searching&&!court&&matches.length){e.preventDefault();selectCourt(matches[0]);}}}/></div>
            {searching&&!court&&query&&<div className="suggestions" id="court-options" role="listbox">{matches.length?matches.map(c=><button key={c.court_name} type="button" role="option" aria-selected={false} onMouseDown={e=>e.preventDefault()} onClick={()=>selectCourt(c)}><strong>{courtLabel(c.court_name)}</strong><small>{checkpointsFor(c.supported_checkpoints,age).length?'Checkpoint available':'Not covered'} · {c.province?provinceLabel(c.province):c.court_type}</small></button>):<p>No matching court found.</p>}</div>}
          </div>
          {court&&<div className={`court-status ${supported?'covered':'not-covered'}`}><span>{supported?'●':'○'}</span><div><strong>{courtLabel(court.court_name)}</strong><small>{supported?`${provinceLabel(training!.province)} · Class ${training!.court_class} · ${formatted.format(training!.n)} training cases`:available.length?'Choose a covered checkpoint.':court.supported_checkpoints.length?'No supported checkpoint has been reached for this court.':'This court has no retained training cases in the model coverage.'}</small></div></div>}
          <label htmlFor="checkpoint">Prediction checkpoint</label><div className="checkpoint-choices" id="checkpoint">{meta.checkpoints.map(s=><button type="button" key={s} className={checkpoint===s?'selected':''} disabled={!court||!available.includes(s)} onClick={()=>setCheckpoint(s)}>Day {s}</button>)}</div>
          <p className="help">{court&&available.length?`The latest reached, supported checkpoint is selected automatically. You can choose an earlier one.`:'Choose a court; availability follows retained training coverage and elapsed days.'}</p>
          {supported&&checkpointDate&&<div className="checkpoint-notice" role="status"><strong>Records cutoff: <time dateTime={checkpointDate}>{cutoffLabel}</time> (day {checkpoint}).</strong><p>Include only records known by the end of this date.</p></div>}
          <label htmlFor="classification">Case type</label><select id="classification" value={classification} disabled={!supported} required onChange={e=>setClassification(e.target.value)}><option value="">Choose a case classification</option>{training?.classifications.map(c=><option key={c} value={c}>{caseLabel(c)}</option>)}</select>
          {supported && checkpoint > 0 && <ProcessInputs
            age={age}
            checkpoint={checkpoint}
            values={values}
            onChange={(key, value) => setValues(previous => ({...previous, [key]: value}))}
          />}
          {supported&&checkpoint===0&&<div className="checkpoint-notice"><strong>Registration-context prediction (day 0).</strong><p>{age!==0?`The case is now ${age} days. The result estimates time from registration, rather than remaining time from today. `:''}Process information recorded after registration is excluded.</p></div>}
          <section className="settings" aria-label="Model and prediction window"><h3>Model and prediction window</h3><div className="settings-grid"><div><label htmlFor="family">Model</label><select id="family" value={family} onChange={e=>setFamily(e.target.value as Family)}>{Object.entries(families).map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></div><div><label htmlFor="window">Days after checkpoint</label><select id="window" value={windowDays} onChange={e=>setWindowDays(Number(e.target.value))}>{meta.windows.map(w=><option key={w} value={w}>{w} days</option>)}</select></div></div>{family==='loglogistic_aft'&&<p className="help">AFT is an exploratory analysis.</p>}</section>
          {supported&&!supportedWindow&&<p className="error" role="status">This window is unsupported for the selected court type. Choose another prediction window.</p>}
          <button className="predict-button" disabled={!supported||!supportedWindow||!classification||loading} type="submit">{loading?<><span className="spinner small"/> Predicting from the saved model…</>:<>Estimate time to judgment <span>→</span></>}</button>
          {error&&<p className="error" role="alert">{error}</p>}
        </form>
      </section><aside className="map-panel" id="coverage"><div className="map-heading"><h2>Court Coverage</h2><p>Search by court name or select a location on the map.</p></div>
        <div className="map-card card"><div className="map-toolbar"><span>Checkpoint coverage <strong>day {checkpoint}</strong></span><span className="tag">38 provinces</span></div><CourtMap courts={meta.courts} checkpoint={checkpoint} selected={court?.court_name || ''} onSelect={selectCourt}/><div className="map-legend"><span><i className="green-dot"/> Covered ({meta.coverage[String(checkpoint)]})</span><span><i className="gray-dot"/> Not covered ({meta.courts.length-meta.coverage[String(checkpoint)]})</span></div></div>
        <div className="map-footnote"><p>{formatted.format(meta.courts.length)} courts in Indonesia.</p><p>Green dots show courts where predictions are available at the selected checkpoint.</p></div>
        <Results result={null}/>
      </aside></div>
      {result&&<Results result={result}/>}
      <section className="method-note" id="method"><h2>About the Models</h2><div><p>The models use PA, PN and MS cases from the 2026 study, at days 0, 15, 30, 45 and 60. Road-traffic cases are excluded. Coverage can decrease at later checkpoints.</p></div></section>
    </main>
  </>;
}
