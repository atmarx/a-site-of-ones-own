<?php
// Scratch only: the "after" for the Twenty Twenty-Four example.  Run after load.php.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$slug      = 'twentytwentyfour';
$theme_dir = get_theme_root() . '/' . $slug;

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
	'scope'   => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'field'   => $pic( 'field.webp', 'A survey frame laid over tide pools on a rocky shore at low tide' ),
	'bench'   => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. Global styles.  Twenty Twenty-Four's own Cardo over Inter stays; the text goes up to 18px at 400,
//    and "Accent / Three", the theme's one loud color (a rust orange), becomes the school's color.
//    Links in running text wear it; everything else keeps the theme's own palette.
$palette = json_decode( file_get_contents( $theme_dir . '/theme.json' ), true )['settings']['color']['palette'];
foreach ( $palette as &$c ) {
	if ( 'accent-3' === $c['slug'] ) { $c['color'] = '#2F5D8A'; $c['name'] = 'Accent / Three (the school color)'; }
}
unset( $c );
$quiet = fn( $color ) => array(
	'color'      => array( 'text' => $color ),
	'typography' => array( 'textDecoration' => 'none' ),
	':hover'     => array( 'typography' => array( 'textDecoration' => 'underline' ) ),
	':focus'     => array( 'typography' => array( 'textDecoration' => 'underline' ) ),
);
$styles = array(
	'typography' => array( 'fontSize' => '1.125rem', 'fontWeight' => '400', 'lineHeight' => '1.6' ),
	'elements'   => array(
		// A focused link is ringed in its own color, so the ring shows on the black bands as well as the light ones.
		'link'    => array( 'color' => array( 'text' => 'var:preset|color|accent-3' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'none' ) ),
			':focus' => array( 'outline' => array( 'color' => 'currentColor', 'style' => 'solid', 'width' => '2px', 'offset' => '2px' ) ) ),
		'heading' => array( 'typography' => array( 'lineHeight' => '1.15' ) ),
		// A focused button: dark, pale, dark rings around it, so a ring stands clear of the button on a light page and over the hero alike.
		'button'  => array( 'typography' => array( 'fontSize' => '1rem' ),
			':focus' => array( 'outline' => array( 'color' => 'var:preset|color|contrast', 'style' => 'solid', 'width' => '2px', 'offset' => '4px' ), 'shadow' => '0 0 0 2px var(--wp--preset--color--contrast), 0 0 0 4px var(--wp--preset--color--base)' ) ),
	),
	'blocks'     => array(
		'core/post-title'    => array( 'elements' => array( 'link' => $quiet( 'inherit' ) ) ),
		'core/navigation'    => array( 'elements' => array( 'link' => $quiet( 'inherit' ) ) ),
		'core/heading'       => array( 'elements' => array( 'link' => $quiet( 'inherit' ) ) ),
		'core/site-title'    => array( 'elements' => array( 'link' => $quiet( 'inherit' ) ) ),
		// The theme tells a category link from its gray "in" by black against gray; keep that, rather than the school's blue.
		'core/post-terms'    => array( 'elements' => array( 'link' => array( 'color' => array( 'text' => 'var:preset|color|contrast' ) ) ) ),
		// The foot meets the last band with no white seam.
		'core/template-part' => array( 'spacing' => array( 'margin' => array( 'top' => '0' ) ) ),
	),
);
// Custom CSS here replaces the theme's own, so its one rule (a 2px focus ring on everything) is carried over first.
// Then the one rule the theme leaves no other way to set: the contact form's fields come 40 characters wide,
// which is wider than a 320px screen.  It's the form's, not the theme's, and belongs with the host.
$styles['css'] = json_decode( file_get_contents( $theme_dir . '/theme.json' ), true )['styles']['css'] . '.wpcf7-form-control:not([type=submit]){max-width:100%;box-sizing:border-box}';
$user = array(
	'version'                     => 3,
	'isGlobalStylesUserThemeJSON' => true,
	'settings'                    => array( 'color' => array( 'palette' => array( 'theme' => $palette ) ) ),
	'styles'                      => $styles,
);
$gs = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
wp_update_post( array( 'ID' => $gs, 'post_content' => wp_slash( wp_json_encode( $user ) ) ) );
wp_set_post_terms( $gs, get_stylesheet(), 'wp_theme' ); // wp_update_post drops it, and WordPress then makes a new, empty record.
foreach ( get_posts( array( 'post_type' => 'wp_global_styles', 'post_status' => 'any', 'posts_per_page' => -1, 'exclude' => array( $gs ) ) ) as $stray ) { wp_delete_post( $stray->ID, true ); }

// 4. A short menu: the rest is in the foot.
$link = fn( $label, $s ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$s/" ) );
$menu = implode( "\n", array( $link( 'Research', 'research' ), $link( 'People', 'people' ), $link( 'Publications', 'publications' ), $link( 'Join us', 'join-us' ), $link( 'Contact', 'contact' ) ) );
foreach ( get_posts( array( 'post_type' => 'wp_navigation', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
wp_insert_post( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'post_title' => 'Main', 'post_content' => $menu ) );

// 4b. News: the host lays the theme's own "index" over its "home" (an architecture firm's front page), as site-theme does.
$index = get_block_template( $slug . '//index', 'wp_template' );
foreach ( get_posts( array( 'post_type' => 'wp_template', 'name' => 'home', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$hid = wp_insert_post( array( 'post_type' => 'wp_template', 'post_status' => 'publish', 'post_name' => 'home', 'post_title' => 'Blog Home', 'post_content' => wp_slash( $index->content ) ) );
wp_set_post_terms( $hid, $slug, 'wp_theme' );

// 5. The foot: black, as the theme's FAQ band is, and shaped like its own four-column footer: a map of the site.
$foot_nav  = fn( $label, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $label . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"var:preset|spacing|10"},"typography":{"fontWeight":"400"}}} -->' . $links . '<!-- /wp:navigation -->';
$foot_head = fn( $words ) => '<!-- wp:heading {"level":2,"style":{"typography":{"fontWeight":"600","fontStyle":"normal"}},"textColor":"base","fontSize":"medium","fontFamily":"body"} --><h2 class="wp-block-heading has-base-color has-text-color has-body-font-family has-medium-font-size" style="font-style:normal;font-weight:600">' . $words . '</h2><!-- /wp:heading -->';
$footer = '<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|40"},"margin":{"top":"0"}},"border":{"top":{"color":"var:preset|color|contrast-2","width":"1px"}},"elements":{"link":{"color":{"text":"var:preset|color|base"}}}},"backgroundColor":"contrast","textColor":"base","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-contrast-background-color has-text-color has-background has-link-color" style="border-top-color:var(--wp--preset--color--contrast-2);border-top-width:1px;margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--40)">
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"left":"var:preset|spacing|40","top":"var:preset|spacing|30"}}}} -->
<div class="wp-block-columns alignwide">
<!-- wp:column {"width":"40%"} --><div class="wp-block-column" style="flex-basis:40%">
<!-- wp:site-title {"level":0,"style":{"typography":{"fontSize":"1.5rem","fontStyle":"normal","fontWeight":"400"}},"fontFamily":"heading"} /-->
<!-- wp:paragraph {"style":{"typography":{"lineHeight":"1.6"}},"textColor":"accent","fontSize":"small"} --><p class="has-accent-color has-text-color has-small-font-size" style="line-height:1.6">Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $foot_head( 'The group' ) . '
' . $foot_nav( 'The group', $link( 'Research', 'research' ) . $link( 'People', 'people' ) . $link( 'Principal investigator', 'principal-investigator' ) . $link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $foot_head( 'Visit and join' ) . '
' . $foot_nav( 'Visit and join', $link( 'Equipment and facilities', 'equipment' ) . $link( 'News', 'news' ) . $link( 'Join us', 'join-us' ) . $link( 'Contact', 'contact' ) . $link( 'Using Twenty Twenty-Four well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
foreach ( get_posts( array( 'post_type' => 'wp_template_part', 'name' => 'footer', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$part = wp_insert_post( array( 'post_type' => 'wp_template_part', 'post_status' => 'publish', 'post_name' => 'footer', 'post_title' => 'Footer', 'post_content' => wp_slash( $footer ) ) );
wp_set_post_terms( $part, $slug, 'wp_theme' );
wp_set_post_terms( $part, 'footer', 'wp_template_part_area' );

// 5b. Every page: its title centered, as the theme sets it, on a band of the theme's own sand ("Accent"); the words below, wider.
$page_tpl = '<!-- wp:template-part {"slug":"header","area":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0">
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|40"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"accent","layout":{"type":"constrained","contentSize":"880px"}} -->
<div class="wp-block-group alignfull has-accent-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--40)">
<!-- wp:post-title {"textAlign":"center","level":1,"style":{"typography":{"fontSize":"clamp(2.5rem, 6vw, 4.25rem)","lineHeight":"1.05"}}} /-->
</div>
<!-- /wp:group -->
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--50)">
<!-- wp:post-featured-image {"style":{"spacing":{"margin":{"bottom":"var:preset|spacing|40"}}}} /-->
<!-- wp:post-content {"align":"full","layout":{"type":"constrained","contentSize":"720px"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","area":"footer","tagName":"footer"} /-->';
foreach ( get_posts( array( 'post_type' => 'wp_template', 'name' => 'page', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$tid = wp_insert_post( array( 'post_type' => 'wp_template', 'post_status' => 'publish', 'post_name' => 'page', 'post_title' => 'Pages', 'post_content' => wp_slash( $page_tpl ) ) );
wp_set_post_terms( $tid, $slug, 'wp_theme' );

// 6. Home.
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="%3$s" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ), esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) ) );
// A card here is the theme's own "Rounded" picture with a Cardo title and a line under it, straight on the sand: no box.
$card = fn( $k, $title, $s, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|10"}},"layout":{"type":"default"}} -->
<div class="wp-block-group">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","className":"is-style-rounded","style":{"spacing":{"margin":{"bottom":"var:preset|spacing|20"}}}} --><figure class="wp-block-image size-large is-style-rounded" style="margin-bottom:var(--wp--preset--spacing--20)"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"fontSize":"large"} --><h3 class="wp-block-heading has-large-font-size"><a href="' . home_url( "/$s/" ) . '">' . $title . '</a></h3><!-- /wp:heading -->
<!-- wp:paragraph --><p>' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';
$rule = '<!-- wp:separator {"className":"is-style-wide","style":{"spacing":{"margin":{"top":"var:preset|spacing|10","bottom":"var:preset|spacing|10"}}}} --><hr class="wp-block-separator has-alpha-channel-opacity is-style-wide" style="margin-top:var(--wp--preset--spacing--10);margin-bottom:var(--wp--preset--spacing--10)"/><!-- /wp:separator -->';

$theme_words = 'Titles are centered here, so the opening sentence reads best short.  A sentence that runs to three lines looks like a paragraph that lost its way.';
$wash = 'radial-gradient(ellipse 75% 70% at 50% 50%,rgba(17,17,17,0.78) 0%,rgba(17,17,17,0.62) 60%,rgba(17,17,17,0.45) 100%)';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'scope' ) ) . '","id":' . $p['scope'] . ',"dimRatio":100,"customGradient":"' . $wash . '","minHeight":78,"minHeightUnit":"vh","contentPosition":"center center","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50","left":"var:preset|spacing|40","right":"var:preset|spacing|40"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"860px"}} -->
<div class="wp-block-cover alignfull is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--50);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--50);padding-left:var(--wp--preset--spacing--40);min-height:78vh"><img class="wp-block-cover__image-background wp-image-' . $p['scope'] . '" alt="" src="' . esc_url( $url( 'scope' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:' . $wash . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'scope' ) . $frame( 'field' ) . $frame( 'bench' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"textColor":"base","layout":{"type":"constrained","contentSize":"860px"}} --><div class="wp-block-group has-base-color has-text-color">
<!-- wp:paragraph {"align":"center","style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.14em","fontWeight":"500"}},"fontSize":"small"} --><p class="has-text-align-center has-small-font-size" style="font-weight:500;letter-spacing:0.14em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"textAlign":"center","level":1,"style":{"typography":{"fontSize":"clamp(3rem, 8vw, 6.25rem)","lineHeight":"1"},"spacing":{"margin":{"top":"var:preset|spacing|10"}}},"textColor":"base"} --><h1 class="wp-block-heading has-text-align-center has-base-color has-text-color" style="margin-top:var(--wp--preset--spacing--10);font-size:clamp(3rem, 8vw, 6.25rem);line-height:1">Example Group</h1><!-- /wp:heading -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"620px"}} --><div class="wp-block-group"><!-- wp:paragraph {"align":"center","style":{"typography":{"fontSize":"clamp(1.2rem, 2.2vw, 1.5rem)","lineHeight":"1.5"}}} --><p class="has-text-align-center" style="font-size:clamp(1.2rem, 2.2vw, 1.5rem);line-height:1.5">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph --></div><!-- /wp:group -->
<!-- wp:buttons {"layout":{"type":"flex","justifyContent":"center"},"style":{"spacing":{"margin":{"top":"var:preset|spacing|30"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--30)">
<!-- wp:button {"backgroundColor":"base-2","textColor":"contrast"} --><div class="wp-block-button"><a class="wp-block-button__link has-contrast-color has-base-2-background-color has-text-color has-background wp-element-button" href="' . home_url( '/research/' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"base-2","borderColor":"base-2","className":"is-style-outline"} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-base-2-color has-text-color has-border-color has-base-2-border-color wp-element-button" href="' . home_url( '/join-us/' ) . '">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary>Pause the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"},"margin":{"top":"0"}}},"backgroundColor":"base-2","layout":{"type":"constrained","contentSize":"760px"}} -->
<div class="wp-block-group alignfull has-base-2-background-color has-background" style="margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)">
<!-- wp:heading {"textAlign":"center","className":"is-style-asterisk"} --><h2 class="wp-block-heading has-text-align-center is-style-asterisk">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontSize":"clamp(1.2rem, 2vw, 1.4rem)","lineHeight":"1.6"}}} --><p class="has-text-align-center" style="font-size:clamp(1.2rem, 2vw, 1.4rem);line-height:1.6">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"},"margin":{"top":"0"}}},"backgroundColor":"accent","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-accent-background-color has-background" style="margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)">
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|40","left":"var:preset|spacing|40"}}}} --><div class="wp-block-columns alignwide">
<!-- wp:column --><div class="wp-block-column">' . $card( 'field', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'scope', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"style":{"spacing":{"margin":{"top":"var:preset|spacing|50"},"blockGap":"0"}},"layout":{"type":"constrained","contentSize":"720px"}} --><div class="wp-block-group" style="margin-top:var(--wp--preset--spacing--50)">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"600"},"spacing":{"margin":{"bottom":"var:preset|spacing|10"}}},"fontSize":"small"} --><p class="has-small-font-size" style="margin-bottom:var(--wp--preset--spacing--10);font-weight:600;letter-spacing:0.1em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
' . $rule . '
<!-- wp:details {"className":"is-style-arrow-icon-details"} --><details class="wp-block-details is-style-arrow-icon-details"><summary>Laying it out in Twenty Twenty-Four</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
' . $rule . '
<!-- wp:details {"className":"is-style-arrow-icon-details"} --><details class="wp-block-details is-style-arrow-icon-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
' . $rule . '
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"},"margin":{"top":"0"}},"elements":{"link":{"color":{"text":"var:preset|color|base"}}}},"backgroundColor":"contrast","textColor":"base","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-contrast-background-color has-text-color has-background has-link-color" style="margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)">
<!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group alignwide">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(2.75rem, 7vw, 5rem)","lineHeight":"1","letterSpacing":"-0.02em"}},"textColor":"base"} --><h2 class="wp-block-heading has-base-color has-text-color" style="font-size:clamp(2.75rem, 7vw, 5rem);letter-spacing:-0.02em;line-height:1">News</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p><a href="' . home_url( '/news/' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false},"align":"wide","layout":{"type":"default"}} --><div class="wp-block-query alignwide">
<!-- wp:post-template {"style":{"spacing":{"blockGap":"0"}}} -->
<!-- wp:separator {"backgroundColor":"contrast-2","className":"is-style-wide","style":{"spacing":{"margin":{"top":"0","bottom":"0"}}}} --><hr class="wp-block-separator has-text-color has-contrast-2-color has-alpha-channel-opacity has-contrast-2-background-color has-background is-style-wide" style="margin-top:0;margin-bottom:0"/><!-- /wp:separator -->
<!-- wp:columns {"style":{"spacing":{"padding":{"top":"var:preset|spacing|30","bottom":"var:preset|spacing|30"},"blockGap":{"top":"var:preset|spacing|10","left":"var:preset|spacing|40"},"margin":{"top":"0","bottom":"0"}}}} --><div class="wp-block-columns" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--30)">
<!-- wp:column {"width":"24%"} --><div class="wp-block-column" style="flex-basis:24%">
<!-- wp:post-date {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em"},"spacing":{"margin":{"top":"0.5rem"}}},"textColor":"accent-2","fontSize":"small"} /-->
</div><!-- /wp:column -->
<!-- wp:column {"width":"76%","style":{"spacing":{"blockGap":"var:preset|spacing|10"}}} --><div class="wp-block-column" style="flex-basis:76%">
<!-- wp:post-title {"level":3,"isLink":true,"style":{"typography":{"lineHeight":"1.15"},"spacing":{"margin":{"top":"0"}}},"textColor":"base","fontSize":"large"} /-->
<!-- wp:post-excerpt {"excerptLength":30,"textColor":"accent"} /-->
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
update_post_meta( $front, '_wp_page_template', 'page-no-title' );
WP_CLI::success( 'after: home ' . $front . ', footer part ' . $part . ', styles ' . $gs );
