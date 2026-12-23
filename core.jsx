import React,{useContext,createContext,useState} from 'react'
import {Link,NavLink,useNavigate,useLocation} from 'react-router-dom'
import {Search,Heart,MapPin,ShieldCheck,Shield,Plus,ChevronDown,Menu,X,Bell,MessageCircle,House,Compass,UserRound} from 'lucide-react'
export const Context=createContext(null)
export const useApp=()=>useContext(Context)
export const rupees=n=>'₹'+Number(n).toLocaleString('en-IN')
export const cost=p=>p.kind==='Donate'?'Free':p.kind==='Exchange'?'Exchange':rupees(p.price)+(p.kind==='Rent'?' / day':'')
export const mode=k=>({Sell:'Buy',Rent:'Rent',Donate:'Free',Exchange:'Exchange'})[k]
export const img=s=>window.assets?.[s]||s
export const offline=!!window.snapshot
export function Brand(){return <Link className="brand" to="/"><img src={img('/SAJHA.svg')} alt="SAJHA"/></Link>}
export function useTheme(tell) {
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === 'dark')
  function apply(value) {
    const root = document.documentElement
    root.dataset.theme = value
    root.style.colorScheme = value
    const meta = document.querySelector('meta[name="theme-color"]')
    if (meta) meta.content = value === 'dark' ? '#252329' : '#DDE3E8'
    setDark(value === 'dark')
  }
  React.useEffect(() => {
    function sync(event) {
      if (event.key === 'sajha-theme' || event.key === null) {
        apply(event.newValue === 'dark' ? 'dark' : 'light')
      }
    }
    window.addEventListener('storage', sync)
    return () => window.removeEventListener('storage', sync)
  }, [])
  function chooseTheme(value) {
    apply(value)
    try { localStorage.setItem('sajha-theme', value) }
    catch { tell?.('Theme changed for this tab. Browser storage is unavailable.') }
  }
  return {dark, chooseTheme}
}

const destinations = [
  ['/home','Home',House],
  ['/explore','Explore',Compass],
  ['/saved','Saved',Heart],
  ['/messages','Messages',MessageCircle],
  ['/profile','Profile',UserRound]
]

export function MemberNav(){
  const {pathname}=useLocation()
  return <nav className="member-nav" aria-label="Main navigation">
    {destinations.map(([path,label,Icon])=>{
      const section=(path==='/home' && pathname==='/login') ||
        (path==='/explore' && pathname.startsWith('/item/'))
      return <NavLink key={path} to={path} className={({isActive})=>isActive||section?'current':''}>
        <Icon aria-hidden="true" size={22} strokeWidth={1.85}/>
        <span>{label}</span>
      </NavLink>
    })}
  </nav>
}

export function Header(){
const {me,alerts,city,setCity,cities}=useApp(),[open,toggle]=useState(false)
const location=useLocation()
React.useEffect(()=>toggle(false),[location])
return <header><div className="wrap nav"><Brand/>
<nav className={open?'shown':''} onClick={()=>toggle(false)}>
{me?<Link to="/activity">Rentals &amp; orders</Link>:<Link to="/explore">Marketplace</Link>}
<Link to="/how">How it works</Link><Link to="/impact">Our impact</Link>
{!me&&<><Link className="mobil" to="/saved">Saved</Link><Link className="mobil" to="/profile">Log in</Link></>}
{me?.admin&&<Link to="/admin">Admin</Link>}
<Link to="/settings">Settings</Link></nav>
<div className="tools"><label className="city"><MapPin size={18}/>{city}<ChevronDown size={15}/><select aria-label="Your location" value={city} onChange={e=>setCity(e.target.value)}>{Object.keys(cities).map(c=><option key={c}>{c}</option>)}</select></label>
{me?<Link className="relative" to="/alerts" aria-label="Notifications"><Bell size={20}/>{alerts.some(a=>!a.read)&&<b className="dot"/>}</Link>
  :<><Link className="wide" to="/saved" aria-label="Saved items"><Heart size={21}/></Link><Link to="/profile" className="wide login">Log in</Link></>}
<Link className="btn" aria-label="List an item" to="/list"><Plus size={18}/><span>List an item</span></Link><button className="mobil" aria-label="Menu" aria-expanded={open} onClick={()=>toggle(!open)}>{open?<X/>:<Menu/>}</button>
</div></div></header>}
export function SearchBar({initial='',submit}){let go=useNavigate();return <form className="search" onSubmit={e=>{e.preventDefault();let q=e.target.q.value.trim();submit?submit(q):go('/explore?q='+encodeURIComponent(q))}}><Search size={21}/><input aria-label="Search marketplace" name="q" defaultValue={initial} placeholder="What are you looking for?"/><button className="btn">{submit?'Search':'Explore'}</button></form>}
export function Badge({id}){let m=useApp().users[id];let label=m.identity==='Verified'?'Identity verified':m.phoneOK&&m.emailOK?'Contact verified':m.emailOK?'Email verified':m.phoneOK?'Phone verified':'Unverified';return <span className="inline-flex items-center gap-1 text-xs">{label==='Unverified'?<Shield size={14}/>:<ShieldCheck size={14}/>}{label}</span>}
export function Save({p}){let {me,act}=useApp(),go=useNavigate(),saved=me?.saved.includes(p.id);return <button className="save" aria-label={saved?'Unsave '+p.name:'Save '+p.name} onClick={()=>me?act('saved',{id:p.id}):go('/login?to=/item/'+p.id)}><Heart size={19} fill={saved?'currentColor':'none'}/></button>}
export function Grid({items}){return items.length?<div className="cards">{items.map(p=><article key={p.id}><Link to={'/item/'+p.id}><div className="photo"><img alt={p.name} src={img(p.photos[0])}/><span className="tag">{mode(p.kind)}</span></div><h3>{p.name}</h3><strong>{cost(p)}</strong><p className="meta"><MapPin size={14}/>{p.city} · {p.condition}</p>{p.distance&&<small>{(p.distance.meters/1000).toFixed(1)} km ({p.distance.source==='city'?'city centre':'pickup point'})</small>}<Badge id={p.owner}/></Link><Save p={p}/></article>)}</div>:<div className="panel">No items here yet. <Link to="/explore" className="line">Browse all listings</Link></div>}
export function Section({title,items,to='/explore'}){return <section className="wrap blocky"><div className="row"><h2>{title}</h2><Link className="line" to={to}>View all</Link></div><Grid items={items}/></section>}
export function Page({title,children}){return <main className="wrap page"><h1>{title}</h1>{children}</main>}
export function Empty({children}){return <p className="panel">{children}</p>}
