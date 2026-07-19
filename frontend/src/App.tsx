import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { api, User } from './api'

type AnyRecord = Record<string, any>

type NavItem = { id: string; label: string; icon: string; roles?: string[] }

const ALL_ROLES = ['super_admin','kitchen_admin','branch_manager','chef','inventory_manager','dispatcher','delivery_agent','finance_analyst','support_agent','customer']
const navItems: NavItem[] = [
  { id: 'dashboard', label: 'Command Center', icon: '⌂', roles: ALL_ROLES.filter(r => r !== 'customer') },
  { id: 'orders', label: 'Orders', icon: '▤', roles: ALL_ROLES },
  { id: 'kds', label: 'Kitchen Display', icon: '▣', roles: ['super_admin','kitchen_admin','branch_manager','chef','dispatcher','support_agent'] },
  { id: 'delivery', label: 'Delivery & Dispatch', icon: '⌁', roles: ['super_admin','kitchen_admin','branch_manager','dispatcher','delivery_agent'] },
  { id: 'inventory', label: 'Inventory', icon: '◇', roles: ['super_admin','kitchen_admin','branch_manager','inventory_manager'] },
  { id: 'menu', label: 'Menu Management', icon: '♨', roles: ['super_admin','kitchen_admin','branch_manager','chef'] },
  { id: 'procurement', label: 'Procurement', icon: '▧', roles: ['super_admin','kitchen_admin','branch_manager','inventory_manager'] },
  { id: 'analytics', label: 'Finance & Analytics', icon: '▥', roles: ['super_admin','kitchen_admin','branch_manager','finance_analyst'] },
  { id: 'branches', label: 'Branches', icon: '⌂', roles: ['super_admin','kitchen_admin'] },
  { id: 'customers', label: 'Customers', icon: '♙', roles: ['super_admin','kitchen_admin','branch_manager','support_agent','finance_analyst'] },
  { id: 'team', label: 'Users & Roles', icon: '♟', roles: ['super_admin','kitchen_admin','branch_manager','dispatcher'] },
  { id: 'audit', label: 'Audit & Security', icon: '◎', roles: ['super_admin','kitchen_admin'] },
]

const roleNames: Record<string,string> = {
  super_admin: 'Super Administrator', kitchen_admin: 'Kitchen Administrator', branch_manager: 'Branch Manager', chef: 'Chef / KDS Operator', inventory_manager: 'Inventory Manager', dispatcher: 'Dispatch Controller', delivery_agent: 'Delivery Agent', finance_analyst: 'Finance Analyst', support_agent: 'Customer Support', customer: 'Customer'
}

const demoAccounts = [
  ['Super Admin','admin@kitchenops.io'], ['Kitchen Admin','kitchenadmin@kitchenops.io'], ['Branch Manager','manager@kitchenops.io'], ['Chef','chef@kitchenops.io'], ['Inventory','inventory@kitchenops.io'], ['Dispatcher','dispatcher@kitchenops.io'], ['Rider','rider@kitchenops.io'], ['Finance','finance@kitchenops.io'], ['Support','support@kitchenops.io'], ['Customer','customer@kitchenops.io']
]

function formatMoney(value: number) { return new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(value || 0) }
function formatDate(value: string) { return new Date(value).toLocaleString('en-IN',{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'}) }
function statusClass(status: string) { return `status status-${String(status).replaceAll('_','-')}` }

function Login({ onLogin }: { onLogin: (u: User) => void }) {
  const [email,setEmail] = useState('admin@kitchenops.io')
  const [password,setPassword] = useState('Kitchen123!')
  const [loading,setLoading] = useState(false)
  const [error,setError] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault(); setLoading(true); setError('')
    try {
      const result = await api<{access_token:string,user:User}>('/api/auth/login',{method:'POST',body:JSON.stringify({email,password})})
      localStorage.setItem('kitchenops_token',result.access_token)
      localStorage.setItem('kitchenops_user',JSON.stringify(result.user))
      onLogin(result.user)
    } catch (err:any) { setError(err.message) } finally { setLoading(false) }
  }
  return <div className="login-shell">
    <div className="login-visual">
      <div className="brand brand-large"><span className="brand-mark">♨</span><div><strong>KitchenOps</strong><small>Enterprise Command Cloud</small></div></div>
      <div className="hero-copy"><span className="eyebrow">MULTI-BRAND CLOUD KITCHEN OS</span><h1>Run every kitchen, order and delivery from one control tower.</h1><p>Real-time kitchen display, inventory intelligence, dispatch operations, financial analytics and complete role-based governance.</p></div>
      <div className="login-metrics"><div><b>99.9%</b><span>Operations visibility</span></div><div><b>10 Roles</b><span>Actor-based portals</span></div><div><b>Live</b><span>Order orchestration</span></div></div>
    </div>
    <div className="login-panel">
      <form className="login-card" onSubmit={submit}>
        <span className="eyebrow">SECURE OPERATIONS ACCESS</span><h2>Welcome back</h2><p>Sign in to your KitchenOps workspace.</p>
        <label>Email address<input value={email} onChange={e=>setEmail(e.target.value)} type="email" /></label>
        <label>Password<input value={password} onChange={e=>setPassword(e.target.value)} type="password" /></label>
        {error && <div className="error">{error}</div>}
        <button className="primary-btn" disabled={loading}>{loading?'Signing in...':'Open Command Center'}</button>
        <div className="demo-title">Demo actor accounts <span>Password: Kitchen123!</span></div>
        <div className="demo-grid">{demoAccounts.map(([label,mail])=><button type="button" key={mail} onClick={()=>setEmail(mail)} className={email===mail?'selected':''}><b>{label}</b><small>{mail}</small></button>)}</div>
      </form>
    </div>
  </div>
}

function App() {
  const [user,setUser] = useState<User|null>(()=>{ try { return JSON.parse(localStorage.getItem('kitchenops_user') || 'null') } catch { return null } })
  const [page,setPage] = useState(user?.role==='customer'?'orders':'dashboard')
  const [toast,setToast] = useState('')
  const [branchId,setBranchId] = useState<number|undefined>(user?.branch_id || undefined)
  const [branches,setBranches] = useState<AnyRecord[]>([])

  const showToast = (message:string) => { setToast(message); window.setTimeout(()=>setToast(''),2500) }
  useEffect(()=>{ if(user) api<AnyRecord[]>('/api/branches').then(setBranches).catch(()=>{}) },[user])
  if (!user) return <Login onLogin={u=>{setUser(u);setPage(u.role==='customer'?'orders':'dashboard');setBranchId(u.branch_id||undefined)}} />

  const visibleNav = navItems.filter(n=>!n.roles || n.roles.includes(user.role))
  function logout(){localStorage.clear();setUser(null)}
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">♨</span><div><strong>KitchenOps Pro</strong><small>Enterprise Control Tower</small></div></div>
      <nav>{visibleNav.map(item=><button key={item.id} onClick={()=>setPage(item.id)} className={page===item.id?'active':''}><span>{item.icon}</span>{item.label}{item.id==='orders'&&<i>18</i>}</button>)}</nav>
      <div className="system-card"><span>PLATFORM HEALTH</span><b><i></i> All systems operational</b><small>API • Database • Dispatch • KDS</small></div>
      <div className="profile"><div className="avatar">{user.full_name.split(' ').map(x=>x[0]).slice(0,2).join('')}</div><div><b>{user.full_name}</b><small>{roleNames[user.role]}</small></div><button onClick={logout}>↪</button></div>
    </aside>
    <main>
      <header className="topbar">
        <div className="branch-select"><span>▦</span><select value={branchId || ''} onChange={e=>setBranchId(e.target.value?Number(e.target.value):undefined)} disabled={!!user.branch_id && user.role!=='super_admin'}><option value="">All Branches</option>{branches.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></div>
        <div className="top-actions"><div className="search">⌕ <input placeholder="Search orders, menu, customers..." /></div><button>◔</button><button className="notification-dot">♢</button></div>
      </header>
      <div className="page-content">
        {page==='dashboard' && <Dashboard branchId={branchId} onNavigate={setPage} />}
        {page==='orders' && <Orders user={user} branchId={branchId} toast={showToast} />}
        {page==='kds' && <KDS toast={showToast} />}
        {page==='delivery' && <Deliveries user={user} toast={showToast} />}
        {page==='inventory' && <Inventory branchId={branchId} toast={showToast} />}
        {page==='menu' && <Menu branchId={branchId} toast={showToast} />}
        {page==='procurement' && <Procurement branchId={branchId} toast={showToast} />}
        {page==='analytics' && <Analytics branchId={branchId} />}
        {page==='branches' && <Branches toast={showToast} />}
        {page==='customers' && <Customers />}
        {page==='team' && <Team user={user} toast={showToast} />}
        {page==='audit' && <Audit />}
      </div>
    </main>
    {toast && <div className="toast">✓ {toast}</div>}
  </div>
}

function PageTitle({eyebrow,title,subtitle,action}:{eyebrow:string,title:string,subtitle:string,action?:any}) { return <div className="page-title"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{subtitle}</p></div>{action}</div> }
function Empty({text}:{text:string}){return <div className="empty">{text}</div>}

function Dashboard({branchId,onNavigate}:{branchId?:number,onNavigate:(p:string)=>void}) {
  const [data,setData] = useState<AnyRecord|null>(null); const [notifications,setNotifications]=useState<AnyRecord[]>([])
  useEffect(()=>{api<AnyRecord>(`/api/dashboard/summary${branchId?`?branch_id=${branchId}`:''}`).then(setData);api('/api/notifications').then((x:any)=>setNotifications(x))},[branchId])
  if(!data) return <div className="loading">Loading command center...</div>
  const m=data.metrics
  return <>
    <PageTitle eyebrow="LIVE OPERATIONS" title="Good morning, Commander" subtitle="Here is what is happening across your kitchen network today." action={<button className="outline-btn">▣ Export report</button>} />
    <div className="metric-grid">
      <Metric icon="₹" label="Revenue today" value={formatMoney(m.revenue_today)} delta="+18.6% vs yesterday" />
      <Metric icon="▤" label="Total orders" value={m.total_orders} delta="+12.4% today" />
      <Metric icon="◷" label="Average prep" value={`${m.average_prep_minutes} min`} delta="Live kitchen cycle" warning />
      <Metric icon="⊘" label="Cancellation" value={`${m.cancellation_rate}%`} delta="Within SLA" />
      <Metric icon="★" label="Customer rating" value={`${m.customer_rating} / 5`} delta="+0.2 this month" />
    </div>
    <div className="dashboard-layout">
      <section className="card orders-panel span-2"><CardHeader title="Order orchestration" link="View all orders" onClick={()=>onNavigate('orders')} />
        <div className="order-tabs">{Object.entries(data.status_counts).map(([k,v]:any)=><span key={k}>{k}<b>{v}</b></span>)}</div>
        <table><thead><tr><th>Order</th><th>Customer</th><th>Channel</th><th>Amount</th><th>Placed</th><th>Status</th></tr></thead><tbody>{data.recent_orders.slice(0,6).map((o:any)=><tr key={o.id}><td><b>{o.order_number}</b><small>{o.items.length} items</small></td><td>{o.customer_name}</td><td>{o.channel}</td><td><b>{formatMoney(o.total)}</b></td><td>{formatDate(o.placed_at)}</td><td><span className={statusClass(o.status)}>{o.status}</span></td></tr>)}</tbody></table>
      </section>
      <section className="card"><CardHeader title="Kitchen flow" link="Open KDS" onClick={()=>onNavigate('kds')} /><div className="station-list">{['Curry','Grill','Rice','Wok','Dessert'].map((name,i)=><div key={name}><span><i style={{opacity:.3+i*.12}}></i>{name} station</span><b>{[7,5,4,3,2][i]} orders</b></div>)}</div><div className="chef-load"><span>Chef workload</span><div><b>Chef Kavya</b><progress value="82" max="100" /></div><div><b>Chef Imran</b><progress value="64" max="100" /></div><div><b>Chef Neha</b><progress value="51" max="100" /></div></div></section>
      <section className="card"><CardHeader title="Delivery control" link="Dispatch board" onClick={()=>onNavigate('delivery')} /><div className="delivery-stats"><div><b>15</b><span>Out for delivery</span></div><div><b>24m</b><span>Average ETA</span></div><div><b>{m.on_time_rate}%</b><span>On-time rate</span></div></div><div className="map-sim"><i className="road road-1"></i><i className="road road-2"></i><span className="pin pin-a">A</span><span className="pin pin-b">B</span><span className="pin pin-c">R</span></div></section>
      <section className="card"><CardHeader title="Inventory health" link="Manage stock" onClick={()=>onNavigate('inventory')} /><div className="donut" style={{'--value':'76%' } as any}><div><b>76%</b><span>Stock health</span></div></div><div className="low-stock">{data.low_stock.length?data.low_stock.map((i:any)=><div key={i.id}><span>{i.name}</span><b>{i.quantity} {i.unit}</b></div>):<Empty text="All ingredients healthy" />}</div></section>
      <section className="card span-2"><CardHeader title="Orders by time" link="Full analytics" onClick={()=>onNavigate('analytics')} /><div className="bar-chart">{data.hourly_orders.map((x:any,i:number)=><div key={x.hour}><i style={{height:`${Math.max(12,x.orders*10+i*2)}px`}}></i><span>{x.hour}</span></div>)}</div><div className="analytics-strip"><div><span>Top channel</span><b>{Object.entries(data.channel_counts).sort((a:any,b:any)=>b[1]-a[1])[0]?.[0] || 'Direct'}</b></div><div><span>Active orders</span><b>{m.active_orders}</b></div><div><span>Low stock alerts</span><b>{m.low_stock_count}</b></div></div></section>
      <aside className="card notifications"><CardHeader title="Notifications" link="Mark all read" />{notifications.slice(0,6).map(n=><div className="notification" key={n.id}><span>{n.kind==='warning'?'!':n.kind==='delivery'?'⌁':'▣'}</span><div><b>{n.title}</b><p>{n.message}</p><small>{formatDate(n.created_at)}</small></div></div>)}</aside>
    </div>
  </>
}

function Metric({icon,label,value,delta,warning}:{icon:string,label:string,value:any,delta:string,warning?:boolean}){return <div className="metric-card"><span className={warning?'warning':''}>{icon}</span><div><small>{label}</small><b>{value}</b><em>{delta}</em></div><i className="spark">⌁</i></div>}
function CardHeader({title,link,onClick}:{title:string,link?:string,onClick?:()=>void}){return <div className="card-header"><h3>{title}</h3>{link&&<button onClick={onClick}>{link} →</button>}</div>}

function Orders({user,branchId,toast}:{user:User,branchId?:number,toast:(x:string)=>void}){
  const [orders,setOrders]=useState<AnyRecord[]>([]);const [menu,setMenu]=useState<AnyRecord[]>([]);const [filter,setFilter]=useState('all');const [showCreate,setShowCreate]=useState(false)
  const load=useCallback(()=>api<AnyRecord[]>(`/api/orders${branchId?`?branch_id=${branchId}`:''}`).then(setOrders),[branchId])
  useEffect(()=>{load();api<AnyRecord[]>(`/api/menu${branchId?`?branch_id=${branchId}`:''}`).then(setMenu)},[load,branchId])
  const shown=filter==='all'?orders:orders.filter(o=>o.status===filter)
  async function transition(id:number,status:string){try{await api(`/api/orders/${id}/transition`,{method:'POST',body:JSON.stringify({status})});toast(`Order moved to ${status}`);load()}catch(e:any){toast(e.message)}}
  const next:Record<string,string>={pending:'accepted',accepted:'preparing',preparing:'ready',ready:'dispatched',dispatched:'delivered'}
  return <><PageTitle eyebrow="ORDER MANAGEMENT" title={user.role==='customer'?'My Orders':'Omnichannel order control'} subtitle="Accept, prepare, dispatch and track every order through a controlled state machine." action={user.role!=='customer'&&<button className="primary-btn small" onClick={()=>setShowCreate(true)}>+ Create order</button>} />
    <div className="filter-row">{['all','pending','accepted','preparing','ready','dispatched','delivered','cancelled'].map(s=><button className={filter===s?'active':''} onClick={()=>setFilter(s)} key={s}>{s}<b>{s==='all'?orders.length:orders.filter(o=>o.status===s).length}</b></button>)}</div>
    <div className="card table-card"><table><thead><tr><th>Order</th><th>Customer</th><th>Items</th><th>Channel</th><th>Amount</th><th>Promise</th><th>Status</th><th>Action</th></tr></thead><tbody>{shown.map(o=><tr key={o.id}><td><b>{o.order_number}</b><small>{formatDate(o.placed_at)}</small></td><td>{o.customer_name}<small>{o.customer_phone}</small></td><td>{o.items.map((x:any)=>`${x.quantity}× ${x.item_name}`).join(', ')}</td><td>{o.channel}</td><td><b>{formatMoney(o.total)}</b><small>{o.payment_method}</small></td><td>{o.promised_minutes} min</td><td><span className={statusClass(o.status)}>{o.status}</span></td><td>{next[o.status]&&user.role!=='customer'?<button className="table-action" onClick={()=>transition(o.id,next[o.status])}>Move to {next[o.status]}</button>:'—'}</td></tr>)}</tbody></table>{!shown.length&&<Empty text="No orders in this state" />}</div>
    {showCreate&&<OrderModal menu={menu} branchId={branchId||user.branch_id||1} close={()=>setShowCreate(false)} created={()=>{setShowCreate(false);toast('Order created');load()}} />}
  </>
}

function OrderModal({menu,branchId,close,created}:{menu:AnyRecord[],branchId:number,close:()=>void,created:()=>void}){
  const [name,setName]=useState('Walk-in Customer');const [phone,setPhone]=useState('+91 99999 00000');const [address,setAddress]=useState('Delivery address');const [selected,setSelected]=useState(menu[0]?.id)
  async function submit(e:FormEvent){e.preventDefault();const item=menu.find(x=>x.id===Number(selected));if(!item)return;await api('/api/orders',{method:'POST',body:JSON.stringify({branch_id:branchId,customer_name:name,customer_phone:phone,channel:'Direct',payment_status:'paid',payment_method:'UPI',delivery_address:address,delivery_fee:35,promised_minutes:35,items:[{menu_item_id:item.id,item_name:item.name,quantity:1,unit_price:item.price,station:item.station}]})});created()}
  return <div className="modal-backdrop"><form className="modal" onSubmit={submit}><div className="modal-head"><h2>Create new order</h2><button type="button" onClick={close}>×</button></div><label>Customer name<input value={name} onChange={e=>setName(e.target.value)} /></label><label>Phone<input value={phone} onChange={e=>setPhone(e.target.value)} /></label><label>Delivery address<textarea value={address} onChange={e=>setAddress(e.target.value)} /></label><label>Menu item<select value={selected} onChange={e=>setSelected(Number(e.target.value))}>{menu.map(x=><option value={x.id} key={x.id}>{x.name} — {formatMoney(x.price)}</option>)}</select></label><button className="primary-btn">Create & send to kitchen</button></form></div>
}

function KDS({toast}:{toast:(x:string)=>void}){
  const [data,setData]=useState<AnyRecord>({orders:[],stations:{}});const load=()=>api<AnyRecord>('/api/kds').then(setData)
  useEffect(()=>{load()},[])
  async function move(o:any){const next:any={accepted:'preparing',preparing:'ready'};if(!next[o.status])return;await api(`/api/orders/${o.id}/transition`,{method:'POST',body:JSON.stringify({status:next[o.status]})});toast(`${o.order_number} is ${next[o.status]}`);load()}
  return <><PageTitle eyebrow="KITCHEN DISPLAY SYSTEM" title="Live production floor" subtitle="Station-aware preparation queue with ageing, urgency and one-tap production transitions." />
    <div className="kds-summary">{Object.entries(data.stations||{}).map(([station,items]:any)=><div key={station}><span>{station}</span><b>{items.length}</b><small>active items</small></div>)}</div>
    <div className="kds-board">{data.orders.map((o:any)=><article key={o.id} className={`kds-ticket priority-${Math.min(3,Math.floor((Date.now()-new Date(o.placed_at).getTime())/600000))}`}><header><div><b>{o.order_number}</b><span>{o.channel}</span></div><strong>{Math.round((Date.now()-new Date(o.placed_at).getTime())/60000)}m</strong></header><h3>{o.customer_name}</h3>{o.items.map((i:any)=><div className="kds-item" key={i.id}><b>{i.quantity}×</b><span>{i.item_name}<small>{i.station}{i.special_instructions?` • ${i.special_instructions}`:''}</small></span></div>)}<footer><span className={statusClass(o.status)}>{o.status}</span>{o.status!=='ready'&&<button onClick={()=>move(o)}>{o.status==='accepted'?'Start preparation':'Mark ready'} →</button>}</footer></article>)}</div>
  </>
}

function Deliveries({user,toast}:{user:User,toast:(x:string)=>void}){
  const [items,setItems]=useState<AnyRecord[]>([]);const [agents,setAgents]=useState<AnyRecord[]>([]);const load=()=>api<AnyRecord[]>('/api/deliveries').then(setItems)
  useEffect(()=>{load();api<AnyRecord[]>('/api/users').then(x=>setAgents(x.filter(u=>u.role==='delivery_agent'))).catch(()=>{})},[])
  async function assign(d:any){if(!agents[0])return toast('No delivery agent available');await api(`/api/deliveries/${d.id}/assign`,{method:'POST',body:JSON.stringify({agent_id:agents[0].id,eta_minutes:25})});toast('Delivery agent assigned');load()}
  async function update(d:any,status:string){await api(`/api/deliveries/${d.id}/status`,{method:'POST',body:JSON.stringify({status})});toast(`Delivery marked ${status}`);load()}
  return <><PageTitle eyebrow="LAST-MILE OPERATIONS" title="Delivery command center" subtitle="Assign riders, manage pickups, monitor ETAs and close proof-of-delivery workflows." />
    <div className="delivery-overview"><div className="card big-map"><div className="map-grid">{items.slice(0,5).map((d,i)=><span style={{left:`${15+i*16}%`,top:`${25+(i%3)*20}%`}} key={d.id}>{i+1}</span>)}</div></div><div className="card dispatch-stats"><h3>Fleet snapshot</h3><div><b>{items.filter(x=>x.status==='out_for_delivery').length}</b><span>Out for delivery</span></div><div><b>{items.filter(x=>x.status==='unassigned').length}</b><span>Awaiting assignment</span></div><div><b>93%</b><span>On-time performance</span></div></div></div>
    <div className="card table-card"><table><thead><tr><th>Delivery</th><th>Order</th><th>Customer</th><th>Address</th><th>Agent</th><th>ETA</th><th>Status</th><th>Control</th></tr></thead><tbody>{items.map(d=><tr key={d.id}><td><b>DLV-{String(d.id).padStart(4,'0')}</b></td><td>{d.order_number}</td><td>{d.customer_name}</td><td>{d.delivery_address}</td><td>{d.agent_name||'Unassigned'}</td><td>{d.eta_minutes} min</td><td><span className={statusClass(d.status)}>{d.status}</span></td><td>{d.status==='unassigned'&&user.role!=='delivery_agent'?<button className="table-action" onClick={()=>assign(d)}>Assign rider</button>:d.status==='assigned'?<button className="table-action" onClick={()=>update(d,'picked_up')}>Picked up</button>:['picked_up','out_for_delivery'].includes(d.status)?<button className="table-action" onClick={()=>update(d,d.status==='picked_up'?'out_for_delivery':'delivered')}>{d.status==='picked_up'?'Start delivery':'Complete'}</button>:'—'}</td></tr>)}</tbody></table>{!items.length&&<Empty text="No active deliveries" />}</div>
  </>
}

function Inventory({branchId,toast}:{branchId?:number,toast:(x:string)=>void}){
  const [items,setItems]=useState<AnyRecord[]>([]);const load=useCallback(()=>api<AnyRecord[]>(`/api/inventory${branchId?`?branch_id=${branchId}`:''}`).then(setItems),[branchId]);useEffect(()=>{load()},[load])
  async function adjust(item:any,change:number){const reason=change>0?'Goods received':'Kitchen consumption';await api(`/api/inventory/${item.id}/adjust`,{method:'POST',body:JSON.stringify({change,reason})});toast(`${item.name} stock adjusted`);load()}
  const value=items.reduce((s,i)=>s+i.quantity*i.cost_per_unit,0)
  return <><PageTitle eyebrow="INVENTORY INTELLIGENCE" title="Ingredient and stock control" subtitle="Maintain live stock, expiry awareness, reorder thresholds and auditable adjustments." />
    <div className="metric-grid four"><Metric icon="◇" label="Stock value" value={formatMoney(value)} delta={`${items.length} managed SKUs`} /><Metric icon="!" label="Low stock" value={items.filter(x=>x.status==='low').length} delta="Requires procurement" warning /><Metric icon="◷" label="Expiring soon" value="7" delta="Within next 7 days" warning /><Metric icon="✓" label="Healthy items" value={items.filter(x=>x.status==='healthy').length} delta="Above reorder point" /></div>
    <div className="inventory-grid">{items.map(i=><article className="inventory-card" key={i.id}><header><div><span className={`stock-indicator ${i.status}`}></span><h3>{i.name}</h3><small>{i.sku}</small></div><span className={statusClass(i.status)}>{i.status}</span></header><div className="stock-number"><b>{i.quantity}</b><span>{i.unit}</span></div><progress value={Math.min(100,(i.quantity/Math.max(1,i.reorder_level*2))*100)} max="100"/><div className="inventory-meta"><span>Reorder at <b>{i.reorder_level} {i.unit}</b></span><span>Unit cost <b>{formatMoney(i.cost_per_unit)}</b></span><span>Supplier <b>{i.supplier_name||'—'}</b></span><span>Expiry <b>{i.expiry_date||'N/A'}</b></span></div><footer><button onClick={()=>adjust(i,-1)}>− Consume</button><button className="primary" onClick={()=>adjust(i,5)}>+ Receive</button></footer></article>)}</div>
  </>
}

function Menu({branchId,toast}:{branchId?:number,toast:(x:string)=>void}){
 const [items,setItems]=useState<AnyRecord[]>([]);const load=useCallback(()=>api<AnyRecord[]>(`/api/menu${branchId?`?branch_id=${branchId}`:''}`).then(setItems),[branchId]);useEffect(()=>{load()},[load]);async function toggle(i:any){await api(`/api/menu/${i.id}`,{method:'PATCH',body:JSON.stringify({is_available:!i.is_available})});toast(`${i.name} ${i.is_available?'paused':'activated'}`);load()}
 return <><PageTitle eyebrow="MENU & BRAND CATALOG" title="Menu engineering" subtitle="Control availability, stations, pricing and preparation SLAs for every kitchen brand." /><div className="menu-grid">{items.map(i=><article className="menu-card" key={i.id}><div className="food-image" style={{backgroundImage:`linear-gradient(180deg,transparent,rgba(15,13,39,.75)),url(${i.image_url})`}}><span>{i.category}</span><b>{i.name}</b></div><div className="menu-info"><div><b>{formatMoney(i.price)}</b><span className={statusClass(i.is_available?'available':'paused')}>{i.is_available?'available':'paused'}</span></div><p><span>Station</span><b>{i.station}</b></p><p><span>Preparation SLA</span><b>{i.preparation_minutes} minutes</b></p><button onClick={()=>toggle(i)}>{i.is_available?'Pause item':'Activate item'}</button></div></article>)}</div></>
}

function Procurement({branchId,toast}:{branchId?:number,toast:(x:string)=>void}){
 const [suppliers,setSuppliers]=useState<AnyRecord[]>([]);const [pos,setPos]=useState<AnyRecord[]>([]);const load=()=>{api<AnyRecord[]>('/api/suppliers').then(setSuppliers);api<AnyRecord[]>('/api/purchase-orders').then(setPos)};useEffect(()=>{load()},[])
 async function create(){if(!suppliers[0])return;await api('/api/purchase-orders',{method:'POST',body:JSON.stringify({supplier_id:suppliers[0].id,branch_id:branchId||1,amount:12500,expected_date:new Date(Date.now()+3*86400000).toISOString().slice(0,10),notes:'Automated replenishment request'})});toast('Purchase order created');load()}
 return <><PageTitle eyebrow="SUPPLY CHAIN" title="Procurement and suppliers" subtitle="Replenish ingredients through approved vendors with traceable purchase-order workflows." action={<button onClick={create} className="primary-btn small">+ Create purchase order</button>} /><div className="supplier-grid">{suppliers.map(s=><article className="card supplier" key={s.id}><span className="supplier-logo">{s.name[0]}</span><div><h3>{s.name}</h3><p>{s.contact_person}</p><small>{s.email} • {s.phone}</small></div><b>★ {s.rating}</b></article>)}</div><div className="card table-card"><CardHeader title="Purchase orders" /><table><thead><tr><th>PO number</th><th>Supplier</th><th>Branch</th><th>Expected</th><th>Amount</th><th>Status</th></tr></thead><tbody>{pos.map(p=><tr key={p.id}><td><b>{p.po_number}</b></td><td>{p.supplier_name}</td><td>{p.branch_name}</td><td>{p.expected_date}</td><td><b>{formatMoney(p.amount)}</b></td><td><span className={statusClass(p.status)}>{p.status}</span></td></tr>)}</tbody></table>{!pos.length&&<Empty text="No purchase orders yet" />}</div></>
}

function Analytics({branchId}:{branchId?:number}){
 const [r,setR]=useState<AnyRecord|null>(null);useEffect(()=>{api<AnyRecord>(`/api/reports/overview${branchId?`?branch_id=${branchId}`:''}`).then(setR)},[branchId]);if(!r)return <div className="loading">Loading financial intelligence...</div>
 const max=Math.max(...r.daily.map((x:any)=>x.revenue),1)
 return <><PageTitle eyebrow="FINANCIAL INTELLIGENCE" title="Revenue and performance analytics" subtitle="Understand channel mix, order economics, net revenue and seven-day operating trends." action={<button className="outline-btn">Download statement</button>} /><div className="metric-grid four"><Metric icon="₹" label="Gross revenue" value={formatMoney(r.gross_revenue)} delta="All completed orders"/><Metric icon="↗" label="Net revenue" value={formatMoney(r.net_revenue)} delta="After refunds"/><Metric icon="◉" label="Average order value" value={formatMoney(r.average_order_value)} delta="Across all channels"/><Metric icon="↩" label="Refunds" value={formatMoney(r.refunds)} delta="Cancelled orders" warning/></div><div className="analytics-grid"><section className="card span-2"><CardHeader title="Seven-day revenue trend"/><div className="revenue-chart">{r.daily.map((x:any)=><div key={x.date}><i style={{height:`${Math.max(15,x.revenue/max*220)}px`}}><b>{formatMoney(x.revenue)}</b></i><span>{new Date(x.date).toLocaleDateString('en-IN',{weekday:'short'})}</span></div>)}</div></section><section className="card"><CardHeader title="Channel mix"/><div className="channel-list">{Object.entries(r.channel_mix).map(([k,v]:any)=><div key={k}><span>{k}</span><progress value={v} max={Math.max(...Object.values(r.channel_mix) as number[])} /><b>{v}</b></div>)}</div></section><section className="card"><CardHeader title="Economics summary"/><div className="economics"><p><span>Gross sales</span><b>{formatMoney(r.gross_revenue)}</b></p><p><span>Delivery revenue</span><b>{formatMoney(r.delivery_revenue)}</b></p><p><span>Refund exposure</span><b>{formatMoney(r.refunds)}</b></p><p className="total"><span>Net recognized</span><b>{formatMoney(r.net_revenue)}</b></p></div></section></div></>
}

function Branches({toast}:{toast:(x:string)=>void}){const [items,setItems]=useState<AnyRecord[]>([]);const load=()=>api<AnyRecord[]>('/api/branches').then(setItems);useEffect(()=>{load()},[]);async function create(){await api('/api/branches',{method:'POST',body:JSON.stringify({name:`New Kitchen ${items.length+1}`,city:'Mumbai',address:'Central Business District',phone:'+91 90000 00000',capacity_per_hour:120})});toast('New branch created');load()}return <><PageTitle eyebrow="MULTI-KITCHEN NETWORK" title="Branch operations" subtitle="Govern kitchen capacity, service status and geographic expansion from a central workspace." action={<button className="primary-btn small" onClick={create}>+ Add branch</button>}/><div className="branch-grid">{items.map((b,i)=><article className="branch-card card" key={b.id}><header><span>Kitchen {String(i+1).padStart(2,'0')}</span><span className={statusClass(b.status)}>{b.status}</span></header><div className="branch-visual"><b>{b.city}</b></div><h2>{b.name}</h2><p>{b.address}</p><div className="branch-info"><span>Capacity<b>{b.capacity_per_hour}/hr</b></span><span>Phone<b>{b.phone}</b></span><span>Rating<b>4.{7-i%3}</b></span></div><button>Open branch dashboard →</button></article>)}</div></>}

function Customers(){const [items,setItems]=useState<AnyRecord[]>([]);useEffect(()=>{api<AnyRecord[]>('/api/customers').then(setItems)},[]);return <><PageTitle eyebrow="CUSTOMER 360" title="Customer intelligence" subtitle="Review order frequency, lifetime value and recent activity for service and retention workflows."/><div className="card table-card"><table><thead><tr><th>Customer</th><th>Phone</th><th>Total orders</th><th>Lifetime value</th><th>Last order</th><th>Segment</th></tr></thead><tbody>{items.map((c,i)=><tr key={c.phone}><td><div className="customer-cell"><span>{c.name[0]}</span><b>{c.name}</b></div></td><td>{c.phone}</td><td>{c.orders}</td><td><b>{formatMoney(c.spent)}</b></td><td>{formatDate(c.last_order)}</td><td><span className={statusClass(i<2?'vip':'active')}>{i<2?'VIP':'Active'}</span></td></tr>)}</tbody></table></div></>}

function Team({user,toast}:{user:User,toast:(x:string)=>void}){const [items,setItems]=useState<AnyRecord[]>([]);const load=()=>api<AnyRecord[]>('/api/users').then(setItems);useEffect(()=>{load()},[]);async function create(){await api('/api/users',{method:'POST',body:JSON.stringify({full_name:`New Operator ${items.length+1}`,email:`operator${Date.now()}@kitchenops.io`,password:'Kitchen123!',role:'chef',branch_id:user.branch_id||1})});toast('New operator account created');load()}return <><PageTitle eyebrow="IDENTITY & ACCESS" title="Users and actor roles" subtitle="Manage operational identities with branch scope, actor-specific permissions and auditability." action={['super_admin','kitchen_admin'].includes(user.role)&&<button onClick={create} className="primary-btn small">+ Add operator</button>}/><div className="team-grid">{items.map(x=><article className="team-card card" key={x.id}><div className="avatar large">{x.full_name.split(' ').map((v:string)=>v[0]).slice(0,2).join('')}</div><h3>{x.full_name}</h3><p>{roleNames[x.role]||x.role}</p><small>{x.email}</small><div><span className={statusClass(x.is_active?'active':'inactive')}>{x.is_active?'active':'inactive'}</span><b>{x.branch_name||'Global access'}</b></div></article>)}</div></>}

function Audit(){const [logs,setLogs]=useState<AnyRecord[]>([]);useEffect(()=>{api<AnyRecord[]>('/api/audit-logs').then(setLogs)},[]);return <><PageTitle eyebrow="GOVERNANCE & SECURITY" title="Immutable activity trail" subtitle="Inspect sensitive actions across orders, inventory, users, branches, delivery and procurement."/><div className="security-banner"><div><b>RBAC enforcement active</b><span>JWT access • PBKDF2 password hashing • Branch scoping • Action logging</span></div><strong>SECURE</strong></div><div className="card table-card"><table><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Identifier</th><th>Details</th></tr></thead><tbody>{logs.map(l=><tr key={l.id}><td>{formatDate(l.created_at)}</td><td><b>{l.actor}</b></td><td><span className={statusClass(l.action)}>{l.action}</span></td><td>{l.entity_type}</td><td>{l.entity_id}</td><td>{l.details||'—'}</td></tr>)}</tbody></table>{!logs.length&&<Empty text="No audited changes yet"/>}</div></>}

export default App
