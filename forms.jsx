import React,{useState} from 'react'
import {Link,useNavigate,useParams} from 'react-router-dom'
import {Camera,X,MapPin} from 'lucide-react'
import {useApp,Page,img,cost,rupees} from './core'

export function Form({children,submit,className='stack'}){
let [busy,set]=useState(false),[error,fail]=useState('')
return <form className={className} onSubmit={async e=>{e.preventDefault();if(busy)return;let f=e.currentTarget;set(true);fail('');try{await submit(Object.fromEntries(new FormData(f)),f)}catch(err){fail(err.message)}finally{set(false)}}}><fieldset disabled={busy} className="contents">{children}</fieldset>{busy&&<p role="status">Please wait…</p>}{error&&<p className="note" role="alert">{error}</p>}</form>}
export function Field({label,name,options,type='text',optional=false,...props}){let p={name,required:!optional,...props};return <label className="field">{label}{options?<select {...p}>{options.map(o=><option key={o} value={o}>{o}</option>)}</select>:type==='textarea'?<textarea rows="4" {...p}/>:<input type={type} {...p}/>}</label>}
export function Photos({photos,change,proof=false}){
let {act}=useApp(),[busy,set]=useState(false),[error,fail]=useState('')
async function upload(e){
 let files=[...e.currentTarget.files];e.currentTarget.value=''
 set(true);fail('')
 try{
 let list=[...photos]
 if(files.length+list.length>(proof?1:6))throw Error('Too many photos.')
 for(let file of files){
 if(file.size>16000000||!/^image\/(png|jpeg|webp)$/.test(file.type))throw Error('Use JPEG, PNG or WebP under 16 MB.')
 let source=await createImageBitmap(file),c=document.createElement('canvas'),scale=Math.min(1,1500/Math.max(source.width,source.height))
 c.width=source.width*scale;c.height=source.height*scale;c.getContext('2d').drawImage(source,0,0,c.width,c.height);source.close()
 let r=await act('upload',{data:c.toDataURL('image/jpeg',.87).split(',')[1],proof},'POST',false)
 if(r)list.push(r.url)
 }
 change(list)
 }catch(e){fail(e.message)}finally{set(false)}
}
return <div className="stack"><div className="flex flex-wrap gap-3">{photos.map((s,i)=><button className="thumb relative" key={s} type="button" aria-label="Remove photo" onClick={()=>change(photos.filter((_,j)=>j!==i))}><img src={img(s)} alt="Uploaded"/><X className="absolute top-1 right-1 bg-white rounded-full" size={20}/></button>)}</div>{photos.length<(proof?1:6)&&<label className="drop"><Camera/>{busy?'Uploading…':proof?'Add condition photo':'Choose up to 6 photos'}<input type="file" className="sr-only" disabled={busy} multiple={!proof} accept="image/jpeg,image/png,image/webp" onChange={upload}/></label>}{error&&<p role="alert">{error}</p>}</div>}
export function MapLink({where}){return <a className="inline-flex gap-2 items-center line" href={'https://www.openstreetmap.org/search?query='+encodeURIComponent(where)} target="_blank" rel="noreferrer"><MapPin size={17}/>View on OpenStreetMap</a>}
export function ListItem(){
let {id}=useParams(),{products,me,act,categories,conditions,today,kinds,city,spatial}=useApp(),go=useNavigate(),old=products.find(x=>x.id===id)
let [step,set]=useState(0),[p,edit]=useState({name:'',description:'',photos:[],condition:'Good',category:categories[0],kind:'Sell',qty:1,price:'',deposit:0,minimum:1,maximum:30,start:today,end:'',late:'Extensions must be agreed in writing. No automatic fees.',city,area:'',value:0,...old,lat:old?.point_source==='pickup'?old.lat:'',lng:old?.point_source==='pickup'?old.lng:'',grams:Math.round((old?.weight||0)*1000)})
if(id&&(!old||old.owner!==me.id||old.deleted))return <Page title="Listing unavailable"/>
let titles=['Add photos','Describe your item','Choose a category','How will you share it?','Price & quantity','Pickup location','Review your listing']
let f=(key,label,type='text',opts={})=><Field key={key} label={label} type={type} name={key} value={p[key]} onChange={e=>edit({...p,[key]:e.target.value})} {...opts}/>
let n=(key,label,min=0,max=10000000)=>f(key,label,'number',{min,max})
return <Page title={id?'Edit listing':'List an item'}><div className="narrow panel"><p>Step {step+1} of 7</p><progress value={step+1} max="7"/><h2>{titles[step]}</h2>
<Form key={step} submit={async()=>{if(step<6){set(step+1);return}let r=await act('products',p,id?'PUT':'POST');if(r)go('/item/'+r.id)}}>
{step===0&&<Photos photos={p.photos} change={photos=>edit({...p,photos})}/>}
{step===1&&<>{f('name','Title','text',{maxLength:90})}{f('description','Description and any flaws','textarea',{maxLength:1800})}{f('condition','Condition','text',{options:conditions})}</>}
{step===2&&f('category','Category','text',{options:categories})}
{step===3&&<div className="tabs">{kinds.map(k=><button key={k} type="button" className={p.kind===k?'selected':''} onClick={()=>edit({...p,kind:k})}>{k}</button>)}</div>}
{step===4&&<>{n('qty','Available units',1,10000)}{['Sell','Rent'].includes(p.kind)&&n('price',p.kind==='Rent'?'Daily rate per unit (₹)':'Price per unit (₹)',1)}
{p.kind==='Rent'&&<>{n('deposit','Refundable deposit per unit (₹)')}<div className="pair">{n('minimum','Minimum days',1,365)}{n('maximum','Maximum days',+p.minimum,365)}</div><div className="pair">{f('start','Available from','date')}{f('end','Available through','date',{min:p.start>today?p.start:today})}</div>{f('late','Late return policy','textarea',{maxLength:500})}<p>Weekly rate {rupees(p.price*6)} · 30 days {rupees(p.price*21)}</p></>}
<p>Optional estimates for the impact dashboard. Leave zero if unknown.</p>{n('value','Replacement cost per unit (₹)')}{n('grams','Weight per unit (grams)')}</>}
{step===5&&<>{f('city','City','text',{maxLength:80})}{f('area','Neighbourhood (no street address)','text',{maxLength:80})}<MapLink where={p.area+', '+p.city}/>
{spatial&&<><p>Optional public pickup point</p>
<small>Use a public landmark, never your home. Coordinates are rounded to three decimals. Leave both blank to use the city centre where available.</small>
<div className="pair">{f('lat','Latitude','number',{step:'any',min:-90,max:90,optional:p.lng===''})}
{f('lng','Longitude','number',{step:'any',min:-180,max:180,optional:p.lat===''})}</div></>}</>}
{step===6&&<><img className="rounded-2xl w-48" src={img(p.photos[0])} alt={p.name}/><h3>{p.name} · {p.kind} · {cost(p)}</h3><p>{p.category} · {p.condition} · {p.qty} available</p><p>{p.area}, {p.city}</p>{spatial&&p.lat!==''&&<small>Public pickup point {Number(p.lat).toFixed(3)}, {Number(p.lng).toFixed(3)}</small>}<p>{p.description}</p>{p.kind==='Rent'&&<p>{p.start} – {p.end} · {rupees(p.deposit)} deposit · {p.minimum}–{p.maximum} days. {p.late}</p>}</>}
<div className="row">{step>0?<button className="line" type="button" onClick={()=>set(step-1)}>Back</button>:<span/>}<button className="btn" disabled={!p.photos.length}>{step<6?'Continue':id?'Save changes':'Publish listing'}</button></div></Form></div></Page>}
