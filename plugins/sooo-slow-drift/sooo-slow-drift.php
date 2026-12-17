<?php
/**
 * Plugin Name:       Slow drift
 * Description:       A Cover block style for a home page's hero: up to three pictures that zoom slowly and fade into each other, with a Pause anyone can press.  No script.
 * Version:           0.1.0
 * Requires at least: 6.5
 * Requires PHP:      7.4
 * Author:            A Site of One's Own
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       sooo-slow-drift
 * Update URI:        false
 *
 * Update URI is false on purpose: this plugin is installed from our own copy,
 * and WordPress must never offer a WordPress.org plugin of a similar name as
 * its "update".
 *
 * @package sooo-slow-drift
 */

defined( 'ABSPATH' ) || exit;

define( 'SOOO_SLOW_DRIFT_VERSION', '0.1.0' );

/**
 * Offer "Slow drift" in a Cover block's Styles panel, and load its stylesheet
 * only on pages that have a Cover block, in the editor and on the site.
 *
 * The stylesheet goes through wp_enqueue_block_style() rather than the block
 * style's own style_handle, which loads in the editor but not on the site.
 */
function sooo_slow_drift_register() {
	register_block_style(
		'core/cover',
		array(
			'name'  => 'drift',
			'label' => __( 'Slow drift', 'sooo-slow-drift' ),
		)
	);

	wp_enqueue_block_style(
		'core/cover',
		array(
			'handle' => 'sooo-slow-drift',
			'src'    => plugins_url( 'drift.css', __FILE__ ),
			'path'   => plugin_dir_path( __FILE__ ) . 'drift.css',
			'ver'    => SOOO_SLOW_DRIFT_VERSION,
		)
	);

	register_block_pattern(
		'sooo-slow-drift/hero',
		array(
			'title'       => __( 'Hero with slow drift', 'sooo-slow-drift' ),
			'description' => __( 'A full-width hero for a home page.  Add one to three wide pictures to its gallery; they zoom slowly and fade into each other.', 'sooo-slow-drift' ),
			'categories'  => array( 'banner' ),
			'keywords'    => array( 'hero', 'cover', 'slideshow', 'ken burns' ),
			'blockTypes'  => array( 'core/cover' ),
			'content'     => sooo_slow_drift_pattern(),
		)
	);
}
add_action( 'init', 'sooo_slow_drift_register' );

/**
 * The hero pattern: a Cover with this style, an empty gallery for the site's
 * own pictures ("your picture here"), the group's name and sentence, two
 * buttons, and the Pause.  Every word is escaped and translatable.
 *
 * @return string Block markup.
 */
function sooo_slow_drift_pattern() {
	$wash = 'linear-gradient(90deg,rgba(10,16,24,0.82) 0%,rgba(10,16,24,0.55) 45%,rgba(10,16,24,0.12) 100%)';

	return '<!-- wp:cover {"dimRatio":100,"customGradient":"' . $wash . '","minHeight":82,"minHeightUnit":"vh","contentPosition":"center left","align":"full","className":"is-style-drift","layout":{"type":"constrained"}} -->
<div class="wp-block-cover alignfull has-custom-content-position is-position-center-left is-style-drift" style="min-height:82vh"><span aria-hidden="true" class="wp-block-cover__background has-background-dim-100 has-background-dim has-background-gradient" style="background:' . $wash . '"></span><div class="wp-block-cover__inner-container">
<!-- wp:gallery {"linkTo":"none","className":"drift-frames"} --><figure class="wp-block-gallery has-nested-images columns-default is-cropped drift-frames"></figure><!-- /wp:gallery -->
<!-- wp:group {"layout":{"type":"constrained","contentSize":"760px","justifyContent":"left"}} --><div class="wp-block-group">
<!-- wp:heading {"level":1} --><h1 class="wp-block-heading">' . esc_html__( 'Your group\'s name', 'sooo-slow-drift' ) . '</h1><!-- /wp:heading -->
<!-- wp:paragraph {"fontSize":"large"} --><p class="has-large-font-size">' . esc_html__( 'One sentence on what you study, in words a neighbor would follow.', 'sooo-slow-drift' ) . '</p><!-- /wp:paragraph -->
<!-- wp:buttons --><div class="wp-block-buttons">
<!-- wp:button --><div class="wp-block-button"><a class="wp-block-button__link wp-element-button">' . esc_html__( 'Our research', 'sooo-slow-drift' ) . '</a></div><!-- /wp:button -->
<!-- wp:button {"className":"is-style-outline"} --><div class="wp-block-button is-style-outline"><a class="wp-block-button__link wp-element-button">' . esc_html__( 'Join us', 'sooo-slow-drift' ) . '</a></div><!-- /wp:button -->
</div><!-- /wp:buttons -->
</div><!-- /wp:group -->
<!-- wp:details {"className":"drift-still"} --><details class="wp-block-details drift-still"><summary><span class="drift-say-moving">' . esc_html__( 'Pause the moving pictures', 'sooo-slow-drift' ) . '</span><span class="drift-say-still">' . esc_html__( 'Play the moving pictures', 'sooo-slow-drift' ) . '</span></summary><!-- wp:paragraph --><p>' . esc_html__( 'Paused.', 'sooo-slow-drift' ) . '</p><!-- /wp:paragraph --></details><!-- /wp:details -->
</div></div>
<!-- /wp:cover -->';
}
