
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
      function done(){msg.textContent='Copied \u2713';setTimeout(function(){msg.textContent=''},2500)}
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
  if(!/\.vercel\.app$/.test(location.hostname)) return;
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

// Portfolio AI agent chat widget. Injected on every page via site.js.
(function () {
  if (window.__mqChatLoaded) return;
  window.__mqChatLoaded = true;
  var MAX = 12;
  var history = [];
  var userCount = 0;
  var closed = false;
  try {
    history = JSON.parse(sessionStorage.getItem("mq_chat_history") || "[]");
    userCount = history.filter(function (m) { return m.role === "user"; }).length;
    closed = sessionStorage.getItem("mq_chat_closed") === "1";
  } catch (e) {}

  var wrap = document.createElement("div");
  wrap.className = "mq-chat";
  wrap.innerHTML =
    '<button class="mq-chat-fab" aria-label="Chat with Mubashir\'s AI assistant">' +
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>' +
    '<span>Ask about automation</span></button>' +
    '<section class="mq-chat-panel" hidden aria-label="AI assistant chat">' +
    '<header><div class="mq-chat-ava">MQ</div><div><strong>Mubashir\'s AI assistant</strong>' +
    '<small>● Online · replies instantly</small></div>' +
    '<button class="mq-chat-x" aria-label="Close chat">×</button></header>' +
    '<div class="mq-chat-msgs"></div>' +
    '<div class="mq-chat-chips">' +
    '<button>We miss customer calls</button><button>Leads are not followed up</button>' +
    '<button>WhatsApp replies are slow</button><button>Too much manual reporting</button></div>' +
    '<form class="mq-chat-form"><input type="text" maxlength="1000" placeholder="Describe your manual work problem…" aria-label="Your message">' +
    '<button type="submit" aria-label="Send">➤</button></form>' +
    '<div class="mq-chat-contact" hidden>' +
    '<a class="mq-chat-book" href="https://calendly.com/mubashirqaddos700/free-intro-call" target="_blank" rel="noopener">Book a free intro call</a>' +
    '<p class="mq-lead-title">Or send your details to Mubashir</p>' +
    '<form class="mq-lead-form">' +
    '<input name="name" maxlength="120" placeholder="Your name" aria-label="Your name" required>' +
    '<input name="email" type="email" maxlength="200" placeholder="Your email" aria-label="Your email" required>' +
    '<button type="submit">Send to Mubashir</button></form>' +
    '<p class="mq-lead-status" role="status"></p>' +
    '<a class="mq-chat-email" href="mailto:mubashirqaddos700@gmail.com">Or email him yourself</a></div>' +
    "</section>";
  document.body.appendChild(wrap);

  var fab = wrap.querySelector(".mq-chat-fab");
  var panel = wrap.querySelector(".mq-chat-panel");
  var msgs = wrap.querySelector(".mq-chat-msgs");
  var form = wrap.querySelector(".mq-chat-form");
  var input = form.querySelector("input");
  var chips = wrap.querySelector(".mq-chat-chips");
  var contact = wrap.querySelector(".mq-chat-contact");

  function esc(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function linkify(s) {
    return esc(s)
      .replace(/(calendly\.com\/mubashirqaddos700\/free-intro-call)/gi, '<a href="https://$1" target="_blank" rel="noopener">$1</a>')
      .replace(/(mubashirqaddos\.vercel\.app(\/[a-z0-9\-\/]*)?)/gi, '<a href="https://$1" target="_blank" rel="noopener">$1</a>')
      .replace(/(\/(work|services)\/[a-z0-9\-\/]+)/g, '<a href="$1">$1</a>')
      .replace(/(mubashirqaddos700@gmail\.com)/g, '<a href="mailto:$1">$1</a>')
      .replace(/\n/g, "<br>");
  }
  function addMsg(role, text) {
    var d = document.createElement("div");
    d.className = "mq-msg " + role;
    d.innerHTML = role === "assistant" ? linkify(text) : esc(text);
    msgs.appendChild(d);
    msgs.scrollTop = msgs.scrollHeight;
    return d;
  }
  function save() {
    try {
      sessionStorage.setItem("mq_chat_history", JSON.stringify(history.slice(-24)));
      sessionStorage.setItem("mq_chat_closed", closed ? "1" : "0");
    } catch (e) {}
  }
  function summary() {
    return history.filter(function (m) { return m.role === "user"; })
      .map(function (m) { return m.content; }).join(" | ").slice(0, 600);
  }
  function showLeadForm() {
    contact.hidden = false;
    var s = encodeURIComponent("Hi Mubashir, I chatted with your portfolio assistant. My problem: " + summary());
    wrap.querySelector(".mq-chat-email").href =
      "mailto:mubashirqaddos700@gmail.com?subject=" + encodeURIComponent("Automation inquiry from your portfolio") +
      "&body=" + s;
  }
  function showContact() {
    closed = true;
    chips.hidden = true;
    form.hidden = true;
    showLeadForm();
    save();
  }
  wrap.querySelector(".mq-lead-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var fd = new FormData(e.target);
    var status = wrap.querySelector(".mq-lead-status");
    var btn = e.target.querySelector("button");
    btn.disabled = true;
    status.textContent = "Sending…";
    fetch("https://api.web3forms.com/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({
        access_key: "e04af4df-13c7-431d-a7a2-d62f173253cd",
        subject: "New portfolio lead: " + fd.get("name"),
        from_name: "Portfolio AI chat agent",
        name: fd.get("name"),
        email: fd.get("email"),
        problem: summary(),
        transcript: history.map(function (m) {
          return (m.role === "user" ? "Visitor: " : "Assistant: ") + m.content;
        }).join("\n\n"),
        source: "mubashirqaddos.vercel.app AI chat agent",
      }),
    })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d && (d.success === true || d.success === "true")) {
          status.textContent = "Sent. Mubashir will reply to your email within a day.";
          e.target.hidden = true;
        } else {
          btn.disabled = false;
          status.textContent = "Could not send just now. Please email mubashirqaddos700@gmail.com directly.";
        }
      })
      .catch(function () {
        btn.disabled = false;
        status.textContent = "Could not send just now. Please email mubashirqaddos700@gmail.com directly.";
      });
  });

  function greet() {
    if (history.length) {
      history.forEach(function (m) { addMsg(m.role, m.content); });
      if (closed) showContact();
      return;
    }
    addMsg("assistant",
      "Hi, I'm Mubashir's AI assistant. Tell me what manual, repetitive work is eating your team's time, " +
      "and I'll explain the system he can build for it. What is the problem?");
  }

  var opened = false;
  fab.addEventListener("click", function () {
    panel.hidden = !panel.hidden;
    if (!panel.hidden && !opened) { opened = true; greet(); input.focus(); }
  });
  wrap.querySelector(".mq-chat-x").addEventListener("click", function () { panel.hidden = true; });
  chips.addEventListener("click", function (e) {
    if (e.target.tagName === "BUTTON") { input.value = e.target.textContent; form.requestSubmit(); }
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var text = input.value.trim();
    if (!text || closed) return;
    input.value = "";
    chips.hidden = true;
    userCount++;
    history.push({ role: "user", content: text });
    addMsg("user", text);
    save();
    var typing = addMsg("assistant", "…");
    typing.classList.add("typing");
    fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: history }),
    })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        typing.remove();
        var reply = (d && d.reply) ||
          "Book a free intro call at calendly.com/mubashirqaddos700/free-intro-call or email Mubashir at mubashirqaddos700@gmail.com.";
        history.push({ role: "assistant", content: reply });
        addMsg("assistant", reply);
        save();
        if ((d && d.closing) || userCount >= MAX) showContact();
        else if (userCount >= 2) showLeadForm();
      })
      .catch(function () {
        typing.remove();
        var reply = "Book a free intro call at calendly.com/mubashirqaddos700/free-intro-call or email Mubashir at mubashirqaddos700@gmail.com. He replies within a day.";
        history.push({ role: "assistant", content: reply });
        addMsg("assistant", reply);
        showContact();
      });
  });
})();
