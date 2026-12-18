/*
 * The forms on the dash: what each button does.
 *
 * Nothing here decides anything or changes anything.  A press writes down
 * what was asked, who is signed in and when, as one ordinary form sent to
 * this site; the host reads it within a minute or two, checks it against its
 * own records and carries it out or refuses it.  The answer appears under
 * "What was asked here".  Nothing is fetched and nothing is sent anywhere else.
 *
 * Connected: inviting someone to a site, taking someone off it, a unit's
 * welcome, asking for a new site, answering a question about that request,
 * asking for a hold (with its reason, on this page) and for its release,
 * asking to help look after a unit's sites, and what a lead does about the
 * people named on their units: answering someone who asked to help, taking
 * back a yes that still waits, taking someone off.  A form that is not
 * connected says so when pressed, beside its button.
 */
( function () {
	const page = window.RWH_PAGE || {};
	const dash = document.getElementById( 'dash' );
	if ( ! dash ) {
		return;
	}

	function note( beside, words ) {
		let said = beside.parentNode.querySelector( '.rwh-said' );
		if ( ! said ) {
			said = document.createElement( 'p' );
			said.className = 'small rwh-said';
			said.setAttribute( 'role', 'status' );
			beside.parentNode.appendChild( said );
		}
		said.textContent = words;
	}

	// One ordinary form, sent by the browser.  Every value is set as a value, never written as markup.
	function send( fields ) {
		const form = document.createElement( 'form' );
		form.method = 'post';
		form.action = String( page.post || '' );
		const all = Object.assign( { action: 'research_web_hosting_desk_request', _wpnonce: String( page.nonce || '' ), from: 'dash' }, fields );
		Object.keys( all ).forEach( ( name ) => {
			const field = document.createElement( 'input' );
			field.type = 'hidden';
			field.name = name;
			field.value = String( all[ name ] );
			form.appendChild( field );
		} );
		document.body.appendChild( form );
		form.submit();
	}

	// Only the forms this script sends for the page.  A form with no data-ask is an ordinary one and sends itself:
	// publishing an archive is, since a file cannot be handed over any other way.
	dash.querySelectorAll( 'form[data-ask]' ).forEach( ( form ) => {
		form.onsubmit = null;
		form.addEventListener( 'submit', ( event ) => {
			event.preventDefault();
			const button = form.querySelector( 'button[type="submit"]' ) || form;
			if ( 'site' === form.dataset.ask ) {
				// Asking for a new site.  The fields are read by their names; the host keeps each as plain words.
				const value = ( name ) => {
					const field = form.querySelector( '[name="' + name + '"]:not([type="radio"]), [name="' + name + '"]:checked' );
					return field ? field.value.trim() : '';
				};
				if ( ! value( 'kind' ) || value( 'group' ).length < 3 ) {
					note( button, 'Choose what you are asking for, and give the group’s name.' );
					return;
				}
				// A site hosted somewhere else, to be listed.  The host reads the address by its own rules; this only saves a wait.
				// Nobody manages a listing with its owner: the desk and the host both drop that field for this kind.
				// A site to move here is asked for the same way, and says what it is built with.
				const listed = 'listed' === value( 'kind' );
				const move = 'move' === value( 'kind' );
				if ( ( listed || move ) && ! /^https:\/\/[^\s/]+\.[^\s/]+/i.test( value( 'address' ) ) ) {
					note( button, 'Give the site’s address, starting with https://' );
					return;
				}
				if ( move && ! value( 'built' ) ) {
					note( button, 'Say what the site is built with.  “Not sure” is an answer.' );
					return;
				}
				// A box that is ticked, by its name.  value() would give a box's value whether or not it is ticked.
				const ticked = ( name ) => {
					const box = form.querySelector( 'input[type="checkbox"][name="' + name + '"]' );
					return box && box.checked ? '1' : '';
				};
				const me = form.querySelector( '[name="helper_me"]' );
				send( { what: 'site', kind: value( 'kind' ), group: value( 'group' ), unit: value( 'unit' ), owner: value( 'owner' ), helper: me && me.checked ? '' : value( 'helper' ), helper_me: me && me.checked ? '1' : '', note: value( 'note' ), ref: value( 'ref' ), address: listed || move ? value( 'address' ) : '', line: listed ? value( 'line' ) : '', built: move ? value( 'built' ) : '', move_by: move ? value( 'by' ) : '', access: move ? ticked( 'access' ) : '', redirect: move ? ticked( 'redirect' ) : '' } );
				return;
			}
			if ( 'reply' === form.dataset.ask ) {
				const words = form.querySelector( 'textarea[name="text"]' );
				if ( ! words || ! words.value.trim() ) {
					note( button, 'Write your answer first.' );
					return;
				}
				send( { what: 'reply', request: form.dataset.request, text: words.value } );
				return;
			}
			if ( 'help' === form.dataset.ask ) {
				// Asking to be named on a unit's team.  Who is asking is whoever is signed in; no address is typed or sent.
				const unit = form.querySelector( 'select[name="unit"]' );
				const label = form.querySelector( 'input[name="label"]' );
				const words = form.querySelector( 'textarea[name="note"]' );
				const word = label ? label.value.trim().toLowerCase() : '';
				if ( ! unit || ! unit.value ) {
					note( button, 'Choose the unit first.' );
					return;
				}
				if ( word && ! /^[a-z][a-z0-9-]{0,19}$/.test( word ) ) {
					note( button, 'What you do there is one short word: letters, digits and hyphens, starting with a letter.' );
					return;
				}
				send( { what: 'help', unit: unit.value, label: word, note: words ? words.value : '' } );
				return;
			}
			if ( 'welcome' === form.dataset.ask ) {
				const words = form.querySelector( 'textarea[name="text"]' );
				send( { what: 'welcome', node: form.dataset.node, text: words ? words.value : '' } );
				return;
			}
			if ( 'help-answer' === form.dataset.ask ) {
				// A lead's answer to someone who asked to help.  Which of the three buttons was pressed is the answer; with
				// no button to go by, nothing is sent.  The one short word goes only with a yes.
				const pressed = event.submitter && 'answer' === event.submitter.name ? event.submitter : null;
				const as = form.querySelector( 'input[name="label"]' );
				const word = as ? as.value.trim().toLowerCase() : '';
				if ( ! pressed || -1 === [ 'yes', 'no', 'other' ].indexOf( pressed.value ) ) {
					note( button, 'Press one of the three answers.' );
					return;
				}
				if ( 'yes' === pressed.value && word && ! /^[a-z][a-z0-9-]{0,19}$/.test( word ) ) {
					note( pressed, 'What they are there for is one short word: letters, digits and hyphens, starting with a letter.' );
					return;
				}
				send( { what: 'help-answer', request: form.dataset.request, answer: pressed.value, label: 'yes' === pressed.value ? word : '' } );
				return;
			}
			if ( 'hold' === form.dataset.ask ) {
				// A hold is asked for where the reader is, with its reason.  The host decides whether they may.
				const why = form.querySelector( 'input[name="reason"]' );
				if ( ! why || ! why.value.trim() ) {
					note( button, 'Give the reason first.  The site’s owners are shown it.' );
					return;
				}
				send( { what: 'hold', site: form.dataset.site, reason: why.value.trim() } );
				return;
			}
			if ( 'invite' !== form.dataset.ask ) {
				note( button, 'Nothing was sent.  This form is not connected to the host yet; the hosting team can do this for you today.' );
				return;
			}
			const who = form.querySelector( 'input[name="who"]' );
			const level = form.querySelector( 'input[type="radio"]:checked' );
			if ( ! who || ! who.value.trim() || ! level ) {
				note( button, 'Give their address and choose what they may do.' );
				return;
			}
			send( { what: 'invite', site: form.dataset.site, who: who.value.trim(), level: level.value } );
		} );
	} );

	dash.querySelectorAll( 'button[data-ask]' ).forEach( ( button ) => {
		button.addEventListener( 'click', () => {
			const ask = button.dataset.ask, site = button.dataset.site;
			if ( 'take-off' === ask ) {
				if ( ! button.dataset.who ) {
					note( button, 'Only the site’s faculty member can take someone off it.' );
				} else if ( 'yes' !== button.dataset.sure ) {
					// Twice, so a slip of the hand takes nobody off a site.
					button.dataset.sure = 'yes';
					button.textContent = 'Press again to take ' + ( button.dataset.name || 'them' ) + ' off this site';
				} else {
					send( { what: 'take-off', site: site, who: button.dataset.who } );
				}
			} else if ( 'release' === ask ) {
				send( { what: 'release', site: site } );
			} else if ( 'unname' === ask || 'cancel-naming' === ask ) {
				// A lead takes someone off a unit, or takes back a yes that still waits.  Twice, as for a site.
				if ( 'yes' !== button.dataset.sure ) {
					button.dataset.sure = 'yes';
					button.textContent = 'unname' === ask ? 'Press again to take ' + button.dataset.who + ' off' : 'Press again to take back the yes to ' + button.dataset.who;
				} else {
					send( { what: ask, on: button.dataset.on, who: button.dataset.who } );
				}
			}
		} );
	} );

	const answers = {
		yes: 'Asked.  The host acts on requests within a minute or two and records what it did under “What was asked here”.  Reload this page to see it.',
		person: 'Sent.  It is on the hosting team’s list, and a person reads every one.  It appears under “Your requests” within a minute or two; reload this page to see it.  The answer comes on this page too.',
		incomplete: 'Nothing was asked: something was missing from the request.',
		soon: 'Nothing was asked: that came a moment after your last request.  Wait a few seconds and send it again.',
		failed: 'The request could not be written down, so nothing was asked.  Tell the hosting team.',
		nofile: 'Nothing was sent: no archive came with it.  Choose the zip of your site and send it again.',
		toobig: 'Nothing was sent: the archive is larger than this page takes.  The hosting team can publish a larger one for you.',
	};
	if ( answers[ page.asked ] ) {
		const said = document.createElement( 'p' );
		said.className = 'rwh-asked';
		said.setAttribute( 'role', 'status' );
		said.textContent = answers[ page.asked ];
		said.style.cssText = 'margin:0;padding:.75rem 1.5rem;font-weight:600';
		const bar = dash.querySelector( '.bar' );
		( bar && bar.parentNode ? bar.parentNode : dash ).insertBefore( said, bar ? bar.nextSibling : dash.firstChild );
	}
}() );
