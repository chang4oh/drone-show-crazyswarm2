// Backend credentials are server-only. No flight-control endpoints are exposed.
export const allowed = new Map([['status','GET'],['join','POST'],['messages','POST'],['leave','POST']]);
export default async function handler(req,res){
  res.setHeader('Cache-Control','no-store');
  const path=req.query.path;
  if(!allowed.has(path)||allowed.get(path)!==req.method)return res.status(404).json({error:'Not found'});
  if(req.method==='POST'&&req.headers.origin){
    try{if(new URL(req.headers.origin).host!==req.headers.host)return res.status(403).json({error:'Cross-origin requests rejected'});}catch{return res.status(403).json({error:'Invalid origin'});}
  }
  let base;
  try{base=new URL(process.env.LAB_API_URL);if(base.protocol!=='https:'||base.username||base.password)throw Error();}
  catch{return res.status(503).json({error:'Ground computer connection has not been configured.'});}
  if(!process.env.LAB_API_TOKEN)return res.status(503).json({error:'Ground computer credentials are missing.'});
  const body=req.method==='POST'?JSON.stringify(req.body??{}):undefined;
  if(body&&Buffer.byteLength(body)>4096)return res.status(413).json({error:'Message too large'});
  try{
    const upstream=await fetch(new URL('/api/'+path,base),{method:req.method,redirect:'error',signal:AbortSignal.timeout(8000),headers:{'Content-Type':'application/json','Authorization':req.headers.authorization||'','X-Lab-Token':process.env.LAB_API_TOKEN},body});
    const data=await upstream.json();return res.status(upstream.status).json(data);
  }catch{return res.status(503).json({error:'Ground computer offline. Try again when the show is connected.'});}
}
