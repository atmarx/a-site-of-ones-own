/*
 * The forms on the dash.
 *
 * The design draws four: invite someone, take someone off, change a college's
 * welcome, ask for a hold.  None of them is carried out by the host from this
 * page yet.  A button that looks as if it worked and did nothing would be the
 * worst thing on the page, so until each is connected, pressing it says so,
 * in words, beside the button.
 */
( function () {
	document.querySelectorAll( '#dash form' ).forEach( ( form ) => {
		form.onsubmit = null;
		form.addEventListener( 'submit', ( event ) => {
			event.preventDefault();
			let said = form.querySelector( '.rwh-not-sent' );
			if ( ! said ) {
				said = document.createElement( 'p' );
				said.className = 'small rwh-not-sent';
				said.setAttribute( 'role', 'status' );
				form.appendChild( said );
			}
			said.textContent = 'Nothing was sent.  This form is not connected to the host yet; the hosting team can do this for you today.';
		} );
	} );
}() );
