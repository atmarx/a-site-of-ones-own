<?php
/**
 * Plugin Name: Research Web Hosting desk
 * Description: The sites on this host, for the people who look after them.  Installed by the hosting team on one site only; it cannot be switched off from the dashboard.
 * Version: 3
 * License: GPL-2.0-or-later
 *
 * This draws a page.  It has no power over any site, this one included.
 *
 * The list it shows is written by the host, as root, into a folder only this
 * site can read.  Once the host's tree of units names anyone, the host
 * writes a list for each account here, holding the parts of the tree that
 * name that person, and this page reads the one that carries its reader's
 * address.  What a person is shown is decided there, not here.  When someone here asks for a site to be put on hold, this
 * writes that request down as a file and stops.  A job on the host, outside
 * WordPress, reads the request, checks it against rules of its own (see
 * desk-refresh), and decides.  So if this site were ever broken into, what
 * the intruder would have gained is the ability to ask.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'RESEARCH_WEB_HOSTING_DESK_DIR', '/var/lib/research-web-hosting-desk' );
define( 'RESEARCH_WEB_HOSTING_DESK_PAGE', 'research-web-hosting-desk' );

function research_web_hosting_desk_read( $name ) {
	$file = RESEARCH_WEB_HOSTING_DESK_DIR . '/' . $name;
	if ( ! is_readable( $file ) ) {
		return null;
	}
	$data = json_decode( (string) file_get_contents( $file ), true );
	return is_array( $data ) ? $data : null;
}

/*
 * The list for whoever is reading.  Their own, where the host has cut one for
 * them; the list for everyone otherwise, which the host removes the moment
 * it starts cutting.  The file is named by a digest of the address, the same
 * one desk-refresh computes.
 */
function research_web_hosting_desk_data() {
	static $data = false;
	if ( false === $data ) {
		$mine = 'people/' . hash( 'sha256', strtolower( trim( (string) wp_get_current_user()->user_email ) ) ) . '.json';
		$data = research_web_hosting_desk_read( $mine );
		if ( null === $data ) {
			// The list for everyone is for the people who look after sites.  A reader with no list of their
			// own yet (someone who has only just signed in) is shown an empty one, never everyone's.
			$data = current_user_can( 'edit_pages' ) ? research_web_hosting_desk_read( 'sites.json' )
				: array( 'sites' => array(), 'cut' => true, 'viewer' => array( 'name' => (string) wp_get_current_user()->display_name, 'kind' => 'researcher' ) );
		}
	}
	return $data;
}

/*
 * The open door.  Where the hosting team has said so (host-prepare
 * --desk-open-to), someone the campus sign-in knows is given an account here
 * the first time they sign in, so that a person with no site yet can ask for
 * their first.  The host's setting is read from a file only root writes.
 *
 * The account is a reader's, whatever this site's default role has been set
 * to, and a reader with no site is shown a welcome, the form and their own
 * requests.  Their name is the sign-in service's, kept as plain text.  An
 * address the sign-in service says is not verified gets no account.
 */
/*
 * The few words on the desk that are an institution's own: what the service
 * is called, whose it is, and three phrases on the form that asks for a site.
 * The host's, from the same file only root writes; this site's own title and
 * tagline where the host has set none.
 */
function research_web_hosting_desk_words( $which, $otherwise ) {
	$settings = research_web_hosting_desk_read( 'settings.json' );
	if ( 'words' === $which ) {
		$kept = array();
		foreach ( array( 'within', 'suggest', 'also' ) as $key ) {
			if ( is_array( $settings ) && isset( $settings['words'][ $key ] ) && is_string( $settings['words'][ $key ] ) && '' !== trim( $settings['words'][ $key ] ) ) {
				$kept[ $key ] = substr( sanitize_text_field( $settings['words'][ $key ] ), 0, 80 );
			}
		}
		return $kept;
	}
	$said = is_array( $settings ) && isset( $settings[ $which ] ) && is_string( $settings[ $which ] ) ? substr( sanitize_text_field( $settings[ $which ] ), 0, 80 ) : '';
	return '' !== $said ? $said : $otherwise;
}

/*
 * Where a site is asked for, on a host whose institution takes requests on a
 * form of its own.  The host's, from the file only root writes; an https
 * address or nothing.
 */
function research_web_hosting_desk_requests_at() {
	$settings = research_web_hosting_desk_read( 'settings.json' );
	$at       = is_array( $settings ) && isset( $settings['requests_at'] ) && is_string( $settings['requests_at'] ) ? trim( $settings['requests_at'] ) : '';
	// An address and nothing else: https, as WordPress itself would keep it, with nothing that could end an attribute.
	$plain = 0 === strpos( $at, 'https://' ) && strlen( $at ) <= 200 && false === strpbrk( $at, '"<> ' . chr( 39 ) . chr( 92 ) );
	return $plain && esc_url_raw( $at, array( 'https' ) ) === $at ? $at : '';
}

function research_web_hosting_desk_open_to() {
	$settings = research_web_hosting_desk_read( 'settings.json' );
	$open     = is_array( $settings ) && isset( $settings['open_to'] ) && is_string( $settings['open_to'] ) ? strtolower( trim( $settings['open_to'] ) ) : '';
	$ending   = '[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+';
	return preg_match( '/\A(any|' . $ending . '(,' . $ending . ')*)\z/', $open ) ? $open : '';
}
add_filter(
	'openid-connect-generic-user-creation-test',
	function ( $result, $claim ) {
		$open  = research_web_hosting_desk_open_to();
		$email = is_array( $claim ) && isset( $claim['email'] ) && is_string( $claim['email'] ) ? strtolower( trim( $claim['email'] ) ) : '';
		if ( '' === $open || ! is_email( $email ) || strlen( $email ) > 254 ) {
			return false;
		}
		if ( isset( $claim['email_verified'] ) && ! filter_var( $claim['email_verified'], FILTER_VALIDATE_BOOLEAN ) ) {
			return false;
		}
		$host = substr( (string) strrchr( $email, '@' ), 1 );
		$let  = 'any' === $open;
		foreach ( 'any' === $open ? array() : explode( ',', $open ) as $ending ) {
			if ( $host === $ending || ( strlen( $host ) > strlen( $ending ) && substr( $host, -strlen( $ending ) - 1 ) === '.' . $ending ) ) {
				$let = true;
			}
		}
		if ( $let ) {
			// The one account this request may make, and for this address only.  See the rule on addresses below.
			$GLOBALS['research_web_hosting_desk_door'] = $email;
		}
		return $let;
	},
	PHP_INT_MAX,
	2
);
add_filter(
	'openid-connect-generic-alter-user-data',
	function ( $data ) {
		if ( ! is_array( $data ) ) {
			return $data;
		}
		$data['role'] = 'subscriber';
		$name         = isset( $data['display_name'] ) ? sanitize_text_field( (string) $data['display_name'] ) : '';
		// A name is words.  Anything shaped like an address or a link is not shown as one; the sign-in service's
		// given and family names are used if it sent them, and the part of the address before the @ if not.
		$odd = static function ( $words ) {
			return '' === $words || strlen( $words ) > 80 || false !== strpbrk( $words, '@<>/' . chr( 92 ) ) || false !== stripos( $words, 'http' );
		};
		if ( $odd( $name ) ) {
			$given = isset( $data['first_name'] ) ? sanitize_text_field( (string) $data['first_name'] ) : '';
			$family = isset( $data['last_name'] ) ? sanitize_text_field( (string) $data['last_name'] ) : '';
			$name   = trim( $given . ' ' . $family );
		}
		if ( $odd( $name ) ) {
			$name = isset( $data['user_email'] ) ? (string) strstr( (string) $data['user_email'], '@', true ) : '';
		}
		$data['nickname'] = $name;
		$data['display_name'] = $name;
		foreach ( array( 'first_name', 'last_name', 'nickname' ) as $field ) {
			$data[ $field ] = isset( $data[ $field ] ) ? substr( sanitize_text_field( (string) $data[ $field ] ), 0, 80 ) : '';
		}
		unset( $data['user_url'], $data['description'] );
		return $data;
	},
	PHP_INT_MAX
);
add_action(
	'openid-connect-generic-user-create',
	function ( $user ) {
		if ( ! ( $user instanceof WP_User ) ) {
			return;
		}
		// Whatever the plugin or this site's settings did, the account that came in by the door is a reader's.
		$user->set_role( 'subscriber' );
		// Tell the host there is someone new, so that it cuts them a list now and not at its next round.
		$file = RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/' . gmdate( 'Ymd\THis' ) . '-' . wp_generate_password( 12, false ) . '.json';
		@file_put_contents( $file, wp_json_encode( array( 'action' => 'hello', 'by' => $user->user_email, 'at' => gmdate( 'Y-m-d\TH:i:s\Z' ) ) ) ); // phpcs:ignore
	},
	PHP_INT_MAX
);

/*
 * The address on an account here decides what its holder is shown and may
 * ask for, so nothing on this site sets one.  Without this, anyone signed in
 * could change their own address through the REST API, with no confirming
 * mail, to that of someone the tree names who has no account here yet, and
 * be shown that person's sites.
 *
 * Every way WordPress has of saving an account passes through this filter:
 * the REST API, the profile form, an Administrator editing someone else.
 * An existing account keeps the address it has.  A new account is refused.
 * The hosting team's tool makes and changes accounts from the command line,
 * as root's choice, and that is one hand let through.  The other is the open
 * door above, where the host has opened it: one new account, a reader's, for
 * the address the sign-in service has just vouched for, and nothing else.
 */
add_filter(
	'wp_pre_insert_user_data',
	function ( $data, $update, $user_id ) {
		if ( defined( 'WP_CLI' ) && WP_CLI ) {
			return $data;
		}
		// The second hand let through: the open door, once, for the address the sign-in service just vouched for.
		if ( ! $update && is_array( $data ) && isset( $GLOBALS['research_web_hosting_desk_door'], $data['user_email'] )
			&& is_string( $GLOBALS['research_web_hosting_desk_door'] )
			&& strtolower( (string) $data['user_email'] ) === $GLOBALS['research_web_hosting_desk_door'] ) {
			unset( $GLOBALS['research_web_hosting_desk_door'] );
			return $data;
		}
		$held = $update ? get_userdata( (int) $user_id ) : false;
		if ( ! $held || ! is_array( $data ) ) {
			// WordPress answers an empty array with "Not enough data to create this user."
			return array();
		}
		$data['user_email'] = $held->user_email;
		// And the name, for the same reason from the other side: the host reads it back and shows it to other
		// people on the dash with no address beside it, so it is not the account holder's to choose here.
		$data['display_name'] = $held->display_name;
		return $data;
	},
	PHP_INT_MAX,
	3
);

/*
 * The dash: the desk as its own page, and this site's front door.
 *
 * The host leaves four files beside the lists it writes: a theme, a
 * stylesheet, the script that draws the page, and a small one that hands it
 * the reader's own list.  When they are there, anyone who comes to this site
 * is asked to sign in and is then shown that page and nothing of WordPress.
 * When they are not, this site is as it was, and the list under Sites in the
 * dashboard is still there either way.
 *
 * The files are root's and are written into the page as they are; nothing a
 * site or a person wrote is among them.  The list is the reader's own, cut by
 * the host, and goes in as data: every character that could end the script
 * it sits in is written as an escape.
 */
function research_web_hosting_desk_asset( $name ) {
	$file = RESEARCH_WEB_HOSTING_DESK_DIR . '/assets/' . $name;
	return is_readable( $file ) ? (string) file_get_contents( $file ) : null;
}

function research_web_hosting_desk_has_dash() {
	return is_readable( RESEARCH_WEB_HOSTING_DESK_DIR . '/assets/dash.js' ) && is_readable( RESEARCH_WEB_HOSTING_DESK_DIR . '/assets/dash.css' )
		&& is_readable( RESEARCH_WEB_HOSTING_DESK_DIR . '/assets/adapt.js' ) && is_readable( RESEARCH_WEB_HOSTING_DESK_DIR . '/assets/forms.js' );
}

/*
 * Signed out.  Every other page here starts a sign-in for someone who is not
 * signed in, and a university sign-in that is still open in the browser
 * answers at once: sent back to the front page, a person who had just signed
 * out was signed in again before they saw anything, and signing out looked
 * like nothing at all.  So signing out comes back to this page, which asks
 * for nothing and says what happened.
 *
 * It is the same for everyone and holds nothing of anyone's: the service's
 * name, the institution's, two sentences and the way back in.  Whether the
 * visitor ever was signed in is not looked at; someone who still is gets the
 * desk as usual.
 */
function research_web_hosting_desk_signed_out() {
	nocache_headers();
	header( 'Content-Type: text/html; charset=utf-8' );
	header( 'X-Frame-Options: DENY' );
	header( 'X-Content-Type-Options: nosniff' );
	header( 'Referrer-Policy: same-origin' );
	$service = research_web_hosting_desk_words( 'service', get_bloginfo( 'name' ) );
	echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
		. '<meta name="robots" content="noindex, nofollow"><title>' . esc_html( $service ) . '</title>'
		. '<style>html,body{margin:0}' . (string) research_web_hosting_desk_asset( 'theme.css' ) . (string) research_web_hosting_desk_asset( 'design.css' ) . (string) research_web_hosting_desk_asset( 'dash.css' ) . '</style></head><body>' // phpcs:ignore -- the host's own files.
		. '<div class="rwh-dash" data-scheme="light"><header class="bar"><span class="bar-host">' . esc_html( $service ) . '</span><span class="bar-inst">'
		. esc_html( research_web_hosting_desk_words( 'institution', get_bloginfo( 'description' ) ) ) . '</span></header>'
		. '<main class="page page-fresh"><div class="head"><h1>' . esc_html( 'You are signed out.' ) . '</h1><div class="lede">'
		. esc_html( 'This browser may still be signed in to the university’s own sign-in, so coming back in may not ask for your password.  On a computer you share, close the browser as well.' )
		. '</div></div><p><a class="button" href="' . esc_url( home_url( '/' ) ) . '">' . esc_html( 'Sign in again' ) . '</a></p></main></div></body></html>';
	exit;
}

add_action(
	'template_redirect',
	function () {
		if ( ! research_web_hosting_desk_has_dash() ) {
			return;
		}
		if ( ! is_user_logged_in() && isset( $_GET['signed-out'] ) ) { // phpcs:ignore -- only whether it is there; its value is never read.
			research_web_hosting_desk_signed_out();
		}
		if ( ! is_user_logged_in() ) {
			auth_redirect();
		}
		$data  = research_web_hosting_desk_data();
		$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT | JSON_UNESCAPED_UNICODE;
		$made  = ( $data && ! empty( $data['generated'] ) ) ? strtotime( (string) $data['generated'] ) : 0;
		$page  = array(
			'host'          => research_web_hosting_desk_words( 'service', get_bloginfo( 'name' ) ),
			'institution'   => research_web_hosting_desk_words( 'institution', get_bloginfo( 'description' ) ),
			'words'         => research_web_hosting_desk_words( 'words', array() ),
			'ask_at'        => research_web_hosting_desk_requests_at(),
			'generated_ago' => $made ? human_time_diff( $made, time() ) : '',
			// WordPress hands this address back written for HTML, with each "&" as "&amp;".  The page's script
			// is given the address itself and does its own escaping; the plain link below goes through esc_url().
			// It comes back to the page that says so, below, and not to this one, which would start a sign-in.
			'sign_out'      => str_replace( '&amp;', '&', wp_logout_url( home_url( '/?signed-out=1' ) ) ),
			'list'          => research_web_hosting_desk_url(),
			'post'          => admin_url( 'admin-post.php' ),
			'nonce'         => wp_create_nonce( 'research_web_hosting_desk_request' ),
			'asked'         => isset( $_GET['asked'] ) ? sanitize_key( wp_unslash( $_GET['asked'] ) ) : '', // phpcs:ignore
			'invite_hint'   => 'name@' . substr( (string) strrchr( (string) wp_get_current_user()->user_email, '@' ), 1 ),
			// The largest archive a site of files can be sent as from here, in bytes: what this site's PHP takes in
			// one upload, and never more than the 64 MB the host copies.  The page says it and turns a larger one
			// away before the wait; the limits themselves are PHP's and the host's, not the page's.
			'upload'        => (int) min( wp_max_upload_size(), 64 * 1024 * 1024 ),
		);
		nocache_headers();
		header( 'Content-Type: text/html; charset=utf-8' );
		header( 'X-Frame-Options: DENY' );
		header( 'X-Content-Type-Options: nosniff' );
		header( 'Referrer-Policy: same-origin' );
		echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
			. '<meta name="robots" content="noindex, nofollow"><title>' . esc_html( research_web_hosting_desk_words( 'service', get_bloginfo( 'name' ) ) ) . '</title>'
			. '<style>html,body{margin:0}' . research_web_hosting_desk_asset( 'theme.css' ) . (string) research_web_hosting_desk_asset( 'design.css' ) . research_web_hosting_desk_asset( 'dash.css' ) . '</style></head><body>'; // phpcs:ignore -- the host's own files.
		if ( ! $data ) {
			echo '<main style="font:1rem/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem"><h1>' . esc_html( research_web_hosting_desk_words( 'service', get_bloginfo( 'name' ) ) ) . '</h1><p>'
				. esc_html( 'The host has not written your list of sites yet.  It does so within the hour.' ) . '</p><p><a href="' . esc_url( $page['sign_out'] ) . '">' . esc_html( 'Sign out' ) . '</a></p></main></body></html>';
			exit;
		}
		echo '<div class="rwh-dash" id="dash" data-scheme="light"></div>'
			. '<script>window.RWH_DESK=' . wp_json_encode( $data, $flags ) . ';window.RWH_PAGE=' . wp_json_encode( $page, $flags ) . ';</script>' // phpcs:ignore -- data, with every tag character escaped.
			// The map, where the host was given one and it still matches its checksum.  Before the page's own
			// script, which draws the tree as a picture if the widget is there and says so if it is not.
			. ( null !== research_web_hosting_desk_asset( 'hierloom.js' ) ? '<script>' . research_web_hosting_desk_asset( 'hierloom.js' ) . '</script>' : '' )
			. '<script>' . research_web_hosting_desk_asset( 'adapt.js' ) . '</script><script>' . research_web_hosting_desk_asset( 'dash.js' ) . '</script>'
			. '<script>' . research_web_hosting_desk_asset( 'forms.js' ) . '</script></body></html>'; // phpcs:ignore -- the host's own files.
		exit;
	},
	0
);

// After signing in, a person lands on the dash and not in WordPress's own dashboard.
add_filter(
	'login_redirect',
	function ( $to, $requested, $user ) {
		if ( research_web_hosting_desk_has_dash() && $user instanceof WP_User && ! user_can( $user, 'manage_options' ) ) {
			return home_url( '/' );
		}
		return $to;
	},
	PHP_INT_MAX,
	3
);

// Anyone with an account here may look.  Asking takes an Editor.
function research_web_hosting_desk_may_ask() {
	return current_user_can( 'edit_others_posts' );
}

function research_web_hosting_desk_url( $arguments = array() ) {
	return add_query_arg( $arguments, admin_url( 'admin.php?page=' . RESEARCH_WEB_HOSTING_DESK_PAGE ) );
}

add_action(
	'admin_menu',
	function () {
		add_menu_page( 'Sites on this host', 'Sites', 'read', RESEARCH_WEB_HOSTING_DESK_PAGE, 'research_web_hosting_desk_page', 'dashicons-admin-multisite', 3 );
	}
);

add_action(
	'admin_post_research_web_hosting_desk_request',
	function () {
		check_admin_referer( 'research_web_hosting_desk_request' );
		$what = isset( $_POST['what'] ) ? sanitize_key( wp_unslash( $_POST['what'] ) ) : 'hold';
		$what = in_array( $what, array( 'hold', 'release', 'invite', 'take-off', 'welcome', 'site', 'reply', 'publish', 'help', 'help-answer', 'unname', 'cancel-naming' ), true ) ? $what : 'hold';
		// Inviting someone to a site, or taking them off it, is the site's owner's to ask.  This page does not know
		// who owns what and does not decide: it writes down who asked, and the host reads its own record.
		$access  = in_array( $what, array( 'invite', 'take-off' ), true );
		$welcome = 'welcome' === $what;
		$wanted  = 'site' === $what;
		$reply   = 'reply' === $what;
		// A new version of a site of files, as one archive.  Who may publish to which site is the host's to decide,
		// from its own record; this keeps the file where the host will look and writes down who sent it.
		$publish = 'publish' === $what;
		// Someone who looks after a unit's sites asks to be named on its team.  Nobody types an address: the person
		// asking is whoever is signed in.  Nothing is decided here; the host writes it down for a person to answer.
		$helping = 'help' === $what;
		// A lead answers someone who asked to help, takes back a yes that still waits, or takes someone off a unit.
		// Whether the person signed in leads anything is the host's to know, from its own tree; this writes down who asked.
		$answering = 'help-answer' === $what;
		$undoing   = in_array( $what, array( 'unname', 'cancel-naming' ), true );
		if ( ! $access && ! $welcome && ! $wanted && ! $reply && ! $publish && ! $helping && ! $answering && ! $undoing && ! research_web_hosting_desk_may_ask() ) {
			wp_die( esc_html( 'Your account here can look at the list but cannot ask for a hold.' ), '', array( 'response' => 403 ) );
		}
		$dash = isset( $_POST['from'] ) && 'dash' === $_POST['from'] && research_web_hosting_desk_has_dash();
		$back = function ( $asked ) use ( $dash ) {
			wp_safe_redirect( $dash ? add_query_arg( 'asked', $asked, home_url( '/' ) ) : research_web_hosting_desk_url( array( 'asked' => $asked ) ) );
			exit;
		};
		// One request at a time from one person.  A second inside a few seconds is a slip or a loop, and is not
		// written down.  This is the page's own word and no more: the host counts for itself what it will carry out.
		$asker = get_current_user_id();
		$last  = (int) get_user_meta( $asker, 'research_web_hosting_desk_asked', true );
		if ( $last && time() - $last < 3 && time() >= $last ) {
			$back( 'soon' );
		}
		update_user_meta( $asker, 'research_web_hosting_desk_asked', time() );
		$site   = isset( $_POST['site'] ) ? strtolower( sanitize_text_field( wp_unslash( $_POST['site'] ) ) ) : '';
		$reason = isset( $_POST['reason'] ) ? sanitize_text_field( wp_unslash( $_POST['reason'] ) ) : '';
		$who    = isset( $_POST['who'] ) ? strtolower( sanitize_email( wp_unslash( $_POST['who'] ) ) ) : '';
		$level  = isset( $_POST['level'] ) ? sanitize_key( wp_unslash( $_POST['level'] ) ) : '';
		// A unit's welcome, from someone the host's tree names on that unit.  The host checks that; this writes it down.
		$node = isset( $_POST['node'] ) ? sanitize_key( wp_unslash( $_POST['node'] ) ) : '';
		$text = isset( $_POST['text'] ) ? sanitize_textarea_field( wp_unslash( $_POST['text'] ) ) : '';
		$data   = research_web_hosting_desk_data();
		$known  = false;
		foreach ( ( $data && isset( $data['sites'] ) && is_array( $data['sites'] ) ) ? $data['sites'] : array() as $entry ) {
			if ( isset( $entry['domain'] ) && $entry['domain'] === $site ) {
				$known = true;
			}
		}
		// A new site.  Nothing is made by asking: the host writes the request down for a person on the hosting team.
		$kind   = isset( $_POST['kind'] ) ? sanitize_key( wp_unslash( $_POST['kind'] ) ) : '';
		$group  = isset( $_POST['group'] ) ? sanitize_text_field( wp_unslash( $_POST['group'] ) ) : '';
		$unit   = isset( $_POST['unit'] ) ? sanitize_text_field( wp_unslash( $_POST['unit'] ) ) : '';
		$owner  = isset( $_POST['owner'] ) ? strtolower( sanitize_email( wp_unslash( $_POST['owner'] ) ) ) : '';
		$helper = isset( $_POST['helper'] ) ? strtolower( sanitize_email( wp_unslash( $_POST['helper'] ) ) ) : '';
		// "That is me": the person asking is the one who will manage the site with its owner.  Their address is the
		// one they are signed in with, read here and never taken from the form.
		if ( ! empty( $_POST['helper_me'] ) ) {
			$helper = strtolower( (string) wp_get_current_user()->user_email );
		}
		$note   = isset( $_POST['note'] ) ? sanitize_textarea_field( wp_unslash( $_POST['note'] ) ) : '';
		// Asking to help: the unit by the host's own short name for it, and one short word for what the person does there.
		$place = isset( $_POST['unit'] ) ? substr( sanitize_key( wp_unslash( $_POST['unit'] ) ), 0, 64 ) : '';
		$label = isset( $_POST['label'] ) ? substr( sanitize_key( wp_unslash( $_POST['label'] ) ), 0, 20 ) : '';
		if ( $helping && ( '' === $place || strlen( $note ) > 1200 ) ) {
			$back( 'incomplete' );
		}
		// The number of the request this came from at the institution's own service desk, where there is one.
		$ref    = isset( $_POST['ref'] ) ? substr( sanitize_text_field( wp_unslash( $_POST['ref'] ) ), 0, 40 ) : '';
		// A site hosted somewhere else, to be listed in the directory.  Its address goes to the host as the asker's words:
		// the host reads it by a listing's rules, and nothing on this site or the host ever opens it.
		$address = isset( $_POST['address'] ) ? substr( sanitize_text_field( wp_unslash( $_POST['address'] ) ), 0, 300 ) : '';
		$line    = isset( $_POST['line'] ) ? substr( sanitize_text_field( wp_unslash( $_POST['line'] ) ), 0, 640 ) : '';
		// A site to move here from somewhere else.  What it is built with is one of four words; the day is a day; the two
		// boxes are yes or nothing.  All of it is the asker's word, for a person on the hosting team to check.
		$built   = isset( $_POST['built'] ) ? sanitize_key( wp_unslash( $_POST['built'] ) ) : '';
		$move_by = isset( $_POST['move_by'] ) ? sanitize_text_field( wp_unslash( $_POST['move_by'] ) ) : '';
		if ( $wanted && ( '' === $group || ! in_array( $kind, array( 'static', 'wordpress', 'unsure', 'listed', 'move' ), true ) || strlen( $note ) > 2400 ) ) {
			$back( 'incomplete' );
		}
		if ( $wanted && in_array( $kind, array( 'listed', 'move' ), true ) && '' === $address ) {
			$back( 'incomplete' );
		}
		if ( $wanted && 'move' === $kind && ( ! in_array( $built, array( 'wordpress', 'files', 'other', 'unsure' ), true ) || ( '' !== $move_by && ! preg_match( '/\A\d{4}-\d{2}-\d{2}\z/', $move_by ) ) ) ) {
			$back( 'incomplete' );
		}
		// An answer to the hosting team's question about a request.  The host checks whose request it is.
		$about = isset( $_POST['request'] ) ? strtoupper( sanitize_key( wp_unslash( $_POST['request'] ) ) ) : '';
		if ( $reply && ( '' === $about || '' === trim( $text ) || strlen( $text ) > 2400 ) ) {
			$back( 'incomplete' );
		}
		// A lead's answer is one of three words about one request.  A yes may carry one short word; nothing else is typed.
		$answer = isset( $_POST['answer'] ) ? sanitize_key( wp_unslash( $_POST['answer'] ) ) : '';
		if ( $answering && ( '' === $about || ! in_array( $answer, array( 'yes', 'no', 'other' ), true ) ) ) {
			$back( 'incomplete' );
		}
		// Taking someone off, or a yes back: the unit by the host's short name for it, and the person by their address.
		$on = isset( $_POST['on'] ) ? substr( sanitize_key( wp_unslash( $_POST['on'] ) ), 0, 64 ) : '';
		if ( $undoing && ( '' === $on || '' === $who ) ) {
			$back( 'incomplete' );
		}
		if ( $wanted || $reply || $helping || $answering || $undoing ? false : ( $welcome ? ( '' === $node || strlen( $text ) > 2400 )
			: ( ! $known || ( 'hold' === $what && '' === $reason ) || ( $access && '' === $who )
				|| ( 'invite' === $what && ! in_array( $level, array( 'approver', 'proposer' ), true ) ) ) ) ) {
			$back( 'incomplete' );
		}
		$kept = '';
		if ( $publish ) {
			// phpcs:disable WordPress.Security.ValidatedSanitizedInput
			$sent = isset( $_FILES['archive'] ) && is_array( $_FILES['archive'] ) ? $_FILES['archive'] : array();
			$fault = isset( $sent['error'] ) ? (int) $sent['error'] : UPLOAD_ERR_NO_FILE;
			if ( UPLOAD_ERR_INI_SIZE === $fault || UPLOAD_ERR_FORM_SIZE === $fault ) {
				$back( 'toobig' );
			}
			if ( UPLOAD_ERR_OK !== $fault || empty( $sent['tmp_name'] ) || ! is_uploaded_file( $sent['tmp_name'] ) || empty( $sent['size'] ) ) {
				$back( 'nofile' );
			}
			// The name is this page's own: nothing of the name the person's computer gave the file is kept.  It
			// is made from the account, so each person has one upload waiting at most and a second takes the
			// first one's place.  Nobody else can work it out.
			$kept = substr( hash_hmac( 'sha256', 'upload:' . get_current_user_id(), wp_salt( 'nonce' ) ), 0, 32 ) . '.zip';
			if ( ! @move_uploaded_file( $sent['tmp_name'], RESEARCH_WEB_HOSTING_DESK_DIR . '/uploads/' . $kept ) ) { // phpcs:ignore
				$back( 'failed' );
			}
			// phpcs:enable
		}
		$request = array(
			'action' => $what,
			'site'   => $site,
			'reason' => $reason,
			'by'     => wp_get_current_user()->user_email,
			'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
		);
		if ( 'hold' === $what ) {
			// The softer hold: the site stays up for the campus network.  The host decides whether it can be done.
			$request['campus'] = ! empty( $_POST['campus'] );
		}
		if ( $publish ) {
			$request['file'] = $kept;
		}
		if ( $access ) {
			$request['who']   = $who;
			$request['level'] = $level;
		}
		if ( $wanted ) {
			$request = array(
				'action' => 'site',
				'kind'   => $kind,
				'name'   => $group,
				'unit'   => $unit,
				'owner'  => $owner,
				'helper' => $helper,
				'note'   => $note,
				'ref'    => $ref,
				'by'     => wp_get_current_user()->user_email,
				'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
			if ( 'listed' === $kind ) {
				$request['address'] = $address;
				$request['line']    = $line;
				$request['helper']  = '';
			}
			if ( 'move' === $kind ) {
				$request['address']  = $address;
				$request['built']    = $built;
				$request['move_by']  = $move_by;
				$request['access']   = ! empty( $_POST['access'] );
				$request['redirect'] = ! empty( $_POST['redirect'] );
			}
		}
		if ( $helping ) {
			$request = array(
				'action' => 'help',
				'unit'   => $place,
				'label'  => $label,
				'note'   => $note,
				'by'     => wp_get_current_user()->user_email,
				'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
		}
		if ( $answering ) {
			$request = array(
				'action'  => 'help-answer',
				'request' => $about,
				'answer'  => $answer,
				'label'   => $label,
				'by'      => wp_get_current_user()->user_email,
				'at'      => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
		}
		if ( $undoing ) {
			$request = array(
				'action' => $what,
				'on'     => $on,
				'who'    => $who,
				'by'     => wp_get_current_user()->user_email,
				'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
		}
		if ( $reply ) {
			$request = array(
				'action'  => 'reply',
				'request' => $about,
				'text'    => $text,
				'by'      => wp_get_current_user()->user_email,
				'at'      => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
		}
		if ( $welcome ) {
			$request = array(
				'action' => 'welcome',
				'node'   => $node,
				'text'   => $text,
				'by'     => wp_get_current_user()->user_email,
				'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
			);
		}
		$file    = RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/' . gmdate( 'Ymd\THis' ) . '-' . wp_generate_password( 12, false ) . '.json';
		$written = false !== @file_put_contents( $file, wp_json_encode( $request ) ); // phpcs:ignore
		// Something a person will read is answered in days, not minutes, and the page says so.
		$back( $written ? ( $wanted || $reply || $helping ? 'person' : 'yes' ) : 'failed' );
	}
);

function research_web_hosting_desk_owners( $entry ) {
	$owners = array();
	foreach ( isset( $entry['people'] ) && is_array( $entry['people'] ) ? $entry['people'] : array() as $person ) {
		if ( isset( $person['standing'], $person['name'] ) ) {
			// From the hosting team's record of who stands where: a name and a level, and no address.
			$owners[] = esc_html( $person['name'] . ' (' . $person['standing'] . ')' );
			continue;
		}
		$role  = isset( $person['role'] ) ? $person['role'] : '';
		$login = isset( $person['login'] ) ? $person['login'] : '';
		if ( 'platform-support' === $login || ! in_array( $role, array( 'administrator', 'editor' ), true ) ) {
			continue;
		}
		$email    = isset( $person['email'] ) ? $person['email'] : '';
		$name     = ! empty( $person['name'] ) ? $person['name'] : $email;
		$owners[] = '<a href="' . esc_url( 'mailto:' . $email ) . '">' . esc_html( $name ) . '</a>';
	}
	return $owners ? implode( ', ', $owners ) : esc_html( 'nobody yet' );
}

function research_web_hosting_desk_view( $entry ) {
	if ( ! empty( $entry['held'] ) && is_array( $entry['held'] ) ) {
		$word   = ! empty( $entry['held']['closed'] ) ? 'Closed' : 'On hold';
		$reason = isset( $entry['held']['reason'] ) ? $entry['held']['reason'] : '';
		$asked  = ! empty( $entry['held']['by'] ) ? ' Asked for by ' . $entry['held']['by'] . '.' : '';
		return '<strong>' . esc_html( $word ) . '</strong><br><span class="description">' . esc_html( $reason . $asked ) . '</span>';
	}
	if ( empty( $entry['wordpress'] ) ) {
		return esc_html( 'Not a WordPress site' );
	}
	return esc_html( ! empty( $entry['public'] ) ? 'Public' : 'Not yet public' );
}

function research_web_hosting_desk_edited( $entry ) {
	if ( empty( $entry['wordpress'] ) ) {
		return '';
	}
	if ( empty( $entry['changed'] ) ) {
		return esc_html( 'Nothing published yet' );
	}
	// The host records the day, not the hour, so say no more than that.
	$then = strtotime( $entry['changed'] . ' 00:00:00 UTC' );
	$days = (int) floor( ( time() - $then ) / DAY_IN_SECONDS );
	$ago  = $days < 1 ? 'today' : ( 1 === $days ? 'yesterday' : human_time_diff( $then, time() ) . ' ago' );
	return esc_html( $entry['changed'] ) . '<br><span class="description">' . esc_html( $ago ) . '</span>';
}

function research_web_hosting_desk_action( $entry, $data ) {
	if ( ! research_web_hosting_desk_may_ask() || empty( $entry['wordpress'] ) ) {
		return '';
	}
	if ( isset( $data['desk'] ) && $data['desk'] === $entry['domain'] ) {
		return esc_html( 'This is the desk' );
	}
	if ( ! empty( $entry['held'] ) ) {
		// Only a hold asked for here can be released from here.
		if ( empty( $entry['held']['closed'] ) && isset( $entry['held']['via'] ) && 'desk' === $entry['held']['via'] ) {
			return '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '">'
				. wp_nonce_field( 'research_web_hosting_desk_request', '_wpnonce', true, false )
				. '<input type="hidden" name="action" value="research_web_hosting_desk_request">'
				. '<input type="hidden" name="what" value="release">'
				. '<input type="hidden" name="site" value="' . esc_attr( $entry['domain'] ) . '">'
				. '<button class="button">' . esc_html( 'Ask for release' ) . '</button></form>';
		}
		return esc_html( 'The hosting team releases this one' );
	}
	return '<a class="button" href="' . esc_url( research_web_hosting_desk_url( array( 'hold' => $entry['domain'] ) ) ) . '">' . esc_html( 'Ask for a hold' ) . '</a>';
}

function research_web_hosting_desk_space( $entry ) {
	$used  = isset( $entry['used'] ) ? trim( (string) $entry['used'] ) : '';
	$limit = isset( $entry['quota'] ) ? trim( (string) $entry['quota'] ) : '';
	if ( '' === $used ) {
		return '';
	}
	return esc_html( ( '' === $limit || 'Unlimited' === $limit ) ? $used : $used . ' of ' . $limit );
}

// What each dial is called here: the host's own names, or the institution's.
function research_web_hosting_desk_dial_names( $data ) {
	$names = array();
	foreach ( isset( $data['dials'] ) && is_array( $data['dials'] ) ? $data['dials'] : array() as $dial ) {
		if ( is_array( $dial ) && isset( $dial['code'], $dial['name'] ) && is_string( $dial['code'] ) && is_string( $dial['name'] ) ) {
			$names[ $dial['code'] ] = $dial['name'];
		}
	}
	return $names;
}

// Each notice starts with the dial it belongs to and then a word, so its
// weight never rests on color alone.
function research_web_hosting_desk_notices( $entry, $data = array() ) {
	$words = array(
		'needs' => 'Needs someone',
		'look'  => 'Look at',
		'info'  => 'For your information',
	);
	$names = research_web_hosting_desk_dial_names( $data );
	$lines = array();
	foreach ( isset( $entry['notices'] ) && is_array( $entry['notices'] ) ? $entry['notices'] : array() as $notice ) {
		$level = isset( $notice['level'], $words[ $notice['level'] ] ) ? $notice['level'] : 'look';
		$text  = isset( $notice['text'] ) ? (string) $notice['text'] : '';
		if ( '' === $text ) {
			continue;
		}
		$dial = ( isset( $notice['dial'] ) && is_string( $notice['dial'] ) && isset( $names[ $notice['dial'] ] ) ) ? $names[ $notice['dial'] ] : '';
		$dial = '' !== $dial ? '<span class="rwh-desk-dial">' . esc_html( $dial ) . '</span> ' : '';
		$word = 'needs' === $level ? '<strong>' . esc_html( $words[ $level ] ) . ':</strong> ' : esc_html( $words[ $level ] ) . ': ';
		// The host checked where a link goes before it wrote one; this page still takes nothing but https.
		$link    = ( isset( $notice['link'] ) && is_string( $notice['link'] ) && 0 === strpos( $notice['link'], 'https://' ) )
			? ' <a href="' . esc_url( $notice['link'], array( 'https' ) ) . '" rel="noopener noreferrer">' . esc_html( 'See the report' ) . '</a>' : '';
		$lines[] = '<li class="rwh-desk-' . esc_attr( $level ) . '">' . $dial . $word . esc_html( $text ) . $link . '</li>';
	}
	return $lines ? '<ul class="rwh-desk-notices">' . implode( '', $lines ) . '</ul>' : '';
}

// Across every site this reader is shown: how many need someone, and how
// many want a look, on each dial.  Counted here from the reader's own list.
function research_web_hosting_desk_dials( $sites, $data ) {
	$counts = array();
	foreach ( $sites as $entry ) {
		$seen = array();
		foreach ( isset( $entry['notices'] ) && is_array( $entry['notices'] ) ? $entry['notices'] : array() as $notice ) {
			$dial  = ( isset( $notice['dial'] ) && is_string( $notice['dial'] ) ) ? $notice['dial'] : '';
			$level = isset( $notice['level'] ) ? $notice['level'] : '';
			// A site counts once on a dial, at its worst.
			if ( '' === $dial || ! in_array( $level, array( 'needs', 'look' ), true ) || ( isset( $seen[ $dial ] ) && 'needs' === $seen[ $dial ] ) ) {
				continue;
			}
			$seen[ $dial ] = $level;
		}
		foreach ( $seen as $dial => $level ) {
			$counts[ $dial ][ $level ] = ( isset( $counts[ $dial ][ $level ] ) ? $counts[ $dial ][ $level ] : 0 ) + 1;
		}
	}
	$lines = array();
	foreach ( research_web_hosting_desk_dial_names( $data ) as $code => $name ) {
		$needs = isset( $counts[ $code ]['needs'] ) ? $counts[ $code ]['needs'] : 0;
		$look  = isset( $counts[ $code ]['look'] ) ? $counts[ $code ]['look'] : 0;
		if ( ! $needs && ! $look ) {
			continue;
		}
		$parts = array();
		if ( $needs ) {
			$parts[] = '<strong>' . esc_html( sprintf( '%d %s', $needs, 1 === $needs ? 'site needs someone' : 'sites need someone' ) ) . '</strong>';
		}
		if ( $look ) {
			$parts[] = esc_html( sprintf( '%d to look at', $look ) );
		}
		$lines[] = '<li><span class="rwh-desk-dial">' . esc_html( $name ) . '</span> ' . implode( ', ', $parts ) . '</li>';
	}
	return $lines ? '<ul class="rwh-desk-dials">' . implode( '', $lines ) . '</ul>' : '';
}

function research_web_hosting_desk_needs( $entry ) {
	if ( ! empty( $entry['held'] ) ) {
		return true;
	}
	foreach ( isset( $entry['notices'] ) && is_array( $entry['notices'] ) ? $entry['notices'] : array() as $notice ) {
		if ( isset( $notice['level'] ) && 'needs' === $notice['level'] ) {
			return true;
		}
	}
	return false;
}

function research_web_hosting_desk_table( $sites, $data, $heading ) {
	$out = '<table class="widefat striped"><thead><tr>'
		. '<th>' . $heading( 'title', 'Site' ) . ' / ' . $heading( 'domain', 'address' ) . '</th>'
		. '<th>' . esc_html( 'Who runs it' ) . '</th>'
		. '<th>' . $heading( 'changed', 'Last edited' ) . '</th>'
		. '<th>' . esc_html( 'In view' ) . '</th>'
		. '<th>' . esc_html( 'Space used' ) . '</th>'
		. '<th>' . esc_html( 'What the host has to say' ) . '</th>'
		. '<th></th></tr></thead><tbody>';
	foreach ( $sites as $entry ) {
		$title = ! empty( $entry['title'] ) ? wp_specialchars_decode( $entry['title'], ENT_QUOTES ) : $entry['domain'];
		$out  .= '<tr><td><strong>' . esc_html( $title ) . '</strong><br><a href="' . esc_url( 'https://' . $entry['domain'] . '/' ) . '">' . esc_html( $entry['domain'] ) . '</a></td>'
			. '<td>' . research_web_hosting_desk_owners( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_edited( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_view( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_space( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_notices( $entry, $data ) . '</td>'
			. '<td>' . research_web_hosting_desk_action( $entry, $data ) . '</td></tr>';
	}
	return $out . '</tbody></table>';
}

/*
 * One node of the tree and everything under it, as an outline that opens and
 * closes without any script.  Returns the markup, how many sites are under
 * the node, and how many of those need someone.
 */
function research_web_hosting_desk_branch( $node, $below, $here, $data, $heading, $depth ) {
	$code  = isset( $node['code'] ) ? (string) $node['code'] : '';
	$mine  = isset( $here[ $code ] ) ? $here[ $code ] : array();
	$count = count( $mine );
	$needs = count( array_filter( $mine, 'research_web_hosting_desk_needs' ) );
	$inner = $mine ? research_web_hosting_desk_table( $mine, $data, $heading ) : '';
	// A tree that came out of a badly edited file could loop; ten levels is deeper than any institution.
	foreach ( ( $depth < 10 && isset( $below[ $code ] ) ) ? $below[ $code ] : array() as $child ) {
		list( $markup, $under, $wanting ) = research_web_hosting_desk_branch( $child, $below, $here, $data, $heading, $depth + 1 );
		$inner .= $markup;
		$count += $under;
		$needs += $wanting;
	}
	$said = sprintf( '%d %s', $count, 1 === $count ? 'site' : 'sites' );
	if ( $needs ) {
		$said .= sprintf( ', %d %s', $needs, 1 === $needs ? 'needs someone' : 'need someone' );
	}
	if ( 0 === $count ) {
		$inner = '<p class="description">' . esc_html( 'No sites here yet.' ) . '</p>' . $inner;
	}
	$open   = ( 0 === $depth || $needs || $count <= 12 ) ? ' open' : '';
	$markup = '<details class="rwh-desk-node"' . $open . '><summary><strong>' . esc_html( isset( $node['name'] ) ? $node['name'] : $code ) . '</strong> '
		. '<span class="description">' . esc_html( $said ) . '</span></summary>' . $inner . '</details>';
	return array( $markup, $count, $needs );
}

function research_web_hosting_desk_page() {
	$data  = research_web_hosting_desk_data();
	$sites = array();
	foreach ( ( $data && isset( $data['sites'] ) && is_array( $data['sites'] ) ) ? $data['sites'] : array() as $entry ) {
		if ( is_array( $entry ) && ! empty( $entry['domain'] ) ) {
			$sites[] = $entry;
		}
	}

	echo '<div class="wrap"><h1>' . esc_html( 'Sites you look after' ) . '</h1>';
	if ( ! $data ) {
		echo '<div class="notice notice-warning"><p>' . esc_html( 'The host has not written your list of sites yet.  It does so within the hour; the hosting team can run desk-refresh to do it now.' ) . '</p></div></div>';
		return;
	}
	echo '<style>.rwh-desk-node{margin:.75rem 0 .75rem 0}.rwh-desk-node .rwh-desk-node{margin-left:1.5rem}'
		. '.rwh-desk-node>summary{cursor:pointer;font-size:1.05rem;padding:.35rem 0}.rwh-desk-node>table{margin:.35rem 0 .75rem}'
		. '.rwh-desk-notices{margin:0}.rwh-desk-notices li{margin:0 0 .3rem}'
		. '.rwh-desk-dial{font-weight:600}.rwh-desk-dial::after{content:" ·"}.rwh-desk-dials{margin:.25rem 0 1rem;columns:2 22rem}'
		// The same widths in every table, so the columns line up down the outline.
		. '.rwh-desk-node table{table-layout:fixed}.rwh-desk-node th:nth-child(1){width:22%}.rwh-desk-node th:nth-child(2){width:13%}'
		. '.rwh-desk-node th:nth-child(3){width:10%}.rwh-desk-node th:nth-child(4){width:9%}.rwh-desk-node th:nth-child(5){width:11%}'
		. '.rwh-desk-node th:nth-child(7){width:9rem}.rwh-desk-node td{overflow-wrap:anywhere}</style>';

	$asked = isset( $_GET['asked'] ) ? sanitize_key( wp_unslash( $_GET['asked'] ) ) : ''; // phpcs:ignore
	if ( 'yes' === $asked ) {
		echo '<div class="notice notice-success"><p>' . esc_html( 'Asked.  The host acts on requests within a minute or two and records what it did below.  Reload this page to see it.' ) . '</p></div>';
	} elseif ( 'incomplete' === $asked ) {
		echo '<div class="notice notice-error"><p>' . esc_html( 'Nothing was asked: a hold needs a reason, and the site has to be one on the list.' ) . '</p></div>';
	} elseif ( 'soon' === $asked ) {
		echo '<div class="notice notice-error"><p>' . esc_html( 'Nothing was asked: that came a moment after your last request.  Wait a few seconds and send it again.' ) . '</p></div>';
	} elseif ( 'failed' === $asked ) {
		echo '<div class="notice notice-error"><p>' . esc_html( 'The request could not be written down, so nothing was asked.  Tell the hosting team.' ) . '</p></div>';
	}
	foreach ( isset( $data['checks'] ) && is_array( $data['checks'] ) ? $data['checks'] : array() as $check ) {
		echo '<div class="notice notice-warning"><p>' . esc_html( (string) $check ) . '</p></div>';
	}

	$roots = ( isset( $data['roots'] ) && is_array( $data['roots'] ) ) ? $data['roots'] : array();
	$nodes = ( isset( $data['nodes'] ) && is_array( $data['nodes'] ) ) ? $data['nodes'] : array();
	if ( ! empty( $data['cut'] ) && ! $roots ) {
		echo '<p>' . esc_html( 'No part of the tree of units names you yet, so there is nothing here to show.  The hosting team places people; ask them.' ) . '</p></div>';
		return;
	}

	$generated = ! empty( $data['generated'] ) ? strtotime( $data['generated'] ) : 0;
	echo '<p>' . esc_html( sprintf( '%d %s.  This list was written by the host %s ago.', count( $sites ), 1 === count( $sites ) ? 'site' : 'sites', $generated ? human_time_diff( $generated, time() ) : 'some time' ) ) . '  '
		. esc_html( research_web_hosting_desk_may_ask() ? 'You can ask for a site to be put on hold.' : 'Your account can look; asking for a hold takes an Editor account here.' ) . '</p>';

	echo research_web_hosting_desk_dials( $sites, $data ); // phpcs:ignore -- every value is escaped where the list is built.

	// The form for one hold, when someone has pressed "Ask for a hold".
	$hold = isset( $_GET['hold'] ) ? strtolower( sanitize_text_field( wp_unslash( $_GET['hold'] ) ) ) : ''; // phpcs:ignore
	if ( '' !== $hold && research_web_hosting_desk_may_ask() ) {
		echo '<div class="card" style="max-width:48rem"><h2>' . esc_html( 'Ask for a hold on ' . $hold ) . '</h2>'
			. '<p>' . esc_html( 'On hold, visitors get a holding page.  The site\'s own people can still sign in, are shown your reason, and can put things right.  Nothing is deleted.' ) . '</p>'
			. '<p><strong>' . esc_html( 'Nothing here writes to the site\'s owners.  Tell them yourself, straight away.' ) . '</strong></p>'
			. '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '">'
			. wp_nonce_field( 'research_web_hosting_desk_request', '_wpnonce', true, false )
			. '<input type="hidden" name="action" value="research_web_hosting_desk_request">'
			. '<input type="hidden" name="what" value="hold">'
			. '<input type="hidden" name="site" value="' . esc_attr( $hold ) . '">'
			. '<p><label for="rwh-desk-reason">' . esc_html( 'Why, in a sentence the site\'s owners can act on' ) . '</label><br>'
			. '<input type="text" id="rwh-desk-reason" name="reason" class="large-text" maxlength="500" required></p>'
			. '<p><button class="button button-primary">' . esc_html( 'Ask for the hold' ) . '</button> '
			. '<a class="button" href="' . esc_url( research_web_hosting_desk_url() ) . '">' . esc_html( 'Cancel' ) . '</a></p></form></div>';
	}

	// Sorting is done here, by links, so the page needs no script.
	$orderby = isset( $_GET['orderby'] ) ? sanitize_key( wp_unslash( $_GET['orderby'] ) ) : 'changed'; // phpcs:ignore
	$orderby = in_array( $orderby, array( 'domain', 'title', 'changed' ), true ) ? $orderby : 'changed';
	$order   = ( isset( $_GET['order'] ) && 'desc' === $_GET['order'] ) ? 'desc' : 'asc'; // phpcs:ignore
	usort(
		$sites,
		function ( $a, $b ) use ( $orderby, $order ) {
			// Sites that are not WordPress have no date; they go last either way.
			if ( 'changed' === $orderby && empty( $a['wordpress'] ) !== empty( $b['wordpress'] ) ) {
				return empty( $a['wordpress'] ) ? 1 : -1;
			}
			$left   = strtolower( (string) ( isset( $a[ $orderby ] ) ? $a[ $orderby ] : '' ) );
			$right  = strtolower( (string) ( isset( $b[ $orderby ] ) ? $b[ $orderby ] : '' ) );
			$result = strcmp( $left, $right );
			if ( 0 === $result ) {
				$result = strcmp( (string) $a['domain'], (string) $b['domain'] );
			}
			return 'desc' === $order ? -$result : $result;
		}
	);
	$heading = function ( $key, $text ) use ( $orderby, $order ) {
		$next  = ( $orderby === $key && 'asc' === $order ) ? 'desc' : 'asc';
		$arrow = $orderby === $key ? ( 'asc' === $order ? ' ▲' : ' ▼' ) : '';
		return '<a href="' . esc_url( research_web_hosting_desk_url( array( 'orderby' => $key, 'order' => $next ) ) ) . '">' . esc_html( $text . $arrow ) . '</a>';
	};

	if ( ! $nodes ) {
		// A list from before the host kept a tree: one table, as it was.
		echo research_web_hosting_desk_table( $sites, $data, $heading ); // phpcs:ignore -- every value is escaped where the table is built.
	} else {
		$below = array();
		$known = array();
		foreach ( $nodes as $node ) {
			if ( is_array( $node ) && isset( $node['code'] ) ) {
				$below[ isset( $node['parent'] ) ? (string) $node['parent'] : '' ][] = $node;
				$known[ (string) $node['code'] ]                                     = $node;
			}
		}
		$here = array();
		foreach ( $sites as $entry ) {
			$here[ isset( $entry['node'] ) ? (string) $entry['node'] : '' ][] = $entry;
		}
		foreach ( $roots as $root ) {
			$code = isset( $root['code'] ) ? (string) $root['code'] : '';
			if ( ! isset( $known[ $code ] ) ) {
				continue;
			}
			// Where this part sits: the names of what is above it, and nothing else about them.
			if ( ! empty( $root['above'] ) && is_array( $root['above'] ) ) {
				echo '<p class="description">' . esc_html( 'Part of ' . implode( ' › ', array_map( 'strval', $root['above'] ) ) ) . '</p>';
			}
			list( $markup ) = research_web_hosting_desk_branch( $known[ $code ], $below, $here, $data, $heading, 0 );
			echo $markup; // phpcs:ignore -- every value is escaped where the outline is built.
		}
		if ( ! empty( $data['night'] ) ) {
			echo '<p class="description">' . esc_html( 'What the host has to say comes from its nightly check of every site, last run ' . $data['night'] . '.' ) . '</p>';
		}
		// A person's word, written down at the host; nothing tests it.
		if ( ! empty( $data['rehearsed'] ) ) {
			echo '<p class="description">' . esc_html( 'Rebuilding this host from its backups was last rehearsed on ' . $data['rehearsed'] . '.' ) . '</p>';
		}
	}

	// What the host did with what was asked here, newest first.  Where the
	// host cuts a list per person it cuts this too, and the cut one is shown.
	$results = ! empty( $data['cut'] ) ? $data : research_web_hosting_desk_read( 'results.json' );
	$results = ( $results && isset( $results['results'] ) && is_array( $results['results'] ) ) ? array_slice( array_reverse( $results['results'] ), 0, 15 ) : array();
	if ( $results ) {
		echo '<h2>' . esc_html( 'What was asked here, and what the host did' ) . '</h2><table class="widefat striped"><thead><tr><th>'
			. esc_html( 'When' ) . '</th><th>' . esc_html( 'Who' ) . '</th><th>' . esc_html( 'Asked for' ) . '</th><th>' . esc_html( 'Outcome' ) . '</th></tr></thead><tbody>';
		foreach ( $results as $result ) {
			$done = isset( $result['outcome'] ) && 'done' === $result['outcome'];
			echo '<tr><td>' . esc_html( isset( $result['at'] ) ? $result['at'] : '' ) . '</td>'
				. '<td>' . esc_html( isset( $result['by'] ) ? $result['by'] : '' ) . '</td>'
				. '<td>' . esc_html( ( isset( $result['action'] ) && 'release' === $result['action'] ? 'Release of ' : 'A hold on ' ) . ( isset( $result['site'] ) ? $result['site'] : '' ) ) . '</td>'
				. '<td>' . ( $done ? esc_html( 'Done' ) : '<strong>' . esc_html( 'Refused' ) . '</strong>' ) . esc_html( ! empty( $result['detail'] ) ? ': ' . $result['detail'] : '' ) . '</td></tr>';
		}
		echo '</tbody></table>';
	}
	echo '</div>';
}
