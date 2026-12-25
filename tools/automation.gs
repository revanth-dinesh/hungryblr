/**
 * HUNGRYBLR automation. One script behind every form on hungryblr.in.
 *
 * What it does without you:
 *   Founder or Vendor joins  -> makes a Razorpay link, checks the payment, emails the group link, records the member
 *   Circle application       -> emails you an Approve / Decline page; on approve, emails them the group link
 *   Newsletter sign-up       -> saves them; emails every subscriber when a new issue goes up on the site
 *   Question from the Answers page -> saves it and emails you
 *   Members who tick "show my name" -> appear on the home page by themselves once there are eight of them
 *   Co-founder / partner     -> saves it, emails you, sends them a short reply
 *   14 days before a year ends -> emails a renewal link. When it ends, tells you who to remove from WhatsApp
 *   Every Monday             -> emails you a short summary
 *
 * SETUP: see tools/SETUP.md
 */
var SITE = 'https://hungryblr.in';
var EXEC = 'https://script.google.com/macros/s/AKfycbyLGbCgt968E5LrCaVHhWiGwfveHChRk85SYnyj-pcp9hzzbsh3bi6QyQSTBkgUpFCz2A/exec';
var OWNER = 'hungryblr1@gmail.com';
var HELP = 'WhatsApp 90194 14130';
var PRICE = { member: 4999, vendor: 9999 };
var LABEL = { member: 'Founder', vendor: 'Vendor', circle: 'Circle' };
var COLS = {
  Members: ['Id', 'Added', 'Type', 'Status', 'Name', 'Business', 'Business type', 'Phone', 'Email', 'Link', 'About', 'Newsletter', 'Joined', 'Ends', 'Ref', 'Razorpay link id', 'Payment link', 'Link state', 'Payment id', 'Reminded', 'Show on site'],
  Subscribers: ['Email', 'Added', 'Status', 'Last issue sent'],
  Enquiries: ['Added', 'Type', 'Name', 'Business', 'Phone', 'Email', 'Link', 'Heard from', 'Message']
};

// ---------- menu and setup ----------
function onOpen() {
  SpreadsheetApp.getUi().createMenu('HUNGRYBLR')
    .addItem('1. Set up', 'setUp')
    .addItem('2. Email payment links to people waiting', 'emailWaiting')
    .addItem('Send me the summary now', 'summary')
    .addToUi();
}

function setUp() {
  var ui = SpreadsheetApp.getUi(), p = props_(), skip = false;
  p.setProperty('SHEET', SpreadsheetApp.getActiveSpreadsheet().getId());
  if (!p.getProperty('SECRET')) p.setProperty('SECRET', Utilities.getUuid() + Utilities.getUuid());
  [['WHATSAPP_LINK', 'New WhatsApp group invite link'],
   ['RAZORPAY_KEY_ID', 'Razorpay Key Id (starts with rzp_live_)'],
   ['RAZORPAY_KEY_SECRET', 'Razorpay Key Secret']].forEach(function (q) {
    if (skip) return;
    var a = ui.prompt(q[1], p.getProperty(q[0]) ? 'Already saved. Leave empty to keep it.' : 'Paste it here. Leave empty to add it later.', ui.ButtonSet.OK);
    var v = a.getResponseText().trim();
    if (v && q[0] === 'RAZORPAY_KEY_ID' && !/^rzp_live_/.test(v)) {
      ui.alert('That key was not saved', 'It has to start with rzp_live_. With a test key nobody really pays, and anyone could get into the group with a fake card. Razorpay gives you live keys once it approves hungryblr.in.', ui.ButtonSet.OK);
      skip = true; return;
    }
    if (v) p.setProperty(q[0], v);
  });
  Object.keys(COLS).forEach(tab_);
  bringIn_();
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('everyTenMinutes').timeBased().everyMinutes(10).create();
  ScriptApp.newTrigger('daily').timeBased().everyDays(1).atHour(9).inTimezone('Asia/Kolkata').create();
  var pay = 'Payments are off until you add both Razorpay keys.';
  if (paymentsOn_()) {
    try { razorpay_('get', 'payment_links?count=1'); pay = 'Razorpay is connected.'; }
    catch (e) { pay = 'Razorpay refused the keys. Check them and run Set up again.'; }
  }
  ui.alert('Set up is done', pay + '\n' + (p.getProperty('WHATSAPP_LINK') ? 'Group link saved.' : 'No WhatsApp link yet, so nobody can be let in.') + '\nEmails go out from ' + (canSendAsOwner_() ? OWNER : Session.getEffectiveUser().getEmail() + '. To use ' + OWNER + ', add it in Gmail settings, Accounts, Send mail as') + '.', ui.ButtonSet.OK);
}

// Copies people already in the old Responses tab: newsletter emails, and anyone who joined from the new site before set up.
function bringIn_() {
  var old = book_().getSheetByName('Responses');
  if (!old || props_().getProperty('BROUGHT_IN')) return;
  old.getDataRange().getValues().slice(1).forEach(function (r) {
    var stage = String(r[4]), email = clean_(r[6]).toLowerCase(), m = stage.match(/^Membership: (member|vendor|circle)$/);
    if (!okEmail_(email)) return;
    if (m) {
      if (!find_('Members', function (x) { return x.Email === email && x.Type === LABEL[m[1]]; }))
        add_('Members', { Id: id_(), Added: r[0], Type: LABEL[m[1]], Status: m[1] === 'circle' ? 'To review' : 'Waiting', Name: r[1], Business: r[2], 'Business type': r[3], Phone: r[5], Email: email, Link: r[7], About: r[10] });
    } else if (!/co-founder|partner|question/i.test(stage + r[3])) subscribe_(email);
  });
  props_().setProperty('BROUGHT_IN', 'yes');
  rows_('Members').forEach(function (m) { if (m.Status === 'To review') askReview_(m); });
}

// ---------- requests from the website ----------
function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents), kind = String(d.kind || '');
    if (kind === 'confirm') return json_(confirm_(clean_(d.ref), clean_(d.link)));
    d.email = clean_(d.email).toLowerCase();
    if (!okEmail_(d.email)) throw new Error('Please check your email address.');
    slowDown_(d.email);
    if (kind === 'member' || kind === 'vendor' || kind === 'circle') return json_(join_(kind, d));
    if (kind === 'subscribe') { subscribe_(d.email); return json_({ status: 'success' }); }
    if (kind === 'cofounder' || kind === 'partner' || kind === 'question') return json_(enquiry_(kind, d));
    throw new Error('Unknown form.');
  } catch (err) {
    return json_({ status: 'error', message: err.message });
  }
}

function doGet(e) {
  var q = (e && e.parameter) || {};
  if (q.review && q.t === sign_(q.review)) return reviewPage_(q.review, q.t);
  if (q.unsub && q.t === sign_(q.unsub)) return unsubPage_(q.unsub, q.t);
  if (q.stats) {
    var active = rows_('Members').filter(function (m) { return m.Status === 'Active'; });
    var shown = active.filter(function (m) { return m['Show on site'] === 'Yes'; }).reverse().slice(0, 60).map(function (m) { // only people who ticked the box, and only these two details
      return { name: String(m.Name), business: /^\W*(not yet|none|no|na|nil)?\W*$/i.test(m.Business) ? '' : String(m.Business) };
    });
    return json_({ payments: paymentsOn_(), members: active.length, circle: active.filter(function (m) { return m.Type === 'Circle'; }).length, people: shown });
  }
  return json_({ status: 'ok' });
}

function join_(kind, d) {
  if (!clean_(d.name) || !clean_(d.phone)) throw new Error('Please add your name and WhatsApp number.');
  return locked_(function () {
    var type = LABEL[kind], m = find_('Members', function (x) { return x.Email === d.email && x.Type === type; });
    if (d.news === 'yes') subscribe_(d.email);
    if (m && m.Status === 'Active') { welcome_(m); return { status: 'already' }; }
    var v = { Name: clean_(d.name), Business: clean_(d.business), 'Business type': clean_(d.businessType), Phone: clean_(d.phone), Link: clean_(d.link), About: clean_(d.about), 'Show on site': d.show === 'yes' ? 'Yes' : '' };
    if (!m) { v.Id = id_(); v.Added = new Date(); v.Type = type; v.Email = d.email; v.Status = kind === 'circle' ? 'To review' : 'Waiting'; m = add_('Members', v); }
    else {
      if (m.Status === 'Expired' || m.Status === 'Declined') v.Status = kind === 'circle' ? 'To review' : 'Waiting';
      m = set_(m, v);
    }
    if (kind === 'circle') { askReview_(m); return { status: 'review' }; }
    if (!paymentsOn_()) {
      mail_(OWNER, 'Wants to join: ' + m.Name + ' (' + type + ')', [m.Name + ', ' + m.Business, m.Phone, m.Email, m.About, '', 'Payments are not on yet, so nobody has been charged. Until then you can send them a payment link from the Razorpay dashboard.'].join('\n'), m.Email);
      return { status: 'waitlist' };
    }
    return { status: 'pay', url: payLink_(m) };
  });
}

function enquiry_(kind, d) {
  var type = { cofounder: 'Co-founder', partner: 'Partner', question: 'Question' }[kind];
  add_('Enquiries', { Added: new Date(), Type: type, Name: clean_(d.name), Business: clean_(d.business), Phone: clean_(d.phone), Email: d.email, Link: clean_(d.instagram), 'Heard from': clean_(d.heardFrom), Message: clean_(d.goals) });
  if (kind === 'question') { mail_(OWNER, 'Question from the website', clean_(d.goals) + '\n\nFrom ' + d.email + '. Reply to this email to answer them.', d.email); return { status: 'success' }; }
  mail_(OWNER, (kind === 'cofounder' ? 'Co-founder application: ' : 'Partner enquiry: ') + clean_(d.name), [clean_(d.name) + ', ' + clean_(d.business), clean_(d.phone), d.email, clean_(d.instagram), '', clean_(d.goals)].join('\n'), d.email);
  mail_(d.email, kind === 'cofounder' ? 'Got your co-founder application' : 'Got your message', hi_(d.name) + (kind === 'cofounder'
    ? 'Thanks for writing in. I read every application myself. If it looks like a fit, I will message you on WhatsApp.'
    : 'Thanks for getting in touch with HUNGRYBLR. I will read it and reply to this email.') + '\n\nRevanth');
  return { status: 'success' };
}

// ---------- payments ----------
function payLink_(m) {
  if (m['Link state'] === 'open' && m['Payment link']) {
    var old = razorpay_('get', 'payment_links/' + m['Razorpay link id']);
    if (old.status === 'created') return m['Payment link'];
    if (old.status === 'paid') { activate_(m, old); return SITE + '/welcome.html?razorpay_payment_link_reference_id=' + m.Ref + '&razorpay_payment_link_id=' + old.id; }
  }
  var kind = m.Type === 'Vendor' ? 'vendor' : 'member', ref = m.Id + '-' + Utilities.getUuid().slice(0, 8);
  var body = {
    amount: PRICE[kind] * 100, currency: 'INR', accept_partial: false, reference_id: ref,
    description: 'HUNGRYBLR ' + m.Type + ' membership, 1 year',
    customer: { name: String(m.Name), email: m.Email }, notify: { sms: false, email: false }, reminder_enable: false,
    expire_by: Math.floor(Date.now() / 1000) + 30 * 86400, callback_url: SITE + '/welcome.html', callback_method: 'get'
  };
  var digits = String(m.Phone).replace(/\D/g, '');
  if (digits.length === 10) digits = '91' + digits;
  if (digits.length >= 11 && digits.length <= 13) body.customer.contact = '+' + digits;
  var link = razorpay_('post', 'payment_links', body);
  set_(m, { Ref: ref, 'Razorpay link id': link.id, 'Payment link': link.short_url, 'Link state': 'open' });
  return link.short_url;
}

// Never trusts the browser: always asks Razorpay whether the link was really paid.
function confirm_(ref, linkId) {
  return locked_(function () {
    var m = ref && find_('Members', function (x) { return x.Ref === ref && x['Razorpay link id'] === linkId; });
    if (!m) return { status: 'unknown' };
    if (m['Link state'] === 'open') m = check_(m);
    return m['Link state'] === 'paid' ? { status: 'paid', whatsapp: props_().getProperty('WHATSAPP_LINK') || '' } : { status: 'pending' };
  });
}

function check_(m) {
  var link = razorpay_('get', 'payment_links/' + encodeURIComponent(m['Razorpay link id']));
  if (link.status === 'paid') return activate_(m, link);
  if (link.status === 'expired' || link.status === 'cancelled') return set_(m, { 'Link state': 'closed' });
  return m;
}

function activate_(m, link) {
  var due = PRICE[m.Type === 'Vendor' ? 'vendor' : 'member'] * 100;
  if (link && (link.reference_id !== m.Ref || Number(link.amount_paid) < due)) return m;
  var renewing = m.Status === 'Active' && m.Ends, from = renewing && new Date(m.Ends) > new Date() ? new Date(m.Ends) : new Date();
  var v = { Status: 'Active', Joined: m.Joined || new Date(), Reminded: '' };
  if (link) {
    var ends = new Date(from); ends.setFullYear(ends.getFullYear() + 1);
    v.Ends = ends; v['Link state'] = 'paid'; v['Payment id'] = link.payments && link.payments[0] ? link.payments[0].payment_id : '';
  }
  m = set_(m, v);
  if (renewing) mail_(m.Email, 'Your HUNGRYBLR membership is renewed', hi_(m.Name) + 'Thank you. Your membership now runs until ' + day_(m.Ends) + '. You do not need to do anything else.\n\nRevanth');
  else welcome_(m);
  mail_(OWNER, (renewing ? 'Renewed: ' : 'New member: ') + m.Name + ' (' + m.Type + ')', [m.Name + ', ' + m.Business, m.Phone, m.Email, m.About].join('\n'), m.Email);
  return m;
}

function welcome_(m) {
  var link = props_().getProperty('WHATSAPP_LINK');
  if (!link) { mail_(OWNER, 'Action needed: no WhatsApp link saved', m.Name + ' (' + m.Email + ') should be let in, but no group link is saved. Open the sheet, choose HUNGRYBLR, then Set up. Then send them the link.'); return; }
  var first = m.Type === 'Vendor' ? 'Start by introducing your business once: what you supply, minimum order and areas you cover. After that, reply when founders ask.'
    : m.Type === 'Circle' ? 'Start by saying who you are and what people can ask you about. When someone asks something you know, a two-line answer is plenty.'
    : 'Start by saying who you are, what you are building and the one thing you are stuck on this week.';
  mail_(m.Email, 'You are in: your HUNGRYBLR group link', hi_(m.Name) + 'Welcome to HUNGRYBLR. Here is your link to the WhatsApp group:\n' + link + '\n\nPlease keep it to yourself. It is for members only.\n\n' + first +
    (m.Ends ? '\n\nYour membership runs until ' + day_(m.Ends) + '. It does not renew by itself.' : '') + '\n\nIf anything is not working, reply here or message me on ' + HELP + '.\n\nRevanth');
}

function emailWaiting() {
  if (!paymentsOn_()) return SpreadsheetApp.getUi().alert('Add your Razorpay keys first: HUNGRYBLR, then Set up.');
  var n = 0;
  rows_('Members').forEach(function (m) {
    if (m.Status !== 'Waiting' || m.Reminded || MailApp.getRemainingDailyQuota() < 10) return;
    var url = payLink_(m);
    mail_(m.Email, 'Your HUNGRYBLR place is ready', hi_(m.Name) + 'You asked to join HUNGRYBLR as a ' + m.Type.toLowerCase() + '. You can pay here and your group link will arrive straight away:\n' + url + '\n\nIt is ₹' + (m.Type === 'Vendor' ? '9,999' : '4,999') + ' for a year.\n\nRevanth');
    set_(m, { Reminded: new Date() }); n++;
  });
  SpreadsheetApp.getUi().alert(n + ' payment ' + (n === 1 ? 'link' : 'links') + ' sent.');
}

// ---------- Circle approval ----------
function askReview_(m) {
  mail_(OWNER, 'Circle application: ' + m.Name, [m.Name + ', ' + m.Business, m.About, m.Link, m.Phone, m.Email, '', 'Approve or decline:', EXEC + '?review=' + m.Id + '&t=' + sign_(m.Id)].join('\n'), m.Email);
}
function reviewPage_(id, t) {
  var m = find_('Members', function (x) { return x.Id === id; });
  if (!m) return html_('<h1>Not found</h1>');
  var done = m.Status !== 'To review';
  return html_('<h1>' + esc_(m.Name) + '</h1><p>' + [m.Business, m.About, m.Link, m.Phone, m.Email].map(esc_).join('<br>') + '</p>' +
    (done ? '<p><b>' + esc_(m.Status) + '</b></p>' : '<p id="b"><button onclick="go(\'yes\')">Approve and send group link</button> <button class="no" onclick="go(\'no\')">Decline</button></p>') +
    '<script>function go(a){var b=document.getElementById("b");b.textContent="Saving";google.script.run.withSuccessHandler(function(r){b.textContent=r}).withFailureHandler(function(){b.textContent="That did not work. Reload and try again."}).decide(' + JSON.stringify(id) + ',' + JSON.stringify(t) + ',a)}</script>');
}
function decide(id, t, answer) {
  if (t !== sign_(id)) return 'Not allowed.';
  return locked_(function () {
    var m = find_('Members', function (x) { return x.Id === id; });
    if (!m || m.Status !== 'To review') return 'Already decided.';
    if (answer === 'yes') { m = set_(m, { Status: 'Active', Joined: new Date() }); welcome_(m); return 'Approved. The group link has been emailed.'; }
    set_(m, { Status: 'Declined' });
    mail_(m.Email, 'Your Circle application', hi_(m.Name) + 'Thank you for applying to Circle. We are keeping it to people with a longer track record for now, so this one is a no.\n\nYou would still be welcome as a founder member. It is ₹4,999 a year and it is the same group:\n' + SITE + '/join.html?as=member\n\nRevanth');
    return 'Declined. They have been told politely and offered the founder membership.';
  });
}

// ---------- timed jobs ----------
function everyTenMinutes() { // catches anyone who paid but closed the page
  if (!paymentsOn_()) return;
  var since = Date.now() - 31 * 86400000, hour = new Date().getMinutes() < 10;
  rows_('Members').forEach(function (x) {
    if (x['Link state'] !== 'open' || new Date(x.Added) < since && !hour) return;
    try { locked_(function () { var m = find_('Members', function (y) { return y.Id === x.Id; }); if (m['Link state'] === 'open') check_(m); }); } catch (e) { console.error(e); }
  });
}

function daily() {
  [renewals_, newsletter_, function () { if (Utilities.formatDate(new Date(), 'Asia/Kolkata', 'u') === '1') summary(); }]
    .forEach(function (f) { try { f(); } catch (e) { console.error(e); mail_(OWNER, 'HUNGRYBLR automation problem', String(e)); } });
}

function renewals_() {
  rows_('Members').forEach(function (m) {
    if (m.Status !== 'Active' || !m.Ends) return;
    var left = (new Date(m.Ends) - new Date()) / 86400000;
    if (left < 0) {
      set_(m, { Status: 'Expired' });
      mail_(OWNER, 'Remove from the group: ' + m.Name, m.Name + ' (' + m.Phone + ') did not renew. Please remove them from the WhatsApp group.');
    } else if (left <= 14 && !m.Reminded && paymentsOn_()) {
      var url = payLink_(set_(m, { 'Link state': '' }));
      set_(m, { Reminded: new Date() });
      mail_(m.Email, 'Your HUNGRYBLR membership ends on ' + day_(m.Ends), hi_(m.Name) + 'Your year ends on ' + day_(m.Ends) + '. If you want to stay in the group, renew here:\n' + url + '\n\nIf it has not been useful, I would like to know why. Just reply.\n\nRevanth');
    }
  });
}

function newsletter_() {
  var p = props_(), now = JSON.parse(UrlFetchApp.fetch(SITE + '/latest.json?x=' + Date.now()).getContentText());
  if (!p.getProperty('ISSUE')) p.setProperty('ISSUE', String(now.number)); // first run: never send old issues
  if (now.number > Number(p.getProperty('ISSUE'))) p.setProperty('ISSUE', String(now.number));
  rows_('Subscribers').forEach(function (s) {
    if (s.Status !== 'On') return;
    if (s['Last issue sent'] === '') { set_(s, { 'Last issue sent': now.number }); return; }
    if (Number(s['Last issue sent']) >= now.number || MailApp.getRemainingDailyQuota() < 20) return; // the rest go out tomorrow
    mail_(s.Email, now.title, now.summary + '\n\nRead issue ' + now.number + ':\n' + now.url + '\n\nRevanth, HUNGRYBLR\n\nUnsubscribe: ' + EXEC + '?unsub=' + encodeURIComponent(s.Email) + '&t=' + sign_(s.Email));
    set_(s, { 'Last issue sent': now.number });
  });
}

function summary() {
  var ms = rows_('Members'), week = Date.now() - 7 * 86400000;
  var n = function (f) { return ms.filter(f).length; };
  mail_(OWNER, 'HUNGRYBLR this week', [
    'New members: ' + n(function (m) { return m.Status === 'Active' && new Date(m.Joined) > week; }),
    'Founders: ' + n(function (m) { return m.Status === 'Active' && m.Type === 'Founder'; }),
    'Circle: ' + n(function (m) { return m.Status === 'Active' && m.Type === 'Circle'; }),
    'Vendors: ' + n(function (m) { return m.Status === 'Active' && m.Type === 'Vendor'; }),
    'Started joining but have not paid: ' + n(function (m) { return m.Status === 'Waiting'; }),
    'Circle applications waiting for you: ' + n(function (m) { return m.Status === 'To review'; }),
    'Newsletter subscribers: ' + rows_('Subscribers').filter(function (s) { return s.Status === 'On'; }).length].join('\n'));
}

// ---------- newsletter list ----------
function subscribe_(email) {
  var s = find_('Subscribers', function (x) { return x.Email === email; });
  if (s) { if (s.Status !== 'On') set_(s, { Status: 'On', 'Last issue sent': props_().getProperty('ISSUE') || '' }); return; }
  add_('Subscribers', { Email: email, Added: new Date(), Status: 'On', 'Last issue sent': props_().getProperty('ISSUE') || '' });
}
function unsubPage_(email, t) {
  return html_('<h1>Stop the newsletter?</h1><p>' + esc_(email) + '</p><p id="b"><button onclick="go()">Unsubscribe</button></p><script>function go(){var b=document.getElementById("b");b.textContent="Saving";google.script.run.withSuccessHandler(function(r){b.textContent=r}).unsubscribe(' + JSON.stringify(email).replace(/</g, '\\u003c') + ',' + JSON.stringify(t) + ')}</script>');
}
function unsubscribe(email, t) {
  if (t !== sign_(email)) return 'Not allowed.';
  var s = find_('Subscribers', function (x) { return x.Email === email; });
  if (s) set_(s, { Status: 'Off' });
  return 'Done. You will not get any more issues.';
}

// ---------- small helpers ----------
function props_() { return PropertiesService.getScriptProperties(); }
function book_() { var id = props_().getProperty('SHEET'); return id ? SpreadsheetApp.openById(id) : SpreadsheetApp.getActiveSpreadsheet(); }
function tab_(name) {
  var s = book_().getSheetByName(name);
  if (!s) { s = book_().insertSheet(name); s.appendRow(COLS[name]); s.setFrozenRows(1); s.getRange(1, 1, 1, COLS[name].length).setFontWeight('bold'); }
  return s;
}
function rows_(name) {
  return tab_(name).getDataRange().getValues().slice(1).map(function (r, i) {
    var o = { _tab: name, _row: i + 2 };
    COLS[name].forEach(function (c, k) { o[c] = r[k]; });
    return o;
  });
}
function find_(name, test) { return rows_(name).filter(test)[0] || null; }
function safe_(v) { return typeof v === 'string' && /^[=+\-@\t\r]/.test(v) ? "'" + v : v; } // text must never run as a formula
function add_(name, o) {
  tab_(name).appendRow(COLS[name].map(function (c) { return o[c] === undefined ? '' : safe_(o[c]); }));
  var all = rows_(name); return all[all.length - 1];
}
function set_(o, v) {
  var s = tab_(o._tab);
  Object.keys(v).forEach(function (k) { s.getRange(o._row, COLS[o._tab].indexOf(k) + 1).setValue(safe_(v[k])); o[k] = v[k]; });
  return o;
}
function locked_(f) { var l = LockService.getScriptLock(); l.waitLock(25000); try { var r = f(); SpreadsheetApp.flush(); return r; } finally { l.releaseLock(); } }
function id_() { return 'HB' + Utilities.getUuid().replace(/-/g, '').slice(0, 14); }
function clean_(v) { return String(v === undefined || v === null ? '' : v).trim().slice(0, 1600); }
function okEmail_(v) { return /^[^\s@,;<>"']+@[^\s@,;<>"']+\.[a-z]{2,}$/i.test(v) && v.length < 120; }
function esc_(v) { return String(v).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
function hi_(name) { return 'Hi ' + (clean_(name).split(/\s+/)[0] || 'there').slice(0, 30) + ',\n\n'; }
function day_(d) { return Utilities.formatDate(new Date(d), 'Asia/Kolkata', 'd MMMM yyyy'); }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function sign_(v) { return Utilities.base64EncodeWebSafe(Utilities.computeHmacSha256Signature(String(v), props_().getProperty('SECRET') || Utilities.getUuid())).slice(0, 32); }
function canSendAsOwner_() { return Session.getEffectiveUser().getEmail() === OWNER || GmailApp.getAliases().indexOf(OWNER) >= 0; }
function mail_(to, subject, text, replyTo) { // goes out from OWNER once that address is added in Gmail, Accounts, "Send mail as"
  var o = { name: to === OWNER ? 'HUNGRYBLR website' : 'Revanth, HUNGRYBLR', replyTo: replyTo || OWNER };
  if (GmailApp.getAliases().indexOf(OWNER) >= 0) o.from = OWNER;
  GmailApp.sendEmail(to, String(subject).replace(/[\r\n]+/g, ' ').slice(0, 200), text, o);
}
function slowDown_(email) {
  var c = CacheService.getScriptCache();
  [[email, 6], ['everyone', 80]].forEach(function (x) {
    var k = 'n:' + x[0], n = Number(c.get(k) || 0) + 1;
    if (n > x[1]) throw new Error('Too many tries just now. Please wait ten minutes and try again.');
    c.put(k, String(n), 600);
  });
}
function paymentsOn_() { var p = props_(); return /^rzp_live_/.test(p.getProperty('RAZORPAY_KEY_ID') || '') && !!p.getProperty('RAZORPAY_KEY_SECRET'); } // never with a test key
function razorpay_(method, path, body) {
  var p = props_(), o = { method: method, muteHttpExceptions: true, contentType: 'application/json',
    headers: { Authorization: 'Basic ' + Utilities.base64Encode(p.getProperty('RAZORPAY_KEY_ID') + ':' + p.getProperty('RAZORPAY_KEY_SECRET')) } };
  for (var tries = 1; ; tries++) {
    if (body) o.payload = JSON.stringify(body);
    var r = UrlFetchApp.fetch('https://api.razorpay.com/v1/' + path, o), t = r.getContentText(), code = r.getResponseCode();
    if (code < 300) return JSON.parse(t);
    console.error(path + ' ' + code + ' ' + t);
    if (code === 400 && body && body.customer) { // it refuses some names and phone numbers: they can pay without them, the sheet has both
      if (body.customer.name) body.customer = { email: body.customer.email }; else delete body.customer;
    } else if (tries < 4 && (code === 429 || (code >= 500 && method === 'get'))) Utilities.sleep(tries * 1500);
    else throw new Error('Payments are not working right now. Please message us on ' + HELP + '.');
  }
}
function html_(b) {
  return HtmlService.createHtmlOutput('<style>body{font:18px/1.5 Arial,sans-serif;max-width:560px;margin:40px auto;padding:0 20px;color:#111}button{font:bold 18px Arial;padding:14px 20px;border:0;background:#FFB800;color:#111;cursor:pointer;margin:0 8px 8px 0}.no{background:#eee}</style>' + b)
    .setTitle('HUNGRYBLR').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
