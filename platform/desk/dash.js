/*
 * Draws the mock from data.js.  This script exists only so one file of
 * invented data can show three people's pages; the page that ships is drawn
 * on the server and needs no script.  Nothing here opens or closes anything:
 * the outline is <details>, as on the desk today.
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
	const STANDING = { faculty: 'Faculty member', approver: 'Approver', proposer: 'Proposer' };
	const plural = ( n, one, many ) => n + ' ' + ( 1 === n ? one : many );

	// The four marks.  The shape is the reading; the colour only agrees with it.
	const SHAPE = {
		fine: '<circle cx="8" cy="8" r="4.75" fill="none" stroke="currentColor" stroke-width="1.5"/>',
		look: '<path d="M8 2.6 14 13H2Z" fill="currentColor" fill-opacity=".16" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
		needs: '<rect x="2.5" y="2.5" width="11" height="11" rx="1.5" fill="currentColor"/>',
		none: '<path d="M4 8h8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
	};
	function mark( level, said, count ) {
		return '<span class="mark mark-' + level + '"><svg viewBox="0 0 16 16" aria-hidden="true">' + SHAPE[ level ] + '</svg>'
			+ ( count ? '<span class="mark-n" aria-hidden="true">' + count + '</span>' : '' )
			+ '<span class="vh">' + esc( said ) + '</span></span>';
	}

	// A piece that is not on the page yet, drawn in pencil.  Never a control.
	function pencil( kind, name, waits ) {
		return '<div class="pencil"><span class="tag">' + ( 'ask' === kind ? 'By asking' : 'Not yet' ) + '</span>'
			+ '<span class="pencil-name">' + esc( name ) + '</span><span class="pencil-waits">' + esc( waits ) + '</span></div>';
	}

	const lacking = ( kind, name, waits ) => '<li class="lack"><span class="tag">' + ( 'ask' === kind ? 'By asking' : 'Not yet' ) + '</span>'
		+ '<span class="pencil-name">' + esc( name ) + '</span><span class="pencil-waits">' + esc( waits ) + '</span></li>';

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
	const SAYS = Object.assign( { within: 'two working days', suggest: 'Zensical', also: 'MkDocs, Hugo and Jekyll' }, D.words );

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
	const view = ( site ) => site.held ? '<span class="view view-held">On hold</span>'
		: '<span class="view' + ( site.public ? '' : ' view-not' ) + '">' + ( site.public ? 'Public' : 'Not yet public' ) + '</span>';
	const faculty = ( site ) => ( site.people.find( ( p ) => 'faculty' === p.standing ) || { name: 'nobody yet' } ).name;

	/* ---- one site, opened ---- */
	function says( site ) {
		return '<ul class="says">' + D.dials.map( ( dial ) => {
			const level = reading( site, dial );
			const mine = site.notices.filter( ( n ) => n.dial === dial.code );
			let text = mine.map( ( n ) => esc( n.text ) + ( n.link ? ' <a href="' + esc( n.link ) + '">See the report</a>' : '' ) ).join( '  ' );
			if ( 'none' === level ) {
				text = 'Nothing has been read for this site' + ( dial.from ? ': ' + esc( dial.from ) + ' has not reported on it.' : '.' );
			}
			return '<li class="say say-' + level + '">' + mark( level, '' ) + '<span class="say-dial">' + esc( dial.name ) + '</span>'
				+ '<span class="say-text"><span class="say-word">' + WORD[ level ] + ( text ? ':' : '.' ) + '</span> ' + text + '</span></li>';
		} ).join( '' ) + '</ul>';
	}

	function people( site ) {
		const own = 'faculty' === standing( site );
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
				+ '<fieldset class="levels"><legend>What they may do</legend>'
				+ '<label><input type="radio" name="level-' + esc( site.domain ) + '" value="proposer" checked> <span><b>Proposer</b> drafts and suggests changes.  Nothing they write is published until you or an approver says so.</span></label>'
				+ '<label><input type="radio" name="level-' + esc( site.domain ) + '" value="approver"> <span><b>Approver</b> publishes, and decides on what proposers send.</span></label></fieldset>'
				+ '<button type="submit" class="button">Invite</button>'
				+ '<p class="small">They will find this site on their own page the next time they sign in.  No mail is sent.</p></form></details>';
		} else if ( standing( site ) ) {
			out += '<p class="small">Only a site’s faculty member invites people to it.</p>';
		}
		return out;
	}

	function sheet( site ) {
		const own = 'faculty' === standing( site );
		const later = [];
		if ( standing( site ) ) {
			later.push( lacking( 'ask', 'A copy to take away', 'The hosting team can make one today.  The button is not on this page yet.' ) );
			if ( ! site.public ) {
				later.push( lacking( 'ask', 'Launch this site', 'The hosting team launches a site when its checklist is done.  Ask them.' ) );
			}
		}
		later.push( lacking( 'ask', 'Earlier names, and where they point', site.old.length ? 'It has ' + plural( site.old.length, 'earlier name', 'earlier names' ) + '.  The host knows them; this page does not show them yet.' : 'The host keeps them; this page does not show them yet.' ) );
		later.push( lacking( 'ask', 'Its plugins and theme', 'The host lists them on request.  Not on this page yet.' ) );
		later.push( lacking( 'not', 'Page views', 'Waits on a counting service, and the nightly fetch.' ) );
		later.push( lacking( 'not', 'Back up, copy or check it now', 'Waits on a job queue.' ) );
		if ( 'whole' === me.kind ) {
			later.push( lacking( 'not', 'Break glass', 'Waits on the access record, and on telling owners.' ) );
		}

		let asks = '';
		if ( me.may_hold ) {
			asks = site.held
				? '<div class="asks"><button type="button" class="button button-quiet" data-ask="release" data-site="' + esc( site.domain ) + '">Ask for release</button><span class="small">You asked for this hold, so you can ask for its release.</span></div>'
				: '<div class="asks"><button type="button" class="button button-quiet" data-ask="hold" data-site="' + esc( site.domain ) + '">Ask for a hold</button><span class="small">A hold takes the site out of view until someone releases it.  It needs a reason.</span></div>';
		}

		return '<div class="sheet">'
			+ ( site.held ? '<p class="held"><strong>On hold.</strong>  ' + esc( site.held.reason ) + '  Asked for by ' + esc( site.held.by ) + '.</p>' : '' )
			+ '<div class="sheet-cols"><div><h4>What the host has to say</h4>' + says( site ) + '</div>'
			+ '<div><h4>The site</h4><dl class="facts">'
			+ '<div><dt>Last edited</dt><dd>' + ( site.changed ? esc( site.changed ) + ' <span class="small">' + esc( site.ago ) + '</span>' : 'Nothing published yet' ) + '</dd></div>'
			+ '<div><dt>Space used</dt><dd>' + space( site ) + '</dd></div>'
			+ '<div><dt>In view</dt><dd>' + view( site ) + '</dd></div>'
			+ '</dl><h4>Who has access</h4>' + people( site ) + '</div></div>'
			+ asks
			+ '<div><h4>Not on this page yet</h4><ul class="later">' + later.join( '' ) + '</ul></div>'
			+ '</div>';
	}

	/* ---- a site as a row of the outline ---- */
	const row = ( site ) => '<details id="site-' + esc( site.domain ) + '" class="site' + ( site.held ? ' site-held' : '' ) + '"><summary class="row">'
		+ '<span class="cell-name"><span class="site-title">' + esc( site.title ) + ( site.held || ! site.public ? ' ' + view( site ) : '' ) + '</span><span class="site-where">' + esc( site.domain ) + '</span></span>'
		+ '<span class="cell-who">' + esc( faculty( site ) ) + '</span>'
		+ '<span class="cell-edited">' + ( site.changed ? esc( site.ago ) : 'Not yet' ) + '</span>'
		+ strip( [ site ], false ) + words( [ site ], false ) + '<span class="cell-space">' + space( site ) + '</span>'
		+ '<span class="chev" aria-hidden="true"></span></summary>' + sheet( site ) + '</details>';

	function branch( node, depth ) {
		const all = sites.filter( ( s ) => under( node.code ).includes( s.node ) );
		const here = sites.filter( ( s ) => s.node === node.code );
		const needs = all.filter( ( s ) => D.dials.some( ( d ) => 'needs' === reading( s, d ) ) || s.held ).length;
		const said = plural( all.length, 'site', 'sites' ) + ( needs ? ', ' + needs + ( 1 === needs ? ' needs someone' : ' need someone' ) : '' );
		return '<details class="unit unit-' + depth + '" open><summary class="row row-unit">'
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
		return '<ol class="dials">' + D.dials.map( ( dial ) => {
			const n = { needs: 0, look: 0, none: 0, fine: 0 };
			sites.forEach( ( s ) => n[ reading( s, dial ) ]++ );
			const level = n.needs ? 'needs' : n.look ? 'look' : 'fine';
			const parts = [];
			if ( n.needs ) {
				parts.push( '<strong>' + plural( n.needs, 'site needs someone', 'sites need someone' ) + '</strong>' );
			}
			if ( n.look ) {
				parts.push( n.look + ' to look at' );
			}
			if ( ! parts.length ) {
				parts.push( 'Fine on ' + ( n.fine === sites.length ? ( 1 === n.fine ? 'your site' : 'all ' + n.fine ) : n.fine ) );
			}
			if ( n.none ) {
				parts.push( n.none + ' with no reading' );
			}
			return '<li class="dial dial-' + level + '">' + mark( level, '' ) + '<span class="dial-name">' + esc( dial.name ) + '</span><span class="dial-said">' + parts.join( ', ' ) + '</span></li>';
		} ).join( '' )
			+ '<li class="dial dial-pencil"><span class="tag">Not yet</span><span class="dial-name">Accessibility</span><span class="dial-said">Waits on an institution’s checker.  It has no reading, so it is in no row below.</span></li></ol>';
	}

	function welcome() {
		const unit = D.nodes.find( ( n ) => n.code === me.root );
		// Someone who may write a unit's welcome is shown where it goes even before there is one.
		if ( 'college' !== me.kind || ! unit || ( ! unit.welcome && ! me.may_welcome ) ) {
			return '';
		}
		const w = unit.welcome || { text: '' };
		return '<section class="welcome">'
			+ ( w.text ? '<p class="welcome-text">' + esc( w.text ) + '</p><p class="small">The college’s own words.  Written by ' + esc( w.by ) + ', ' + esc( w.on ) + '.</p>'
				: '<p class="small">Nobody has written a welcome for ' + esc( unit.name ) + ' yet.  It is shown here, above the list, as the unit’s own words.</p>' )
			+ ( me.may_welcome ? '<details class="welcome-edit"><summary>' + ( w.text ? 'Change the welcome' : 'Write the welcome' ) + '</summary><form data-ask="welcome" data-node="' + esc( unit.code ) + '" onsubmit="return false">'
				+ '<label class="field"><span>The welcome, in plain text</span><textarea name="text" rows="4" maxlength="600">' + esc( w.text ) + '</textarea></label>'
				+ '<p class="small">Up to 600 characters.  No links or formatting.  It is shown above this list with your name and the day.</p>'
				+ '<button type="submit" class="button">Save the welcome</button></form></details>' : '' ) + '</section>';
	}

	/* ---- a researcher's page: their sites, opened ---- */
	const card = ( site ) => '<article class="card' + ( site.held ? ' site-held' : '' ) + '"><header class="card-head">'
		+ '<div><h3 class="card-title">' + esc( site.title ) + '</h3><p class="site-where"><a href="#">' + esc( site.domain ) + '</a> ' + view( site ) + '</p>'
		+ '<p class="card-standing">You are ' + ( 'faculty' === standing( site ) ? 'its faculty member' : ( 'approver' === standing( site ) ? 'an approver' : 'a proposer' ) + ' here, invited by ' + esc( faculty( site ) ) ) + '.</p></div>'
		// On a host the door is the site's own sign-in, which knows a reader who came from here.  A site that is files has none.
		+ ( D.viewer && ! site.door ? '<div class="card-go"><span class="small">This site is a folder of files.  It has no dashboard to open.</span></div>'
			: '<div class="card-go"><a class="button" href="' + esc( D.viewer ? site.door : '#' ) + '">Open its dashboard</a><span class="small">' + esc( site.door_note || 'On campus or the VPN.  You are already signed in.' ) + '</span></div>' )
		+ '</header>' + sheet( site ) + '</article>';

	/* ---- the reader's own sites, on a page that is a unit's: the same card, folded ---- */
	const folded = ( site ) => card( site ).replace( '</header>', '</header><details class="card-more"><summary><span class="card-more-say">What the host has to say, and who has access</span>'
		+ words( [ site ], false ) + '<span class="chev" aria-hidden="true"></span></summary>' ).replace( /<\/article>$/, '</details></article>' );
	function yours() {
		if ( ! mine.length ) {
			return '';
		}
		const where = root ? root.name : 'the list below';
		const said = ! apart.length ? ( 1 === mine.length ? 'It is' : 'They are' ) + ' also in the outline below.'
			: apart.length === mine.length ? ( 1 === mine.length ? 'It is' : 'They are' ) + ' outside ' + where + ', so ' + ( 1 === mine.length ? 'it is' : 'they are' ) + ' not counted or listed below.'
				: plural( apart.length, 'is', 'are' ) + ' outside ' + where + ', and not counted or listed below.';
		return '<section class="yours"><h2>Your sites</h2><p class="small">' + plural( mine.length, 'site', 'sites' ) + ' you run or were invited to.  ' + esc( said ) + '</p>'
			+ mine.map( folded ).join( '' ) + '</section>';
	}

	function aside() {
		let out = pencil( 'not', 'From the hosting team', 'Notices to everyone: planned work, changes to the service.  Nothing stands in its way; it is not built.' )
			+ '<div class="aside-live"><span class="aside-name">Ask for a new site</span><span class="small">A person on the hosting team reads every request.  Nothing is made by asking.</span>'
			+ ( 3 <= open.length ? '<span class="small">You have three requests waiting, so the form is closed for now.</span>' : '<a href="#ask-for-a-site">Go to the form</a>' ) + '</div>';
		if ( 'researcher' === me.kind ) {
			out += pencil( 'not', 'Want help building your site?', 'An assistant that drafts and proposes, inside your own permissions.  Waits on the site agent.' )
				+ pencil( 'not', 'The terms you accepted, and when', 'Waits on the terms pair.' );
		}
		return out;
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
				if ( 'fine' !== r ) {
					tags.push( 'dial:' + dial.code );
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
		D.dials.forEach( ( dial ) => ( style[ 'dial:' + dial.code ] = { label: dial.name } ) );
		return { nodes, schema: { order: { reading: RANKED }, strips: [ 'reading', 'dial', 'view' ], alarms: [ 'view:held' ],
			labels: { reading: 'Worst reading', dial: 'On which dial', view: 'In view' }, style } };
	}
	function map() {
		if ( 'researcher' === me.kind ) {
			return '';
		}
		return '<details class="map" open><summary><span class="map-title">The tree as a map</span><span class="small">The same sites as the outline below.  Choosing one takes you to its row.</span></summary>'
			+ ( installed ? '<hier-loom route="orthogonal" layout="tree" export-name="sites" theme="' + ( 'dark' === ask.get( 'scheme' ) ? 'dark' : 'light' ) + '"></hier-loom>'
				: '<div class="pencil"><span class="tag">Not installed</span><span class="pencil-name">The map is not installed</span><span class="pencil-waits">This copy has no hierloom beside it, so the outline below stands alone.  Nothing is missing from it.</span></div>' )
			+ '</details>';
	}

	/* ---- asking for a site: the reader's requests, the hosting team's list, and the form ---- */
	const KIND = { 'static': 'A site built from files', wordpress: 'A site written in the browser', unsure: 'Kind not chosen yet' };
	const STATUS = { waiting: 'Waiting', question: 'We have a question', approved: 'Approved', made: 'Made', declined: 'Declined' };
	const unitName = ( unit ) => ( D.nodes.find( ( n ) => n.code === unit ) || { name: unit } ).name;
	function request( a, team ) {
		const said = a.answer ? '<p class="ask-answer"><span class="small">The hosting team' + ( a.answered ? ', ' + esc( a.answered ) : '' ) + '</span>' + esc( a.answer ) + '</p>' : '';
		const whose = ( a.for && a.asked_by && a.for !== a.asked_by ? '  For ' + esc( a.for ) + ', asked by ' + esc( a.asked_by ) + '.' : '' )
			+ ( a.with ? '  ' + esc( a.with ) + ' is to manage it with them.' : '' );
		let then = '';
		if ( team ) {
			// The hosting team answers at the host; the page only shows what is waiting and what to type.
			then = '<dl class="facts ask-facts"><div><dt>Whose it will be</dt><dd>' + esc( a.for || '' ) + ' <span class="small">' + esc( a.owner || '' ) + '</span></dd></div>'
				+ '<div><dt>Asked by</dt><dd>' + esc( a.asked_by || '' ) + ' <span class="small">' + esc( a.by || '' ) + '</span></dd></div>'
				+ ( a.helper ? '<div><dt>Day-to-day work</dt><dd>' + esc( a.helper ) + '</dd></div>' : '' )
				+ ( a.note ? '<div><dt>Their note</dt><dd class="ask-note">' + esc( a.note ) + '</dd></div>' : '' ) + '</dl>'
				+ '<p class="small">Answered at the host: <code>site-requests ' + esc( a.id ) + ' ' + ( 'approved' === a.status ? '--made ADDRESS' : '--approve' ) + '</code>, or <code>--question --say "…"</code>, or <code>--decline --say "…"</code>.</p>';
		} else if ( 'waiting' === a.status ) {
			// Waiting again after a question: show what the hosting team asked and what was said back, each as its own.
			then = ( a.reply ? '<p class="small">The hosting team asked: “' + esc( a.answer ) + '”  You answered, ' + esc( a.replied ) + ': “' + esc( a.reply ) + '”</p>' : '' )
				+ '<p class="small">A person reads every request.  Expect an answer within ' + esc( SAYS.within ) + ', on this page.</p>';
		} else if ( 'question' === a.status ) {
			then = '<form class="ask-reply" data-ask="reply" data-request="' + esc( a.id ) + '" onsubmit="return false">'
				+ '<label class="field"><span>Your answer</span><textarea name="text" rows="3" maxlength="600" required></textarea></label>'
				+ '<p class="small">Up to 600 characters, in plain words.  It goes to the hosting team, and the request waits for them again.</p>'
				+ '<button type="submit" class="button">Send the answer</button></form>';
		} else if ( 'approved' === a.status ) {
			then = '<p class="small">The hosting team is making it.  It appears under “Your sites” when it is ready.</p>';
		} else if ( 'made' === a.status && a.site ) {
			then = '<p class="small">It is ' + esc( a.site ) + ', under “Your sites”.</p>';
		}
		return '<li class="ask ask-' + esc( a.status ) + '"><div class="ask-head">' + ( 'question' === a.status ? mark( 'look', '' ) : '' ) + '<span class="ask-status">' + STATUS[ a.status ] + '</span>'
			+ '<span class="ask-name">' + esc( a.name ) + '</span><span class="small ask-id">Request ' + esc( a.id ) + '</span></div>'
			+ '<p class="ask-what">' + KIND[ a.kind ] + ( a.unit ? ', in ' + esc( unitName( a.unit ) ) : '' ) + '.  Asked ' + esc( a.on ) + '.' + ( team ? '' : whose ) + '</p>'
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
			+ '<p class="small">Nothing is made by asking.  Each is answered at the host, and the person who asked reads the answer on their own page.</p>'
			+ '<ul class="ask-list">' + queue.map( ( a ) => request( a, true ) ).join( '' ) + '</ul></details>';
	}

	// The two kinds are described where they are chosen, side by side and row for row, files first.
	const point = ( name, text ) => '<span class="kind-point"><b>' + name + '</b> ' + text + '</span>';
	const kind = ( value, name, lead, points ) => '<div class="kind"><span class="kind-head"><input type="radio" name="kind" value="' + value + '" id="kind-' + value + '" aria-describedby="about-' + value + '" required>'
		+ '<label for="kind-' + value + '">' + name + '</label></span><span class="kind-about" id="about-' + value + '"><span class="kind-lead">' + lead + '</span>' + points.join( '' ) + '</span></div>';
	function askForm() {
		const head = fresh && ! asks.length ? 'Ask for a site' : sites.length || mine.length ? 'Ask for another site' : 'Ask for a site';
		if ( 3 <= open.length ) {
			return '<section class="ask-site" id="ask-for-a-site"><h2>' + head + '</h2><p>You have three requests waiting.  The hosting team will answer those first, and then the form opens again.</p></section>';
		}
		const units = D.nodes.filter( ( n ) => 'researcher' !== me.kind && under( me.root ).includes( n.code ) );
		const depth = ( n ) => n.code === me.root ? 0 : 1 + depth( D.nodes.find( ( up ) => up.code === n.parent ) || { code: me.root } );
		const where = units.length
			? '<select name="unit" id="ask-unit"><option value="">Choose one</option>' + units.map( ( n ) => '<option value="' + esc( n.code ) + '">' + '\u00a0\u00a0'.repeat( depth( n ) ) + esc( n.name ) + '</option>' ).join( '' ) + '</select>'
			: '<input type="text" name="unit" id="ask-unit" maxlength="120">';
		const form = '<form data-ask="site" onsubmit="return false">'
			+ '<fieldset class="kinds"><legend>Which kind of site?</legend><p class="small kinds-say">Both are fully supported here, and neither is the beginner’s version of the other.  The difference is where you do the writing.</p><div class="kinds-two">'
			+ kind( 'static', 'A site built from files', 'You write your pages as plain text files, on your own computer, and a site generator turns them into a website.  We suggest ' + esc( SAYS.suggest ) + '; ' + esc( SAYS.also ) + ' work too.  You publish the finished site here.', [
				point( 'What it asks of you', 'Someone in the group who is comfortable editing text files and running a command or two.  Most groups that already use GitHub or write in Markdown are there already.' ),
				point( 'What you get', 'A fast site with nothing to log into and nothing to keep patched, so there is very little that can break or be broken into.  Your pages live in a folder you own, and will open in any text editor in twenty years.' ),
				point( 'What it costs you later', 'Almost nothing.  You change a file and publish again.  For now, the hosting team puts each new version in place for you.' ),
				point( 'What it does not do by itself', 'A contact form, or a roster that people agree to join.  You write those pages by hand.' ) ] )
			+ kind( 'wordpress', 'A site written in the browser', 'You sign in and edit your pages in WordPress, the way you would write a document.  Your site starts with draft pages for a research group already in place, and the guide walks you through each one.', [
				point( 'What it asks of you', 'Nothing beyond a browser and an afternoon.  You never touch a file.' ),
				point( 'What you get', 'A contact form, a people page that asks each person’s agreement before they appear, a publication list imported from your citation manager, and a checker that flags accessibility problems as you write.' ),
				point( 'What it costs you later', 'A little looking after.  The hosting team keeps WordPress and its plugins up to date every night, but a site you sign into is a site someone has to keep an eye on: who has an account, and whether the pages are still true.' ),
				point( 'What it does not do', 'Install plugins or themes of your own.  You choose from the catalog.' ) ] )
			+ '</div><div class="kind kind-unsure"><span class="kind-head"><input type="radio" name="kind" value="unsure" id="kind-unsure" aria-describedby="about-unsure"><label for="kind-unsure">Not sure yet: suggest one</label></span>'
			+ '<span class="kind-about" id="about-unsure"><span class="kind-lead">Tell us a little about the group in the note below, and we will suggest one.</span></span></div>'
			+ '<p class="small">Whichever you choose, you can take a full copy of your site away at any time.</p></fieldset>'
			+ '<div class="ask-fields">'
			+ '<label class="field" for="ask-group"><span>The group’s name</span><input type="text" name="group" id="ask-group" minlength="3" maxlength="120" required><i class="small">As it should appear on the site.  For example, “The Allard Lab” or “Coastal Sediments Group”.</i></label>'
			+ '<label class="field" for="ask-unit"><span>Where the group sits</span>' + where + '<i class="small">' + ( units.length ? 'If it is somewhere else, leave this and say where in the note.' : 'The college and department.' ) + '</i></label>'
			+ '<label class="field" for="ask-owner"><span>The faculty or staff member responsible</span><input type="email" name="owner" id="ask-owner" placeholder="' + esc( D.invite_hint || 'name@northwinds.example' ) + '">'
			+ '<i class="small">The person who leads the group.  The site will be theirs: they decide what goes on it and who may help.  A site here belongs to a member of the faculty or staff.  Leave this empty only if that is you.  If you are asking for someone else, as students often do, give their campus address, and the hosting team will check with them before the site is made.</i></label>'
			+ '<div class="field"><label for="ask-helper"><span>Someone to manage the site with them <em>optional</em></span></label>'
			+ '<label class="check"><input type="checkbox" name="helper_me" value="1" onchange="this.form.querySelector(\'[name=helper]\').disabled = this.checked"> That is me: I will be setting the site up.</label>'
			+ '<input type="email" name="helper" id="ask-helper" placeholder="' + esc( D.invite_hint || 'name@northwinds.example' ) + '">'
			+ '<i class="small">One person who can act for them on this site: write, publish and approve.  Often the person filling in this form.  The hosting team checks with the site’s owner first, and that person is let in when the site is made.  The owner can add more people from this page afterwards.</i></div>'
			+ '<label class="field field-wide" for="ask-note"><span>Anything we should know <em>optional</em></span><textarea name="note" id="ask-note" rows="4" maxlength="600"></textarea>'
			+ '<i class="small">An old site you are replacing, a date you are working towards, or why you are not sure which kind to choose.  Up to 600 characters.</i></label>'
			+ '</div><div class="ask-send"><button type="submit" class="button">Ask for the site</button>'
			+ '<span class="small">Nothing is made by asking.  The request appears on this page as Waiting, then Approved or We have a question.  When the site is made it appears under “Your sites”.</span></div></form>';
		// On someone's first visit the form is the page.  Anywhere else it waits behind its heading.
		return '<section class="ask-site" id="ask-for-a-site"><h2>' + head + '</h2>'
			+ ( fresh && ! asks.length ? form : '<details class="ask-fold"><summary>Open the form</summary>' + form + '</details>' ) + '</section>';
	}

	function results() {
		// On a host, whoever asked for something is shown what became of it: a refusal nobody sees is a silence.
		if ( ! asked.length ) {
			return '';
		}
		const ASKED = { hold: 'A hold on ', release: 'Release of ', invite: 'An invitation to ', 'take-off': 'Taking someone off ', site: 'A new site', reply: 'An answer to the hosting team', welcome: 'A unit’s welcome' };
		return '<section class="asked"><h2>What was asked here, and what the host did</h2><table><thead><tr><th>When</th><th>Who</th><th>Asked for</th><th>Outcome</th></tr></thead><tbody>'
			+ asked.map( ( r ) => '<tr><td>' + esc( r.at ) + '</td><td>' + esc( r.by ) + '</td><td>' + ( ASKED[ r.action ] || 'A request about ' ) + esc( r.site ) + '</td><td>' + ( 'done' === r.outcome ? 'Done' : '<strong>Refused</strong>' ) + ( r.detail ? ': ' + esc( r.detail ) : '' ) + '</td></tr>' ).join( '' )
			+ '</tbody></table></section>';
	}

	const root = D.nodes.find( ( n ) => n.code === me.root );
	const title = fresh ? 'Welcome' : { researcher: 'Your sites', college: root && root.name, whole: 'Sites you look after' }[ me.kind ];
	const lede = {
		researcher: fresh ? 'This is the university’s service for research websites: one site for each lab, group, project or center, on a university address, kept up to date and backed up every night by the hosting team.  The site belongs to the group.  The faculty member who leads the group decides what goes on it and who else may work on it.'
			: plural( sites.length, 'site', 'sites' ) + ': the ones you run, and the ones you were invited to.',
		college: plural( sites.length, 'site', 'sites' ) + ' under ' + ( root ? root.name : 'this part of the tree' ) + '.  You are reading: nothing on a site can be changed from here' + ( mine.length ? ', except on your own, which come first.' : '.' ),
		whole: plural( sites.length, 'site', 'sites' ) + ' at ' + D.host.institution + '.  You can ask for a site to be put on hold.',
	}[ me.kind ];

	const columns = '<div class="row row-head" aria-hidden="true"><span class="cell-name">Site</span><span class="cell-who">Who runs it</span><span class="cell-edited">Last edited</span>'
		+ '<span class="strip strip-head">' + D.dials.map( ( d ) => '<span><i>' + esc( d.name ) + '</i></span>' ).join( '' ) + '</span><span class="cell-space">Space used</span><span class="chev"></span></div>';

	const bar = '<header class="bar"><span class="bar-host">' + esc( D.host.name ) + '</span><span class="bar-inst">' + esc( D.host.institution ) + '</span>'
		+ '<span class="bar-me">' + esc( me.name ) + '</span><a class="bar-out" href="#">Sign out</a></header>';
	const top = '<div class="head"><h1>' + esc( title ) + '</h1>'
		+ ( me.above ? '<p class="small above">Part of ' + esc( me.above.join( ' › ' ) ) + '</p>' : '' )
		+ '<p class="say-big">' + headline() + '</p><p class="lede">' + esc( lede ) + ( fresh ? '' : '  This list was written by the host ' + esc( D.generated ) + ' ago.' ) + '</p>'
		+ ( fresh && ! asks.length ? '<p class="lede">You do not have a site yet.  To get one, ask below.  A person on the hosting team reads every request, so it is not instant: expect an answer within ' + esc( SAYS.within ) + '.  The answer appears on this page.  Nothing is sent by email.</p>' : '' ) + '</div>';
	// Requests still open are said first; ones already answered sit beside the form.
	const early = open.length ? yourAsks() : '', late = open.length ? '' : yourAsks();

	document.getElementById( 'dash' ).innerHTML = bar + ( fresh
		? '<main class="page page-fresh">' + top + early + late + askForm() + results() + '</main>'
		: '<main class="page">' + top + early + theQueue()
			+ yours() + welcome() + tiles() + map()
			+ '<div class="cols"><div class="main">'
			+ ( 'researcher' === me.kind ? sites.map( card ).join( '' ) : '<div class="outline">' + columns + branch( root, 0 ) + '</div>' )
			+ late + askForm() + results()
			+ '<p class="small foot">What the host has to say comes from its nightly check of every site, last run ' + esc( D.night ) + '.  ' + ( D.rehearsed ? 'Rebuilding this host from its backups was last rehearsed on ' + esc( D.rehearsed ) + '.' : 'Nobody has recorded a rehearsal of rebuilding this host from its backups.' ) + '</p>'
			+ '</div><aside class="aside"><h2 class="vh">Also here</h2>' + aside() + '</aside></div></main>' );

	const loom = document.querySelector( '.rwh-dash hier-loom' );
	if ( loom ) {
		loom.data = mapData();
		// Choosing a site on the map opens its row in the outline.
		loom.addEventListener( 'hierloom:open', ( event ) => {
			// Never the widget's own navigation: a choice on the map only ever opens a row on this page.
			event.preventDefault();
			const at = document.getElementById( 'site-' + event.detail.id );
			if ( at ) {
				at.open = true;
				at.scrollIntoView( { block: 'center' } );
				at.querySelector( 'summary' ).focus();
			}
		} );
	}
}() );
