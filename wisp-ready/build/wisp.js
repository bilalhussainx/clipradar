// WISP Ready generator. Runs entirely in the buyer's browser: answers never leave the page.
// Structure follows IRS Publication 5708 (Rev. 8-2024) and FTC Safeguards Rule 16 CFR 314.4.
(function () {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  const params = new URLSearchParams(location.search);
  const plan = params.get('plan') === 'firm' ? 'firm' : 'solo';
  const paid = /^cs_(live|test)_/.test(params.get('session_id') || '');
  const sample = !paid;

  const SAMPLE = {
    firm: 'Maple Street Tax Services LLC', dba: '', city: 'Columbus', state: 'Ohio', owner: 'Dana Reyes', ownerTitle: 'Owner, EA',
    dsc: '', pio: '', firmType: 'Enrolled agent practice', staff: 'Dana Reyes - Owner / preparer - Full\nSam Patel - Seasonal preparer - Tax software and client files\nJordan Lee - Front desk - Scheduling and intake only',
    office: 'Commercial office', remote: 'yes', software: 'Drake Tax', hosting: 'Installed on office computers', email: 'Google Workspace', storage: 'Google Drive',
    portal: 'SmartVault', desktops: 3, laptops: 1, phones: 2, printers: 1, routers: 1, av: 'Microsoft Defender', firewall: 'yes', mfaEmail: 'yes', mfaSoftware: 'yes', mfaPortal: 'yes',
    backup: 'Cloud backup', encryption: 'yes', vpn: 'no', paper: 'yes', shred: 'Locked bin with a shredding service', retention: '4', it: 'Owner manages IT', insurance: '', attorney: '',
    ai: ['ChatGPT'], effective: new Date().toISOString().slice(0, 10)
  };

  function read() {
    const f = $('#wf');
    const v = (n) => (f.elements[n] ? String(f.elements[n].value || '').trim() : '');
    const ai = $$('input[name=ai]:checked', f).map((x) => x.value);
    return {
      firm: v('firm'), dba: v('dba'), city: v('city'), state: v('state'), owner: v('owner'), ownerTitle: v('ownerTitle') || 'Owner',
      dsc: v('dsc'), pio: v('pio'), firmType: v('firmType'), staff: v('staff'), office: v('office'), remote: v('remote'),
      software: v('software'), hosting: v('hosting'), email: v('email'), storage: v('storage'), portal: v('portal'),
      desktops: +v('desktops') || 0, laptops: +v('laptops') || 0, phones: +v('phones') || 0, printers: +v('printers') || 0, routers: +v('routers') || 0,
      av: v('av'), firewall: v('firewall'), mfaEmail: v('mfaEmail'), mfaSoftware: v('mfaSoftware'), mfaPortal: v('mfaPortal'),
      backup: v('backup'), encryption: v('encryption'), vpn: v('vpn'), paper: v('paper'), shred: v('shred'), retention: v('retention') || '4',
      it: v('it'), insurance: v('insurance'), attorney: v('attorney'), ai, effective: v('effective') || new Date().toISOString().slice(0, 10)
    };
  }

  function fill(d) {
    const f = $('#wf');
    Object.keys(d).forEach((k) => {
      if (k === 'ai') { $$('input[name=ai]', f).forEach((x) => { x.checked = d.ai.includes(x.value); }); return; }
      if (f.elements[k]) f.elements[k].value = d[k];
    });
  }

  function staffRows(d) {
    const rows = d.staff.split(/\n+/).map((l) => l.trim()).filter(Boolean).map((l) => {
      const p = l.split(/\s+-\s+/);
      return { name: p[0] || '', role: p[1] || 'Staff', access: p[2] || 'As needed for duties' };
    });
    if (!rows.length) rows.push({ name: d.owner, role: d.ownerTitle, access: 'Full' });
    if (!rows.some((r) => r.name.toLowerCase() === d.owner.toLowerCase())) rows.unshift({ name: d.owner, role: d.ownerTitle, access: 'Full' });
    return rows;
  }

  function fmtDate(iso) {
    const dt = new Date(iso + 'T12:00:00');
    return isNaN(dt) ? iso : dt.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
  }
  function addYear(iso) { const dt = new Date(iso + 'T12:00:00'); if (isNaN(dt)) return ''; dt.setFullYear(dt.getFullYear() + 1); return fmtDate(dt.toISOString().slice(0, 10)); }

  // Gaps against the IRS "Security Six" and the Safeguards Rule.
  function gaps(d) {
    const g = [];
    if (!d.av) g.push(['Anti-virus', 'Name the anti-virus on every computer (built-in Microsoft Defender counts if it is on and updating).']);
    if (d.firewall !== 'yes') g.push(['Firewall', 'Turn on the firewall on every computer and on the router.']);
    if (d.mfaEmail !== 'yes') g.push(['MFA on email', 'Turn on two-step sign-in for every email account. The Safeguards Rule requires MFA for anyone accessing customer information.']);
    if (d.mfaSoftware !== 'yes') g.push(['MFA on tax software', 'Turn on multi-factor sign-in in ' + (d.software || 'your tax software') + '. IRS e-file providers are expected to use it.']);
    if (d.portal && d.mfaPortal !== 'yes') g.push(['MFA on client portal', 'Turn on multi-factor sign-in in ' + d.portal + '.']);
    if (!d.backup || d.backup === 'None') g.push(['Backups', 'Set up an automatic backup (cloud, or an encrypted external drive kept off-site) and test a restore.']);
    if (d.encryption !== 'yes') g.push(['Drive encryption', 'Turn on BitLocker (Windows) or FileVault (Mac) on every computer that stores client data, especially laptops.']);
    if (d.remote === 'yes' && d.vpn !== 'yes' && !/hosted|cloud/i.test(d.hosting)) g.push(['VPN / secure remote access', 'Use a VPN or a hosted desktop with MFA for any remote access to client data.']);
    return g;
  }

  function build(d) {
    const dsc = d.dsc || d.owner;
    const pio = d.pio || d.owner;
    const firm = esc(d.firm || '[Firm name]');
    const staff = staffRows(d);
    const G = gaps(d);
    const eff = fmtDate(d.effective);
    const next = addYear(d.effective);
    const loc = esc([d.city, d.state].filter(Boolean).join(', '));
    const ai = d.ai.filter((x) => x !== 'None');
    const vendors = [
      [d.software || 'Tax preparation software', 'Tax preparation and e-file', 'Covered by IRS Pub 1345 e-file rules; MFA enabled: ' + (d.mfaSoftware === 'yes' ? 'yes' : 'NO, action required')],
      d.hosting && /hosted|cloud/i.test(d.hosting) ? [d.hosting, 'Hosted desktop / application hosting', 'Request SOC 2 report or written safeguards statement'] : null,
      [d.email || 'Email provider', 'Email', 'MFA enabled: ' + (d.mfaEmail === 'yes' ? 'yes' : 'NO, action required')],
      d.storage && d.storage !== 'None' ? [d.storage, 'File storage / sync', 'Access limited to authorized users; sharing links restricted'] : null,
      d.portal ? [d.portal, 'Client document portal', 'MFA enabled: ' + (d.mfaPortal === 'yes' ? 'yes' : 'NO, action required')] : null,
      d.backup && d.backup !== 'None' ? [d.backup, 'Backup', 'Encrypted; restore tested at least annually'] : null,
      d.it && !/owner/i.test(d.it) ? [d.it, 'IT support', 'Signed confidentiality agreement; access logged; MFA on remote tools'] : null,
      d.paper === 'yes' && /service/i.test(d.shred) ? ['Shredding service', 'Paper destruction', 'Certificate of destruction kept on file'] : null
    ].concat(ai.map((t) => [t, 'AI assistant', 'No client PII entered unless business plan with data-use protections; see AI Use Policy'])).filter(Boolean);

    const inv = [];
    const addInv = (n, item, locn, data) => { for (let i = 1; i <= n; i++) inv.push([item + (n > 1 ? ' ' + i : ''), locn, data]); };
    const officeLoc = /home/i.test(d.office) ? 'Home office' : 'Office';
    addInv(d.desktops, 'Desktop computer', officeLoc, 'Tax software, client files');
    addInv(d.laptops, 'Laptop', officeLoc + ' / travels', 'Tax software, client files (encrypted)');
    addInv(d.phones, 'Mobile phone', 'Carried by user', 'Email, MFA codes, client calls');
    addInv(d.printers, 'Printer / scanner', officeLoc, 'Scanned client documents (internal storage)');
    addInv(d.routers, 'Router / firewall', officeLoc, 'Network traffic');

    const risks = [
      ['Phishing email leads to stolen passwords or remote takeover', 'High', d.mfaEmail === 'yes' ? 'MFA on email; staff training; Rules of Behavior' : 'Training only. MFA missing (see action items)'],
      ['Ransomware or malware on an office computer', 'High', (d.av ? d.av : 'Anti-virus not named') + '; ' + (d.backup && d.backup !== 'None' ? d.backup : 'no backup (action item)')],
      ['Lost or stolen laptop or phone', d.laptops || d.phones ? 'Medium' : 'Low', d.encryption === 'yes' ? 'Full-disk encryption; screen lock; remote wipe where available' : 'Encryption missing (action item)'],
      ['Fraudulent return filed using firm EFIN or client data', 'High', 'Weekly review of e-file acknowledgements and EFIN activity in e-Services; MFA on tax software'],
      ['Client documents sent by unencrypted email', 'Medium', d.portal ? 'Client portal (' + esc(d.portal) + ') used for documents' : 'Encrypted email or password-protected files; passwords sent separately'],
      ['Unauthorized access by former or seasonal staff', staff.length > 1 ? 'Medium' : 'Low', 'Access list (Attachment D); same-day removal on departure'],
      d.paper === 'yes' ? ['Paper records seen, lost or improperly discarded', 'Medium', 'Locked storage; ' + esc(d.shred || 'shredding') + '; clean-desk rule'] : null,
      d.remote === 'yes' ? ['Remote work on unsecured networks', 'Medium', d.vpn === 'yes' || /hosted|cloud/i.test(d.hosting) ? 'VPN or hosted desktop with MFA' : 'VPN missing (action item)'] : null,
      ai.length ? ['Client data entered into AI tools', 'Medium', 'AI Use Policy: no SSNs or identifiable client data in consumer AI tools'] : null,
      ['Fire, flood or hardware failure', 'Medium', d.backup && d.backup !== 'None' ? d.backup + ' with off-site copy' : 'No backup (action item)']
    ].filter(Boolean);

    const h = [];
    const sec = (t) => h.push('<h2>' + t + '</h2>');
    const p = (t) => h.push('<p>' + t + '</p>');
    const ul = (a) => h.push('<ul>' + a.map((x) => '<li>' + x + '</li>').join('') + '</ul>');
    const table = (head, rows) => h.push('<table><thead><tr>' + head.map((x) => '<th>' + x + '</th>').join('') + '</tr></thead><tbody>' + rows.map((r) => '<tr>' + r.map((c) => '<td>' + c + '</td>').join('') + '</tr>').join('') + '</tbody></table>');
    const br = () => h.push('<div class="pb"></div>');

    // Cover
    h.push('<h1>Written Information Security Plan</h1>');
    p('<strong>' + firm + '</strong>' + (d.dba ? ' (doing business as ' + esc(d.dba) + ')' : '') + (loc ? '<br>' + loc : ''));
    p('Effective date: <strong>' + eff + '</strong><br>Next annual review due: <strong>' + next + '</strong><br>Data Security Coordinator: <strong>' + esc(dsc) + '</strong>');
    p('Prepared to meet the Gramm-Leach-Bliley Act, the FTC Standards for Safeguarding Customer Information (16 CFR Part 314, the "Safeguards Rule"), and IRS guidance in Publications 4557 and 5708.');
    h.push('<div class="box"><strong>Before you sign:</strong><ol><li>Read the plan once and correct anything that does not match how your office works.</li>' +
      (G.length ? '<li>Complete the ' + G.length + ' action item' + (G.length > 1 ? 's' : '') + ' on the next page, or record a dated plan to complete ' + (G.length > 1 ? 'them' : 'it') + '.</li>' : '') +
      '<li>Sign Section VII (owner and Data Security Coordinator).</li><li>Have every person on the access list sign Attachment E.</li><li>Keep a copy at the office and an encrypted copy off-site or in the cloud. Review it every year by ' + next + '.</li></ol></div>');
    p('<em>When you renew your PTIN (Form W-12, Data Security Responsibilities), you confirm that you know you are legally required to have a data security plan. This document is that plan. It is a compliance aid prepared from your answers, not legal advice.</em>');
    br();

    // Action items
    sec('Action items found in your answers');
    if (G.length) {
      p('Your answers show the following gaps against the IRS "Security Six" safeguards and the Safeguards Rule. Fix them before signing, or write the date you will fix each one.');
      table(['Safeguard', 'What to do', 'Target date', 'Done'], G.map((x) => [x[0], x[1], '', '&#9744;']));
    } else {
      p('No gaps found against the IRS "Security Six" (anti-virus, firewall, multi-factor authentication, backups, drive encryption, VPN or secure remote access). Keep them in place and confirm at each annual review.');
    }
    br();

    sec('I. Objective');
    p('This Written Information Security Plan ("WISP") describes how ' + firm + ' (the "Firm") protects the personally identifiable information ("PII") of its clients, employees and contractors, as required by the Gramm-Leach-Bliley Act and the FTC Financial Privacy and Safeguards Rules. It applies to PII on paper and in electronic form.');
    p('For this plan, PII means a person\'s name together with any of the following:');
    ul(['Social Security number, taxpayer identification number, date of birth or employment information;', 'Driver\'s license, state ID or passport number;', 'Income, tax return, retirement, asset or investment information;', 'Financial account, credit or debit card numbers, and any passwords or access codes for them;', 'Personal email addresses and non-public telephone numbers or contact details.']);
    p('Information lawfully available from public directories or public government records is not PII under this plan.');

    sec('II. Purpose');
    ul(['Keep client and employee PII secure and confidential;', 'Protect against anticipated threats or hazards to its security or integrity;', 'Protect against unauthorized access to or use of PII that could result in identity theft, fraud or harm to any person.']);

    sec('III. Scope');
    p('The Firm will: identify reasonably foreseeable internal and external risks to the security of PII; assess the likelihood and potential damage of those risks (Attachment F); evaluate the safeguards already in place; design and implement safeguards to control the risks identified; and regularly monitor and test their effectiveness. The plan covers every location where PII is kept, including ' + esc(d.office.toLowerCase()) + (d.remote === 'yes' ? ' locations and remote work' : '') + '.');

    sec('IV. Responsible officials');
    p('<strong>Data Security Coordinator (DSC) / Qualified Individual: ' + esc(dsc) + '.</strong> Under 16 CFR 314.4(a) the DSC oversees, implements and enforces this plan. The DSC will:');
    ul(['Implement and maintain this WISP and keep it current;', 'Designate every location where PII is stored as a restricted asset (Section V);', 'Keep the authorized access list (Attachment D) and hardware inventory (Attachment C) up to date;', 'Train all staff before they access PII and at least once a year, and keep signed acknowledgments (Attachment E) and the training log;', 'Select and oversee service providers and confirm they safeguard PII (Attachment G);', 'Review the plan at least annually, and whenever the Firm\'s operations or systems change materially;', 'Report at least annually to the owner on the status of the program, risks found, test results, security events and recommended changes (16 CFR 314.4(i)).']);
    p('<strong>Public Information Officer (PIO): ' + esc(pio) + '.</strong> The PIO is the single point of contact for communications with clients, law enforcement, the news media and business associates about any security event.');
    if (staff.length > 2 && dsc === pio) p('<em>Note: IRS Publication 5708 suggests that firms with two or more practitioners name different people as DSC and PIO where practical.</em>');

    h.push('<!--CUT-->');
    sec('V. Inside-the-firm risk mitigation');
    h.push('<h3>A. Collection and retention of PII</h3>');
    ul(['Collect only the PII needed to prepare returns and provide services; limit access to people who need it for their duties (Attachment D).',
      'PII is stored only in these locations, each a restricted asset: ' + esc([d.software, d.hosting && /hosted|cloud/i.test(d.hosting) ? d.hosting : 'office computers', d.storage !== 'None' ? d.storage : '', d.portal, d.paper === 'yes' ? 'locked paper files' : '', d.backup !== 'None' ? d.backup : ''].filter(Boolean).join('; ')) + '.',
      'Records are kept for ' + esc(d.retention) + ' years after the return or engagement year (and at least 3 years after the close of the return period, as Internal Revenue Code §6107 requires for preparer copies), then destroyed as set out in Attachment A.',
      'PII is never stored on personal devices or personal cloud accounts.']);
    h.push('<h3>B. Personnel accountability</h3>');
    ul(['Every employee, seasonal worker and contractor with access to PII receives this plan and signs Attachment E before access is granted, and again each year.',
      'New staff are screened before being given PII access (references and, where lawful, background checks).',
      'Staff follow the Rules of Behavior in Attachment B. Violations lead to retraining or discipline up to termination.',
      'When someone leaves, the DSC removes all system, software, email, portal and remote access the same day, collects keys and devices, and changes any shared codes. The DSC keeps a secured list of keys, codes and administrator accounts.']);
    h.push('<h3>C. Disclosure of PII</h3>');
    ul(['PII is disclosed only with the client\'s authorization or as the law requires (Internal Revenue Code §7216 consent rules apply to tax return information).',
      'Callers and emailers asking for PII must be verified using contact details already on file before anything is released.',
      'Visitors are escorted; client files are not left in view.',
      'PII is shared with service providers only as needed and only with those listed in Attachment G.']);
    h.push('<h3>D. Reportable events</h3>');
    p('Any suspected loss, theft or unauthorized access involving PII must be reported to the DSC immediately. The DSC follows the Incident Response and Breach Notification Plan in this document. After every event the DSC holds a post-incident review and updates this plan.' + (d.insurance ? ' The Firm carries cyber insurance with ' + esc(d.insurance) + '.' : ''));

    sec('VI. Outside-the-firm risk mitigation');
    h.push('<h3>A. Network protection</h3>');
    ul(['Firewalls are on for every computer and the office router' + (d.firewall === 'yes' ? '' : ' (action item)') + '. Default router passwords are changed.',
      'Operating systems, browsers and all software are kept on automatic updates.',
      'Anti-virus: ' + esc(d.av || 'to be installed (action item)') + ', updating automatically on every computer.',
      'Security event logging is on where available, and logs are reviewed at least every 90 days. The DSC reviews accounts, devices and alerts monthly.',
      'The office Wi-Fi uses WPA2 or WPA3 encryption with a strong password. Guests use a separate guest network that cannot reach office devices.']);
    h.push('<h3>B. User access control and multi-factor authentication</h3>');
    ul(['Each person has a unique login. Shared accounts are not allowed.',
      'Multi-factor authentication (MFA) is required for any individual accessing any information system that holds client information (16 CFR 314.4(c)(5)). Current status: email ' + (d.mfaEmail === 'yes' ? 'on' : 'OFF') + '; ' + esc(d.software || 'tax software') + ' ' + (d.mfaSoftware === 'yes' ? 'on' : 'OFF') + (d.portal ? '; ' + esc(d.portal) + ' ' + (d.mfaPortal === 'yes' ? 'on' : 'OFF') : '') + '. Any exception must be approved in writing by the DSC (Attachment H).',
      'Passwords are at least 12 characters, unique to each account and never reused between work and personal accounts. They are changed at least every 365 days, or at once if compromise is suspected. A password manager with MFA may be used.',
      'Accounts no longer needed are disabled promptly.']);
    h.push('<h3>C. Electronic exchange of PII</h3>');
    ul(['PII is never sent by unencrypted email. ' + (d.portal ? 'Clients upload and receive documents through ' + esc(d.portal) + '.' : 'Documents are sent as encrypted, password-protected files.'),
      'Passwords for encrypted files are sent separately (phone or text), never in the same email.',
      'USB drives used for PII are encrypted (BitLocker To Go or equivalent).']);
    h.push('<h3>D. Data encryption and backup</h3>');
    ul(['Full-disk encryption (BitLocker or FileVault) is ' + (d.encryption === 'yes' ? 'on' : 'to be turned on (action item)') + ' for every computer that stores PII.',
      'Backups: ' + esc(d.backup && d.backup !== 'None' ? d.backup : 'to be set up (action item)') + '. Backups are encrypted, at least one copy is kept off-site or in the cloud, and a restore is tested at least once a year.']);

    h.push('<h3>E. Remote access</h3>');
    if (d.remote === 'yes') ul(['Remote access to PII is allowed only through tools approved by the DSC' + (d.it && !/owner/i.test(d.it) ? ' and ' + esc(d.it) : '') + ', using ' + (/hosted|cloud/i.test(d.hosting) ? 'the hosted desktop (' + esc(d.hosting) + ')' : d.vpn === 'yes' ? 'an encrypted VPN' : 'an encrypted connection (VPN to be set up: action item)') + ' with MFA.', 'Remote devices must meet the same standards as office devices (updates, anti-virus, encryption, screen lock).', 'Public Wi-Fi is not used for PII without the VPN.']);
    else p('Remote access to PII is not permitted. Any future remote access must first be approved by the DSC and use an encrypted connection with MFA.');
    h.push('<h3>F. Connected devices</h3>');
    ul(['New devices are checked by the DSC before they connect to the office network and are added to Attachment C.', 'AutoRun is disabled for USB drives and removable media.', 'Printers and scanners have default passwords changed; their storage is wiped before disposal.', 'Drives are wiped with certified erasure or physically destroyed when devices are retired.']);
    h.push('<h3>G. Information security training</h3>');
    ul(['All staff are trained before they access PII, and every year before filing season, on: phishing and social engineering, these Rules of Behavior, handling paper and electronic PII, and how to report an incident.', 'Training dates are recorded in the training log (Attachment H).']);
    h.push('<h3>H. Use of artificial intelligence tools</h3>');
    if (ai.length) ul(['The Firm uses: ' + esc(ai.join(', ')) + '.', 'Staff must not enter Social Security numbers, account numbers, full names with tax details, or uploaded client documents into consumer AI tools.', 'Client information may be used only with business or enterprise AI services approved by the DSC whose terms say customer data is not used for training and is protected; those services are listed in Attachment G.', 'AI output used in client work is reviewed by a qualified person before it is relied on.']);
    else p('The Firm does not currently use AI tools for client work. Any AI tool must be approved by the DSC before use, and no client PII may be entered into consumer AI tools.');

    sec('VII. Implementation');
    p('This plan is effective <strong>' + eff + '</strong> and was adopted by ' + firm + ' to comply with the Gramm-Leach-Bliley Act, the FTC Safeguards Rule (16 CFR Part 314), and applicable ' + esc(d.state || 'state') + ' law on the protection of personal information.');
    h.push('<table class="sig"><tr><td>Signature: ____________________________<br>' + esc(d.owner) + ', ' + esc(d.ownerTitle) + '<br>Date: ______________</td><td>Signature: ____________________________<br>' + esc(dsc) + ', Data Security Coordinator<br>Date: ______________</td></tr></table>');
    br();

    sec('Incident Response and Breach Notification Plan');
    p('If anyone suspects that PII was lost, stolen or accessed without authorization, tell ' + esc(dsc) + ' immediately. The DSC leads these steps:');
    h.push('<ol>' + [
      '<strong>Contain.</strong> Disconnect affected devices from the network (do not turn them off). Change passwords from a clean device. Disable compromised accounts. Stop e-filing until the risk is understood.',
      '<strong>Report to the IRS.</strong> Contact the IRS Stakeholder Liaison for ' + esc(d.state || 'your state') + ' (irs.gov, search "Stakeholder Liaison local contacts"). The IRS can watch for fraudulent returns filed with your EFIN and clients\' data.',
      '<strong>Law enforcement.</strong> Report to the local police and the FBI (ic3.gov, or the local FBI field office).',
      '<strong>Tax software and vendors.</strong> Notify ' + esc(d.software || 'your tax software provider') + (d.hosting && /hosted|cloud/i.test(d.hosting) ? ', ' + esc(d.hosting) : '') + (d.it && !/owner/i.test(d.it) ? ', ' + esc(d.it) : '') + (d.insurance ? ' and ' + esc(d.insurance) : '') + '.',
      '<strong>State agencies.</strong> Email the Federation of Tax Administrators (StateAlert@taxadmin.org) to reach state tax agencies, and notify the ' + esc(d.state || 'state') + ' Attorney General and affected individuals as ' + esc(d.state || 'state') + ' breach-notification law requires.',
      '<strong>FTC.</strong> If unencrypted information of 500 or more consumers was acquired without authorization, notify the FTC through its online form as soon as possible and no later than 30 days after discovery (16 CFR 314.4(j)).',
      '<strong>Clients.</strong> The PIO (' + esc(pio) + ') handles all client and media communication. Offer guidance on Identity Protection PINs (irs.gov/ippin) and credit freezes.',
      '<strong>Monitor.</strong> Review e-Services EFIN activity and e-file acknowledgements daily until resolved; watch for returns you did not file.',
      '<strong>Review.</strong> Within 30 days, hold a post-incident review, record what happened in the incident log, and update this plan.'
    ].map((x) => '<li>' + x + '</li>').join('') + '</ol>');
    h.push('<h3>Emergency contacts</h3>');
    table(['Contact', 'Name / number', 'Notes'], [
      ['Data Security Coordinator', esc(dsc), ''], ['Public Information Officer', esc(pio), ''],
      ['IRS Stakeholder Liaison (' + esc(d.state || 'state') + ')', '', 'irs.gov: Stakeholder Liaison local contacts'],
      ['Tax software support', esc(d.software), ''], ['IT support', esc(d.it), ''], ['Cyber insurance', esc(d.insurance), ''], ['Attorney', esc(d.attorney), ''],
      ['Local police (non-emergency)', '', ''], ['FBI', '', 'ic3.gov'], ['FTC Safeguards notification', '', 'ftc.gov (500+ consumers, within 30 days)']]);
    br();

    sec('Attachment A: Record retention and disposal');
    table(['Record type', 'Keep for', 'Disposal method'], [
      ['Client tax returns and workpapers (electronic)', esc(d.retention) + ' years (minimum 3 years, IRC §6107)', 'Secure deletion; drives wiped or destroyed at retirement'],
      d.paper === 'yes' ? ['Client paper documents', 'Returned to client or kept ' + esc(d.retention) + ' years', esc(d.shred || 'Cross-cut shredding')] : null,
      ['Engagement letters and §7216 consents', esc(d.retention) + ' years', 'Secure deletion / shredding'],
      ['Employee records with PII', 'As required by employment law', 'Secure deletion / shredding'],
      ['Backups', 'Rolling per backup settings', 'Overwritten or encrypted media destroyed']].filter(Boolean));

    sec('Attachment B: Rules of behavior (all staff)');
    ul(['Do not click links or open attachments in unexpected emails, including ones that look like the IRS, a client or your tax software. Verify by phone using a number you already have.', 'Never share your password or MFA codes. The IRS and software vendors will never ask for them.', 'Lock your screen whenever you step away (Windows key + L / Control-Command-Q).', 'Use only Firm-approved devices and accounts for client work. No personal email, personal cloud storage or personal USB drives.', 'Do not install software without the DSC\'s approval.', 'Do not send PII by regular email or text. Use ' + esc(d.portal || 'encrypted files') + '.', 'Do not enter client PII into AI chat tools unless the DSC has approved the tool for client data.', 'Keep paper files locked when not in use; shred, never trash.', 'Report anything suspicious to ' + esc(dsc) + ' right away. Reporting a mistake quickly is always the right call.']);
    br();

    sec('Attachment C: Hardware inventory');
    table(['Device', 'Location', 'Data handled', 'Principal user', 'In service', 'Last checked'], (inv.length ? inv : [['', '', '']]).map((r) => r.concat(['', '', ''])));
    p('Personal devices may not store PII. Add new devices before they connect to the network; record retirement and wipe dates.');

    sec('Attachment D: Authorized access list');
    table(['Name', 'Role', 'Access level', 'Date granted', 'Date removed'], staff.map((s) => [esc(s.name), esc(s.role), esc(s.access), '', '']));
    br();

    sec('Attachment E: Employee and contractor acknowledgment');
    staff.forEach((s) => {
      h.push('<div class="ack"><p>I, <strong>' + esc(s.name) + '</strong> (' + esc(s.role) + '), have received and read the Written Information Security Plan of ' + firm + ', completed information security training, and agree to follow it and the Rules of Behavior. I understand that violations may result in discipline up to termination.</p><p>Signature: ____________________________ &nbsp; Date: ______________ &nbsp; Training date: ______________</p></div>');
    });
    br();

    sec('Attachment F: Risk assessment');
    p('Completed ' + eff + ' by ' + esc(dsc) + '. Re-assess at each annual review and after any material change (16 CFR 314.4(b)).');
    table(['Risk', 'Likelihood / impact', 'Current safeguards'], risks.map((r) => [esc(r[0]), r[1], r[2]]));

    sec('Attachment G: Service provider oversight');
    p('The Firm selects service providers capable of safeguarding PII, requires them by contract or written statement to do so, and reviews them periodically (16 CFR 314.4(f)).');
    table(['Provider', 'Service', 'Safeguards confirmed'], vendors.map((v) => [esc(v[0]), esc(v[1]), esc(v[2])]));
    h.push('<div class="box"><strong>Vendor assurance request (copy into an email):</strong><br>"' + firm + ' is required by the FTC Safeguards Rule to confirm that service providers with access to client information maintain appropriate safeguards. Please confirm in writing that your service protects our data with encryption in transit and at rest, access controls and multi-factor authentication, and that you will notify us promptly of any security incident affecting our data. A SOC 2 report or security statement is welcome."</div>');
    br();

    sec('Attachment H: Logs and forms');
    h.push('<h3>Annual review and report to owner</h3>');
    table(['Review date', 'Reviewed by', 'Changes made / risks found / test results', 'Signature'], [[eff, esc(dsc), 'Plan adopted', ''], [next, '', '', ''], ['', '', '', '']]);
    h.push('<h3>Training log</h3>');
    table(['Date', 'Topic', 'Attendees', 'Trainer'], [['', 'Annual security training (phishing, Rules of Behavior, incident reporting)', '', esc(dsc)], ['', '', '', '']]);
    h.push('<h3>Incident log</h3>');
    table(['Date found', 'What happened', 'PII involved?', 'Actions and notifications', 'Closed'], [['', '', '', '', ''], ['', '', '', '', '']]);
    h.push('<h3>MFA exception (only if unavoidable)</h3>');
    p('System: ____________________ Reason MFA cannot be used: ______________________________ Equivalent control in place: ______________________________ Approved by DSC: ____________________ Date: __________ Review by: __________');
    br();

    sec('FTC Safeguards Rule crosswalk');
    table(['16 CFR 314.4 element', 'Where this plan covers it'], [
      ['(a) Qualified Individual', 'Section IV (DSC: ' + esc(dsc) + ')'], ['(b) Written risk assessment', 'Attachment F'],
      ['(c)(1) Access controls', 'Section VI.B, Attachment D'], ['(c)(2) Data and systems inventory', 'Section V.A, Attachment C'],
      ['(c)(3) Encryption', 'Sections VI.C and VI.D'], ['(c)(4) Secure development', 'Not applicable (no in-house software)'],
      ['(c)(5) Multi-factor authentication', 'Section VI.B, Attachment H exception form'], ['(c)(6) Secure disposal', 'Attachment A'],
      ['(c)(7) Change management', 'Section VI.F'], ['(c)(8) Monitoring and logging', 'Section VI.A'],
      ['(d) Testing / monitoring', 'Section VI.A, annual review'], ['(e) Staff training', 'Section VI.G, Attachments E and H'],
      ['(f) Service provider oversight', 'Attachment G'], ['(g) Keep program current', 'Annual review, Attachment H'],
      ['(h) Incident response plan', 'Incident Response and Breach Notification Plan'], ['(i) Annual report to owner', 'Section IV, Attachment H'],
      ['(j) FTC notice, 500+ consumers, 30 days', 'Incident Response step 6']]);
    p('<em>Small-firm note: financial institutions that maintain customer information on fewer than 5,000 consumers are exempt from 314.4(b)(1), (d)(2), (h) and (i) under 16 CFR 314.6. This plan includes those elements anyway because IRS guidance expects them and they cost little to keep.</em>');
    p('<small>Prepared with WISP Ready (bilalhussain.dev/wisp-ready) from answers supplied by the Firm. A compliance aid, not legal advice. Review with your own advisor if your situation is unusual.</small>');
    return h.join('\n');
  }

  const CSS = 'body{font:11pt/1.45 Calibri,Arial,sans-serif;color:#111;max-width:760px;margin:24px auto;padding:0 16px}h1{font-size:22pt;margin:0 0 8px}h2{font-size:15pt;margin:22px 0 8px;border-bottom:1px solid #999}h3{font-size:12pt;margin:14px 0 6px}table{border-collapse:collapse;width:100%;margin:8px 0 14px}th,td{border:1px solid #888;padding:5px 7px;text-align:left;vertical-align:top;font-size:10pt}th{background:#eee}.box{border:1px solid #888;padding:10px 12px;margin:12px 0;background:#f6f6f6}.ack{border-bottom:1px dashed #999;padding:6px 0 10px}.sig td{border:0;padding:24px 8px 0}.pb{page-break-after:always}.wm{position:fixed;top:40%;left:0;right:0;text-align:center;font-size:72pt;color:rgba(200,0,0,.12);transform:rotate(-20deg);pointer-events:none}@media print{body{margin:0}}';

  function docHtml(d, forWord) {
    const title = 'WISP - ' + (d.firm || 'Firm');
    return '<html' + (forWord ? ' xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"' : '') + '><head><meta charset="utf-8"><title>' + esc(title) + '</title><style>' + CSS + '</style></head><body>' + (sample ? '<div class="wm">SAMPLE</div>' : '') + (sample ? build(d).split('<!--CUT-->')[0] + '<div class="box"><strong>The rest of the sample is hidden.</strong> The full plan continues with Sections V to VII, the Incident Response and Breach Notification Plan, and Attachments A to H (retention schedule, rules of behavior, hardware inventory, access list, staff acknowledgments, risk assessment, vendor oversight, logs and forms) plus the FTC Safeguards Rule crosswalk. Usually 15 to 20 pages.</div>' : build(d)) + '</body></html>';
  }

  function validate(d) {
    const miss = [];
    if (!d.firm) miss.push('firm name');
    if (!d.owner) miss.push('owner name');
    if (!d.state) miss.push('state');
    if (!d.software) miss.push('tax software');
    return miss;
  }

  function staffLimitOk(d) {
    if (plan === 'firm' || sample) return true;
    return staffRows(d).length <= 2;
  }

  function init() {
    $('#mode').textContent = sample ? 'Sample mode: the form is pre-filled with a made-up firm. Buy to build and download your own plan.' : (plan === 'firm' ? 'Firm plan: unlimited staff.' : 'Solo plan: up to 2 people with access to client data.');
    if (sample) { fill(SAMPLE); $('#dl').disabled = true; $('#pr').disabled = true; $('#buyrow').hidden = false; }
    else { $('[name=effective]').value = new Date().toISOString().slice(0, 10); try { const saved = localStorage.getItem('wisp-draft'); if (saved) fill(Object.assign({ ai: [] }, JSON.parse(saved))); } catch (e) {} }
    $('#wf').addEventListener('input', () => { if (!sample) { try { localStorage.setItem('wisp-draft', JSON.stringify(read())); } catch (e) {} } });
    $('#gen').addEventListener('click', (e) => {
      e.preventDefault();
      const d = read();
      const miss = validate(d);
      const msg = $('#msg');
      if (miss.length) { msg.textContent = 'Please fill in: ' + miss.join(', ') + '.'; msg.focus(); return; }
      if (!staffLimitOk(d)) { msg.innerHTML = 'The Solo plan covers up to 2 people. Remove extra staff lines or <a href="../#pricing">upgrade to the Firm plan</a>.'; msg.focus(); return; }
      msg.textContent = '';
      const fr = $('#preview');
      fr.srcdoc = docHtml(d, false);
      $('#out').hidden = false;
      if (!sample) { $('#dl').disabled = false; $('#pr').disabled = false; }
      $('#out').scrollIntoView({ behavior: 'smooth' });
    });
    $('#dl').addEventListener('click', () => {
      if (sample) return;
      const d = read();
      const blob = new Blob(['﻿', docHtml(d, true)], { type: 'application/msword' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'WISP-' + (d.firm || 'firm').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '') + '.doc';
      document.body.appendChild(a); a.click(); a.remove();
    });
    $('#pr').addEventListener('click', () => { if (sample) return; const fr = $('#preview'); fr.contentWindow.focus(); fr.contentWindow.print(); });
  }
  document.addEventListener('DOMContentLoaded', init);
})();
