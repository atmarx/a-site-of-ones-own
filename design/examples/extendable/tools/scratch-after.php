<?php
// Scratch only: the "after" for the Extendable example.  Run after load.php and before.php.
// Modeled on design/examples/twentytwentyfive/tools/scratch-after.php.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$theme_dir = get_theme_root() . '/extendable';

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
	'scope' => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'bench' => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'field' => $pic( 'field.webp', 'A survey frame laid over tide pools on a rocky shore at low tide' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. Global styles.
//    Type: the theme's own "Source Serif Pro & Inter" pairing (Odesa's and Merlot's), titles kept heavy
//    because heavy titles are what Extendable is for, body Inter 400 at 18px.
//    Color: the theme's own "Cobalt" set, its electric blue swapped for the gentle blue (the school's
//    color goes in Primary), Background Alt deepened enough to read as a band, and the violet the theme
//    keeps for dark sections ("inverse") swapped for navy.
$typo   = json_decode( file_get_contents( $theme_dir . '/styles/typography/source-serif-pro-inter.json' ), true );
$cobalt = json_decode( file_get_contents( $theme_dir . '/styles/colors/cobalt.json' ), true );
$palette = $cobalt['settings']['color']['palette'];
foreach ( $palette as &$c ) {
	if ( 'primary' === $c['slug'] ) { $c['color'] = '#2F5D8A'; $c['name'] = 'Primary (the school color)'; }
	if ( 'tertiary' === $c['slug'] ) { $c['color'] = '#E8EFF6'; $c['name'] = 'Background Alt'; }
}
unset( $c );
$custom = $cobalt['settings']['custom'];
$custom['color'] = array_merge( $custom['color'], array(
	'background-tint-1' => '#EEF3F9',
	'background-sunken' => '#E8EFF6',
	'icon-surface' => '#EEF3F9',
	'inverse-background-base' => '#13253A',
	'inverse-background-tint-1' => '#1B3049',
	'inverse-background-tint-1-stroke-strong' => '#9DB4CC',
	'inverse-background-tint-1-stroke-weak' => '#3E5875',
	'inverse-background-tint-2' => '#213A57',
	'inverse-background-tint-2-stroke-strong' => '#9DB4CC',
	'inverse-background-tint-2-stroke-weak' => '#3E5875',
	'inverse-background-tint-3' => '#284566',
	'inverse-background-tint-3-stroke-strong' => '#9DB4CC',
	'inverse-background-tint-3-stroke-weak' => '#3E5875',
	'inverse-chip-surface' => '#2F5D8A',
	'inverse-fill-brand-max' => '#DCE7F2',
	'inverse-fill-brand-strong' => '#FFFFFF',
	'inverse-fill-brand-strong-hover' => '#DCE7F2',
	'inverse-fill-brand-strong-active' => '#C5D6E8',
	'inverse-fill-brand-weak' => '#8DB3DA42',
	'inverse-fill-brand-weak-hover' => '#8DB3DA6E',
	'inverse-fill-brand-weak-active' => '#8DB3DA83',
	'inverse-highlight' => '#8DB3DA83',
	'inverse-secondary' => '#3E6A96',
	'inverse-stroke-brand' => '#8DB3DAD7',
	'inverse-stroke-brand-weak' => '#8DB3DA95',
	'inverse-stroke-focus' => '#A9C8E8',
	'inverse-text-brand' => '#A9C8E8',
	'inverse-text-brand-strong' => '#DCE7F2',
	'inverse-text-on-brand' => '#13253A',
	'inverse-text-strong' => '#F2F5F9',
	'inverse-text-weak' => '#C9D4E0',
) );
$styles = $typo['styles'];
$styles['color'] = array( 'text' => 'var(--wp--preset--color--foreground)' ); // Cobalt sets the body in gray; this keeps it dark.
$styles['typography']['fontSize'] = 'clamp(1.125rem, 1.1rem + 0.15vw, 1.1875rem)'; // Written as a clamp so WordPress's fluid type can't shrink it below 18px on a phone (it took 1.125rem down to 14.3px).
$styles['typography']['fontWeight'] = '400';
$styles['typography']['lineHeight'] = '1.6';
foreach ( array( 'h1', 'h2', 'h3' ) as $h ) { $styles['elements'][ $h ]['typography']['fontWeight'] = '700'; $styles['elements'][ $h ]['typography']['letterSpacing'] = '-0.015em'; }
$styles['elements']['h4']['typography']['fontWeight'] = '600';
$styles['blocks']['core/site-title']['typography']['textTransform'] = 'uppercase';
$styles['blocks']['core/site-title']['typography']['letterSpacing'] = '0.02em';
$styles['blocks']['core/site-title']['typography']['fontWeight'] = '700';
$styles['blocks']['core/navigation']['typography'] = array( 'fontSize' => '1rem', 'fontWeight' => '500' );
// Titles, menus and linked headings: no underline until pointed at or focused.  A link in running text keeps its underline.
// Their color follows the text around them (currentColor), so they read light on the theme's dark "inverse" bands:
// as the theme comes, they take a color fixed at the page's root and go dark on dark.
$quiet = array( 'color' => array( 'text' => 'currentColor' ), 'typography' => array( 'textDecoration' => 'none' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'underline' ) ), ':focus' => array( 'typography' => array( 'textDecoration' => 'underline' ) ) );
foreach ( array( 'core/post-title', 'core/navigation', 'core/heading', 'core/site-title' ) as $b ) { $styles['blocks'][ $b ]['elements']['link'] = $quiet; }
// The foot meets the last band with no white seam.
$styles['blocks']['core/template-part']['spacing']['margin'] = array( 'top' => '0' );
$user = array(
	'version' => 3,
	'isGlobalStylesUserThemeJSON' => true,
	'settings' => array( 'color' => array( 'palette' => array( 'theme' => $palette ) ), 'custom' => $custom ),
	'styles' => $styles,
);
$gs = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
wp_update_post( array( 'ID' => $gs, 'post_content' => wp_slash( wp_json_encode( $user ) ) ) );
wp_set_post_terms( $gs, get_stylesheet(), 'wp_theme' ); // wp_update_post drops it, and WordPress then makes a new, empty record.
foreach ( get_posts( array( 'post_type' => 'wp_global_styles', 'post_status' => 'any', 'posts_per_page' => -1, 'exclude' => array( $gs ) ) ) as $stray ) { wp_delete_post( $stray->ID, true ); }

// 4. The header: the theme's own, with the menu cut to five.  The rest go in the foot.
$link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$menu = $link( 'Research', 'research' ) . "\n" . $link( 'People', 'people' ) . "\n" . $link( 'Publications', 'publications' ) . "\n" . $link( 'Join us', 'join-us' ) . "\n" . $link( 'Contact', 'contact' );
$header = file_get_contents( $theme_dir . '/parts/header.html' );
$header = preg_replace( '#<!-- wp:navigation \{"icon":"menu",#', '<!-- wp:navigation {"ariaLabel":"Main","icon":"menu",', $header );
$header = preg_replace( '#<!-- wp:page-list [^>]*/-->#', $menu, $header );
$header = str_replace( '<!-- wp:site-title {"style"', '<!-- wp:site-title {"level":0,"style"', $header ); // The theme prints the name as an h1 on every page; the page's own title is the one h1.
foreach ( get_posts( array( 'post_type' => 'wp_navigation', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$lay_part = function ( $slug, $title, $area, $words ) {
	foreach ( get_posts( array( 'post_type' => 'wp_template_part', 'name' => $slug, 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
	$id = wp_insert_post( array( 'post_type' => 'wp_template_part', 'post_status' => 'publish', 'post_name' => $slug, 'post_title' => $title, 'post_content' => wp_slash( $words ) ) );
	wp_set_post_terms( $id, 'extendable', 'wp_theme' );
	wp_set_post_terms( $id, $area, 'wp_template_part_area' );
	return $id;
};
$lay_part( 'header', 'Header', 'header', $header );

// 5. The foot: the shape of the theme's own "footer with address, dark, three columns", in its inverse colors,
//    as a map of the site.  No social icons, no "Powered by".
$foot_nav = fn( $label, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $label . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"0.75rem"}}} -->' . $links . '<!-- /wp:navigation -->';
$foot_head = fn( $words ) => '<!-- wp:heading {"level":2,"className":"is-style-ext-text-tagline","style":{"typography":{"fontFamily":"var:preset|font-family|inter","fontSize":"0.875rem","fontWeight":"600","letterSpacing":"0.1em","textTransform":"uppercase"}}} --><h2 class="wp-block-heading is-style-ext-text-tagline" style="font-family:var(--wp--preset--font-family--inter);font-size:0.875rem;font-weight:600;letter-spacing:0.1em;text-transform:uppercase">' . $words . '</h2><!-- /wp:heading -->';
$footer = '<!-- wp:group {"align":"full","className":"ext-inverse","style":{"spacing":{"padding":{"top":"var:preset|spacing|64","bottom":"var:preset|spacing|40"},"margin":{"top":"0"}},"color":{"background":"#0D1A29"}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull ext-inverse has-background" style="background-color:#0D1A29;margin-top:0;padding-top:var(--wp--preset--spacing--64);padding-bottom:var(--wp--preset--spacing--40)">
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|40","left":"var:preset|spacing|40"}}}} -->
<div class="wp-block-columns alignwide">
<!-- wp:column {"width":"50%"} --><div class="wp-block-column" style="flex-basis:50%">
<!-- wp:site-title {"level":0,"fontSize":"medium-large"} /-->
<!-- wp:paragraph --><p>Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column {"width":"25%"} --><div class="wp-block-column" style="flex-basis:25%">
' . $foot_head( 'The group' ) . '
' . $foot_nav( 'The group', $link( 'Research', 'research' ) . $link( 'People', 'people' ) . $link( 'Principal investigator', 'principal-investigator' ) . $link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column {"width":"25%"} --><div class="wp-block-column" style="flex-basis:25%">
' . $foot_head( 'Visit and join' ) . '
' . $foot_nav( 'Visit and join', $link( 'Equipment and facilities', 'equipment' ) . $link( 'News', 'news' ) . $link( 'Join us', 'join-us' ) . $link( 'Contact', 'contact' ) . $link( 'Using Extendable well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
$part = $lay_part( 'footer', 'Footer', 'footer', $footer );

// 5b. Every page: the theme's own "Page with title" (the title on Background Alt), taller and with the title
//     set large, and a wider text column below.  This is the template the host already lays for the title fix.
$page_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0px","bottom":"0px"},"blockGap":"0"}},"layout":{"type":"default"}} -->
<main class="wp-block-group" style="margin-top:0px;margin-bottom:0px">
<!-- wp:group {"metadata":{"name":"Page title"},"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|64","right":"var:preset|spacing|30","bottom":"var:preset|spacing|40","left":"var:preset|spacing|30"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"740px"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--64);padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--30)">
<!-- wp:post-title {"level":1,"style":{"typography":{"fontSize":"clamp(2.5rem, 6vw, 4.25rem)","lineHeight":"1.05"}}} /-->
</div>
<!-- /wp:group -->
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|64"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"740px"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--64)">
<!-- wp:post-content {"layout":{"type":"constrained","contentSize":"740px"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer"} /-->';
// Laid under both names: Extendable gives every new page "Page with title" itself (functions.php, on wp_insert_post),
// so that is the template most pages use; "page" is the one the host's title fix lays.
foreach ( array( 'page' => 'Pages', 'page-with-title' => 'Page with title' ) as $slug => $title ) {
	foreach ( get_posts( array( 'post_type' => 'wp_template', 'name' => $slug, 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
	$tid = wp_insert_post( array( 'post_type' => 'wp_template', 'post_status' => 'publish', 'post_name' => $slug, 'post_title' => $title, 'post_content' => wp_slash( $page_tpl ) ) );
	wp_set_post_terms( $tid, 'extendable', 'wp_theme' );
}

// 5c. News, the page of posts: the theme's own template uses its "List of posts, 1 column" pattern and has no h1.
//     The same title band as every other page, then that pattern as it comes, both at the theme's own 42rem column.
$news_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0px","bottom":"0px"},"blockGap":"0"}},"layout":{"type":"default"}} -->
<main class="wp-block-group" style="margin-top:0px;margin-bottom:0px">
<!-- wp:group {"metadata":{"name":"Page title"},"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|64","right":"var:preset|spacing|30","bottom":"var:preset|spacing|40","left":"var:preset|spacing|30"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"42rem"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--64);padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--30)">
<!-- wp:heading {"level":1,"style":{"typography":{"fontSize":"clamp(2.5rem, 6vw, 4.25rem)","lineHeight":"1.05"}}} --><h1 class="wp-block-heading" style="font-size:clamp(2.5rem, 6vw, 4.25rem);line-height:1.05">News</h1><!-- /wp:heading -->
</div>
<!-- /wp:group -->
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|64"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"42rem"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--64)">
<!-- wp:pattern {"slug":"extendable/posts-1-col"} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer"} /-->';
foreach ( get_posts( array( 'post_type' => 'wp_template', 'name' => 'home', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$nid = wp_insert_post( array( 'post_type' => 'wp_template', 'post_status' => 'publish', 'post_name' => 'home', 'post_title' => 'Blog Home', 'post_content' => wp_slash( $news_tpl ) ) );
wp_set_post_terms( $nid, 'extendable', 'wp_theme' );

// 6. Home.
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="%3$s" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ), esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) ) );
// A card: the theme's own item card, square-cornered as the theme draws them, on white.
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"className":"is-style-ext-preset--group--natural-1--item-card-1--align-start","style":{"spacing":{"padding":{"top":"0","right":"0","bottom":"var:preset|spacing|30","left":"0"},"blockGap":"0"},"dimensions":{"minHeight":"100%"}},"backgroundColor":"background","layout":{"type":"default"}} -->
<div class="wp-block-group is-style-ext-preset--group--natural-1--item-card-1--align-start has-background-background-color has-background" style="min-height:100%;padding-top:0;padding-right:0;padding-bottom:var(--wp--preset--spacing--30);padding-left:0">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","className":"ext-card-image","style":{"spacing":{"margin":{"bottom":"0"}}}} --><figure class="wp-block-image size-large ext-card-image" style="margin-bottom:0"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:group {"className":"ext-card-body","style":{"spacing":{"padding":{"top":"var:preset|spacing|25","right":"var:preset|spacing|30","left":"var:preset|spacing|30"},"blockGap":"0.5rem"}},"layout":{"type":"default"}} -->
<div class="wp-block-group ext-card-body" style="padding-top:var(--wp--preset--spacing--25);padding-right:var(--wp--preset--spacing--30);padding-left:var(--wp--preset--spacing--30)">
<!-- wp:heading {"level":3,"style":{"typography":{"fontSize":"1.75rem"}}} --><h3 class="wp-block-heading" style="font-size:1.75rem"><a href="' . home_url( "/$slug/" ) . '">' . $title . ' →</a></h3><!-- /wp:heading -->
<!-- wp:paragraph {"fontSize":"base"} --><p class="has-base-font-size">' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->';

$theme_words = 'Headings are heavy here and break words when the column is narrow: "Publications" in a three-column heading came out as "Publication" and "s".  In columns, use short words, or a smaller heading.';
$gradient = 'linear-gradient(0deg,rgba(9,17,28,0.9) 0%,rgba(9,17,28,0.72) 50%,rgba(9,17,28,0.22) 100%)';
$band = fn( $top, $bottom ) => '"padding":{"top":"var:preset|spacing|' . $top . '","bottom":"var:preset|spacing|' . $bottom . '","left":"var:preset|spacing|30","right":"var:preset|spacing|30"},"margin":{"top":"0"}';
$band_css = fn( $top, $bottom ) => 'margin-top:0;padding-top:var(--wp--preset--spacing--' . $top . ');padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--' . $bottom . ');padding-left:var(--wp--preset--spacing--30)';

$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'scope' ) ) . '","id":' . $p['scope'] . ',"dimRatio":100,"customGradient":"' . $gradient . '","minHeight":86,"minHeightUnit":"vh","contentPosition":"bottom left","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|30","right":"var:preset|spacing|30"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"80rem"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-bottom-left is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--30);min-height:86vh"><img class="wp-block-cover__image-background wp-image-' . $p['scope'] . '" alt="" src="' . esc_url( $url( 'scope' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:' . $gradient . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'scope' ) . $frame( 'bench' ) . $frame( 'field' ) . '</figure><!-- /wp:gallery -->
<!-- wp:paragraph {"className":"is-style-ext-text-tagline","textColor":"background"} --><p class="is-style-ext-text-tagline has-background-color has-text-color">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"level":1,"style":{"typography":{"fontSize":"clamp(3rem, 8.5vw, 7rem)","lineHeight":"0.98","letterSpacing":"-0.025em"},"spacing":{"margin":{"top":"var:preset|spacing|10"}}},"textColor":"background"} --><h1 class="wp-block-heading has-background-color has-text-color" style="margin-top:var(--wp--preset--spacing--10);font-size:clamp(3rem, 8.5vw, 7rem);letter-spacing:-0.025em;line-height:0.98">Example Group</h1><!-- /wp:heading -->
<!-- wp:columns {"verticalAlignment":"bottom","style":{"spacing":{"margin":{"top":"var:preset|spacing|30"},"blockGap":{"top":"var:preset|spacing|25","left":"var:preset|spacing|40"}}}} --><div class="wp-block-columns are-vertically-aligned-bottom" style="margin-top:var(--wp--preset--spacing--30)">
<!-- wp:column {"verticalAlignment":"bottom","width":"58%"} --><div class="wp-block-column is-vertically-aligned-bottom" style="flex-basis:58%">
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.25rem, 2.2vw, 1.625rem)","lineHeight":"1.4"}},"textColor":"background"} --><p class="has-background-color has-text-color" style="font-size:clamp(1.25rem, 2.2vw, 1.625rem);line-height:1.4">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column {"verticalAlignment":"bottom"} --><div class="wp-block-column is-vertically-aligned-bottom">
<!-- wp:buttons --><div class="wp-block-buttons">
<!-- wp:button --><div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="' . home_url( '/research/' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"background","className":"is-style-outline"} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-background-color has-text-color wp-element-button" href="' . home_url( '/join-us/' ) . '">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary>Pause the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{' . $band( '64', '64' ) . '}},"layout":{"type":"constrained","contentSize":"880px"}} -->
<div class="wp-block-group alignfull" style="' . $band_css( '64', '64' ) . '">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(2.25rem, 4.5vw, 3.5rem)","lineHeight":"1.05"}}} --><h2 class="wp-block-heading" style="font-size:clamp(2.25rem, 4.5vw, 3.5rem);line-height:1.05">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"className":"is-style-ext-text-text-large","style":{"typography":{"lineHeight":"1.55"}}} --><p class="is-style-ext-text-text-large" style="line-height:1.55">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{' . $band( '64', '64' ) . '}},"backgroundColor":"tertiary","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="' . $band_css( '64', '64' ) . '">
<!-- wp:heading {"align":"wide","style":{"typography":{"fontSize":"clamp(2rem, 3.6vw, 2.75rem)"}}} --><h2 class="wp-block-heading alignwide" style="font-size:clamp(2rem, 3.6vw, 2.75rem)">Where to go next</h2><!-- /wp:heading -->
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|30","left":"var:preset|spacing|30"},"margin":{"top":"var:preset|spacing|30"}}}} --><div class="wp-block-columns alignwide" style="margin-top:var(--wp--preset--spacing--30)">
<!-- wp:column --><div class="wp-block-column">' . $card( 'field', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'bench', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"align":"wide","style":{"spacing":{"margin":{"top":"var:preset|spacing|40"},"blockGap":"var:preset|spacing|10"}},"layout":{"type":"constrained","contentSize":"740px","justifyContent":"left"}} --><div class="wp-block-group alignwide" style="margin-top:var(--wp--preset--spacing--40)">
<!-- wp:paragraph {"className":"is-style-ext-text-tagline"} --><p class="is-style-ext-text-tagline">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Extendable</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","className":"ext-inverse","style":{"spacing":{' . $band( '64', '64' ) . '}},"layout":{"type":"constrained","contentSize":"1100px"}} -->
<div class="wp-block-group alignfull ext-inverse" style="' . $band_css( '64', '64' ) . '">
<!-- wp:group {"layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(2.25rem, 4.5vw, 3.5rem)"}}} --><h2 class="wp-block-heading" style="font-size:clamp(2.25rem, 4.5vw, 3.5rem)">News</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p><a href="' . home_url( '/news/' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false},"style":{"spacing":{"margin":{"top":"var:preset|spacing|30"}}}} --><div class="wp-block-query" style="margin-top:var(--wp--preset--spacing--30)">
<!-- wp:post-template {"style":{"spacing":{"blockGap":"0"}}} -->
<!-- wp:group {"style":{"border":{"top":{"color":"#ffffff40","width":"1px","style":"solid"}},"spacing":{"padding":{"top":"var:preset|spacing|30","bottom":"var:preset|spacing|30"},"blockGap":{"left":"var:preset|spacing|40","top":"0.5rem"}}},"layout":{"type":"flex","flexWrap":"wrap","verticalAlignment":"top"}} --><div class="wp-block-group" style="border-top-color:#ffffff40;border-top-style:solid;border-top-width:1px;padding-top:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--30)">
<!-- wp:post-date {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"600"},"layout":{"selfStretch":"fixed","flexSize":"12rem"},"spacing":{"margin":{"top":"0.4rem"}}},"fontSize":"small"} /-->
<!-- wp:group {"style":{"layout":{"selfStretch":"fill","flexSize":null},"spacing":{"blockGap":"0.5rem"}},"layout":{"type":"constrained","contentSize":"680px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:post-title {"level":3,"isLink":true,"style":{"typography":{"fontSize":"clamp(1.5rem, 2.4vw, 1.875rem)","lineHeight":"1.2"}}} /-->
<!-- wp:post-excerpt {"excerptLength":28} /-->
</div><!-- /wp:group -->
</div><!-- /wp:group -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
update_post_meta( $front, '_wp_page_template', 'no-title' );
WP_CLI::success( 'after: home ' . $front . ', footer part ' . $part . ', styles ' . $gs . ', page template ' . $tid );
