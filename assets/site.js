// The one Google Script behind every form on the site. Its code is in tools/automation.gs
const API = 'https://script.google.com/macros/s/AKfycbyLGbCgt968E5LrCaVHhWiGwfveHChRk85SYnyj-pcp9hzzbsh3bi6QyQSTBkgUpFCz2A/exec';
// Paste a Cloudflare Web Analytics token here to switch on visitor counts for every page.
const CLOUDFLARE_TOKEN = '';

const $ = (s, r = document) => r.querySelector(s);
const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };

async function send(data) {
  const res = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(data) });
  const out = await res.json();
  if (out.status === 'error') throw new Error(out.message || '');
  return out;
}

// Menu
const menu = $('.menu');
if (menu) menu.addEventListener('click', () => {
  const open = $('.nav nav').classList.toggle('open');
  menu.setAttribute('aria-expanded', open); menu.textContent = open ? 'Close' : 'Menu';
});
document.querySelectorAll('.nav nav a').forEach(a => a.addEventListener('click', () => {
  if ($('.nav nav').classList.contains('open')) menu.click();
}));

// Shared form handling. onDone receives the server's answer and the values sent.
function wire(form, build, onDone) {
  if (!form) return;
  const msg = $('.msg', form), btn = $('[type=submit]', form);
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(form).entries());
    if (f.hb_hp) return; // only bots fill this
    const label = btn.textContent;
    btn.disabled = true; btn.textContent = btn.dataset.busy || 'Sending'; msg.textContent = '';
    try { onDone(await send(build(f)), f); }
    catch (err) {
      msg.className = 'msg bad';
      msg.textContent = err.message && err.message.length < 140 && !/fetch|JSON|token|network|load failed/i.test(err.message) ? err.message
        : 'That did not go through. Check your connection and try again, or message us on WhatsApp: 90194 14130.';
    }
    btn.disabled = false; btn.textContent = label;
  });
}
function finish(form, title, text, link) {
  const d = document.createElement('div');
  d.className = 'done'; d.tabIndex = -1; d.setAttribute('role', 'status');
  const h = document.createElement('h2'); h.textContent = title;
  const p = document.createElement('p'); p.textContent = text; p.style.marginTop = '16px';
  d.append(h, p);
  if (link) { const a = document.createElement('a'); a.className = 'btn gold'; a.style.marginTop = '24px'; a.href = link.href; a.textContent = link.text; d.append(a); }
  form.replaceWith(d); d.focus(); d.scrollIntoView({ block: 'center' });
}

// Newsletter
document.querySelectorAll('form.subscribe').forEach(form => wire(form, f => ({
  kind: 'subscribe', email: f.email.trim(), name: '', stage: 'Newsletter subscriber', heardFrom: 'Newsletter form'
}), () => {
  const m = $('.msg', form); m.className = 'msg'; m.textContent = 'Subscribed. The next issue will come to your inbox.'; form.reset();
}));

// Join
const join = $('#join');
if (join) {
  const T = {
    member: { n: '₹4,999', per: 'a year', go: 'Pay ₹4,999 and join', a: 'What are you building?', ph: 'For example: a cloud kitchen in HSR', note: 'You pay on Razorpay by UPI, card or netbanking. The group link comes right after.' },
    circle: { n: '₹0', per: 'for experienced founders', go: 'Apply to Circle', a: 'What have you built?', ph: 'Brand names, and how many years', note: 'Revanth reads every application. If it is a fit, the group link comes by email.' },
    vendor: { n: '₹9,999', per: 'a year', go: 'Pay ₹9,999 and join', a: 'What do you supply?', ph: 'For example: packaging, cold storage, POS', note: 'You pay on Razorpay by UPI, card or netbanking. The group link comes right after.' }
  };
  let open = false; // true once the script says Razorpay is connected
  const paint = () => {
    const t = T[join.elements.kind.value], wait = !open && join.elements.kind.value !== 'circle';
    $('#price').textContent = t.n; $('#per').textContent = t.per;
    $('[type=submit]', join).textContent = wait ? 'Save my place' : t.go;
    $('#about-l').textContent = t.a; join.elements.about.placeholder = t.ph; $('#note').textContent = wait ? 'You are not charged today. We will email your payment link when payments open.' : t.note;
    $('#promise').textContent = join.elements.kind.value === 'circle' ? 'I am happy to help when someone in the group asks about something I know.'
      : join.elements.kind.value === 'vendor' ? 'I will introduce my business once, then reply when founders ask.' : 'I will not use the group to advertise.';
  };
  const want = new URLSearchParams(location.search).get('as');
  if (T[want]) join.elements.kind.value = want;
  join.addEventListener('change', paint); paint();
  fetch(API + '?stats=1').then(r => r.json()).then(s => { open = !!s.payments; paint(); }).catch(() => {});
  wire(join, f => ({
    kind: f.kind, name: f.name.trim(), business: f.business.trim(), businessType: f.type, phone: f.phone.trim(), email: f.email.trim(),
    link: f.link.trim(), about: f.about.trim(), news: f.news ? 'yes' : '',
    // the next lines keep older versions of the Google Script able to save the row
    stage: 'Membership: ' + f.kind, instagram: f.link.trim(), goals: f.about.trim(), heardFrom: 'Website'
  }), (r, f) => {
    if (r.status === 'pay' && /^https:\/\/(rzp\.io|[a-z.]*razorpay\.com)\//.test(r.url)) { location.href = r.url; return; }
    if (r.status === 'already') return finish(join, 'You are already in', 'We have sent your group link to ' + f.email.trim() + ' again. Check spam if you cannot see it.');
    if (f.kind === 'circle') return finish(join, 'Application received', 'Revanth reads every one himself. If it is a fit, your group link will come to ' + f.email.trim() + '.');
    finish(join, 'Your place is saved', 'Nothing has been charged. Your payment link will come to ' + f.email.trim() + ' as soon as payments open.');
  });
}

// Co-founder application
const cf = $('#cofounder');
wire(cf, f => ({
  kind: 'cofounder', name: f.name, business: f.now, businessType: 'Co-founder', stage: 'Co-founder application', phone: f.phone, email: f.email,
  instagram: f.link, heardFrom: f.heardFrom || '', referralCode: '', goals: 'Hours a week: ' + f.hours + '. ' + f.story
}), () => finish(cf, 'Got it', 'I read every one of these myself. If it looks like a fit, I will message you on WhatsApp. Revanth'));

// Partner enquiry
const pf = $('#partner');
wire(pf, f => ({
  kind: 'partner', name: f.name, business: f.business, businessType: 'Partner enquiry', stage: 'Partner enquiry', phone: '', email: f.email, goals: f.message
}), () => finish(pf, 'Sent', 'We will reply to your email.'));

// Page people land on after paying
const paid = $('#paid');
if (paid) (async () => {
  const q = new URLSearchParams(location.search), ref = q.get('razorpay_payment_link_reference_id'), link = q.get('razorpay_payment_link_id');
  const say = (h, p) => { $('h1', paid).textContent = h; $('p', paid).textContent = p; };
  if (!ref || !link) return say('Looking for your group link?', 'It was emailed to you when you paid. If you cannot find it, message us on WhatsApp: 90194 14130.');
  for (let i = 0; i < 4; i++) {
    try {
      const r = await send({ kind: 'confirm', ref, link });
      if (r.status === 'paid') {
        say('You are in', r.whatsapp ? 'Payment received. Open the group below. We have emailed you the link as well.' : 'Payment received. Your group link will come to your email shortly.');
        if (r.whatsapp) { const a = $('#group'); a.href = r.whatsapp; a.hidden = false; }
        return;
      }
    } catch (e) {}
    await new Promise(r => setTimeout(r, 2500));
  }
  say('We are still confirming your payment', 'You do not need to pay again. Your group link will be emailed as soon as Razorpay confirms it, usually within a few minutes.');
})();

// How many experienced founders are in (only shown once there are 10)
const count = $('#circle-count');
if (count) fetch(API + '?stats=1').then(r => r.json()).then(s => {
  if (s.circle >= 10) { count.textContent = s.circle + ' experienced founders have joined so far.'; count.hidden = false; }
}).catch(() => {});

// Notice
if (!store.get('hb_cookie_consent')) {
  const c = document.createElement('div');
  c.className = 'cookie'; c.setAttribute('role', 'region'); c.setAttribute('aria-label', 'Privacy notice');
  c.innerHTML = 'No ad tracking on this site. <a href="/privacy.html">Privacy policy</a><br><button class="btn small">Got it</button>';
  $('button', c).onclick = () => { store.set('hb_cookie_consent', '1'); c.remove(); };
  document.body.append(c);
}
if (CLOUDFLARE_TOKEN) {
  const s = document.createElement('script');
  s.defer = true; s.src = 'https://static.cloudflareinsights.com/beacon.min.js'; s.dataset.cfBeacon = JSON.stringify({ token: CLOUDFLARE_TOKEN });
  document.head.append(s);
}
