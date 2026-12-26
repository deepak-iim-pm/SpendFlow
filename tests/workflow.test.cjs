/* Optional development verification: Node 18+ and Python 3.10+.
   Runs real SQLite HTTP API and the browser UI logic against a small DOM stub.
   Does not replace a visual browser acceptance test. */
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const ROOT = path.resolve(__dirname, "..");

async function main() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "spendflow-test-"));
  const python = process.env.PYTHON || "python";
  const processServer = spawn(python, ["-c",
    "from pathlib import Path; import sys; from spendflow.server import create_server; s=create_server(Path('dist'),Path(sys.argv[1]),port=0); print(s.server_port,flush=True); s.serve_forever()",
    path.join(tmp, "test.db")], {cwd:ROOT, stdio:["ignore","pipe","pipe"]});
  let result;
  try {
    const port = await new Promise((resolve,reject) => {
      let buffer = "";
      const timer = setTimeout(() => reject(new Error("Python server did not start.")), 10000);
      processServer.stdout.on("data", data => {
        buffer += data;
        if (/^\d+\r?\n/.test(buffer)) {clearTimeout(timer);resolve(Number(buffer.trim().split(/\s+/)[0]));}
      });
      processServer.on("error", error => {clearTimeout(timer);reject(error)});
      processServer.on("exit", code => {clearTimeout(timer);reject(new Error("Python server stopped: "+code))});
    });
    const base = "http://127.0.0.1:" + port;
    const fields = {}, handlers = {}, preferences = new Map();
    const el = id => fields[id] ??= {innerHTML:"",textContent:"",value:"",style:{},dataset:{},
      classList:{remove(){},toggle(){}},addEventListener(){},querySelector(){return null}};
    const context = {
      console, Intl, Date, location:{hash:"#/workspace/overview",reload(){}},
      document:{getElementById:el,documentElement:{dataset:{}},addEventListener:(n,f)=>handlers[n]=f,
        querySelectorAll:()=>[],createElement:()=>({}),
        body:{appendChild:script=>{
          vm.runInContext(fs.readFileSync(path.join(ROOT,"dist",script.src),"utf8"),context,{filename:script.src});
          script.onload();
        }}},
      localStorage:{getItem:k=>preferences.get(k),setItem:(k,v)=>preferences.set(k,v)},
      fetch:(url,init)=>fetch(base+url,init),
      addEventListener(){},scrollTo(){},confirm:()=>true,
      FormData:class{constructor(obj){this.data=obj}get(k){return this.data[k]}[Symbol.iterator](){return Object.entries(this.data)[Symbol.iterator]()}}
    };
    context.window = context;
    vm.createContext(context);
    vm.runInContext(fs.readFileSync(path.join(ROOT,"dist","local.js"),"utf8"),context,{filename:"local.js"});
    async function until(predicate) {
      const end = Date.now()+6000;
      while (!predicate()) {
        if (Date.now()>end) throw Error("Timed out. Status: "+el("storage-status").textContent);
        await new Promise(r=>setTimeout(r,20));
      }
    }
    await until(()=>context.workspaceRoute && el("storage-status").textContent==="Saved locally");
    const state = async()=> (await (await fetch(base+"/api/workspace")).json()).workspace;
    const route = k => {context.location.hash="#/workspace/"+k;vm.runInContext("router()",context);};
    const act = async a => {
      handlers.click({target:{closest:()=>({dataset:{act:a}})},preventDefault(){}});
      vm.runInContext("router()",context); await until(()=>el("storage-status").textContent==="Saved locally");
    };
    const submit = async(id,data) => {
      el(id).onsubmit({target:data,preventDefault(){}});vm.runInContext("router()",context);
      await until(()=>el("storage-status").textContent==="Saved locally");
    };
    const role = r => {el("workspace-role").onchange({target:{value:r}});vm.runInContext("router()",context);};
    for (const k of ["overview","requirements","marketplace","quotes","approvals","approval-invoices",
      "orders","receipts","invoices","payments","suppliers","reports","audit","settings","help"]) {
      route(k);assert(el("app").innerHTML.length>100,k);
    }
    route("new");
    const deadline = new Date(Date.now()+86400000*14).toISOString().slice(0,10);
    await submit("new-form",{title:"Test laptop supply",department:"IT & Engineering",qty:"2",budget:"200000",
      deadline,spec:"Demo laptops",audience:"All qualified vendors"});
    const req = (await state()).requirements.find(x=>x.title==="Test laptop supply");
    assert(req,"Published requirement");
    role("Vendor");route("quote-"+req.id);
    await submit("quote-form",{price:"75000",days:"5",note:"Demo quotation"});
    const bid=(await state()).bids.find(x=>x.req===req.id);
    assert(bid);
    role("Buyer");route("req-"+req.id);await act("select-bid:"+bid.id);
    assert.equal((await state()).requirements.find(x=>x.id===req.id).status,"Awaiting approval");
    role("Administrator");route("req-"+req.id);await act("award-approve:"+req.id);
    const po=(await state()).orders.find(x=>x.req===req.id);
    assert(po);assert.equal(po.amount,150000);
    await act("receive:"+po.id);
    assert.equal((await state()).orders.find(x=>x.id===po.id).status,"Received");
    role("Vendor");route("newinvoice-"+po.id);
    await submit("invoice-form",{reference:"TEST-INVOICE",amount:"150000"});
    const invoice=(await state()).invoices.find(x=>x.order===po.id);
    assert.equal(invoice.status,"Pending approval");
    role("Finance");route("invoice-"+invoice.id);await act("invoice-approve:"+invoice.id);
    assert.equal((await state()).invoices.find(x=>x.id===invoice.id).status,"Approved");
    route("pay-"+invoice.id);await submit("pay-form",{reference:"DEMO-PAYMENT"});
    const final=await state();
    assert.equal(final.invoices.find(x=>x.id===invoice.id).status,"Paid");
    assert(final.payments.find(x=>x.invoice===invoice.id));
    assert(final.audit.some(x=>x.title==="Payment reference recorded"));
    result = "PASS: 15 workspace routes; requirement → quotation → award → PO → delivery → invoice → payment; all saved to SQLite";
  } finally {
    processServer.kill();
    await new Promise(resolve=>{if(processServer.exitCode!==null||processServer.signalCode!==null)return resolve();processServer.once("exit",resolve)});
    fs.rmSync(tmp,{recursive:true,force:true});
  }
  console.log(result);
}
main().catch(error=>{console.error(error);process.exitCode=1});
