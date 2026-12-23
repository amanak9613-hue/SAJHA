import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {HashRouter,Routes,Route,Link,Outlet,useLocation} from 'react-router-dom'
import '@fontsource-variable/geist'
import './style.css'
import './readable.css'
import './app.css'
import {Context,Brand,Header,MemberNav,Page,Grid,useApp,useTheme,offline} from './core'
import {Landing,Explore,How,Sample} from './market'
import {ListItem} from './forms'
import {Details} from './product'
import {Auth,Profile,Home,Messages,Alerts,Settings} from './account'
import {Activity,Admin,Impact} from './activity'
function Saved(){let {me,live}=useApp();return <Page title="Saved items"><Grid items={live.filter(p=>me.saved.includes(p.id))}/></Page>}
async function api(path,d,method){
 let r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json','X-Sajha':'1'},body:JSON.stringify(d),signal:AbortSignal.timeout(25000)})
 let data=await r.json()
 if(!r.ok||data.error)throw Error(data.error||'Request failed.')
 return data
}
function MarketplaceLayout(){
  const {demo,db,me}=useApp()
  return <>
    <Header/>
    <Outlet/>
    <footer><div className="wrap row"><Brand/><Link to="/explore">Marketplace</Link><Link to="/how">How it works</Link><Link to="/impact">Our impact</Link><span>{offline?'Browsing preview · Sample data':(demo?'Local demo · '+db+' · ':'')+'Simulated payments only'}</span></div></footer>
    {me&&!offline&&<MemberNav/>}
  </>
}
function App(){
let [data,set]=useState(window.snapshot),[error,fail]=useState(''),[city,update]=useState(()=>{
  try {return localStorage.getItem('sajha-city')||'Greater Noida'} catch {return 'Greater Noida'}
}),loc=useLocation(),[msg,toast]=useState(''),timer=useRef(),serial=useRef(0)
const theme=useTheme(tell)
function setCity(c){update(c);try{localStorage.setItem('sajha-city',c)}catch{}}
function tell(s){toast(s);clearTimeout(timer.current);timer.current=setTimeout(()=>toast(''),4500)}
async function refresh(){if(offline)return;let n=++serial.current;try{let s=await api('state',undefined,'GET');if(n===serial.current){set(s);fail('')}}catch{fail('Connection lost. Check the local SAJHA server.')}}
async function act(path,d,method='POST',sync=true){
 if(offline){tell('Open the local server to use your account.');return}
 if(!data.me&&!path.startsWith('auth/')){location.hash='/login?to='+encodeURIComponent(loc.pathname);return}
 try{
 let r=await api(path,d,method)
 if(sync)await refresh()
 if(['auth/login','auth/signup'].includes(path)){let s=await api('state',undefined,'GET');if(s.me)setCity(s.me.city)}
 if(!path.startsWith('auth/')&&sync)tell(({messages:'Message sent',reports:'Report sent to moderators',requests:'Request sent to the owner',products:method==='DELETE'?'Listing removed':'Listing saved',reviews:'Review posted',transition:'Transaction updated'})[path]||'Changes saved')
 return r
 }catch(e){tell(e.message);return null}
}
useEffect(()=>{window.scrollTo(0,0);if(!offline)refresh()},[loc.pathname])
useEffect(()=>{if(offline)return;let t=setInterval(()=>{if(!document.hidden)refresh()},10000);window.addEventListener('focus',refresh);return()=>{clearInterval(t);window.removeEventListener('focus',refresh)}},[])
if(!data)return <main className="wrap page">{error?<button className="btn" onClick={refresh}>Retry connection</button>:'Loading SAJHA…'}</main>
let live=data.products.filter(p=>p.qty&&!p.hidden&&!p.deleted&&!data.users[p.owner].disabled).sort((a,b)=>b.created.localeCompare(a.created))
let cities={...data.cities,[city]:data.cities[city]||null};for(let p of live)if(!cities[p.city])cities[p.city]=null
let privateRoutes={'/profile':<Profile/>,'/list':<ListItem key="new"/>,'/edit/:id':<ListItem key={loc.pathname}/>,'/home':<Home/>,'/messages':<Messages/>,'/messages/:id':<Messages/>,'/alerts':<Alerts/>,'/saved':<Saved/>,'/activity':<Activity/>,'/admin':<Admin/>}
const accountRoutes={'/login':<Home/>,...privateRoutes}
const needsLogin=!offline&&!data.me
return <Context.Provider value={{...data,...theme,cities,live,city,setCity,act,tell}}>
{error&&<div role="alert" className="note">{error} <button onClick={refresh} className="line">Retry</button></div>}
<Routes>
{needsLogin&&Object.keys(accountRoutes).map(path=><Route key={path} path={path} element={<Auth/>}/>)}
<Route element={<MarketplaceLayout/>}>
<Route path="/" element={<><Landing/><Impact compact/><section className="wrap blocky"><h2>Neighbourhood stories</h2><div className="steps"><div>“I borrowed a drill for two shelves and returned it that evening.”<small>Kabir · Sample story</small></div><div>“My old books found a reader just one street away.”<small>Meera · Sample story</small></div><div>“Renting a camera helped me choose a lens before I bought one.”<small>Aarav · Sample story</small></div></div></section></>}/>
<Route path="/explore" element={<Explore/>}/><Route path="/how" element={<How/>}/><Route path="/impact" element={<Impact/>}/><Route path="/item/:id" element={offline?<Sample/>:<Details key={loc.pathname}/>}/><Route path="/member/:id" element={<Profile/>}/>
<Route path="/settings" element={<Settings/>}/>
{!needsLogin&&Object.entries(accountRoutes).map(([path,element])=><Route key={path} path={path} element={offline?<Sample/>:element}/>)}
<Route path="*" element={<Page title="Page not found"><Link className="line" to="/">Back home</Link></Page>}/>
</Route>
</Routes>
{msg&&<button role="status" className="toast" onClick={()=>toast('')}>{msg}</button>}</Context.Provider>}
createRoot(document.getElementById('root')).render(<HashRouter><App/></HashRouter>)
