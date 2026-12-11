<?php
/*
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 * Applies this example to the site it is run on: the styles, the settings and
 * the five templates the README lists.  Run as the site's own account:
 *
 *     wp eval-file apply.php /path/to/this/folder
 *
 * The footer can end in a line of links, and they are the site's own to give:
 * each further argument is one, written "Words=https://address".
 *
 *     wp eval-file apply.php /path/to/this/folder "Our source=https://git.example.edu/us" "Who we are=https://example.edu/us"
 *
 * The folder holds no address of anyone's.  With none given the footer has
 * no such line, and a run without them takes away the line an earlier run
 * wrote.
 *
 * Everything it writes is what the Site Editor and Settings would have saved,
 * in the places they save it.  It adds no code to the site, and a person can
 * change or undo any of it in the editor afterwards.  Running it again puts
 * the design back as it is here.
 *
 * It does not file entries under topics, set a logo, or touch the menu.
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
	array( 'wp_template', 'home', 'Blog Home', 'home.html', '' ),
	array( 'wp_template', 'single', 'Single Posts', 'single.html', '' ),
	array( 'wp_template', 'archive', 'All Archives', 'archive.html', '' ),
	array( 'wp_template', 'author', 'Author Archives', 'author.html', '' ),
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

$styles_at = $theme->get_stylesheet_directory() . '/styles';
$pairing   = $choice( $styles_at . '/typography/typography-preset-3.json', 'Platypi & Ysabeau Office' );
$palette   = $choice( $styles_at . '/colors/02-noon.json', 'Noon' );

$contents = array();
foreach ( $files as $one ) {
	$contents[ $one[3] ] = $read( $folder . '/' . $one[3] );
}

/*
 * The front page has one block for each category that has entries, in the
 * order the site's menu lists them.  A template names a category by its
 * number, as the editor does when a person picks one, so the numbers are
 * looked up here.
 */
$one      = $read( $folder . '/' . 'home-category.html' );
$ordered  = array();
$menus    = get_posts( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'posts_per_page' => 1, 'orderby' => 'date', 'order' => 'DESC' ) );
if ( $menus && preg_match_all( '/"type":"category","id":(\d+)/', $menus[0]->post_content, $found ) ) {
	$ordered = array_map( 'intval', $found[1] );
}
foreach ( get_terms( array( 'taxonomy' => 'category', 'hide_empty' => true, 'fields' => 'ids', 'orderby' => 'name' ) ) as $id ) {
	if ( ! in_array( (int) $id, $ordered, true ) ) {
		$ordered[] = (int) $id;
	}
}
$blocks = '';
foreach ( $ordered as $n => $id ) {
	$term = get_term( $id, 'category' );
	if ( $term instanceof WP_Term && $term->count > 0 ) {
		$blocks .= str_replace( array( '{{id}}', '{{query}}' ), array( (string) $id, (string) ( 20 + $n ) ), $one );
	}
}
$contents['home.html'] = str_replace( '{{categories}}', $blocks, $contents['home.html'] );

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
	$line = '<!-- wp:paragraph {"align":"center","fontSize":"small"} -->' . "\n"
		. '<p class="has-text-align-center has-small-font-size">' . implode( ' · ', $links ) . '</p>' . "\n"
		. '<!-- /wp:paragraph -->';
}
$contents['footer.html'] = str_replace( "{{links}}\n", '' === $line ? '' : $line . "\n", $contents['footer.html'] );

// The site's account is nobody signed in, and what the editor saves would be cut down.
kses_remove_filters();

/*
 * Styles.  Steps 1 and 2 of the README are the theme's own two choices, laid
 * one over the other as the editor does; steps 3 to 5 are set on top.
 */
$part = function ( $made, $key ) {
	return isset( $made[ $key ] ) && is_array( $made[ $key ] ) ? $made[ $key ] : array();
};
$settings = array_replace_recursive( $part( $pairing, 'settings' ), $part( $palette, 'settings' ) );
$styles   = array_replace_recursive( $part( $pairing, 'styles' ), $part( $palette, 'styles' ) );

$styles['color']['text'] = 'var:preset|color|contrast';
$styles['typography']    = array_merge(
	$part( $styles, 'typography' ),
	array(
		'fontSize'      => 'var:preset|font-size|large',
		'fontStyle'     => 'normal',
		'fontWeight'    => '400',
		'lineHeight'    => '1.65',
		'letterSpacing' => '0px',
	)
);
$title_now                                         = isset( $styles['blocks']['core/site-title']['typography'] ) ? $styles['blocks']['core/site-title']['typography'] : array();
$styles['blocks']['core/site-title']['typography'] = array_merge(
	$title_now,
	array(
		'fontFamily'    => 'var:preset|font-family|platypi',
		'fontStyle'     => 'normal',
		'fontWeight'    => '800',
		'textTransform' => 'none',
		'fontSize'      => '30px',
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
WP_CLI::log( 'Styles: Platypi & Ysabeau Office, Noon, and the three settings on top.' );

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

/*
 * Settings: the short date, no comments, and the latest entries at the front.
 */
update_option( 'date_format', 'j M Y' );
update_option( 'default_comment_status', 'closed' );
update_option( 'default_ping_status', 'closed' );
update_option( 'show_on_front', 'posts' );
// A category or a writer's page lists everything filed there, not the first ten.
update_option( 'posts_per_page', 100 );
$closed = 0;
foreach ( get_posts( array( 'post_type' => 'post', 'post_status' => 'any', 'posts_per_page' => -1, 'fields' => 'ids', 'no_found_rows' => true ) ) as $entry ) {
	$now = get_post( $entry );
	if ( 'closed' !== $now->comment_status || 'closed' !== $now->ping_status ) {
		// Not wp_update_post: that would count as an edit made on the site.
		$GLOBALS['wpdb']->update( $GLOBALS['wpdb']->posts, array( 'comment_status' => 'closed', 'ping_status' => 'closed' ), array( 'ID' => $entry ) );
		clean_post_cache( $entry );
		++$closed;
	}
}
WP_CLI::log( 'Settings: date as "6 Dec 2026", comments off' . ( $closed ? ' and closed on ' . $closed . ' entries' : '' ) . ', latest entries at the front, a hundred to a page.' );

wp_clean_theme_json_cache();
WP_Theme_JSON_Resolver::clean_cached_data();
wp_cache_flush();

WP_CLI::success( 'The example is applied.  Topics, the logo and the menu are as they were.' );
