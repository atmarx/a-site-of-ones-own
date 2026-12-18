<?php
/**
 * Lay a theme's drawn design on the example site.
 *
 *     wp eval-file lay-design.php FOLDER
 *
 * Run as the example site's own account, by examples/wordpress/build, after the
 * site is on the theme and its pages are loaded.  FOLDER is what design.py wrote:
 * design.json, saying what each file beside it is, and the files, with every
 * address and every picture's number already the site's own.
 *
 * It does what a person would do in the editor, and nothing a person could not:
 *
 *   - the site's styles, saved as the theme's own "user" styles;
 *   - each template and template part the drawing changed, saved for this theme;
 *   - the header's menu, five pages, as the one Navigation the site holds;
 *   - Home, and any other page the drawing redrew, as that page's content;
 *   - for a theme that keeps its settings in the Customizer, those settings.
 *
 * It is laid again from nothing each time: what an earlier run saved for this
 * theme is replaced, and what another theme was given is left alone.
 *
 * License: GPL-2.0-or-later.
 *
 * @package research-web-hosting-examples
 */

if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {
	exit;
}

$folder = isset( $args[0] ) ? rtrim( (string) $args[0], '/' ) : '';
$read   = static function ( $name ) use ( $folder ) {
	$path = $folder . '/' . basename( (string) $name );
	if ( '' === $folder || ! is_file( $path ) || is_link( $path ) ) {
		WP_CLI::error( 'The design has no ' . basename( (string) $name ) . '.  Nothing more was laid.' );
	}
	return (string) file_get_contents( $path );
};
$plan   = json_decode( $read( 'design.json' ), true );
if ( ! is_array( $plan ) || empty( $plan['theme'] ) ) {
	WP_CLI::error( 'design.json does not say which theme it is for.  Nothing was laid.' );
}
$theme = get_stylesheet();
if ( $plan['theme'] !== $theme ) {
	WP_CLI::error( 'The design is for ' . $plan['theme'] . ' and the site is on ' . $theme . '.  Nothing was laid.' );
}

// What is saved here is the drawing as the editor wrote it: a Details block, a style on an element.
// The filter that tidies what a stranger types would take parts of it out.
kses_remove_filters();

$of_this_theme = array(
	array(
		'taxonomy' => 'wp_theme',
		'field'    => 'name',
		'terms'    => $theme,
	),
);
$save          = static function ( $type, $slug, $title, $content, $area = '' ) use ( $theme, $of_this_theme ) {
	$earlier = get_posts(
		array(
			'post_type'      => $type,
			'name'           => $slug,
			'post_status'    => 'any',
			'posts_per_page' => -1,
			'tax_query'      => $of_this_theme, // phpcs:ignore WordPress.DB.SlowDBQuery
		)
	);
	foreach ( $earlier as $old ) {
		wp_delete_post( $old->ID, true );
	}
	$id = wp_insert_post(
		array(
			'post_type'    => $type,
			'post_status'  => 'publish',
			'post_name'    => $slug,
			'post_title'   => $title,
			'post_content' => wp_slash( $content ),
		),
		true
	);
	if ( is_wp_error( $id ) ) {
		WP_CLI::error( 'Saving ' . $slug . ': ' . $id->get_error_message() );
	}
	wp_set_post_terms( $id, $theme, 'wp_theme' );
	if ( '' !== $area ) {
		wp_set_post_terms( $id, $area, 'wp_template_part_area' );
	}
	return $id;
};

// 1. The site's styles.
if ( ! empty( $plan['styles'] ) ) {
	$styles = $read( $plan['styles'] );
	if ( null === json_decode( $styles, true ) ) {
		WP_CLI::error( 'The styles are not JSON.  Nothing was laid.' );
	}
	$held = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
	wp_update_post(
		array(
			'ID'           => $held,
			'post_content' => wp_slash( $styles ),
		)
	);
	// wp_update_post drops the theme's name from the record, and WordPress then starts a new, empty one.
	wp_set_post_terms( $held, $theme, 'wp_theme' );
	$strays = get_posts(
		array(
			'post_type'      => 'wp_global_styles',
			'post_status'    => 'any',
			'posts_per_page' => -1,
			'exclude'        => array( $held ),
			'tax_query'      => $of_this_theme, // phpcs:ignore WordPress.DB.SlowDBQuery
		)
	);
	foreach ( $strays as $stray ) {
		wp_delete_post( $stray->ID, true );
	}
	WP_CLI::log( 'styles: the site\'s own, for ' . $theme );
}

// 2. Templates and parts.
foreach ( (array) ( $plan['parts'] ?? array() ) as $part ) {
	$save( 'wp_template_part', $part['slug'], $part['title'], $read( $part['file'] ), $part['area'] );
	WP_CLI::log( 'part: ' . $part['slug'] );
}
$has_front = false;
foreach ( (array) ( $plan['templates'] ?? array() ) as $template ) {
	$save( 'wp_template', $template['slug'], $template['title'], $read( $template['file'] ) );
	$has_front = $has_front || 'front-page' === $template['slug'];
	WP_CLI::log( 'template: ' . $template['slug'] );
}

// 3. The header's menu.  A block theme draws the one Navigation the site holds; a theme with named
//    places for a menu is given a menu in the places its settings name.
$menu = array();
foreach ( (array) ( $plan['menu'] ?? array() ) as $item ) {
	$page = get_page_by_path( (string) $item[1] );
	if ( $page ) {
		$menu[] = array( (string) $item[0], $page );
	}
}
foreach ( get_posts(
	array(
		'post_type'      => 'wp_navigation',
		'post_status'    => 'any',
		'posts_per_page' => -1,
	)
) as $old ) {
	wp_delete_post( $old->ID, true );
}
if ( wp_is_block_theme() ) {
	$links = '';
	foreach ( $menu as $one ) {
		$links .= '<!-- wp:navigation-link ' . wp_json_encode(
			array(
				'label' => $one[0],
				'type'  => 'page',
				'id'    => $one[1]->ID,
				'url'   => get_permalink( $one[1] ),
				'kind'  => 'post-type',
			)
		) . " /-->\n";
	}
	wp_insert_post(
		array(
			'post_type'    => 'wp_navigation',
			'post_status'  => 'publish',
			'post_title'   => 'Main',
			'post_content' => wp_slash( $links ),
		)
	);
	WP_CLI::log( 'menu: Main, ' . count( $menu ) . ' page(s)' );
}

// 4. The pages the drawing redrew.
$home_id = 0;
foreach ( (array) ( $plan['pages'] ?? array() ) as $drawn ) {
	$found = get_posts(
		array(
			'post_type'      => 'page',
			'post_status'    => 'publish',
			'posts_per_page' => 2,
			'meta_key'       => '_research_web_hosting_path', // phpcs:ignore WordPress.DB.SlowDBQuery
			'meta_value'     => $drawn['path'], // phpcs:ignore WordPress.DB.SlowDBQuery
		)
	);
	if ( 1 !== count( $found ) ) {
		WP_CLI::error( 'The example has no one page at "' . $drawn['path'] . '" to lay ' . $drawn['file'] . ' on.' );
	}
	wp_update_post(
		array(
			'ID'           => $found[0]->ID,
			'post_content' => wp_slash( $read( $drawn['file'] ) ),
		)
	);
	if ( '/' === $drawn['path'] ) {
		$home_id = $found[0]->ID;
	}
	WP_CLI::log( 'page: ' . $drawn['file'] );
}

// 5. Home has no title above its hero.  A theme with a front-page template of the drawing's has that
//    already; otherwise it is the theme's own title-less page template, where it has one.  What an
//    earlier theme left on the page is taken off first: this one site wears every theme in turn.
if ( $home_id ) {
	delete_post_meta( $home_id, '_wp_page_template' );
	foreach ( array_keys( (array) get_post_meta( $home_id ) ) as $key ) {
		if ( 0 === strpos( $key, '_kad_post_' ) ) {
			delete_post_meta( $home_id, $key );
		}
	}
	if ( ! $has_front ) {
		foreach ( array( 'page-no-title', 'no-title' ) as $slug ) {
			if ( get_block_template( $theme . '//' . $slug, 'wp_template' ) ) {
				update_post_meta( $home_id, '_wp_page_template', $slug );
				WP_CLI::log( 'home: the theme\'s "' . $slug . '" template' );
				break;
			}
		}
	}
}

// 6. A theme that keeps its settings in the Customizer.
if ( ! empty( $plan['settings'] ) ) {
	$settings = json_decode( $read( $plan['settings'] ), true );
	if ( ! is_array( $settings ) ) {
		WP_CLI::error( 'The theme\'s settings are not JSON.' );
	}
	foreach ( (array) ( $settings['options'] ?? array() ) as $name => $value ) {
		// Only the theme's own options, by their prefix: a settings file is not a way to set anything else.
		if ( 0 === strpos( (string) $name, $theme . '_' ) ) {
			update_option( $name, is_array( $value ) ? wp_json_encode( $value ) : $value );
		}
	}
	foreach ( (array) ( $settings['theme_mods'] ?? array() ) as $key => $value ) {
		// Kadence reads a whole setting or none of it, so a part is laid over the theme's own default.
		if ( is_array( $value ) && 'footer_items' !== $key && function_exists( '\Kadence\kadence' ) ) {
			$default = \Kadence\kadence()->default( $key );
			if ( is_array( $default ) ) {
				$value = array_replace_recursive( $default, $value );
			}
		}
		set_theme_mod( $key, $value );
	}
	if ( ! empty( $settings['nav_menu']['name'] ) ) {
		foreach ( wp_get_nav_menus() as $old ) {
			wp_delete_nav_menu( $old->term_id );
		}
		$classic = wp_create_nav_menu( (string) $settings['nav_menu']['name'] );
		if ( is_wp_error( $classic ) ) {
			WP_CLI::error( 'Making the menu: ' . $classic->get_error_message() );
		}
		foreach ( (array) ( $settings['nav_menu']['items'] ?? array() ) as $item ) {
			$page = get_page_by_path( (string) ( $item['page'] ?? '' ) );
			if ( $page ) {
				wp_update_nav_menu_item(
					$classic,
					0,
					array(
						'menu-item-title'     => (string) $item['label'],
						'menu-item-object'    => 'page',
						'menu-item-object-id' => $page->ID,
						'menu-item-type'      => 'post_type',
						'menu-item-status'    => 'publish',
					)
				);
			}
		}
		$places = array();
		foreach ( (array) ( $settings['nav_menu']['locations'] ?? array() ) as $place ) {
			$places[ (string) $place ] = $classic;
		}
		set_theme_mod( 'nav_menu_locations', $places );
		WP_CLI::log( 'menu: ' . $settings['nav_menu']['name'] . ', in ' . count( $places ) . ' place(s)' );
	}
	if ( ! empty( $settings['footer_widgets'] ) && is_array( $settings['footer_widgets'] ) ) {
		$blocks   = array( '_multiwidget' => 1 );
		$sidebars = (array) get_option( 'sidebars_widgets', array() );
		foreach ( $sidebars as $area => $held ) {
			if ( is_array( $held ) && 'wp_inactive_widgets' !== $area ) {
				$sidebars[ $area ] = array();
			}
		}
		$n = 2;
		foreach ( $settings['footer_widgets'] as $area => $contents ) {
			$sidebars[ $area ] = array();
			foreach ( (array) $contents as $content ) {
				$blocks[ $n ]        = array( 'content' => (string) $content );
				$sidebars[ $area ][] = 'block-' . $n;
				++$n;
			}
		}
		update_option( 'widget_block', $blocks );
		update_option( 'sidebars_widgets', $sidebars );
		WP_CLI::log( 'foot: ' . count( $settings['footer_widgets'] ) . ' area(s)' );
	}
	if ( isset( $settings['additional_css'] ) && is_string( $settings['additional_css'] ) ) {
		wp_update_custom_css_post( $settings['additional_css'] );
	}
	if ( $home_id ) {
		foreach ( (array) ( $settings['home_page_meta'] ?? array() ) as $key => $value ) {
			if ( 0 === strpos( (string) $key, '_kad_post_' ) ) {
				update_post_meta( $home_id, $key, $value );
			}
		}
	}
	WP_CLI::log( 'settings: the theme\'s own, ' . count( (array) ( $settings['theme_mods'] ?? array() ) ) . ' of them' );
}

WP_CLI::success( 'The design for ' . $theme . ' is laid.' );
