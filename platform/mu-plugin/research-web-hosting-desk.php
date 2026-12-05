<?php
/**
 * Plugin Name: Research Web Hosting desk
 * Description: The list of every site on this host, for the people who look after them.  Installed by the hosting team on one site only; it cannot be switched off from the dashboard.
 * Version: 1
 *
 * This draws a page.  It has no power over any site, this one included.
 *
 * The list it shows is written by the host, as root, into a folder only this
 * site can read.  When someone here asks for a site to be put on hold, this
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
		if ( ! research_web_hosting_desk_may_ask() ) {
			wp_die( esc_html( 'Your account here can look at the list but cannot ask for a hold.' ), '', array( 'response' => 403 ) );
		}
		check_admin_referer( 'research_web_hosting_desk_request' );
		$site   = isset( $_POST['site'] ) ? strtolower( sanitize_text_field( wp_unslash( $_POST['site'] ) ) ) : '';
		$what   = ( isset( $_POST['what'] ) && 'release' === $_POST['what'] ) ? 'release' : 'hold';
		$reason = isset( $_POST['reason'] ) ? sanitize_text_field( wp_unslash( $_POST['reason'] ) ) : '';
		$data   = research_web_hosting_desk_read( 'sites.json' );
		$known  = false;
		foreach ( ( $data && isset( $data['sites'] ) && is_array( $data['sites'] ) ) ? $data['sites'] : array() as $entry ) {
			if ( isset( $entry['domain'] ) && $entry['domain'] === $site ) {
				$known = true;
			}
		}
		if ( ! $known || ( 'hold' === $what && '' === $reason ) ) {
			wp_safe_redirect( research_web_hosting_desk_url( array( 'asked' => 'incomplete' ) ) );
			exit;
		}
		$request = array(
			'action' => $what,
			'site'   => $site,
			'reason' => $reason,
			'by'     => wp_get_current_user()->user_email,
			'at'     => gmdate( 'Y-m-d\TH:i:s\Z' ),
		);
		$file    = RESEARCH_WEB_HOSTING_DESK_DIR . '/requests/' . gmdate( 'Ymd\THis' ) . '-' . wp_generate_password( 12, false ) . '.json';
		$written = false !== @file_put_contents( $file, wp_json_encode( $request ) ); // phpcs:ignore
		wp_safe_redirect( research_web_hosting_desk_url( array( 'asked' => $written ? 'yes' : 'failed' ) ) );
		exit;
	}
);

function research_web_hosting_desk_owners( $entry ) {
	$owners = array();
	foreach ( isset( $entry['people'] ) && is_array( $entry['people'] ) ? $entry['people'] : array() as $person ) {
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

function research_web_hosting_desk_page() {
	$data  = research_web_hosting_desk_read( 'sites.json' );
	$sites = ( $data && isset( $data['sites'] ) && is_array( $data['sites'] ) ) ? $data['sites'] : array();

	echo '<div class="wrap"><h1>' . esc_html( 'Sites on this host' ) . '</h1>';
	if ( ! $data ) {
		echo '<div class="notice notice-warning"><p>' . esc_html( 'The host has not written the list of sites yet.  It does so within the hour; the hosting team can run desk-refresh to do it now.' ) . '</p></div></div>';
		return;
	}

	$asked = isset( $_GET['asked'] ) ? sanitize_key( wp_unslash( $_GET['asked'] ) ) : ''; // phpcs:ignore
	if ( 'yes' === $asked ) {
		echo '<div class="notice notice-success"><p>' . esc_html( 'Asked.  The host acts on requests within a minute or two and records what it did below.  Reload this page to see it.' ) . '</p></div>';
	} elseif ( 'incomplete' === $asked ) {
		echo '<div class="notice notice-error"><p>' . esc_html( 'Nothing was asked: a hold needs a reason, and the site has to be one on the list.' ) . '</p></div>';
	} elseif ( 'failed' === $asked ) {
		echo '<div class="notice notice-error"><p>' . esc_html( 'The request could not be written down, so nothing was asked.  Tell the hosting team.' ) . '</p></div>';
	}

	$generated = ! empty( $data['generated'] ) ? strtotime( $data['generated'] ) : 0;
	echo '<p>' . esc_html( sprintf( '%d sites.  This list was written by the host %s ago.', count( $sites ), $generated ? human_time_diff( $generated, time() ) : 'some time' ) ) . '  '
		. esc_html( research_web_hosting_desk_may_ask() ? 'You can ask for a site to be put on hold.' : 'Your account can look; asking for a hold takes an Editor account here.' ) . '</p>';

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

	echo '<table class="widefat striped"><thead><tr>'
		. '<th>' . $heading( 'title', 'Site' ) . ' / ' . $heading( 'domain', 'address' ) . '</th>'
		. '<th>' . esc_html( 'Who runs it' ) . '</th>'
		. '<th>' . $heading( 'changed', 'Last edited' ) . '</th>'
		. '<th>' . esc_html( 'In view' ) . '</th>'
		. '<th>' . esc_html( 'Sign-in' ) . '</th>'
		. '<th></th></tr></thead><tbody>';
	foreach ( $sites as $entry ) {
		if ( empty( $entry['domain'] ) ) {
			continue;
		}
		$title = ! empty( $entry['title'] ) ? wp_specialchars_decode( $entry['title'], ENT_QUOTES ) : $entry['domain'];
		echo '<tr><td><strong>' . esc_html( $title ) . '</strong><br><a href="' . esc_url( 'https://' . $entry['domain'] . '/' ) . '">' . esc_html( $entry['domain'] ) . '</a></td>'
			. '<td>' . research_web_hosting_desk_owners( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_edited( $entry ) . '</td>'
			. '<td>' . research_web_hosting_desk_view( $entry ) . '</td>'
			. '<td>' . esc_html( ! empty( $entry['sign_in'] ) ? $entry['sign_in'] : '' ) . '</td>'
			. '<td>' . research_web_hosting_desk_action( $entry, $data ) . '</td></tr>';
	}
	echo '</tbody></table>';

	// What the host did with what was asked here, newest first.
	$results = research_web_hosting_desk_read( 'results.json' );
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
