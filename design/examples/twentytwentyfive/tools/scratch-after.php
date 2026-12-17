<?php
// Scratch only: Zoe's "after" for the Twenty Twenty-Five example.  Run after load.php.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$theme_dir = get_theme_root() . '/twentytwentyfive';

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
	'bench' => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'field' => $pic( 'field.webp', 'A survey frame laid over tide pools on a rocky shore at low tide' ),
	'scope' => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. Global styles: the theme's own "Literata & Fira Sans" pairing, at weights you can read,
//    and its palette with the loud violet swapped for a gentle blue (the school's color goes here).
$preset = json_decode( file_get_contents( $theme_dir . '/styles/typography/typography-preset-7.json' ), true );
$palette = json_decode( file_get_contents( $theme_dir . '/theme.json' ), true )['settings']['color']['palette'];
foreach ( $palette as &$c ) {
	if ( 'accent-3' === $c['slug'] ) { $c['color'] = '#2F5D8A'; $c['name'] = 'Accent 3 (the school color)'; }
	if ( 'accent-2' === $c['slug'] ) { $c['color'] = '#DCE7F2'; }
}
unset( $c );
$styles = $preset['styles'];
$styles['typography']['fontSize'] = '1.25rem';
$styles['typography']['fontWeight'] = '400';
$styles['typography']['lineHeight'] = '1.6';
$styles['elements']['heading']['typography']['fontWeight'] = '500';
$styles['elements']['heading']['typography']['letterSpacing'] = '-0.015em';
$styles['elements']['h6']['typography']['fontWeight'] = '500';
$styles['elements']['button']['typography'] = array( 'fontFamily' => 'var:preset|font-family|fira-sans', 'fontSize' => '1rem', 'fontWeight' => '500', 'letterSpacing' => '0', 'textTransform' => 'none' );
$styles['blocks']['core/post-title']['typography']['fontWeight'] = '500';
$styles['blocks']['core/site-title']['typography'] = array( 'fontFamily' => 'var:preset|font-family|literata', 'fontSize' => '1.375rem', 'fontWeight' => '600', 'letterSpacing' => '-0.01em', 'textTransform' => 'none' );
$styles['blocks']['core/navigation']['typography'] = array( 'fontSize' => '1rem', 'fontWeight' => '500' );
$styles['blocks']['core/quote']['typography']['fontWeight'] = '400';
// Titles and menus that are links: no underline until pointed at.  A link inside running text keeps its underline.
$quiet = array( 'typography' => array( 'textDecoration' => 'none' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'underline' ) ), ':focus' => array( 'typography' => array( 'textDecoration' => 'underline' ) ) );
$styles['blocks']['core/post-title']['elements']['link'] = $quiet;
$styles['blocks']['core/navigation']['elements']['link'] = $quiet;
$styles['blocks']['core/heading']['elements']['link'] = $quiet;
// The focus ring takes the words' own color, so it shows on the dark bands too.  Left alone,
// Chromium draws it near-black, which vanishes on "Style 5" and the foot.  (WCAG 2.4.7, 1.4.11)
$styles['elements']['link'][':focus']['outline'] = array( 'color' => 'currentColor', 'style' => 'solid', 'width' => '2px', 'offset' => '2px' );
// The contact form's fields are 40 characters wide; at 320px that runs off the side.  (WCAG 1.4.10)
$styles['css'] = '.wpcf7-form-control:not([type=submit]){max-width:100%;box-sizing:border-box}';
// The foot meets the last band with no white seam.
$styles['blocks']['core/template-part']['spacing']['margin'] = array( 'top' => '0' );
$styles['blocks']['core/pullquote']['typography']['fontWeight'] = '400';
$user = array(
	'version' => 3,
	'isGlobalStylesUserThemeJSON' => true,
	'settings' => array( 'typography' => $preset['settings']['typography'], 'color' => array( 'palette' => array( 'theme' => $palette ) ) ),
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

// 4b. The head: Twenty Twenty-Five's own, with the menu named, since the foot has two more.  (WCAG 1.3.1)
$header = '<!-- wp:group {"align":"full","layout":{"type":"default"}} -->
<div class="wp-block-group alignfull">
<!-- wp:group {"layout":{"type":"constrained"}} -->
<div class="wp-block-group">
<!-- wp:group {"align":"wide","style":{"spacing":{"padding":{"top":"var:preset|spacing|30","bottom":"var:preset|spacing|30"}}},"layout":{"type":"flex","flexWrap":"nowrap","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide" style="padding-top:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--30)">
<!-- wp:site-title {"level":0} /-->
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|10"}},"layout":{"type":"flex","flexWrap":"nowrap","justifyContent":"right"}} -->
<div class="wp-block-group">
<!-- wp:navigation {"ariaLabel":"Main","overlayBackgroundColor":"base","overlayTextColor":"contrast","layout":{"type":"flex","justifyContent":"right","flexWrap":"wrap"}} /-->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->';
foreach ( get_posts( array( 'post_type' => 'wp_template_part', 'name' => 'header', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$head = wp_insert_post( array( 'post_type' => 'wp_template_part', 'post_status' => 'publish', 'post_name' => 'header', 'post_title' => 'Header', 'post_content' => wp_slash( $header ) ) );
wp_set_post_terms( $head, 'twentytwentyfive', 'wp_theme' );
wp_set_post_terms( $head, 'header', 'wp_template_part_area' );

// 5. The foot, dark, as a map of the site.
$foot_link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$foot_nav  = fn( $label, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $label . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"var:preset|spacing|20"}},"fontSize":"small"} -->' . $links . '<!-- /wp:navigation -->';
$footer = '<!-- wp:group {"align":"full","className":"is-style-section-5","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|60","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained","contentSize":"1340px"}} -->
<div class="wp-block-group alignfull is-style-section-5" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--60);padding-left:var(--wp--preset--spacing--50)">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"var:preset|spacing|60"}}}} -->
<div class="wp-block-columns">
<!-- wp:column {"width":"40%"} --><div class="wp-block-column" style="flex-basis:40%">
<!-- wp:site-title {"level":0} /-->
<!-- wp:paragraph {"style":{"typography":{"lineHeight":"1.5"}},"fontSize":"small"} --><p class="has-small-font-size" style="line-height:1.5">Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
<!-- wp:heading {"level":2,"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"600"}},"fontFamily":"fira-sans","fontSize":"small"} --><h2 class="wp-block-heading has-fira-sans-font-family has-small-font-size" style="font-weight:600;letter-spacing:0.08em;text-transform:uppercase">The group</h2><!-- /wp:heading -->
' . $foot_nav( 'The group', $foot_link( 'Research', 'research' ) . $foot_link( 'People', 'people' ) . $foot_link( 'Principal investigator', 'principal-investigator' ) . $foot_link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
<!-- wp:heading {"level":2,"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"600"}},"fontFamily":"fira-sans","fontSize":"small"} --><h2 class="wp-block-heading has-fira-sans-font-family has-small-font-size" style="font-weight:600;letter-spacing:0.08em;text-transform:uppercase">Visit and join</h2><!-- /wp:heading -->
' . $foot_nav( 'Visit and join', $foot_link( 'Equipment and facilities', 'equipment' ) . $foot_link( 'News', 'news' ) . $foot_link( 'Join us', 'join-us' ) . $foot_link( 'Contact', 'contact' ) . $foot_link( 'Using Twenty Twenty-Five well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
foreach ( get_posts( array( 'post_type' => 'wp_template_part', 'name' => 'footer', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$part = wp_insert_post( array( 'post_type' => 'wp_template_part', 'post_status' => 'publish', 'post_name' => 'footer', 'post_title' => 'Footer', 'post_content' => wp_slash( $footer ) ) );
wp_set_post_terms( $part, 'twentytwentyfive', 'wp_theme' );
wp_set_post_terms( $part, 'footer', 'wp_template_part_area' );

// 5b. Every page: its title on a band of the theme's own cream ("Style 1"), the words below.
$page_tpl = '<!-- wp:template-part {"slug":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0">
<!-- wp:group {"align":"full","className":"is-style-section-1","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|60","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"760px"}} -->
<div class="wp-block-group alignfull is-style-section-1" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--60);padding-left:var(--wp--preset--spacing--50)">
<!-- wp:post-title {"level":1,"style":{"typography":{"fontSize":"clamp(2.4rem, 5vw, 3.75rem)","lineHeight":"1.08"}}} /-->
</div>
<!-- /wp:group -->
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|70"},"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--70)">
<!-- wp:post-featured-image {"style":{"spacing":{"margin":{"bottom":"var:preset|spacing|50"}}}} /-->
<!-- wp:post-content {"align":"full","layout":{"type":"constrained","contentSize":"760px"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer"} /-->';
foreach ( get_posts( array( 'post_type' => 'wp_template', 'name' => 'page', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
$tid = wp_insert_post( array( 'post_type' => 'wp_template', 'post_status' => 'publish', 'post_name' => 'page', 'post_title' => 'Pages', 'post_content' => wp_slash( $page_tpl ) ) );
wp_set_post_terms( $tid, 'twentytwentyfive', 'wp_theme' );

// 6. Home.
// The hero's pictures are decoration: the words over them carry the meaning, so alt="".  (WCAG 1.1.1)
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ) );
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|30","padding":{"bottom":"var:preset|spacing|40"}},"border":{"radius":"6px"},"dimensions":{"minHeight":"100%"}},"backgroundColor":"base","layout":{"type":"default"}} -->
<div class="wp-block-group has-base-background-color has-background" style="border-radius:6px;min-height:100%;padding-bottom:var(--wp--preset--spacing--40)">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"3/2","scale":"cover","sizeSlug":"large","linkDestination":"none","style":{"border":{"radius":{"topLeft":"6px","topRight":"6px"}}}} --><figure class="wp-block-image size-large has-custom-border"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="border-top-left-radius:6px;border-top-right-radius:6px;aspect-ratio:3/2;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"style":{"spacing":{"padding":{"left":"var:preset|spacing|40","right":"var:preset|spacing|40"}}},"fontSize":"x-large"} --><h3 class="wp-block-heading has-x-large-font-size" style="padding-right:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--40)"><a href="' . home_url( "/$slug/" ) . '">' . $title . ' →</a></h3><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"spacing":{"padding":{"left":"var:preset|spacing|40","right":"var:preset|spacing|40"}}}} --><p style="padding-right:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--40)">' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';

$theme_words = 'The site\'s name and menu share one line, so keep the name short enough to leave the menu room.  The opening sentence sets large and light here, which suits a sentence and not a paragraph.';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'bench' ) ) . '","id":' . $p['bench'] . ',"dimRatio":100,"customGradient":"linear-gradient(90deg,rgba(10,16,24,0.82) 0%,rgba(10,16,24,0.55) 45%,rgba(10,16,24,0.12) 100%)","minHeight":82,"minHeightUnit":"vh","contentPosition":"center left","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"1340px"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-center-left is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--50);min-height:82vh"><img class="wp-block-cover__image-background wp-image-' . $p['bench'] . '" alt="" src="' . esc_url( $url( 'bench' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:linear-gradient(90deg,rgba(10,16,24,0.82) 0%,rgba(10,16,24,0.55) 45%,rgba(10,16,24,0.12) 100%)"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'bench' ) . $frame( 'field' ) . $frame( 'scope' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.12em","fontWeight":"500"}},"fontSize":"small"} --><p class="has-small-font-size" style="font-weight:500;letter-spacing:0.12em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"level":1,"style":{"typography":{"fontSize":"clamp(2.75rem, 6vw, 5rem)","lineHeight":"1.02","fontWeight":"500"},"spacing":{"margin":{"top":"var:preset|spacing|20"}}}} --><h1 class="wp-block-heading" style="margin-top:var(--wp--preset--spacing--20);font-size:clamp(2.75rem, 6vw, 5rem);font-weight:500;line-height:1.02">Example Group</h1><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.2rem, 2vw, 1.5rem)","lineHeight":"1.45"}}} --><p style="font-size:clamp(1.2rem, 2vw, 1.5rem);line-height:1.45">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
<!-- wp:buttons {"style":{"spacing":{"margin":{"top":"var:preset|spacing|50"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--50)">
<!-- wp:button {"backgroundColor":"base","textColor":"contrast"} --><div class="wp-block-button"><a class="wp-block-button__link has-contrast-color has-base-background-color has-text-color has-background wp-element-button" href="' . home_url( '/research/' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"base","className":"is-style-outline"} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-base-color has-text-color wp-element-button" href="' . home_url( '/join-us/' ) . '">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary><span class="drift-say-moving">Pause</span><span class="drift-say-still">Play</span> the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|80","bottom":"var:preset|spacing|80","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained","contentSize":"1100px"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--80);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--80);padding-left:var(--wp--preset--spacing--50)">
<!-- wp:columns {"verticalAlignment":"top","style":{"spacing":{"blockGap":{"left":"var:preset|spacing|60"}}}} --><div class="wp-block-columns are-vertically-aligned-top">
<!-- wp:column {"width":"38%"} --><div class="wp-block-column" style="flex-basis:38%">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(1.9rem, 3.2vw, 2.6rem)","lineHeight":"1.15"}}} --><h2 class="wp-block-heading" style="font-size:clamp(1.9rem, 3.2vw, 2.6rem);line-height:1.15">Why it matters</h2><!-- /wp:heading -->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
<!-- wp:paragraph {"fontSize":"large"} --><p class="has-large-font-size">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","className":"is-style-section-1","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained","contentSize":"1340px"}} -->
<div class="wp-block-group alignfull is-style-section-1" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--50)">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"var:preset|spacing|40"}}}} --><div class="wp-block-columns">
<!-- wp:column --><div class="wp-block-column">' . $card( 'field', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'scope', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"style":{"spacing":{"margin":{"top":"var:preset|spacing|60"},"blockGap":"var:preset|spacing|20"}},"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group" style="margin-top:var(--wp--preset--spacing--60)">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"600"}},"textColor":"accent-4","fontSize":"small"} --><p class="has-accent-4-color has-text-color has-small-font-size" style="font-weight:600;letter-spacing:0.08em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Twenty Twenty-Five</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","className":"is-style-section-5","style":{"spacing":{"padding":{"top":"var:preset|spacing|70","bottom":"var:preset|spacing|70","left":"var:preset|spacing|50","right":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained","contentSize":"1340px"}} -->
<div class="wp-block-group alignfull is-style-section-5" style="margin-top:0;padding-top:var(--wp--preset--spacing--70);padding-right:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--50)">
<!-- wp:group {"layout":{"type":"flex","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group">
<!-- wp:heading {"style":{"typography":{"fontSize":"clamp(1.9rem, 3.2vw, 2.6rem)"}}} --><h2 class="wp-block-heading" style="font-size:clamp(1.9rem, 3.2vw, 2.6rem)">News</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p><a href="' . home_url( '/news/' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false}} --><div class="wp-block-query">
<!-- wp:post-template {"layout":{"type":"grid","columnCount":3},"style":{"spacing":{"blockGap":"var:preset|spacing|50"}}} -->
<!-- wp:post-date {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em"}},"fontSize":"small"} /-->
<!-- wp:post-title {"level":3,"isLink":true,"style":{"typography":{"lineHeight":"1.25"},"spacing":{"margin":{"top":"var:preset|spacing|20"}}},"fontSize":"large"} /-->
<!-- wp:post-excerpt {"excerptLength":24} /-->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
update_post_meta( $front, '_wp_page_template', 'page-no-title' );
WP_CLI::success( 'after: home ' . $front . ', header part ' . $head . ', footer part ' . $part . ', styles ' . $gs );
