import React,{useState} from 'react'
import {Link} from 'react-router-dom'
import {useApp,Page,rupees,cost} from './core'
import {Form,Field,Photos} from './forms'
const time=t=>new Date(t).toLocaleString('en-IN')
function Deal({r}){
 let {users,me,act,reviews,today}=useApp(),[photos,change]=useState([]),[issue,show]=useState(false)
 let owner=me.id===r.owner,buyer=me.id===r.buyer,party=owner||buyer,other=owner?r.buyer:r.owner,rent=r.kind==='Rent',s=r.status,closed=['Completed','Cancelled','Rejected'].includes(s)
 let actions=owner?({Requested:['Approve','Reject'],Ready:['Hand over'],'Return pending':['Confirm return']}[s]||[]):buyer?({Approved:['Simulate payment'],'Handover pending':['Confirm receipt'],Active:['Return']}[s]||[]):[]
 if(party&&['Requested','Approved','Ready'].includes(s))actions=[...actions,'Cancel']
 let needs=rent&&actions.some(a=>['Hand over','Return'].includes(a))
 async function send(action,data={}){
 if(!['Add evidence'].includes(action)&&!confirm(action==='Simulate payment'?'Simulate '+rupees(r.total+r.deposit)+'? No money will move.':action+' · '+r.name+'?'))return
 if(await act('transition',{id:r.id,action,photo:photos[0],...data})){change([]);show(false)}
 }
 return <div className="panel stack">
 <div className="flex items-center gap-4 flex-wrap"><img className="thumb" src={r.photo} alt=""/><div className="grow"><h3>{r.name} × {r.qty}</h3><small>{users[r.buyer].name} · from {users[r.owner].name}</small></div><b>{s}</b></div>
 <p>{r.kind} · {rupees(r.total)} {rent&&' · '+r.start+' to '+r.end+' ('+r.days+' days)'}</p>
 {r.offer&&<p>Offer · {r.offer}</p>}
 {rent&&<p>Deposit {rupees(r.deposit)} · {r.depositState}</p>}
 {r.total>0&&<small>Payment · {r.payment}. No real money moves.</small>}
 {party&&<Link className="line" to={'/messages/'+other}>Message {users[other].name}</Link>}
 <details><summary>{rent?'Agreement, photos & history':'Transaction history'}</summary>
 {rent&&<p>Return by {r.end} in the recorded condition ({r.condition}). Both participants confirm pickup and return. Deposit release follows owner confirmation. Disputes pause release for review. {r.late}</p>}
 {r.events.map((e,i)=><p className="text-sm my-2" key={i}>{time(e.at)} · {users[e.by].name} · {e.action}</p>)}
 <div className="flex flex-wrap gap-3">{Object.entries(r.proofs).map(([k,url])=><a key={k} href={url} target="_blank" rel="noreferrer"><img className="thumb" src={url} alt={k}/>{k}</a>)}</div></details>
 {r.issues.map((x,i)=><div className="note" key={i}>{users[x.by].name} · {time(x.at)}<p>{x.text}</p></div>)}
 {s==='Disputed'&&<div className="note">Review in progress. Both parties can add evidence. A moderator can resume the previous step or cancel and release the full simulated payment and deposit. No automatic deductions.</div>}
 {needs&&!issue&&<Photos proof photos={photos} change={change}/>}
 {rent&&s==='Ready'&&owner&&today<r.start&&<small>Pickup opens on {r.start}.</small>}
 <div className="flex gap-3 flex-wrap">{actions.map(a=><button key={a} className={['Reject','Cancel'].includes(a)?'btn alt':'btn'} disabled={rent&&((a==='Hand over'&&(today<r.start||today>r.end||!photos.length))||(a==='Return'&&!photos.length))} onClick={()=>send(a)}>{a==='Simulate payment'?a+' · '+rupees(r.total+r.deposit):a==='Approve'&&rent?'Agree & approve':a}</button>)}</div>
 {party&&!closed&&!['Requested','Approved'].includes(s)&&<><button className="line" onClick={()=>{show(!issue);change([])}}>{issue?'Close report':s==='Disputed'?'Add evidence':'Report damage or a problem'}</button>{issue&&<Form submit={d=>send(s==='Disputed'?'Add evidence':'Report issue',d)}><Field name="text" type="textarea" label="What happened?"/><Photos proof photos={photos} change={change}/><button className="btn">Send to moderator</button></Form>}</>}
 {!party&&me.admin&&s==='Disputed'&&<Form submit={d=>send(d.action,d)}><Field label="Resolution" name="action" options={['Resume','Refund']}/><Field name="text" label="Reason visible to both parties"/><button className="btn">Resolve dispute</button></Form>}
 {party&&s==='Completed'&&!reviews.some(x=>x.user===me.id&&x.deal===r.id)&&<Form submit={d=>act('reviews',{...d,id:r.id})}><Field name="rating" label="Rate your experience" options={[5,4,3,2,1]}/><Field name="text" label="Public review" maxLength={600}/><button className="btn">Post review</button></Form>}
 </div>}
export function Activity(){
 let {deals,me}=useApp(),[tab,set]=useState('All'),[rent,only]=useState(false)
 let filters={'All':()=>true,'My requests':r=>r.buyer===me.id,'Incoming':r=>r.owner===me.id,'Upcoming':r=>['Approved','Ready','Handover pending'].includes(r.status),'Active':r=>['Active','Return pending'].includes(r.status),'Completed':r=>r.status==='Completed','Cancelled':r=>['Cancelled','Rejected'].includes(r.status),'Disputes':r=>r.status==='Disputed'}
 let list=deals.filter(r=>(!rent||r.kind==='Rent')&&[r.buyer,r.owner].includes(me.id)&&filters[tab](r))
 return <Page title="Rentals & orders"><label><input type="checkbox" checked={rent} onChange={()=>only(!rent)}/> Rentals only</label><Tabs tabs={Object.keys(filters)} current={tab} set={set}/><Deals list={list}/></Page>}
function Tabs({tabs,current,set}){return <div className="tabs">{tabs.map(k=><button key={k} className={current===k?'selected':''} onClick={()=>set(k)}>{k}</button>)}</div>}
function Deals({list}){return <div className="stack">{!list.length&&<div className="panel">No transactions in this view.</div>}{list.sort((a,b)=>b.created.localeCompare(a.created)).map(r=><Deal key={r.id+r.status} r={r}/>)}</div>}
export function Admin(){
 let {me,products,users,deals,reports,act,demo}=useApp(),[tab,set]=useState('Users')
 if(!me.admin)return <Page title="Admin access required"/>
 let mods=(id,action,message,extra={})=>{if(confirm(message))return act('admin',{id,action,...extra})}
 return <Page title="Administration"><div className="steps">{[[Object.keys(users).length,'Members'],[products.filter(p=>!p.deleted&&!p.hidden).length,'Visible listings'],[rupees(deals.filter(d=>d.payment==='Simulated').reduce((s,d)=>s+d.total,0)),'Simulated volume · excluding deposits']].map(([v,k])=><div key={k}><h2>{v}</h2>{k}</div>)}</div><Tabs tabs={['Users','Listings','Reports','Rentals','Disputes','Transactions']} current={tab} set={set}/>
 <div className="stack">{tab==='Users'&&Object.values(users).filter(m=>!m.admin).map(m=><div className="panel row flex-wrap" key={m.id}><span>{m.name} · {m.city} · ID review {m.identity}</span><button className="line" onClick={()=>mods(m.id,'suspend','Change member access?')}>{m.disabled?'Restore access':'Suspend'}</button>{m.identity==='Pending'&&<>{!demo&&<button className="line" onClick={()=>mods(m.id,'approveID','I have personally confirmed identity in person against the member’s name.',{attest:true})}>Attest identity</button>}<button className="line" onClick={()=>mods(m.id,'rejectID','Decline review?')}>Decline</button></>}</div>)}
 {tab==='Listings'&&products.filter(p=>!p.deleted).map(p=><div className="panel row flex-wrap" key={p.id}><Link to={'/item/'+p.id}>{p.name} · {cost(p)}</Link><button className="line" onClick={()=>mods(p.id,'moderate','Change listing visibility?')}>{p.hidden?'Restore':'Hide'}</button></div>)}
 {tab==='Reports'&&(!reports.length?<p>No reports.</p>:reports.map(r=><div className="panel stack" key={r.id}><Link to={'/item/'+r.product}>{products.find(p=>p.id===r.product)?.name}</Link>{r.text}{r.open?<Form submit={d=>mods(r.id,'close','Close this report?',d)}><Field label="Resolution" name="text"/><button className="btn">Close report</button></Form>:r.resolution}</div>))}
 {['Rentals','Disputes','Transactions'].includes(tab)&&<Deals list={deals.filter(r=>tab==='Rentals'?r.kind==='Rent':tab==='Disputes'?r.status==='Disputed':true)}/>}</div></Page>}

export function Impact({compact=false}){
 let {impact,categories}=useApp(),sum=fn=>impact.reduce((a,r)=>a+fn(r),0),count=sum(r=>r.qty)
 let stats=[['Items reused',count],['Successful rentals',impact.filter(r=>r.kind==='Rent').length],['Donated items',sum(r=>r.kind==='Donate'?r.qty:0)],['Estimated savings',rupees(sum(r=>r.kind==='Exchange'?0:Math.max(0,r.value*r.qty-r.total)))],['Estimated waste diverted',sum(r=>r.kind==='Rent'?0:r.weight*r.qty).toFixed(1)+' kg']]
 return <section className="wrap blocky"><div className="row"><h2>Community impact</h2>{compact&&<Link to="/impact" className="line">See details</Link>}</div><div className="stats">{stats.map(([k,v])=><div key={k}><strong>{v}</strong>{k}</div>)}</div><p className="mt-4">Based on completed prototype transactions. {count?'':'Complete a handover or rental to see the first results.'}</p>
 {!compact&&<div className="panel mt-6 stack"><h3>Reuse by category</h3>{categories.map(c=><div key={c}><div className="row">{c}<span>{sum(r=>r.category===c?r.qty:0)}</span></div><progress max={count||1} value={sum(r=>r.category===c?r.qty:0)}/></div>)}<p>Each completed handover counts once per unit. Savings compare stated replacement costs with fees paid, excluding exchanges and deposits. Waste estimates use listed weights of non-rental items. Missing estimates count as zero. These figures are illustrative.</p></div>}</section>}
