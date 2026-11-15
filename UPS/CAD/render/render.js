// usage: node render.js <dir-with-scene.json-and-stls> <out.png>
const http=require('http'),fs=require('fs'),path=require('path');
const {chromium}=require('playwright');
const root=path.resolve(process.argv[2]),out=process.argv[3],here=__dirname;
const srv=http.createServer((q,res)=>{let u=decodeURIComponent(q.url.split('?')[0]);
  let f=u==='/'?path.join(here,'index.html'):u.startsWith('/node_modules/')?path.join(here,u):path.join(root,u);
  if(!fs.existsSync(f)){res.writeHead(404);return res.end();}
  res.writeHead(200,{'Content-Type':f.endsWith('.js')?'text/javascript':f.endsWith('.html')?'text/html':'application/octet-stream'});fs.createReadStream(f).pipe(res);}).listen(0,async()=>{
  const sc=JSON.parse(fs.readFileSync(path.join(root,'scene.json')));
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage({viewport:{width:sc.width||1600,height:sc.height||1000},deviceScaleFactor:Number(process.env.DSF||1)});
  p.on('console',m=>console.log('page:',m.text()));p.on('pageerror',e=>console.log('err:',e.message));
  await p.goto(`http://localhost:${srv.address().port}/`);await p.waitForFunction('window.DONE===true',null,{timeout:180000});
  await p.screenshot({path:out});await b.close();srv.close();console.log('wrote',out);});
