const LG={};
const BASE=document.body.dataset.base||"";const LOGO_SRC=l=>l.indexOf("/")>=0?BASE+l.replace(/^\//,""):BASE+"assets/logos/"+l+".webp";
const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)];
const yr=$("#yr");if(yr)yr.textContent=new Date().getFullYear();
const rm=matchMedia("(prefers-reduced-motion:reduce)").matches;
if($("#orb")){
/* tool config: visible=false keeps candidate tools hidden until confirmed */
const TOOLS=(window.AKE&&window.AKE.tools)||[];
const LN=(window.AKE&&window.AKE.layers)||[""],RAD=[0,19,33,46],DUR=[0,60,80,110];
const ob=$("#orb");ob.insertAdjacentHTML("beforeend",[1,2,3].map(k=>{const L=TOOLS.filter(t=>t.l==k&&t.v);return`<div class="ring r${k}" data-l="${k}" style="--rad:${RAD[k]};--d:${DUR[k]}s;${k==2?"--rd:reverse;--ri:normal":""}">${L.map((t,i)=>`<button class="nd" type="button" data-n="${t.n}" aria-label="${t.n}" style="--a:${Math.round(i*360/L.length+k*28)}deg"><span class="in"><span class="bx">${t.logo?`<img src="${LOGO_SRC(t.logo)}" alt="${t.n} logo" width="44" height="44" decoding="async">`:`<span class="fb">${t.n}</span>`}</span></span></button>`).join("")}</div>`}).join(""));
const nds=$$(".nd"),tipEl=$("#tip");let cur=-1,hov=0;
const sh=b=>{const t=TOOLS.find(x=>x.n==b.dataset.n);nds.forEach(x=>x.classList.toggle("on",x==b));cur=nds.indexOf(b);tipEl.innerHTML=`<small>${LN[t.l]}</small><b>${t.n}</b><p>${t.d} ${t.u}</p>`};
nds.forEach(b=>{b.onmouseenter=b.onfocus=b.onclick=()=>{hov=1;sh(b)}});ob.onmouseleave=()=>{hov=0};
const hl=k=>{ob.dataset.hl=k||""};$$("#leg button").forEach(b=>{b.onmouseenter=b.onfocus=()=>hl(b.dataset.l);b.onmouseleave=b.onblur=()=>hl("");b.onclick=()=>{const f=nds.find(x=>x.closest(".ring").dataset.l==b.dataset.l);f&&sh(f)}});
if(!matchMedia("(prefers-reduced-motion:reduce)").matches){setInterval(()=>{if(hov||document.hidden)return;sh(nds[(cur+1)%nds.length])},3200)}
}
const vs=$$("video"),live=()=>vs.find(v=>v.dataset.s);
const stop=v=>{v.muted=true;delete v.dataset.s;const f=v.parentElement;f.classList.remove("live","pz");f.querySelector("button").textContent="\u{1F50A}"};
const vo=new IntersectionObserver(e=>e.forEach(x=>{const v=x.target;if(!v.src&&v.dataset.src)v.src=v.dataset.src;if(v.dataset.s){if(!x.isIntersecting){v.pause();stop(v)}return}x.isIntersecting&&!rm?v.play().catch(()=>{}):v.pause()}),{threshold:.35});
vs.forEach(v=>{vo.observe(v);const f=v.parentElement,b=f.querySelector("button"),h=document.createElement("span");h.className="hint";h.textContent="Tap to play with sound";f.appendChild(h);b.textContent="\u{1F50A}";
f.onclick=()=>{if(v.dataset.s){if(v.paused){v.play();f.classList.remove("pz")}else{v.pause();h.textContent="Paused. Tap to resume";f.classList.add("pz")}return}
vs.forEach(o=>{if(o!==v&&o.dataset.s)stop(o)});v.muted=false;v.currentTime=0;v.dataset.s=1;f.classList.add("live");f.classList.remove("pz");h.textContent="Paused. Tap to resume";b.textContent="\u{1F50A}";v.play().catch(()=>{v.muted=true;v.play()})};
b.onclick=e=>{e.stopPropagation();v.muted=!v.muted;b.textContent=v.muted?"\u{1F507}":"\u{1F50A}"}});
$$("#fl button").forEach(b=>b.onclick=()=>{$$("#fl button").forEach(c=>c.setAttribute("aria-pressed",c==b));$$("#wk article").forEach(a=>a.classList.toggle("h",b.dataset.f!="all"&&a.dataset.c!=b.dataset.f))});
const io=new IntersectionObserver(e=>e.forEach(x=>{if(x.isIntersecting){x.target.classList.add("in");io.unobserve(x.target)}}),{threshold:.12});$$(".rv").forEach(r=>io.observe(r));
const nl=$("#nl"),mb=$("#mb");mb.onclick=()=>{const o=nl.classList.toggle("open");mb.setAttribute("aria-expanded",o);mb.textContent=o?"✕":"☰"};$$("#nl a").forEach(a=>a.addEventListener("click",()=>{nl.classList.remove("open");mb.setAttribute("aria-expanded",false);mb.textContent="☰"}));
const ph=$$("#ph>div");let pi=0;const cy=()=>{ph.forEach((p,i)=>p.classList.toggle("on",i<=pi));pi=(pi+1)%3};ph.forEach((p,i)=>p.onmouseenter=()=>{pi=i;ph.forEach((q,j)=>q.classList.toggle("on",j<=i))});if(!rm)setInterval(cy,2600);
/* form: validates, then opens WhatsApp with the message (no backend needed) */
const f=$("#f");if(f)f.onsubmit=ev=>{ev.preventDefault();const d=new FormData(f);if(d.get("website"))return;let bad=0;
[["n","Please enter your name."],["e","Please enter a valid email."],["s","Please add a subject."],["m","Please write a message."]].forEach(([k,m])=>{const i=f.elements[k],ok=i.value.trim()&&(k!="e"||/^\S+@\S+\.\S+$/.test(i.value));i.setAttribute("aria-invalid",!ok);i.parentElement.querySelector(".er").textContent=ok?"":m;if(!ok)bad=1});
const s=$("#fs");s.className="";if(bad){s.textContent="Please fix the highlighted fields.";return}
const b=$("#sb");b.disabled=true;b.textContent="Opening WhatsApp…";s.textContent="";
setTimeout(()=>{try{const t=`Hi Enoch, I’m ${d.get("n")} (${d.get("e")}).\nSubject: ${d.get("s")}\n\n${d.get("m")}`;const w=open("https://wa.me/233552195010?text="+encodeURIComponent(t),"_blank","noopener");if(!w)throw 0;s.className="ok";s.textContent="Thank you. Your message is ready in WhatsApp. Just press send.";f.reset()}catch(x){s.textContent="Couldn’t open WhatsApp. Please message 055 219 5010 directly."}b.disabled=false;b.textContent="Start a conversation"},500)};

const tg=$("#tg"),rt=document.documentElement;const sync=()=>{const l=rt.dataset.theme=="light";tg.textContent=l?"☾":"☀";tg.setAttribute("aria-label",l?"Switch to dark theme":"Switch to bright theme");tg.setAttribute("aria-pressed",l)};sync();tg.onclick=()=>{const n=rt.dataset.theme=="light"?"dark":"light";rt.dataset.theme=n;try{localStorage.setItem("ake-theme2",n)}catch(e){}sync()};
/* polish */
(()=>{const rm=matchMedia("(prefers-reduced-motion:reduce)").matches,pg=document.getElementById("pg"),tp=document.getElementById("top");let t=0;
const up=()=>{t=0;const h=document.documentElement.scrollHeight-innerHeight,y=scrollY;pg.style.transform="scaleX("+(h>0?Math.min(1,y/h):0)+")";tp.classList.toggle("show",y>900)};
addEventListener("scroll",()=>{t||(t=requestAnimationFrame(up))},{passive:true});up();
const clk=()=>{let x="GMT";try{x=new Date().toLocaleTimeString("en-GB",{timeZone:"Africa/Accra",hour:"2-digit",minute:"2-digit"})+" GMT"}catch(e){}document.querySelectorAll(".clk").forEach(c=>c.textContent=x)};clk();setInterval(clk,30000);
const st=document.querySelector(".stt");if(st&&!rm){const bs=[...st.querySelectorAll("b")].map(b=>({b,n:parseInt(b.textContent,10)}));bs.forEach(o=>o.b.textContent="0");
const io=new IntersectionObserver(e=>{if(!(e[0].isIntersecting||e[0].boundingClientRect.bottom<0))return;io.disconnect();const s0=performance.now();const step=n=>{const k=Math.min(1,(n-s0)/1200),v=1-Math.pow(1-k,3);bs.forEach(o=>o.b.textContent=Math.round(o.n*v));k<1&&requestAnimationFrame(step)};requestAnimationFrame(step)},{threshold:[0,.6]});io.observe(st)}
new MutationObserver(()=>document.querySelectorAll("#nl a").forEach(a=>a.classList.contains("on")?a.setAttribute("aria-current","true"):a.removeAttribute("aria-current"))).observe(document.getElementById("nl"),{subtree:true,attributes:true,attributeFilter:["class"]});
const tc=document.querySelector('meta[name="theme-color"]'),sync=()=>tc&&tc.setAttribute("content",document.documentElement.dataset.theme=="dark"?"#121212":"#ffffff");sync();new MutationObserver(sync).observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
})();
document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest(".enq");if(a){try{sessionStorage.setItem("ake-subj","Enquiry: "+a.dataset.s)}catch(x){}const sj=document.querySelector("#f [name=s]");if(sj)sj.value="Enquiry: "+a.dataset.s}const t=e.target.closest&&e.target.closest(".totop");if(t){e.preventDefault();scrollTo({top:0,behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})}});
(()=>{const sj=document.querySelector("#f [name=s]");if(!sj)return;let v="";try{v=new URLSearchParams(location.search).get("s")||sessionStorage.getItem("ake-subj")||"";sessionStorage.removeItem("ake-subj")}catch(x){}if(v){sj.value=v.startsWith("Enquiry")?v:"Enquiry: "+v;const n=document.querySelector("#f [name=n]");setTimeout(()=>n&&n.focus({preventScroll:true}),700)}})();
