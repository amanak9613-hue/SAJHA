import React,{useState} from 'react'
import {Link,useSearchParams,useParams} from 'react-router-dom'
import {Laptop,Sofa,BookOpen,Shirt,Dumbbell,WashingMachine,Drill,BrickWall,LayoutGrid,Plus,Leaf,SlidersHorizontal} from 'lucide-react'
import {useApp,Page,SearchBar,Section,Grid,mode,img,cost,Save,Badge} from './core'
const icons=[Laptop,Sofa,BookOpen,Shirt,Dumbbell,WashingMachine,Drill,BrickWall,LayoutGrid]
const labels=['Electronics','Furniture','Books','Fashion','Sports','Appliances','Tools','Materials','Other']
export function Categories(){let {categories}=useApp();return <section className="wrap blocky"><div className="row"><h2>Browse by category</h2><Link to="/explore" className="line">View all</Link></div><div className="cats">{categories.map((c,i)=>{let Icon=icons[i];return <Link key={c} to={'/explore?category='+encodeURIComponent(c)}><Icon size={30} strokeWidth={1.45}/>{labels[i]}</Link>})}</div></section>}
export function Landing(){let {live}=useApp();return <>
<div className="hero"><div className="wrap inner"><div className="scene"><img src={img('/scene.webp')} alt="An oak lounge chair, a vintage camera and a sage city bike"/>{[['2',29,51],['3',75,39],['1',18,78]].map(([id,x,y])=>{let p=live.find(p=>p.id===id);return p&&<Link className="spot" aria-label={p.name} key={id} style={{left:x+'%',top:y+'%'}} to={'/item/'+id}><Plus size={17}/><span>{p.name} · {cost(p)}</span></Link>})}</div>
<div className="copy"><div className="eyebrow"><Leaf size={17}/> Own Less. Access More. Waste Nothing.</div><h1>Everything You Need.<br/>Without Owning<br/><em>Everything.</em></h1>
<p>Discover, rent, exchange and reuse products around you. Save money, reduce waste and make better use of existing resources.</p><SearchBar/></div></div></div>
<Categories/><Section title="Featured finds" items={live.filter(p=>p.featured).sort((a,b)=>+a.id-+b.id).slice(0,4)}/><Section title="Recently listed" items={live.slice(0,4)}/><How/></>}
export function How(){return <section className="wrap blocky"><h2>How SAJHA works</h2><div className="steps">{[['Find it nearby','Search by neighbourhood, price and condition, or list something of your own.'],['Agree on the details','Message the owner and request a pickup. Review rental dates and deposits together.'],['Give it a second life','Meet in a public place, check the item and confirm the handover. Photograph rentals again on return.']].map(([h,p])=><div key={h}><h3>{h}</h3><p>{p}</p></div>)}</div><Link to="/explore" className="btn">Explore marketplace</Link></section>}
function useRadius(radius,origin,live){
  const [result,update]=useState(null)
  const signature=live.map(p=>[p.id,p.lat,p.lng,p.point_source].join(':')).join('|')
  const key=JSON.stringify([radius,origin,signature])
  React.useEffect(()=>{
    if(!radius||!origin)return
    const controller=new AbortController()
    const timer=setTimeout(()=>controller.abort(),12000)
    let current=true
    fetch('/api/nearby',{method:'POST',headers:{'Content-Type':'application/json','X-Sajha':'1'},
      body:JSON.stringify({lat:origin[0],lng:origin[1],meters:1000*Number(radius)}),signal:controller.signal})
      .then(async response=>{
        if(!response.ok)throw Error()
        const {matches}=await response.json()
        if(current)update({key,byId:new Map(matches.map(m=>[m.id,m]))})
      }).catch(()=>{if(current)update({key,error:true})}).finally(()=>clearTimeout(timer))
    return ()=>{current=false;clearTimeout(timer);controller.abort()}
  },[key])
  return radius&&result?.key===key?result:null
}

export function Explore(){let {live,categories,kinds,conditions,cities,city,spatial}=useApp(),[q,set]=useSearchParams()
const [position,locate]=useState(null),[locStatus,status]=useState('')
const radius=spatial?q.get('radius'):null,centre=q.get('city')||city
const origin=position||cities[centre]
const result=useRadius(radius,Array.isArray(origin)?origin:null,live)
function usePosition(){
  if(!navigator.geolocation)return status('Location unavailable. Choose a city instead.')
  status('Locating…')
  navigator.geolocation.getCurrentPosition(({coords})=>{
    locate([coords.latitude,coords.longitude]);status('')
  },()=>status('Location unavailable. Choose a city instead.'),{timeout:10000})
}

let change=(key,v)=>{let next=new URLSearchParams(q);v?next.set(key,v):next.delete(key);set(next,{replace:true})}
let items=live.filter(p=>['category','city','condition','kind'].every(k=>!q.get(k)||q.get(k)===p[k])&&(!q.get('max')||p.price<=+q.get('max'))&&p.price>=Number(q.get('min')||0)&&p.qty>=Number(q.get('qty')||1)&&[p.name,p.description,p.category,p.area,p.city].join(' ').toLowerCase().includes((q.get('q')||'').toLowerCase()))
if(radius){
  items=items.filter(p=>result?.byId?.has(p.id)).map(p=>({...p,distance:result.byId.get(p.id)}))
  if(!q.get('sort'))items.sort((a,b)=>a.distance.meters-b.distance.meters)
}
if(q.get('sort'))items.sort((a,b)=>(q.get('sort')==='Lowest price'?1:-1)*(a.price-b.price))
return <Page title="Marketplace"><SearchBar key={q.get('q')} initial={q.get('q')||''} submit={v=>change('q',v)}/><div className="tabs">{['',...kinds].map(k=><button key={k} className={k===(q.get('kind')||'')?'selected':''} onClick={()=>change('kind',k)}>{mode(k)||'All items'}</button>)}</div><div className="filters">{[['category','All categories',categories],['city','All locations',Object.keys(cities)],['condition','Any condition',conditions],['sort',radius?'Nearest first':'Newest first',['Lowest price','Highest price']]].map(([k,l,opts])=><select aria-label={l} value={q.get(k)||''} key={k} onChange={e=>change(k,e.target.value)}><option value="">{l}</option>{opts.map(v=><option key={v}>{v}</option>)}</select>)}{['min','max','qty'].map((k,i)=><input aria-label={k} key={k} type="number" min={i===2?1:0} placeholder={['Min ₹','Max ₹','Quantity'][i]} value={q.get(k)||''} onChange={e=>change(k,e.target.value)}/>)}{spatial&&<select aria-label="Search radius" value={radius||''} onChange={e=>change('radius',e.target.value)}>
<option value="">Any distance</option>{[2,5,10,25,50,100].map(k=><option key={k} value={k}>Within {k} km</option>)}</select>}
<button className="line" onClick={()=>{set({});locate(null);status('')}}>Reset</button></div>
{radius&&<div className="panel stack">
<div className="row flex-wrap"><strong>{position?'From your location':Array.isArray(origin)?'From '+centre+' city centre':'Choose a supported city or use your location'}</strong>
<button className="line" disabled={locStatus==='Locating…'} onClick={position?()=>locate(null):usePosition}>{position?'Use city centre':'Use my location'}</button></div>
<small>Distances are approximate. Only mapped listings appear. Your location is sent to SAJHA for this search.</small>
{locStatus&&<small role="status">{locStatus}</small>}</div>}
{radius&&!result?.byId?<p className="my-6" role="status">{result?.error?'Distance search unavailable. Reset to see all items.':Array.isArray(origin)?'Finding nearby listings…':'No search centre selected.'}</p>:<><p className="my-6">{items.length} results</p><Grid items={items}/></>}</Page>}
export function Gallery({p}){let [i,set]=useState(0);return <div><div className="photo"><img src={img(p.photos[i]||p.photos[0])} alt={p.name}/><Save p={p}/></div><div className="flex gap-3 mt-3 flex-wrap">{p.photos.map((s,j)=><button className={j===i?'thumb active':'thumb'} key={s} onClick={()=>set(j)}><img src={img(s)} alt={'Photo '+(j+1)}/></button>)}</div></div>}
export function Sample(){let {id}=useParams(),{live}=useApp(),p=live.find(x=>x.id===id)
return p?<Page title={p.name}><div className="split"><Gallery p={p}/><div><h2>{cost(p)}</h2><p>{p.description}</p><p>{p.area}, {p.city} · {p.condition}</p><Badge id={p.owner}/><p className="note">Browsing preview only. Transactions require the local server.</p><Link className="btn" to="/explore">Explore marketplace</Link></div></div></Page>:<Page title="Preview in progress"><p>Accounts, listing changes and transactions require the full local application. Payments will be simulations.</p><Link to="/explore" className="btn">Browse listings</Link></Page>}
