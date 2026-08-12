import { useState } from 'react'
import FileUpload from '../components/FileUpload'
import DocumentInfo from '../components/DocumentInfo'
import SummaryCard from '../components/SummaryCard'
import QuestionInput from '../components/QuestionInput'
import AnswerCard from '../components/AnswerCard'
import { askQuestion, generateSummary, uploadDocument } from '../services/api'

export default function Workspace() {
  const [document, setDocument] = useState(null), [summary,setSummary]=useState(''), [answer,setAnswer]=useState(null), [loading,setLoading]=useState(''), [error,setError]=useState('')
  async function run(type, fn) { setError(''); setLoading(type); try { await fn() } catch (e) { setError(e.message) } finally { setLoading('') } }
  return <main className="mx-auto max-w-5xl px-6 py-10"><div className="mb-8"><h1 className="text-3xl font-bold tracking-tight">Your workspace</h1><p className="mt-2 text-slate-600">Upload one PDF, then explore it with summaries and cited answers.</p></div>{error && <div className="mb-6 rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}{!document ? <FileUpload loading={loading==='upload'} onUpload={file=>run('upload', async()=>{const result=await uploadDocument(file);setDocument(result);setSummary('');setAnswer(null)})}/> : <div className="space-y-6"><DocumentInfo document={document}/><SummaryCard summary={summary} loading={loading==='summary'} onGenerate={()=>run('summary',async()=>setSummary((await generateSummary(document.document_id)).summary))}/><QuestionInput loading={loading==='query'} onAsk={question=>run('query',async()=>setAnswer(await askQuestion(document.document_id,question)))}/><AnswerCard result={answer}/><button onClick={()=>setDocument(null)} className="text-sm font-medium text-indigo-700">Upload another document</button></div>}</main>
}
