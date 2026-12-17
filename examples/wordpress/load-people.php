<?php
/**
 * Loads the examples' stand-in people into Labmates, on a throwaway site.
 *
 *     wp eval-file load-people.php PEOPLE_JSON PICTURES_DIR
 *
 * PEOPLE_JSON is people.json beside this file.  PICTURES_DIR is the host's
 * folder of example pictures; a person with "photo": true gets their own copy
 * of portrait.png from it, and one with false gets none, so the theme's
 * initials are seen too.
 *
 * Nobody here is a person.  Labmates has no kind of record for a stand-in:
 * its records say how a real person agreed.  So each stand-in carries the
 * form's own record ("agreed, in person", by no user, today), which is what
 * lets the page draw them, and every person and picture this makes is marked
 * _sooo_stand_in.  That mark is how a second run finds and replaces them, and
 * how anyone reading the site's data can tell them from people.
 *
 * It refuses a site holding any Labmates person it did not make: it is for
 * the examples' throwaway site, never a group's.  Safe to run twice.
 *
 * License: GPL-2.0-or-later, as code that runs inside WordPress.
 *
 * @package SoOO
 */

defined( 'ABSPATH' ) || exit;

require_once ABSPATH . 'wp-admin/includes/image.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';

/**
 * Stops with a reason.
 *
 * @param string $why What is wrong.
 */
function sooo_load_people_fail( $why ) {
	WP_CLI::error( 'load-people: ' . $why );
}

/**
 * Loads the stand-ins.
 *
 * @param string[] $args PEOPLE_JSON and PICTURES_DIR.
 */
function sooo_load_people( $args ) {
	if ( 2 !== count( $args ) ) {
		sooo_load_people_fail( 'usage: wp eval-file load-people.php PEOPLE_JSON PICTURES_DIR' );
	}
	list( $json, $pictures ) = $args;
	if ( ! function_exists( 'labmates_redraw_copies' ) ) {
		sooo_load_people_fail( 'Labmates is not active on this site.' );
	}
	$data = is_file( $json ) ? wp_json_file_decode( $json, array( 'associative' => true ) ) : null;
	if ( ! is_array( $data ) || ! isset( $data['people'] ) || ! is_array( $data['people'] ) ) {
		sooo_load_people_fail( "$json is not the examples' people.json." );
	}
	$portrait = rtrim( $pictures, '/' ) . '/portrait.png';
	$wanted   = array_filter( array_column( $data['people'], 'photo' ) );
	if ( $wanted && ( ! is_file( $portrait ) || is_link( $portrait ) ) ) {
		sooo_load_people_fail( "$portrait is missing, or a link." );
	}

	// Never a group's site: every person here must be one of ours.
	$people = get_posts(
		array(
			'post_type'      => 'labmates_person',
			'post_status'    => 'any',
			'posts_per_page' => -1,
			'fields'         => 'ids',
		)
	);
	$real = array_filter( $people, static fn( $id ) => ! get_post_meta( $id, '_sooo_stand_in', true ) );
	if ( $real ) {
		sooo_load_people_fail( count( $real ) . ' person(s) here were not made by this loader.  It is for the examples\' throwaway site only.' );
	}

	// A second run replaces the first: its people, then its pictures.
	foreach ( $people as $id ) {
		wp_delete_post( $id, true );
	}
	foreach ( get_posts(
		array(
			'post_type'      => 'attachment',
			'post_status'    => 'any',
			'posts_per_page' => -1,
			'fields'         => 'ids',
			'meta_key'       => '_sooo_stand_in', // phpcs:ignore WordPress.DB.SlowDBQuery -- a throwaway site, once per build.
		)
	) as $id ) {
		wp_delete_attachment( $id, true );
	}

	$now   = gmdate( 'c' );
	$count = 0;
	foreach ( $data['people'] as $order => $person ) {
		$name = (string) ( $person['name'] ?? '' );
		if ( '' === $name ) {
			sooo_load_people_fail( 'entry ' . ( $order + 1 ) . ' has no name.' );
		}
		$slug    = (string) ( $person['section'] ?? '' );
		$section = '' === $slug ? null : get_term_by( 'slug', $slug, 'labmates_section' );
		if ( '' !== $slug && ! $section ) {
			sooo_load_people_fail( "$name: no Labmates section \"$slug\"." );
		}
		$meta = array_merge(
			(array) ( $person['meta'] ?? array() ),
			array(
				'labmates_role'           => (string) ( $person['role'] ?? '' ),
				'labmates_links'          => (array) ( $person['links'] ?? array() ),
				// The form's own record, so the page draws them; see the top of this file.
				'labmates_listed_ok'      => true,
				'labmates_listed_ok_how'  => 'in_person',
				'labmates_listed_ok_date' => $now,
				'_sooo_stand_in'          => 1,
			)
		);
		// Terms set apart: tax_input needs a user who may assign them, and WP-CLI has none.
		$id = wp_insert_post(
			array(
				'post_type'    => 'labmates_person',
				'post_status'  => 'publish',
				'post_title'   => $name,
				'post_excerpt' => (string) ( $person['blurb'] ?? '' ),
				'menu_order'   => $order,
				'meta_input'   => $meta,
			),
			true
		);
		if ( is_wp_error( $id ) ) {
			sooo_load_people_fail( "$name: " . $id->get_error_message() );
		}
		if ( $section ) {
			wp_set_object_terms( $id, array( $section->term_id ), 'labmates_section' );
		}
		if ( ! empty( $person['photo'] ) ) {
			// Each their own copy, owned by them, as an upload through the form would be.
			$file = wp_tempnam( 'sooo-stand-in' ) . '.png';
			copy( $portrait, $file );
			$photo = media_handle_sideload(
				array(
					'name'     => 'stand-in-' . ( $order + 1 ) . '.png',
					'tmp_name' => $file,
				),
				$id,
				'Stand-in portrait'
			);
			if ( is_wp_error( $photo ) ) {
				sooo_load_people_fail( "$name's picture: " . $photo->get_error_message() );
			}
			update_post_meta( $photo, '_wp_attachment_image_alt', 'Drawing of a head-and-shoulders outline, standing in for a portrait' );
			update_post_meta( $photo, '_labmates_photo_owner', $id );
			update_post_meta( $photo, '_sooo_stand_in', 1 );
			set_post_thumbnail( $id, $photo );
			update_post_meta( $id, 'labmates_photo_ok', $photo );
			update_post_meta( $id, 'labmates_photo_ok_date', $now );
		}
		++$count;
	}
	labmates_redraw_copies();
	WP_CLI::success( "Loaded $count stand-ins." );
}

// phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedVariableFound -- WP-CLI's own variable for eval-file's arguments.
sooo_load_people( isset( $args ) && is_array( $args ) ? $args : array() );
