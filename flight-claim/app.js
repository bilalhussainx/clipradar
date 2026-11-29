/* Flight Claim Kit: eligibility check and claim pack generator. Runs entirely in the browser.
   Rules: Air Passenger Protection Regulations SOR/2019-150 (as amended to Sept 8 2022). See appr-rules.md. */
(function () {
  'use strict';
  var STRIPE_LINK = 'https://buy.stripe.com/28EaEWgVe7eN0a78po6oo05';
  var KEY = 'fck_answers_v1';

  // size: L = large (2M+ passengers in each of the two previous years), S = small, U = unsure
  var AIRLINES = [
    ['Air Canada (incl. Rouge and Air Canada Express)', 'L'], ['WestJet (incl. Encore and Sunwing)', 'L'],
    ['Porter Airlines', 'L'], ['Air Transat', 'L'], ['Flair Airlines', 'L'],
    ['American Airlines', 'L'], ['Delta Air Lines', 'L'], ['United Airlines', 'L'], ['Alaska Airlines', 'L'],
    ['British Airways', 'L'], ['Air France', 'L'], ['KLM', 'L'], ['Lufthansa', 'L'], ['Emirates', 'L'],
    ['Turkish Airlines', 'L'], ['Aer Lingus', 'L'], ['Qatar Airways', 'L'], ['Air India', 'L'],
    ['PAL Airlines', 'U'], ['Air North', 'U'], ['Canadian North', 'S'], ['Central Mountain Air', 'S'],
    ['Pascan Aviation', 'S'], ['Harbour Air', 'S'], ['Other airline', 'U']
  ];
  var LARGE = [400, 700, 1000], SMALL = [125, 250, 500], DENIED = [900, 1800, 2400];

  function $(s, r) { return (r || document).querySelector(s); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function money(n) { return '$' + n.toLocaleString('en-CA'); }
  function addDays(iso, d) { var t = new Date(iso + 'T12:00:00'); t.setDate(t.getDate() + d); return t; }
  function fmt(d) { return d.toLocaleDateString('en-CA', { year: 'numeric', month: 'long', day: 'numeric' }); }
  function todayIso() { var d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function save(a) { try { localStorage.setItem(KEY, JSON.stringify(a)); } catch (e) {} }
  function load() { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { return null; } }

  function fillAirlines(sel) {
    if (!sel) return;
    sel.innerHTML = '<option value="">Choose the airline that operated or sold the flight</option>' +
      AIRLINES.map(function (a, i) { return '<option value="' + i + '">' + esc(a[0]) + '</option>'; }).join('');
  }

  function read(form) {
    var f = new FormData(form), a = {};
    f.forEach(function (v, k) { a[k] = typeof v === 'string' ? v.trim() : v; });
    return a;
  }

  // Core assessment. Returns {status, perPax, total, size, band, notes[], reasons[]}
  function assess(a) {
    var r = { notes: [], status: 'unknown', perPax: 0, total: 0 };
    var al = AIRLINES[+a.airline] || ['the airline', 'U'];
    r.airline = al[0].replace(/ \(.*\)$/, ''); r.size = a.size || al[1];
    var pax = Math.max(1, Math.min(9, parseInt(a.pax || '1', 10) || 1));
    r.pax = pax;
    var h = parseFloat(a.hours || '0');
    r.band = h >= 9 ? 2 : h >= 6 ? 1 : h >= 3 ? 0 : -1;
    var table = r.size === 'S' ? SMALL : LARGE;

    if (a.flightDate) {
      var anniv = addDays(a.flightDate, 365);
      r.deadline = anniv;
      if (new Date() > anniv) { r.status = 'late'; r.notes.push('The request must reach the airline before the first anniversary of the disruption (s.19(3)). That date looks like it has passed.'); return r; }
    }
    if (a.what === 'denied') {
      if (a.reason === 'outside' ) { r.status = 'no'; r.notes.push('Denied boarding caused by something outside the airline\'s control does not carry compensation.'); return r; }
      var dband = h >= 9 ? 2 : h >= 6 ? 1 : 0;
      r.perPax = DENIED[dband]; r.total = r.perPax * pax; r.status = 'yes';
      r.notes.push('Denied boarding within the airline\'s control: ' + money(r.perPax) + ' per passenger under s.20, due within 48 hours. This applies to all carrier sizes.');
      return r;
    }
    if (a.notice === 'early') { r.status = 'no'; r.notes.push('Compensation applies only if you were told 14 days or less before the original departure time (s.12(2)(d) and 12(3)(d)). You may still be owed rebooking or a refund.'); return r; }
    if (a.reason === 'outside') { r.status = 'maybe'; r.notes.push('The airline says the cause was outside its control (weather, air traffic control, airport issues and so on). That carries no compensation if true. If the reason was vague, or other flights operated normally, the pack\'s reply letter asks the airline to give the specific reason.'); }
    if (a.reason === 'safety') { r.status = 'maybe'; r.notes.push('"Required for safety purposes" carries no compensation if true. But under s.1(1) it does not include scheduled maintenance done to meet legal requirements. The pack\'s reply letter asks the airline to give the specific reason.'); }
    if (a.refunded === 'yes' && a.what === 'cancel') {
      r.perPax = r.size === 'S' ? 125 : 400;
      r.notes.push('You took a refund instead of travelling, so the minimum is ' + money(r.perPax) + ' per passenger (s.19(2)).');
    } else {
      if (r.band < 0) { r.status = 'no'; r.notes.push('Compensation starts when you arrive at the final destination on your original ticket 3 hours or more late (s.19(1)).'); return r; }
      r.perPax = table[r.band];
    }
    r.total = r.perPax * pax;
    if (r.status === 'unknown') r.status = 'yes';
    if (r.size === 'U') r.notes.push('We are not sure whether this airline counts as large (2 million+ passengers in each of the last two years). The amount shown assumes large; a small carrier pays ' + money(SMALL[Math.max(0, r.band)]) + '.');
    return r;
  }

  function renderResult(a, r, el) {
    var head;
    if (r.status === 'yes') head = '<p class="big ok">You look eligible for <strong>' + money(r.perPax) + ' per passenger</strong>' + (r.pax > 1 ? ', <strong>' + money(r.total) + ' in total</strong> for ' + r.pax + ' passengers' : '') + '.</p>';
    else if (r.status === 'maybe') head = '<p class="big warn">You may be owed <strong>' + money(r.perPax) + ' per passenger</strong>' + (r.pax > 1 ? ' (' + money(r.total) + ' total)' : '') + ', but the airline\'s stated reason is the obstacle.</p>';
    else if (r.status === 'late') head = '<p class="big bad">The deadline to claim seems to have passed.</p>';
    else head = '<p class="big bad">This one probably doesn\'t qualify for compensation.</p>';
    var dl = r.deadline && r.status !== 'late' ? '<p>Your claim must reach the airline before <strong>' + fmt(r.deadline) + '</strong>. The airline then has 30 days to pay or explain why not (s.19(4)).</p>' : '';
    el.innerHTML = head + '<ul>' + r.notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul>' + dl;
    el.hidden = false;
  }

  // ---------- Pack documents ----------
  function paxList(a) { return (a.names || '').split(/\n|,/).map(function (s) { return s.trim(); }).filter(Boolean); }
  function whatText(a) { return a.what === 'cancel' ? 'cancellation' : a.what === 'denied' ? 'denial of boarding' : 'delay'; }
  function sec(a, r) {
    if (a.what === 'denied') return 'section 20';
    if (a.refunded === 'yes' && a.what === 'cancel') return 'subsection 19(2)';
    return 'paragraph 19(1)(' + (r.size === 'S' ? 'b' : 'a') + ')';
  }

  function docs(a) {
    var r = assess(a), names = paxList(a), al = r.airline, me = names[0] || a.contactName || '[Your name]';
    var flight = (a.flightNo || '[flight number]') + ' from ' + (a.from || '[origin]') + ' to ' + (a.to || '[destination]') + ' on ' + (a.flightDate ? fmt(new Date(a.flightDate + 'T12:00:00')) : '[date]');
    var ref = a.booking ? ', booking reference ' + a.booking : '';
    var today = todayIso(), sent = a.sentDate || today;
    var reply30 = fmt(addDays(sent, 30)), follow = fmt(addDays(sent, 31)), deadline = r.deadline ? fmt(r.deadline) : '[one year after the flight]';
    var paxLines = (names.length ? names : [me]).map(function (n) { return '  - ' + n + ': ' + money(r.perPax); }).join('\n');
    var total = r.perPax * Math.max(1, names.length || r.pax);
    var told = a.notice === 'early' ? 'more than 14 days' : '14 days or less';
    var expenses = a.expenses ? '\nI also ask you to reimburse the following reasonable expenses, which I incurred because food, drink, communication or accommodation was not provided as section 14 requires (receipts attached):\n' + a.expenses + '\n' : '';
    var reasonGiven = a.reasonText ? 'The reason I was given was: "' + a.reasonText + '".' : 'I was not given a clear reason for the disruption.';
    var sig = '\n\n' + me + (a.email ? '\n' + a.email : '') + (a.phone ? '\n' + a.phone : '');

    var claim = 'Subject: APPR compensation request: ' + (a.flightNo || 'flight') + ' on ' + (a.flightDate || '[date]') + (a.booking ? ', booking ' + a.booking : '') +
      '\n\nTo ' + al + ' Customer Relations,\n\n' +
      'I am requesting the minimum compensation set out in ' + sec(a, r) + ' of the Air Passenger Protection Regulations (SOR/2019-150) for the ' + whatText(a) + ' of flight ' + flight + ref + '.\n\n' +
      'Facts:\n' +
      '  - Scheduled arrival at the final destination on my original ticket: ' + (a.schedArr || '[scheduled arrival time]') + '\n' +
      '  - Actual arrival at that destination: ' + (a.actualArr || '[actual arrival time]') + (a.hours ? ' (about ' + a.hours + ' hours late)' : '') + '\n' +
      (a.what !== 'denied' ? '  - I was told about the ' + whatText(a) + ' ' + told + ' before the original departure time.\n' : '') +
      '  - ' + reasonGiven + '\n\n' +
      'Based on the information available to me, this ' + whatText(a) + ' was within ' + al + '\'s control and was not required for safety purposes as defined in subsection 1(1) of the Regulations. ' +
      'The compensation requested is:\n' + paxLines + '\n  Total: ' + money(total) + '\n' + expenses +
      '\nPlease pay this compensation in money to the original form of payment or by bank transfer. I do not accept vouchers or points in place of payment.\n\n' +
      'Under subsection 19(4), you must provide the compensation, or an explanation of why it is not payable, within 30 days of receiving this request. If you consider it not payable, please state the specific cause of the ' + whatText(a) + ' and why you classify it as outside your control or required for safety purposes, so that I can assess your answer.\n\n' +
      'Thank you. I look forward to your reply by ' + reply30 + '.' + sig;

    var followup = 'Subject: Second request, no reply within 30 days: APPR compensation for ' + (a.flightNo || 'flight') + ' on ' + (a.flightDate || '[date]') + (a.booking ? ', booking ' + a.booking : '') +
      '\n\nTo ' + al + ' Customer Relations,\n\n' +
      'On ' + fmt(new Date(sent + 'T12:00:00')) + ' I requested ' + money(total) + ' in compensation under the Air Passenger Protection Regulations for flight ' + flight + '. A copy of that request is below.\n\n' +
      'More than 30 days have passed without payment or an explanation, which subsection 19(4) requires. Please pay within 7 days. If I do not hear from you, I will file a complaint with the Canadian Transportation Agency and include this correspondence.' + sig + '\n\n--- Original request ---\n\n' + claim;

    var rebuttal = 'Subject: Reply to your refusal: APPR compensation for ' + (a.flightNo || 'flight') + ' on ' + (a.flightDate || '[date]') + (a.booking ? ', booking ' + a.booking : '') +
      '\n\nTo ' + al + ' Customer Relations,\n\n' +
      'Thank you for your reply of [date of their reply], which says compensation is not payable because the ' + whatText(a) + ' was [quote their reason, e.g. "required for safety purposes" / "outside our control"].\n\n' +
      'That explanation is not specific enough for me to accept it. Please tell me:\n' +
      '  1. The specific operational cause of the ' + whatText(a) + ' (for example, which mechanical issue, crew availability, or which weather or air traffic restriction, and at which airport).\n' +
      '  2. If you say it was required for safety purposes: whether the issue was identified during scheduled maintenance. Under subsection 1(1) of the Regulations, "required for safety purposes" does not include scheduled maintenance done to comply with legal requirements.\n' +
      '  3. If you say it was outside your control because of an earlier disruption: what reasonable measures you took to reduce its impact, as subsection 10(2) requires before a knock-on disruption can be treated as outside your control.\n\n' +
      '[Optional: add any facts you have, e.g. "Other ' + al + ' flights from the same airport left on time that evening" or "The crew announced the delay was caused by a missing crew member".]\n\n' +
      'Unless you can show that the cause falls outside section 12, please pay the ' + money(total) + ' requested within 14 days. Otherwise I will file a complaint with the Canadian Transportation Agency.' + sig;

    var cta = 'Ready-to-paste text for the Canadian Transportation Agency air travel complaint form\n' +
      '(File only after you have contacted the airline and it refused, or 30 days passed with no answer. The Agency asks for proof that you contacted the airline first.)\n\n' +
      'Airline: ' + al + '\nFlight: ' + (a.flightNo || '') + '   Date: ' + (a.flightDate || '') + '   Route: ' + (a.from || '') + ' to ' + (a.to || '') + (a.booking ? '\nBooking reference: ' + a.booking : '') +
      '\nPassengers: ' + (names.length ? names.join(', ') : me) + '\n\n' +
      'What happened:\nMy flight was affected by a ' + whatText(a) + '. I arrived at my final destination ' + (a.hours ? 'about ' + a.hours + ' hours' : '[number of hours]') + ' later than scheduled (scheduled ' + (a.schedArr || '[time]') + ', actual ' + (a.actualArr || '[time]') + '). ' + reasonGiven + '\n\n' +
      'What I asked the airline for:\nOn ' + fmt(new Date(sent + 'T12:00:00')) + ' I asked for ' + money(total) + ' in compensation under ' + sec(a, r) + ' of the Air Passenger Protection Regulations.\n\n' +
      'The airline\'s response:\n[Paste or summarize the airline\'s reply, or write: "No payment or explanation was received within 30 days, as subsection 19(4) requires."]\n\n' +
      'What I am asking the Agency to order:\nPayment of ' + money(total) + ' in minimum compensation' + (a.expenses ? ', plus reimbursement of the expenses listed in my request' : '') + '.\n\n' +
      'Attach: your ticket or itinerary, boarding passes, the airline\'s delay or cancellation notice, your request letter, the airline\'s reply, and receipts.';

    var timeline = [
      ['Flight disrupted', a.flightDate ? fmt(new Date(a.flightDate + 'T12:00:00')) : '[date]'],
      ['Send your claim letter (today is best)', fmt(new Date(sent + 'T12:00:00'))],
      ['Airline must pay or explain by', reply30 + ' (30 days, s.19(4))'],
      ['No answer? Send the second request', follow],
      ['Still refused? File with the CTA', 'after ' + follow + ', or as soon as you get a refusal'],
      ['The airline must receive your claim before', deadline + ' (the first anniversary, s.19(3))']
    ];
    return { r: r, claim: claim, followup: followup, rebuttal: rebuttal, cta: cta, timeline: timeline, total: total };
  }

  function ics(a, d) {
    var sent = a.sentDate || todayIso();
    function dt(x) { var t = addDays(sent, x); return t.getFullYear() + String(t.getMonth() + 1).padStart(2, '0') + String(t.getDate()).padStart(2, '0'); }
    var ev = function (x, s) { return 'BEGIN:VEVENT\r\nUID:fck-' + x + '-' + Date.now() + '@bilalhussain.dev\r\nDTSTAMP:' + dt(0) + 'T120000Z\r\nDTSTART;VALUE=DATE:' + dt(x) + '\r\nSUMMARY:' + s + '\r\nEND:VEVENT\r\n'; };
    return 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Flight Claim Kit//EN\r\n' +
      ev(30, 'Airline APPR reply due (' + (a.flightNo || 'flight') + ')') + ev(31, 'Send second request or file CTA complaint (' + (a.flightNo || 'flight') + ')') + 'END:VCALENDAR\r\n';
  }

  function download(name, text, type) {
    var b = new Blob([text], { type: type || 'text/plain' }), u = URL.createObjectURL(b), l = document.createElement('a');
    l.href = u; l.download = name; document.body.appendChild(l); l.click(); setTimeout(function () { URL.revokeObjectURL(u); l.remove(); }, 500);
  }

  function renderPack(a, el) {
    var d = docs(a);
    var block = function (id, title, intro, text, file) {
      return '<section class="doc"><h2>' + title + '</h2><p>' + intro + '</p><pre id="' + id + '">' + esc(text) + '</pre>' +
        '<p class="row"><button class="btn" data-copy="' + id + '">Copy text</button> <button class="btn ghost" data-dl="' + id + '" data-name="' + file + '">Download .txt</button></p></section>';
    };
    el.innerHTML =
      '<div class="card"><p class="big ok">Claim value: <strong>' + money(d.total) + '</strong> (' + money(d.r.perPax) + ' per passenger).</p>' +
      (d.r.status !== 'yes' ? '<p class="warn">' + esc(d.r.notes.join(' ')) + '</p>' : '') +
      '<h2>Your timeline</h2><table class="tl">' + d.timeline.map(function (t) { return '<tr><th>' + esc(t[0]) + '</th><td>' + esc(t[1]) + '</td></tr>'; }).join('') + '</table>' +
      '<p><button class="btn ghost" id="icsBtn">Add reminders to my calendar (.ics)</button></p></div>' +
      block('d1', '1. Claim letter to the airline', 'Send it through the airline\'s compensation claim form (paste it into the message box) or to its customer relations email. Keep a screenshot or copy with the date.', d.claim, 'appr-claim-letter.txt') +
      block('d2', '2. Second request (if no reply after 30 days)', 'Send this on day 31 if the airline neither pays nor explains.', d.followup, 'appr-second-request.txt') +
      block('d3', '3. Reply if the airline blames safety or something outside its control', 'Fill in the brackets with the airline\'s reply. Delete point 2 or 3 if it doesn\'t fit.', d.rebuttal, 'appr-reply-to-refusal.txt') +
      block('d4', '4. Canadian Transportation Agency complaint text', 'Paste these answers into the Agency\'s online air travel complaint form at otc-cta.gc.ca.', d.cta, 'cta-complaint-text.txt') +
      '<section class="doc"><h2>5. Checklist</h2><ul class="check">' +
      '<li>Screenshot the airline\'s delay or cancellation notice and any app messages showing the reason.</li>' +
      '<li>Keep boarding passes, the e-ticket itinerary and the booking confirmation.</li>' +
      '<li>Note the actual arrival time at your final destination (gate arrival, from the app or a flight tracker).</li>' +
      '<li>Keep receipts for meals, hotel and transport if the airline didn\'t provide them.</li>' +
      '<li>Each passenger is entitled separately; one letter can cover everyone on the booking.</li>' +
      '<li>Don\'t accept a voucher if you want money; ask for payment.</li>' +
      '<li>Some passengers take airlines to provincial small claims court instead. This kit doesn\'t cover that; speak to a licensed paralegal or lawyer if you consider it.</li></ul></section>';
    el.hidden = false;
    el.addEventListener('click', function (e) {
      var c = e.target.getAttribute('data-copy'), dl = e.target.getAttribute('data-dl');
      if (c) { var t = $('#' + c).textContent; (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { e.target.textContent = 'Copied'; }, function () { e.target.textContent = 'Select the text and copy'; }); }
      if (dl) download(e.target.getAttribute('data-name'), $('#' + dl).textContent);
      if (e.target.id === 'icsBtn') download('appr-claim-reminders.ics', ics(a, d), 'text/calendar');
    });
  }

  // ---------- Page wiring ----------
  window.FCK = { assess: assess, docs: docs };
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('select[name=airline]').forEach(fillAirlines);
    var prev = load();
    var check = $('#checkForm');
    if (check) {
      if (prev) Object.keys(prev).forEach(function (k) { var i = check.elements[k]; if (i) i.value = prev[k]; });
      check.addEventListener('submit', function (e) {
        e.preventDefault();
        var a = Object.assign(load() || {}, read(check)); save(a);
        var r = assess(a); renderResult(a, r, $('#result'));
        var buy = $('#buyBox'); if (buy) buy.hidden = !(r.status === 'yes' || r.status === 'maybe');
        $('#result').scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    }
    var details = $('#detailsForm');
    if (details) {
      if (prev) Object.keys(prev).forEach(function (k) { var i = details.elements[k]; if (i && i.type !== 'radio') i.value = prev[k]; });
      details.addEventListener('submit', function (e) {
        e.preventDefault();
        var a = Object.assign(load() || {}, read(check || details), read(details)); save(a);
        var url = STRIPE_LINK + (a.email ? '?prefilled_email=' + encodeURIComponent(a.email) : '');
        window.location.href = url;
      });
    }
    var pack = $('#pack');
    if (pack) {
      var paid = /^cs_(live|test)_/.test(new URLSearchParams(location.search).get('session_id') || '');
      var form = $('#packForm');
      if (!paid) { $('#notPaid').hidden = false; return; }
      $('#paidIntro').hidden = false;
      fillAirlines(form.elements.airline);
      if (prev) Object.keys(prev).forEach(function (k) { var i = form.elements[k]; if (i) i.value = prev[k]; });
      var go = function () { var a = Object.assign(load() || {}, read(form)); save(a); renderPack(a, pack); };
      form.addEventListener('submit', function (e) { e.preventDefault(); go(); pack.scrollIntoView({ behavior: 'smooth' }); });
      if (prev && prev.airline !== undefined && prev.flightDate) go();
    }
  });
})();
