<?php
// Scratch only: the "after" for the Twenty Twenty-Three example.  Run after load.php.
// Twenty Twenty-Three's character is its style variations; this one starts from Whisper
// (Source Serif titles over DM Sans, a frame round the page, links barred in the accent,
// chunky outlined buttons) and recolors it: the school's color in Primary, no lavender, no violet.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$theme     = 'twentytwentythree';
$theme_dir = get_theme_root() . '/' . $theme;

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
	'field'   => $pic( 'field.webp', 'A survey frame laid over tide pools on a rocky shore at low tide' ),
	'scope'   => $pic( 'scope.webp', 'A microscope lit blue from below in a dim room' ),
	'bench'   => $pic( 'bench.webp', 'A lab bench in late afternoon light, with flasks of pale blue liquid' ),
	'meeting' => $pic( 'meeting.webp', 'A meeting room just after a lab meeting: a whiteboard of graphs, laptops and mugs left on the table' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );

// 3. Global styles: Whisper, as choosing it in Styles would save it, then recolored and steadied.
$whisper = json_decode( file_get_contents( $theme_dir . '/styles/whisper.json' ), true );
$palette = array(
	array( 'color' => '#FFFFFF', 'name' => 'Base', 'slug' => 'base' ),
	array( 'color' => '#2D3036', 'name' => 'Contrast', 'slug' => 'contrast' ),
	array( 'color' => '#2F5D8A', 'name' => 'Primary (the school color)', 'slug' => 'primary' ),
	array( 'color' => '#0F2236', 'name' => 'Secondary', 'slug' => 'secondary' ),
	array( 'color' => '#E8EEF4', 'name' => 'Tertiary', 'slug' => 'tertiary' ),
);
$settings = $whisper['settings'];
$settings['color']['palette'] = $palette;
$settings['layout']['contentSize'] = '760px';
$styles = $whisper['styles'];
// Body: DM Sans 400, 19px everywhere (Whisper's "medium" shrinks to 16px on a phone), line height 1.6.
$styles['typography']['fontSize'] = 'clamp(1.125rem, 1.08rem + 0.25vw, 1.1875rem)'; // a clamp of our own: WordPress would shrink a fixed size to 14px on a phone
$styles['typography']['fontWeight'] = '400';
$styles['typography']['lineHeight'] = '1.6';
// Titles: Whisper's Source Serif, at sizes a long heading survives and weights you can read.
$styles['elements']['heading']['typography']['fontWeight'] = '400';
$styles['elements']['heading']['typography']['lineHeight'] = '1.2';
$styles['elements']['h1']['typography'] = array( 'fontSize' => 'clamp(2.6rem, 1.6rem + 3.6vw, 4.5rem)', 'fontWeight' => '400', 'letterSpacing' => '-0.015em', 'lineHeight' => '1.08' );
$styles['elements']['h2']['typography'] = array( 'fontSize' => 'clamp(2rem, 1.5rem + 1.8vw, 2.75rem)', 'fontWeight' => '400', 'letterSpacing' => '-0.01em' );
$styles['elements']['h3']['typography'] = array( 'fontSize' => 'clamp(1.5rem, 1.3rem + 0.8vw, 1.875rem)', 'fontWeight' => '500', 'lineHeight' => '1.25' );
$styles['elements']['h4']['typography'] = array( 'fontSize' => '1.375rem', 'fontWeight' => '600', 'lineHeight' => '1.3' );
// Titles and menus that are links: no bar until pointed at or focused.  A link in running text keeps Whisper's bar.
$quiet = array(
	'border'     => array( 'width' => '0 !important' ),
	'typography' => array( 'textDecoration' => 'none' ),
	':hover'     => array( 'typography' => array( 'textDecoration' => 'underline' ) ),
	':focus'     => array( 'typography' => array( 'textDecoration' => 'underline' ) ),
);
$styles['blocks']['core/heading']['elements']['link'] = $quiet;
$styles['blocks']['core/post-title']['elements']['link'] = array_replace_recursive( $styles['blocks']['core/post-title']['elements']['link'], $quiet );
$styles['blocks']['core/navigation']['elements']['link'][':focus']['border'] = array( 'color' => 'var(--wp--preset--color--primary)' );
$styles['blocks']['core/navigation']['typography']['fontSize'] = 'clamp(1.0625rem, 1rem + 0.3vw, 1.125rem)';
$styles['blocks']['core/post-excerpt']['typography']['fontSize'] = 'clamp(1.125rem, 1.08rem + 0.25vw, 1.1875rem)';
$styles['blocks']['core/site-title']['elements']['link'][':focus']['border'] = array( 'color' => 'var(--wp--preset--color--primary)' );
// A focus ring you can see, in the link's own color (navy on white, white on navy): Whisper only
// dashes the bar.  Buttons get theirs inside the button, so it shows over the hero's picture too.
$styles['elements']['link'][':focus-visible']['outline'] = array( 'color' => 'currentColor', 'style' => 'solid', 'width' => '2px', 'offset' => '3px' );
$styles['elements']['button'][':focus-visible']['outline'] = array( 'color' => 'currentColor', 'style' => 'solid', 'width' => '2px', 'offset' => '-7px' );
// The one rule the theme leaves no other way to make: the contact form's fields keep to the column
// (they are 40 characters wide as the form plugin draws them, wider than a 320px screen).
$styles['css'] = '.wpcf7-form-control:not([type=submit]){max-width:100%;box-sizing:border-box}';
// The frame stays; the foot meets it with no white seam.
$styles['spacing']['padding']['bottom'] = '0';
$styles['blocks']['core/template-part']['spacing']['margin'] = array( 'top' => '0' );
$user = array(
	'version'                     => 2,
	'isGlobalStylesUserThemeJSON' => true,
	'title'                       => 'Whisper',
	'settings'                    => $settings,
	'styles'                      => $styles,
);
$gs = WP_Theme_JSON_Resolver::get_user_global_styles_post_id();
wp_update_post( array( 'ID' => $gs, 'post_content' => wp_slash( wp_json_encode( $user ) ) ) );
wp_set_post_terms( $gs, $theme, 'wp_theme' ); // wp_update_post drops it, and WordPress then makes a new, empty record.
foreach ( get_posts( array( 'post_type' => 'wp_global_styles', 'post_status' => 'any', 'posts_per_page' => -1, 'exclude' => array( $gs ) ) ) as $stray ) { wp_delete_post( $stray->ID, true ); }

// 4. A short menu: the rest is in the foot.
$link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$menu = implode( "\n", array( $link( 'Research', 'research' ), $link( 'People', 'people' ), $link( 'Publications', 'publications' ), $link( 'Join us', 'join-us' ), $link( 'Contact', 'contact' ) ) );
foreach ( get_posts( array( 'post_type' => 'wp_navigation', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
wp_insert_post( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'post_title' => 'Main', 'post_content' => $menu ) );

// Saving a template or part for this theme.
$save = function ( $type, $slug, $title, $content, $area = null ) use ( $theme ) {
	foreach ( get_posts( array( 'post_type' => $type, 'name' => $slug, 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
	$id = wp_insert_post( array( 'post_type' => $type, 'post_status' => 'publish', 'post_name' => $slug, 'post_title' => $title, 'post_content' => wp_slash( $content ) ) );
	wp_set_post_terms( $id, $theme, 'wp_theme' );
	if ( $area ) { wp_set_post_terms( $id, $area, 'wp_template_part_area' ); }
	return $id;
};
$pad = fn( $top, $bottom ) => '"spacing":{"padding":{"top":"var:preset|spacing|' . $top . '","bottom":"var:preset|spacing|' . $bottom . '","left":"var:preset|spacing|30","right":"var:preset|spacing|30"},"margin":{"top":"0","bottom":"0"}}';
$pad_css = fn( $top, $bottom ) => 'margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--' . $top . ');padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--' . $bottom . ');padding-left:var(--wp--preset--spacing--30)';
$ink = '"elements":{"link":{"color":{"text":"var:preset|color|base"}},"heading":{"color":{"text":"var:preset|color|base"}}}';

// 4b. The theme's own header, unchanged but for a name on its menu: with two more menus in the foot,
//     each needs a name of its own.
$header = str_replace( '<!-- wp:navigation {"layout"', '<!-- wp:navigation {"ariaLabel":"Main","layout"', file_get_contents( $theme_dir . '/parts/header.html' ) );
$save( 'wp_template_part', 'header', 'Header', $header, 'header' );

// 5. The foot: the dark navy of the News band, a map of the site in two vertical menus.
$foot_link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, home_url( "/$slug/" ) );
$foot_nav  = fn( $label, $links ) => '<!-- wp:navigation {"textColor":"base","overlayMenu":"never","ariaLabel":"' . $label . '","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"0.75rem"},"typography":{"fontSize":"clamp(1rem, 0.97rem + 0.15vw, 1.0625rem)"}}} -->' . $links . '<!-- /wp:navigation -->';
$label     = fn( $words ) => '<!-- wp:heading {"level":2,"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"700","fontSize":"0.875rem"}},"textColor":"tertiary","fontFamily":"dm-sans"} --><h2 class="wp-block-heading has-tertiary-color has-text-color has-dm-sans-font-family" style="font-size:0.875rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase">' . $words . '</h2><!-- /wp:heading -->';
$footer = '<!-- wp:group {"align":"full","style":{"border":{"top":{"color":"#ffffff33","style":"solid","width":"1px"}},' . $pad( 60, 50 ) . ',' . $ink . '},"backgroundColor":"secondary","textColor":"base","layout":{"type":"constrained","contentSize":"1200px"}} -->
<div class="wp-block-group alignfull has-base-color has-secondary-background-color has-text-color has-background has-link-color" style="border-top-color:#ffffff33;border-top-style:solid;border-top-width:1px;' . $pad_css( 60, 50 ) . '">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"var:preset|spacing|50"}}}} -->
<div class="wp-block-columns">
<!-- wp:column {"width":"44%"} --><div class="wp-block-column" style="flex-basis:44%">
<!-- wp:site-title {"level":0,"style":{"elements":{"link":{"color":{"text":"var:preset|color|base"}}}}} /-->
<!-- wp:paragraph {"style":{"typography":{"lineHeight":"1.6","fontSize":"clamp(1rem, 0.97rem + 0.15vw, 1.0625rem)"}}} --><p style="font-size:clamp(1rem, 0.97rem + 0.15vw, 1.0625rem);line-height:1.6">Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $label( 'The group' ) . '
' . $foot_nav( 'The group', $foot_link( 'Research', 'research' ) . $foot_link( 'People', 'people' ) . $foot_link( 'Principal investigator', 'principal-investigator' ) . $foot_link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $label( 'Visit and join' ) . '
' . $foot_nav( 'Visit and join', $foot_link( 'Equipment and facilities', 'equipment' ) . $foot_link( 'News', 'news' ) . $foot_link( 'Join us', 'join-us' ) . $foot_link( 'Contact', 'contact' ) . $foot_link( 'Using Twenty Twenty-Three well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
$part = $save( 'wp_template_part', 'footer', 'Footer', $footer, 'footer' );

// 6. Every page: its title on a band of the tint, the words below in a 760px column.
$title_band = fn( $inner, $width = '760px' ) => '<!-- wp:group {"align":"full","style":{' . $pad( 60, 50 ) . '},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"' . $width . '"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="' . $pad_css( 60, 50 ) . '">
' . $inner . '
</div>
<!-- /wp:group -->';
$page_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0">
' . $title_band( '<!-- wp:post-title {"level":1} /-->' ) . '
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|60"},"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--60)">
<!-- wp:post-featured-image {"align":"wide","style":{"spacing":{"margin":{"bottom":"var:preset|spacing|40"}}}} /-->
<!-- wp:post-content {"layout":{"type":"constrained"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer"} /-->';
$save( 'wp_template', 'page', 'Pages', $page_tpl );

// 6b. Home: the theme has no title-less page template, so the front page gets its own.
$front_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0">
<!-- wp:post-content {"align":"full","layout":{"type":"constrained"}} /-->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer"} /-->';
$save( 'wp_template', 'front-page', 'Front Page', $front_tpl );

// 6c. News: the catalog already gives the posts page the theme's plain list (index); here it gets the band too.
$index = file_get_contents( $theme_dir . '/templates/index.html' );
preg_match( '/<!-- wp:query .*<!-- \/wp:query -->/s', $index, $q );
$news_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0">
' . $title_band( '<!-- wp:heading {"level":1} --><h1 class="wp-block-heading">News</h1><!-- /wp:heading -->', '1200px' ) . '
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"},"margin":{"top":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)">
' . $q[0] . '
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer"} /-->';
$save( 'wp_template', 'home', 'Blog Home', $news_tpl );

// 7. Home.
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="%3$s" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ), esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) ) );
// A card here is no box at all: a picture with Whisper's rounded corner, a serif title, a line.
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|30"}},"layout":{"type":"default"}} -->
<div class="wp-block-group">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","style":{"border":{"radius":"10px"}}} --><figure class="wp-block-image size-large has-custom-border"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="border-radius:10px;aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"style":{"spacing":{"margin":{"top":"var:preset|spacing|30"}}}} --><h3 class="wp-block-heading" style="margin-top:var(--wp--preset--spacing--30)"><a href="' . home_url( "/$slug/" ) . '">' . $title . ' →</a></h3><!-- /wp:heading -->
<!-- wp:paragraph --><p>' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';

$theme_words = 'Headings are very large here.  Keep the ones on the home page to a word or two.  The opening sentence carries the rest.';
$wash = 'linear-gradient(0deg,rgba(8,18,30,0.9) 0%,rgba(8,18,30,0.82) 55%,rgba(8,18,30,0.55) 85%,rgba(8,18,30,0.35) 100%)';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'field' ) ) . '","id":' . $p['field'] . ',"dimRatio":100,"customGradient":"' . $wash . '","minHeight":80,"minHeightUnit":"vh","contentPosition":"bottom left","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|70","left":"var:preset|spacing|30","right":"var:preset|spacing|30"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"1200px"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-bottom-left is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--60);padding-right:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--70);padding-left:var(--wp--preset--spacing--30);min-height:80vh"><img class="wp-block-cover__image-background wp-image-' . $p['field'] . '" alt="" src="' . esc_url( $url( 'field' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:' . $wash . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'field' ) . $frame( 'scope' ) . $frame( 'bench' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"820px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.14em","fontWeight":"700","fontSize":"0.875rem"}}} --><p style="font-size:0.875rem;font-weight:700;letter-spacing:0.14em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"level":1,"textColor":"base","style":{"typography":{"fontSize":"clamp(3rem, 1.8rem + 5vw, 5.5rem)","lineHeight":"1","fontWeight":"400"},"spacing":{"margin":{"top":"var:preset|spacing|30"}}}} --><h1 class="wp-block-heading has-base-color has-text-color" style="margin-top:var(--wp--preset--spacing--30);font-size:clamp(3rem, 1.8rem + 5vw, 5.5rem);font-weight:400;line-height:1">Example Group</h1><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.25rem, 1.1rem + 0.6vw, 1.5rem)","lineHeight":"1.45"}}} --><p style="font-size:clamp(1.25rem, 1.1rem + 0.6vw, 1.5rem);line-height:1.45">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
<!-- wp:buttons {"style":{"spacing":{"margin":{"top":"var:preset|spacing|40"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--40)">
<!-- wp:button {"backgroundColor":"base","textColor":"secondary"} --><div class="wp-block-button"><a class="wp-block-button__link has-secondary-color has-base-background-color has-text-color has-background wp-element-button" href="' . home_url( '/research/' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"base","className":"is-style-outline","style":{"border":{"color":"#ffffff"}}} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-base-color has-text-color has-border-color wp-element-button" href="' . home_url( '/join-us/' ) . '" style="border-color:#ffffff">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary>Pause the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{' . $pad( 70, 70 ) . '},"layout":{"type":"constrained","contentSize":"820px"}} -->
<div class="wp-block-group alignfull" style="' . $pad_css( 70, 70 ) . '">
<!-- wp:heading --><h2 class="wp-block-heading">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"clamp(1.25rem, 1.1rem + 0.5vw, 1.4375rem)","lineHeight":"1.6"}}} --><p style="font-size:clamp(1.25rem, 1.1rem + 0.5vw, 1.4375rem);line-height:1.6">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{' . $pad( 60, 60 ) . '},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"1200px"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="' . $pad_css( 60, 60 ) . '">
<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"var:preset|spacing|40","top":"var:preset|spacing|50"}}}} --><div class="wp-block-columns">
<!-- wp:column --><div class="wp-block-column">' . $card( 'bench', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'scope', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:separator {"className":"is-style-wide","style":{"spacing":{"margin":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|40"}}}} --><hr class="wp-block-separator has-alpha-channel-opacity is-style-wide" style="margin-top:var(--wp--preset--spacing--50);margin-bottom:var(--wp--preset--spacing--40)"/><!-- /wp:separator -->
<!-- wp:group {"style":{"spacing":{"blockGap":"0.75rem"}},"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.1em","fontWeight":"700","fontSize":"0.875rem"}},"textColor":"primary"} --><p class="has-primary-color has-text-color" style="font-size:0.875rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Twenty Twenty-Three</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{' . $pad( 60, 60 ) . ',' . $ink . '},"backgroundColor":"secondary","textColor":"base","layout":{"type":"constrained","contentSize":"1200px"}} -->
<div class="wp-block-group alignfull has-base-color has-secondary-background-color has-text-color has-background has-link-color" style="' . $pad_css( 60, 60 ) . '">
<!-- wp:group {"layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"center"}} --><div class="wp-block-group">
<!-- wp:heading --><h2 class="wp-block-heading">News</h2><!-- /wp:heading -->
<!-- wp:buttons --><div class="wp-block-buttons"><!-- wp:button {"textColor":"base","className":"is-style-outline","style":{"border":{"color":"#ffffff"}}} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-base-color has-text-color has-border-color wp-element-button" href="' . home_url( '/news/' ) . '" style="border-color:#ffffff">All the news</a></div><!-- /wp:button --></div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false},"style":{"spacing":{"margin":{"top":"var:preset|spacing|40"}}}} --><div class="wp-block-query" style="margin-top:var(--wp--preset--spacing--40)">
<!-- wp:post-template {"style":{"spacing":{"blockGap":"0"}}} -->
<!-- wp:group {"style":{"spacing":{"padding":{"top":"var:preset|spacing|30","bottom":"var:preset|spacing|30"},"blockGap":{"left":"var:preset|spacing|40","top":"0.5rem"}},"border":{"top":{"color":"#ffffff59","style":"solid","width":"1px"}}},"layout":{"type":"flex","flexWrap":"wrap","verticalAlignment":"top"}} -->
<div class="wp-block-group" style="border-top-color:#ffffff59;border-top-style:solid;border-top-width:1px;padding-top:var(--wp--preset--spacing--30);padding-bottom:var(--wp--preset--spacing--30)">
<!-- wp:post-date {"textColor":"tertiary","style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontSize":"0.875rem","fontWeight":"700"},"spacing":{"padding":{"top":"0.6rem"}},"layout":{"selfStretch":"fixed","flexSize":"11rem"}}} /-->
<!-- wp:group {"style":{"spacing":{"blockGap":"0.5rem"},"layout":{"selfStretch":"fill","flexSize":null}},"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:post-title {"level":3,"isLink":true,"textColor":"base","style":{"spacing":{"margin":{"top":"0","bottom":"0"}}}} /-->
<!-- wp:post-excerpt {"excerptLength":28} /-->
</div><!-- /wp:group -->
</div><!-- /wp:group -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
WP_CLI::success( 'after: home ' . $front . ', footer part ' . $part . ', styles ' . $gs );
