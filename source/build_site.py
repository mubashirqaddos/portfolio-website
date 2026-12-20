#!/usr/bin/env python3
"""Build the full multi-page portfolio site from the home page source.
Outputs deployable files under ./site/ mirroring the URL structure."""
import json, re, shutil
from pathlib import Path

BASE = Path(__file__).parent
SITE_URL = "https://mubashirqaddos.vercel.app"
OUT = BASE / "site"
HOME_SRC = BASE / "portfolio-website-redesign.html"

THEME_INIT = """<script>(function(){try{var t=localStorage.getItem('mq-theme');if(!t){t=window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}document.documentElement.setAttribute('data-theme',t);}catch(e){document.documentElement.setAttribute('data-theme','light');}})();</script>"""

TOGGLE_BTN = """<button class="theme-btn" id="themeBtn" type="button" aria-label="Switch to dark theme" title="Dark / light theme"><svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg><svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>"""

EXTRA_CSS = """
/* Theme toggle */
.theme-btn{margin-left:auto;min-width:44px;min-height:44px;border:1.5px solid var(--line);border-radius:11px;background:var(--card);color:var(--ink);cursor:pointer;display:inline-flex;align-items:center;justify-content:center;padding:0}
.theme-btn svg{width:20px;height:20px}
.theme-btn .icon-sun{display:none}
:root[data-theme="dark"] .theme-btn .icon-sun{display:block}
:root[data-theme="dark"] .theme-btn .icon-moon{display:none}
.nav .theme-btn{margin-left:auto}
.nav nav{margin-left:14px}
@media (max-width:860px){.nav nav{margin-left:0}}
body{transition:background .25s,color .25s}
/* Subpages */
.crumbs{font-size:.88rem;color:var(--muted);padding:26px 0 0}
.crumbs a{font-weight:700;text-decoration:none}
.crumbs a:hover{color:var(--ink)}
.page-hero{padding:34px 0 10px}
.page-hero h1{font-size:clamp(2rem,4.6vw,3.2rem);max-width:20ch}
.page-hero .lede{margin-top:18px;font-size:1.12rem;color:var(--muted);max-width:68ch}
.page-hero .lede strong{color:var(--ink)}
.article{padding:26px 0 70px;max-width:820px}
.article h2{font-size:1.55rem;margin:38px 0 12px}
.article h3{font-size:1.12rem;margin:24px 0 8px}
.article p{margin:0 0 14px;color:var(--muted)}
.article p strong,.article li strong{color:var(--ink)}
.article ul{margin:0 0 16px;padding-left:20px;color:var(--muted)}
.article li{margin-bottom:8px}
.article a{font-weight:700}
.factbox{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin:22px 0}
.factbox p{margin:0}
.related{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin:18px 0 8px}
.related a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;text-decoration:none}
.related a:hover{border-color:var(--accent)}
.related b{display:block;margin-bottom:4px}
.related span{color:var(--muted);font-size:.92rem;font-weight:400}
.svc .learn{display:inline-block;margin-top:14px;font-weight:800;color:var(--accent);text-decoration:none}
.svc .learn:hover{text-decoration:underline}
.project h3 a{text-decoration:none}
.project h3 a:hover{color:var(--accent)}
.project .case-link{display:inline-block;margin-top:12px;font-weight:800;color:var(--accent);text-decoration:none;font-size:.92rem}
.project .case-link:hover{text-decoration:underline}
"""

SITE_JS = """
(function(){
  // Theme toggle (initial theme is set in <head> to avoid a flash)
  var themeBtn=document.getElementById('themeBtn');
  function syncThemeBtn(){
    if(!themeBtn) return;
    var dark=document.documentElement.getAttribute('data-theme')==='dark';
    themeBtn.setAttribute('aria-label',dark?'Switch to light theme':'Switch to dark theme');
  }
  syncThemeBtn();
  if(themeBtn){
    themeBtn.addEventListener('click',function(){
      var next=document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark';
      document.documentElement.setAttribute('data-theme',next);
      try{localStorage.setItem('mq-theme',next);}catch(e){}
      syncThemeBtn();
    });
  }
  // Mobile menu
  var menuBtn=document.getElementById('menuBtn'),nav=document.getElementById('mainNav');
  if(menuBtn&&nav){
    menuBtn.addEventListener('click',function(){
      var open=nav.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded',open?'true':'false');
    });
    nav.querySelectorAll('a').forEach(function(a){a.addEventListener('click',function(){nav.classList.remove('open')})});
  }
  // Project filters (home)
  var grid=document.getElementById('workGrid');
  if(grid){
    document.querySelectorAll('[data-filter]').forEach(function(btn){
      btn.addEventListener('click',function(){
        document.querySelectorAll('[data-filter]').forEach(function(b){b.setAttribute('aria-pressed','false')});
        btn.setAttribute('aria-pressed','true');
        var f=btn.getAttribute('data-filter');
        grid.querySelectorAll('.project').forEach(function(card){
          card.hidden=!(f==='all'||card.getAttribute('data-cat')===f);
        });
      });
    });
  }
  // Copy email (home)
  var copyBtn=document.getElementById('copyBtn');
  if(copyBtn){
    copyBtn.addEventListener('click',function(){
      var email=document.getElementById('emailText').textContent.trim();
      var msg=document.getElementById('copyMsg');
      function done(){msg.textContent='Copied \\u2713';setTimeout(function(){msg.textContent=''},2500)}
      if(navigator.clipboard&&navigator.clipboard.writeText){
        navigator.clipboard.writeText(email).then(done,function(){msg.textContent=email});
      }else{
        var ta=document.createElement('textarea');ta.value=email;document.body.appendChild(ta);
        ta.select();try{document.execCommand('copy');done()}catch(e){msg.textContent=email}
        document.body.removeChild(ta);
      }
    });
  }
  // Inline Calendly calendar: load only when the booking card is near the viewport
  var calendlyEl=document.getElementById('calendlyInline');
  if(calendlyEl){
    var calendlyLoaded=false;
    function loadCalendly(){
      if(calendlyLoaded) return;
      calendlyLoaded=true;
      var script=document.createElement('script');
      script.src='https://assets.calendly.com/assets/external/widget.js';
      script.async=true;
      script.onload=function(){
        if(window.Calendly&&window.Calendly.initInlineWidget){
          calendlyEl.innerHTML='';
          window.Calendly.initInlineWidget({
            url:calendlyEl.getAttribute('data-calendly-url'),
            parentElement:calendlyEl
          });
        }
      };
      document.head.appendChild(script);
    }
    if('IntersectionObserver' in window){
      var calendlyObserver=new IntersectionObserver(function(entries){
        entries.forEach(function(entry){
          if(entry.isIntersecting){
            loadCalendly();
            calendlyObserver.disconnect();
          }
        });
      },{rootMargin:'700px 0px'});
      calendlyObserver.observe(calendlyEl);
    }else{
      loadCalendly();
    }
  }
  // Visit counter: once per browser session, live Vercel site only
  if(!/\\.vercel\\.app$/.test(location.hostname)) return;
  var NS='mqaddos-portfolio-x7k2p9',KEY='visits';
  var el=document.getElementById('visitCounter');
  var EYE='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
  function show(v){if(el&&typeof v==='number'){el.innerHTML=EYE+'<b>'+v.toLocaleString('en-US')+'</b> visits';el.hidden=false;}}
  var counted=false;
  try{counted=sessionStorage.getItem('mq_visit_counted')==='1';}catch(e){}
  fetch('https://abacus.jasoncameron.dev/'+(counted?'get':'hit')+'/'+NS+'/'+KEY,{cache:'no-store'})
    .then(function(r){return r.ok?r.json():null;})
    .then(function(d){if(d&&typeof d.value==='number'){show(d.value);try{sessionStorage.setItem('mq_visit_counted','1');}catch(e){}}})
    .catch(function(){});
  if(!counted){
    var day=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Karachi'});
    fetch('https://abacus.jasoncameron.dev/hit/'+NS+'/day-'+day,{cache:'no-store'}).catch(function(){});
  }
})();
"""

def header():
    return f"""<header>
  <div class="wrap nav">
    <a class="brand" href="/"><span class="mark">MQ</span><span>Mubashir Qaddos<small>AI Automation Engineer</small></span></a>
    {TOGGLE_BTN}
    <button class="menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false">☰</button>
    <nav id="mainNav" aria-label="Main">
      <a href="/#work">Work</a><a href="/#services">Services</a><a href="/about/">About</a>
      <a href="/#pricing">Pricing</a>
      <a class="btn btn-primary btn-small" href="/#contact" style="margin-left:10px">Start a project</a>
    </nav>
  </div>
</header>"""

def footer():
    return """<footer><div class="wrap">
  <span>© 2026 Mubashir Qaddos · Sargodha, Pakistan · Working worldwide</span>
  <span class="visit-counter" id="visitCounter" title="Total visits since this counter was added" hidden></span>
  <nav aria-label="Footer">
    <a href="/#work">Work</a><a href="/#services">Services</a><a href="/#guides">Guides</a><a href="/about/">About</a><a href="/#pricing">Pricing</a>
    <a href="https://www.linkedin.com/in/mubashirqaddos" target="_blank" rel="noopener">LinkedIn</a><a href="https://github.com/mubashirqaddos" target="_blank" rel="noopener">GitHub</a>
  </nav>
</div></footer>"""

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%2312241b'/%3E"
           "%3Ctext x='32' y='42' font-family='Arial,sans-serif' font-size='26' font-weight='bold' "
           "fill='%237fe3bb' text-anchor='middle'%3EMQ%3C/text%3E%3C/svg%3E")

def page(path, title, desc, body, schema_graph, og_type="website"):
    url = SITE_URL + path
    schema = {"@context": "https://schema.org", "@graph": schema_graph}
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
{THEME_INIT}
<link rel="icon" href="{FAVICON}">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="Mubashir Qaddos">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Mubashir Qaddos">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{SITE_URL}/og-image.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
<script type="application/ld+json">
{json.dumps(schema, indent=2, ensure_ascii=False)}
</script>
</head>
<body>
{header()}
<main>
{body}
</main>
{footer()}
<script src="/assets/site.js" defer></script>
<script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
<script defer src="/_vercel/insights/script.js"></script>
</body>
</html>
"""

def crumbs(items):
    parts = []
    for label, href in items:
        parts.append(f'<a href="{href}">{label}</a>' if href else label)
    return '<div class="wrap"><p class="crumbs">' + " › ".join(parts) + "</p></div>"

def breadcrumb_schema(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": label,
         **({"item": SITE_URL + href} if href else {})}
        for i, (label, href) in enumerate(items)]}

def faq_schema(faqs):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}

def faq_html(faqs):
    items = "".join(
        f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in faqs)
    return f'<h2>Common questions</h2><div class="faq">{items}</div>'

def related_html(links):
    cards = "".join(
        f'<a href="{href}"><b>{title}</b><span>{sub}</span></a>'
        for title, sub, href in links)
    return f'<h2>Related</h2><div class="related">{cards}</div>'

CTA = """<div class="factbox"><p><strong>Have a manual process eating your team's hours?</strong>
<a href="https://calendly.com/mubashirqaddos700/free-intro-call" target="_blank" rel="noopener">Book a free intro call</a>
or send a few lines about it to <a href="mailto:mubashirqaddos700@gmail.com">mubashirqaddos700@gmail.com</a>.
I will reply with whether it is a fit, what I would build, and a fixed quote.
Fixed-scope pilots start from $499; ongoing automation support is $20/hour.</p></div>"""

SERVICES = [
 dict(
  slug="ai-receptionist",
  title="AI Receptionist for Appointment Businesses — Mubashir Qaddos",
  desc="AI receptionist that answers calls and WhatsApp messages, qualifies callers, checks your calendar and books appointments day or night.",
  h1="AI receptionist that answers, qualifies and books — even at 2am",
  lede="<strong>An AI receptionist is a voice and WhatsApp agent that answers your calls and messages, understands what the customer wants, checks your calendar and books the appointment.</strong> I build these for clinics, car detailing, restaurants, real estate and any appointment business that loses customers when nobody picks up.",
  body="""
<h2>The problem it solves</h2>
<p>Most appointment businesses do not lose customers because of price. They lose them because the call came during a job, after hours, or while the front desk was busy with someone standing in front of them. The customer does not leave a voicemail. They call the next business on the list.</p>
<p>An AI receptionist removes that gap. Every call and WhatsApp message gets an answer in seconds, the conversation is logged, and the booking lands in your calendar with confirmations and reminders handled automatically.</p>
<h2>What I build</h2>
<ul>
<li><strong>Voice agent</strong> with a natural conversation flow: greeting, questions, qualification, booking, confirmation.</li>
<li><strong>WhatsApp assistant</strong> for customers who prefer texting: menu, prices, availability, reservations.</li>
<li><strong>Calendar integration</strong> so the agent only offers real open slots and writes the booking back.</li>
<li><strong>Logging</strong> of every conversation to your CRM or sheet, so nothing is lost.</li>
<li><strong>Human handover</strong> the moment a conversation needs a person: complaints, unusual requests, hot leads.</li>
</ul>
<h2>How it works</h2>
<p>First we map how your front desk actually handles a call today: what they ask, what disqualifies someone, what the booking rules are. Then I build the agent around that exact flow, connect it to your calendar and messaging accounts, and test it against real scenarios before it ever speaks to a customer. You own the accounts and the data from day one, and every system ships with plain-language documentation.</p>
<h2>Proof</h2>
<p>I have built an <a href="/work/ai-voice-booking-agent/">AI voice booking agent for car detailing appointments</a> and an <a href="/work/whatsapp-restaurant-assistant/">AI WhatsApp assistant for a restaurant</a> handling menu questions and reservations around the clock.</p>
""",
  faqs=[
   ("Will customers know they are talking to AI?",
    "The agent introduces itself honestly and is designed to be helpful, not deceptive. In practice, customers care most about getting booked quickly, and anyone who asks for a human gets handed over."),
   ("What happens if the agent does not understand something?",
    "It asks a clarifying question, and if it is still unsure it hands the conversation to your team with the full context logged. Error handling and alerts are part of every build, so a failed step notifies a human instead of silently dropping a booking."),
   ("How long does it take to set up?",
    "A pilot is typically scoped on a short intro call and delivered within one to two weeks depending on integrations. You get an exact timeline with the quote, before committing."),
  ],
  related=[("AI Voice Booking Agent", "Case study: voice agent booking car detailing appointments", "/work/ai-voice-booking-agent/"),
           ("WhatsApp Restaurant Assistant", "Case study: 24/7 menu and reservation handling", "/work/whatsapp-restaurant-assistant/"),
           ("Lead follow-up automation", "Turn enquiries into booked calls automatically", "/services/lead-follow-up-automation/")],
 ),
 dict(
  slug="lead-follow-up-automation",
  title="AI Lead Follow-Up Automation — Mubashir Qaddos",
  desc="AI lead follow-up that replies in minutes, qualifies intent, updates your CRM and nudges leads until they book or opt out.",
  h1="Lead follow-up automation that replies in minutes, not days",
  lede="<strong>A lead follow-up system makes sure every new lead gets a personal reply within minutes, gets qualified, and keeps hearing from you until they book or opt out.</strong> I build these around your existing CRM, whichever one you use, so leads stop going cold while your team is busy.",
  body="""
<h2>The problem it solves</h2>
<p>Speed decides who wins the lead. A lead who waits a day for a reply has usually already talked to two competitors. But no small team can watch the inbox and CRM all day, and manual follow-up is the first thing dropped when work gets busy.</p>
<p>Automation fixes the timing without making replies feel robotic: the first response goes out in minutes, questions get answered from your own offer details, and a human steps in exactly when the lead is hot.</p>
<h2>What I build</h2>
<ul>
<li><strong>Instant first reply</strong> on the channel the lead used: email, WhatsApp, web form or CRM.</li>
<li><strong>Qualification</strong>: budget, timeline, fit and intent detected from the conversation, not a long form.</li>
<li><strong>CRM updates</strong>: stage, tags and notes written automatically as the conversation progresses.</li>
<li><strong>Follow-up nudges</strong> on a sensible schedule until the lead books, replies or opts out.</li>
<li><strong>Human handover</strong> with full context the moment a lead is ready to talk.</li>
</ul>
<h2>How it works</h2>
<p>We start from your current pipeline: where leads arrive, what a good lead looks like, what your team asks first. I then build the agent and workflow around that, connected to your CRM and messaging accounts. The tool is chosen to fit your setup, not the other way round. Every message and decision is logged, so you can see exactly what the system said and why.</p>
<h2>Proof</h2>
<p>See the <a href="/work/ai-lead-follow-up-agent/">AI lead follow-up agent case study</a>: replies, qualification, intent detection and automatic CRM updates, with human handover when a lead is hot.</p>
""",
  faqs=[
   ("Do I need a specific CRM for this?",
    "No. The system is built around the CRM you already use. The problem comes first; the tool is chosen to fit your setup."),
   ("Will the messages sound like a robot?",
    "Replies are written from your offer, your tone and the lead's own words, and anything sensitive is handed to a human. The goal is fast and personal, not spammy."),
   ("What does it cost to run?",
    "Tool subscriptions and API usage are paid by you directly in your own accounts, so you always see exactly what the system costs to run. Builds are fixed-scope pilots from $499."),
  ],
  related=[("AI Lead Follow-Up Agent", "Case study: qualification and CRM updates on autopilot", "/work/ai-lead-follow-up-agent/"),
           ("AI receptionist", "Answer and book appointments around the clock", "/services/ai-receptionist/"),
           ("Operations automation", "Automate email, documents and reporting", "/services/operations-automation/")],
 ),
 dict(
  slug="customer-support-chatbot",
  title="AI Customer Support Chatbot (RAG) — Mubashir Qaddos",
  desc="Knowledge chatbot trained on your documents that answers customer questions accurately, with source-grounded replies and honest handovers.",
  h1="A support chatbot that answers from your own knowledge",
  lede="<strong>A knowledge chatbot (RAG) answers customer and staff questions using your own documents, FAQs and product data, and says so when it does not know.</strong> I build these for support-heavy teams answering the same questions every day, on your website, WhatsApp or internally.",
  body="""
<h2>The problem it solves</h2>
<p>Support teams spend most of their day on repeat questions: pricing, policies, how something works, where an order is. The answers already exist in your documents and website, but customers cannot find them and staff keep retyping them.</p>
<p>A retrieval-based chatbot closes that gap. It reads your knowledge, answers in seconds with the source behind the answer, and escalates to a human when the question is outside what it knows.</p>
<h2>What I build</h2>
<ul>
<li><strong>Knowledge ingestion</strong> from your documents, FAQs, website and product data, kept up to date.</li>
<li><strong>Source-grounded answers</strong> designed to avoid made-up facts, with honest "I don't know" behaviour.</li>
<li><strong>Deployment</strong> where your customers already are: website, WhatsApp or an internal tool.</li>
<li><strong>Conversation logs</strong> so you see what people actually ask and where your documentation has gaps.</li>
<li><strong>Human escalation</strong> with context when a person is needed.</li>
</ul>
<h2>How it works</h2>
<p>We start by auditing the questions your team gets most and the documents that answer them. I build the retrieval pipeline and chat experience around that, test it against real questions, and tune it until the answers are accurate and the handovers are clean. You own the accounts, the data and the documentation.</p>
<h2>Proof</h2>
<p>See the <a href="/work/placidway-knowledge-chatbot/">Placidway knowledge chatbot case study</a>, a RAG assistant answering from business knowledge.</p>
""",
  faqs=[
   ("Will it make up answers?",
    "The system is built to answer from your retrieved documents and to say when it does not know, then hand over to a human. Accuracy testing against your real questions is part of the build."),
   ("What if our documents change?",
    "The knowledge pipeline is designed to be refreshed, so updated documents flow into the chatbot without rebuilding it."),
   ("Can it work on WhatsApp?",
    "Yes. The same knowledge system can be deployed on your website, WhatsApp or an internal channel, depending on where your customers ask questions."),
  ],
  related=[("Placidway Knowledge Chatbot", "Case study: RAG assistant answering from business knowledge", "/work/placidway-knowledge-chatbot/"),
           ("AI receptionist", "Voice and WhatsApp booking around the clock", "/services/ai-receptionist/"),
           ("Operations automation", "Automate the back-office work behind support", "/services/operations-automation/")],
 ),
 dict(
  slug="operations-automation",
  title="Business Operations Automation — Mubashir Qaddos",
  desc="Operations automation for email triage, document drafting, monitoring, scraping and reporting, rebuilt as documented workflows.",
  h1="Operations automation for the manual work eating your week",
  lede="<strong>Operations automation rebuilds repetitive back-office work, email triage, document drafting, data monitoring and reporting, as documented workflows that run themselves.</strong> I start from your actual process, whatever it is, and build the system that fits it, with human approval wherever a person should stay in control.",
  body="""
<h2>The problem it solves</h2>
<p>Every business has work that is too repetitive to deserve a person's day and too important to drop: sorting an inbox, drafting the same document with new details, checking websites for changes, copying numbers between sheets and CRMs, assembling the weekly report. It eats hours, and it breaks quietly when someone is away.</p>
<p>These are exactly the processes automation is best at: clear inputs, clear rules, and a human approving the steps that matter.</p>
<h2>What I build</h2>
<ul>
<li><strong>Email automation</strong>: triage, summarisation, logging and draft replies that a human approves before sending.</li>
<li><strong>Document pipelines</strong>: instructions in, formatted Word or PDF documents out, in minutes.</li>
<li><strong>Monitoring systems</strong>: scheduled scraping of websites and sources, AI categorisation, duplicate detection and alerts.</li>
<li><strong>Data workflows</strong>: moving and cleaning data between inboxes, sheets, CRMs and APIs without copy-paste.</li>
<li><strong>Media pipelines</strong>: script, voice, rendering and publishing workflows for content teams.</li>
</ul>
<h2>How it works</h2>
<p>We map the process as it really happens today, including the exceptions. I build the workflow with error handling and alerts on every step, so a failure notifies a human instead of silently dropping work. Everything runs in your own accounts, is documented in plain language, and is handed over with a walkthrough your team can actually follow.</p>
<h2>Proof</h2>
<p>Examples: the <a href="/work/maldives-tender-monitor/">Maldives tender monitoring system</a> scraping 10 sites daily, <a href="/work/ai-email-automation/">human-in-the-loop email automation</a> on Microsoft 365, the <a href="/work/ai-document-drafting-pipeline/">WhatsApp-triggered document drafting pipeline</a>, and the <a href="/work/her-frequency-ai-media-system/">Her Frequency AI media system</a>.</p>
""",
  faqs=[
   ("Our process is unusual. Can it still be automated?",
    "Usually yes. I start from how your process actually works, including exceptions, and design around it. If part of it should stay manual, I will say so."),
   ("What happens when an automation breaks?",
    "It tells you. Error handling and alerts are part of every build, so a failed step notifies a human instead of silently dropping work."),
   ("Who owns the system?",
    "You do, from day one. Workflows are built inside your own tool and API accounts, with documentation, so everything keeps running even if we part ways."),
  ],
  related=[("Maldives Tender Monitor", "Case study: daily monitoring of 10 sites with AI categorisation", "/work/maldives-tender-monitor/"),
           ("AI Email Automation", "Case study: human-in-the-loop inbox triage", "/work/ai-email-automation/"),
           ("Lead follow-up automation", "Replies and qualification in minutes", "/services/lead-follow-up-automation/")],
 ),
]

CASES = [
 dict(slug="maldives-tender-monitor", title="Maldives Tender Monitor System",
      desc="Daily tender monitoring system scraping 10 Maldives sites, with AI categorisation, duplicate detection, dashboards and subscriber email alerts. Built by Mubashir Qaddos.",
      lede="<strong>A daily monitoring system that scrapes 10 Maldives government and private sites, categorises new tenders with AI, removes duplicates and alerts subscribers by email.</strong> Built for Ethera Business LLC so no relevant tender is missed because someone forgot to check a website.",
      sections=[
       ("The problem", "<p>Tender opportunities were scattered across 10 different websites, each needing a manual check. That is slow, easy to forget, and full of duplicates when the same tender appears in more than one place. Missing one deadline can mean missing the whole opportunity.</p>"),
       ("The system I built", "<ul><li><strong>Python scraping pipeline</strong> collecting listings from 10 sites on a daily schedule.</li><li><strong>AI categorisation</strong> so each tender is labelled by type and relevance instead of raw text.</li><li><strong>Duplicate detection</strong> so subscribers see each opportunity once.</li><li><strong>Google Sheets data pipeline</strong> feeding user and admin dashboards.</li><li><strong>Subscriber email alerts</strong> when new matching tenders appear.</li></ul>"),
       ("Result", "<p>Tender checking went from a manual daily chore across 10 sites to an automated daily system with categorised, deduplicated results and alerts. The team spends its time evaluating opportunities instead of hunting for them.</p>"),
      ],
      tools="Python · Web scraping · AI categorisation · Google Sheets · Email alerts",
      service=("Operations automation", "Monitoring, data and reporting workflows", "/services/operations-automation/")),
 dict(slug="placidway-knowledge-chatbot", title="Placidway Knowledge Chatbot",
      desc="RAG knowledge chatbot answering customer questions from business knowledge, built by Mubashir Qaddos, AI Automation Engineer.",
      lede="<strong>A knowledge chatbot that answers questions from the business's own knowledge base instead of making staff repeat the same answers.</strong> Built with retrieval-augmented generation (RAG) so responses stay grounded in real source material.",
      sections=[
       ("The problem", "<p>Customers ask the same questions repeatedly, and the answers live inside business documents and pages that are hard to search quickly. Staff time goes on repetition, and customers wait.</p>"),
       ("The system I built", "<ul><li><strong>RAG pipeline</strong> over the business knowledge base, retrieving the relevant passages for each question.</li><li><strong>Grounded answers</strong> generated from retrieved sources, designed to avoid made-up facts.</li><li><strong>Honest fallback</strong> behaviour when the knowledge base does not cover a question.</li></ul>"),
       ("Result", "<p>Common questions get instant, consistent answers drawn from the business's own knowledge, and the project was later cited by a recruiter as directly relevant experience for an AI implementer role.</p>"),
      ],
      tools="RAG · LLM APIs · Knowledge base · Chatbot development",
      service=("Customer support chatbot", "Answers from your own documents, honestly", "/services/customer-support-chatbot/")),
 dict(slug="her-frequency-ai-media-system", title="Her Frequency — AI Media System",
      desc="End-to-end AI media system with five workflows for scripts, voice, video rendering, thumbnails and private YouTube uploads.",
      lede="<strong>An end-to-end AI media production system that turns an idea into a finished, uploaded video through five interconnected workflows.</strong> Scriptwriting, voice, rendering, thumbnails and publishing are automated, with revision management built in.",
      sections=[
       ("The problem", "<p>Producing regular video content manually means scripting, recording voice, editing, designing thumbnails and uploading, every single time. That pipeline is the bottleneck for consistent publishing.</p>"),
       ("The system I built", "<ul><li><strong>Five interconnected n8n workflows</strong> handling each production stage.</li><li><strong>Gemini scriptwriting and metadata</strong> generation.</li><li><strong>ElevenLabs voice</strong> synthesis.</li><li><strong>Python and FFmpeg rendering</strong> producing Full HD video, with reference-image selection and AI thumbnails.</li><li><strong>Google Sheets dashboard and Drive file management</strong> for tracking and revisions.</li><li><strong>Private YouTube uploads</strong> via OAuth2 and the YouTube Data API, on a schedule.</li></ul>"),
       ("Result", "<p>A repeatable production pipeline where the human role shifts from doing every step to reviewing and approving output, with revisions managed inside the system instead of over scattered messages.</p>"),
      ],
      tools="n8n · Gemini · ElevenLabs · Python · FFmpeg · YouTube Data API",
      service=("Operations automation", "Pipelines for repetitive production work", "/services/operations-automation/")),
 dict(slug="ai-email-automation", title="Human-in-the-Loop AI Email Automation",
      desc="AI email triage and draft-reply workflow on Microsoft 365 Outlook with human approval before anything is sent. Built by Mubashir Qaddos.",
      lede="<strong>An email automation workflow that triages a Microsoft 365 inbox, summarises and logs messages, and drafts replies that a human approves before sending.</strong> The speed of AI with a person still accountable for every outgoing email.",
      sections=[
       ("The problem", "<p>A busy shared inbox buries important mail under routine messages. Sorting, summarising and drafting replies by hand eats the morning, and fully automatic replies are too risky for client communication.</p>"),
       ("The system I built", "<ul><li><strong>Make.com and OpenAI workflow</strong> connected to Microsoft 365 Outlook.</li><li><strong>Triage and summarisation</strong> so the team sees what matters first.</li><li><strong>Structured logging</strong> of messages and actions.</li><li><strong>Draft replies with human approval</strong>: nothing is sent until a person says yes.</li></ul>"),
       ("Result", "<p>Inbox work becomes review-and-approve instead of read-sort-write from scratch, while control over client communication stays with the team.</p>"),
      ],
      tools="Make.com · OpenAI · Microsoft 365 Outlook · Human-in-the-loop",
      service=("Operations automation", "Email, documents and reporting workflows", "/services/operations-automation/")),
 dict(slug="ai-lead-follow-up-agent", title="AI Lead Follow-Up Agent",
      desc="AI agent that replies to leads, qualifies intent, updates the CRM pipeline automatically and hands hot leads to a human. Built by Mubashir Qaddos.",
      lede="<strong>An AI follow-up agent that replies to new leads, qualifies them through conversation, detects intent and updates the CRM pipeline automatically.</strong> A human takes over the moment a lead is hot.",
      sections=[
       ("The problem", "<p>Leads went cold waiting for replies, and CRM records depended on someone remembering to update stages, tags and notes after every conversation. Follow-up was inconsistent exactly where consistency wins deals.</p>"),
       ("The system I built", "<ul><li><strong>n8n and GPT-4 agent</strong> connected to the client CRM via webhooks.</li><li><strong>Personalised replies and qualification</strong> based on the lead's own messages.</li><li><strong>Intent detection</strong> so hot leads are recognised early.</li><li><strong>Automatic CRM updates</strong>: stage, tags and notes written as the conversation progresses.</li><li><strong>Human handover</strong> with context when a lead is ready to talk.</li></ul>"),
       ("Result", "<p>Leads get fast, consistent follow-up and the pipeline stays accurate without manual data entry, while the sales conversation itself stays human.</p>"),
      ],
      tools="n8n · GPT-4 · CRM automation · Webhooks",
      service=("Lead follow-up automation", "Replies in minutes, CRM always up to date", "/services/lead-follow-up-automation/")),
 dict(slug="ai-voice-booking-agent", title="AI Voice Booking Agent",
      desc="AI voice agent that answers calls, qualifies callers and books car detailing appointments into the calendar. Built by Mubashir Qaddos with Vapi and Make.com.",
      lede="<strong>An AI voice agent that answers booking calls for a car detailing business, qualifies the caller and books the appointment into the calendar.</strong> Calls stop going unanswered when the team is busy with cars, not phones.",
      sections=[
       ("The problem", "<p>Detailing work keeps hands busy and phones unanswered. Every missed call is a booking that likely goes to a competitor who picked up.</p>"),
       ("The system I built", "<ul><li><strong>Vapi voice agent</strong> with a natural conversation flow for booking calls.</li><li><strong>Make.com workflows and webhooks</strong> connecting the call to business systems.</li><li><strong>Google Calendar booking</strong> so appointments land in the real schedule.</li><li><strong>Conversation logging</strong> for follow-up and records.</li></ul>"),
       ("Result", "<p>Booking calls are answered and appointments scheduled even when nobody can reach the phone, with a clean record of every conversation.</p>"),
      ],
      tools="Vapi · Make.com · Google Calendar · Webhooks",
      service=("AI receptionist", "Voice and WhatsApp booking around the clock", "/services/ai-receptionist/")),
 dict(slug="whatsapp-restaurant-assistant", title="AI WhatsApp Restaurant Assistant",
      desc="WhatsApp AI assistant handling restaurant menu questions, reservations and enquiries 24/7 with structured logging. Built by Mubashir Qaddos.",
      lede="<strong>A WhatsApp assistant that handles a restaurant's menu questions, reservations and enquiries around the clock.</strong> Customers get instant answers on the channel they already use, and staff get structured records instead of chat chaos.",
      sections=[
       ("The problem", "<p>Restaurant enquiries arrive on WhatsApp at all hours: menu questions, reservation requests, opening times. Answering manually is slow during service and impossible after closing, so bookings slip away.</p>"),
       ("The system I built", "<ul><li><strong>Make.com, OpenAI and Twilio</strong> WhatsApp automation.</li><li><strong>Menu, reservation and enquiry handling</strong> in natural conversation.</li><li><strong>Structured logging</strong> to sheets so reservations are recorded cleanly.</li><li><strong>24/7 availability</strong> with human follow-up where needed.</li></ul>"),
       ("Result", "<p>Customers get instant answers day and night, reservations are captured in structured records, and staff stop retyping chat details by hand.</p>"),
      ],
      tools="WhatsApp API · Twilio · Make.com · OpenAI · Google Sheets",
      service=("AI receptionist", "WhatsApp and voice agents for appointment businesses", "/services/ai-receptionist/")),
 dict(slug="ai-document-drafting-pipeline", title="AI Document Drafting Pipeline",
      desc="WhatsApp-triggered pipeline that turns simple instructions into professional Word and PDF documents in under 7 minutes. Built by Mubashir Qaddos.",
      lede="<strong>A WhatsApp-triggered system that turns simple instructions into professional Word and PDF documents in under 7 minutes.</strong> Manual drafting and formatting, the part that used to eat hours, is automated end to end.",
      sections=[
       ("The problem", "<p>Drafting and formatting professional documents by hand is slow, repetitive work. The content decisions take minutes; the formatting and assembly take hours.</p>"),
       ("The system I built", "<ul><li><strong>WhatsApp trigger</strong>: instructions sent as a chat message start the pipeline.</li><li><strong>Multi-step AI chain</strong> for content generation and structuring.</li><li><strong>Automated formatting and document output</strong> as Word and PDF.</li></ul>"),
       ("Result", "<p>Professional document output in under 7 minutes from a chat message, with people reviewing content instead of wrestling formatting.</p>"),
      ],
      tools="Claude API · ChatGPT · Gemini · Make.com · WhatsApp",
      service=("Operations automation", "Document and data workflows", "/services/operations-automation/")),
]


GUIDES = [
 dict(
  slug="ai-receptionist-cost-and-setup",
  title="AI Receptionist Cost and Setup Guide — Mubashir Qaddos",
  desc="What an AI receptionist costs, what it should handle, how setup works, and the checklist appointment businesses should use before automating calls and WhatsApp bookings.",
  h1="AI receptionist cost and setup: what to automate first",
  lede="<strong>An AI receptionist makes sense when missed calls and slow WhatsApp replies are costing bookings.</strong> Start with one narrow job, such as answering after hours, qualifying the caller and booking into a real calendar. Keep complaints, unusual requests and sensitive conversations with a human.",
  body="""
<h2>Start with the booking problem, not the technology</h2>
<p>Before choosing a voice model or workflow tool, write down what happens on a good booking call. What does your team ask first? Which answers disqualify someone? How long is the appointment? Which calendar rules decide whether a slot is available? What confirmation does the customer receive?</p>
<p>That map becomes the agent's job description. If the process is unclear, automation will only make the confusion faster. A useful first version usually covers one service, one location or one channel, then expands after real conversations show where people get stuck.</p>
<h2>What an AI receptionist should handle</h2>
<ul>
<li><strong>Answer quickly</strong> when staff are busy, closed or already helping another customer.</li>
<li><strong>Qualify the request</strong> with the same questions a good front desk would ask.</li>
<li><strong>Offer real availability</strong> from the calendar instead of promising a time that may not exist.</li>
<li><strong>Book and confirm</strong> the appointment, then send reminders through the channel the customer prefers.</li>
<li><strong>Log the conversation</strong> so the team can see what was asked, promised and booked.</li>
<li><strong>Hand over cleanly</strong> when the caller is upset, confused or asking for something outside the approved process.</li>
</ul>
<h2>What should stay human</h2>
<p>Complaints, medical or legal judgement, price negotiation, angry customers and unusual exceptions should not be forced through a script. The agent should recognise those moments, collect the important details and alert a person with the full context. That boundary is what makes the system trustworthy.</p>
<h2>What does it cost?</h2>
<p>There are two cost layers. The build cost covers process mapping, conversation design, calendar and messaging integrations, testing, documentation and handover. The running cost covers the phone or WhatsApp provider, voice and language model usage, and any workflow tools. Those running costs should sit in accounts you own so you can see them directly.</p>
<p>My fixed-scope automation pilots start from $499, with the exact quote tied to the channels, integrations and booking rules. Ongoing automation support is $20/hour. A sensible pilot is narrow enough to prove value before you automate every call type.</p>
<h2>Setup checklist</h2>
<ul>
<li>List the top five reasons customers call or message.</li>
<li>Write the qualification questions and disqualifiers.</li>
<li>Confirm appointment lengths, buffers, opening hours and cancellation rules.</li>
<li>Decide which calendar is the source of truth.</li>
<li>Prepare approved answers for price, location, preparation and policy questions.</li>
<li>Define exactly when the agent must hand over to a human.</li>
<li>Test normal, confused, angry and out-of-scope conversations before launch.</li>
<li>Review logs during the first weeks and tighten the flow from real evidence.</li>
</ul>
<h2>How to judge whether it is working</h2>
<p>Measure answered conversations, completed bookings, handovers, failed bookings and questions the agent could not answer. Do not judge it only by how human it sounds. The business result is fewer missed opportunities and a calendar the team can trust.</p>
<p>For the service itself, see <a href="/services/ai-receptionist/">AI receptionist for appointment businesses</a>. For proof, read the <a href="/work/ai-voice-booking-agent/">AI voice booking agent case study</a> and the <a href="/work/whatsapp-restaurant-assistant/">WhatsApp restaurant assistant case study</a>.</p>
""",
  faqs=[
   ("Should an AI receptionist replace the front desk?",
    "Usually no. It should cover missed calls, after-hours demand and routine booking work, while people handle judgement, complaints and exceptions."),
   ("Which channel should come first, voice or WhatsApp?",
    "Start where bookings are being lost. If customers call, begin with voice. If they message and wait hours for replies, begin with WhatsApp."),
   ("How long does setup take?",
    "A focused pilot is typically scoped on a short intro call and delivered within one to two weeks depending on integrations. The exact timeline is confirmed with the quote."),
  ],
  related=[("AI receptionist service", "Voice and WhatsApp booking around the clock", "/services/ai-receptionist/"),
           ("AI Voice Booking Agent", "Case study for appointment calls", "/work/ai-voice-booking-agent/"),
           ("WhatsApp support guide", "What to automate and what to keep human", "/guides/whatsapp-customer-support-automation/")],
 ),
 dict(
  slug="whatsapp-customer-support-automation",
  title="WhatsApp Customer Support Automation Guide — Mubashir Qaddos",
  desc="A practical guide to WhatsApp customer support automation: which questions to automate, how knowledge chatbots stay accurate, and when a human should take over.",
  h1="WhatsApp customer support automation without robotic replies",
  lede="<strong>WhatsApp automation works best for repeat questions, booking requests, order or service updates, and collecting the right details before a human replies.</strong> The goal is a fast, useful answer on the channel customers already use, not a maze of menus.",
  body="""
<h2>Automate the repeat work first</h2>
<p>Look at the last hundred customer conversations and group them by intent. Most businesses find a small set of repeated needs: price, availability, location, opening hours, booking, rescheduling, delivery status, documents required or how a service works. Those are the safest first automations because the answers already exist.</p>
<p>Do not begin by automating every possible conversation. Begin where volume is high, the answer is stable and a wrong answer is easy to prevent.</p>
<h2>Use your own knowledge, not guesses</h2>
<p>A support chatbot should answer from approved business knowledge: service pages, price lists, policies, FAQs, product data and internal documents. Retrieval-based systems find the relevant source material first, then generate the reply from it. If the source does not cover the question, the assistant should say so and hand over.</p>
<p>That is the difference between a useful knowledge assistant and a confident guessing machine. Accuracy testing should use real customer wording, including spelling mistakes, mixed languages and incomplete questions.</p>
<h2>A practical WhatsApp flow</h2>
<ul>
<li><strong>Greet and identify the need</strong> in plain language, without forcing a long menu.</li>
<li><strong>Answer from approved knowledge</strong> when the question is routine.</li>
<li><strong>Collect structured details</strong> for bookings, quotes or support tickets.</li>
<li><strong>Write the record</strong> to a sheet, CRM or helpdesk so staff do not retype chat details.</li>
<li><strong>Confirm what happens next</strong>, including when a person will reply.</li>
<li><strong>Escalate with context</strong> when the customer is upset, the request is unusual or the answer is uncertain.</li>
</ul>
<h2>What to keep human</h2>
<p>Refunds, complaints, sensitive personal situations, negotiation and anything requiring professional judgement should reach a person quickly. Automation can still help by summarising the conversation and collecting the details, but it should not pretend to resolve what it is not authorised to resolve.</p>
<h2>Quality checks before launch</h2>
<ul>
<li>Test the top customer questions in the words customers actually use.</li>
<li>Test questions your documents do not answer.</li>
<li>Check that prices, hours and policies match the latest approved source.</li>
<li>Confirm every booking or ticket creates a clean record.</li>
<li>Make the human handover obvious and fast.</li>
<li>Review conversation logs weekly at first and fix documentation gaps.</li>
</ul>
<h2>Measure the right result</h2>
<p>Track first response time, resolved routine questions, handovers, completed bookings and unanswered topics. A high automation rate is not useful if customers are frustrated or records are wrong. The win is faster answers with fewer repetitive tasks for staff.</p>
<p>See the <a href="/services/customer-support-chatbot/">AI customer support chatbot service</a>, the <a href="/work/placidway-knowledge-chatbot/">Placidway knowledge chatbot case study</a>, and the <a href="/work/whatsapp-restaurant-assistant/">WhatsApp restaurant assistant case study</a>.</p>
""",
  faqs=[
   ("Can WhatsApp automation answer in more than one language?",
    "Yes, when the flow and knowledge base are designed for it. Language behaviour should be tested with real customer phrasing before launch."),
   ("What if the chatbot does not know the answer?",
    "It should say so, collect the customer's details and hand the conversation to a human with context instead of inventing an answer."),
   ("Do we need perfect documents before starting?",
    "No. Start with the answers your team already trusts, then use conversation logs to find and fix documentation gaps."),
  ],
  related=[("Customer support chatbot", "Answers grounded in your own knowledge", "/services/customer-support-chatbot/"),
           ("Placidway Knowledge Chatbot", "Case study in grounded answers", "/work/placidway-knowledge-chatbot/"),
           ("AI receptionist guide", "Cost, setup and booking checklist", "/guides/ai-receptionist-cost-and-setup/")],
 ),
 dict(
  slug="lead-follow-up-automation-checklist",
  title="Lead Follow-Up Automation Checklist — Mubashir Qaddos",
  desc="A lead follow-up automation checklist for small teams: instant replies, qualification, CRM updates, nudges, human handover and the metrics that show whether it works.",
  h1="Lead follow-up automation checklist for small teams",
  lede="<strong>Good lead follow-up automation does four things: replies quickly, qualifies honestly, keeps the CRM accurate and brings a human in at the right moment.</strong> If any one of those is missing, speed alone will not fix the pipeline.",
  body="""
<h2>Map where leads arrive</h2>
<p>List every entry point: website forms, ads, email, WhatsApp, LinkedIn, marketplaces, referrals and phone calls. For each one, note who sees it, how fast they usually reply and where the record is stored. Automation should remove the waiting and copying, not create another inbox nobody checks.</p>
<h2>Define a qualified lead before writing messages</h2>
<p>A follow-up agent needs clear rules. What service does the lead want? What budget or project size fits? What timeline matters? Which locations or industries do you serve? What answers mean the lead should be politely closed instead of chased?</p>
<p>Those rules protect both sides. The lead gets a relevant reply, and your team spends time on conversations with a real chance of becoming work.</p>
<h2>The minimum useful system</h2>
<ul>
<li><strong>Instant acknowledgement</strong> on the channel the lead used.</li>
<li><strong>Two or three qualification questions</strong>, asked conversationally rather than as a long form.</li>
<li><strong>Intent detection</strong> so ready-to-talk leads are not treated like early research.</li>
<li><strong>CRM updates</strong> for stage, source, tags, notes and next action.</li>
<li><strong>Follow-up nudges</strong> on a respectful schedule until the lead books, replies or opts out.</li>
<li><strong>Human handover</strong> with the full conversation summary when the lead is hot.</li>
<li><strong>Failure alerts</strong> if a message, webhook or CRM update does not complete.</li>
</ul>
<h2>Write replies people would actually send</h2>
<p>Use the lead's own words, answer the question they asked and make the next step small. A first reply does not need your full company history. It needs proof that a competent person or system understood the request and knows what happens next.</p>
<p>Keep claims accurate. Do not let automation invent prices, timelines, case studies or availability. Approved offer details should come from a controlled source that you can update.</p>
<h2>CRM discipline is the hidden win</h2>
<p>Many pipelines fail because records are incomplete, not because the team lacks effort. Automatic stage changes, source tags and conversation notes make follow-up visible. Managers can see where leads stall, which sources produce qualified conversations and which messages get replies.</p>
<h2>Metrics to review</h2>
<ul>
<li>Time to first reply.</li>
<li>Percentage of leads qualified.</li>
<li>Reply rate by source and message step.</li>
<li>Booked calls from automated follow-up.</li>
<li>Human handovers and how quickly they were picked up.</li>
<li>Opt-outs, complaints and wrong-answer incidents.</li>
</ul>
<h2>Start narrow</h2>
<p>Pick one lead source and one offer first. Prove that replies are fast, qualification is accurate and CRM records are clean. Then add channels and nurture sequences. That sequence keeps the system useful instead of turning it into a complicated message machine.</p>
<p>See the <a href="/services/lead-follow-up-automation/">lead follow-up automation service</a> and the <a href="/work/ai-lead-follow-up-agent/">AI lead follow-up agent case study</a>.</p>
""",
  faqs=[
   ("How fast should the first lead reply be?",
    "As fast as your process can manage without sounding careless. For many small teams, an instant acknowledgement plus a useful qualification question is far better than a detailed reply hours later."),
   ("Will automation make follow-up feel spammy?",
    "It can if the schedule and copy are careless. Use respectful spacing, relevant messages, clear opt-outs and human handover when the lead engages."),
   ("Do we need to replace our CRM?",
    "No. The system should be built around the CRM you already use, with the tool chosen to fit the process."),
  ],
  related=[("Lead follow-up automation", "Replies, qualification and CRM updates", "/services/lead-follow-up-automation/"),
           ("AI Lead Follow-Up Agent", "Case study with intent detection", "/work/ai-lead-follow-up-agent/"),
           ("Operations automation", "Remove copy-paste behind the pipeline", "/services/operations-automation/")],
 ),
]

def build_pages():
    urls = ["/"]
    for svc in SERVICES:
        path = f"/services/{svc['slug']}/"
        urls.append(path)
        crumbs_items = [("Home", "/"), ("Services", "/#services"), (svc["h1"].split("—")[0].strip()[:48], None)]
        body = crumbs(crumbs_items) + f"""
<div class="wrap page-hero"><p class="kicker">Service</p><h1>{svc['h1']}</h1><p class="lede">{svc['lede']}</p></div>
<div class="wrap"><div class="article">{svc['body']}
{faq_html(svc['faqs'])}
{CTA}
{related_html(svc['related'])}
</div></div>"""
        schema = [
            {"@type": "Service", "name": svc["title"].split(" — ")[0],
             "description": svc["desc"], "url": SITE_URL + path,
             "provider": {"@id": SITE_URL + "/#person"}, "areaServed": "Worldwide"},
            {"@type": "Person", "@id": SITE_URL + "/#person", "name": "Mubashir Qaddos",
             "jobTitle": "AI Automation Engineer & AI Agents Developer", "url": SITE_URL + "/",
             "sameAs": ["https://www.linkedin.com/in/mubashirqaddos", "https://github.com/mubashirqaddos"]},
            breadcrumb_schema(crumbs_items),
            faq_schema(svc["faqs"]),
        ]
        out = OUT / "services" / svc["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(path, svc["title"], svc["desc"], body, schema), encoding="utf-8")

    for case in CASES:
        path = f"/work/{case['slug']}/"
        urls.append(path)
        crumbs_items = [("Home", "/"), ("Work", "/#work"), (case["title"], None)]
        sections = "".join(f"<h2>{h}</h2>{b}" for h, b in case["sections"])
        others = [(c["title"], c["desc"][:90] + "…", f"/work/{c['slug']}/")
                  for c in CASES if c["slug"] != case["slug"]][:3]
        body = crumbs(crumbs_items) + f"""
<div class="wrap page-hero"><p class="kicker">Case study</p><h1>{case['title']}</h1><p class="lede">{case['lede']}</p></div>
<div class="wrap"><div class="article">{sections}
<div class="factbox"><p><strong>Tools used:</strong> {case['tools']}</p></div>
{CTA}
{related_html([case['service']] + others)}
</div></div>"""
        schema = [
            {"@type": "Article", "headline": case["title"], "description": case["desc"],
             "url": SITE_URL + path, "author": {"@id": SITE_URL + "/#person"},
             "datePublished": "2026-12-19", "dateModified": "2026-12-19"},
            {"@type": "Person", "@id": SITE_URL + "/#person", "name": "Mubashir Qaddos",
             "jobTitle": "AI Automation Engineer & AI Agents Developer", "url": SITE_URL + "/",
             "sameAs": ["https://www.linkedin.com/in/mubashirqaddos", "https://github.com/mubashirqaddos"]},
            breadcrumb_schema(crumbs_items),
        ]
        out = OUT / "work" / case["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(path, case["title"] + " — Case Study by Mubashir Qaddos",
                            case["desc"], body, schema, og_type="article"), encoding="utf-8")

    for guide in GUIDES:
        path = f"/guides/{guide['slug']}/"
        urls.append(path)
        crumbs_items = [("Home", "/"), ("Guides", "/#guides"), (guide["h1"], None)]
        body = crumbs(crumbs_items) + f"""
<div class="wrap page-hero"><p class="kicker">Guide</p><h1>{guide['h1']}</h1><p class="lede">{guide['lede']}</p></div>
<div class="wrap"><div class="article">{guide['body']}
{faq_html(guide['faqs'])}
{CTA}
{related_html(guide['related'])}
</div></div>"""
        schema = [
            {"@type": "Article", "headline": guide["h1"], "description": guide["desc"],
             "url": SITE_URL + path, "author": {"@id": SITE_URL + "/#person"},
             "datePublished": "2026-12-19", "dateModified": "2026-12-19"},
            {"@type": "Person", "@id": SITE_URL + "/#person", "name": "Mubashir Qaddos",
             "jobTitle": "AI Automation Engineer & AI Agents Developer", "url": SITE_URL + "/",
             "sameAs": ["https://www.linkedin.com/in/mubashirqaddos", "https://github.com/mubashirqaddos"]},
            breadcrumb_schema(crumbs_items),
            faq_schema(guide["faqs"]),
        ]
        out = OUT / "guides" / guide["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(path, guide["title"], guide["desc"], body, schema, og_type="article"), encoding="utf-8")

    # About page
    path = "/about/"
    urls.append(path)
    crumbs_items = [("Home", "/"), ("About", None)]
    body = crumbs(crumbs_items) + """
<div class="wrap page-hero"><p class="kicker">About</p>
<h1>Mubashir Qaddos, AI Automation Engineer</h1>
<p class="lede"><strong>I help businesses automate manual work with AI.</strong> I am an AI Automation Engineer and AI Agents Developer based in Sargodha, Pakistan, working remotely with clients and teams worldwide in English, Urdu and Punjabi.</p></div>
<div class="wrap"><div class="article">
<h2>How I work</h2>
<p>My work starts with the problem, not the tool. I look at how a business process actually runs today, where the manual, repetitive work is, and what a good outcome looks like. Then I design the system around that: an AI agent, a workflow, a data pipeline, or a combination, using whatever stack fits best.</p>
<p>Three principles run through everything I build. <strong>You own the system</strong>: workflows run inside your accounts, with your data. <strong>A human stays in control</strong> where it matters: approvals before emails send, handovers when a lead is hot, alerts when something breaks. <strong>It is documented</strong>: plain-language handover so your team can run it without me.</p>
<h2>What I have built</h2>
<ul>
<li><a href="/work/maldives-tender-monitor/">Maldives Tender Monitor</a>: daily scraping of 10 sites with AI categorisation, duplicate detection, dashboards and subscriber alerts.</li>
<li><a href="/work/placidway-knowledge-chatbot/">Placidway knowledge chatbot</a>: RAG assistant answering from business knowledge.</li>
<li><a href="/work/her-frequency-ai-media-system/">Her Frequency</a>: end-to-end AI media production pipeline with five interconnected workflows.</li>
<li><a href="/work/ai-email-automation/">Human-in-the-loop email automation</a> on Microsoft 365 Outlook.</li>
<li><a href="/work/ai-lead-follow-up-agent/">AI lead follow-up agent</a> with qualification, intent detection and CRM updates.</li>
<li><a href="/work/ai-voice-booking-agent/">AI voice booking agent</a> and <a href="/work/whatsapp-restaurant-assistant/">WhatsApp restaurant assistant</a>.</li>
<li><a href="/work/ai-document-drafting-pipeline/">Document drafting pipeline</a> producing Word and PDF output in under 7 minutes.</li>
</ul>
<h2>Experience</h2>
<p>I currently work as an AI Media Automation Engineer at Amini Terapi (contract, remote, Dubai). Before that I built automation systems at Ethera Business LLC, including the tender monitoring platform, and at HiSkyTech Pvt Ltd, where the work covered voice booking agents, WhatsApp automation, lead qualification and RAG knowledge assistants. I studied Computer Software Engineering at the University of Sargodha and hold Coursera certifications in prompt engineering, data analysis and artificial intelligence.</p>
<h2>Tools I use</h2>
<p>n8n, Make.com, Python, Vapi, OpenAI API, Claude API, Gemini, Twilio and the WhatsApp API, REST APIs and webhooks, Apify, Google Sheets, and CRMs including HubSpot and GoHighLevel. The tool is chosen to fit the problem.</p>
<h2>Working with me</h2>
<p>Fixed-scope automation pilots start from $499, quoted to scope after a short intro call. Ongoing automation support is $20/hour. I am also open to remote AI Automation Engineer and AI Implementer roles alongside select client projects.</p>
""" + CTA + related_html([
        ("Services", "Four ways I take work off your team's plate", "/#services"),
        ("Work", "Real systems built around real business problems", "/#work"),
        ("LinkedIn", "Full profile and experience", "https://www.linkedin.com/in/mubashirqaddos"),
    ]) + "</div></div>"
    schema = [
        {"@type": "ProfilePage", "url": SITE_URL + path,
         "mainEntity": {"@id": SITE_URL + "/#person"}},
        {"@type": "Person", "@id": SITE_URL + "/#person", "name": "Mubashir Qaddos",
         "jobTitle": "AI Automation Engineer & AI Agents Developer",
         "description": "AI Automation Engineer who automates manual business work with AI agents and workflow systems, designed around the problem rather than a specific tool.",
         "url": SITE_URL + "/", "email": "mailto:mubashirqaddos700@gmail.com",
         "address": {"@type": "PostalAddress", "addressLocality": "Sargodha", "addressCountry": "PK"},
         "knowsLanguage": ["en", "ur", "pa"],
         "sameAs": ["https://www.linkedin.com/in/mubashirqaddos", "https://github.com/mubashirqaddos"]},
        breadcrumb_schema(crumbs_items),
    ]
    out = OUT / "about" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(path, "About Mubashir Qaddos — AI Automation Engineer",
                        "About Mubashir Qaddos, AI Automation Engineer in Sargodha, Pakistan, automating manual business work with AI agents and workflow systems for clients worldwide.",
                        body, schema, og_type="profile"), encoding="utf-8")
    return urls


def build_home():
    s = HOME_SRC.read_text(encoding="utf-8")
    # Extract CSS to shared file with theme support
    m = re.search(r"<style>(.*?)</style>", s, re.S)
    assert m, "style block"
    css = m.group(1)
    css = css.replace("@media (prefers-color-scheme: dark){\n  :root{",
                      ':root[data-theme="dark"]{', 1)
    css = css.replace("  }\n}\n*{", "}\n*{", 1)
    assert 'data-theme="dark"' in css
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    agent = Path(__file__).parent / "agent"
    chat_css = (agent / "chat-widget.css").read_text(encoding="utf-8")
    chat_js = (agent / "chat-widget.js").read_text(encoding="utf-8")
    (OUT / "assets" / "site.css").write_text(css + EXTRA_CSS + chat_css, encoding="utf-8")
    (OUT / "assets" / "site.js").write_text(SITE_JS + "\n" + chat_js, encoding="utf-8")
    (OUT / "api").mkdir(parents=True, exist_ok=True)
    (OUT / "api" / "chat.js").write_text(
        (agent / "api-chat.js").read_text(encoding="utf-8"), encoding="utf-8")
    s = s[:m.start()] + '<link rel="stylesheet" href="/assets/site.css">' + s[m.end():]
    # Google Search Console ownership verification (do not remove)
    gsc = '<meta name="google-site-verification" content="2wJp7ndcuQOYgaRWKPUhU0Fx8SelOCtv-nFVd29PETA">'
    if gsc not in s:
        s = s.replace('<meta name="robots"', gsc + '\n<meta name="robots"', 1)
    # Theme init before CSS paints: insert right after color-scheme meta
    anchor = '<meta name="color-scheme" content="light dark">'
    assert anchor in s
    s = s.replace(anchor, anchor + "\n" + THEME_INIT, 1)
    # Header: toggle button + About link
    s = s.replace('<button class="menu-btn" id="menuBtn"',
                  TOGGLE_BTN + '\n    <button class="menu-btn" id="menuBtn"', 1)
    s = s.replace('<a href="#experience">Experience</a>',
                  '<a href="/about/">About</a>', 1)
    # Service learn-more links
    svc_links = [
        ("clinics, detailing, restaurants, real estate and any appointment business losing calls after hours.</p></article>",
         "clinics, detailing, restaurants, real estate and any appointment business losing calls after hours.</p>"
         '<a class="learn" href="/services/ai-receptionist/">AI receptionist service →</a></article>'),
        ("agencies, coaches, SaaS and service businesses whose leads go cold waiting for a reply.</p></article>",
         "agencies, coaches, SaaS and service businesses whose leads go cold waiting for a reply.</p>"
         '<a class="learn" href="/services/lead-follow-up-automation/">Lead follow-up automation →</a></article>'),
        ("support-heavy teams answering the same questions every day.</p></article>",
         "support-heavy teams answering the same questions every day.</p>"
         '<a class="learn" href="/services/customer-support-chatbot/">Support chatbot service →</a></article>'),
        ("teams drowning in copy-paste between inboxes, sheets and CRMs.</p></article>",
         "teams drowning in copy-paste between inboxes, sheets and CRMs.</p>"
         '<a class="learn" href="/services/operations-automation/">Operations automation →</a></article>'),
    ]
    for old, new in svc_links:
        assert old in s, old[:50]
        s = s.replace(old, new, 1)
    # Project card title links + case study links
    card_map = [
        ("Maldives Tender Monitor System", "maldives-tender-monitor"),
        ("Placidway Knowledge Chatbot", "placidway-knowledge-chatbot"),
        ("Her Frequency — AI Media System", "her-frequency-ai-media-system"),
        ("Human-in-the-Loop AI Email Automation", "ai-email-automation"),
        ("AI Lead Follow-Up Agent", "ai-lead-follow-up-agent"),
        ("AI Voice Booking Agent", "ai-voice-booking-agent"),
        ("AI WhatsApp Restaurant Assistant", "whatsapp-restaurant-assistant"),
        ("AI Document Drafting Pipeline", "ai-document-drafting-pipeline"),
    ]
    for title, slug in card_map:
        old = f"<h3>{title}</h3>"
        assert old in s, title
        s = s.replace(old, f'<h3><a href="/work/{slug}/">{title}</a></h3>', 1)
    # Footer nav: add About
    s = s.replace('<a href="#work">Work</a><a href="#services">Services</a><a href="#pricing">Pricing</a>',
                  '<a href="/#work">Work</a><a href="/#services">Services</a><a href="/#guides">Guides</a><a href="/about/">About</a><a href="/#pricing">Pricing</a>', 1)
    # Scripts: keep hero preview only; shared site.js handles menu/filters/copy/counter/theme
    s = re.sub(r"\nvar grid=document\.getElementById\('workGrid'\);.*?\n</script>",
               "\n</script>", s, flags=re.S)
    # Remove inline counter script (now in site.js)
    s = re.sub(r"<script>\n\(function\(\)\{\n  // Visit counter.*?</script>\n", "", s, flags=re.S)
    assert "abacus" not in s, "counter script still inline"
    s = s.replace("</body>", '<script src="/assets/site.js" defer></script>\n</body>', 1)
    (OUT / "index.html").write_text(s, encoding="utf-8")
    print("home bytes:", len(s.encode()))


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    build_home()
    urls = build_pages()
    # Static extras
    for name in ["robots.txt", "llms.txt", "og-image.png"]:
        shutil.copy(BASE / name, OUT / name)
    logos_src = BASE / "assets" / "logos"
    if logos_src.exists():
        logos_out = OUT / "assets" / "logos"
        logos_out.mkdir(parents=True, exist_ok=True)
        for logo in sorted(logos_src.iterdir()):
            if logo.is_file():
                shutil.copy(logo, logos_out / logo.name)
    # Sitemap with every page
    entries = "".join(
        f"  <url><loc>{SITE_URL}{u}</loc><lastmod>2026-12-19</lastmod>"
        f"<changefreq>weekly</changefreq><priority>{'1.0' if u == '/' else '0.8'}</priority></url>\n"
        for u in urls)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + entries + "</urlset>\n", encoding="utf-8")
    # llms.txt: append page list
    llms = (OUT / "llms.txt").read_text(encoding="utf-8")
    llms += "\n## Pages\n" + "".join(f"- {SITE_URL}{u}\n" for u in urls)
    (OUT / "llms.txt").write_text(llms, encoding="utf-8")
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    total = 0
    for f in files:
        size = f.stat().st_size
        total += size
        print(f.relative_to(OUT), size)
    print("TOTAL", total, "files", len(files))


if __name__ == "__main__":
    main()
