/*
 * Draws the dash from the list it is handed: a host's, cut for one reader, or
 * the mock's data.js, which carries several readers.  The page says the short
 * thing.  What explains it sits behind a small button, and what is not the
 * reader's first question is folded; both are <details>, so they open with no
 * script at all.
 */
( function () {
	const D = window.DASH;
	const ask = new URLSearchParams( location.search );
	// On a host the list is cut for one person and says who: D.viewer.  The
	// mock carries three and a control picks one.
	const who = D.viewer ? D.viewer.kind : ( D.viewers[ ask.get( 'who' ) ] ? ask.get( 'who' ) : 'whole' );
	const me = D.viewer || D.viewers[ who ];

	const esc = ( s ) => String( s ).replace( /[&<>"]/g, ( c ) => ( { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ c ] ) );
	const WORD = { fine: 'Fine', look: 'Look at', needs: 'Needs someone', none: 'No reading' };
	const RANK = { fine: 0, none: 1, look: 2, needs: 3 };
	const STANDING = { faculty: 'Research group leader', approver: 'Approver', proposer: 'Proposer' };
	const plural = ( n, one, many ) => n + ' ' + ( 1 === n ? one : many );

	// The four marks.  The shape is the reading; the color only agrees with it.
	const SHAPE = {
		fine: '<circle cx="8" cy="8" r="5.25" fill="currentColor"/>',
		look: '<path d="M8 2.6 14 13H2Z" fill="currentColor" fill-opacity=".16" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
		needs: '<rect x="2.5" y="2.5" width="11" height="11" rx="1.5" fill="currentColor"/>',
		none: '<path d="M4 8h8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
	};
	function mark( level, said, count ) {
		return '<span class="mark mark-' + level + '"><svg viewBox="0 0 16 16" aria-hidden="true">' + SHAPE[ level ] + '</svg>'
			+ ( count ? '<span class="mark-n" aria-hidden="true">' + count + '</span>' : '' )
			+ '<span class="vh">' + esc( said ) + '</span></span>';
	}

	// Words that explain, kept behind a small button.  A <details>, so it opens with no script.
	const info = ( about, html, end ) => '<details class="info' + ( end ? ' info-end' : '' ) + '"><summary><span class="vh">About ' + esc( about ) + '</span></summary><div class="info-say">' + html + '</div></details>';
	// A part of the page folded to one line.
	const fold = ( name, count, html, shown ) => '<details class="fold"' + ( shown ? ' open' : '' ) + '><summary><span class="fold-name">' + name + '</span>'
		+ ( count ? '<span class="fold-n">' + count + '</span>' : '' ) + '<span class="chev" aria-hidden="true"></span></summary><div class="fold-in">' + html + '</div></details>';

	// A piece that is not on the page yet, drawn in pencil.  Never a control: what it waits on is behind its button.
	const pencil = ( name, waits ) => '<li class="pencil"><span class="pencil-name">' + esc( name ) + '</span>' + info( name, esc( waits ) ) + '</li>';

	/* ---- the cut.  On the host, root does this and the page never sees the rest. ---- */
	const kids = {};
	D.nodes.forEach( ( n ) => ( kids[ n.parent ] = kids[ n.parent ] || [] ).push( n ) );
	const under = ( code ) => [ code ].concat( ...( kids[ code ] || [] ).map( ( k ) => under( k.code ) ) );
	// The host says which sites are the reader's own, and at what level; two people can share a name.
	const standing = ( site ) => site.yours || ( D.viewer ? undefined : ( site.people.find( ( p ) => p.name === me.name ) || {} ).standing );
	const sites = 'researcher' === me.kind
		? D.sites.filter( standing )
		: D.sites.filter( ( s ) => under( me.root ).includes( s.node ) );
	// Someone named on a unit can also have a standing on a site of their own, in the unit or outside it.
	// Those are drawn first, as theirs; the unit's count, dials, map and outline stay the unit's.
	const mine = 'researcher' === me.kind ? [] : D.sites.filter( standing );
	const apart = mine.filter( ( s ) => ! sites.includes( s ) );
	// On a host the list of what was asked is already cut for the reader.  The mock cuts it here.
	const asked = D.viewer || 'whole' === me.kind ? D.results : D.results.filter( ( r ) => r.by === me.name );
	// Requests for a new site: the reader's own, newest first; and for the hosting team, everything still open.
	const asks = ( D.viewer ? D.asks : me.asks ) || [];
	const queue = ( D.viewer || 'whole' === me.kind ? D.site_requests : [] ) || [];
	const OPEN = [ 'waiting', 'question', 'approved' ];
	const open = asks.filter( ( a ) => OPEN.includes( a.status ) );
	// Someone with no site: the page is the welcome and the form, and little else.
	const fresh = 'researcher' === me.kind && ! sites.length;
	// What an institution fills in.  The host may hand over its own; these are the words for a host that does not.
	const BUILT = { wordpress: 'WordPress', files: 'Plain files or a site generator', other: 'Something else: a hosting service’s own site builder, or another system', unsure: 'Not sure' };
	const SAYS = Object.assign( { within: 'two working days', suggest: 'Zensical', also: 'MkDocs, Hugo and Jekyll', leader: 'Research group leader' }, D.words );
	// What the person a site belongs to is called here: a word the institution may set.  STANDING.faculty is that
	// word as a label; leader is the same word inside a sentence, where "PI" keeps its capitals and "Research group leader" does not.
	STANDING.faculty = SAYS.leader;
	const leader = /^.[A-Z]/.test( SAYS.leader ) ? SAYS.leader : SAYS.leader.charAt( 0 ).toLowerCase() + SAYS.leader.slice( 1 );

	const reading = ( site, dial ) => site.readings[ dial.code ] || 'none';
	function worst( list, dial ) {
		let level = 'fine', count = 0;
		list.forEach( ( s ) => {
			const r = reading( s, dial );
			if ( RANK[ r ] > RANK[ level ] ) {
				level = r;
				count = 0;
			}
			if ( r === level ) {
				count++;
			}
		} );
		return { level, count };
	}
	const strip = ( list, counts ) => '<span class="strip">' + D.dials.map( ( dial ) => {
		const w = worst( list, dial );
		const said = dial.name + ': ' + WORD[ w.level ].toLowerCase() + ( counts && 'fine' !== w.level ? ', ' + plural( w.count, 'site', 'sites' ) : '' );
		return mark( w.level, said, counts && 'fine' !== w.level ? w.count : 0 );
	} ).join( '' ) + '</span>';

	// The same readings in words, for a screen too narrow for the columns.
	const words = ( list, counts ) => {
		const said = D.dials.map( ( dial ) => {
			const w = worst( list, dial );
			return 'fine' === w.level ? '' : '<span class="word">' + mark( w.level, WORD[ w.level ] ) + esc( dial.name ) + ( counts ? ' ' + w.count : '' ) + '</span>';
		} ).join( '' );
		return '<span class="words" aria-hidden="true">' + ( said || '<span class="word word-fine">' + mark( 'fine', '' ) + 'Every dial fine</span>' ) + '</span>';
	};

	const gb = ( mb ) => ( mb / 1024 ).toFixed( mb < 10240 ? 1 : 0 ).replace( /\.0$/, '' );
	function space( site ) {
		const part = Math.round( 100 * site.used_mb / site.quota_mb );
		const level = part >= 97 ? 'needs' : part >= 85 ? 'look' : 'fine';
		return '<span class="space space-' + level + '"><span class="space-bar" aria-hidden="true"><span style="width:' + part + '%"></span></span>'
			+ '<span class="space-said">' + gb( site.used_mb ) + ' of ' + gb( site.quota_mb ) + ' GB</span></span>';
	}
	/* ---- who is reading: page views by day, as the host's counting service has them ---- */
	const sum = ( list ) => list.reduce( ( a, b ) => a + ( b || 0 ), 0 );
	const count = ( n ) => Number( n ).toLocaleString( 'en' );
	const MONTHS = [ 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec' ];
	// The day a bar stands for.  The last bar is the night the figures run to.
	const dayOf = ( until, back ) => {
		const d = new Date( until + 'T00:00:00Z' );
		d.setUTCDate( d.getUTCDate() - back );
		return d.getUTCDate() + ' ' + MONTHS[ d.getUTCMonth() ];
	};
	const counted = ( n ) => null !== n && undefined !== n;
	// A bar a day, oldest first, each against the site's own best day: the strip shows a shape and never a rank.
	// A day nobody read keeps a stub, so it is not mistaken for a day before counting began, which has no bar.
	// Drawn as SVG with attributes alone: nothing here needs a style written into the page.
	function bars( views, wide, tall, step, gap ) {
		const best = Math.max( 1, ...views.days.map( ( n ) => n || 0 ) ), last = views.days.length - 1;
		return '<svg class="bars" viewBox="0 0 ' + wide + ' ' + tall + '" aria-hidden="true">' + views.days.map( ( n, i ) => {
			if ( ! counted( n ) ) {
				return '';
			}
			const h = n ? Math.max( 2, Math.round( n / best * tall ) ) : 1.5;
			return '<rect' + ( n ? '' : ' class="none"' ) + ' x="' + ( i * step ) + '" y="' + ( tall - h ) + '" width="' + ( step - ( gap || 1 ) ) + '" height="' + h + '" rx="1">'
				+ '<title>' + dayOf( views.until, last - i ) + ': ' + count( n ) + ( 1 === n ? ' page view' : ' page views' ) + '</title></rect>';
		} ).join( '' ) + '</svg>';
	}
	// The page for one site is this page asked with the site's address, and back is this page without it.
	const there = ( domain ) => {
		const q = new URLSearchParams( location.search );
		domain ? q.set( 'views', domain ) : q.delete( 'views' );
		return q.toString() ? '?' + q : location.pathname;
	};
	const VIEWS_SAY = 'People signed in to the site are not counted, and no cookie is set.  The figures are what visitors’ browsers reported: enough to see whether anyone is reading.  Nothing is decided by them.';
	// One line on a site: thirty days as bars, the total in words, and the way to the page about it.
	// A site the host does not count has no line at all, and none in pencil either.
	function seen( site ) {
		if ( ! site.views ) {
			return '';
		}
		const n = sum( site.views.days );
		return '<div class="seen"><a class="seen-go" href="' + esc( there( site.domain ) ) + '">' + bars( site.views, 150, 28, 5 )
			+ '<span class="seen-say"><strong>' + count( n ) + '</strong> ' + ( 1 === n ? 'page view' : 'page views' ) + ' in ' + site.views.days.length + ' days'
			+ '<span class="vh">.  More about who is reading ' + esc( site.title ) + '</span></span></a>'
			+ info( 'page views', 'Counted by the host’s own counting service, up to ' + dayOf( site.views.until, 0 ) + '.  ' + VIEWS_SAY ) + '</div>';
	}
	// A list of names with a count each, longest first, each with a bar against the first.
	const tally = ( name, about, rows ) => '<section class="tally"><div class="h-row"><h2>' + esc( name ) + '</h2>' + info( name.toLowerCase(), esc( about ) ) + '</div><ol>'
		+ rows.map( ( r ) => '<li><span class="tally-name">' + esc( r.name ) + '</span><span class="tally-n">' + count( r.views ) + '</span>'
			+ '<svg class="tally-bar" viewBox="0 0 100 3" preserveAspectRatio="none" aria-hidden="true"><rect width="' + Math.max( 1, Math.round( 100 * r.views / Math.max( 1, rows[ 0 ].views ) ) ) + '" height="3"/></svg></li>' ).join( '' )
		+ '</ol></section>';
	// The page about one site's readers.  Only a site on the reader's own list is ever shown: on a host the rest is not in the list at all.
	function viewsPage( domain, home ) {
		const site = sites.concat( mine ).find( ( s ) => s.domain === domain );
		const back = '<a class="back" href="' + esc( there( '' ) ) + '"><span aria-hidden="true">‹</span> ' + esc( home ) + '</a>';
		if ( ! site || ! site.views ) {
			return '<main class="page page-views">' + back + '<div class="head"><h1>Page views</h1><p class="say-big">' + ( site ? 'The host does not count page views for ' + esc( site.title ) + '.' : 'That site is not on your list.' ) + '</p></div></main>';
		}
		const v = site.views, n = sum( v.days ), last = v.days.length - 1, had = v.days.filter( counted ).length;
		const more = D.detail && D.detail.site === domain ? D.detail : ( D.details || {} )[ domain ];
		const best = v.days.reduce( ( at, x, i ) => ( x || 0 ) > ( v.days[ at ] || 0 ) ? i : at, 0 );
		const figure = ( name, value, under ) => '<div><dt>' + name + '</dt><dd>' + value + ( under ? '<span class="small">' + under + '</span>' : '' ) + '</dd></div>';
		const figures = '<dl class="figures">' + figure( 'Page views', count( n ) )
			+ ( more && more.visitors ? figure( 'Visitors', count( sum( more.visitors ) ) ) : '' )
			+ figure( 'Busiest day', count( v.days[ best ] || 0 ), dayOf( v.until, last - best ) )
			+ figure( 'A day, on average', count( Math.round( n / Math.max( 1, had ) ) ) ) + '</dl>';
		const table = '<table class="views-table"><thead><tr><th scope="col">Day</th><th scope="col">Page views</th>' + ( more && more.visitors ? '<th scope="col">Visitors</th>' : '' ) + '</tr></thead><tbody>'
			+ v.days.map( ( x, i ) => counted( x ) ? '<tr><th scope="row">' + dayOf( v.until, last - i ) + '</th><td>' + count( x ) + '</td>' + ( more && more.visitors ? '<td>' + count( more.visitors[ i ] || 0 ) + '</td>' : '' ) + '</tr>' : '' ).reverse().join( '' )
			+ '</tbody></table>';
		return '<main class="page page-views">' + back
			+ '<div class="head"><h1>Page views</h1><p class="say-big">' + esc( site.title ) + ' was read ' + count( n ) + ( 1 === n ? ' time' : ' times' ) + ' in ' + ( had < v.days.length ? 'the ' + had + ' days it has been counted' : 'the last ' + v.days.length + ' days' ) + '.</p>'
			+ '<div class="lede">' + esc( site.domain ) + ', up to ' + dayOf( v.until, 0 ) + '.' + info( 'these figures', 'Counted by the host’s own counting service and fetched each night.  ' + VIEWS_SAY + '  A visitor is a browser, so one person on a phone and a laptop is two.' ) + '</div></div>'
			+ figures
			+ '<section class="views-chart"><h2 class="vh">Page views by day</h2>' + bars( v, 594, 120, 20, 6 )
			+ '<div class="views-axis" aria-hidden="true"><span>' + dayOf( v.until, last ) + '</span><span>' + dayOf( v.until, Math.round( last / 2 ) ) + '</span><span>' + dayOf( v.until, 0 ) + '</span></div>'
			+ fold( 'The same figures as a table', '', table ) + '</section>'
			+ ( more ? '<div class="tallies">'
				+ tally( 'Most read pages', 'The pages of this site that were opened most, by their address on the site.', more.pages || [] )
				+ tally( 'Where readers came from', 'The site a reader was on before this one.  A reader who typed the address or used a bookmark came from nowhere the browser names.', more.from || [] ) + '</div>'
				: '<p class="small views-none">Which pages were read, and where readers came from, have not been fetched for this site yet.</p>' )
			+ '</main>';
	}

	// The way to the site itself, as a visitor sees it.  On a host the address is the host's own word; the mock goes nowhere.
	const visit = ( site ) => '<a href="' + esc( D.viewer && site.visit ? site.visit : '#' ) + '">' + esc( site.domain ) + '</a>';
	const view = ( site ) => site.held ? '<span class="view view-held">On hold</span>'
		: '<span class="view' + ( site.public ? '' : ' view-not' ) + '">' + ( site.public ? 'Public' : 'Not yet public' ) + '</span>';
	const faculty = ( site ) => ( site.people.find( ( p ) => 'faculty' === p.standing ) || { name: 'nobody yet' } ).name;

	/* ---- one site, opened: what is not fine is said; the rest is folded ---- */
	function says( site, all ) {
		const out = D.dials.map( ( dial ) => {
			const level = reading( site, dial );
			if ( ! all && 'fine' === level ) {
				return '';
			}
			const mine = site.notices.filter( ( n ) => n.dial === dial.code );
			let text = mine.map( ( n ) => esc( n.text ) + ( n.link ? ' <a href="' + esc( n.link ) + '">See the report</a>' : '' ) ).join( '  ' );
			if ( 'none' === level ) {
				text = 'Nothing has been read for this site' + ( dial.from ? ': ' + esc( dial.from ) + ' has not reported on it.' : '.' );
			}
			return '<li class="say say-' + level + '">' + mark( level, '' ) + '<span class="say-dial">' + esc( dial.name ) + '</span>'
				+ '<span class="say-text"><span class="say-word">' + WORD[ level ] + ( text ? ':' : '.' ) + '</span> ' + text + '</span></li>';
		} ).join( '' );
		return out ? '<ul class="says">' + out + '</ul>' : '<p class="all-fine">' + mark( 'fine', '' ) + 'Every dial fine.</p>';
	}

	// What someone named on a unit sees of the people on a site that is not their own: the institution chooses.
	const sitePeople = D.viewer ? D.site_people : ( ask.get( 'people' ) || D.site_people );
	function people( site ) {
		const own = 'faculty' === standing( site );
		if ( 'college' === me.kind && ! standing( site ) && 'names' !== sitePeople ) {
			// The owner by name, and everyone else as their roles and a number.  Names stay with the site and the hosting team.
			const n = ( level ) => site.people.filter( ( p ) => level === p.standing ).length;
			const rest = [ [ 'approver', 'approvers' ], [ 'proposer', 'proposers' ] ].filter( ( [ one ] ) => n( one ) ).map( ( [ one, many ] ) => plural( n( one ), one, many ) );
			return '<ul class="people"><li><span class="person">' + esc( faculty( site ) ) + '</span><span class="standing">' + esc( SAYS.leader ) + '</span></li>'
				+ ( rest.length ? '<li><span class="standing">and ' + rest.join( ', ' ) + '</span></li>' : '' ) + '</ul>'
				+ '<div class="small">The others’ names are kept by the site and the hosting team.' + info( 'who is shown', 'Some of the people on a site are students, and the host cannot tell who.  So you are shown the ' + esc( leader ) + ' and a count.  If you need a name to sort something out, ask the hosting team: they look it up and record that they did.' ) + '</div>';
		}
		let out = '<ul class="people">' + site.people.map( ( p ) => '<li><span class="person">' + esc( p.name ) + '</span>'
			+ '<span class="standing">' + STANDING[ p.standing ] + ( p.since ? ', invited ' + esc( p.since ) : '' ) + '</span>'
			+ ( own && 'faculty' !== p.standing ? '<button type="button" class="link" data-ask="take-off" data-site="' + esc( site.domain ) + '" data-who="' + esc( p.address || '' ) + '" data-name="' + esc( p.name ) + '">Remove</button>' : '' ) + '</li>' ).join( '' ) + '</ul>';
		const last = asked.find( ( r ) => r.site === site.domain && ( 'invite' === r.action || 'take-off' === r.action ) );
		if ( own && last && 'done' !== last.outcome ) {
			out += '<p class="refused">' + mark( 'look', '' ) + '<span><strong>Refused, ' + esc( last.at ) + '.</strong>  ' + esc( last.detail || 'The host gave no reason.' ) + '</span></p>';
		}
		if ( own ) {
			out += '<details class="invite"><summary>Invite someone to this site</summary><form data-ask="invite" data-site="' + esc( site.domain ) + '" onsubmit="return false">'
				+ '<label class="field"><span>Their campus address</span><input type="email" name="who" required placeholder="' + esc( D.invite_hint || 'name@northwinds.example' ) + '"></label>'
				// A site of files has one level to give.  The choice is still a radio, made already, so the form is sent as any other.
				+ ( files( site ) ? '<p class="small one-level"><input type="radio" name="level-' + esc( site.domain ) + '" value="approver" checked hidden><b>They will be an approver:</b> they can publish a new version here.  A site built from files has no proposers.</p>'
					: '<fieldset class="levels"><legend>What they may do</legend>'
				+ '<label><input type="radio" name="level-' + esc( site.domain ) + '" value="proposer" checked> <span><b>Proposer</b> drafts and suggests changes.  Nothing they write is published until you or an approver says so.</span></label>'
				+ '<label><input type="radio" name="level-' + esc( site.domain ) + '" value="approver"> <span><b>Approver</b> publishes, and decides on what proposers send.</span></label></fieldset>' )
				+ '<div class="send"><button type="submit" class="button">Invite</button>'
				+ info( 'inviting someone', 'They will find this site on their own page the next time they sign in.  No mail is sent.' ) + '</div></form></details>';
		} else if ( standing( site ) ) {
			out += '<p class="small">Only a site’s ' + esc( leader ) + ' invites people to it.</p>';
		}
		return out;
	}

	function sheet( site ) {
		let asks = '';
		if ( me.may_hold ) {
			asks = site.held
				? '<div class="asks"><button type="button" class="button button-quiet" data-ask="release" data-site="' + esc( site.domain ) + '">Ask for release</button>' + info( 'release', 'You asked for this hold, so you can ask for its release.' ) + '</div>'
				// Asked for here, with its reason, on the page the reader is on.
				: '<details class="invite hold"><summary>Ask for a hold</summary><form data-ask="hold" data-site="' + esc( site.domain ) + '" onsubmit="return false">'
					+ '<label class="field"><span>Why, in a sentence the site’s owners can act on</span><input type="text" name="reason" maxlength="500" required></label>'
					+ '<div class="send"><button type="submit" class="button">Ask for the hold</button>'
					+ info( 'a hold', 'On hold, visitors get a holding page.  The site’s own people can still sign in, are shown your reason, and can put things right.  Nothing is deleted.  A hold stays until someone releases it.' ) + '</div></form></details>';
		}

		const facts = '<dl class="facts">'
			+ ( files( site ) ? ( version( site ) ? '<div><dt>Published</dt><dd>' + version( site ) + '</dd></div>' : '' )
				: '<div><dt>Last edited</dt><dd>' + ( site.changed ? esc( site.changed ) + ' <span class="small">' + esc( site.ago ) + '</span>' : 'Nothing published yet' ) + '</dd></div>' )
			+ '<div><dt>Space used</dt><dd>' + space( site ) + '</dd></div>'
			+ '<div><dt>In view</dt><dd>' + view( site ) + '</dd></div></dl>';
		const who = people( site );

		// A refusal opens the part it was asked in: a refusal nobody sees is a silence.
		return '<div class="sheet">'
			+ ( site.held ? '<p class="held"><strong>On hold.</strong>  ' + esc( site.held.reason ) + '  Asked for by ' + esc( site.held.by ) + '.</p>' : '' )
			+ says( site, false ) + seen( site )
			+ '<div class="folds">'
			+ fold( 'All ' + D.dials.length + ' readings', '', says( site, true ) + facts )
			+ fold( 'Who has access', site.people.length, who, who.includes( 'class="refused"' ) )
			+ '</div>' + asks + '</div>';
	}

	/* ---- a site as a row of the outline ---- */
	// The row is the fold's button, and a button holds no link: the address is words here, and the way to the
	// site is the same address, a link, as the opened sheet's first line.  Each cell says its column's name to a
	// screen reader, as the column heads are drawn for the eye alone.
	const row = ( site ) => '<details id="site-' + esc( site.domain ) + '" class="site' + ( site.held ? ' site-held' : '' ) + '"><summary class="row">'
		+ '<span class="cell-name"><span class="site-title">' + esc( site.title ) + ( site.held || ! site.public ? ' ' + view( site ) : '' ) + '</span><span class="site-where">' + esc( site.domain ) + '</span></span>'
		+ '<span class="cell-who"><span class="vh">Who runs it: </span>' + esc( faculty( site ) ) + '</span>'
		// A site of files is published, not edited: the column says which kind it is, never "Not yet".
		+ '<span class="cell-edited"><span class="vh">Last edited: </span>' + ( site.changed ? esc( site.ago ) : ( files( site ) ? 'Files' : 'Not yet' ) ) + '</span>'
		+ strip( [ site ], false ) + words( [ site ], false ) + '<span class="cell-space"><span class="vh">Space used: </span>' + space( site ) + '</span>'
		+ '<span class="chev" aria-hidden="true"></span></summary>'
		+ sheet( site ).replace( '<div class="sheet">', '<div class="sheet"><p class="site-visit">' + visit( site ) + '</p>' ) + '</details>';

	function branch( node, depth ) {
		const all = sites.filter( ( s ) => under( node.code ).includes( s.node ) );
		const here = sites.filter( ( s ) => s.node === node.code );
		const needs = all.filter( ( s ) => D.dials.some( ( d ) => 'needs' === reading( s, d ) ) || s.held ).length;
		const said = plural( all.length, 'site', 'sites' ) + ( needs ? ', ' + needs + ( 1 === needs ? ' needs someone' : ' need someone' ) : '' );
		// The top of the tree is open.  Below it, a unit opens by itself only when something under it needs someone.
		return '<details class="unit unit-' + depth + '"' + ( 0 === depth || needs ? ' open' : '' ) + '><summary class="row row-unit">'
			+ '<span class="cell-name"><span class="unit-name">' + esc( node.name ) + '</span><span class="unit-said">' + said + '</span></span>'
			+ strip( all, true ) + words( all, true ) + '<span class="chev" aria-hidden="true"></span></summary><div class="unit-in">'
			+ ( all.length ? '' : '<p class="small empty">No sites here yet.</p>' )
			+ here.map( row ).join( '' ) + ( kids[ node.code ] || [] ).map( ( k ) => branch( k, depth + 1 ) ).join( '' ) + '</div></details>';
	}

	/* ---- the head: what the page has to say, then the dials ---- */
	const wants = ( s ) => s.held || D.dials.some( ( d ) => 'needs' === reading( s, d ) );
	function headline() {
		const q = asks.some( ( a ) => 'question' === a.status );
		if ( fresh ) {
			// Asking to help is answered by a lead over the unit, or by the hosting team where it has none.
			if ( helping ) {
				return 'approved' === helping.status ? 'You have a yes.  It counts tomorrow.' : 'Your request is waiting for an answer.';
			}
			return q ? 'The hosting team has a question for you.'
				: asks.some( ( a ) => 'approved' === a.status ) ? 'Your site is approved, and being made.'
					: open.length ? 'Your request is with the hosting team.' : 'Every research group can have a website of its own here.';
		}
		return quiet() + ( q ? '  The hosting team has a question about a site you asked for.' : '' );
	}
	function quiet() {
		const needs = sites.filter( wants ).length;
		const look = sites.filter( ( s ) => ! wants( s ) && D.dials.some( ( d ) => 'look' === reading( s, d ) ) ).length;
		const own = apart.filter( wants ).length;
		const yours = 'researcher' === me.kind ? ' of yours' : '';
		const looks = look ? plural( look, 'site' + yours + ' wants a look.', 'sites' + yours + ' want a look.' ) : '';
		// The reader's own sites outside the unit are not in its count, so they are said apart.
		const mineSaid = ! own ? '' : 1 === apart.length ? 'Your own site needs someone' : plural( own, 'of your own sites needs someone', 'of your own sites need someone' );
		if ( needs ) {
			return plural( needs, 'site' + yours + ' needs someone.', 'sites' + yours + ' need someone.' ) + ( look ? '  ' + plural( look, 'more wants a look.', 'more want a look.' ) : '' )
				+ ( own ? '  ' + mineSaid + ' too.' : '' );
		}
		if ( own ) {
			return mineSaid + '.  ' + ( looks || 'The rest is quiet.' );
		}
		return look ? 'Nothing needs you.  ' + looks : 'All quiet.';
	}
	function tiles() {
		const legend = '<span class="legend">' + [ 'fine', 'look', 'needs', 'none' ].map( ( l ) => '<span>' + mark( l, '' ) + WORD[ l ] + '</span>' ).join( '' ) + '</span>'
			+ ( 1 < sites.length ? 'Each dial shows the worst reading among these ' + sites.length + ' sites, and how many share it.' : 'What the host’s nightly check found on each dial.' );
		return '<div class="dials"><ol>' + D.dials.map( ( dial ) => {
			const n = { needs: 0, look: 0, none: 0, fine: 0 };
			sites.forEach( ( s ) => n[ reading( s, dial ) ]++ );
			const level = n.needs ? 'needs' : n.look ? 'look' : 'fine';
			const parts = [];
			if ( n.needs ) {
				parts.push( plural( n.needs, 'site needs someone', 'sites need someone' ) );
			}
			if ( n.look ) {
				parts.push( n.look + ' to look at' );
			}
			if ( ! parts.length ) {
				parts.push( 'fine on ' + ( n.fine === sites.length ? ( 1 === n.fine ? 'your site' : 'all ' + n.fine ) : n.fine ) );
			}
			if ( n.none ) {
				parts.push( n.none + ' with no reading' );
			}
			// One mark, the name, and a count when there is more than one site.  The sentence is the mark's own words.
			const said = dial.name + ': ' + parts.join( ', ' ) + '.';
			const count = n.needs || n.look;
			return '<li class="dial dial-' + level + '" title="' + esc( said ) + '">' + mark( level, said ) + '<span class="dial-name" aria-hidden="true">' + esc( dial.name ) + '</span>'
				+ ( count && 1 < sites.length ? '<span class="dial-n" aria-hidden="true">' + count + '</span>' : '' ) + '</li>';
		} ).join( '' ) + '</ol>' + info( 'the dials', legend, true ) + '</div>';
	}

	function welcome() {
		const unit = D.nodes.find( ( n ) => n.code === me.root );
		// Someone who may write a unit's welcome is shown where it goes even before there is one.
		if ( 'college' !== me.kind || ! unit || ( ! unit.welcome && ! me.may_welcome ) ) {
			return '';
		}
		const w = unit.welcome || { text: '' };
		const about = info( 'the welcome', 'The unit’s own words.  They are shown here, above the list, with the writer’s name and the day.' );
		return '<section class="welcome">'
			+ ( w.text ? '<p class="welcome-text">' + esc( w.text ) + '</p><div class="small welcome-by">' + esc( w.by ) + ', ' + esc( w.on ) + about + '</div>'
				: '<div class="small welcome-by">Nobody has written a welcome for ' + esc( unit.name ) + ' yet.' + about + '</div>' )
			+ ( me.may_welcome ? '<details class="welcome-edit"><summary>' + ( w.text ? 'Change the welcome' : 'Write the welcome' ) + '</summary><form data-ask="welcome" data-node="' + esc( unit.code ) + '" onsubmit="return false">'
				+ '<label class="field"><span>The welcome, in plain text</span><textarea name="text" rows="4" maxlength="600">' + esc( w.text ) + '</textarea></label>'
				+ '<div class="send"><button type="submit" class="button">Save the welcome</button>' + info( 'writing the welcome', 'Up to 600 characters.  No links or formatting.  It is shown above this list with your name and the day.' ) + '</div></form></details>' : '' ) + '</section>';
	}

	/* ---- the people named on a unit: for a lead, who they are and how to change it; for anyone else named, whom to ask ---- */
	function team() {
		const t = me.team;
		if ( ! t || 'researcher' === me.kind ) {
			return '';
		}
		const unitName = ( code ) => ( D.nodes.find( ( n ) => n.code === code ) || { name: code } ).name;
		// The tree knows an address.  A name is shown when the host has one, with the address beside it.
		const person = ( p ) => '<span class="person">' + esc( p.name || p.address ) + '</span>' + ( p.name ? '<span class="small team-at">' + esc( p.address ) + '</span>' : '' );
		const tag = ( label ) => label ? '<span class="team-tag">' + esc( label ) + '</span>' : '';
		// Said to a screen reader after a button's word, so "No" is "No: Dana Whitfield" and not one of six the same.
		const about = ( p ) => '<span class="vh">: ' + esc( p.name || p.address ) + '</span>';
		const whom = ( by ) => by === me.address ? 'you' : esc( by );
		const utc = ( moment ) => esc( moment ) + ' UTC';

		if ( ! t.lead ) {
			// Named, not a lead: where, as what, and whom to ask.  Nothing to change here.
			const lead = ( t.leads || [] )[ 0 ];
			return '<section class="team team-named"><div>You are named on ' + esc( unitName( t.me.on ) ) + ( t.me.label ? ' for ' + tag( t.me.label ) : '' ) + ( t.me.day ? ', since ' + esc( t.me.day ) : '' ) + '.'
				+ ( lead ? '  Your lead is <span class="person">' + esc( lead.name || lead.address ) + '</span>' + ( lead.on !== t.me.on ? ', of ' + esc( unitName( lead.on ) ) : '' ) + '.' : '' )
				+ info( 'being named', 'It lets you read every site under ' + esc( unitName( t.me.on ) ) + ' here, and ask for a hold on one.  Nothing on a site can be changed from this page.  '
					+ ( lead ? esc( lead.name || lead.address ) + ' (' + esc( lead.address ) + ') leads over you: ask them if something about being named is wrong.  ' : '' )
					+ 'A lead over ' + esc( unitName( t.me.on ) ) + ' or the hosting team can take you off.', true ) + '</div></section>';
		}

		const named = t.named || [], waiting = t.waiting || [];
		const order = under( me.root );
		// A naming asked by someone else is the one the reader would not expect, so the part opens by itself for it.
		const surprise = waiting.some( ( w ) => w.by !== me.address );
		// The (i) is beside the heading, never in it: inside, the heading's name would be the whole folded paragraph.
		const wait = waiting.length ? '<div class="team-head"><h3>Waiting a day</h3>' + info( 'waiting', 'A yes counts a day after it is given, so the other leads over that unit and the hosting team can still say no.  Until then any of them can take it back.' ) + '</div>'
			+ '<ul class="team-list">' + waiting.map( ( w ) => '<li' + ( w.by !== me.address ? ' class="team-other"' : '' ) + '><span class="team-who">' + person( w ) + tag( w.label ) + '</span>'
				+ '<span class="small team-when">' + ( w.by !== me.address ? mark( 'look', 'Not your yes.' ) : '' ) + 'On ' + esc( unitName( w.on ) ) + '.  Yes from ' + whom( w.by ) + ' ' + utc( w.asked ) + '; counts from ' + utc( w.counts ) + '.</span>'
				+ '<button type="button" class="link" data-ask="cancel-naming" data-on="' + esc( w.on ) + '" data-who="' + esc( w.address ) + '">Take back' + about( w ) + '</button></li>' ).join( '' ) + '</ul>' : '';
		const units = order.map( ( code ) => {
			const here = named.filter( ( p ) => p.on === code );
			return '<li class="team-unit"><h3>' + esc( unitName( code ) ) + '</h3>'
				+ ( here.length ? '<ul class="team-list">' + here.map( ( p ) => '<li><span class="team-who">' + person( p ) + tag( p.label ) + ( p.lead ? '<span class="team-lead">Lead</span>' : '' ) + '</span>'
					+ '<span class="small team-when">Named by ' + whom( p.by ) + ( p.day ? ', ' + esc( p.day ) : '' ) + '</span>'
					// A lead is taken off by the hosting team only, and the reader is never offered themselves.
					+ ( p.lead ? '' : '<button type="button" class="link" data-ask="unname" data-on="' + esc( p.on ) + '" data-who="' + esc( p.address ) + '">Take off' + about( p ) + '</button>' ) + '</li>' ).join( '' ) + '</ul>'
					: '<p class="small">Nobody is named here.  Those named above it read it too.</p>' ) + '</li>';
		} ).join( '' );
		// Each asked to help, after signing in.  The first answer from a lead over that unit, or from the hosting team, stands.
		const askers = t.asking || [];
		const answers = askers.length ? '<div class="team-head"><h3>Asking to help</h3>' + info( 'answering', 'Each signed in here and asked to be named on a unit you lead over.  Their name and address are what the sign-in gave.  '
				+ '<strong>Name them</strong>: it counts a day later, so the other leads over that unit and the hosting team can still say no.  <strong>No</strong>: they are told no.  '
				+ '<strong>A site of their own</strong>: for someone who chose the wrong door.  Their ask is closed and they are shown the form for a site.  '
				+ ( t.mail ? 'Each answer is sent to them by mail, and a yes to the other leads over that unit.' : 'This host sends no mail: they see the answer when they next sign in.' ) ) + '</div>'
			+ '<ul class="team-list team-asking">' + askers.map( ( a ) => '<li><span class="team-who">' + person( a ) + tag( a.label ) + '</span>'
				+ '<span class="small team-when">For ' + esc( unitName( a.on ) ) + '.  Asked ' + esc( a.asked ) + '.</span>'
				+ ( a.note ? '<span class="small team-note">“' + esc( a.note ) + '”</span>' : '' )
				+ '<form class="team-answer" data-ask="help-answer" data-request="' + esc( a.id ) + '" onsubmit="return false">'
				+ '<label class="team-as"><span class="small">As</span><input type="text" name="label" maxlength="20" list="team-labels" value="' + esc( a.label || '' ) + '" autocapitalize="off" spellcheck="false" aria-label="What they are there for"></label>'
				+ '<button type="submit" name="answer" value="yes" class="button">Name them' + about( a ) + '</button>'
				+ '<button type="submit" name="answer" value="no" class="link">No' + about( a ) + '</button>'
				+ '<button type="submit" name="answer" value="other" class="link">A site of their own' + about( a ) + '</button></form></li>' ).join( '' ) + '</ul>'
			+ '<datalist id="team-labels">' + ( t.labels || [] ).map( ( l ) => '<option value="' + esc( l ) + '">' ).join( '' ) + '</datalist>' : '';
		const count = plural( named.length, 'person named', 'people named' ) + ( askers.length ? ', ' + askers.length + ' asking' : '' ) + ( waiting.length ? ', ' + waiting.length + ' waiting' : '' );
		return '<section class="team">' + fold( 'People named here', esc( count ),
			'<div class="team-you">You lead ' + esc( unitName( t.lead.on ) ) + ( t.lead.affirmed ? ', affirmed ' + esc( t.lead.affirmed ) : '' ) + '.'
				+ info( 'leading', 'The hosting team makes a lead, and asks once a year whether they still are.  You can name people on ' + esc( unitName( t.lead.on ) ) + ' and every unit beneath it, and take off anyone there who is not a lead.  A lead, you included, is taken off only by the hosting team.' ) + '</div>'
			+ answers + wait + '<ul class="team-units">' + units + '</ul>', surprise || askers.length > 0 ) + '</section>';
	}

	/* ---- a site of files: its owner or an approver sends the next version, as one archive ---- */
	// The host says which kind a site is.  A site of files has no dashboard to open, and nobody on it is a proposer.
	const files = ( site ) => false === site.wordpress;
	const day = ( when ) => String( when || '' ).slice( 0, 10 );
	// A file's size as a person says it.
	const size = ( bytes ) => ( bytes < 1048576 ? Math.max( 1, Math.round( bytes / 1024 ) ) + ' KB' : ( Math.round( bytes / 104857.6 ) / 10 ) + ' MB' );
	// The reader's newest ask to publish here; with "done", the newest the host carried out.
	const sent = ( site, done ) => asked.find( ( r ) => r.site === site.domain && 'publish' === r.action && ( ! done || 'done' === r.outcome ) );
	// What is on the site now, in a line.  For a site the host fetches, that is the host's own record.  For one sent
	// from here the page knows only what its reader sent, and says no more than that.
	const version = ( site ) => {
		if ( site.publish ) {
			return 'Fetched from ' + esc( site.publish.server ) + '.  ' + ( site.publish.published ? 'Last published ' + esc( day( site.publish.published ) ) + '.' : 'Nothing published yet.' );
		}
		const last = sent( site, true );
		return last ? 'You last published on ' + esc( day( last.at ) ) + '.' : '';
	};
	// A plain form that sends itself: a file cannot be handed to the page's other requests, which are built and sent by
	// forms.js.  The archive is dropped on the card or chosen from it; the form is in sight, since publishing is what this
	// card is for.  What it replaces, and the button, appear once there is a file to send.
	const publish = ( site ) => {
		const page = window.RWH_PAGE || {};
		if ( site.publish ) {
			// Fetched: there is nothing to send from here.  A try that went wrong is said, in the host's own sentence.
			return site.publish.ok ? '' : '<div class="card-publish"><p class="refused">' + mark( 'look', '' ) + '<span><strong>The last fetch published nothing'
				+ ( site.publish.tried ? ', ' + esc( day( site.publish.tried ) ) : '' ) + '.</strong>  ' + esc( site.publish.said || 'The host gave no reason.' ) + '</span></p></div>';
		}
		if ( ! [ 'faculty', 'approver' ].includes( standing( site ) ) || ( D.viewer && ( ! page.post || ! page.nonce ) ) ) {
			return '';
		}
		// A refusal is said here, where it was asked, and opens the form: a refusal nobody sees is a silence.
		const last = sent( site );
		const no = last && 'done' !== last.outcome;
		const limit = Math.floor( Number( page.upload ) ) || 0;
		return '<div class="card-publish">'
			+ ( no ? '<p class="refused">' + mark( 'look', '' ) + '<span><strong>Not published, ' + esc( day( last.at ) ) + '.</strong>  ' + esc( last.detail || 'The host gave no reason.' ) + '  The site is as it was.</span></p>' : '' )
			// The mock draws the form and sends nothing.
			+ '<form class="publish" method="post" enctype="multipart/form-data"' + ( D.viewer ? ' action="' + esc( String( page.post ) ) + '">'
				+ '<input type="hidden" name="action" value="research_web_hosting_desk_request"><input type="hidden" name="_wpnonce" value="' + esc( String( page.nonce ) ) + '">'
				+ '<input type="hidden" name="from" value="dash"><input type="hidden" name="what" value="publish"><input type="hidden" name="site" value="' + esc( site.domain ) + '">'
				: ' onsubmit="return false">' )
			// The largest archive this page takes, in bytes, where the host has said.  A larger one is turned away before it is sent.
			+ '<div class="drop"' + ( limit ? ' data-limit="' + limit + '"' : '' ) + '>'
			+ '<label class="field"><span><strong>Drop your site’s zip here</strong> to publish a new version, or choose it</span>'
			+ '<input type="file" name="archive" accept=".zip,application/zip" required></label>'
			+ '<div class="drop-rules"><span class="small">One zip file' + ( limit ? ', up to ' + size( limit ) : '' ) + '.</span>'
			+ info( 'publishing a new version', 'Zip the folder your finished pages are in, with index.html at its top: that is the front page.  The host refuses an archive that holds PHP, or a shortcut to another file (a symbolic link): this site is files and runs nothing.  If the zip is too large for this page, the hosting team can publish it for you.  What became of it is said on this card, and under “What was asked here”, within a minute or two.' )
			+ '</div><p class="small drop-got" role="status"></p></div>'
			+ '<p class="small publish-note">It replaces everything on the site now.</p>'
			+ '<div class="send"><button type="submit" class="button">Publish it</button></div></form></div>';
	};

	/* ---- a researcher's page: their sites, each a card ---- */
	const card = ( site ) => '<article class="card' + ( site.held ? ' site-held' : '' ) + ( files( site ) ? ' card-files' : '' ) + '"><header class="card-head">'
		+ '<div><h3 class="card-title">' + esc( site.title ) + '</h3><div class="site-where">' + visit( site ) + ' ' + view( site ) + '</div>'
		+ '<div class="small card-standing">You are ' + ( 'faculty' === standing( site ) ? 'its ' + esc( leader ) : ( 'approver' === standing( site ) ? 'an approver' : 'a proposer' ) + ' here, invited by ' + esc( faculty( site ) ) ) + '.</div></div>'
		// On a host the door is the site's own sign-in, which knows a reader who came from here.  A site that is files has
		// none: where the door would be, the card says what the site is, and the next version is sent from under it.
		+ ( files( site ) ? '<div class="card-go card-kind"><div><span class="card-kind-name">Built from files</span><span class="small">' + version( site ) + '</span></div>'
				+ info( 'a site built from files', 'This site is a folder of finished pages.  It has no dashboard to open.  Publishing a new version replaces the folder.', true ) + '</div>' + publish( site )
			: '<div class="card-go"><a class="button" href="' + esc( D.viewer ? site.door : '#' ) + '">Open its dashboard</a>' + info( 'opening its dashboard', esc( site.door_note || 'On campus or the VPN.  You are already signed in.' ), true ) + '</div>' )
		+ '</header>' + sheet( site ) + '</article>';

	/* ---- the reader's own sites, on a page that is a unit's: the same card, folded ---- */
	const folded = ( site ) => card( site ).replace( '</header>', '</header><details class="card-more"><summary><span class="card-more-say">Readings and access</span>'
		+ words( [ site ], false ) + '<span class="chev" aria-hidden="true"></span></summary>' ).replace( /<\/article>$/, '</details></article>' );
	function yours() {
		if ( ! mine.length ) {
			return '';
		}
		const where = root ? root.name : 'the list below';
		const said = ! apart.length ? ( 1 === mine.length ? 'It is' : 'They are' ) + ' also in the outline below.'
			: apart.length === mine.length ? ( 1 === mine.length ? 'It is' : 'They are' ) + ' outside ' + where + ', so ' + ( 1 === mine.length ? 'it is' : 'they are' ) + ' not counted or listed below.'
				: plural( apart.length, 'is', 'are' ) + ' outside ' + where + ', and not counted or listed below.';
		return '<section class="yours"><div class="h-row"><h2>Your sites</h2>' + info( 'your sites', plural( mine.length, 'site', 'sites' ) + ' you run or were invited to.  ' + esc( said ) ) + '</div>'
			+ mine.map( folded ).join( '' ) + '</section>';
	}

	// What the page does not carry yet, at its foot: one line each, and never a control.
	// First what the hosting team already does by hand; then what waits on something.
	function aside() {
		const own = sites.some( standing ) || mine.length;
		const ask = ( own ? pencil( 'A copy of a site to take away', 'The hosting team can make one today.  The button is not on this page yet.' )
			+ pencil( 'Launching a site', 'The hosting team launches a site when its checklist is done.  Ask them.' ) : '' )
			+ pencil( 'A site’s earlier names', 'The host keeps them, and where they point; this page does not show them yet.' )
			+ pencil( 'A site’s plugins and theme', 'The host lists them on request.  Not on this page yet.' );
		let not = pencil( 'Notices from the hosting team', 'Notices to everyone: planned work, changes to the service.  Nothing stands in its way; it is not built.' )
			+ pencil( 'An accessibility dial', 'Waits on an institution’s checker.  It has no reading, so it is in no row above.' )
			+ ( D.sites.some( ( x ) => x.views ) ? '' : pencil( 'Page views', 'Waits on a counting service, and the nightly fetch.' ) )
			+ pencil( 'Back up, copy or check a site now', 'Waits on a job queue.' );
		if ( 'whole' === me.kind ) {
			not += pencil( 'Break glass', 'Waits on the access record, and on telling owners.' );
		}
		if ( 'researcher' === me.kind ) {
			not += pencil( 'Help building your site', 'An assistant that drafts and proposes, inside your own permissions.  Waits on the site agent.' )
				+ pencil( 'The terms you accepted, and when', 'Waits on the terms pair.' );
		}
		return '<aside class="also"><h2>By asking the hosting team</h2><ul>' + ask + '</ul><h2>Not here yet</h2><ul>' + not + '</ul></aside>';
	}

	/*
	 * The tree as a map.  hierloom draws it; this hands it the same cut the
	 * outline was drawn from and nothing more.  A site is named by its address,
	 * never its title: the title is the site's own words and goes in the side
	 * panel, marked as such.
	 */
	const installed = !! customElements.get( 'hier-loom' );
	function mapData() {
		const RANKED = [ 'fine', 'none', 'look', 'needs' ];
		const tail = '.' + sites[ 0 ].domain.split( '.' ).slice( -2 ).join( '.' );
		const nodes = D.nodes.filter( ( n ) => under( me.root ).includes( n.code ) )
			.map( ( n ) => ( { id: 'unit-' + n.code, parent: n.code === me.root ? undefined : 'unit-' + n.parent, label: n.name } ) );
		sites.forEach( ( site ) => {
			let level = 'fine';
			const tags = [ 'view:' + ( site.held ? 'held' : site.public ? 'public' : 'not' ) ];
			const props = [ { key: 'Its own title', value: site.title, from: 'the site' }, { key: 'Who runs it', value: faculty( site ) },
				{ key: 'Space used', value: gb( site.used_mb ) + ' of ' + gb( site.quota_mb ) + ' GB' }, { key: 'Last edited', value: site.changed || 'Nothing published yet' } ];
			D.dials.forEach( ( dial ) => {
				const r = reading( site, dial );
				if ( RANKED.indexOf( r ) > RANKED.indexOf( level ) ) {
					level = r;
				}
				const said = site.notices.filter( ( n ) => n.dial === dial.code && 'info' !== n.level ).map( ( n ) => n.text ).join( '  ' );
				props.push( { key: dial.name, value: WORD[ r ] + ( said ? ': ' + said : '' ) } );
			} );
			tags.push( 'reading:' + level );
			nodes.push( { id: site.domain, parent: 'unit-' + site.node, label: site.domain.replace( tail, '' ), tags, attrs: { size: site.used_mb, time: site.changed || undefined }, href: '#site-' + site.domain, props } );
		} );
		const style = {
			'reading:fine': { label: 'Fine', color: 'var(--hl-node)' }, 'reading:none': { label: 'No reading', color: 'var(--hl-ink-2)', dash: 'dashed' },
			'reading:look': { label: 'Look at', color: 'var(--hl-alarm)' }, 'reading:needs': { label: 'Needs someone', color: 'var(--hl-red)' },
			'view:public': { label: 'Public' }, 'view:not': { label: 'Not yet public', dash: 'dashed' }, 'view:held': { label: 'On hold', color: 'var(--hl-red)' },
		};
		return { nodes, schema: { order: { reading: RANKED }, strips: [ 'reading', 'view' ], alarms: [ 'view:held' ],
			labels: { reading: 'Worst reading', view: 'In view' }, style } };
	}
	function map() {
		if ( 'researcher' === me.kind ) {
			return '';
		}
		// Folded: the page is the sentence and the rows.  The map is one press away, and choosing a site on it opens that site's row.
		return '<details class="map"><summary><span class="fold-name">The tree as a map</span><span class="chev" aria-hidden="true"></span></summary>'
			+ ( installed ? '<hier-loom route="orthogonal" layout="tree" export-name="sites" theme="' + ( 'dark' === ask.get( 'scheme' ) ? 'dark' : 'light' ) + '"></hier-loom>'
				: '<p class="small map-none">The map is not installed on this copy, so the outline below stands alone.  Nothing is missing from it.</p>' )
			+ '</details>';
	}

	/* ---- asking for a site: the reader's requests, the hosting team's list, and the form ---- */
	const KIND = { 'static': 'A site built from files', wordpress: 'A site written in the browser', unsure: 'Kind not chosen yet', listed: 'A site hosted somewhere else, to be listed in the directory', help: 'To help look after a unit’s sites', move: 'A site to move here from somewhere else' };
	const STATUS = { waiting: 'Waiting', question: 'We have a question', approved: 'Approved', made: 'Made', declined: 'Declined', other: 'A site instead' };
	// A unit by its name.  Someone with nothing has no outline of their own; the units they may ask about are named in D.units.
	const unitName = ( unit ) => ( D.nodes.find( ( n ) => n.code === unit ) || ( D.units || [] ).find( ( n ) => n.code === unit ) || { name: unit } ).name;
	function request( a, team ) {
		const said = a.answer ? '<p class="ask-answer"><span class="small">The hosting team' + ( a.answered ? ', ' + esc( a.answered ) : '' ) + '</span>' + esc( a.answer ) + '</p>' : '';
		const whose = ( a.for && a.asked_by && a.for !== a.asked_by ? '  For ' + esc( a.for ) + ', asked by ' + esc( a.asked_by ) + '.' : '' )
			+ ( a.with ? '  ' + esc( a.with ) + ' is to manage it with them.' : '' )
			+ ( a.ref ? '  Reference ' + esc( a.ref ) + '.' : '' );
		let then = '', more = '';
		// A request to list a site hosted elsewhere.  Its address is the asker's words until a person has opened it:
		// it is printed, and never made a link.
		const listed = 'listed' === a.kind;
		if ( team ) {
			// The hosting team answers at the host; the page only shows what is waiting and what to type.
			then = '<dl class="facts ask-facts"><div><dt>Whose it will be</dt><dd>' + esc( a.for || '' ) + ' <span class="small">' + esc( a.owner || '' ) + '</span></dd></div>'
				+ '<div><dt>Asked by</dt><dd>' + esc( a.asked_by || '' ) + ' <span class="small">' + esc( a.by || '' ) + '</span></dd></div>'
				+ ( listed ? '<div><dt>Its address</dt><dd class="ask-note">' + esc( a.address || '' ) + ' <span class="small">their words; nothing here has opened it</span></dd></div>' : '' )
				+ ( listed && a.line ? '<div><dt>One line about it</dt><dd class="ask-note">' + esc( a.line ) + '</dd></div>' : '' )
				+ ( 'move' === a.kind ? '<div><dt>Its address now</dt><dd class="ask-note">' + esc( a.address || '' ) + ' <span class="small">their words; nothing here has opened it</span></dd></div>'
					+ '<div><dt>Built with</dt><dd>' + esc( BUILT[ a.built ] || a.built || 'Not said' ) + '</dd></div>'
					+ '<div><dt>Can sign in to it</dt><dd>' + ( a.access ? 'Yes, they say' : 'Not that they know' ) + '</dd></div>'
					+ '<div><dt>Old links</dt><dd>' + ( a.redirect ? 'To keep working' : 'Not asked for' ) + '</dd></div>'
					+ ( a.by_date ? '<div><dt>Has to move by</dt><dd>' + esc( a.by_date ) + '</dd></div>' : '' ) : '' )
				+ ( a.helper ? '<div><dt>Day-to-day work</dt><dd>' + esc( a.helper ) + '</dd></div>' : '' )
				+ ( a.ref ? '<div><dt>Reference</dt><dd>' + esc( a.ref ) + '</dd></div>' : '' )
				+ ( a.note ? '<div><dt>Their note</dt><dd class="ask-note">' + esc( a.note ) + '</dd></div>' : '' ) + '</dl>'
				+ ( listed
					? '<p class="small">Answered at the host: <code>site-requests ' + esc( a.id ) + '</code> says what to check and prints the line that lists it; then <code>--listed L…</code>, or <code>--question --say "…"</code>, or <code>--decline --say "…"</code>.</p>'
					: '<p class="small">Answered at the host: <code>site-requests ' + esc( a.id ) + ' ' + ( 'approved' === a.status ? '--made ADDRESS' : '--approve' ) + '</code>, or <code>--question --say "…"</code>, or <code>--decline --say "…"</code>.</p>' );
		} else if ( 'waiting' === a.status && 'help' !== a.kind ) {
			// Waiting again after a question: show what the hosting team asked and what was said back, each as its own.
			then = a.reply ? '<p class="small">The hosting team asked: “' + esc( a.answer ) + '”  You answered, ' + esc( a.replied ) + ': “' + esc( a.reply ) + '”</p>' : '';
			more = info( 'waiting', 'A person reads every request.  Expect an answer within ' + esc( SAYS.within ) + ', on this page.' );
		} else if ( 'question' === a.status ) {
			then = '<form class="ask-reply" data-ask="reply" data-request="' + esc( a.id ) + '" onsubmit="return false">'
				+ '<label class="field"><span>Your answer</span><textarea name="text" rows="3" maxlength="600" required></textarea></label>'
				+ '<div class="send"><button type="submit" class="button">Send the answer</button>'
				+ info( 'answering', 'Up to 600 characters, in plain words.  It goes to the hosting team, and the request waits for them again.' ) + '</div></form>';
		} else if ( 'approved' === a.status && 'help' !== a.kind ) {
			// A request to help is answered further down, in its own words: nobody is making anything for it.
			more = info( 'an approved request', listed ? 'The hosting team is listing it.  It appears in the directory when that is done.'
				: 'move' === a.kind ? 'The hosting team is moving it here.  The copy appears under “Your sites” for you to check, and the old one keeps running until you say the copy is right.'
					: 'The hosting team is making it.  It appears under “Your sites” when it is ready.' );
		} else if ( 'made' === a.status && listed ) {
			// What was done and when, and never "it is there now": a listing can be taken out again after this was answered.
			// a.waits: it was asked for by someone other than its owner, and is kept out of the directory until the owner says it is theirs.
			then = '<p class="small">' + ( a.waits ? 'The hosting team has it ready.  It goes in the directory when its owner has said it is theirs, like this:'
				: 'The hosting team listed it in the directory' + ( a.answered ? ' on ' + esc( a.answered ) : '' ) + ', like this:' ) + '</p>'
				+ '<div class="ask-listing"><span class="ask-listing-name">' + esc( a.name ) + '</span>' + ( a.line ? '<span class="ask-listing-line">' + esc( a.line ) + '</span>' : '' )
				+ '<span class="ask-listing-foot"><span class="ask-listing-at">' + esc( a.address || '' ) + '</span><span class="ask-listing-mark">Hosted elsewhere</span></span></div>'
				+ '<div class="small ask-listing-say">To change its name, its line or its address, or to take it out, ask the hosting team.'
				+ info( 'a listing', 'The hosting team opens the address again once a year, and takes the listing out if it no longer leads to the group.  If the address’s registration runs out, the listing leaves the directory until it is renewed.' ) + '</div>';
		} else if ( 'help' === a.kind ) {
			// Answered by a lead over the unit or by the hosting team, with one of three buttons: no words of theirs reach the asker.
			const who = esc( a.answered_by || 'The hosting team' );
			then = { approved: '<p class="small">' + who + ' said yes on ' + esc( a.answered ) + '.  It counts from ' + esc( a.counts ) + ' UTC, unless another lead over it or the hosting team says no before then.</p>',
				// What was done and when, and never "you are named": a lead or the hosting team can take someone off afterwards.
				made: '<p class="small">You were named on ' + esc( unitName( a.unit ) ) + ( a.answered ? ' on ' + esc( a.answered ) : '' ) + '.</p>',
				declined: '<p class="small">' + who + ' said no on ' + esc( a.answered ) + '.  To ask why, write to the hosting team.</p>',
				other: '<p class="small">' + who + ' thought you meant to ask for a site of your own, so that form is below.</p>' }[ a.status ] || '';
			more = 'waiting' === a.status ? info( 'waiting', 'A lead over ' + esc( unitName( a.unit ) ) + ', or the hosting team, answers.  They see your name and campus address from your sign-in.  The answer appears on this page.' ) : '';
		} else if ( 'made' === a.status && a.site ) {
			then = '<p class="small">It is ' + esc( a.site ) + ', under “Your sites”.</p>';
		}
		return '<li class="ask ask-' + esc( a.status ) + '"><div class="ask-head">' + ( 'question' === a.status ? mark( 'look', '' ) : '' ) + '<span class="ask-status">' + ( listed && 'made' === a.status ? 'Listed' : 'help' === a.kind && 'made' === a.status ? 'Named' : STATUS[ a.status ] ) + '</span>'
			+ '<span class="ask-name">' + esc( a.name ) + '</span>' + more + '<span class="small ask-id">Request ' + esc( a.id ) + '</span></div>'
			+ '<p class="small ask-what">' + KIND[ a.kind ] + ( a.unit ? ', in ' + esc( unitName( a.unit ) ) : '' ) + ( a.label ? ', for ' + esc( a.label ) : '' ) + '.  Asked ' + esc( a.on ) + '.' + ( team ? '' : whose ) + ( listed && ! team && a.address && 'made' !== a.status ? '  ' + esc( a.address ) : '' ) + ( 'move' === a.kind && ! team && a.address && 'made' !== a.status ? '  From ' + esc( a.address ) + '.' : '' ) + '</p>'
			+ said + then + '</li>';
	}
	function yourAsks() {
		if ( ! asks.length ) {
			return '';
		}
		const done = asks.filter( ( a ) => ! OPEN.includes( a.status ) );
		return '<section class="asks-mine"><h2>Your requests</h2>'
			+ ( open.length ? '<ul class="ask-list">' + open.map( ( a ) => request( a, false ) ).join( '' ) + '</ul>' : '' )
			+ ( done.length ? '<details class="ask-earlier"' + ( open.length ? '' : ' open' ) + '><summary>' + plural( done.length, 'request', 'requests' ) + ' answered earlier</summary><ul class="ask-list">' + done.map( ( a ) => request( a, false ) ).join( '' ) + '</ul></details>' : '' )
			+ '</section>';
	}
	function theQueue() {
		if ( ! queue.length ) {
			return '';
		}
		const fresh = queue.filter( ( a ) => 'waiting' === a.status ).length;
		// Folded: the line says how many, and how many nobody has answered.  The dials stay in sight.
		return '<details class="asks-team"><summary><span class="asks-team-say">' + plural( queue.length, 'request for a new site is open', 'requests for a new site are open' )
			+ ( fresh ? ', ' + fresh + ' not answered yet' : '' ) + '</span><span class="chev" aria-hidden="true"></span></summary>'
			+ '<ul class="ask-list">' + queue.map( ( a ) => request( a, true ) ).join( '' ) + '</ul></details>';
	}

	// The two kinds are chosen side by side, files first.  What each asks and gives is one table, folded under them.
	const versus = {};
	const point = ( name, text ) => ( { name, text } );
	const kind = ( value, name, lead, points ) => {
		versus[ value ] = points;
		return '<div class="kind"><span class="kind-head"><input type="radio" name="kind" value="' + value + '" id="kind-' + value + '" aria-describedby="about-' + value + '" required>'
			+ '<label for="kind-' + value + '">' + name + '</label></span><span class="kind-about" id="about-' + value + '">' + lead + '</span></div>';
	};
	// Words that differ for a listing: both are written, and the form's choice shows one (dash.css).
	const either = ( site, listing ) => '<span class="field-site">' + site + '</span><span class="field-listed">' + listing + '</span>';
	// A field of the form: its name, the words about it behind a button, and the box.
	const field = ( id, name, about, box, wide, only ) => '<div class="field' + ( wide ? ' field-wide' : '' ) + ( only ? ' ' + only : '' ) + '"><div class="field-name"><label for="ask-' + id + '">' + name + '</label>' + info( 'this field', about ) + '</div>' + box + '</div>';
	function askForm( openIt ) {
		const head = fresh && ! asks.length ? 'Ask for a site' : sites.length || mine.length ? 'Ask for another site' : 'Ask for a site';
		// Someone whose work is asking for other people (the hosting team, or whoever the host names) always has the form.
		const forOthers = true === me.asks_for_others;
		if ( D.ask_at && ! forOthers ) {
			// The institution takes requests on a form of its own.  The address is the host's word, shown as an address.
			return '<section class="ask-site" id="ask-for-a-site"><h2>' + head + '</h2><p>Here, a site is asked for through the service desk: <a href="' + esc( D.ask_at ) + '" rel="noopener">ask for a site</a>.</p>'
				+ '<p class="small">A person reads every request.  When your site is made it appears on this page.</p></section>';
		}
		if ( 3 <= open.length && ! forOthers ) {
			return '<section class="ask-site" id="ask-for-a-site"><h2>' + head + '</h2><p>You have three requests waiting.  The hosting team will answer those first, and then the form opens again.</p></section>';
		}
		const units = D.nodes.filter( ( n ) => 'researcher' !== me.kind && under( me.root ).includes( n.code ) );
		const depth = ( n ) => n.code === me.root ? 0 : 1 + depth( D.nodes.find( ( up ) => up.code === n.parent ) || { code: me.root } );
		const where = units.length
			? '<select name="unit" id="ask-unit"><option value="">Choose one</option>' + units.map( ( n ) => '<option value="' + esc( n.code ) + '">' + '  '.repeat( depth( n ) ) + esc( n.name ) + '</option>' ).join( '' ) + '</select>'
			: '<input type="text" name="unit" id="ask-unit" maxlength="120">';
		const hint = esc( D.invite_hint || 'name@northwinds.example' );
		const two = kind( 'static', 'A site built from files', 'You write your pages as plain text files, on your own computer, and a site generator turns them into a website.  We suggest ' + esc( SAYS.suggest ) + '; ' + esc( SAYS.also ) + ' work too.  You publish the finished site here.', [
			point( 'What it asks of you', 'Someone in the group who is comfortable editing text files and running a command or two.  Most groups that already use GitHub or write in Markdown are there already.' ),
			point( 'What you get', 'A fast site with nothing to log into and nothing to keep patched, so there is very little that can break or be broken into.  Your pages live in a folder you own, and will open in any text editor in twenty years.' ),
			point( 'What it costs you later', 'Almost nothing.  You change a file and build again.  The host fetches each new version from an address you choose, within a quarter of an hour.' ),
			point( 'What it does not do by itself', 'A contact form, or a roster that people agree to join.  You write those pages by hand.' ) ] )
			+ kind( 'wordpress', 'A site written in the browser', 'You sign in and edit your pages in WordPress, the way you would write a document.  Your site starts with draft pages for a research group already in place, and the guide walks you through each one.', [
				point( 'What it asks of you', 'Nothing beyond a browser and an afternoon.  You never touch a file.' ),
				point( 'What you get', 'A contact form, a people page that asks each person’s agreement before they appear, a publication list imported from your citation manager, and a checker that flags accessibility problems as you write.' ),
				point( 'What it costs you later', 'A little looking after.  The hosting team keeps WordPress and its plugins up to date every night, but a site you sign into is a site someone has to keep an eye on: who has an account, and whether the pages are still true.' ),
				point( 'What it does not do', 'Install plugins or themes of your own.  You choose from the catalog.' ) ] );
		const form = '<form data-ask="site" onsubmit="return false">'
			+ '<fieldset class="kinds"><legend>Which kind of site?</legend><p class="small kinds-say">Both are fully supported here, and neither is the beginner’s version of the other.  The difference is where you do the writing.</p><div class="kinds-two">' + two + '</div>'
			+ '<div class="kind kind-unsure"><span class="kind-head"><input type="radio" name="kind" value="unsure" id="kind-unsure" aria-describedby="about-unsure"><label for="kind-unsure">Not sure yet: suggest one</label></span>'
			+ '<span class="kind-about" id="about-unsure">Tell us a little about the group in the note below, and we will suggest one.</span></div>'
			+ '<details class="versus field-site"><summary>Compare the two, side by side</summary><table><thead><tr><td></td><th scope="col">Built from files</th><th scope="col">Written in the browser</th></tr></thead><tbody>'
			+ versus.static.map( ( p, i ) => '<tr><th scope="row">' + versus.wordpress[ i ].name + '</th><td data-kind="From files">' + p.text + '</td><td data-kind="In the browser">' + versus.wordpress[ i ].text + '</td></tr>' ).join( '' )
			+ '</tbody></table><p class="small">Whichever you choose, you can take a full copy of your site away at any time.</p></details></fieldset>'
			// Not a kind of site: one the group already has, somewhere else.  The same choice, so only one is ever picked, under its own legend.
			+ '<fieldset class="kinds kinds-elsewhere"><legend>Or, a site you already have</legend>'
			+ '<div class="kind kind-unsure kind-move"><span class="kind-head"><input type="radio" name="kind" value="move" id="kind-move" aria-describedby="about-move"><label for="kind-move">Move it here, with our help</label></span>'
			+ '<span class="kind-about" id="about-move">From another WordPress site, an external hosting service, or anywhere else.  We carry it over to a new site here, you check it, and only then does anything change.</span></div>'
			+ '<div class="kind kind-unsure kind-listed"><span class="kind-head"><input type="radio" name="kind" value="listed" id="kind-listed" aria-describedby="about-listed"><label for="kind-listed">Leave it where it is: list it in the directory</label></span>'
			+ '<span class="kind-about" id="about-listed">It stays where it is, and you keep running it.  We add it to the directory with the others, marked as hosted elsewhere.</span></div></fieldset>'
			+ '<div class="ask-fields">'
			+ field( 'group', 'The group’s name', 'As it should appear on the site.  For example, “The Allard Lab” or “Coastal Sediments Group”.', '<input type="text" name="group" id="ask-group" minlength="3" maxlength="120" required>' )
			+ field( 'address', '<span class="field-listed">The site’s address</span><span class="field-move">Its address now</span>', '<span class="field-listed">Its front page, starting with https://.  A person on the hosting team opens it before it is listed, and looks at it again each year.  Nothing is listed by asking.</span>'
				+ '<span class="field-move">Its front page, starting with https://.  A person on the hosting team opens it to see what it is built with and how much there is.</span>', '<input type="text" inputmode="url" autocapitalize="off" spellcheck="false" name="address" id="ask-address" maxlength="300" placeholder="https://">', false, 'field-there' )
			// Moving a site in: what it is built with decides how it comes over.
			+ field( 'built', 'What it is built with', 'WordPress comes over as it is, with its plugins checked against the catalog.  Plain files come over as a site built from files.  Anything else is carried into a new site here, page by page, and a person checks every page against the old one.  That takes longer.',
				'<select name="built" id="ask-built"><option value="">Choose one</option>' + Object.keys( BUILT ).map( ( k ) => '<option value="' + k + '">' + esc( BUILT[ k ] ) + '</option>' ).join( '' ) + '</select>', false, 'field-move' )
			+ field( 'by', 'A date it has to move by <em>optional</em>', 'If the old service is being switched off or renewed, or a grant or a conference needs it settled.', '<input type="date" name="by" id="ask-by">', false, 'field-move' )
			+ '<div class="field field-wide field-move checks">'
			+ '<label class="check"><input type="checkbox" name="access" value="1"> Someone in the group can sign in to it as an administrator.' + info( 'signing in', 'A move is made from the inside.  If nobody can sign in, the hosting team carries over what any visitor can see, which leaves out drafts, accounts and anything behind a sign-in.' ) + '</label>'
			+ '<label class="check"><input type="checkbox" name="redirect" value="1" checked> Links to the old address should keep working.' + info( 'old links', 'If the old address is the university’s, the hosting team points it here once you are happy with the copy.  If it belongs to someone else, its owner has to do that; we tell you exactly what to ask for.' ) + '</label></div>'
			+ field( 'line', 'One line about it <em>optional</em>', 'Printed under the group’s name in the directory.  Up to 160 characters.', '<input type="text" name="line" id="ask-line" maxlength="160">', false, 'field-listed' )
			+ field( 'unit', 'Where the group sits', units.length ? 'If it is somewhere else, leave this and say where in the note.' : 'The college and department.', where )
			+ field( 'owner', 'Who leads the group', either( 'Research group leaders and PIs: whoever leads the group, whether or not they are the PI on a grant.  The site will be theirs: they decide what goes on it and who may help.  A site here belongs to a member of the faculty or staff.  Leave this empty only if that is you.  If you are asking for someone else, as students often do, give their campus address, and the hosting team will check with them before the site is made.',
				'Research group leaders and PIs: whoever leads the group.  The listing is in their name, and it is theirs to change or take out.  Leave this empty only if that is you.  If you are asking for someone else, give their campus address, and the hosting team will check with them before it is listed.' ),
				'<input type="email" name="owner" id="ask-owner" placeholder="' + hint + '"><span class="small">Leave this empty only if that is you.</span>' )
			+ field( 'helper', 'Someone to manage the site with them <em>optional</em>', 'One person who can act for them on this site: write, publish and approve.  Often the person filling in this form.  The hosting team checks with the site’s owner first, and that person is let in when the site is made.  The owner can add more people from this page afterwards.',
				'<label class="check"><input type="checkbox" name="helper_me" value="1" onchange="this.form.querySelector(\'[name=helper]\').disabled = this.checked"> That is me: I will be setting the site up.</label>'
				+ '<input type="email" name="helper" id="ask-helper" placeholder="' + hint + '">', false, 'field-site' )
			+ ( forOthers ? field( 'ref', 'Ticket or reference <em>optional</em>', 'The number of the request this came from, if it came through a service desk.  It is kept with the request and shown beside it.', '<input type="text" name="ref" id="ask-ref" maxlength="40">' ) : '' )
			+ field( 'note', 'Anything we should know <em>optional</em>', either( 'An old site you are replacing, a date you are working towards, or why you are not sure which kind to choose.  Up to 600 characters.',
				'Where it is hosted and who looks after it, or a date it is moving.  It helps the person who checks it.  Up to 600 characters.' ), '<textarea name="note" id="ask-note" rows="3" maxlength="600"></textarea>', true )
			+ '</div><div class="send ask-send"><button type="submit" class="button">' + either( '<span class="field-not-move">Ask for the site</span><span class="field-move">Ask to move it here</span>', 'Ask for the listing' ) + '</button><span class="small">A person on the hosting team reads every request.</span>'
			+ info( 'what happens next', either( '<span class="field-not-move">Nothing is made by asking.  The request appears on this page as Waiting, then Approved or We have a question.  When the site is made it appears under “Your sites”.</span>'
				+ '<span class="field-move">Nothing moves by asking.  The hosting team carries the site to a new address here and tells you when it is ready to check.  The old one keeps running until you say the new one is right; only then are old links pointed here.</span>',
				'Nothing is listed by asking.  A person on the hosting team opens the address and checks it is the group’s, then lists it by hand.  The request appears on this page as Waiting, then Listed or We have a question.' ) ) + '</div></form>';
		// On someone's first visit the form is the page.  Anywhere else it is one folded line.
		return '<section class="ask-site" id="ask-for-a-site">'
			+ ( fresh && ( ! asks.length || openIt ) ? '<h2>' + head + '</h2>' + form
				: '<details class="ask-fold"><summary><span class="fold-name">' + head + '</span><span class="chev" aria-hidden="true"></span></summary>' + form + '</details>' ) + '</section>';
	}

	/* ---- the second door: someone who looks after a unit's sites asks to be named on its team ---- */
	// Nobody types an address: the asker has signed in, so the sign-in has said who they are.
	const helping = asks.find( ( a ) => 'help' === a.kind && OPEN.includes( a.status ) );
	const sentBack = asks.some( ( a ) => 'help' === a.kind && 'other' === a.status );
	// The units someone may ask to help with, as an outline.  A host hands them to a reader who could be named on one
	// (D.units: a name, the host's short name for it, and what it sits under).  The mock has them in its nodes, under
	// one top that is not itself a unit to ask about.  With none there is no second door, and nothing here is drawn.
	const pickFrom = ( D.units && D.units.length ? D.units : D.nodes.filter( ( n ) => n.parent ) ).filter( ( n ) => n && n.code );
	const picked = {};
	pickFrom.forEach( ( n ) => { picked[ n.code ] = n; } );
	function helpForm() {
		const depth = ( n ) => n.parent && picked[ n.parent ] ? 1 + depth( picked[ n.parent ] ) : 0;
		const outline = ( n ) => [ n ].concat( ...pickFrom.filter( ( k ) => k.parent === n.code ).map( outline ) );
		const units = [].concat( ...pickFrom.filter( ( n ) => ! n.parent || ! picked[ n.parent ] ).map( outline ) );
		return '<section class="ask-site help-ask" id="ask-to-help"><h2>Ask to help look after a unit’s sites</h2><form data-ask="help" onsubmit="return false"><div class="ask-fields">'
			+ field( 'help-unit', 'Which unit', 'The college or department whose sites you help with.  Being named on a unit lets you read every site under it, and ask for a hold on one.', '<select name="unit" id="ask-help-unit" required><option value="">Choose one</option>'
				+ units.map( ( n ) => '<option value="' + esc( n.code ) + '">' + '  '.repeat( depth( n ) ) + esc( n.name ) + '</option>' ).join( '' ) + '</select>' )
			+ field( 'help-label', 'What you do there <em>optional</em>', 'One short word, the way your institution says it.  The ones already in use are offered.', '<input type="text" name="label" id="ask-help-label" maxlength="20" list="help-labels" autocapitalize="off" spellcheck="false">'
				+ '<datalist id="help-labels">' + ( D.team_labels || [] ).map( ( l ) => '<option value="' + esc( l ) + '">' ).join( '' ) + '</datalist>' )
			+ field( 'help-note', 'Anything the lead should know <em>optional</em>', 'Your role, or who asked you to help.  Up to 300 characters.  It is shown on this page to whoever answers, and is never put in an email.', '<textarea name="note" id="ask-help-note" rows="2" maxlength="300"></textarea>', true )
			+ '</div><div class="send ask-send"><button type="submit" class="button">Ask to help</button><span class="small">A lead over that unit, or the hosting team, answers.</span>'
			+ info( 'what happens next', 'They see your name and campus address as your sign-in gave them.  Nothing changes until one of them says yes.  If they think you meant to ask for a site of your own, they can send you back to that form instead.  The answer appears on this page.' ) + '</div></form></section>';
	}
	// Someone with nothing chooses first: a site of their own, or helping with other people's.
	function doors() {
		if ( helping ) {
			return '';
		}
		if ( sentBack ) {
			return askForm( true );
		}
		// A host that names nobody through the desk, or has no units, has one door: asking for a site.
		if ( ! pickFrom.length ) {
			return askForm();
		}
		const door = ( value, name, about ) => '<div class="kind"><span class="kind-head"><input type="radio" name="door" value="' + value + '" id="door-' + value + '" aria-describedby="door-about-' + value + '">'
			+ '<label for="door-' + value + '">' + name + '</label></span><span class="kind-about" id="door-about-' + value + '">' + about + '</span></div>';
		return '<div class="doors"><fieldset class="kinds doors-two"><legend class="visually-hidden">What brings you here</legend><div class="kinds-two">'
			+ door( 'site', 'A site for me or my group', 'Ask for a new site for a lab, group, project or center, or list one your group already has elsewhere.' )
			+ door( 'help', 'I look after sites for a department or college', 'Ask to be named on its team, so you can see its sites and help the people who run them.' )
			+ '</div></fieldset>' + askForm() + helpForm() + '</div>';
	}

	function results() {
		// On a host, whoever asked for something is shown what became of it: a refusal nobody sees is a silence.
		if ( ! asked.length ) {
			return '';
		}
		const ASKED = { hold: 'A hold on ', release: 'Release of ', invite: 'An invitation to ', 'take-off': 'Taking someone off ', publish: 'A new version of ', site: 'A new site', reply: 'An answer to the hosting team', welcome: 'A unit’s welcome', many: 'Several requests at once', help: 'Asking to help look after a unit’s sites', 'help-answer': 'An answer to someone who asked to help', unname: 'Taking someone off a unit', 'cancel-naming': 'Taking back a yes' };
		// Folded to a line that counts the refusals.  It opens by itself when the newest answer is a refusal
		// that is said nowhere else: one about an invitation or a new version is already said on its site.
		const no = asked.filter( ( r ) => 'done' !== r.outcome ).length;
		const inPlace = [ 'invite', 'take-off', 'publish' ];
		return '<details class="asked"' + ( 'done' !== asked[ 0 ].outcome && ! inPlace.includes( asked[ 0 ].action ) ? ' open' : '' ) + '><summary><span class="fold-name">What was asked here</span><span class="fold-n">' + asked.length + '</span>'
			+ ( no ? '<span class="asked-no">' + mark( 'look', '' ) + no + ' refused</span>' : '' ) + '<span class="chev" aria-hidden="true"></span></summary>'
			+ '<table><thead><tr><th>When</th><th>Who</th><th>Asked for</th><th>Outcome</th></tr></thead><tbody>'
			+ asked.map( ( r ) => '<tr><td>' + esc( r.at ) + '</td><td>' + esc( r.by ) + '</td><td>' + ( ASKED[ r.action ] || 'A request about ' ) + esc( r.site ) + '</td><td>' + ( 'done' === r.outcome ? 'Done' : '<strong>Refused</strong>' ) + ( r.detail ? ': ' + esc( r.detail ) : '' ) + '</td></tr>' ).join( '' )
			+ '</tbody></table></details>';
	}

	const root = D.nodes.find( ( n ) => n.code === me.root );
	const title = fresh ? 'Welcome' : { researcher: 'Your sites', college: root && root.name, whole: 'Sites you look after' }[ me.kind ];
	// One short line under the sentence.  Who the list is for, where its readings come from and how old they are sit behind its button.
	const lede = plural( sites.length, 'site', 'sites' ) + { researcher: '', college: ' under ' + ( root ? root.name : 'this part of the tree' ), whole: ' at ' + D.host.institution }[ me.kind ]
		+ '.  Read by the host ' + D.generated + ' ago.';
	const about = { researcher: 'The sites you run, and the ones you were invited to.',
		college: 'You are reading: nothing on a site can be changed from here' + ( mine.length ? ', except on your own, which come first.' : '.' ),
		whole: 'You can ask for a site to be put on hold.' }[ me.kind ]
		+ '  What the host has to say comes from its nightly check of every site, last run ' + D.night + '.  '
		+ ( D.rehearsed ? 'Rebuilding this host from its backups was last rehearsed on ' + D.rehearsed + '.' : 'Nobody has recorded a rehearsal of rebuilding this host from its backups.' );
	// Someone with no site: two sentences, and the rest of the welcome one press away.
	const hello = '<div class="lede">' + ( asks.length ? '' : 'You do not have a site here yet.' + ( pickFrom.length ? '  Which brings you here?' : '' )
		+ info( 'asking', 'A person on the hosting team reads every request, so it is not instant: expect an answer within ' + esc( SAYS.within ) + '.  The answer appears on this page.  Nothing is sent by email.' ) ) + '</div>'
		+ '<details class="more"><summary>What this service is</summary><p>This is the university’s service for research websites: one site for each lab, group, project or center, on a university address, kept up to date and backed up every night by the hosting team.  The site belongs to the group.  Whoever leads the group decides what goes on it and who else may work on it.</p></details>';

	const columns = '<div class="row row-head" aria-hidden="true"><span class="cell-name">Site</span><span class="cell-who">Who runs it</span><span class="cell-edited">Last edited</span>'
		+ '<span class="strip strip-head">' + D.dials.map( ( d ) => '<span><i>' + esc( d.name ) + '</i></span>' ).join( '' ) + '</span><span class="cell-space">Space used</span><span class="chev"></span></div>';

	// Where signing out goes is the host's to say, and only an address on this same site is taken from it.  The drawing
	// on its own, with no host behind it, has nowhere to go and stays where it is.
	const leave = ( () => {
		const given = ( window.RWH_PAGE || {} ).sign_out;
		if ( 'string' !== typeof given || ! given ) {
			return '#';
		}
		try {
			const out = new URL( given, window.location.href );
			return out.origin === window.location.origin && /^https?:$/.test( out.protocol ) ? out.href : '#';
		} catch ( e ) {
			return '#';
		}
	} )();
	const bar = '<header class="bar"><span class="bar-host">' + esc( D.host.name ) + '</span><span class="bar-inst">' + esc( D.host.institution ) + '</span>'
		+ '<span class="bar-me">' + esc( me.name ) + '</span><a class="bar-out" href="' + esc( leave ) + '">Sign out</a></header>';
	const top = '<div class="head"><h1>' + esc( title ) + '</h1>'
		+ ( me.above ? '<p class="small above">Part of ' + esc( me.above.join( ' › ' ) ) + '</p>' : '' )
		+ '<p class="say-big">' + headline() + '</p>'
		+ ( fresh ? hello : '<div class="lede">' + esc( lede ) + info( 'this list', esc( about ) ) + '</div>' ) + '</div>';
	// Requests still open are said first; ones already answered sit beside the form.
	const early = open.length ? yourAsks() : '', late = open.length ? '' : yourAsks();

	document.getElementById( 'dash' ).innerHTML = bar + ( ask.get( 'views' ) ? viewsPage( ask.get( 'views' ), title )
		: fresh
		? '<main class="page page-fresh">' + top + early + late + doors() + results() + '</main>'
		: '<main class="page' + ( 'researcher' === me.kind ? ' page-own' : '' ) + '">' + top + early + theQueue()
			+ yours() + welcome() + team() + tiles() + map()
			+ '<div class="main">'
			+ ( 'researcher' === me.kind ? sites.map( card ).join( '' ) : '<div class="outline">' + columns + branch( root, 0 ) + '</div>' )
			+ late + askForm() + results() + '</div>' + aside() + '</main>' );

	// A button's words close when something else is pressed, or on Escape.  Without this they still open and close on the button.
	const dash = document.getElementById( 'dash' );
	const shut = ( but ) => dash.querySelectorAll( 'details.info[open]' ).forEach( ( d ) => d === but || ( d.open = false ) );
	dash.addEventListener( 'click', ( event ) => shut( event.target.closest ? event.target.closest( 'details.info' ) : null ) );
	dash.addEventListener( 'keydown', ( event ) => {
		const at = 'Escape' === event.key && dash.querySelector( 'details.info[open]' );
		if ( at ) {
			at.open = false;
			at.querySelector( 'summary' ).focus();
		}
	} );

	/* ---- a site of files: its archive is dropped on the card ---- */
	// Dropping a file on a file field is the browser's own doing, and works with none of this.  This takes one dropped
	// anywhere in the zone, says its name and size back, and turns away what the host would only refuse after the wait.
	// Nothing is sent by a drop: the reader presses the button, since a new version replaces the whole site.
	const carries = ( event ) => !! event.dataTransfer && Array.from( event.dataTransfer.types || [] ).includes( 'Files' );
	dash.querySelectorAll( '.drop' ).forEach( ( zone ) => {
		const field = zone.querySelector( 'input[type="file"]' ), got = zone.querySelector( '.drop-got' ), limit = Number( zone.dataset.limit ) || 0;
		const say = ( words, no ) => {
			// Written as text, never as markup.
			got.textContent = words;
			got.classList.toggle( 'drop-no', !! no );
		};
		const look = () => {
			const file = field.files && field.files[ 0 ];
			if ( ! file ) {
				say( '' );
			} else if ( ! /\.zip$/i.test( file.name ) ) {
				field.value = '';
				say( 'That is not a zip file, so nothing is chosen.  Zip the folder your finished pages are in, and drop the zip here.', true );
			} else if ( limit && file.size > limit ) {
				field.value = '';
				say( 'That zip is ' + size( file.size ) + ', and this page takes up to ' + size( limit ) + ', so nothing is chosen.  The hosting team can publish a larger one for you.', true );
			} else {
				// The field says the file's name itself.
				say( 'It is ' + size( file.size ) + '.  Nothing is sent until you press the button.' );
			}
		};
		field.addEventListener( 'change', look );
		[ 'dragenter', 'dragover' ].forEach( ( name ) => zone.addEventListener( name, ( event ) => {
			if ( carries( event ) ) {
				event.preventDefault();
				zone.classList.add( 'over' );
			}
		} ) );
		zone.addEventListener( 'dragleave', ( event ) => zone.contains( event.relatedTarget ) || zone.classList.remove( 'over' ) );
		zone.addEventListener( 'drop', ( event ) => {
			if ( ! carries( event ) ) {
				return;
			}
			event.preventDefault();
			zone.classList.remove( 'over' );
			if ( 1 !== event.dataTransfer.files.length ) {
				field.value = '';
				say( 'One zip file at a time, so nothing is chosen.  To publish a folder, zip it first.', true );
				return;
			}
			field.files = event.dataTransfer.files;
			look();
		} );
	} );
	// An archive that misses the zone would open in the browser and take the reader off the page.
	if ( dash.querySelector( '.drop' ) ) {
		[ 'dragover', 'drop' ].forEach( ( name ) => window.addEventListener( name, ( event ) => {
			if ( carries( event ) && ! ( event.target.closest && event.target.closest( '.drop' ) ) ) {
				event.preventDefault();
			}
		} ) );
	}

	const loom = document.querySelector( '.rwh-dash hier-loom' );
	if ( loom ) {
		// The map is folded, and has no size until it is opened: it is handed the tree the first time it is.
		const frame = loom.closest( 'details' );
		const fill = () => frame.open && ! loom.dataset.given && ( loom.dataset.given = 'yes', loom.data = mapData() );
		frame.addEventListener( 'toggle', fill );
		fill();
		// Choosing a site on the map opens its row in the outline.
		loom.addEventListener( 'hierloom:open', ( event ) => {
			// Never the widget's own navigation: a choice on the map only ever opens a row on this page.
			event.preventDefault();
			const at = document.getElementById( 'site-' + event.detail.id );
			if ( at ) {
				// The row may sit inside units that are folded.
				for ( let up = at; up; up = up.parentElement && up.parentElement.closest( 'details' ) ) {
					up.open = true;
				}
				at.scrollIntoView( { block: 'center' } );
				at.querySelector( 'summary' ).focus();
			}
		} );
	}
}() );
