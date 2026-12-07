import {useState} from 'react';
import {ComposedChart,Area,Line,XAxis,YAxis,CartesianGrid,Tooltip,ResponsiveContainer,ReferenceLine} from 'recharts';
import type {Prediction} from './api';
import {caseLabel,courtLabel,categoryLabel,sourceLabels,featureLabel,effectUnit} from './labels';
import {medianInterval,intervalExplanation} from './uncertainty';

const labels = {cox:'Coxnet',rsf:'Survival forest',km:'Kaplan–Meier',loglogistic_aft:'Log-logistic AFT'};
const number = new Intl.NumberFormat('en-US',{maximumFractionDigits:2});

export default function Results({result}:{result:Prediction|null}) {
  const [filter,setFilter] = useState('');
  if(!result) return <section className="results-empty" aria-label="Prediction results">
    <svg viewBox="0 0 220 90" aria-hidden="true"><path d="M10 10V78H210" fill="none" stroke="#b7c9c0"/><path d="M12 14H40V22H73V40H105V48H139V61H172V67H207" fill="none" stroke="#1e7a5e" strokeWidth="3"/><path d="M12 14H40V22H73V40H105V48H139V61H172V67H207V77H12Z" fill="#2d9771" opacity=".07"/></svg>
    <h3>Prediction Results</h3><p>Enter case details to see the estimated survival curve and remaining time.</p>
  </section>;
  const s = result.summary;
  const ci = s.confidence_interval;
  const chart = result.curve.map(row=>({...row,interval:ci.available?[row.lower,row.upper]:undefined}));
  const effects = result.effects.filter(e=>e.active && `${featureLabel(e.feature)} ${e.feature} ${effectUnit(e,result.references)}`.toLowerCase().includes(filter.toLowerCase()));
  return <section className="results" id="results" aria-live="polite">
    <div className="section-title"><h2>Prediction Results</h2><span className="tag">{labels[result.model.family]}{result.model.exploratory?' · exploratory':''}</span></div>
    <p className="result-context">{courtLabel(result.court_name)} · {caseLabel(result.case_classification)} · assessed at day {result.model.checkpoint}</p>
    <div className="summary-grid"><div><span>Median remaining time</span><strong>{s.median_days===null?'Not reached':<>{s.median_days}<small> days</small></>}</strong><p>{s.median_days===null?`The curve does not reach 50% within ${s.window} days.`:`After checkpoint day ${result.model.checkpoint}; total ${s.median_total_days} days since registration.`}{s.median_date&&` Around ${new Date(s.median_date+'T00:00:00Z').toLocaleDateString('en-US',{timeZone:'UTC',day:'numeric',month:'long',year:'numeric'})}.`}</p></div>
    <div><span>Judgment probability within {s.window} additional days</span><strong>{number.format(s.judgment_probability*100)}<small>%</small></strong><p>{ci.available&&ci.informative!==false&&ci.judgment_probability_lower!=null&&ci.judgment_probability_upper!=null?`95% CI: ${number.format(ci.judgment_probability_lower*100)}–${number.format(ci.judgment_probability_upper*100)}%. `:''}Measured from the checkpoint.</p></div>
    <div className="ci-summary"><span>{ci.available?`${Math.round((ci.confidence_level||.95)*100)}% CI for estimated median`:'Median confidence interval'}</span><strong>{medianInterval(ci,s.window)}</strong><p>{intervalExplanation(ci)}</p></div></div>
    <div className="chart-title"><h3>Probability the case has not received judgment</h3><span>S(t) · days after checkpoint</span></div>
    <div className="survival-chart"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={chart} margin={{left:0,right:18,top:15,bottom:14}}>
      <CartesianGrid strokeDasharray="3 5" vertical={false} stroke="#dfe6df"/>
      <XAxis dataKey="day" type="number" domain={[0,s.window]} tickLine={false} axisLine={false} tick={{fontSize:12,fill:'#6a7d73'}} label={{value:'Days after checkpoint',position:'insideBottom',offset:-10,fontSize:12,fill:'#6a7d73'}}/>
      <YAxis domain={[0,1]} tickFormatter={x=>`${Math.round(x*100)}%`} tickLine={false} axisLine={false} width={47} tick={{fontSize:12,fill:'#6a7d73'}}/>
      <Tooltip labelFormatter={v=>`Day +${v}`} formatter={v=>Array.isArray(v)?[`${number.format(Number(v[0])*100)}–${number.format(Number(v[1])*100)}%`,'95% CI']:[`${number.format(Number(v)*100)}%`,'No judgment yet']} contentStyle={{borderRadius:10,border:'1px solid #d9e1d8',fontSize:13}}/>
      {ci.available&&<Area dataKey="interval" type={result.model.family==='loglogistic_aft'?'linear':'stepAfter'} fill="#bed4c7" fillOpacity={.65} stroke="none" isAnimationActive={false}/>}
      <ReferenceLine y={.5} stroke="#b6976e" strokeDasharray="5 5"/>
      {s.median_days!==null&&<ReferenceLine x={s.median_days} stroke="#b6976e" strokeDasharray="5 5"/>}
      <Line dataKey="survival" type={result.model.family==='loglogistic_aft'?'linear':'stepAfter'} stroke="#167252" strokeWidth={2.5} dot={false} isAnimationActive={false}/>
    </ComposedChart></ResponsiveContainer></div>
    {ci.available&&<p className="fine-print">Shading shows approximate 95% confidence intervals at each day. Model settings and preprocessing are treated as fixed.{ci.informative===false&&' The interval spans the full range because these inputs are not identified by the fitted data.'}</p>}
    {result.model.family==='km'&&<p className="fine-print">KM is a pooled reference rather than a personalized prediction from your inputs.</p>}
    <details className="model-details"><summary>Coefficients and model interpretation <span>↗</span></summary>
      {result.effects.length>0?<><p>{result.model.family==='cox'?'A hazard ratio above 1 represents a higher modeled judgment rate.':'A time ratio above 1 represents a longer modeled remaining time.'} Numeric terms use the fitting-data scale; currency amounts use log1p.</p>
      <input aria-label="Search coefficients" placeholder="Search a variable or category…" value={filter} onChange={e=>setFilter(e.target.value)}/>
      <div className="table-scroll"><table><thead><tr><th>Variable and encoded component</th><th>Coefficient</th><th>{result.model.family==='cox'?'Hazard':'Time'} component ratio</th><th>Coefficient interval</th></tr></thead><tbody>{effects.map(e=><tr key={e.feature} className="active-effect"><td><strong>{featureLabel(e.feature)}</strong><small>{effectUnit(e,result.references)}</small></td><td>{number.format(e.coefficient)}</td><td>{e.ratio===null?'—':number.format(e.ratio)}</td><td>{e.lower===null||e.upper===null?'Unavailable':`${number.format(e.lower)} – ${number.format(e.upper)}`}</td></tr>)}</tbody></table></div>
      {effects.length===0&&<p>No active components match your search.</p>}
      </>:<p>This model has no Cox hazard ratios. Forests learn nonlinear survival curves; KM is a pooled survival reference.</p>}
      <p className="fine-print">Coding references: {Object.entries(result.references).map(([k,v])=>`${sourceLabels[k]||k}: ${categoryLabel(k,v)}`).join(' · ')}</p>
    </details>
  </section>;
}
