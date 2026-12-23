import React,{useState,useEffect} from 'react'
import {Link,useNavigate,useSearchParams,useParams,useLocation} from 'react-router-dom'
import {useApp,Brand,Page,Grid,Section,Badge,SearchBar,rupees,cost} from './core'
import {Form,Field,MapLink} from './forms'
import {Categories} from './market'
import {Sun,Moon,UserRound} from 'lucide-react'

export function Auth(){
let {act,city,demo,setCity}=useApp(),go=useNavigate(),[q]=useSearchParams(),loc=useLocation()
let [mode,set]=useState('login'),[reset,show]=useState(null),signup=mode==='signup',forgot=mode==='forgot'
let back=q.get('to')||(!loc.pathname.startsWith('/login')?loc.pathname:'/home')
async function login(d){
 let r=await act('auth/'+mode,d)
 if(r){if(signup)setCity(d.city);go(back.startsWith('/')&&!back.startsWith('//')?back:'/home',{replace:true})}
}
let title=signup?'Create your account':forgot?'Reset password':'Welcome back'
return <main className="auth-screen">
<div className="auth-content">
<Brand/>
<section className="panel stack auth-card" aria-labelledby="auth-heading">
<h1 id="auth-heading">{title}</h1>
{reset?<Code purpose="reset" email={reset.email} initial={reset.result} done={()=>{show(null);set('login')}}/>:<Form key={mode} submit={async d=>{if(!forgot)return login(d);let r=await act('auth/code',{...d,purpose:'reset'});if(r)show({email:d.email,result:r})}}>
{signup&&<Field label="Full name" name="name" maxLength={60}/>}<Field label="Email" name="email" type="email" autoComplete="email"/>
{!forgot&&<Field label="Password" type="password" minLength={8} maxLength={128} name="password" autoComplete={signup?'new-password':'current-password'}/>}
{signup&&<Field label="City" name="city" defaultValue={city}/>}
<button className="btn">{signup?'Sign up':forgot?'Request reset code':'Log in'}</button></Form>}
<div className="row"><button className="line" onClick={()=>{set(mode==='login'?'signup':'login');show(null)}}>{mode==='login'?'Create account':'Back to login'}</button>{mode==='login'&&<button className="line" onClick={()=>set('forgot')}>Forgot password?</button>}</div>
{demo&&<small className="auth-notice">Local demo. Use fictional details only. Codes and payments are simulated.</small>}
{demo&&mode==='login'&&<details><summary>Try a sample account</summary><div className="tabs">{['Aarav','Meera','Kabir','Naina','Admin'].map(name=><button key={name} onClick={()=>login({email:name.toLowerCase()+'@sajha.test',password:'LocalDemo!26'})}>{name}</button>)}</div></details>}
</section></div></main>}

function Code({purpose,initial,email,done}){
let {act,demo,tell}=useApp(),[sent,set]=useState(initial)
return <div className="stack">{sent?<Form submit={async d=>{let r=await act('auth/verify',{...d,purpose,email});if(r){tell(purpose==='reset'?'Password reset. Log in again.':r.simulated?'Demo passed. No verified badge issued.':'Verification complete');set(null);done?.()}}}>
<p>{sent.demoCode?'Simulated code · '+sent.demoCode:'If eligible, a code was sent. Check your inbox.'}</p><Field name="code" label={purpose+' code'} inputMode="numeric" pattern="[0-9]{6}"/>
{purpose==='reset'&&<Field name="password" type="password" minLength={8} label="New password"/>}<button className="btn">Confirm code</button></Form>:null}
<button className="line" onClick={async()=>{let r=await act('auth/code',{purpose,email});if(r)set(r)}}>{sent?'Resend':demo?'Try demo code for':'Verify'} {purpose}</button></div>}

export function Reviews({id}){let {reviews,users}=useApp(),all=reviews.filter(r=>r.target===id);return <div><h3>{all.length?'★ '+(all.reduce((s,r)=>s+r.rating,0)/all.length).toFixed(1)+' · '+all.length+' reviews':'No ratings yet'}</h3>{all.map(r=><p key={r.id}>{users[r.user].name} · {r.rating}/5 · {r.text}</p>)}</div>}

function Appearance() {
  const {dark,chooseTheme}=useApp()
  return <section className="panel stack appearance">
    <h2>Appearance</h2>
    <p>Choose how SAJHA looks in this browser.</p>
    <fieldset className="themes">
      <legend className="sr-only">Colour theme</legend>
      {['light','dark'].map(value=>{
        const isDark=value==='dark'
        const Icon=isDark?Moon:Sun
        return <label className="theme-card" key={value}>
          <span className={'theme-preview preview-'+value} aria-hidden="true">
            <span className="preview-nav"><i/><i/></span>
            <span className="preview-item"><img src="/grid2.webp" alt=""/><i/></span>
          </span>
          <span className="theme-label">
            <Icon size={18} aria-hidden="true"/>
            {isDark?'Dark':'Light'}
            <input type="radio" name="theme" value={value} checked={dark===isDark}
              onChange={()=>chooseTheme(value)}/>
          </span>
        </label>
      })}
    </fieldset>
    <small>Changes apply immediately and are saved automatically in this browser.</small>
  </section>
}

function ProfileSettings({onProfile=false}) {
  const {me,act,setCity,demo}=useApp()
  const go=useNavigate()
  return <div className="panel stack">
    <div className="row">
      <h2>{onProfile?'Settings':'Account'}</h2>
      <Link className="line" to={onProfile?'/settings':'/profile'}>
        {onProfile?'Appearance':'View profile'}
      </Link>
    </div>
    <Form submit={async d=>{
      if(await act('profile',{...d,notify:!!d.notify}))setCity(d.city)
    }}>
      <Field label="Name" name="name" defaultValue={me.name}/>
      <Field name="phone" label="Phone with country code" optional type="tel" defaultValue={me.phone}/>
      <Field name="city" label="City" defaultValue={me.city}/>
      <Field name="bio" label="About you" optional type="textarea" defaultValue={me.bio}/>
      <label><input type="checkbox" name="notify" defaultChecked={me.notify}/> Email notifications {demo?'(disabled in demo)':''}</label>
      <button className="btn">Save settings</button>
    </Form>
    <button className="line" onClick={async()=>{if(await act('auth/logout',{}))go('/')}}>Log out</button>
  </div>
}

export function Settings() {
  const {me}=useApp()
  return <Page title="Settings">
    <div className="settings-grid">
      <Appearance/>
      {me?<ProfileSettings key={me.id}/>:<section className="panel stack guest-settings">
        <UserRound size={26} aria-hidden="true"/>
        <h2>Account</h2>
        <p>Log in to update your profile and notification preferences.</p>
        <Link className="btn" to="/login?to=/settings">Log in</Link>
      </section>}
    </div>
  </Page>
}

export function Profile(){let {id}=useParams(),{me,users,products,act,demo}=useApp(),m=id?users[id]:me,own=m&&m.id===me?.id
if(!m)return <Page title="Member unavailable"/>
let items=products.filter(p=>p.owner===m.id&&!p.deleted&&(own||(!p.hidden&&p.qty)))
return <Page title={m.name}><div className="split"><div className="stack"><div className="panel stack"><Badge id={m.id}/><p>{m.city}</p>{m.bio&&<p>{m.bio}</p>}<Reviews id={m.id}/>{!own&&<Link className="btn" to={'/messages/'+id}>Message</Link>}</div>
{own&&<div className="panel stack"><h3>Verification</h3><p>{me.email} · {me.emailOK?'Verified':'Unverified'}</p>{!me.emailOK&&<Code purpose="email"/>}<p>Phone · {me.phoneOK?'Verified':'Unverified'}</p>{!me.phoneOK&&me.phone&&<Code purpose="phone"/>}<p>Identity · {m.identity}</p>{!['Pending','Verified'].includes(m.identity)&&<button className="line" onClick={()=>act('identity',{})}>Request optional in-person review</button>}<small>{demo?'Demo codes and reviews cannot grant verification. ':' '}Do not send identity documents in chat.</small></div>}</div>
{own&&<ProfileSettings key={me.id} onProfile/>}</div><h2 className="mb-6">Listings</h2><Grid items={items}/></Page>}

export function Messages(){let {id}=useParams(),{me,users,messages,act}=useApp(),all=messages.slice().sort((a,b)=>a.created.localeCompare(b.created)),contacts=[...new Set([...all.map(r=>r.sender===me.id?r.recipient:r.sender),id].filter(Boolean))],other=id||contacts[0]
return <Page title="Messages">{!users[other]?<p className="panel">Your inbox is empty. Start a chat from a listing.</p>:<div className="chat"><div className="stack">{contacts.map(key=><Link key={key} className={key===other?'btn':'panel'} to={'/messages/'+key}>{users[key]?.name}</Link>)}</div><div className="panel stack"><h3>{users[other].name}</h3><div className="stack">{all.filter(r=>[r.sender,r.recipient].includes(other)).map(r=><div key={r.id} className={r.sender===me.id?'bubble mine':'bubble'}>{r.text}<small>{new Date(r.created).toLocaleString()}</small></div>)}</div><Form key={other} submit={async(d,f)=>{if(await act('messages',{...d,recipient:other}))f.reset()}}><Field label="Message" type="textarea" maxLength={1800} name="text"/><button className="btn">Send message</button></Form></div></div>}</Page>}
export function Alerts(){let {alerts,act}=useApp();return <Page title="Notifications"><div className="stack">{alerts.some(a=>!a.read)&&<button className="line" onClick={()=>act('read',{})}>Mark all read</button>}{!alerts.length&&<p>No notifications yet.</p>}{[...alerts].sort((a,b)=>b.created.localeCompare(a.created)).map(a=><Link className="panel" key={a.id} to={a.link}>{!a.read&&<strong>New · </strong>}{a.text}<small>{new Date(a.created).toLocaleString()}</small></Link>)}</div></Page>}

export function Home(){let {me,live,city,cities,setCity}=useApp(),list=live.filter(p=>p.owner!==me.id),rentals=list.filter(p=>p.kind==='Rent'),cats=live.filter(p=>me.saved.includes(p.id)).map(p=>p.category)
let score=p=>Number(p.city===city)*3+Number(cats.includes(p.category))*4+Number(p.featured)
return <><main className="wrap page !min-h-0 !pb-0"><h1>Hello, {me.name.split(' ')[0]}</h1><div className="row flex-wrap"><SearchBar/><select aria-label="City" value={city} onChange={e=>setCity(e.target.value)}>{Object.keys(cities).map(c=><option key={c}>{c}</option>)}</select></div></main><Categories/><Section title="Nearby listings" items={list.filter(p=>p.city===city).slice(0,4)} to={'/explore?city='+encodeURIComponent(city)}/><Section title="Recommended for you" items={[...list].sort((a,b)=>score(b)-score(a)).slice(0,4)}/><Section title="Featured rentals" items={rentals.slice(0,4)} to="/explore?kind=Rent"/><Section title="Recently added" items={list.slice(0,4)}/></>}
