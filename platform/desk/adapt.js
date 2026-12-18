/*
 * Between what the host writes and what the page draws.
 *
 * The host cuts one list for each person (desk-refresh) and the page's
 * script, dash.js, draws from window.DASH.  This turns the one into the
 * other and adds nothing of its own: every value here is either the host's,
 * already cut for this reader, or a word about time worked out from one.
 * Nothing is fetched, and nothing a site wrote is given a new meaning.
 */
( function () {
	const list = window.RWH_DESK || {};
	const page = window.RWH_PAGE || {};
	const text = ( value ) => ( 'string' === typeof value ? value : '' );
	const rows = ( value ) => ( Array.isArray( value ) ? value.filter( ( row ) => row && 'object' === typeof row ) : [] );

	// "3 days ago", from a day the host gave.  Words only; the day itself is shown beside them.
	function ago( day ) {
		const then = Date.parse( text( day ) + 'T00:00:00Z' );
		if ( ! day || isNaN( then ) ) {
			return '';
		}
		const days = Math.max( 0, Math.floor( ( Date.now() - then ) / 86400000 ) );
		if ( 0 === days ) {
			return 'today';
		}
		if ( days < 60 ) {
			return days + ( 1 === days ? ' day ago' : ' days ago' );
		}
		const months = Math.floor( days / 30 );
		return months < 24 ? months + ' months ago' : Math.floor( days / 365 ) + ' years ago';
	}

	const roots = rows( list.roots );
	const viewer = Object.assign( { name: '', kind: 'researcher', may_hold: false, may_welcome: false, asks_for_others: false }, list.viewer && 'object' === typeof list.viewer ? list.viewer : {} );
	if ( ! viewer.root && roots.length ) {
		viewer.root = text( roots[ 0 ].code );
		viewer.above = Array.isArray( roots[ 0 ].above ) ? roots[ 0 ].above : [];
	}

	window.DASH = {
		host: { name: text( page.host ), institution: text( page.institution ) },
		generated: text( page.generated_ago ) || 'some time',
		night: text( list.night ),
		rehearsed: text( list.rehearsed ),
		dials: rows( list.dials ).map( ( dial ) => ( { code: text( dial.code ), name: text( dial.name ) } ) ),
		nodes: rows( list.nodes ).map( ( node ) => {
			const made = { code: text( node.code ), parent: text( node.parent ), name: text( node.name ) };
			if ( node.welcome && 'object' === typeof node.welcome && text( node.welcome.text ) ) {
				made.welcome = { text: text( node.welcome.text ), by: text( node.welcome.by ), on: text( node.welcome.on ) };
			}
			return made;
		} ),
		sites: rows( list.sites ).map( ( site ) => ( {
			domain: text( site.domain ),
			title: text( site.title ) || text( site.domain ),
			node: text( site.node ),
			public: true === site.public,
			wordpress: false !== site.wordpress,
			changed: text( site.changed ),
			ago: ago( site.changed ),
			used_mb: 'number' === typeof site.used_mb ? site.used_mb : null,
			quota_mb: 'number' === typeof site.quota_mb ? site.quota_mb : null,
			yours: text( site.yours ),
			// A site built from files that the host fetches: the server it asks, and how the last try went.
			publish: site.publish && 'object' === typeof site.publish ? {
				server: text( site.publish.server ), published: text( site.publish.published ), tried: text( site.publish.tried ),
				said: text( site.publish.said ), ok: false !== site.publish.ok,
			} : null,
			// The site itself, as a visitor sees it.  Built here from the host's own name for the site, and only ever https.
			visit: text( site.domain ) ? 'https://' + text( site.domain ) + '/' : '',
			// The door to the site's own dashboard.  The address is the host's; from the dash, a site on the
			// campus sign-in sends the reader straight on, already known.  A site that is files has no dashboard.
			door: false !== site.wordpress && text( site.domain ) ? 'https://' + text( site.domain ) + '/wp-login.php' + ( 'campus' === site.sign_in ? '?from=dash' : '' ) : '',
			door_note: 'campus' === site.sign_in ? '' : 'This site signs in with a password of its own.',
			people: rows( site.people ).filter( ( person ) => text( person.standing ) ).map( ( person ) => ( {
				name: text( person.name ), standing: text( person.standing ), address: text( person.address ), since: text( person.since ),
			} ) ),
			readings: site.readings && 'object' === typeof site.readings ? site.readings : {},
			notices: rows( site.notices ).map( ( line ) => ( { dial: text( line.dial ), level: text( line.level ), text: text( line.text ), link: text( line.link ) } ) ),
			held: site.held && 'object' === typeof site.held ? { reason: text( site.held.reason ), by: text( site.held.by ) } : null,
			old: Array.isArray( site.old_names ) ? site.old_names.filter( ( name ) => 'string' === typeof name ) : [],
		} ) ),
		results: rows( list.results ).slice().reverse().map( ( result ) => ( {
			at: text( result.at ), by: text( result.by ), action: text( result.action ), site: text( result.site ),
			outcome: text( result.outcome ), detail: text( result.detail ),
		} ) ),
		checks: Array.isArray( list.checks ) ? list.checks.filter( ( check ) => 'string' === typeof check ) : [],
		invite_hint: text( page.invite_hint ),
		// Four phrases an institution may set; the page has its own for any that are not.
		words: ( function () {
			const said = page.words && 'object' === typeof page.words ? page.words : {};
			const kept = {};
			[ 'within', 'suggest', 'also', 'leader' ].forEach( ( key ) => {
				if ( text( said[ key ] ) ) {
					kept[ key ] = text( said[ key ] );
				}
			} );
			return kept;
		}() ),
		// On a host whose institution takes requests on a form of its own: that form's address, the host's word.
		ask_at: /^https:\/\/[a-z0-9.-]+(\/[A-Za-z0-9._~\/?&=%+-]*)?$/.test( text( page.ask_at ) ) ? text( page.ask_at ) : '',
		// For someone with nothing who could be named on a unit: the units to choose from, by the host's own names
		// for them, and the words people named on units here already carry.  Nothing else about any unit.
		units: rows( list.units ).filter( ( unit ) => /^[a-z0-9][a-z0-9-]{0,63}$/.test( text( unit.code ) ) ).map( ( unit ) => (
			{ code: text( unit.code ), name: text( unit.name ) || text( unit.code ), parent: text( unit.parent ) } ) ),
		team_labels: ( Array.isArray( list.team_labels ) ? list.team_labels : [] ).filter( ( word ) => 'string' === typeof word && /^[a-z][a-z0-9-]{0,19}$/.test( word ) ),
		// Requests for a new site: the reader's own, and for the hosting team everything still open.
		asks: rows( list.asks ),
		site_requests: rows( list.site_requests ),
		viewer: viewer,
	};
}() );
