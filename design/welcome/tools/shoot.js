// Fill looks/ with a picture of each theme's example home page, for the mock's "Pick a look" step.
//   node design/welcome/tools/shoot.js https://guide.example.edu
// The pictures are the host's own examples, so they stay out of the repository (looks/ is ignored).
const { chromium } = require( process.env.PLAYWRIGHT || '@playwright/test' );
const path = require( 'path' );
const base = ( process.argv[ 2 ] || '' ).replace( /\/$/, '' );
if ( ! base ) { console.error( 'name the guide: node shoot.js https://guide.example.edu' ); process.exit( 2 ); }
const THEMES = [ 'twentytwentyfive', 'twentytwentyfour', 'twentytwentythree', 'ipsum', 'extendable', 'ollie', 'kadence' ];
( async () => {
	const b = await chromium.launch();
	const p = await b.newPage( { viewport: { width: 1280, height: 1400 } } );
	for ( const t of THEMES ) {
		await p.goto( `${ base }/examples/wordpress/${ t }/`, { waitUntil: 'networkidle' } );
		// A host's own bar across the top is the host's, not the theme's: start below it.
		const top = await p.evaluate( () => { const bar = document.querySelector( '.rwh-bar, #rwh-bar, [data-rwh-bar]' ); return bar ? Math.round( bar.getBoundingClientRect().bottom ) : 0; } );
		await p.screenshot( { path: path.join( __dirname, '..', 'looks', `${ t }.png` ), clip: { x: 0, y: top, width: 1280, height: 1400 } } );
		console.log( t, 'from', top );
	}
	await b.close();
} )();
