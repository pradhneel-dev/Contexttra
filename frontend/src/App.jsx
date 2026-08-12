import { useState } from 'react'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import Workspace from './pages/Workspace'
export default function App(){const [page,setPage]=useState('home'); return <><Navbar onHome={()=>setPage('home')}/>{page==='home'?<Home onStart={()=>setPage('workspace')}/>:<Workspace/>}</>}
