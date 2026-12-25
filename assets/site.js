// The one Google Script behind every form on the site. Its code is in tools/automation.gs
const API = 'https://script.google.com/macros/s/AKfycbyLGbCgt968E5LrCaVHhWiGwfveHChRk85SYnyj-pcp9hzzbsh3bi6QyQSTBkgUpFCz2A/exec';
// Paste a Cloudflare Web Analytics token here to switch on visitor counts for every page.
const CLOUDFLARE_TOKEN = '';

const $ = (s, r = document) => r.querySelector(s);
const make = (tag, text = '', cls = '') => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
const stats = () => fetch(API + '?stats=1').then(r => r.json());

async function send(data) {
  const res = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify(data) });
  const out = await res.json();
  if (out.status === 'error') throw new Error(out.message || '');
  return out;
}

// ---------- forms ----------
// Shared handling. build() turns the fields into what the script expects, onDone gets the script's answer and the fields.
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
function finish(form, title, text) {
  const d = make('div', '', form.className + ' done');
  d.tabIndex = -1; d.setAttribute('role', 'status');
  d.append(make('h2', title), make('p', text));
  form.replaceWith(d); d.focus({ preventScroll: true }); d.scrollIntoView({ block: 'center' });
}

document.querySelectorAll('form.subscribe').forEach(form => wire(form, f => ({
  kind: 'subscribe', email: f.email.trim(), name: '', stage: 'Newsletter subscriber', heardFrom: 'Newsletter form'
}), () => {
  const m = $('.msg', form); m.className = 'msg'; m.textContent = 'Subscribed. The next issue will come to your inbox.'; form.reset();
}));

const join = $('#join');
if (join) {
  const PAID = ['Pay on Razorpay by UPI, card or netbanking. It shows our company name, Scoops N Swirls Ice Cream LLP.', 'The group link comes to your email straight away.', 'Say who you are, what you are building and the one thing you are stuck on.'];
  const T = {
    member: { go: 'Pay ₹4,999 and join', about: 'What are you building?', hint: 'Like a cloud kitchen in HSR', promise: 'I will not use the group to advertise.', steps: PAID },
    circle: { go: 'Apply to Circle', about: 'What have you built?', hint: 'Brand names, and how many years', promise: 'I am happy to help when someone in the group asks about something I know.', link: 'Instagram or website',
      steps: ['Revanth reads your application himself.', 'If it is a fit, the group link comes to your email.', 'Say who you are and what people can ask you about.'] },
    vendor: { go: 'Pay ₹9,999 and join', about: 'What do you supply?', hint: 'Packaging, cold storage, POS', promise: 'I will introduce my business once, then reply when founders ask.', link: 'Website or catalogue (optional)',
      steps: [PAID[0], PAID[1], 'Introduce your business once: what you supply, your minimum order and the areas you cover.'] }
  };
  const LATER = ['We save your place. You are not charged today.', 'Your payment link comes by email when payments open.', 'Pay, and the group link follows straight away.'];
  let open = false; // true once the script says Razorpay is connected
  const paint = () => {
    const kind = join.elements.kind.value, t = T[kind], free = kind === 'circle', wait = !open && !free;
    $('[type=submit]', join).textContent = wait ? 'Save my place' : t.go;
    $('#about-l').textContent = t.about; join.elements.about.placeholder = t.hint; $('#promise').textContent = t.promise;
    $('#link-f').hidden = !t.link; if (t.link) $('#link-f span').textContent = t.link; join.elements.link.required = free;
    $('#steps').replaceChildren(...(wait ? LATER : t.steps).map(s => make('li', s)));
    $('#term').textContent = free ? 'Free, and it stays free.' : 'One year. It never renews by itself.'; $('#back').hidden = free;
  };
  const want = new URLSearchParams(location.search).get('as');
  if (T[want]) join.elements.kind.value = want;
  join.addEventListener('change', paint); paint();
  stats().then(s => { open = !!s.payments; paint(); }).catch(() => {});
  wire(join, f => ({
    kind: f.kind, name: f.name.trim(), business: f.business.trim(), businessType: '', phone: f.phone.trim(), email: f.email.trim(),
    link: f.link.trim(), about: f.about.trim(), news: f.news ? 'yes' : '', show: f.show ? 'yes' : '',
    // the next line keeps older versions of the Google Script able to save the row
    stage: 'Membership: ' + f.kind, instagram: f.link.trim(), goals: f.about.trim(), heardFrom: 'Website'
  }), (r, f) => {
    const mail = f.email.trim();
    if (r.status === 'pay' && /^https:\/\/(rzp\.io|[a-z.]*razorpay\.com)\//.test(r.url)) { location.href = r.url; return; }
    if (r.status === 'already') return finish(join, 'You are already in', `We have sent your group link to ${mail} again. Check spam if you cannot see it.`);
    if (f.kind === 'circle') return finish(join, 'Application received', `Revanth reads every one himself. If it is a fit, your group link will come to ${mail}.`);
    finish(join, 'Your place is saved', `Nothing has been charged. Your payment link will come to ${mail} as soon as payments open.`);
  });
}

const cf = $('#cofounder');
wire(cf, f => ({
  kind: 'cofounder', name: f.name, business: f.now, businessType: 'Co-founder', stage: 'Co-founder application', phone: f.phone, email: f.email,
  instagram: f.link, heardFrom: f.heardFrom || '', referralCode: '', goals: 'Hours a week: ' + f.hours + '. ' + f.story
}), () => finish(cf, 'Got it', 'I read every one of these myself. If it looks like a fit, I will message you on WhatsApp. Revanth'));

const pf = $('#partner');
wire(pf, f => ({
  kind: 'partner', name: f.name, business: f.business, businessType: 'Partner enquiry', stage: 'Partner enquiry', phone: '', email: f.email, goals: f.message
}), () => finish(pf, 'Sent', 'We will reply to your email.'));

const qf = $('#question');
wire(qf, f => ({
  kind: 'question', name: '', business: '', businessType: 'Question', stage: 'Question', phone: '', email: f.email.trim(), goals: f.question.trim(), heardFrom: 'Answers page'
}), (r, f) => finish(qf, 'Sent', `If we write an answer, it will come to ${f.email.trim()}.`));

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

// ---------- members who asked to be shown (appears by itself once there are eight) ----------
const wall = $('#people');
if (wall) addEventListener('load', () => setTimeout(() => stats().then(({ people = [] }) => {
  if (people.length < 8) return;
  $('.people', wall).append(...people.slice(0, 40).map(p => { const li = make('li'); li.append(make('b', p.business || p.name), make('small', p.business ? p.name : '')); return li; }));
  wall.hidden = false;
}).catch(() => {}), 600));

// ---------- search ----------
const ask = $('.ask');
if (ask) {
  const SKIP = new Set('a an and are as at be by can could do does for from get got have how i if in is it me my much need of on one or our should so take than that the their them they this to up us use want was we what when where which who why will with would you your there about any'.split(' '));
  const words = s => (s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9.]+/g) || []).map(w => w.replace(/^\.+|\.+$/g, '')).filter(w => w && !SKIP.has(w))
    .map(w => w.replace(/^licens/, 'licenc').replace(/ies$/, 'y').replace(/([^s])s$/, '$1'));
  const near = (a, b) => { // one letter wrong, missing, extra or swapped
    if (a.length < 5 || Math.abs(a.length - b.length) > 1) return false;
    let i = 0; while (i < a.length && a[i] === b[i]) i++;
    const x = a.slice(i), y = b.slice(i);
    return x.slice(1) === y.slice(1) || x === y.slice(1) || x.slice(1) === y || (x[0] === y[1] && x[1] === y[0] && x.slice(2) === y.slice(2));
  };
  const PAGES = [['Join the group', 'Founders ₹4,999 a year, Circle free, vendors ₹9,999 a year.', '/join.html', 'join membership member price cost fee whatsapp group sign circle vendor pay', 1],
    ['Cancellations and refunds', 'You can ask for a refund within 7 days. See the conditions.', '/refunds.html', 'refund cancel cancellation money back', 1],
    ['Contact us', 'WhatsApp, phone and email.', '/contact.html', 'contact phone number email whatsapp call reach', 1],
    ['I am looking for a co-founder', 'One person in Bengaluru, 20 hours a week or more.', '/cofounder.html', 'cofounder co founder partner job hiring work with revanth', 0],
    ['Partner with us', 'Sponsor the newsletter, offer members a deal or lend a room.', '/partners.html', 'sponsor advertise brand deal event venue collaborate partner', 0]];
  let index;
  const load = () => index = index || fetch('/search.json').then(r => r.json()).then(all => all.concat(PAGES).map(([title, note, url, more, answer]) => ({
    title, note, url, answer, bag: [...words(title).map(w => [w, 5]), ...words(more).map(w => [w, 4]), ...words(note).map(w => [w, 2])] })));
  const search = async q => {
    const want = [...new Set(words(q))], all = await load();
    if (!want.length) return [];
    return all.map(d => {
      let hits = 0;
      const n = want.reduce((sum, w) => {
        const best = Math.max(0, ...d.bag.map(([t, worth]) => t === w ? worth : w.length > 2 && t.startsWith(w) ? worth * .8 : near(w, t) ? worth * .6 : 0));
        if (best) hits++;
        return sum + best;
      }, 0);
      return { d, hits, n: n * (hits / want.length) * (d.answer ? 1.5 : 1) };
    }).filter(x => x.n >= 1.2 && x.hits >= want.length / 2).sort((a, b) => b.n - a.n).map(x => x.d);
  };
  const row = d => { const a = make('a'); a.href = d.url; a.append(make('b', d.title), make('span', d.note)); return a; };

  const field = $('input', ask), found = $('.found', ask), results = $('.results'), count = ask.appendChild(make('p', '', 'count')), table = ask.closest('.table');
  count.setAttribute('role', 'status');
  let turn = 0;
  const show = async () => {
    const q = field.value.trim(), mine = ++turn;
    if (q.length < 2) { close(); if (results) results.hidden = true; return; }
    let hits; try { hits = await search(q); } catch (e) { return; }
    if (mine !== turn) return; // they kept typing
    count.textContent = hits.length ? `${hits.length} results` : 'No results';
    if (results) {
      $('h2', results).textContent = hits.length ? `What we have on “${q}”` : `Nothing on “${q}” yet`;
      $('ul', results).replaceChildren(...hits.slice(0, 8).map(d => { const li = make('li'); li.append(row(d)); return li; }));
      results.hidden = false;
      const box = $('#question [name=question]'); if (box && !box.dataset.typed) box.value = q;
    } else {
      const more = row(hits.length ? { title: 'Not what you meant?', note: 'Ask the people who have done it. ₹4,999 a year.', url: '/join.html?as=member' }
        : { title: 'We have not written about that yet', note: 'Send it to us, or join and ask people who have done it.', url: '/answers/?q=' + encodeURIComponent(q) + '#send' });
      more.className = 'more';
      found.replaceChildren(...hits.slice(0, 4).map(row), more); found.hidden = false; if (table) table.classList.add('asking');
    }
  };
  const close = () => { turn++; found.hidden = true; if (table) table.classList.remove('asking'); };
  field.addEventListener('focus', () => { load().catch(() => { index = null; }); if (!results && field.value.trim()) show(); });
  field.addEventListener('input', show);
  document.querySelectorAll('.chips button').forEach(b => b.addEventListener('click', () => { field.value = b.textContent; field.focus({ preventScroll: true }); show(); }));
  if (results) { // the Answers page shows matches on the page itself
    $('form', ask).addEventListener('submit', async e => { e.preventDefault(); history.replaceState(null, '', '?q=' + encodeURIComponent(field.value.trim())); await show(); if (!results.hidden) { field.blur(); results.scrollIntoView({ block: 'start' }); } });
    const box = $('#question [name=question]'); if (box) box.addEventListener('input', () => { box.dataset.typed = '1'; });
    const q = new URLSearchParams(location.search).get('q');
    if (q) { field.value = q.slice(0, 200); show().then(() => { if (location.hash === '#send') $('#send').scrollIntoView(); }); }
  } else {
    document.addEventListener('click', e => { if (!ask.contains(e.target) && !e.target.closest('.chips')) close(); });
    ask.addEventListener('focusout', e => { if (e.relatedTarget && !ask.contains(e.relatedTarget) && !e.relatedTarget.closest('.chips')) close(); });
    ask.addEventListener('keydown', e => {
      if (e.key === 'Escape') { field.focus(); close(); }
      if (found.hidden || !/^Arrow(Up|Down)$/.test(e.key)) return;
      e.preventDefault();
      const all = [field, ...found.querySelectorAll('a')], at = all.indexOf(document.activeElement);
      all[(at + (e.key === 'ArrowDown' ? 1 : all.length - 1)) % all.length].focus();
    });
  }
}

// ---------- sums on the answer pages ----------
const rs = n => '₹' + Math.round(n).toLocaleString('en-IN');
const SUM = {
  take({ order, rate, off }) {
    const bill = Math.max(0, order - off), cut = bill * rate / 100, fee = bill * .02, gst = (cut + fee) * .18, keep = bill - cut - fee - gst;
    return [`You keep ${rs(keep)}`, `${Math.round(keep / order * 100)}% of the menu price. The app takes ${rs(cut)} commission, ${rs(fee)} payment fee and ${rs(gst)} GST${off ? `, and you gave ${rs(off)} off` : ''}.`];
  },
  rent({ rent, bill }) {
    const sales = rent / .12;
    return [`You need ${rs(sales)} a month`, `That is about ${Math.ceil(sales / 30 / bill).toLocaleString('en-IN')} bills a day, every day, to keep rent at 12% of sales.`];
  }
};
document.querySelectorAll('.calc').forEach(form => {
  form.addEventListener('submit', e => e.preventDefault());
  form.addEventListener('input', () => {
    const v = Object.fromEntries([...new FormData(form)].map(([k, x]) => [k, x === '' && k !== 'off' ? NaN : Number(x)]));
    if (!form.checkValidity() || Object.values(v).some(n => !isFinite(n))) return;
    const [big, rest] = SUM[form.dataset.calc](v);
    $('output', form).replaceChildren(make('b', big), rest);
  });
});

document.querySelectorAll('.copy').forEach(b => b.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(location.href.split(/[?#]/)[0]); b.textContent = 'Link copied'; } catch (e) { b.textContent = 'Copy it from the address bar'; }
  setTimeout(() => { b.textContent = 'Copy link'; }, 2500);
}));

if (CLOUDFLARE_TOKEN) {
  const s = make('script');
  s.defer = true; s.src = 'https://static.cloudflareinsights.com/beacon.min.js'; s.dataset.cfBeacon = JSON.stringify({ token: CLOUDFLARE_TOKEN });
  document.head.append(s);
}
