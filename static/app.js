"use strict";
const $ = id => document.getElementById(id);
let sample = "short", file = null, manual = false, url = null;
const preview = $("photoPreview");
function setMode(nextSample, nextFile, nextManual) {
  if (url) URL.revokeObjectURL(url);
  sample = nextSample; file = nextFile; manual = nextManual;
  url = file ? URL.createObjectURL(file) : null;
  const next = url || (sample ? "/samples/" + sample + ".png" : "");
  preview.hidden = !next;
  if (next) preview.src = next;
  preview.alt = file ? "Uploaded delivery label" : "Fictional delivery label: " + sample;
  for (const b of document.querySelectorAll("[data-example]")) {
    const chosen = b.dataset.example === sample;
    b.classList.toggle("selected",chosen);
    b.setAttribute("aria-pressed",String(chosen));
  }
  $("status").textContent = manual ? "Manual transcription selected." : "";
}
document.querySelectorAll("[data-example]").forEach(b => b.addEventListener("click", () => {
  $("photo").value = "";
  setMode(b.dataset.example,null,false);
}));
$("photo").addEventListener("change",e => {if(e.target.files[0]) setMode(null,e.target.files[0],false);});
$("manual").addEventListener("click",() => setMode(null,null,true));
setMode("short",null,false);
function el(tag, text, cls) {const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;}
function base64(blob) {
  return new Promise((resolve,reject)=>{
    const r=new FileReader();
    r.onerror=()=>reject(new Error("Could not read the selected photo."));
    r.onload=()=>resolve(r.result.split(",",2)[1]);r.readAsDataURL(blob);
  });
}
function render(x) {
  const out=$("result");out.replaceChildren(
    el("p",x.decision,"decision "+x.decision),el("p",x.next_action,"action"),
    el("p",x.po_reference+" · "+x.engine+" · "+x.runtime_ms+" ms · $"+x.external_model_cost_usd.toFixed(2)+" external model cost","meta")
  );
  const checks=el("div","","checks");
  for(const c of x.checks){
    const v=el("article","","check");
    v.append(el("h3",c.field.toUpperCase()+" · "+c.status.toUpperCase()),
      el("p","Expected "+c.expected+" · Read "+(c.observed??"—")));
    for(const e of c.evidence) {
      const confidence=x.source==="photo OCR"?" ("+e.confidence+"/100 OCR confidence)":"";
      v.append(el("p","Label line "+e.line+": "+e.text+confidence));
    }
    if(!c.evidence.length) v.append(el("p","No labeled evidence was found."));
    checks.append(v);
  }
  const button=el("button","Download decision JSON","export");button.type="button";
  button.addEventListener("click",()=>{
    const a=document.createElement("a"); a.href=URL.createObjectURL(new Blob([JSON.stringify(x,null,2)],{type:"application/json"}));
    a.download="gatecheck-decision.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  });
  out.append(checks,button);
}
$("form").addEventListener("submit",async(e)=>{
  e.preventDefault();$("run").disabled=true;$("status").textContent="Checking the label…";
  $("result").replaceChildren(el("p","Waiting for the current check…","hint"));
  const order={};
  for(const name of ["po","item","location","line","quantity"]) order[name]=["line","quantity"].includes(name)?Number($(name).value):$(name).value;
  try{
    const body={order};
    if(manual) body.transcription=$("transcription").value;
    else{
      const blob=file||await fetch("/samples/"+sample+".png").then(r=>{if(!r.ok)throw Error("Sample not available.");return r.blob();});
      if(blob.size>5_000_000)throw Error("Choose a photo under 5 MB.");
      body.photo_base64=await base64(blob);
    }
    const response=await fetch("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const result=await response.json();if(!response.ok)throw Error(result.error);
    render(result);$("status").textContent="Check complete: "+result.decision+".";
  }catch(error){$("status").textContent=error.message;$("result").replaceChildren(el("p","No decision recorded.","hint"));}
  finally{$("run").disabled=false;}
});
