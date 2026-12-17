<?php
/*
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 * Applies this example to the site it is run on: the styles and the four
 * templates the README lists.  Run as the site's own account:
 *
 *     wp eval-file apply.php /path/to/this/folder
 *
 * The footer can end in a line of links, and they are the site's own to give:
 * each further argument is one, written "Words=https://address".
 *
 *     wp eval-file apply.php /path/to/this/folder "Ask for help=https://help.example.edu/sites"
 *
 * The folder holds no address of anyone's.  With none given the footer has
 * no such line, and a run without them takes away the line an earlier run
 * wrote.
 *
 * Everything it writes is what the Site Editor would have saved, in the
 * places it saves it.  It adds no code to the site, and a person can change
 * or undo any of it in the editor afterwards.  Running it again puts the
 * design back as it is here.
 *
 * The menu is part of the header here, so it is written too.  It does not
 * touch a page's words, the logo or any setting.
 */

if ( ! defined( 'WP_CLI' ) ) {
	exit;
}

$folder = isset( $args[0] ) ? rtrim( $args[0], '/' ) : __DIR__;
$theme  = wp_get_theme();
$name   = 'twentytwentyfive';

if ( $name !== $theme->get_stylesheet() ) {
	WP_CLI::error( 'This example is for Twenty Twenty-Five, and the site runs ' . $theme->get_stylesheet() . '.  Nothing was changed.' );
}

$files = array(
	array( 'wp_template', 'front-page', 'Front Page', 'front-page.html', '' ),
	array( 'wp_template', 'page', 'Pages', 'page.html', '' ),
	array( 'wp_template_part', 'header', 'Header', 'header.html', 'header' ),
	array( 'wp_template_part', 'footer', 'Footer', 'footer.html', 'footer' ),
);

// Read everything before anything is written, so a missing file changes nothing.
$read = function ( $path ) {
	$text = is_readable( $path ) ? file_get_contents( $path ) : false;
	if ( false === $text || '' === trim( $text ) ) {
		WP_CLI::error( 'Cannot read ' . $path . '.  Nothing was changed.' );
	}
	return $text;
};
$choice = function ( $path, $title ) use ( $read ) {
	$made = json_decode( $read( $path ), true );
	if ( ! is_array( $made ) || ( isset( $made['title'] ) ? $made['title'] : '' ) !== $title ) {
		WP_CLI::error( 'The theme\'s "' . $title . '" is not where this example expects it (' . $path . ').  Nothing was changed.' );
	}
	return $made;
};

$pairing = $choice( $theme->get_stylesheet_directory() . '/styles/typography/typography-preset-7.json', 'Literata & Fira Sans' );

/*
 * The site's color.  One color carries the header, the band under it, the
 * links and the rule above each card, and it is the institution's to choose:
 * give it as a further argument written "color=#1f4e79".  With none given it
 * is a gentle blue.  White words sit on it and it is the links' color on a
 * white page, so one too pale to read either way is refused.
 */
$color = '#3d6a96';
$others = array();
foreach ( array_slice( $args, 1 ) as $given ) {
	if ( ! preg_match( '/^colou?r=(.*)$/i', $given, $found ) ) {
		$others[] = $given;
		continue;
	}
	if ( ! preg_match( '/^#[0-9a-f]{6}$/i', $found[1] ) ) {
		WP_CLI::error( 'Not a color: ' . $given . '.  Write it as "color=#1f4e79", six digits.  Nothing was changed.' );
	}
	$color = strtolower( $found[1] );
}
$channels = array_map( 'hexdec', str_split( substr( $color, 1 ), 2 ) );
$weighed  = array();
foreach ( $channels as $channel ) {
	$share     = $channel / 255;
	$weighed[] = $share <= 0.03928 ? $share / 12.92 : pow( ( $share + 0.055 ) / 1.055, 2.4 );
}
$against_white = 1.05 / ( 0.2126 * $weighed[0] + 0.7152 * $weighed[1] + 0.0722 * $weighed[2] + 0.05 );
if ( $against_white < 4.5 ) {
	WP_CLI::error( sprintf( 'White words on %s would be hard to read: it measures %.1f to 1 and 4.5 is the least.  Choose a deeper color.  Nothing was changed.', $color, $against_white ) );
}
// The front page's cover runs from the color down to the same color at half its light.
$deep = sprintf( '#%02x%02x%02x', intdiv( $channels[0], 2 ), intdiv( $channels[1], 2 ), intdiv( $channels[2], 2 ) );

// The color takes the place of the theme's Accent 3, as when a person changes that one swatch in the editor.
$shipped = json_decode( $read( $theme->get_stylesheet_directory() . '/theme.json' ), true );
$palette = isset( $shipped['settings']['color']['palette'] ) && is_array( $shipped['settings']['color']['palette'] ) ? $shipped['settings']['color']['palette'] : array();
$placed  = false;
foreach ( $palette as $at => $swatch ) {
	if ( isset( $swatch['slug'] ) && 'accent-3' === $swatch['slug'] ) {
		$palette[ $at ]['color'] = $color;
		$placed                  = true;
	}
}
if ( ! $placed ) {
	WP_CLI::error( 'The theme\'s palette has no Accent 3 for the site\'s color to take the place of.  Nothing was changed.' );
}

$contents = array();
foreach ( $files as $one ) {
	$contents[ $one[3] ] = $read( $folder . '/' . $one[3] );
}

/*
 * The footer's links.  Each is the words a reader sees and an https address,
 * and both are the site's own: nothing here supplies one.
 */
$links = array();
foreach ( $others as $given ) {
	$at      = strpos( $given, '=https://' );
	$words   = false === $at ? '' : trim( substr( $given, 0, $at ) );
	$address = false === $at ? '' : esc_url_raw( substr( $given, $at + 1 ), array( 'https' ) );
	if ( '' === $words || '' === $address ) {
		WP_CLI::error( 'Not a link for the footer: ' . $given . '.  Write it as "Words=https://address".  Nothing was changed.' );
	}
	$links[] = '<a href="' . esc_url( $address ) . '">' . esc_html( $words ) . '</a>';
}
$line = '';
if ( $links ) {
	$line = '<!-- wp:paragraph {"fontSize":"medium"} -->' . "\n"
		. '<p class="has-medium-font-size">' . implode( ' · ', $links ) . '</p>' . "\n"
		. '<!-- /wp:paragraph -->';
}
$contents['footer.html'] = str_replace( "{{links}}\n", '' === $line ? '' : $line . "\n", $contents['footer.html'] );
$contents['front-page.html'] = str_replace( array( '{{color}}', '{{color-deep}}' ), array( $color, $deep ), $contents['front-page.html'] );

/*
 * The menu's two folds and the footer's two lists show a section's pages, and
 * a template names a page by its number, as the editor does when a person
 * picks one.  The numbers are looked up here.  A site with no such page gets
 * no fold and no list for it.
 */
$number = function ( $path ) {
	$page = get_page_by_path( $path );
	return $page instanceof WP_Post && 'publish' === $page->post_status ? (string) $page->ID : '';
};
foreach ( array( 'header.html', 'footer.html' ) as $file ) {
	$contents[ $file ] = preg_replace_callback(
		'/^<!-- wp:navigation(?:-submenu)? [^\n]*\{\{id:([a-z0-9\/-]+)\}\}[^\n]*\n/m',
		function ( $found ) use ( $number ) {
			$id = $number( $found[1] );
			return '' === $id ? '' : str_replace( '{{id:' . $found[1] . '}}', $id, $found[0] );
		},
		$contents[ $file ]
	);
	$contents[ $file ] = preg_replace_callback(
		'/<!-- wp:page-list \{"parentPageID":\{\{id:([a-z0-9\/-]+)\}\}[^\n]*?\/-->/',
		function ( $found ) use ( $number ) {
			$id = $number( $found[1] );
			return '' === $id ? '' : str_replace( '{{id:' . $found[1] . '}}', $id, $found[0] );
		},
		$contents[ $file ]
	);
}

// The site's account is nobody signed in, and what the editor saves would be cut down.
kses_remove_filters();

/*
 * Styles.  Step 1 of the README is the theme's own pairing, laid down as the
 * editor does; the other steps are set on top.  The palette is the theme's
 * default with one swatch changed: Accent 3 is the site's color.
 */
$part = function ( $made, $key ) {
	return isset( $made[ $key ] ) && is_array( $made[ $key ] ) ? $made[ $key ] : array();
};
$settings = $part( $pairing, 'settings' );
$styles   = $part( $pairing, 'styles' );
$settings['color']['palette']['theme'] = $palette;

$styles['typography'] = array_merge(
	$part( $styles, 'typography' ),
	array(
		'fontSize'   => '1.125rem',
		'fontWeight' => '400',
		'lineHeight' => '1.6',
	)
);
$styles['elements']['link']['color']['text']        = 'var:preset|color|accent-3';
// A link's focus ring is its own words' color: white on the band, the site's color on paper.
$styles['elements']['link'][':focus']['outline']   = array(
	'color'  => 'currentColor',
	'style'  => 'solid',
	'width'  => '2px',
	'offset' => '2px',
);
$styles['elements']['heading']['typography']['fontWeight'] = '500';
$styles['blocks']['core/heading']['spacing']['margin']    = array( 'top' => '2.25rem' );
$title_now                                         = isset( $styles['blocks']['core/site-title']['typography'] ) ? $styles['blocks']['core/site-title']['typography'] : array();
$styles['blocks']['core/site-title']['typography'] = array_merge(
	$title_now,
	array(
		'fontFamily'    => 'var:preset|font-family|literata',
		'fontStyle'     => 'normal',
		'fontWeight'    => '700',
		'textTransform' => 'none',
		'fontSize'      => '1.375rem',
	)
);
$styles['blocks']['core/list-item']['spacing']['margin'] = array(
	'top'    => '0.5em',
	'bottom' => '0.5em',
);

// Styles, Additional CSS.  First the focus rings and the menu's folds:
// - On the band and the cover the words are white, and so is a field's or a
//   button's ring there; the theme's own is dark, and can't be seen on them.
// - A fold's toggle in the menu is drawn 9 pixels square.  It is given a
//   24-pixel square to press, reaching into the space after it, so the menu
//   is laid out as before; its ring is drawn round the arrow.
$styles['css'] = implode(
	'',
	array(
		':is(.is-style-section-4,.wp-block-cover) :is(input,button,.wp-element-button):focus-visible{outline:2px solid var(--wp--preset--color--base);outline-offset:2px}',
		// WordPress's own "Skip to content" shows as a pale box over the header; its ring is drawn inside the box.
		'#wp-skip-link:focus{outline-offset:-5px}',
		'.wp-block-navigation .wp-block-navigation__submenu-icon{display:inline-flex;align-items:center;justify-content:flex-start;box-sizing:border-box;width:24px;height:24px;margin:calc((.6em - 24px)/2) calc(.6em - 24px) calc((.6em - 24px)/2) .25em}',
		'.wp-block-navigation .wp-block-navigation__submenu-icon svg{flex:none;width:.6em;height:.6em}',
		'.wp-block-navigation .wp-block-navigation__submenu-icon:focus-visible{outline:none}',
		'.wp-block-navigation .wp-block-navigation__submenu-icon:focus-visible svg{outline:2px solid currentColor;outline-offset:1px}',
	)
);

// The footer's map is two Page Lists, each under its heading: no bullets,
// the words' own color, underlined when pointed at or focused.
$styles['css'] .= implode(
	'',
	array(
		'footer .wp-block-page-list{list-style:none;padding:0;display:flex;flex-direction:column;gap:var(--wp--preset--spacing--20)}',
		'footer .wp-block-page-list a{color:inherit;text-decoration:none}',
		'footer .wp-block-page-list a:is(:hover,:focus){text-decoration:underline}',
	)
);

// Topic cards.  A card made by md2blocks' [!TOPICS] holds a Details block;
// the class "is-topics" is on the grid around them.  A click, a tap or a key
// opens one as any Details block opens, and its words show only then, so a
// screen reader's "expanded" is always true.  Pointing lifts the card, to say
// it can be opened; it shows no words, since words shown by pointing would
// need a script to be closed by Escape.  Nothing turns or fades for someone
// whose system asks for less motion.
$styles['css'] .= implode(
	'',
	array(
		'.is-topics .wp-block-details{align-self:stretch}',
		'.is-topics .wp-block-details summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:baseline;gap:1rem;font-family:var(--wp--preset--font-family--literata);font-weight:500}',
		'.is-topics .wp-block-details summary::-webkit-details-marker{display:none}',
		'.is-topics .wp-block-details summary::after{content:"+";content:"+"/"";flex:none;font-size:1.5em;line-height:1;color:var(--wp--preset--color--accent-3)}',
		'.is-topics .wp-block-details summary:focus-visible{outline:2px solid var(--wp--preset--color--accent-3);outline-offset:4px}',
		'.is-topics .wp-block-details[open] summary::after{transform:rotate(45deg)}',
		'.is-topics .wp-block-details p{margin-top:.75rem}',
		'@media (hover:hover) and (pointer:fine){',
		'.is-topics>.wp-block-group:is(:hover,:has(summary:focus-visible)){box-shadow:0 .75rem 2rem rgb(0 0 0/.14)}',
		'}',
		'@media (prefers-reduced-motion:no-preference){',
		'.is-topics .wp-block-details summary::after{transition:transform .2s}',
		'.is-topics>.wp-block-group{transition:box-shadow .2s}',
		'}',
	)
);

$styles_id = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
if ( ! $styles_id ) {
	WP_CLI::error( 'The site has nowhere to keep its styles.  Nothing was changed.' );
}
wp_set_object_terms( $styles_id, $name, 'wp_theme' );
$saved = wp_update_post(
	array(
		'ID'           => $styles_id,
		'post_content' => wp_slash(
			wp_json_encode(
				array(
					'version'                     => 3,
					'isGlobalStylesUserThemeJSON' => true,
					'settings'                    => $settings,
					'styles'                      => $styles,
				)
			)
		),
	),
	true
);
if ( is_wp_error( $saved ) ) {
	WP_CLI::error( 'The styles were not saved: ' . $saved->get_error_message() );
}
WP_CLI::log( 'Styles: Literata & Fira Sans, and the four settings on top.' );
WP_CLI::log( 'Color: ' . $color . ( in_array( 'color=' . $color, array_map( 'strtolower', str_replace( 'color=', 'color=', array_slice( $args, 1 ) ) ), true ) ? ', as given.' : ', the gentle blue it comes with; none was given.' ) );

/*
 * Templates.  One the site already has under the same name is replaced; the
 * editor keeps its earlier versions as revisions.
 */
foreach ( $files as $one ) {
	list( $type, $slug, $title, $file, $area ) = $one;
	$there = get_posts(
		array(
			'post_type'      => $type,
			'name'           => $slug,
			'post_status'    => array( 'publish', 'draft', 'auto-draft' ),
			'posts_per_page' => 1,
			'no_found_rows'  => true,
			'tax_query'      => array(
				array(
					'taxonomy' => 'wp_theme',
					'field'    => 'name',
					'terms'    => $name,
				),
			),
		)
	);
	$post  = array(
		'post_type'    => $type,
		'post_name'    => $slug,
		'post_title'   => $title,
		'post_status'  => 'publish',
		'post_content' => wp_slash( $contents[ $file ] ),
	);
	if ( $there ) {
		$post['ID'] = $there[0]->ID;
		$id         = wp_update_post( $post, true );
	} else {
		$id = wp_insert_post( $post, true );
	}
	if ( is_wp_error( $id ) ) {
		WP_CLI::error( $title . ' was not saved: ' . $id->get_error_message() );
	}
	wp_set_object_terms( $id, $name, 'wp_theme' );
	if ( '' !== $area ) {
		wp_set_object_terms( $id, $area, 'wp_template_part_area' );
	}
	WP_CLI::log( $title . ': ' . ( $there ? 'replaced' : 'added' ) . '.' );
}
WP_CLI::log( 'Footer: ' . ( $links ? count( $links ) . ' link(s), as given.' : 'no links were given, so it has no line of them.' ) );

wp_clean_theme_json_cache();
WP_Theme_JSON_Resolver::clean_cached_data();
wp_cache_flush();

WP_CLI::success( 'The example is applied.  The pages\' words, the logo and the settings are as they were.' );
