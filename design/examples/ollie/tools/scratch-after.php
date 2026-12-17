<?php
// Scratch only: Zoe's "after" for the Ollie example.  Run after load.php (and the people and papers loaders).
// Modeled on design/examples/twentytwentyfive/tools/scratch-after.php.
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
kses_remove_filters();
$theme_dir = get_theme_root() . '/ollie';

// 1. The drift style, as the host would lay it: a must-use plugin.  And, to check the host's correction holds
//    here, the two contact-form rules from platform/mu-plugin/research-web-hosting.php, word for word.
@mkdir( WP_CONTENT_DIR . '/mu-plugins' );
file_put_contents( WP_CONTENT_DIR . '/mu-plugins/drift.php', "<?php\nadd_action( 'init', function () {\n\tregister_block_style( 'core/cover', array( 'name' => 'drift', 'label' => 'Slow drift', 'inline_style' => file_get_contents( WP_CONTENT_DIR . '/ex-data/drift.css' ) ) );\n} );\n" );
file_put_contents( WP_CONTENT_DIR . '/mu-plugins/host-form.php', <<<'PHP'
<?php
// Scratch copy of the host's two contact-form rules (platform/mu-plugin/research-web-hosting.php).
add_action(
	'wp_enqueue_scripts',
	function () {
		if ( getenv( 'NO_HOST_FORM_RULE' ) || isset( $_GET['nohost'] ) ) { return; } // scratch only: to see the form without it
		if ( wp_style_is( 'contact-form-7', 'registered' ) ) {
			wp_add_inline_style( 'contact-form-7', '.wpcf7-form-control:not([type=checkbox]):not([type=radio]):not([type=submit]){max-width:100%;box-sizing:border-box}' );
		}
	},
	20
);
add_filter(
	'wpcf7_form_tag',
	function ( $tag ) {
		if ( ! is_array( $tag ) || ! isset( $tag['basetype'], $tag['options'] ) || 'submit' !== $tag['basetype'] || ! is_array( $tag['options'] ) ) {
			return $tag;
		}
		foreach ( $tag['options'] as $option ) {
			if ( is_string( $option ) && 0 === strpos( $option, 'class:' ) ) {
				return $tag;
			}
		}
		$tag['options'][] = 'class:wp-element-button';
		return $tag;
	}
);
PHP
);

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
	'portrait' => $pic( 'portrait.png', 'Drawing of a head-and-shoulders outline, standing in for a portrait' ),
);
$url = fn( $k, $size = 'full' ) => wp_get_attachment_image_url( $p[ $k ], $size );
$alt = fn( $k ) => esc_attr( get_post_meta( $p[ $k ], '_wp_attachment_image_alt', true ) );
$site = fn( $slug ) => home_url( "/$slug/" );

// 2b. The posts get a writer, as the build gives them ("Whoever wrote it"), so Ollie's post card has a name to print.
$writer = get_user_by( 'login', 'example-writer' );
$writer = $writer ? $writer->ID : wp_insert_user( array( 'user_login' => 'example-writer', 'user_email' => 'example-writer@example.invalid', 'user_pass' => wp_generate_password(), 'role' => 'subscriber', 'display_name' => 'Whoever wrote it' ) );
foreach ( get_posts( array( 'post_type' => 'post', 'posts_per_page' => -1 ) ) as $post ) { wp_update_post( array( 'ID' => $post->ID, 'post_author' => $writer ) ); }

// 3. Global styles.
//    Type: Ollie's own "Preset 6", Fraunces titles over Mona Sans, at weights you can read.
//    Color: Ollie's own "Blue" set, with the school's color in Primary (#2F5D8A) and Tertiary made a tint you can see.
$preset = json_decode( file_get_contents( $theme_dir . '/styles/typography/typography-preset-6.json' ), true );
$palette = json_decode( file_get_contents( $theme_dir . '/styles/colors/blue.json' ), true )['settings']['color']['palette'];
$names = array( 'primary' => 'Primary (the school color)' );
$swap = array( 'primary' => '#2F5D8A', 'primary-accent' => '#DCE7F2', 'primary-alt' => '#B9CDE2', 'tertiary' => '#EEF3F8' );
foreach ( $palette as &$c ) {
	if ( isset( $swap[ $c['slug'] ] ) ) { $c['color'] = $swap[ $c['slug'] ]; }
	if ( isset( $names[ $c['slug'] ] ) ) { $c['name'] = $names[ $c['slug'] ]; }
}
unset( $c );
$quiet = array( 'typography' => array( 'textDecoration' => 'none' ), ':hover' => array( 'typography' => array( 'textDecoration' => 'underline' ) ), ':focus' => array( 'typography' => array( 'textDecoration' => 'underline' ) ) );
$styles = array(
	'typography' => array( 'fontFamily' => 'var:preset|font-family|mona-sans', 'fontSize' => '1.1875rem', 'fontWeight' => '400', 'lineHeight' => '1.6' ),
	'elements' => array(
		'heading' => array( 'typography' => array( 'fontFamily' => 'var:preset|font-family|fraunces', 'fontWeight' => '600', 'lineHeight' => '1.15', 'letterSpacing' => '-0.01em' ) ),
		'button' => array(
			'typography' => array( 'fontFamily' => 'var:preset|font-family|mona-sans', 'fontSize' => '1rem', 'fontWeight' => '500' ),
			// A ring that shows on any band and around any button: white, Ollie's dark, white, 2px each.  Chromium's own
			// is 1px of white on a dark band.  The clear outline is for forced colors, where shadows are dropped.
			':focus-visible' => array( 'outline' => array( 'color' => 'transparent', 'offset' => '2px', 'style' => 'solid', 'width' => '2px' ), 'shadow' => '0 0 0 2px var(--wp--preset--color--base), 0 0 0 4px var(--wp--preset--color--main), 0 0 0 6px var(--wp--preset--color--base)' ),
		),
		// A link's ring is its own color: dark on the light bands, white on the dark ones.
		'link' => array( ':focus-visible' => array( 'outline' => array( 'color' => 'currentColor', 'offset' => '2px', 'style' => 'solid', 'width' => '2px' ) ) ),
	),
	'blocks' => array(
		'core/site-title' => array( 'typography' => array( 'fontFamily' => 'var:preset|font-family|fraunces', 'fontSize' => '1.375rem', 'fontWeight' => '600', 'letterSpacing' => '-0.01em' ) ),
		'core/navigation' => array( 'typography' => array( 'fontSize' => '1rem', 'fontWeight' => '500' ), 'elements' => array( 'link' => $quiet ) ),
		'core/post-title' => array( 'elements' => array( 'link' => $quiet ) ),
		'core/heading' => array( 'elements' => array( 'link' => $quiet ) ),
		// The foot meets the last band with no white seam.
		'core/template-part' => array( 'spacing' => array( 'margin' => array( 'top' => '0' ) ) ),
	),
);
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
$link = fn( $label, $slug ) => sprintf( '<!-- wp:navigation-link {"label":"%s","url":"%s","kind":"custom"} /-->', $label, $site( $slug ) );
$menu = implode( "\n", array( $link( 'Research', 'research' ), $link( 'People', 'people' ), $link( 'Publications', 'publications' ), $link( 'Join us', 'join-us' ), $link( 'Contact', 'contact' ) ) );
foreach ( get_posts( array( 'post_type' => 'wp_navigation', 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
wp_insert_post( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'post_title' => 'Main', 'post_content' => $menu ) );

$put_template = function ( $type, $slug, $title, $content, $area = null ) {
	foreach ( get_posts( array( 'post_type' => $type, 'name' => $slug, 'posts_per_page' => -1, 'post_status' => 'any' ) ) as $old ) { wp_delete_post( $old->ID, true ); }
	$id = wp_insert_post( array( 'post_type' => $type, 'post_status' => 'publish', 'post_name' => $slug, 'post_title' => $title, 'post_content' => wp_slash( $content ) ) );
	wp_set_post_terms( $id, 'ollie', 'wp_theme' );
	if ( $area ) { wp_set_post_terms( $id, $area, 'wp_template_part_area' ); }
	return $id;
};

// 4b. The head: Ollie's own "Header Light" (name left, menu right, a thin rule under), with the menu named,
//     since the foot has two more.  (WCAG 1.3.1)
$header = '<!-- wp:group {"metadata":{"name":"Header"},"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|medium","bottom":"var:preset|spacing|medium","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}},"elements":{"link":{"color":{"text":"var:preset|color|main"}}},"border":{"bottom":{"color":"var:preset|color|border-light","width":"1px"},"top":[],"right":[],"left":[]}},"backgroundColor":"base","layout":{"inherit":true,"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-background-color has-background has-link-color" style="border-bottom-color:var(--wp--preset--color--border-light);border-bottom-width:1px;padding-top:var(--wp--preset--spacing--medium);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--medium);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:group {"align":"wide","layout":{"type":"flex","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide">
<!-- wp:site-title {"level":0} /-->
<!-- wp:navigation {"ariaLabel":"Main","openSubmenusOnClick":true,"icon":"menu","style":{"spacing":{"blockGap":"var:preset|spacing|small"},"layout":{"selfStretch":"fit","flexSize":null}},"fontSize":"small"} /-->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->';
$head = $put_template( 'wp_template_part', 'header', 'Header', $header, 'header' );

// 5. The foot: Ollie's own "Footer Dark" shape (name and a line left, link columns right), as a map of the site.
//    A hairline of Ollie's border-dark between it and the dark News band above.
$foot_nav = fn( $label, $links ) => '<!-- wp:navigation {"ariaLabel":"' . $label . '","overlayMenu":"never","layout":{"type":"flex","orientation":"vertical"},"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"fontSize":"small"} -->' . $links . '<!-- /wp:navigation -->';
$foot_head = fn( $text ) => '<!-- wp:heading {"level":2,"style":{"typography":{"fontWeight":"600","letterSpacing":"0"}},"fontFamily":"mona-sans","fontSize":"small"} --><h2 class="wp-block-heading has-mona-sans-font-family has-small-font-size" style="font-weight:600;letter-spacing:0">' . $text . '</h2><!-- /wp:heading -->';
$footer = '<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"},"margin":{"top":"0px"}},"elements":{"link":{"color":{"text":"var:preset|color|base"}}},"border":{"top":{"color":"var:preset|color|border-dark","width":"1px"}}},"backgroundColor":"main","textColor":"base","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-main-background-color has-text-color has-background has-link-color" style="border-top-color:var(--wp--preset--color--border-dark);border-top-width:1px;margin-top:0px;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|large","left":"var:preset|spacing|x-large"}}}} -->
<div class="wp-block-columns alignwide">
<!-- wp:column {"width":"44%"} --><div class="wp-block-column" style="flex-basis:44%">
<!-- wp:site-title {"level":0} /-->
<!-- wp:paragraph {"textColor":"main-accent","fontSize":"small"} --><p class="has-main-accent-color has-text-color has-small-font-size">Department of Example Studies<br>Room 000, Example Hall<br>Your university</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $foot_head( 'The group' ) . '
' . $foot_nav( 'The group', $link( 'Research', 'research' ) . $link( 'People', 'people' ) . $link( 'Principal investigator', 'principal-investigator' ) . $link( 'Publications', 'publications' ) ) . '
</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">
' . $foot_head( 'Visit and join' ) . '
' . $foot_nav( 'Visit and join', $link( 'Equipment and facilities', 'equipment' ) . $link( 'News', 'news' ) . $link( 'Join us', 'join-us' ) . $link( 'Contact', 'contact' ) . $link( 'Using Ollie well', 'using-this-theme' ) ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->';
$part = $put_template( 'wp_template_part', 'footer', 'Footer', $footer, 'footer' );

// 5b. Every page: its title on a band of Ollie's tertiary tint, the words below in a 760px column.
$title_band = fn( $title_block ) => '<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|x-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"760px"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--x-large);padding-left:var(--wp--preset--spacing--medium)">
' . $title_block . '
</div>
<!-- /wp:group -->';
$page_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header","className":"site-header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0;margin-bottom:0">
' . $title_band( '<!-- wp:post-title {"level":1,"style":{"typography":{"fontSize":"clamp(2.4rem, 5vw, 3.5rem)","lineHeight":"1.1"}}} /-->' ) . '
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|x-large","bottom":"var:preset|spacing|xx-large"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--x-large);padding-bottom:var(--wp--preset--spacing--xx-large)">
<!-- wp:post-featured-image {"style":{"spacing":{"margin":{"bottom":"var:preset|spacing|large"}}}} /-->
<!-- wp:post-content {"align":"full","layout":{"type":"constrained","contentSize":"760px"}} /-->
</div>
<!-- /wp:group -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer","className":"site-footer"} /-->';
$tid = $put_template( 'wp_template', 'page', 'Pages', $page_tpl );

// 5c. News, the posts page: Ollie draws it with no title at all.  A title on the tint, then Ollie's own
//     grid of cards on the same tint, made full width so the tint runs edge to edge.
$news_tpl = '<!-- wp:template-part {"slug":"header","tagName":"header","className":"site-header"} /-->

<!-- wp:group {"tagName":"main","style":{"spacing":{"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained"}} -->
<main class="wp-block-group" style="margin-top:0;margin-bottom:0">
<!-- wp:query {"query":{"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","author":"","search":"","exclude":[],"sticky":"","inherit":true,"taxQuery":null,"parents":[]},"align":"full","layout":{"type":"default"}} -->
<div class="wp-block-query alignfull">
<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"},"blockGap":"var:preset|spacing|large","margin":{"top":"0","bottom":"0"}}},"backgroundColor":"tertiary","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:heading {"level":1,"align":"wide","style":{"typography":{"fontSize":"clamp(2.4rem, 5vw, 3.5rem)","lineHeight":"1.1"}}} --><h1 class="wp-block-heading alignwide" style="font-size:clamp(2.4rem, 5vw, 3.5rem);line-height:1.1">News</h1><!-- /wp:heading -->
<!-- wp:post-template {"align":"wide","style":{"spacing":{"blockGap":"var:preset|spacing|large"}},"layout":{"type":"grid","columnCount":2}} -->
<!-- wp:pattern {"slug":"ollie/blog-post-card"} /-->
<!-- /wp:post-template -->
<!-- wp:group {"align":"wide","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignwide">
<!-- wp:query-pagination {"align":"wide","layout":{"type":"flex","justifyContent":"space-between"}} -->
<!-- wp:query-pagination-previous /-->
<!-- wp:query-pagination-next /-->
<!-- /wp:query-pagination -->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:query -->
</main>
<!-- /wp:group -->

<!-- wp:template-part {"slug":"footer","tagName":"footer","className":"site-footer"} /-->';
$hid = $put_template( 'wp_template', 'home', 'Blog Home', $news_tpl );

// 6. Home.
// The hero's pictures are decoration: the words over them carry the meaning, so alt="".  (WCAG 1.1.1)
$frame = fn( $k ) => sprintf( '<!-- wp:image {"id":%1$d,"sizeSlug":"full","linkDestination":"none"} --><figure class="wp-block-image size-full"><img src="%2$s" alt="" class="wp-image-%1$d"/></figure><!-- /wp:image -->', $p[ $k ], esc_url( $url( $k ) ) );
// Ollie's card: white, 5px corners, the picture inset with its own corners, padding all round.
$card = fn( $k, $title, $slug, $line ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small","padding":{"top":"var:preset|spacing|medium","right":"var:preset|spacing|medium","bottom":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}},"border":{"radius":"5px"},"dimensions":{"minHeight":"100%"}},"backgroundColor":"base","layout":{"type":"default"}} -->
<div class="wp-block-group has-base-background-color has-background" style="border-radius:5px;min-height:100%;padding-top:var(--wp--preset--spacing--medium);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--medium);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:image {"id":' . $p[ $k ] . ',"aspectRatio":"4/3","scale":"cover","sizeSlug":"large","linkDestination":"none","style":{"border":{"radius":"5px"},"spacing":{"margin":{"bottom":"var:preset|spacing|small"}}}} --><figure class="wp-block-image size-large has-custom-border" style="margin-bottom:var(--wp--preset--spacing--small)"><img src="' . esc_url( $url( $k, 'large' ) ) . '" alt="" class="wp-image-' . $p[ $k ] . '" style="border-radius:5px;aspect-ratio:4/3;object-fit:cover"/></figure><!-- /wp:image -->
<!-- wp:heading {"level":3,"fontSize":"medium"} --><h3 class="wp-block-heading has-medium-font-size"><a href="' . $site( $slug ) . '">' . $title . ' →</a></h3><!-- /wp:heading -->
<!-- wp:paragraph --><p>' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';
// Ollie's "Numbers": three large figures on a band of the school's color.  Each is true of this example site.
$number = fn( $figure, $label, $line ) => '<!-- wp:column {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}}} --><div class="wp-block-column">
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontWeight":"600","lineHeight":"1"}},"fontFamily":"fraunces","fontSize":"xx-large"} --><p class="has-text-align-center has-fraunces-font-family has-xx-large-font-size" style="font-weight:600;line-height:1">' . $figure . '</p><!-- /wp:paragraph -->
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontWeight":"600"}},"fontSize":"medium"} --><p class="has-text-align-center has-medium-font-size" style="font-weight:600">' . $label . '</p><!-- /wp:paragraph -->
<!-- wp:paragraph {"align":"center","textColor":"primary-accent","fontSize":"small"} --><p class="has-text-align-center has-primary-accent-color has-text-color has-small-font-size">' . $line . '</p><!-- /wp:paragraph -->
</div><!-- /wp:column -->';

$theme_words = '<strong>Numbers</strong> puts three large figures on a colored band.  It\'s a good second thing on a home page, after the opening sentence.  Choose numbers you\'ll keep current, or leave it out.';
$gradient = 'radial-gradient(ellipse 75% 70% at 50% 50%,rgba(16,19,24,0.80) 0%,rgba(16,19,24,0.66) 60%,rgba(16,19,24,0.50) 100%)';
$home = '<!-- wp:cover {"url":"' . esc_url( $url( 'scope' ) ) . '","id":' . $p['scope'] . ',"dimRatio":100,"customGradient":"' . $gradient . '","minHeight":80,"minHeightUnit":"vh","align":"full","className":"is-style-drift","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","left":"var:preset|spacing|medium","right":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"}}},"layout":{"type":"constrained","contentSize":"900px"}} -->
<div class="wp-block-cover alignfull is-style-drift" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium);min-height:80vh"><img class="wp-block-cover__image-background wp-image-' . $p['scope'] . '" alt="" src="' . esc_url( $url( 'scope' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:' . $gradient . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames">' . $frame( 'scope' ) . $frame( 'bench' ) . $frame( 'field' ) . '</figure><!-- /wp:gallery -->
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained","contentSize":"760px"}} --><div class="wp-block-group">
<!-- wp:paragraph {"align":"center","style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.12em","fontWeight":"500"}},"fontSize":"small"} --><p class="has-text-align-center has-small-font-size" style="font-weight:500;letter-spacing:0.12em;text-transform:uppercase">Department of Example Studies</p><!-- /wp:paragraph -->
<!-- wp:heading {"textAlign":"center","level":1,"style":{"typography":{"fontSize":"clamp(3rem, 7vw, 5.5rem)","lineHeight":"1"}}} --><h1 class="wp-block-heading has-text-align-center" style="font-size:clamp(3rem, 7vw, 5.5rem);line-height:1">Example Group</h1><!-- /wp:heading -->
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontSize":"clamp(1.2rem, 2vw, 1.5rem)","lineHeight":"1.45"}}} --><p class="has-text-align-center" style="font-size:clamp(1.2rem, 2vw, 1.5rem);line-height:1.45">One sentence on what your group studies, in words a neighbor would follow.</p><!-- /wp:paragraph -->
<!-- wp:buttons {"layout":{"type":"flex","justifyContent":"center"},"style":{"spacing":{"blockGap":"var:preset|spacing|small","margin":{"top":"var:preset|spacing|medium"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--medium)">
<!-- wp:button {"className":"is-style-button-light"} --><div class="wp-block-button is-style-button-light"><a class="wp-block-button__link wp-element-button" href="' . $site( 'research' ) . '">Our research</a></div><!-- /wp:button -->
<!-- wp:button {"textColor":"base","borderColor":"base","style":{"border":{"width":"2px"},"color":{"background":"#00000000"}}} --><div class="wp-block-button"><a class="wp-block-button__link has-base-color has-text-color has-background has-border-color has-base-border-color wp-element-button" href="' . $site( 'join-us' ) . '" style="border-width:2px;background-color:#00000000">Join us</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary><span class="drift-say-moving">Pause</span><span class="drift-say-still">Play</span> the moving pictures</summary><!-- wp:paragraph --><p>Paused.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","left":"var:preset|spacing|medium","right":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"},"blockGap":"var:preset|spacing|medium"}},"layout":{"type":"constrained","contentSize":"760px"}} -->
<div class="wp-block-group alignfull" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:heading {"textAlign":"center","fontSize":"x-large"} --><h2 class="wp-block-heading has-text-align-center has-x-large-font-size">Why it matters</h2><!-- /wp:heading -->
<!-- wp:paragraph {"style":{"typography":{"fontSize":"1.375rem","lineHeight":"1.55"}}} --><p style="font-size:1.375rem;line-height:1.55">This is the paragraph under it: why the work matters, and what changes if it succeeds.  Two or three sentences.  A visitor who reads only this far should know whether they\'re in the right place.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|x-large","bottom":"var:preset|spacing|x-large","left":"var:preset|spacing|medium","right":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"}}},"backgroundColor":"primary","textColor":"base","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-primary-background-color has-text-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--x-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--x-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|large","left":"var:preset|spacing|x-large"}}}} --><div class="wp-block-columns alignwide">
' . $number( '12', 'People in the group', 'Counted from the People page, so the two never disagree.' ) . '
' . $number( '13', 'Papers since 2023', 'From the Publications page, the same way.' ) . '
' . $number( '4', 'Alumni', 'Where they went is the best thing you can tell a student.' ) . '
</div><!-- /wp:columns -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","left":"var:preset|spacing|medium","right":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"},"blockGap":"var:preset|spacing|large"}},"backgroundColor":"tertiary","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:heading {"textAlign":"center","fontSize":"x-large"} --><h2 class="wp-block-heading has-text-align-center has-x-large-font-size">Where to go next</h2><!-- /wp:heading -->
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}}}} --><div class="wp-block-columns alignwide">
<!-- wp:column --><div class="wp-block-column">' . $card( 'field', 'Research', 'research', 'What you work on, in plain words.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'meeting', 'People', 'people', 'Who does the work, with a face each.' ) . '</div><!-- /wp:column -->
<!-- wp:column --><div class="wp-block-column">' . $card( 'bench', 'Join us', 'join-us', 'Whether you\'re taking people, and how to ask.' ) . '</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"align":"wide","style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group alignwide">
<!-- wp:paragraph {"style":{"typography":{"textTransform":"uppercase","letterSpacing":"0.08em","fontWeight":"600"}},"textColor":"secondary","fontSize":"x-small"} --><p class="has-secondary-color has-text-color has-x-small-font-size" style="font-weight:600;letter-spacing:0.08em;text-transform:uppercase">About this example</p><!-- /wp:paragraph -->
<!-- wp:details --><details class="wp-block-details"><summary>Laying it out in Ollie</summary><!-- wp:paragraph --><p>' . $theme_words . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>A visitor reads the date on the newest news before anything else.</strong>  If it\'s a year old, they assume the group is gone.  Add one post a month, even a small one, or take the news off the front page.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Read the opening sentence again every autumn.</strong>  Groups drift, and this sentence is the one that has to keep up.</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|xx-large","bottom":"var:preset|spacing|xx-large","left":"var:preset|spacing|medium","right":"var:preset|spacing|medium"},"margin":{"top":"0","bottom":"0"},"blockGap":"var:preset|spacing|large"},"elements":{"link":{"color":{"text":"var:preset|color|base"}}}},"backgroundColor":"main","textColor":"base","layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-main-background-color has-text-color has-background has-link-color" style="margin-top:0;margin-bottom:0;padding-top:var(--wp--preset--spacing--xx-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:group {"align":"wide","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between","verticalAlignment":"bottom"}} --><div class="wp-block-group alignwide">
<!-- wp:heading {"fontSize":"x-large"} --><h2 class="wp-block-heading has-x-large-font-size">News</h2><!-- /wp:heading -->
<!-- wp:paragraph --><p><a href="' . $site( 'news' ) . '">All the news →</a></p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:query {"queryId":1,"query":{"perPage":3,"pages":0,"offset":0,"postType":"post","order":"desc","orderBy":"date","inherit":false},"align":"wide"} --><div class="wp-block-query alignwide">
<!-- wp:post-template {"layout":{"type":"grid","columnCount":3},"style":{"spacing":{"blockGap":"var:preset|spacing|medium"}}} -->
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small","padding":{"top":"var:preset|spacing|medium","right":"var:preset|spacing|medium","bottom":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}},"border":{"radius":"5px"},"dimensions":{"minHeight":"100%"}},"backgroundColor":"primary-alt-accent","layout":{"type":"default"}} -->
<div class="wp-block-group has-primary-alt-accent-background-color has-background" style="border-radius:5px;min-height:100%;padding-top:var(--wp--preset--spacing--medium);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--medium);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:post-date {"textColor":"main-accent","fontSize":"small"} /-->
<!-- wp:post-title {"level":3,"isLink":true,"style":{"typography":{"lineHeight":"1.25"}},"fontSize":"medium"} /-->
<!-- wp:post-excerpt {"moreText":"","excerptLength":24,"textColor":"main-accent","fontSize":"small"} /-->
</div><!-- /wp:group -->
<!-- /wp:post-template --></div><!-- /wp:query -->
</div><!-- /wp:group -->';

$front = (int) get_option( 'page_on_front' );
wp_update_post( array( 'ID' => $front, 'post_content' => wp_slash( $home ) ) );
update_post_meta( $front, '_wp_page_template', 'page-no-title' );

// 7. Contact: Ollie's own "Contact Details" (words and buttons beside a dark card), with the building and room
//    in the card and no phone or address a machine could collect.  The form below it.
$entry = fn( $label, $value ) => '<!-- wp:separator {"className":"is-style-separator-thin","backgroundColor":"border-dark"} --><hr class="wp-block-separator has-text-color has-border-dark-color has-alpha-channel-opacity has-border-dark-background-color has-background is-style-separator-thin"/><!-- /wp:separator -->
<!-- wp:group {"style":{"spacing":{"blockGap":"0"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
<!-- wp:paragraph {"textColor":"main-accent","fontSize":"small"} --><p class="has-main-accent-color has-text-color has-small-font-size">' . $label . '</p><!-- /wp:paragraph -->
<!-- wp:paragraph {"textColor":"base"} --><p class="has-base-color has-text-color">' . $value . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';
$contact = '<!-- wp:group {"metadata":{"name":"Contact Details"},"align":"full","style":{"spacing":{"margin":{"top":"0px","bottom":"var:preset|spacing|large"},"padding":{"top":"0","bottom":"var:preset|spacing|x-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0px;margin-bottom:var(--wp--preset--spacing--large);padding-top:0;padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--x-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:columns {"verticalAlignment":"center","align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|large","left":"var:preset|spacing|x-large"},"margin":{"top":"0px","bottom":"0px"}}}} -->
<div class="wp-block-columns alignwide are-vertically-aligned-center" style="margin-top:0px;margin-bottom:0px">
<!-- wp:column {"verticalAlignment":"center"} --><div class="wp-block-column is-vertically-aligned-center">
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"fontStyle":"normal","fontWeight":"500"}},"textColor":"primary","fontSize":"small"} --><p class="has-primary-color has-text-color has-small-font-size" style="font-style:normal;font-weight:500">Write, or come and find us</p><!-- /wp:paragraph -->
<!-- wp:paragraph {"fontSize":"medium"} --><p class="has-medium-font-size">How to reach the group, without putting an address where machines can collect it.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:buttons {"style":{"spacing":{"blockGap":"var:preset|spacing|small","margin":{"top":"var:preset|spacing|medium"}}}} --><div class="wp-block-buttons" style="margin-top:var(--wp--preset--spacing--medium)">
<!-- wp:button --><div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="#write">Write to us</a></div><!-- /wp:button -->
<!-- wp:button {"className":"is-style-secondary-button"} --><div class="wp-block-button is-style-secondary-button"><a class="wp-block-button__link wp-element-button" href="' . $site( 'join-us' ) . '">Joining the group</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:column -->
<!-- wp:column {"verticalAlignment":"center","style":{"spacing":{"blockGap":"var:preset|spacing|medium","padding":{"top":"var:preset|spacing|large","bottom":"var:preset|spacing|large","left":"var:preset|spacing|large","right":"var:preset|spacing|large"}},"border":{"radius":"5px"}},"backgroundColor":"main","textColor":"base"} -->
<div class="wp-block-column is-vertically-aligned-center has-base-color has-main-background-color has-text-color has-background" style="border-radius:5px;padding-top:var(--wp--preset--spacing--large);padding-right:var(--wp--preset--spacing--large);padding-bottom:var(--wp--preset--spacing--large);padding-left:var(--wp--preset--spacing--large)">
<!-- wp:heading {"textColor":"base","fontSize":"medium"} --><h2 class="wp-block-heading has-base-color has-text-color has-medium-font-size">Where to find us</h2><!-- /wp:heading -->
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
' . $entry( 'On foot', 'The building and room: Room 000, Example Hall' ) . '
' . $entry( 'Deliveries', 'The shipping address, if it\'s different' ) . '
' . $entry( 'After hours', 'Which entrance is open, if a visitor will need it' ) . '
</div><!-- /wp:group -->
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
</div><!-- /wp:group -->

<!-- wp:heading {"anchor":"write"} --><h2 class="wp-block-heading" id="write">Write to us</h2><!-- /wp:heading -->

<!-- wp:paragraph --><p>[contact-form-7 title="Contact form 1"]</p><!-- /wp:paragraph -->

<!-- wp:paragraph --><p>Messages sent through the form above are kept under Messages in the dashboard.  The writer\'s address and browser are not kept with them.</p><!-- /wp:paragraph -->

<!-- wp:heading --><h2 class="wp-block-heading">Laying it out in Ollie</h2><!-- /wp:heading -->

<!-- wp:paragraph --><p>Start from <strong>Contact Details</strong>: a sentence and buttons beside a dark card.  Put the building and room in the card, and leave the phone line out unless someone answers it.</p><!-- /wp:paragraph -->

<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>Read the messages at least once a week.</strong>  A form nobody reads is worse than no form.</p><!-- /wp:paragraph --><!-- wp:paragraph --><p><strong>Change the room when you move,</strong> the same day.</p><!-- /wp:paragraph --></details><!-- /wp:details -->';
$contact_id = get_page_by_path( 'contact' )->ID;
wp_update_post( array( 'ID' => $contact_id, 'post_content' => wp_slash( $contact ) ) );

// 8. Join us: Ollie's own "FAQ" (two columns of questions and a "Still have questions?" bar pointed at Contact),
//    and its "Team Members" as a small "who to ask", with Labmates' outline where its stock photographs were.
$faq = fn( $q, $a ) => '<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
<!-- wp:heading {"level":3,"fontSize":"medium"} --><h3 class="wp-block-heading has-medium-font-size">' . $q . '</h3><!-- /wp:heading -->
<!-- wp:paragraph --><p>' . $a . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->';
$member = fn( $name, $role ) => '<!-- wp:cover {"url":"' . esc_url( $url( 'portrait', 'large' ) ) . '","id":' . $p['portrait'] . ',"dimRatio":100,"customGradient":"linear-gradient(180deg,rgba(23,26,31,0) 48%,rgba(23,26,31,0.92) 74%)","minHeight":420,"contentPosition":"bottom center","isDark":false,"className":"is-style-rounded-cover","style":{"spacing":{"padding":{"bottom":"var:preset|spacing|medium"}},"border":{"radius":"5px"}}} -->
<div class="wp-block-cover is-light has-custom-content-position is-position-bottom-center is-style-rounded-cover" style="border-radius:5px;padding-bottom:var(--wp--preset--spacing--medium);min-height:420px"><img class="wp-block-cover__image-background wp-image-' . $p['portrait'] . '" alt="" src="' . esc_url( $url( 'portrait', 'large' ) ) . '" data-object-fit="cover"/><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim wp-block-cover__gradient-background has-background-gradient" style="background:linear-gradient(180deg,rgba(23,26,31,0) 48%,rgba(23,26,31,0.92) 74%)"></span><div class="wp-block-cover__inner-container">
<!-- wp:group {"style":{"spacing":{"blockGap":"5px"}},"layout":{"type":"flex","orientation":"vertical","justifyContent":"center"}} --><div class="wp-block-group">
<!-- wp:heading {"textAlign":"center","level":3,"textColor":"base","fontSize":"medium"} --><h3 class="wp-block-heading has-text-align-center has-base-color has-text-color has-medium-font-size">' . $name . '</h3><!-- /wp:heading -->
<!-- wp:paragraph {"align":"center","textColor":"tertiary","fontSize":"small"} --><p class="has-text-align-center has-tertiary-color has-text-color has-small-font-size">' . $role . '</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
</div></div>
<!-- /wp:cover -->';
$join = '<!-- wp:paragraph {"fontSize":"x-large"} --><p class="has-x-large-font-size">Say plainly whether you are taking people right now.</p><!-- /wp:paragraph -->

<!-- wp:group {"metadata":{"name":"Frequently Asked"},"align":"full","style":{"spacing":{"margin":{"top":"0px"},"padding":{"top":"var:preset|spacing|x-large","bottom":"var:preset|spacing|xx-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"},"blockGap":"var:preset|spacing|x-large"}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull" style="margin-top:0px;padding-top:var(--wp--preset--spacing--x-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--xx-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontStyle":"normal","fontWeight":"500"}},"textColor":"primary","fontSize":"small"} --><p class="has-text-align-center has-primary-color has-text-color has-small-font-size" style="font-style:normal;font-weight:500">Frequently asked</p><!-- /wp:paragraph -->
<!-- wp:heading {"textAlign":"center"} --><h2 class="wp-block-heading has-text-align-center">Who can join, and how</h2><!-- /wp:heading -->
<!-- wp:paragraph {"align":"center"} --><p class="has-text-align-center">"We are not taking new students this year" is a kindness.  It saves someone writing a letter that nobody will answer.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:columns {"align":"wide","style":{"spacing":{"blockGap":{"top":"var:preset|spacing|large","left":"var:preset|spacing|large"}}}} --><div class="wp-block-columns alignwide">
<!-- wp:column {"style":{"spacing":{"blockGap":"var:preset|spacing|large"}}} --><div class="wp-block-column">
' . $faq( 'Prospective graduate students', 'Say what you look for, how admission to your program works, and when to get in touch.  Admission usually goes through the department, not the group, so link to its page.  Ask applicants to mention a paper of yours they have read.  It filters out the form letters.' ) . '
' . $faq( 'Undergraduates', 'Say how an undergraduate should approach you, and when: a term ahead, at the start of the year, or any time.  If you take summer students, say where they apply and the date applications close.' ) . '
</div><!-- /wp:column -->
<!-- wp:column {"style":{"spacing":{"blockGap":"var:preset|spacing|large"}}} --><div class="wp-block-column">
' . $faq( 'Postdoctoral researchers', 'Say whether you have funded positions or only support applications for fellowships.  If it\'s the second, name the fellowships people have come with before.' ) . '
</div><!-- /wp:column -->
</div><!-- /wp:columns -->
<!-- wp:group {"align":"wide","style":{"spacing":{"padding":{"top":"var:preset|spacing|medium","right":"var:preset|spacing|medium","bottom":"var:preset|spacing|medium","left":"var:preset|spacing|medium"}},"border":{"radius":"5px"}},"backgroundColor":"tertiary","layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between"}} -->
<div class="wp-block-group alignwide has-tertiary-background-color has-background" style="border-radius:5px;padding-top:var(--wp--preset--spacing--medium);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--medium);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:group {"style":{"spacing":{"blockGap":"5px"}},"layout":{"type":"flex","orientation":"vertical"}} --><div class="wp-block-group">
<!-- wp:paragraph {"style":{"typography":{"fontStyle":"normal","fontWeight":"600"}},"fontSize":"medium"} --><p class="has-medium-font-size" style="font-style:normal;font-weight:600">Still have questions?</p><!-- /wp:paragraph -->
<!-- wp:paragraph --><p>Write through the Contact page, and say which of these you are.</p><!-- /wp:paragraph -->
</div><!-- /wp:group -->
<!-- wp:buttons --><div class="wp-block-buttons"><!-- wp:button --><div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="' . $site( 'contact' ) . '">Contact →</a></div><!-- /wp:button --></div><!-- /wp:buttons -->
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:group {"metadata":{"name":"Team Members"},"align":"full","style":{"spacing":{"margin":{"top":"0px","bottom":"var:preset|spacing|large"},"padding":{"top":"var:preset|spacing|x-large","bottom":"var:preset|spacing|x-large","right":"var:preset|spacing|medium","left":"var:preset|spacing|medium"},"blockGap":"var:preset|spacing|large"}},"backgroundColor":"tertiary","layout":{"type":"constrained","contentSize":"760px"}} -->
<div class="wp-block-group alignfull has-tertiary-background-color has-background" style="margin-top:0px;margin-bottom:var(--wp--preset--spacing--large);padding-top:var(--wp--preset--spacing--x-large);padding-right:var(--wp--preset--spacing--medium);padding-bottom:var(--wp--preset--spacing--x-large);padding-left:var(--wp--preset--spacing--medium)">
<!-- wp:group {"style":{"spacing":{"blockGap":"var:preset|spacing|small"}},"layout":{"type":"constrained"}} --><div class="wp-block-group">
<!-- wp:paragraph {"align":"center","style":{"typography":{"fontStyle":"normal","fontWeight":"500"}},"textColor":"primary","fontSize":"small"} --><p class="has-text-align-center has-primary-color has-text-color has-small-font-size" style="font-style:normal;font-weight:500">Who to ask</p><!-- /wp:paragraph -->
<!-- wp:heading {"textAlign":"center"} --><h2 class="wp-block-heading has-text-align-center">Two people answer most questions</h2><!-- /wp:heading -->
</div><!-- /wp:group -->
<!-- wp:group {"layout":{"type":"grid","minimumColumnWidth":"15rem"}} --><div class="wp-block-group">
' . $member( 'Principal investigator', 'Graduate students and postdocs' ) . '
' . $member( 'Lab manager', 'Undergraduates and visits' ) . '
</div><!-- /wp:group -->
</div><!-- /wp:group -->

<!-- wp:heading --><h2 class="wp-block-heading">Laying it out in Ollie</h2><!-- /wp:heading -->

<!-- wp:paragraph --><p><strong>FAQ</strong> gives two columns of questions and a "Still have questions?" bar at the foot.  Point that bar at Contact.  <strong>Image and Numbered Features</strong> sets out the steps to apply.</p><!-- /wp:paragraph -->

<!-- wp:details --><details class="wp-block-details"><summary>Keeping it true</summary><!-- wp:paragraph --><p><strong>Change the first line the day the answer changes.</strong>  This is the page most likely to be wrong in a way that costs someone a year.</p><!-- /wp:paragraph --></details><!-- /wp:details -->';
$join_id = get_page_by_path( 'join-us' )->ID;
wp_update_post( array( 'ID' => $join_id, 'post_content' => wp_slash( $join ) ) );

WP_CLI::success( "after: home $front, header part $head, contact $contact_id, join us $join_id, footer part $part, page template $tid, news template $hid, styles $gs" );
