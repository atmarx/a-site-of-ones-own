<?php
/*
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

$contents = array();
foreach ( $files as $one ) {
	$contents[ $one[3] ] = $read( $folder . '/' . $one[3] );
}

/*
 * The footer's links.  Each is the words a reader sees and an https address,
 * and both are the site's own: nothing here supplies one.
 */
$links = array();
foreach ( array_slice( $args, 1 ) as $given ) {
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
 * default, so there is nothing to lay down for it.
 */
$part = function ( $made, $key ) {
	return isset( $made[ $key ] ) && is_array( $made[ $key ] ) ? $made[ $key ] : array();
};
$settings = $part( $pairing, 'settings' );
$styles   = $part( $pairing, 'styles' );

$styles['typography'] = array_merge(
	$part( $styles, 'typography' ),
	array(
		'fontSize'   => '1.125rem',
		'fontWeight' => '400',
		'lineHeight' => '1.6',
	)
);
$styles['elements']['link']['color']['text']        = 'var:preset|color|accent-3';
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
