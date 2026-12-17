<?php
// Scratch only: the "after" for the Ipsum example.  Run after load.php (and the people and papers loaders).
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$theme = 'ipsum';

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
	'scope' => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'bench' => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. Global styles.  Ipsum's own palette, with two changes: Accent (the one color the theme keeps for
//    itself) holds the school's color, and Surface, the theme's faint wash of its ink, becomes a faint
//    wash of that color.  Type: Ipsum's own Besley for titles only, over its own Inter, with Manrope
//    kept as the theme's voice for labels, buttons and the menu.
$palette = array(
	array( 'color' => '#fcfcfc', 'name' => 'Base', 'slug' => 'base' ),
	array( 'color' => '#000000bf', 'name' => 'Contrast', 'slug' => 'contrast' ),
	array( 'color' => '#2F5D8A', 'name' => 'Accent (the school color)', 'slug' => 'accent-1' ),
	array( 'color' => '#000000', 'name' => 'Strong Contrast', 'slug' => 'accent-3' ),
	array( 'color' => '#2F5D8A1A', 'name' => 'Surface', 'slug' => 'accent-5' ),
	array( 'color' => '#0a0a0a33', 'name' => 'Border', 'slug' => 'accent-6' ),
);
$quiet = array( 'typography' => array( 'textDecoration' => 'none' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'underline' ) ), ':focus' => array( 'typography' => array( 'textDecoration' => 'underline' ) ) );
$styles = array(
	'typography' => array( 'fontFamily' => 'var:preset|font-family|inter', 'fontSize' => 'var:preset|font-size|medium', 'fontWeight' => '400', 'lineHeight' => '1.6' ),
	'elements' => array(
		'heading' => array( 'typography' => array( 'fontFamily' => 'var:preset|font-family|besley', 'fontWeight' => '500', 'letterSpacing' => '-0.01em' ) ),
		'h1' => array( 'typography' => array( 'letterSpacing' => '-0.02em' ) ),
		'button' => array(
			'typography' => array( 'fontSize' => '1rem' ),
			':focus' => array( 'outline' => array( 'color' => 'currentColor', 'offset' => '-5px', 'style' => 'dotted', 'width' => '2px' ) ),
		),
	),
	'blocks' => array(
		'core/site-title' => array( 'typography' => array( 'fontSize' => '1.125rem' ), 'elements' => array( 'link' => $quiet ) ),
		'core/navigation' => array( 'elements' => array( 'link' => $quiet ) ),
		'core/post-title' => array( 'elements' => array( 'link' => $quiet ) ),
		'core/heading' => array( 'elements' => array( 'link' => $quiet ) ),
		// The foot meets the last band with no seam, and the emptied Search Bar part takes no room.
		'core/template-part' => array( 'spacing' => array( 'margin' => array( 'top' => '0' ) ) ),
	),
);
$user = array(
	'version' => 3,
	'isGlobalStylesUserThemeJSON' => true,
	'settings' => array( 'color' => array( 'palette' => array( 'theme' => $palette ) ) ),
	'styles' => $styles,
);
$gs = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
wp_update_post( array( 'ID' => $gs, 'post_content' => wp_slash( wp_json_encode( $user ) ) ) );
wp_set_post_terms( $gs, get_stylesheet(), 'wp_theme' ); // wp_update_post drops it, and WordPress then makes a new, empty record.
foreach ( get_posts( array( 'post_type' => 'wp_global_styles', 'post_status' => 'any', 'posts_per_page' => -1, 'exclude' => array( $gs ) ) ) as $stray ) { wp_delete_post( $stray->ID, true ); }

// 4. A short menu: the rest is in the foot.
$link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$menu = implode( "\n", array( $link( 'Research', 'research' ), $link( 'People', 'people' ), $link( 'Publications', 'publications' ), $link( 'Join us', 'join-us' ), $link( 'Contact', 'contact' ) ) );
foreach ( get_posts( array( 'post_type' => 'wp_navigation', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
wp_insert_post( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'post_title' => 'Main', 'post_content' => $menu ) );

// Saves a template or part for this theme, replacing any earlier one.
$save = function ( $type, $slug, $title, $content, $area = null ) use ( $theme ) {
	foreach ( get_posts( array( 'post_type' => $type, 'name' => $slug, 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
	$id = wp_insert_post( array( 'post_type' => $type, 'post_status' => 'publish', 'post_name' => $slug, 'post_title' => $title, 'post_content' => wp_slash( $content ) ) );
	wp_set_post_terms( $id, $theme, 'wp_theme' );
	if ( $area ) { wp_set_post_terms( $id, $area, 'wp_template_part_area' ); }
	return $id;
};

// 5. The foot, Ipsum's inverted ground (Strong Contrast), as a map of the site.  Search moves here
//    from the button that floated over the text.
$label = '<!-- wp:heading {"level":2,"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"700"}},"fontSize":"small","fontFamily":"manrope"} --><h2 class="wp-block-heading has-manrope-font-family has-small-font-size" style="font-weight:700;letter-spacing:0.08em;text-transform:uppercase">%s</h2><!-- /wp:heading -->';
$foot_nav = fn( $name, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $name . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"var:preset|spacing|20"}}} -->' . $links . '<!-- /wp:navigation -->';
$footer = '<!-- wp:group {"align":"full","style":{"elements":{"link":{"color":{"text":"var:preset|color|base"},":hover":{"color":{"text":"var:preset|color|base"}}}},"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|60","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0"}}},"backgroundColor":"accent-3","textColor":"base","layout":{"type":"constrained","contentSize":"1280px"}} -->
<div class="wp-block-group alignfull has-base-color has-accent-3-background-color has-text-color has-background has-link-color" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--60);padding-left:var(--wp--preset--spacing--40)">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"top":"var:preset|spacing|50","left":"var:preset|spacing|60"}}}} -->
<div class="wp-block-columns">
<!-- wp:column {"width":"40%"} --><div class="wp-block-column" style="flex-basis:40%">
<!-- wp:site-title {"level":0,"fontSize":"large"} /-->
<!-- wp:paragraph {"style":{"typography":{"lineHeight":"1.6"}}} --><p style="line-height:1.6">Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
<!-- wp:search {"label":"Search this site","buttonText":"Search","buttonPosition":"button-outside","backgroundColor":"base","textColor":"accent-3","style":{"spacing":{"margin":{"top":"var:preset|spacing|50"}}}} /-->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . sprintf( $label, 'The group' ) . '
' . $foot_nav( 'The group', $link( 'Research', 'research' ) . $link( 'People', 'people' ) . $link( 'Principal investigator', 'principal-investigator' ) . $link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . sprintf( $label, 'Visit and join' ) . '
' . $foot_nav( 'Visit and join', $link( 'Equipment and facilities', 'equipment' ) . $link( 'News', 'news' ) . $link( 'Join us', 'join-us' ) . $link( 'Contact', 'contact' ) . $link( 'Using Ipsum well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
$part = $save( 'wp_template_part', 'footer', 'Footer', $footer, 'footer' );

// 5a. The Search Bar part, emptied: its button floated over the text on a phone, and could hide a
//     focused link.  Search is in the foot instead.
$save( 'wp_template_part', 'search-bar', 'Search Bar', '<!-- wp:group {"metadata":{"name":"Search Bar (moved to the foot)"},"style":{"spacing":{"padding":{"top":"0","bottom":"0","left":"0","right":"0"}}},"layout":{"type":"default"}} --><div class="wp-block-group" style="padding-top:0;padding-right:0;padding-bottom:0;padding-left:0"></div><!-- /wp:group -->', 'uncategorized' );

// 5b. Every page: its title on a band of Surface, the words below in a wider column.
$page_tpl = '<!-- wp:template-part {"slug":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0;margin-bottom:0">
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|60","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"accent-5","layout":{"type":"constrained","contentSize":"720px"}} -->
<div class="wp-block-group alignfull has-accent-5-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--60);padding-left:var(--wp--preset--spacing--40)">
<!-- wp:post-title {"level":1,"style":{"typography":{"fontSize":"clamp(2.25rem, 5vw, 3.5rem)","lineHeight":"1.1"}}} /-->
</div>
<!-- /wp:group -->
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|70"},"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--70)">
<!-- wp:post-featured-image {"sizeSlug":"large","style":{"spacing":{"margin":{"bottom":"var:preset|spacing|50"}}}} /-->
<!-- wp:post-content {"align":"full","layout":{"type":"constrained","contentSize":"720px"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer"} /-->';
$save( 'wp_template', 'page', 'Pages', $page_tpl );

// 6. Home.
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="%3$s" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ), esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) ) );
// A card in Ipsum's own manner: no box, a picture with the theme's 10px corners, a linked title and a line.
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|30"}},"layout":{"type":"default"}} -->
<div class="wp-block-group">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","style":{"border":{"radius":"10px"}}} --><figure class="wp-block-image size-large has-custom-border"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="border-radius:10px;aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"style":{"spacing":{"margin":{"top":"var:preset|spacing|40"}}},"fontSize":"x-large"} --><h3 class="wp-block-heading has-x-large-font-size" style="margin-top:var(--wp--preset--spacing--40)"><a href="' . home_url( "/$slug/" ) . '">' . $title . ' →</a></h3><!-- /wp:heading -->
<!-- wp:paragraph --><p>' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';

$theme_words = 'The site\'s name is small here and shares a line with the tagline and the menu.  Let the opening sentence do the introducing, not the name.';
$wash = 'radial-gradient(160% 140% at 0% 100%,rgba(0,0,0,0.85) 0%,rgba(0,0,0,0.68) 45%,rgba(0,0,0,0.36) 78%,rgba(0,0,0,0.12) 100%)';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'field' ) ) . '","id":' . $p['field'] . ',"dimRatio":100,"customGradient":"' . $wash . '","minHeight":80,"minHeightUnit":"vh","contentPosition":"bottom left","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|80","bottom":"var:preset|spacing|70","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"1280px"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-bottom-left is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--80);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--40);min-height:80vh"><img class="wp-block-cover__image-background wp-image-' . $p['field'] . '" alt="" src="' . esc_url( $url( 'field' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:' . $wash . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'field' ) . $frame( 'scope' ) . $frame( 'bench' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"720px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.12em","fontWeight":"700"}},"fontSize":"small","fontFamily":"manrope"} --><p class="has-manrope-font-family has-small-font-size" style="font-weight:700;letter-spacing:0.12em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"level":1,"style":{"typography":{"fontSize":"clamp(2.75rem, 6.5vw, 5.5rem)","lineHeight":"1.02","fontWeight":"500"},"spacing":{"margin":{"top":"var:preset|spacing|20"}}}} --><h1 class="wp-block-heading" style="margin-top:var(--wp--preset--spacing--20);font-size:clamp(2.75rem, 6.5vw, 5.5rem);font-weight:500;line-height:1.02">Example Group</h1><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.2rem, 2vw, 1.5rem)","lineHeight":"1.45"}}} --><p style="font-size:clamp(1.2rem, 2vw, 1.5rem);line-height:1.45">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
<!-- wp:buttons {"style":{"spacing":{"margin":{"top":"var:preset|spacing|50"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--50)">
<!-- wp:button {"backgroundColor":"base","textColor":"accent-3","style":{"border":{"color":"var:preset|color|base"}}} --><div class="wp-block-button"><a class="wp-block-button__link has-accent-3-color has-base-background-color has-text-color has-background has-border-color wp-element-button" href="' . home_url( '/research/' ) . '" style="border-color:var(--wp--preset--color--base)">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"base","className":"is-style-outline","style":{"border":{"color":"var:preset|color|base"}}} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-base-color has-text-color has-border-color wp-element-button" href="' . home_url( '/join-us/' ) . '" style="border-color:var(--wp--preset--color--base)">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still","style":{"border":{"top":{"style":"none","width":"0px"}}}} --><details class="wp-block-details drift-still" style="border-top-style:none;border-top-width:0px"><summary>Pause the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|80","bottom":"var:preset|spacing|80","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0"}}},"layout":{"type":"constrained","contentSize":"720px"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--80);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--80);padding-left:var(--wp--preset--spacing--40)">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(1.9rem, 3.2vw, 2.6rem)","lineHeight":"1.15"},"spacing":{"margin":{"top":"0"}}}} --><h2 class="wp-block-heading" style="margin-top:0;font-size:clamp(1.9rem, 3.2vw, 2.6rem);line-height:1.15">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"fontSize":"large"} --><p class="has-large-font-size">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0"}}},"backgroundColor":"accent-5","layout":{"type":"constrained","contentSize":"1280px"}} -->
<div class="wp-block-group alignfull has-accent-5-background-color has-background" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--40)">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"top":"var:preset|spacing|60","left":"var:preset|spacing|50"}}}} --><div class="wp-block-columns">
<!-- wp:column --><div class="wp-block-column">' . $card( 'scope', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'bench', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"style":{"spacing":{"margin":{"top":"var:preset|spacing|60"},"blockGap":"var:preset|spacing|20"}},"layout":{"type":"constrained","contentSize":"720px","justifyContent":"left"}} --><div class="wp-block-group" style="margin-top:var(--wp--preset--spacing--60)">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"700"}},"fontSize":"small","fontFamily":"manrope"} --><p class="has-manrope-font-family has-small-font-size" style="font-weight:700;letter-spacing:0.08em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Ipsum</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"elements":{"link":{"color":{"text":"var:preset|color|base"},":hover":{"color":{"text":"var:preset|color|base"}}}},"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0"},"blockGap":"0"}},"backgroundColor":"accent-3","textColor":"base","layout":{"type":"constrained","contentSize":"1000px"}} -->
<div class="wp-block-group alignfull has-base-color has-accent-3-background-color has-text-color has-background has-link-color" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--40)">
<!-- wp:group {"style":{"spacing":{"padding":{"bottom":"var:preset|spacing|40"}},"border":{"bottom":{"style":"dotted","width":"1px"}}},"layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group" style="border-bottom-style:dotted;border-bottom-width:1px;padding-bottom:var(--wp--preset--spacing--40)">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(1.9rem, 3.2vw, 2.6rem)"},"spacing":{"margin":{"top":"0"}}}} --><h2 class="wp-block-heading" style="margin-top:0;font-size:clamp(1.9rem, 3.2vw, 2.6rem)">News</h2><!-- /wp:heading -->
<!-- wp:paragraph {"fontFamily":"manrope","style":{"typography":{"fontWeight":"600"}}} --><p class="has-manrope-font-family" style="font-weight:600"><a href="' . home_url( '/news/' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false}} --><div class="wp-block-query">
<!-- wp:post-template {"style":{"spacing":{"blockGap":"0"}},"layout":{"type":"default"}} -->
<!-- wp:group {"style":{"spacing":{"blockGap":{"top":"var:preset|spacing|20","left":"var:preset|spacing|50"},"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"}},"border":{"bottom":{"style":"dotted","width":"1px"}}},"layout":{"type":"flex","flexWrap":"wrap","verticalAlignment":"top"}} --><div class="wp-block-group" style="border-bottom-style:dotted;border-bottom-width:1px;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)">
<!-- wp:post-date {"style":{"layout":{"selfStretch":"fixed","flexSize":"11rem"},"typography":{"textTransform":"uppercase","letterSpacing":"0.06em"}}} /-->
<!-- wp:group {"style":{"layout":{"selfStretch":"fill","flexSize":null},"spacing":{"blockGap":"var:preset|spacing|20"}},"layout":{"type":"default"}} --><div class="wp-block-group">
<!-- wp:post-title {"level":3,"isLink":true,"style":{"typography":{"lineHeight":"1.2"},"spacing":{"margin":{"top":"0"}}},"fontSize":"x-large"} /-->
<!-- wp:post-excerpt {"excerptLength":24} /-->
</div><!-- /wp:group -->
</div><!-- /wp:group -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
update_post_meta( $front, '_wp_page_template', 'page-no-title' );

// 7. Join us: Ipsum's own Text FAQs pattern, one question that opens and closes per kind of applicant.
$join = get_page_by_path( 'join-us' );
$item = fn( $q, $a, $open = false ) => '<!-- wp:accordion-item' . ( $open ? ' {"openByDefault":true}' : '' ) . ' -->
<div class="wp-block-accordion-item' . ( $open ? ' is-open' : '' ) . '"><!-- wp:accordion-heading {"level":2,"fontSize":"medium"} -->
<h2 class="wp-block-accordion-heading has-icon has-icon-right has-medium-font-size"><button type="button" class="wp-block-accordion-heading__toggle"><span class="wp-block-accordion-heading__toggle-title">' . $q . '</span><span class="wp-block-accordion-heading__toggle-icon" aria-hidden="true">+</span></button></h2>
<!-- /wp:accordion-heading -->

<!-- wp:accordion-panel -->
<div role="region" class="wp-block-accordion-panel"><!-- wp:paragraph -->
<p>' . $a . '</p>
<!-- /wp:paragraph --></div>
<!-- /wp:accordion-panel --></div>
<!-- /wp:accordion-item -->';
$join_body = '<!-- wp:paragraph {"fontSize":"x-large"} -->
<p class="has-x-large-font-size">Say plainly whether you are taking people right now.</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p>"We are not taking new students this year" is a kindness.  It saves someone writing a letter that nobody will answer.</p>
<!-- /wp:paragraph -->

<!-- wp:group {"metadata":{"name":"Text FAQs"},"style":{"spacing":{"margin":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"}}},"layout":{"type":"default"}} -->
<div class="wp-block-group" style="margin-top:var(--wp--preset--spacing--50);margin-bottom:var(--wp--preset--spacing--50)"><!-- wp:accordion {"headingLevel":2,"style":{"spacing":{"blockGap":"0"}}} -->
<div role="group" class="wp-block-accordion">' . $item( 'Prospective graduate students', 'Say what you look for, how admission to your program works, and when to get in touch.  Admission usually goes through the department, not the group, so link to its page.  Ask applicants to mention a paper of yours they have read.  It filters out the form letters.', true ) . '

' . $item( 'Undergraduates', 'Say how an undergraduate should approach you, and when: a term ahead, at the start of the year, or any time.  If you take summer students, say where they apply and the date applications close.' ) . '

' . $item( 'Postdoctoral researchers', 'Say whether you have funded positions or only support applications for fellowships.  If it\'s the second, name the fellowships people have come with before.' ) . '</div>
<!-- /wp:accordion --></div>
<!-- /wp:group -->

<!-- wp:heading -->
<h2 class="wp-block-heading">Laying it out in Ipsum</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p><strong>Text FAQs</strong> gives each kind of applicant a question that opens and closes.  A visitor opens only theirs.</p>
<!-- /wp:paragraph -->

<!-- wp:details -->
<details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph -->
<p><strong>Change the first line the day the answer changes.</strong>  This is the page most likely to be wrong in a way that costs someone a year.</p>
<!-- /wp:paragraph --></details>
<!-- /wp:details -->';
wp_update_post( array( 'ID' => $join->ID, 'post_content' => wp_slash( $join_body ) ) );

WP_CLI::success( 'after: home ' . $front . ', join ' . $join->ID . ', footer part ' . $part . ', styles ' . $gs );
