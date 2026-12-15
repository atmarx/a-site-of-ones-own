/*
 * Invented data for the mock.  Northwinds University does not exist, and
 * neither does anyone or any site named here.
 *
 * The shape is the one the page would like the host to write.  It is the
 * desk's list as it stands (generated, night, rehearsed, dials, nodes, sites,
 * results) with five additions, each marked NEW.
 */
window.DASH = {
	host: { name: 'Research web hosting', institution: 'Northwinds University' },
	generated: '12 minutes',
	night: '2026-12-08 03:10 UTC',
	rehearsed: '2026-11-21',

	// One entry per dial, in the order they are read everywhere on the page.
	dials: [
		{ code: 'security', name: 'Security' },
		{ code: 'backups', name: 'Backups' },
		{ code: 'updates', name: 'Updates' },
		{ code: 'freshness', name: 'Content freshness' },
		{ code: 'links', name: 'Broken links', from: 'the link checker' },
		{ code: 'site', name: 'The site itself' },
	],

	nodes: [
		{ code: 'nu', parent: '', name: 'Northwinds University' },
		{ code: 'eng', parent: 'nu', name: 'College of Engineering' },
		{ code: 'mse', parent: 'eng', name: 'Materials Science and Engineering' },
		{ code: 'ece', parent: 'eng', name: 'Electrical and Computer Engineering' },
		{
			code: 'cas', parent: 'nu', name: 'College of Arts and Sciences',
			// NEW: a unit's welcome, as plain text, with who wrote it and when.
			welcome: {
				text: 'These are the research sites of the College of Arts and Sciences.  Each belongs to the group that runs it.  If you are starting a group site, the college web office will help you choose what goes on it before you ask for one.',
				by: 'Marta Lindqvist', on: '2026-12-02',
			},
		},
		{ code: 'chem', parent: 'cas', name: 'Chemistry' },
		{ code: 'bio', parent: 'cas', name: 'Biology' },
		{ code: 'hist', parent: 'cas', name: 'History' },
		{ code: 'lib', parent: 'nu', name: 'University Library' },
	],

	/*
	 * Per site.
	 * NEW  readings: one of fine, look, needs, or null for every dial.  null is
	 *      "no reading", which the page must not draw as fine.  Today the list
	 *      carries only notices, so a quiet dial and an unread one look alike.
	 * NEW  used_mb, quota_mb: numbers, so the space can be drawn.
	 * NEW  people[].standing: faculty, approver or proposer, from root's own
	 *      record and never from the site's list of users.
	 * NEW  old: the site's earlier names.   plugins, theme: what it runs.
	 */
	sites: [
		{
			domain: 'pallish.chem.northwinds.example', title: 'Pallish Group', node: 'chem', public: true,
			changed: '2026-12-06', ago: '2 days ago', used_mb: 1240, quota_mb: 5120,
			people: [
				{ name: 'Ines Pallish', standing: 'faculty' },
				{ name: 'Rafael Quist', standing: 'approver', since: '2026-11-18' },
				{ name: 'Dara Mbeki', standing: 'proposer', since: '2026-12-01' },
			],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'look', site: 'fine' },
			notices: [
				{ dial: 'links', level: 'look', text: '3 broken link(s).', link: '#' },
				{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' },
				{ dial: 'updates', level: 'info', text: 'Updated last night: the People plugin.' },
			],
			old: ['pallishlab.northwinds.example'], theme: 'Twenty Twenty-Five', plugins: 6,
		},
		{
			domain: 'solvation-school.chem.northwinds.example', title: 'Solvation Summer School', node: 'chem', public: true,
			changed: '2026-08-19', ago: '4 months ago', used_mb: 4710, quota_mb: 5120,
			people: [{ name: 'Ines Pallish', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'look' },
			notices: [
				{ dial: 'site', level: 'look', text: 'It has used 4.6 GB of its 5 GB.  Uploads stop when it is full.' },
				{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' },
			],
			old: [], theme: 'Twenty Twenty-Five', plugins: 4,
		},
		// NEW  wordpress: false marks a site built from files.  It has no dashboard; its next version is sent from its card.
		{
			domain: 'bench-notes.chem.northwinds.example', title: 'Pallish Group Bench Notes', node: 'chem', public: true, wordpress: false,
			changed: '', ago: '', used_mb: 38, quota_mb: 1024,
			people: [
				{ name: 'Ines Pallish', standing: 'faculty' },
				{ name: 'Rafael Quist', standing: 'approver', since: '2026-12-02' },
			],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [],
		},
		// NEW  publish: a site of files the host fetches.  The server it asks, and how the last try went.
		{
			domain: 'methods.chem.northwinds.example', title: 'Solvation Methods, Third Edition', node: 'chem', public: true, wordpress: false,
			changed: '', ago: '', used_mb: 212, quota_mb: 1024,
			publish: { server: 'builds.northwinds.example', published: '2026-12-04T15:00:00Z', tried: '2026-12-08T07:45:00Z', said: 'The server answered 404.', ok: false },
			people: [
				{ name: 'Tobias Arkwright', standing: 'faculty' },
				{ name: 'Ines Pallish', standing: 'approver', since: '2026-10-09' },
			],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', links: 'fine', site: 'fine' },
			notices: [],
			old: [],
		},
		{
			domain: 'seminars.chem.northwinds.example', title: 'Chemistry Seminar Series', node: 'chem', public: true,
			changed: '2026-12-07', ago: 'yesterday', used_mb: 310, quota_mb: 2048,
			people: [
				{ name: 'Tobias Selwick', standing: 'faculty' },
				{ name: 'Ines Pallish', standing: 'approver', since: '2026-10-03' },
			],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 5,
		},
		{
			domain: 'selwick.chem.northwinds.example', title: 'Selwick Lab', node: 'chem', public: true,
			changed: '2026-11-30', ago: '8 days ago', used_mb: 2210, quota_mb: 5120,
			people: [{ name: 'Tobias Selwick', standing: 'faculty' }, { name: 'Yusuf Arden', standing: 'approver', since: '2026-09-12' }],
			readings: { security: 'fine', backups: 'look', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'look', text: 'Its backup is late: the last good one was 2026-12-06.  The hosting team has been told.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 7,
		},
		{
			domain: 'crystallography.chem.northwinds.example', title: 'Crystallography Facility', node: 'chem', public: false,
			changed: '', ago: '', used_mb: 96, quota_mb: 5120,
			people: [{ name: 'Wen Castellano', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: null, site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Made since the last backup ran.  It is in the next one.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 4,
		},
		{
			domain: 'tanaka.bio.northwinds.example', title: 'Tanaka Lab', node: 'bio', public: true,
			changed: '2026-12-03', ago: '5 days ago', used_mb: 1830, quota_mb: 5120,
			people: [{ name: 'Jun Tanaka', standing: 'faculty' }, { name: 'Elodie Farr', standing: 'proposer', since: '2026-11-02' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 5,
		},
		{
			domain: 'wetland-station.bio.northwinds.example', title: 'Marrow Creek Wetland Station', node: 'bio', public: true,
			changed: '2025-10-14', ago: '14 months ago', used_mb: 3920, quota_mb: 10240,
			people: [{ name: 'Noor Haddad', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'needs', links: 'needs', site: 'fine' },
			notices: [
				{ dial: 'freshness', level: 'needs', text: 'Nothing published on it has been edited for 420 days.  Ask its owners whether it is still in use.' },
				{ dial: 'links', level: 'needs', text: '11 broken link(s), some on its front page.', link: '#' },
			],
			old: ['wetlands.northwinds.example'], theme: 'Twenty Twenty-Five', plugins: 9,
		},
		{
			domain: 'genomics-core.bio.northwinds.example', title: 'Genomics Core', node: 'bio', public: true,
			changed: '2026-11-21', ago: '17 days ago', used_mb: 640, quota_mb: 5120,
			people: [{ name: 'Lucan Odhiambo', standing: 'faculty' }, { name: 'Sanne Verhoeven', standing: 'approver', since: '2026-08-30' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 6,
		},
		{
			domain: 'bramford.hist.northwinds.example', title: 'The Bramford Archive Project', node: 'hist', public: true,
			changed: '2026-12-05', ago: '3 days ago', used_mb: 7410, quota_mb: 10240,
			people: [{ name: 'Margit Bramford', standing: 'faculty' }, { name: 'Caleb Whitlock', standing: 'approver', since: '2026-07-01' }, { name: 'Anneke Roos', standing: 'proposer', since: '2026-11-25' }],
			readings: { security: 'fine', backups: 'fine', updates: 'look', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'updates', level: 'look', text: "Last night's update failed for 1 thing(s).  The hosting team has been told why." }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 8,
		},
		{
			domain: 'valley-voices.hist.northwinds.example', title: 'Oral Histories of the Valley', node: 'hist', public: true,
			changed: '2026-06-02', ago: '6 months ago', used_mb: 5200, quota_mb: 10240,
			people: [{ name: 'Caleb Whitlock', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'look', links: 'look', site: 'fine' },
			notices: [
				{ dial: 'freshness', level: 'look', text: 'Nothing published on it has been edited for 189 days.  Is it still current?' },
				{ dial: 'links', level: 'look', text: '2 broken link(s).', link: '#' },
			],
			old: [], theme: 'Twenty Twenty-Five', plugins: 5,
		},
		{
			domain: 'research.cas.northwinds.example', title: 'Arts and Sciences Research Office', node: 'cas', public: true,
			changed: '2026-12-07', ago: 'yesterday', used_mb: 880, quota_mb: 5120,
			people: [{ name: 'Marta Lindqvist', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 6,
		},
		{
			domain: 'transom.mse.northwinds.example', title: 'Transom Materials Lab', node: 'mse', public: true,
			changed: '2026-12-01', ago: '7 days ago', used_mb: 2950, quota_mb: 5120,
			people: [{ name: 'Owen Transom', standing: 'faculty' }, { name: 'Halima Brandt', standing: 'approver', since: '2026-10-20' }],
			held: { reason: 'Files changed that the site did not change itself.  Held while the hosting team looks.', by: 'Devon Achterberg', via: 'desk' },
			readings: { security: 'needs', backups: 'fine', updates: 'fine', freshness: 'fine', links: null, site: 'fine' },
			notices: [{ dial: 'security', level: 'needs', text: 'The hosting team is looking at this site.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 7,
		},
		{
			domain: 'raman-ceramics.mse.northwinds.example', title: 'Raman Ceramics Group', node: 'mse', public: true,
			changed: '2026-11-12', ago: '26 days ago', used_mb: 1410, quota_mb: 5120,
			people: [{ name: 'Priya Raman', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 5,
		},
		{
			domain: 'okonkwo-photonics.ece.northwinds.example', title: 'Okonkwo Photonics', node: 'ece', public: true,
			changed: '2026-12-04', ago: '4 days ago', used_mb: 3310, quota_mb: 5120,
			people: [{ name: 'Adaeze Okonkwo', standing: 'faculty' }, { name: 'Stellan Yeo', standing: 'proposer', since: '2026-11-08' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 6,
		},
		{
			domain: 'embedded-teaching.ece.northwinds.example', title: 'Embedded Systems Teaching Lab', node: 'ece', public: false,
			changed: '2026-12-07', ago: 'yesterday', used_mb: 220, quota_mb: 5120,
			people: [{ name: 'Henrik Vasquez', standing: 'faculty' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: null, site: 'look' },
			notices: [{ dial: 'site', level: 'look', text: 'PHP stopped with a fatal error 3 time(s) in the past day.  The hosting team has been told.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 5,
		},
		{
			domain: 'makerspace.eng.northwinds.example', title: 'Engineering Makerspace', node: 'eng', public: true,
			changed: '2026-12-02', ago: '6 days ago', used_mb: 4100, quota_mb: 10240,
			people: [{ name: 'Gideon Marsh', standing: 'faculty' }, { name: 'Ottilie Brandvold', standing: 'approver', since: '2026-09-01' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 6,
		},
		{
			domain: 'digital-scholarship.lib.northwinds.example', title: 'Digital Scholarship Studio', node: 'lib', public: true,
			changed: '2026-12-06', ago: '2 days ago', used_mb: 1980, quota_mb: 5120,
			people: [{ name: 'Rosalind Achebe', standing: 'faculty' }, { name: 'Marta Lindqvist', standing: 'approver', since: '2026-11-25' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'fine', site: 'fine' },
			notices: [{ dial: 'backups', level: 'info', text: 'Backed up 2026-12-08, 14 nights kept.' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 7,
		},
		{
			domain: 'exhibits.lib.northwinds.example', title: 'Special Collections Exhibits', node: 'lib', public: true,
			changed: '2026-10-28', ago: '6 weeks ago', used_mb: 8650, quota_mb: 10240,
			people: [{ name: 'Rosalind Achebe', standing: 'faculty' }, { name: 'Piet Lambrecht', standing: 'approver', since: '2026-05-14' }],
			readings: { security: 'fine', backups: 'fine', updates: 'fine', freshness: 'fine', links: 'look', site: 'fine' },
			notices: [{ dial: 'links', level: 'look', text: '5 broken link(s).', link: '#' }],
			old: [], theme: 'Twenty Twenty-Five', plugins: 8,
		},
	],

	results: [
		{ at: '2026-12-08 09:40', by: 'Ines Pallish', action: 'publish', site: 'bench-notes.chem.northwinds.example', outcome: 'refused', detail: 'The archive has a PHP file in it.  A site of files runs nothing here, so the host will not write one.' },
		{ at: '2026-12-06 15:02', by: 'Ines Pallish', action: 'publish', site: 'bench-notes.chem.northwinds.example', outcome: 'done', detail: '' },
		{ at: '2026-12-08 07:14', by: 'Ines Pallish', action: 'invite', site: 'solvation-school.chem.northwinds.example', outcome: 'refused', detail: 'someone@outside.example is not an address an owner can invite here: only addresses ending in @northwinds.example.  For someone elsewhere, ask the hosting team.' },
		{ at: '2026-12-08 07:09', by: 'Ines Pallish', action: 'invite', site: 'pallish.chem.northwinds.example', outcome: 'done', detail: '' },
		{ at: '2026-12-08 04:52', by: 'Devon Achterberg', action: 'hold', site: 'transom.mse.northwinds.example', outcome: 'done', detail: '' },
		{ at: '2026-12-05 16:20', by: 'Devon Achterberg', action: 'release', site: 'exhibits.lib.northwinds.example', outcome: 'done', detail: '' },
		{ at: '2026-12-05 09:11', by: 'Devon Achterberg', action: 'hold', site: 'exhibits.lib.northwinds.example', outcome: 'done', detail: '' },
	],

	/*
	 * Requests for a new site.  A reader's own are on their viewer entry here
	 * (asks); on a host they are D.asks.  This is the hosting team's list:
	 * everything still open, with addresses and the note.
	 */
	site_requests: [
		// NEW: a site that exists elsewhere, to be moved here with help.  built: wordpress, files, other or unsure.
		{ id: 'R17', on: '2026-12-14', kind: 'move', name: 'Coastal Archaeology Field School', unit: 'hist', status: 'waiting', answer: '', answered: '', site: '', for: 'Ruth Abernethy', asked_by: 'Ruth Abernethy',
			address: 'https://fieldschool.example.org/', built: 'other', access: true, redirect: true, by_date: '2027-03-31',
			by: 'ruth.abernethy@northwinds.example', owner: 'ruth.abernethy@northwinds.example', helper: '', note: 'It is with an external hosting service, and the subscription runs out at the end of March.' },
		{ id: 'R16', on: '2026-12-09', kind: 'listed', name: 'Harrow Estuary Sediment Archive', unit: 'bio', status: 'waiting', answer: '', answered: '', site: '', for: 'Tamsin Orrell', asked_by: 'Tamsin Orrell',
			address: 'https://harrow-sediments.example.org/', line: 'Forty years of cores from the Harrow estuary, open to anyone.', listing: '',
			by: 'tamsin.orrell@northwinds.example', owner: 'tamsin.orrell@northwinds.example', helper: '', note: 'It has been on the consortium’s server since 2011 and will stay there.' },
		{ id: 'R15', on: '2026-12-08', kind: 'static', name: 'Solvation Methods Handbook', unit: 'chem', status: 'waiting', answer: '', answered: '', site: '', for: 'Ines Pallish', asked_by: 'Ines Pallish',
			by: 'ines.pallish@northwinds.example', owner: 'ines.pallish@northwinds.example', helper: 'dara.mbeki@northwinds.example', note: 'We keep the methods in a git repository already.  Would like it up before the January school.' },
		{ id: 'R14', on: '2026-12-07', kind: 'unsure', name: 'Aldersey Soil Carbon Group', unit: 'Biology', status: 'question', answer: 'Do you already keep the group’s pages anywhere, such as a GitHub repository or a shared folder?  If so, a site built from files may be less work than it sounds.', answered: '2026-12-08', site: '', for: 'Corin Aldersey', asked_by: 'Corin Aldersey',
			by: 'corin.aldersey@northwinds.example', owner: 'corin.aldersey@northwinds.example', helper: '', note: 'New group, three students starting in January.  Nobody here has made a website before.' },
		{ id: 'R13', on: '2026-12-05', kind: 'wordpress', name: 'Valley Voices Oral History, second series', unit: 'hist', status: 'approved', answer: '', answered: '2026-12-06', site: '', for: 'Caleb Whitlock', asked_by: 'Anneke Roos',
			by: 'anneke.roos@northwinds.example', owner: 'caleb.whitlock@northwinds.example', helper: 'anneke.roos@northwinds.example', note: '' },
	],

	/*
	 * NEW  site_people: what someone named on a unit sees of the people on a
	 *      site that is not their own.  'count': the owner by name and everyone
	 *      else as roles and a number.  'names': everyone by name.  Which one is
	 *      the institution's to choose (questions/q-people-unit-staff-see-site-
	 *      people.md); the mock shows either.  The hosting team and a site's own
	 *      people always see names.
	 */
	// NEW: every label in use on the host, offered to someone asking to help.
	team_labels: [ 'marketing', 'tech' ],
	site_people: 'count',

	/*
	 * NEW  viewer: who the page was cut for, and what kind of cut it is.  In the
	 * mock all three are here and a control picks one; on the host, root writes
	 * one list per person and the page never sees another's.
	 */
	viewers: {
		// Someone signing in for the first time, with no site and nothing asked.
		fresh: { name: 'Corin Aldersey', kind: 'researcher' },
		// The same person a day later: one request, and the hosting team has asked something.
		asked: { name: 'Corin Aldersey', kind: 'researcher', asks: [
			{ id: 'R14', on: '2026-12-07', kind: 'unsure', name: 'Aldersey Soil Carbon Group', unit: 'Biology', status: 'question', answer: 'Do you already keep the group’s pages anywhere, such as a GitHub repository or a shared folder?  If so, a site built from files may be less work than it sounds.', answered: '2026-12-08', site: '', for: 'Corin Aldersey', asked_by: 'Corin Aldersey' },
		] },
		// NEW: someone who chose the second door and is waiting for an answer.
		helping: { name: 'Dana Whitfield', kind: 'researcher', asks: [
			{ id: 'H3', on: '2026-12-14', kind: 'help', name: 'History', unit: 'hist', label: 'marketing', status: 'waiting' },
		] },
		// NEW: someone a lead sent back to the first door: their ask is closed, and the site form is open.
		sentback: { name: 'Ben Okafor', kind: 'researcher', asks: [
			{ id: 'H2', on: '2026-12-12', kind: 'help', name: 'Biology', unit: 'bio', status: 'other', answered: '2026-12-13', answered_by: 'Marta Lindqvist' },
		] },
		// NEW: someone moving a site in, waiting.
		moving: { name: 'Ruth Abernethy', kind: 'researcher', asks: [
			{ id: 'R17', on: '2026-12-14', kind: 'move', name: 'Coastal Archaeology Field School', unit: 'hist', status: 'waiting', answer: '', answered: '', site: '', for: 'Ruth Abernethy', asked_by: 'Ruth Abernethy', address: 'https://fieldschool.example.org/' },
		] },
		researcher: { name: 'Ines Pallish', kind: 'researcher', asks: [
			{ id: 'R15', on: '2026-12-08', kind: 'static', name: 'Solvation Methods Handbook', unit: 'chem', status: 'waiting', answer: '', answered: '', site: '', for: 'Ines Pallish', asked_by: 'Ines Pallish' },
			{ id: 'R9', on: '2026-08-11', kind: 'wordpress', name: 'Solvation Summer School', unit: 'chem', status: 'made', answer: '', answered: '2026-08-13', site: 'solvation-school.chem.northwinds.example', for: 'Ines Pallish', asked_by: 'Rafael Quist' },
			{ id: 'R6', on: '2026-06-02', kind: 'wordpress', name: 'Pallish Group Alumni', unit: 'chem', status: 'declined', answer: 'Alumni can have a page on the group’s own site.  A second site would be one more thing to keep true.', answered: '2026-06-03', site: '', for: 'Ines Pallish', asked_by: 'Ines Pallish' },
		] },
		// A group whose site lives elsewhere: one listing asked for and waiting, one already listed.
		listed: { name: 'Tamsin Orrell', kind: 'researcher', asks: [
			{ id: 'R16', on: '2026-12-09', kind: 'listed', name: 'Harrow Estuary Sediment Archive', unit: 'bio', status: 'waiting', answer: '', answered: '', site: '', for: 'Tamsin Orrell', asked_by: 'Tamsin Orrell',
				address: 'https://harrow-sediments.example.org/', line: 'Forty years of cores from the Harrow estuary, open to anyone.', listing: '',
				by: 'tamsin.orrell@northwinds.example', owner: 'tamsin.orrell@northwinds.example', helper: '', note: 'It has been on the consortium’s server since 2011 and will stay there.' },
			{ id: 'R11', on: '2026-10-02', kind: 'listed', name: 'Orrell Lab Field Notes', unit: 'bio', status: 'made', answer: '', answered: '2026-10-03', site: '', for: 'Tamsin Orrell', asked_by: 'Tamsin Orrell',
				address: 'https://orrell-fieldnotes.example.org/', line: 'What the lab saw on each field season, since 2009.', listing: 'L4',
				by: 'tamsin.orrell@northwinds.example', owner: 'tamsin.orrell@northwinds.example', helper: '', note: '' },
		] },
		/*
		 * NEW  team: the reader's place among the people named on units.  The
		 *      tree knows addresses; a name is shown only when the host has one.
		 *      label is the institution's own word for what someone is there
		 *      for, shown as it is kept.
		 *        lead     the reader leads here, and the day they were last affirmed.
		 *        named    for a lead only: everyone named on their unit and on
		 *                 each beneath it, with who named them and the day.
		 *        asking   NEW, for a lead only: each person who signed in and
		 *                 asked to be named on a unit the reader leads over.
		 *                 Name and address are the sign-in's; label and note
		 *                 are theirs.  Answered yes, no, or other (a site of
		 *                 their own instead).
		 *        waiting  for a lead only: each yes that counts a day after
		 *                 it was given (asked), until a lead over it or the
		 *                 hosting team takes it back.  counts is when, in UTC.
		 *        leads    for someone named who does not lead: the nearest lead
		 *                 over them, so they know whom to ask.
		 *        labels   every label in use on the host, to choose from.
		 */
		college: { name: 'Marta Lindqvist', address: 'marta.lindqvist@northwinds.example', kind: 'college', root: 'cas', above: ['Northwinds University'], may_welcome: true,
			team: {
				lead: { on: 'cas', affirmed: '2026-03-02' },
				labels: [ 'marketing', 'tech' ],
				// NEW: true when this host sends mail (it has a relay), so a naming tells the person and the leads over the unit.
				mail: true,
				asking: [
					{ id: 'H3', on: 'hist', address: 'dana.whitfield@northwinds.example', name: 'Dana Whitfield', label: 'marketing', asked: '2026-12-14', note: 'I started as the college’s communications coordinator in November.' },
					{ id: 'H5', on: 'bio', address: 'theo.marchetti@northwinds.example', name: 'Theo Marchetti', label: '', asked: '2026-12-14', note: '' },
				],
				named: [
					{ on: 'cas', address: 'marta.lindqvist@northwinds.example', name: 'Marta Lindqvist', label: 'marketing', lead: true, by: 'the hosting team', day: '2025-09-01' },
					{ on: 'cas', address: 'olu.adeyemi@northwinds.example', name: 'Olu Adeyemi', label: 'tech', by: 'the hosting team', day: '2025-09-01' },
					{ on: 'chem', address: 'priya.ramdas@northwinds.example', name: 'Priya Ramdas', label: 'tech', by: 'marta.lindqvist@northwinds.example', day: '2026-11-20', via: 'desk' },
					{ on: 'hist', address: 'jonah.feld@northwinds.example', name: 'Jonah Feld', label: 'marketing', by: 'marta.lindqvist@northwinds.example', day: '2026-10-04', via: 'desk' },
				],
				waiting: [
					{ on: 'bio', address: 'sabine.oyelaran@northwinds.example', label: 'tech', by: 'marta.lindqvist@northwinds.example', asked: '2026-12-14 09:40', counts: '2026-12-15 09:40' },
					// A yes from a lead over the reader's unit, not from the reader: it is shown, and the reader can take it back.
					{ on: 'chem', address: 'kit.moran@northwinds.example', by: 'eamon.voss@northwinds.example', asked: '2026-12-14 16:05', counts: '2026-12-15 16:05' },
				],
			} },
		// Someone named on a unit who does not lead it: the lead over them, and nothing to change.
		named: { name: 'Priya Ramdas', address: 'priya.ramdas@northwinds.example', kind: 'college', root: 'chem', above: [ 'Northwinds University', 'College of Arts and Sciences' ],
			team: {
				me: { on: 'chem', label: 'tech', by: 'marta.lindqvist@northwinds.example', day: '2026-11-20' },
				leads: [ { on: 'cas', address: 'marta.lindqvist@northwinds.example', name: 'Marta Lindqvist' } ],
			} },
		whole: { name: 'Devon Achterberg', kind: 'whole', root: 'nu', may_hold: true },
	},
};

/*
 * NEW  views, on a site the host counts: page views by day for the last
 *      thirty days, oldest first, and the night they run to.  A day before the
 *      site was counted is null, which is not the same as a day nobody read
 *      it.  A site with no "views" is one the host does not count.
 * NEW  details, by address: what the page about one site is given beside
 *      that.  Visitors by day, the most read pages, and where readers came
 *      from, longest first.  On a host only the one site asked for is sent,
 *      as "detail" with its "site".
 *
 * The mock makes its figures up from each site's address, the same every
 * time.  A site that is not public, or is built from files, has none.
 */
( function () {
	const D = window.DASH;
	D.details = {};
	const PAGES = [ '/', '/people/', '/publications/', '/research/', '/news/', '/join-us/', '/contact/' ];
	const FROM = [ 'A search engine', 'No site named (typed or bookmarked)', 'scholar.google.com', 'www.northwinds.example', 'orcid.org', 'en.wikipedia.org' ];
	D.sites.forEach( ( site, at ) => {
		if ( ! site.public || false === site.wordpress || site.held ) {
			return;
		}
		// A small generator seeded by the address, so a site's figures do not change between loads.
		let seed = [ ...site.domain ].reduce( ( a, ch ) => ( a * 31 + ch.charCodeAt( 0 ) ) >>> 0, 7 );
		const next = () => ( seed = ( seed * 1664525 + 1013904223 ) >>> 0 ) / 4294967296;
		const size = 4 + Math.floor( next() * next() * 90 ), spike = Math.floor( next() * 30 ), young = 5 === at % 7 ? 17 : 0;
		const until = new Date( '2026-12-08T00:00:00Z' );
		const days = Array.from( { length: 30 }, ( _, i ) => {
			if ( i < young ) {
				return null;
			}
			const weekday = new Date( until - ( 29 - i ) * 86400000 ).getUTCDay();
			const rest = 0 === weekday || 6 === weekday ? 0.35 : 1;
			return Math.round( size * rest * ( 0.5 + next() ) * ( i === spike ? 3.2 : 1 ) );
		} );
		site.views = { until: '2026-12-08', days };
		const all = days.reduce( ( a, b ) => a + ( b || 0 ), 0 );
		const share = ( names, shares ) => names.map( ( name, i ) => ( { name, views: Math.round( all * shares[ i ] ) } ) ).filter( ( r ) => r.views ).sort( ( a, b ) => b.views - a.views );
		D.details[ site.domain ] = {
			visitors: days.map( ( n ) => null === n ? null : Math.round( n * ( 0.55 + next() * 0.2 ) ) ),
			pages: share( PAGES, [ 0.34, 0.22, 0.17, 0.11, 0.08, 0.05, 0.03 ] ),
			from: share( FROM, [ 0.41, 0.27, 0.14, 0.09, 0.06, 0.03 ] ),
		};
	} );
}() );
