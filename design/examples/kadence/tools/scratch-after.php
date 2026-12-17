<?php
// Scratch only: Zoe's "after" for the Kadence example.  Run after load.php (and the people and papers loaders).
// Kadence is classic-hybrid: header, footer, type and color are Customizer settings (theme mods, plus the
// kadence_global_palette option), the foot's columns are its footer widget areas, and Home's own layout is
// Kadence's per-page settings (post meta).  Blocks are WordPress's own.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();

// 1. The drift style, as the host would lay it: a must-use plugin.
@mkdir( WP_CONTENT_DIR . '/mu-plugins' );
file_put_contents( WP_CONTENT_DIR . '/mu-plugins/drift.php', "<?php\nadd_action( 'init', function () {\n\tregister_block_style( 'core/cover', array( 'name' => 'drift', 'label' => 'Slow drift', 'inline_style' => file_get_contents( WP_CONTENT_DIR . '/ex-data/drift.css' ) ) );\n} );\n" );

// 2. Pictures.
$pic = function ( $file, $alt ) {
	$found = get_posts( array( 'post_type' => 'attachment', 'name' => sanitize_title( pathinfo( $file, PATHINFO_FILENAME ) ), 'posts_per_page' => 1 ) );
	if ( $found ) { return $found[0]->ID; }
	$tmp = wp_tempnam( $file ); copy( WP_CONTENT_DIR . '/ex-build/pictures/' . $file, $tmp );
	$id = media_handle_sideload( array( 'name' => $file, 'tmp_name' => $tmp ), 0 );
	update_post_meta( $id, '_wp_attachment_image_alt', $alt );
	return $id;
};
$p = array(
	'field' => $pic( 'field.webp', 'A survey frame laid over tide pools on a rocky shore at low tide' ),
	'bench' => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'scope' => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. The palette: Kadence's own nine slots.  Palette 1 is the school's color (a gentle blue by default).
$palette = json_decode( \Kadence\kadence()->get_default_palette(), true );
$mine = array(
	'palette1' => '#2F5D8A', // Accent: the school's color
	'palette2' => '#234869', // Accent, alternate: hover
	'palette3' => '#14202E', // Strongest text, and the foot
	'palette4' => '#243244', // Strong text: the body, and the News band
	'palette5' => '#3E4C5E', // Medium text
	'palette6' => '#56657A', // Subtle text
	'palette7' => '#E4ECF4', // Subtle background: title band, cards band
	'palette8' => '#F3F6FA', // Lighter background: behind the page's white card
	'palette9' => '#FFFFFF',
);
foreach ( array( 'palette', 'second-palette', 'third-palette' ) as $set ) {
	foreach ( $palette[ $set ] as &$c ) { if ( isset( $mine[ $c['slug'] ] ) ) { $c['color'] = $mine[ $c['slug'] ]; } }
	unset( $c );
}
$palette['active'] = 'palette';
update_option( 'kadence_global_palette', wp_json_encode( $palette ) );

// 4. Theme mods.  Each is merged over Kadence's own default, since Kadence reads a whole array or none.
$mods = array(
	// Type: Kadence's own "Playfair Display & Raleway" pairing for the titles; the body set in Source Sans Pro,
	// from its "Montserrat & Source Sans Pro" pairing, at 18px and 400.  Fonts are served from the site itself.
	'load_fonts_local' => true,
	'base_font' => array( 'size' => array( 'desktop' => 19, 'tablet' => 18, 'mobile' => 18 ), 'lineHeight' => array( 'desktop' => 1.65 ), 'family' => 'Source Sans Pro', 'google' => true, 'weight' => '400', 'variant' => 'regular', 'color' => 'palette4' ),
	'load_base_italic' => true,
	'heading_font' => array( 'family' => 'Playfair Display', 'google' => true, 'variant' => array( 'regular', '500', '600', '700' ) ),
	'h1_font' => array( 'size' => array( 'desktop' => 52, 'mobile' => 38 ), 'lineHeight' => array( 'desktop' => 1.12 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'h2_font' => array( 'size' => array( 'desktop' => 36, 'mobile' => 30 ), 'lineHeight' => array( 'desktop' => 1.2 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'h3_font' => array( 'size' => array( 'desktop' => 26, 'mobile' => 23 ), 'lineHeight' => array( 'desktop' => 1.3 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'h4_font' => array( 'size' => array( 'desktop' => 21 ), 'lineHeight' => array( 'desktop' => 1.4 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'brand_typography' => array( 'size' => array( 'desktop' => 25, 'mobile' => 22 ), 'lineHeight' => array( 'desktop' => 1.2 ), 'family' => 'Playfair Display', 'google' => true, 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'primary_navigation_typography' => array( 'size' => array( 'desktop' => 17 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600' ),
	'primary_navigation_color' => array( 'color' => 'palette4', 'hover' => 'palette1', 'active' => 'palette3' ),
	// The menu underlines when pointed at: Kadence's own "underline" navigation style.
	'primary_navigation_style' => 'underline',
	'buttons_typography' => array( 'size' => array( 'desktop' => 17 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600' ),
	'buttons_border_radius' => array( 'size' => array( 'desktop' => 2 ), 'unit' => array( 'desktop' => 'px' ) ),
	// Width: lines no longer run the screen.  Pages are Kadence's "narrow" layout, in its white card.
	'content_narrow_width' => array( 'size' => 860, 'unit' => 'px' ),
	'page_layout' => 'narrow',
	// The title band: left, taller, on the subtle tint, in the title face.
	'page_title_align' => array( 'desktop' => 'left' ),
	'page_title_height' => array( 'size' => array( 'desktop' => 220, 'mobile' => 180 ) ),
	'page_title_background' => array( 'desktop' => array( 'color' => 'palette7' ) ),
	'page_title_font' => array( 'size' => array( 'desktop' => 56, 'mobile' => 38 ), 'lineHeight' => array( 'desktop' => 1.1 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600', 'color' => 'palette3' ),
	'post_archive_title_background' => array( 'desktop' => array( 'color' => 'palette7' ) ),
	'post_archive_title_align' => array( 'desktop' => 'left' ),
	'post_archive_title_height' => array( 'size' => array( 'desktop' => 220, 'mobile' => 180 ) ),
	// The News list: Kadence's own post cards, without "Uncategorized" on each, and shorter excerpts.
	'post_archive_element_categories' => array( 'enabled' => false ),
	'post_archive_element_excerpt' => array( 'words' => 30 ),
	'post_archive_item_title_font' => array( 'size' => array( 'desktop' => 26, 'mobile' => 24 ), 'lineHeight' => array( 'desktop' => 1.25 ) ),
	'post_title_element_categories' => array( 'enabled' => false ),
	// Header builder: name left, the five-item menu right; over Home's hero it is Kadence's transparent header.
	'header_main_height' => array( 'size' => array( 'desktop' => 88, 'mobile' => 72 ) ),
	'transparent_header_enable' => true,
	'transparent_header_archive' => true, // "Disable on search and archives"
	'transparent_header_page' => true, // "Disable on pages": Home turns it back on in its own settings
	'transparent_header_post' => true, // "Disable on posts"
	'transparent_header_site_title_color' => array( 'color' => 'palette9' ),
	'transparent_header_navigation_color' => array( 'color' => 'palette9', 'hover' => 'palette9', 'active' => 'palette9' ),
	'header_popup_background' => array( 'desktop' => array( 'color' => 'palette3' ) ),
	// The phone drawer: white words; the page you're on sits on the school's color (the theme's blue on dark failed contrast).
	'mobile_navigation_color' => array( 'color' => 'palette9', 'hover' => 'palette9', 'active' => 'palette9' ),
	'mobile_navigation_background' => array( 'color' => '', 'hover' => '', 'active' => 'palette1' ),
	'mobile_navigation_typography' => array( 'size' => array( 'desktop' => 19 ), 'family' => 'inherit', 'weight' => '600', 'variant' => '600' ),
	// Footer builder: the middle row, three of its widget areas, dark; the bottom row, the host's line, on the same dark.
	'footer_items' => array(
		'top' => array( 'top_1' => array(), 'top_2' => array(), 'top_3' => array(), 'top_4' => array(), 'top_5' => array() ),
		'middle' => array( 'middle_1' => array( 'footer-widget1' ), 'middle_2' => array( 'footer-widget2' ), 'middle_3' => array( 'footer-widget3' ), 'middle_4' => array(), 'middle_5' => array() ),
		'bottom' => array( 'bottom_1' => array( 'footer-html' ), 'bottom_2' => array(), 'bottom_3' => array(), 'bottom_4' => array(), 'bottom_5' => array() ),
	),
	'footer_wrap_background' => array( 'desktop' => array( 'color' => 'palette3' ) ),
	'footer_middle_columns' => '3',
	'footer_middle_layout' => array( 'mobile' => 'row', 'tablet' => '', 'desktop' => 'left-half' ),
	'footer_middle_top_spacing' => array( 'size' => array( 'desktop' => '72', 'mobile' => '48' ) ),
	'footer_middle_bottom_spacing' => array( 'size' => array( 'desktop' => '40', 'mobile' => '24' ) ),
	'footer_middle_widget_content' => array( 'size' => array( 'desktop' => 17 ), 'lineHeight' => array( 'desktop' => 1.6 ), 'family' => 'inherit', 'color' => '#D5DEE8' ),
	'footer_middle_widget_content_color' => array( 'color' => '#FFFFFF', 'hover' => '#FFFFFF' ),
	'footer_middle_widget_title' => array( 'color' => '#FFFFFF' ),
	'footer_middle_link_style' => 'plain',
	'footer_bottom_top_border' => array( 'desktop' => array( 'width' => 1, 'unit' => 'px', 'style' => 'solid', 'color' => 'rgba(255,255,255,0.18)' ) ),
	'footer_html_typography' => array( 'size' => array( 'desktop' => 16 ), 'family' => 'inherit', 'color' => '#D5DEE8' ),
	'footer_html_link_color' => array( 'color' => '#FFFFFF', 'hover' => '#FFFFFF' ),
);
foreach ( $mods as $key => $value ) {
	$default = \Kadence\kadence()->default( $key );
	if ( is_array( $value ) && is_array( $default ) && 'footer_items' !== $key ) { $value = array_replace_recursive( $default, $value ); }
	set_theme_mod( $key, $value );
}
// The host's setting, kept: the footer line names the group and drops "WordPress Theme by Kadence WP".
set_theme_mod( 'footer_html_content', '{copyright} {year} {site-title}' );

// 4b. The posts' stand-in writer, as examples/wordpress/build makes it, so the theme has a name to print.
$writer = get_user_by( 'login', 'example-writer' );
$writer = $writer ? $writer->ID : wp_insert_user( array( 'user_login' => 'example-writer', 'user_pass' => wp_generate_password( 32 ), 'user_email' => 'example-writer@example.invalid', 'display_name' => 'Whoever wrote it', 'role' => 'subscriber' ) );
foreach ( get_posts( array( 'post_type' => 'post', 'posts_per_page' => -1 ) ) as $post ) { wp_update_post( array( 'ID' => $post->ID, 'post_author' => $writer ) ); }

// 5. A short menu, in the header and the phone drawer: the rest is in the foot.
foreach ( wp_get_nav_menus() as $old ) { wp_delete_nav_menu( $old->term_id ); }
$menu = wp_create_nav_menu( 'Main' );
foreach ( array( 'Research' => 'research', 'People' => 'people', 'Publications' => 'publications', 'Join us' => 'join-us', 'Contact' => 'contact' ) as $label => $slug ) {
	$page = get_page_by_path( $slug );
	wp_update_nav_menu_item( $menu, 0, array( 'menu-item-title' => $label, 'menu-item-object' => 'page', 'menu-item-object-id' => $page->ID, 'menu-item-type' => 'post_type', 'menu-item-status' => 'publish' ) );
}
set_theme_mod( 'nav_menu_locations', array( 'primary' => $menu, 'mobile' => $menu ) );

// 6. The foot, as a map of the site: three of Kadence's footer widget areas, each one block.
$foot_link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$foot_nav  = fn( $label, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $label . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"0.5rem"}}} -->' . $links . '<!-- /wp:navigation -->';
$foot_head = fn( $words ) => '<!-- wp:heading {"level":2,"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"700","fontSize":"0.875rem","lineHeight":"1.4"},"elements":{"link":{"color":{"text":"#FFFFFF"}}},"color":{"text":"#FFFFFF"},"spacing":{"margin":{"bottom":"1rem"}}}} --><h2 class="wp-block-heading has-text-color has-link-color" style="color:#FFFFFF;margin-bottom:1rem;font-size:0.875rem;font-weight:700;letter-spacing:0.1em;line-height:1.4;text-transform:uppercase">' . $words . '</h2><!-- /wp:heading -->';
$widgets = array(
	'footer1' => '<!-- wp:group {"layout":{"type":"default"}} --><div class="wp-block-group">
<!-- wp:heading {"level":2,"style":{"typography":{"fontSize":"1.75rem","lineHeight":"1.2"},"color":{"text":"#FFFFFF"}}} --><h2 class="wp-block-heading has-text-color" style="color:#FFFFFF;font-size:1.75rem;line-height:1.2">Example Group</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p>Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->',
	'footer2' => '<!-- wp:group {"layout":{"type":"default"}} --><div class="wp-block-group">' . $foot_head( 'The group' ) . $foot_nav( 'The group', $foot_link( 'Research', 'research' ) . $foot_link( 'People', 'people' ) . $foot_link( 'Principal investigator', 'principal-investigator' ) . $foot_link( 'Publications', 'publications' ) ) . '</div><!-- /wp:group -->',
	'footer3' => '<!-- wp:group {"layout":{"type":"default"}} --><div class="wp-block-group">' . $foot_head( 'Visit and join' ) . $foot_nav( 'Visit and join', $foot_link( 'Equipment and facilities', 'equipment' ) . $foot_link( 'News', 'news' ) . $foot_link( 'Join us', 'join-us' ) . $foot_link( 'Contact', 'contact' ) . $foot_link( 'Using Kadence well', 'using-this-theme' ) ) . '</div><!-- /wp:group -->',
);
$block_widgets = array( '_multiwidget' => 1 );
$sidebars = get_option( 'sidebars_widgets', array() );
$n = 2;
foreach ( $widgets as $area => $content ) {
	$block_widgets[ $n ] = array( 'content' => $content );
	$sidebars[ $area ] = array( 'block-' . $n );
	$n++;
}
foreach ( array( 'sidebar-primary', 'sidebar-secondary', 'footer4', 'footer5', 'footer6' ) as $area ) { $sidebars[ $area ] = array(); }
update_option( 'widget_block', $block_widgets );
update_option( 'sidebars_widgets', $sidebars );

// 6b. Global styles, which Kadence prints because it ships a theme.json: linked titles
//     underline only when pointed at or focused.  A link inside running text keeps Kadence's underline.
$quiet = array( 'typography' => array( 'textDecoration' => 'none' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'underline' ) ), ':focus' => array( 'typography' => array( 'textDecoration' => 'underline' ) ) );
$user = array( 'version' => 3, 'isGlobalStylesUserThemeJSON' => true, 'styles' => array( 'blocks' => array(
	'core/heading' => array( 'elements' => array( 'link' => $quiet ) ),
	'core/post-title' => array( 'elements' => array( 'link' => $quiet ) ),
) ) );
$gs = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
wp_update_post( array( 'ID' => $gs, 'post_content' => wp_slash( wp_json_encode( $user ) ) ) );
wp_set_post_terms( $gs, get_stylesheet(), 'wp_theme' ); // wp_update_post drops it, and WordPress then makes a new, empty record.
foreach ( get_posts( array( 'post_type' => 'wp_global_styles', 'post_status' => 'any', 'posts_per_page' => -1, 'exclude' => array( $gs ) ) ) as $stray ) { wp_delete_post( $stray->ID, true ); }

// 6c. The one thing Kadence has no setting for: its menu and its footer's links underline on hover but not on
//     keyboard focus, its site name never underlines, and its focus ring is the browser's thin one, and its form fields have a
//     border too pale to find (1.45:1).  Five rules, in the Customizer's Additional CSS.
wp_update_custom_css_post( "/* Kadence's menu underlines on hover; this gives keyboard focus the same. */\n.header-navigation[class*=header-navigation-style-underline] .header-menu-container>ul>li>a:focus-visible:after{transform:scale(1,1) translate(50%,0)}\n/* The site's name underlines when pointed at or focused, like the menu. */\n.site-branding a.brand:is(:hover,:focus-visible) .site-title{text-decoration:underline;text-underline-offset:0.15em}\n/* A focus ring of 2px in the text's own color, which meets 3:1 wherever the text does. */\n:is(a,button,summary,input,select,textarea):focus-visible{outline:2px solid currentColor;outline-offset:3px}\n/* Form fields: a border you can find (Kadence's gray is 1.45:1 on white; Subtle text is 5.9:1). */\n:is(input:not([type=submit]):not([type=button]):not([type=hidden]),textarea,select){border-color:var(--global-palette6)}\n/* The foot's links: underlined on keyboard focus as on hover. */\n.site-footer .widget-area a:focus-visible{text-decoration:underline}\n" );

// 7. Home.
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="%3$s" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ), esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) ) );
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"1rem","padding":{"top":"0","right":"0","bottom":"1.75rem","left":"0"}},"dimensions":{"minHeight":"100%"},"shadow":"0 18px 32px -18px rgba(20,32,46,0.35)"},"backgroundColor":"theme-palette9","layout":{"type":"default"}} -->
<div class="wp-block-group has-theme-palette-9-background-color has-background" style="min-height:100%;padding-top:0;padding-right:0;padding-bottom:1.75rem;padding-left:0;box-shadow:0 18px 32px -18px rgba(20,32,46,0.35)">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","style":{"spacing":{"margin":{"bottom":"1rem"}}}} --><figure class="wp-block-image size-large" style="margin-bottom:1rem"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"className":"card-title","style":{"spacing":{"padding":{"left":"1.75rem","right":"1.75rem"},"margin":{"top":"0","bottom":"0"}}}} --><h3 class="wp-block-heading card-title" style="margin-top:0;margin-bottom:0;padding-right:1.75rem;padding-left:1.75rem"><a href="' . home_url( "/$slug/" ) . '">' . $title . '</a></h3><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"spacing":{"padding":{"left":"1.75rem","right":"1.75rem"},"margin":{"top":"0"}}}} --><p style="margin-top:0;padding-right:1.75rem;padding-left:1.75rem">' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';

$theme_words = 'Kadence is set from the Customizer, not the editor.  The header and the foot are its header and footer builders; type, color and the width of a line of text are its panels.  This page turns off its title band and white card (in the page\'s own Kadence settings) so the hero can run the full width, under a transparent header.';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'field' ) ) . '","id":' . $p['field'] . ',"dimRatio":100,"customGradient":"linear-gradient(180deg,rgba(10,18,30,0.66) 0%,rgba(10,18,30,0.46) 28%,rgba(10,18,30,0.52) 60%,rgba(10,18,30,0.88) 100%)","minHeight":88,"minHeightUnit":"vh","contentPosition":"bottom left","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"8rem","bottom":"6rem","left":"0","right":"0"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"1290px"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-bottom-left is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:8rem;padding-right:0;padding-bottom:6rem;padding-left:0;min-height:88vh"><img class="wp-block-cover__image-background wp-image-' . $p['field'] . '" alt="" src="' . esc_url( $url( 'field' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:linear-gradient(180deg,rgba(10,18,30,0.66) 0%,rgba(10,18,30,0.46) 28%,rgba(10,18,30,0.52) 60%,rgba(10,18,30,0.88) 100%)"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'field' ) . $frame( 'bench' ) . $frame( 'scope' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"820px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.14em","fontWeight":"600","fontSize":"0.9375rem"},"color":{"text":"#FFFFFF"}}} --><p class="has-text-color" style="color:#FFFFFF;font-size:0.9375rem;font-weight:600;letter-spacing:0.14em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"level":1,"style":{"typography":{"fontSize":"clamp(3rem, 7vw, 5.75rem)","lineHeight":"1.05","fontWeight":"600"},"spacing":{"margin":{"top":"0.25rem","bottom":"0"}},"color":{"text":"#FFFFFF"}}} --><h1 class="wp-block-heading has-text-color" style="color:#FFFFFF;margin-top:0.25rem;margin-bottom:0;font-size:clamp(3rem, 7vw, 5.75rem);font-weight:600;line-height:1.05">Example Group</h1><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.25rem, 2.1vw, 1.5rem)","lineHeight":"1.45"},"color":{"text":"#FFFFFF"},"spacing":{"margin":{"top":"1rem"}}}} --><p class="has-text-color" style="color:#FFFFFF;margin-top:1rem;font-size:clamp(1.25rem, 2.1vw, 1.5rem);line-height:1.45">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
<!-- wp:buttons {"style":{"spacing":{"margin":{"top":"1.75rem"}}}} --><div class="wp-block-buttons" style="margin-top:1.75rem">
<!-- wp:button {"backgroundColor":"theme-palette1","textColor":"theme-palette9"} --><div class="wp-block-button"><a class="wp-block-button__link has-theme-palette-9-color has-theme-palette-1-background-color has-text-color has-background wp-element-button" href="' . home_url( '/research/' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"theme-palette9","className":"is-style-outline"} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-theme-palette-9-color has-text-color wp-element-button" href="' . home_url( '/join-us/' ) . '">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary><span class="drift-say-moving">Pause</span><span class="drift-say-still">Play</span> the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"6rem","bottom":"6rem","left":"1.5rem","right":"1.5rem"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"theme-palette9","layout":{"type":"constrained","contentSize":"780px"}} -->
<div class="wp-block-group alignfull has-theme-palette-9-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:6rem;padding-right:1.5rem;padding-bottom:6rem;padding-left:1.5rem">
<!-- wp:heading {"textAlign":"center"} --><h2 class="wp-block-heading has-text-align-center">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontSize":"1.375rem","lineHeight":"1.6"}}} --><p class="has-text-align-center" style="font-size:1.375rem;line-height:1.6">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"4.5rem","bottom":"4.5rem","left":"1.5rem","right":"1.5rem"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"theme-palette7","layout":{"type":"constrained","contentSize":"1290px"}} -->
<div class="wp-block-group alignfull has-theme-palette-7-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:4.5rem;padding-right:1.5rem;padding-bottom:4.5rem;padding-left:1.5rem">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"2.5rem","top":"2.5rem"}}}} --><div class="wp-block-columns">
<!-- wp:column --><div class="wp-block-column">' . $card( 'field', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'scope', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"style":{"spacing":{"margin":{"top":"4.5rem"},"blockGap":"0.5rem"}},"layout":{"type":"constrained","contentSize":"780px","justifyContent":"left"}} --><div class="wp-block-group" style="margin-top:4.5rem">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"700","fontSize":"0.875rem"}},"textColor":"theme-palette5"} --><p class="has-theme-palette-5-color has-text-color" style="font-size:0.875rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Kadence</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"4.5rem","bottom":"4.5rem","left":"1.5rem","right":"1.5rem"},"margin":{"top":"0","bottom":"0"}},"elements":{"link":{"color":{"text":"var:preset|color|theme-palette9"}},"heading":{"color":{"text":"var:preset|color|theme-palette9"}}}},"backgroundColor":"theme-palette4","textColor":"theme-palette9","layout":{"type":"constrained","contentSize":"1290px"}} -->
<div class="wp-block-group alignfull has-theme-palette-9-color has-theme-palette-4-background-color has-text-color has-background has-link-color" style="margin-top:0;margin-bottom:0;padding-top:4.5rem;padding-right:1.5rem;padding-bottom:4.5rem;padding-left:1.5rem">
<!-- wp:group {"layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group">
<!-- wp:heading --><h2 class="wp-block-heading">News</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p><a href="' . home_url( '/news/' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false}} --><div class="wp-block-query">
<!-- wp:post-template {"layout":{"type":"grid","columnCount":3},"style":{"spacing":{"blockGap":"2.5rem"}}} -->
<!-- wp:group {"style":{"border":{"top":{"color":"rgba(255,255,255,0.35)","width":"1px"}},"spacing":{"padding":{"top":"1rem"},"blockGap":"0.5rem"}},"layout":{"type":"default"}} --><div class="wp-block-group" style="border-top-color:rgba(255,255,255,0.35);border-top-width:1px;padding-top:1rem">
<!-- wp:post-date {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"600","fontSize":"0.875rem"}}} /-->
<!-- wp:post-title {"level":3,"isLink":true,"className":"card-title","style":{"typography":{"lineHeight":"1.3","fontSize":"1.5rem"}}} /-->
<!-- wp:post-excerpt {"excerptLength":24} /-->
</div><!-- /wp:group -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
// Kadence's own per-page settings for Home: no title band, full width, no card, no padding, the transparent header.
update_post_meta( $front, '_kad_post_title', 'hide' );
update_post_meta( $front, '_kad_post_layout', 'fullwidth' );
update_post_meta( $front, '_kad_post_content_style', 'unboxed' );
update_post_meta( $front, '_kad_post_vertical_padding', 'hide' );
update_post_meta( $front, '_kad_post_transparent', 'enable' );
WP_CLI::success( 'after: home ' . $front . ', menu ' . $menu );
