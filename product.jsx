import React,{useState} from 'react'
import {Link,useParams,useNavigate} from 'react-router-dom'
import {ChevronLeft,ChevronRight} from 'lucide-react'
import {useApp,Page,cost,rupees,Badge,Section} from './core'
import {Gallery} from './market'
import {Form,Field,MapLink} from './forms'
import {Reviews} from './account'
export const iso=dt=>dt.toISOString().slice(0,10)
const offset=(day,n)=>iso(new Date(Date.parse(day)+n*86400000))
const days=(a,b)=>1+(Date.parse(b)-Date.parse(a))/86400000
export const fees=(rate,n)=>rate*(21*Math.floor(n/30)+6*Math.floor((n%30)/7)+n%30%7)
export function available(p,holds,day){
return p.qty-holds.filter(x=>x.product===p.id&&(!day||x.start<=day&&day<=x.end)).reduce((s,x)=>s+x.qty,0)}
function Calendar({p,start,end,choose,qty}){
 let {today,holds}=useApp(),[month,set]=useState(start.slice(0,7)+'-01'),first=new Date(month),shift=i=>iso(new Date(Date.UTC(first.getUTCFullYear(),first.getUTCMonth()+i,1))),len=days(month,shift(1))-1
 return <div className="calendar"><div className="row"><button aria-label="Previous month" type="button" onClick={()=>set(shift(-1))} disabled={month.slice(0,7)<=today.slice(0,7)}><ChevronLeft/></button><strong>{first.toLocaleString('en-IN',{month:'long',year:'numeric',timeZone:'UTC'})}</strong><button aria-label="Next month" type="button" disabled={shift(1)>p.end} onClick={()=>set(shift(1))}><ChevronRight/></button></div><div className="dates">{'SMTWTFS'.split('').map((a,i)=><span key={i}>{a}</span>)}{Array.from({length:first.getUTCDay()},(_,i)=><span key={'blank'+i}/>)}{Array.from({length:len},(_,i)=>{let d=offset(month,i);return <button type="button" key={d} title={d} disabled={d<today||d<p.start||d>p.end||available(p,holds,d)<qty} className={d>=start&&d<=end?'chosen':''} onClick={()=>choose(d)}>{i+1}</button>})}</div></div>}
function Request({p}){
 let {me,today,holds,act}=useApp(),go=useNavigate(),rent=p.kind==='Rent',first=p.start>today?p.start:today
 let [a,setA]=useState(first),[b,setB]=useState(offset(first,(p.minimum||1)-1)),[qty,num]=useState(1),[pick,toggle]=useState(false)
 let n=rent?days(a,b):1,valid=rent?!!a&&!!b&&n>=p.minimum&&n<=p.maximum&&a>=first&&b<=p.end&&Array.from({length:n},(_,i)=>available(p,holds,offset(a,i))).every(v=>v>=qty):available(p,holds)>=qty
 let total=valid?fees(p.price,n)*qty:0,deposit=p.deposit*qty
 if(!p.qty||p.hidden||p.deleted)return <p>Unavailable</p>
 return <Form className="panel stack" submit={async d=>{
 if(!me)return go('/login?to=/item/'+p.id)
 if(!valid)throw Error('Choose an available quantity and dates.')
 let result=await act('requests',{product:p.id,start:a,end:b,qty:+qty,offer:d.offer||'',agree:!!d.agree,total,deposit})
 if(result)go('/activity')
 }}>
 <div className="row"><h2>{cost(p)}</h2><span>{p.qty} listed</span></div>
 {p.qty>1&&<Field label="Quantity" type="number" name="qty" value={qty} min="1" max={p.qty} onChange={e=>num(e.target.value)}/>}
 {rent&&<><div>{rupees(p.price*6)} / week · {rupees(p.price*21)} / 30 days</div>
 <small>Book {p.minimum}–{p.maximum} days through {p.end}. Prices use full 30-day blocks, then weeks, then days. Both dates count.</small>
 <Calendar p={p} start={a} end={b} qty={qty} choose={d=>{if(!pick||d<a){setA(d);setB(offset(d,p.minimum-1));toggle(true)}else{setB(d);toggle(false)}}}/>
 <div className="pair"><Field name="start" label="Pickup" type="date" value={a} min={first} max={p.end} onChange={e=>{let v=e.target.value;setA(v);if(v)setB(offset(v,p.minimum-1))}}/><Field name="end" label="Return" type="date" value={b} min={a} max={p.end} onChange={e=>setB(e.target.value)}/></div>
 {valid&&<><div className="row"><span>Rental · {n} day(s)</span>{rupees(total)}</div><div className="row"><span>Refundable deposit</span>{rupees(deposit)}</div></>}
 <details><summary>Rental agreement</summary><p>Return the item in the recorded condition by {b}. Both parties confirm pickup and return with photos. The owner confirms condition before deposit release. Disputes pause release for review with evidence from both parties. No automatic deductions.</p><p>{p.late}</p></details>
 <label><input required type="checkbox" name="agree"/> I agree to the dates, fees and rental terms.</label></>}
 {p.kind==='Exchange'&&<Field label="What can you offer?" name="offer" maxLength={500}/>}
 {!valid?<div className="note">Unavailable for this quantity or date range.</div>:total>0&&<div className="row"><strong>Simulated total</strong><strong>{rupees(total+deposit)}</strong></div>}
 <button className="btn" disabled={!valid}>{{Rent:'Request booking',Sell:'Request to buy',Donate:'Request free item',Exchange:'Offer exchange'}[p.kind]}</button><small>Owner approval required. No real payment or deposit.</small></Form>}
export function Details(){
 let {id}=useParams(),{products,users,me,act,live}=useApp(),p=products.find(x=>x.id===id),go=useNavigate()
 if(!p||p.deleted)return <Page title="Listing unavailable"><Link to="/explore" className="line">Explore marketplace</Link></Page>
 let own=p.owner===me?.id
 return <main className="wrap page"><Link to="/explore" className="line">Marketplace</Link><div className="split"><div><Gallery key={p.id} p={p}/></div>
 <div className="stack"><span>{p.category} · {p.condition} · {p.kind}</span><h1>{p.name}</h1><p>{p.description}</p><div>{p.area}, {p.city}</div><MapLink where={p.area+', '+p.city}/>
 {own?<div className="stack panel"><h2>{cost(p)}</h2><p>{p.hidden?'Hidden by moderator':p.qty+' listed'}</p><Link className="btn" to={'/edit/'+id}>Edit listing</Link><button className="line" onClick={async()=>{if(confirm('Remove this listing?')&&await act('products',{id},'DELETE'))go('/profile')}}>Delete listing</button></div>:<Request key={p.id} p={p}/>}
 <div className="panel stack"><div className="row"><Link className="line" to={'/member/'+p.owner}>{users[p.owner].name}</Link><Badge id={p.owner}/></div><Reviews id={p.owner}/>{!own&&<Link className="btn alt" to={'/messages/'+p.owner}>Message owner</Link>}</div>
 <div className="note">Meet in a public place. Inspect the item before confirming pickup. Never share an OTP or send an advance outside the app.</div>
 {!own&&<details><summary>Report listing</summary><Form submit={async(d,f)=>{if(await act('reports',{...d,id}))f.reset()}}><Field name="text" label="Reason"/><button className="btn">Submit report</button></Form></details>}</div></div>
 <Section title="You may also like" items={live.filter(x=>x.id!==id&&(x.category===p.category||x.city===p.city)).slice(0,4)}/></main>}
