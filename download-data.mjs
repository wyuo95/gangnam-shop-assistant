// Download the unchanged official monthly files from ONE dataset, OA-12914.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
const pageUrl='https://data.seoul.go.kr/dataList/OA-12914/F/1/datasetView.do';
const page=await fetch(pageUrl,{signal:AbortSignal.timeout(30000)}).then(r=>{if(!r.ok)throw Error(r.status);return r.text()});
const infSeq=page.match(/<form name="frmFile"[\s\S]*?<\/form>/)?.[0].match(/name="infSeq" value="(\d+)"/)?.[1];
if(!infSeq)throw Error('Missing official file form sequence');
const matches=[...page.matchAll(/title="(CARD_SUBWAY_MONTH_2026\d{2}\.csv)" onclick="javascript:downloadFile\('(\d+)'\)/g)];
if(!matches.length)throw Error('No 2026 files found on official page');
const rawDir=path.join(root,'data','raw');await fs.mkdir(rawDir,{recursive:true});
const records=[];
// Small batches avoid placing unnecessary load on the public data server.
for(let i=0;i<matches.length;i+=3){
  const results=await Promise.all(matches.slice(i,i+3).map(async m=>{
    const destination=path.join(rawDir,m[1]);
    try{await fs.access(destination);return {file:m[1],sequence:m[2],status:'already present'};}catch{}
    const r=await fetch('https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false',{
      method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
      body:new URLSearchParams({infId:'OA-12914',seqNo:'',seq:m[2],infSeq}),signal:AbortSignal.timeout(45000)});
    if(!r.ok)throw Error(`Download ${m[1]}: ${r.status}`);
    const buffer=Buffer.from(await r.arrayBuffer());
    if(buffer.length<10000)throw Error('Unexpectedly small source file');
    await fs.writeFile(destination,buffer,{flag:'wx'});
    return {file:m[1],sequence:m[2],bytes:buffer.length,status:'downloaded'};
  }));records.push(...results);console.log(JSON.stringify(results));
}
await fs.writeFile(path.join(rawDir,'download_manifest.json'),JSON.stringify({source:pageUrl,checked_at:new Date().toISOString(),files:records},null,2));
