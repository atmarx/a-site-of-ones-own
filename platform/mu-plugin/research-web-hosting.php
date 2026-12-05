<?php
/**
 * Plugin Name: Research Web Hosting platform rules
 * Description: Rules every site on this platform carries.  Installed and updated by the hosting team; it cannot be switched off from the dashboard.
 * Version: 2
 *
 * Each rule here exists because a site owner should not have to know about
 * it, and should not be able to remove it by accident.  Keep this file
 * short.  A rule that needs explaining to faculty belongs in the guide, and
 * a feature belongs in the catalog.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/*
 * Application passwords are a second way in that never asks the identity
 * provider.  A departed member's application password keeps working after
 * their campus account is closed.  Nothing on this platform needs them.
 */
add_filter( 'wp_is_application_passwords_available', '__return_false' );

/*
 * XML-RPC is the legacy remote-publishing interface.  The web server already
 * refuses the endpoint; this is the second lock, and it stops WordPress from
 * advertising an endpoint that is not there.
 */
add_filter( 'xmlrpc_enabled', '__return_false' );
add_filter( 'pings_open', '__return_false' );
add_filter(
	'wp_headers',
	function ( $headers ) {
		unset( $headers['X-Pingback'] );
		return $headers;
	}
);
remove_action( 'wp_head', 'rsd_link' );

/*
 * Research group sites do not take comments.  The setting is closed when a
 * site is created; this keeps it closed on content that predates the setting
 * or arrives by import.
 */
add_filter( 'comments_open', '__return_false' );

/*
 * Anyone can ask a default WordPress site to list its account names, with no
 * login.  That is half of a password-guessing attack handed over for free.
 * Signed-in editors still see authors as usual.
 */
add_filter(
	'rest_endpoints',
	function ( $endpoints ) {
		if ( is_user_logged_in() ) {
			return $endpoints;
		}
		unset( $endpoints['/wp/v2/users'], $endpoints['/wp/v2/users/(?P<id>[\d]+)'] );
		return $endpoints;
	}
);
add_action(
	'template_redirect',
	function () {
		// Only the numbered probe (?author=1, ?author=2, ...) is refused.  The
		// author links a theme prints under a news post keep working.
		if ( isset( $_GET['author'] ) && ! is_user_logged_in() ) {
			global $wp_query;
			$wp_query->set_404();
			status_header( 404 );
			nocache_headers();
		}
	},
	1 // Before WordPress redirects the probe to the account's public address.
);
