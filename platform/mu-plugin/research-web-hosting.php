<?php
/**
 * Plugin Name: Research Web Hosting platform rules
 * Description: Rules every site on this platform carries.  Installed and updated by the hosting team; it cannot be switched off from the dashboard.
 * Version: 21
 * License: GPL-2.0-or-later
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

/*
 * The common bar: one quiet line across the top of every site on the host,
 * saying whose building this is and how to find the others.  What it says
 * comes from a single file on the host, so changing it changes every site at
 * once.  No file, no bar.
 *
 * It is drawn by the server, not by a script, so it is there for every
 * visitor, cannot flash in late, and costs no extra request.  It sits in the
 * ordinary flow of the page rather than sticking to the top, so it cannot
 * collide with a theme's own header or with the dashboard's toolbar.
 */
function research_web_hosting_bar() {
	static $bar = null;
	if ( null !== $bar ) {
		return $bar;
	}
	$bar  = false;
	$file = '/etc/research-web-hosting-bar.json';
	if ( is_readable( $file ) ) {
		$data = json_decode( (string) file_get_contents( $file ), true );
		if ( is_array( $data ) && ! empty( $data['label'] ) ) {
			// A host can carry a site that is not part of the family the bar
			// describes.  Sites named under "except" go without it.
			$host   = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
			$except = isset( $data['except'] ) && is_array( $data['except'] ) ? $data['except'] : array();
			if ( ! in_array( $host, $except, true ) ) {
				$bar = $data;
			}
		}
	}
	return $bar;
}

add_action(
	'wp_body_open',
	function () {
		$bar = research_web_hosting_bar();
		if ( ! $bar ) {
			return;
		}
		$label = esc_html( $bar['label'] );
		if ( ! empty( $bar['url'] ) ) {
			$label = '<a href="' . esc_url( $bar['url'] ) . '">' . $label . '</a>';
		}
		$parts = array( '<strong>' . $label . '</strong>' );
		if ( ! empty( $bar['notice'] ) ) {
			$parts[] = '<span class="rwh-bar-notice">' . esc_html( $bar['notice'] ) . '</span>';
		}
		$links = array();
		if ( ! empty( $bar['links'] ) && is_array( $bar['links'] ) ) {
			foreach ( $bar['links'] as $link ) {
				if ( is_array( $link ) && ! empty( $link['text'] ) && ! empty( $link['url'] ) ) {
					$links[] = '<a href="' . esc_url( $link['url'] ) . '">' . esc_html( $link['text'] ) . '</a>';
				}
			}
		}
		// The two documents people accept at sign-in are the same two a visitor
		// may want to read, so when the host has switched the terms on they are
		// in the bar too, in the same file's words and nowhere to drift from.
		// Text, not icons: an icon alone needs a label to be understood and a
		// 24-pixel target to be pressed, which makes it larger than two words.
		$policy = array();
		$asked  = research_web_hosting_terms();
		if ( $asked ) {
			$policy[] = '<a href="' . esc_url( $asked['links']['terms'] ) . '">' . esc_html__( 'Terms' ) . '</a>';
			$policy[] = '<a href="' . esc_url( $asked['links']['privacy'] ) . '">' . esc_html__( 'Privacy' ) . '</a>';
		}
		// The accessibility statement is not accepted by anyone, so it is not in
		// the terms file; the bar's own file names it, over https, or it is absent.
		if ( ! empty( $bar['accessibility'] ) && is_string( $bar['accessibility'] ) && 0 === strpos( $bar['accessibility'], 'https://' ) ) {
			$policy[] = '<a href="' . esc_url( $bar['accessibility'] ) . '">' . esc_html__( 'Accessibility' ) . '</a>';
		}
		if ( $links || $policy ) {
			$parts[] = '<span class="rwh-bar-links">' . implode( ' ', $links )
				. ( $policy ? '<span class="rwh-bar-policy">' . implode( ' ', $policy ) . '</span>' : '' ) . '</span>';
		}
		echo '<style>'
			. '.rwh-bar{all:initial;display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;align-items:baseline;'
			. 'box-sizing:border-box;width:100%;padding:.4rem 1rem;background:#1f2328;color:#f3f4f6;'
			. 'font:400 .875rem/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}'
			. '.rwh-bar *{all:unset;font:inherit;color:inherit}'
			. '.rwh-bar strong{font-weight:600}'
			. '.rwh-bar a{text-decoration:underline;text-underline-offset:.15em;cursor:pointer}'
			. '.rwh-bar a:focus-visible{outline:2px solid #fff;outline-offset:2px}'
			. '.rwh-bar-notice{color:#ffd88a}'
			. '.rwh-bar-links{display:flex;gap:1rem;margin-left:auto}'
			. '.rwh-bar-policy{display:flex;gap:1rem;font-size:.75rem;opacity:.85}'
			. '@media print{.rwh-bar{display:none}}'
			. '</style>';
		echo '<div class="rwh-bar" role="region" aria-label="' . esc_attr__( 'About this site’s host' ) . '">'
			. implode( '', $parts ) . '</div>';
	},
	1
);

/*
 * Page-view counting, if the host has it.  One file on the host names the
 * counting service and gives each site its own identifier there; a site the
 * file does not list is not counted.  The service is expected to be a
 * self-hosted, cookieless one (the tag below is Umami's), so there is no
 * consent banner to add and nothing follows a visitor between sites.
 *
 * The file names the script one of two ways.  "/_count/script.js" means the
 * host has its own counting service and every site passes page views to it
 * through the site's own address (see host-prepare --counting): the visitor's
 * browser talks to nobody but the site it is reading.  A full https address
 * means the browser fetches the script from, and reports to, that other
 * host directly.
 *
 * People who are signed in are not counted: an editor reloading their own
 * page forty times is not readership.
 */
add_action(
	'wp_head',
	function () {
		if ( is_user_logged_in() || is_preview() ) {
			return;
		}
		$file = '/etc/research-web-hosting-analytics.json';
		if ( ! is_readable( $file ) ) {
			return;
		}
		$data = json_decode( (string) file_get_contents( $file ), true );
		$host = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
		if ( ! is_array( $data ) || empty( $data['script'] ) || empty( $data['sites'][ $host ] ) ) {
			return;
		}
		$id = (string) $data['sites'][ $host ];
		if ( ! preg_match( '/^[0-9a-f-]{36}$/i', $id ) ) {
			return;
		}
		$through = '/_count/script.js' === $data['script'];
		if ( ! $through && 0 !== strpos( (string) $data['script'], 'https://' ) ) {
			return;
		}
		printf(
			'<script defer src="%s" data-website-id="%s" data-domains="%s" data-do-not-track="true"%s></script>' . "\n",
			esc_url( $through ? home_url( '/_count/script.js' ) : $data['script'] ),
			esc_attr( $id ),
			esc_attr( $host ),
			$through ? ' data-host-url="' . esc_url( home_url( '/_count' ) ) . '"' : '' // phpcs:ignore WordPress.Security.EscapeOutput
		);
	},
	20
);

/*
 * What a theme's own stylesheet gets wrong as it comes.  A theme is drawn for
 * everyone, and now and then one of its rules is wrong for a page built from
 * WordPress's own blocks.  The correction is printed here, on the pages of
 * sites that are on that theme and on no others, so every such site has it
 * and none has to be visited.  The catalog says why beside the theme
 * (`styles_why`); a theme named here and not there fails a test.
 *
 * Kadence, at windows 1,520 pixels wide and up, pulls every wide block 115
 * pixels out past the text on both sides.  That is right for a wide block
 * among the text.  A wide block inside a full-width one, which is how a front
 * page's opening band is usually built, is pulled off the left of the screen,
 * and one inside that is pulled again.  The two rules below give those back
 * their place and leave a wide block among the text as the theme draws it.
 * The second has to come after the first.
 *
 * Only plain declarations: nothing here is fetched, and nothing comes from a
 * site or a person.  Look again when the catalog's checked version of the
 * theme moves.
 */
function research_web_hosting_theme_styles() {
	return array(
		'kadence' => '@media (min-width:1520px){'
			. '.wp-site-blocks .content-container .alignfull .alignwide{margin-left:auto;margin-right:auto;width:auto;max-width:var(--global-content-wide-width)}'
			. '.wp-site-blocks .content-container .alignwide .alignwide{margin-left:0;margin-right:0;width:auto;max-width:100%}'
			. '}',
	);
}

add_action(
	'wp_head',
	function () {
		$styles = research_web_hosting_theme_styles();
		// The parent's name, so a child theme of one named here is put right too.
		$theme = (string) get_template();
		if ( isset( $styles[ $theme ] ) ) {
			echo '<style id="research-web-hosting-theme">' . $styles[ $theme ] . '</style>' . "\n"; // phpcs:ignore WordPress.Security.EscapeOutput
		}
	},
	99
);

/*
 * The central off-switch.  One file on the host lists plugins and themes the
 * hosting team has switched off everywhere, usually because a vulnerability
 * has been announced and no fixed version exists yet.  Nothing is removed and
 * no site's own settings are changed: a listed plugin is simply left out when
 * WordPress loads plugins, and a listed theme stands down for the default
 * one.  Take the entry off the list and each site is exactly as it was.
 *
 * The web server separately refuses requests for the listed code's own
 * files; see fleet-block.
 */
function research_web_hosting_blocked( $kind ) {
	static $blocked = null;
	if ( null === $blocked ) {
		$blocked = array( 'plugins' => array(), 'themes' => array() );
		$file    = '/etc/research-web-hosting-blocked.json';
		if ( is_readable( $file ) ) {
			$data = json_decode( (string) file_get_contents( $file ), true );
			foreach ( array( 'plugins', 'themes' ) as $key ) {
				if ( isset( $data[ $key ] ) && is_array( $data[ $key ] ) ) {
					$blocked[ $key ] = $data[ $key ];
				}
			}
		}
	}
	return $blocked[ $kind ];
}

add_filter(
	'option_active_plugins',
	function ( $plugins ) {
		$blocked = research_web_hosting_blocked( 'plugins' );
		if ( ! $blocked || ! is_array( $plugins ) ) {
			return $plugins;
		}
		$kept = array();
		foreach ( $plugins as $plugin ) {
			// "contact-form-7/wp-contact-form-7.php" belongs to "contact-form-7";
			// a single-file plugin "hello.php" is known as "hello".
			$slug = false === strpos( $plugin, '/' ) ? basename( $plugin, '.php' ) : dirname( $plugin );
			if ( ! isset( $blocked[ $slug ] ) ) {
				$kept[] = $plugin;
			}
		}
		return $kept;
	}
);

function research_web_hosting_theme_fallback( $theme ) {
	$blocked = research_web_hosting_blocked( 'themes' );
	if ( ! $blocked || ! isset( $blocked[ $theme ] ) || ! defined( 'WP_DEFAULT_THEME' ) ) {
		return $theme;
	}
	if ( isset( $blocked[ WP_DEFAULT_THEME ] ) || ! is_dir( WP_CONTENT_DIR . '/themes/' . WP_DEFAULT_THEME ) ) {
		return $theme;
	}
	return WP_DEFAULT_THEME;
}
add_filter( 'option_template', 'research_web_hosting_theme_fallback' );
add_filter( 'option_stylesheet', 'research_web_hosting_theme_fallback' );

add_action(
	'admin_notices',
	function () {
		$screen = function_exists( 'get_current_screen' ) ? get_current_screen() : null;
		if ( ! $screen || ! in_array( $screen->id, array( 'plugins', 'themes', 'dashboard' ), true ) ) {
			return;
		}
		$lines = array();
		foreach ( research_web_hosting_blocked( 'plugins' ) as $slug => $reason ) {
			if ( is_dir( WP_PLUGIN_DIR . '/' . $slug ) || is_file( WP_PLUGIN_DIR . '/' . $slug . '.php' ) ) {
				$lines[] = '<strong>' . esc_html( $slug ) . '</strong> — ' . esc_html( $reason );
			}
		}
		foreach ( research_web_hosting_blocked( 'themes' ) as $slug => $reason ) {
			if ( is_dir( WP_CONTENT_DIR . '/themes/' . $slug ) ) {
				$lines[] = '<strong>' . esc_html( $slug ) . '</strong> — ' . esc_html( $reason );
			}
		}
		if ( $lines ) {
			echo '<div class="notice notice-warning"><p>'
				. esc_html__( 'The hosting team has switched the following off on every site for now.  Nothing has been removed, and it will come back by itself when the problem is fixed.' )
				. '</p><ul style="list-style:disc;margin-left:1.5em"><li>' . implode( '</li><li>', $lines ) . '</li></ul></div>';
		}
	}
);

/*
 * Signals: watch the house, not the people.
 *
 * A few things change how safe a site is: who holds which role, which code
 * is switched on, which code was changed.  They are rare, and each one is
 * worth a line.  When one happens the site says so twice, to the host's own
 * log and nowhere else.
 *
 *   - The signal says what happened and nothing about who: "a role was set
 *     to editor", "a plugin was switched on".  This is the line a security
 *     team may be sent.
 *   - The kept line is the same with the accounts involved added.  It stays
 *     on the host, where only root can read it, for the day an incident has
 *     to be looked into, and is thrown away after a few weeks.
 *
 * Neither line says which site this is.  The host works that out from which
 * account wrote it, so one site cannot write another's.  See event-collect.
 *
 * "origin" is "host" for a change made from the host's command line, which
 * is where the hosting team's own tools work, and "web" for one made through
 * the dashboard.  Nothing a site's owners are given can change a role from
 * the dashboard, so a role change with origin "web" deserves a look.
 *
 * What people write, edit and read is not here, and is not to be added.
 */
function research_web_hosting_signal( $event, $facts = array(), $kept = array() ) {
	if ( ! function_exists( 'syslog' ) ) {
		return;
	}
	$line = array(
		'id'     => bin2hex( random_bytes( 8 ) ),
		'event'  => $event,
		'origin' => ( 'cli' === PHP_SAPI ) ? 'host' : 'web',
	) + $facts;
	foreach ( array( 'rwh-signal' => $line, 'rwh-audit' => $line + $kept ) as $name => $data ) {
		openlog( $name, LOG_NDELAY, LOG_USER );
		syslog( LOG_NOTICE, (string) wp_json_encode( $data ) );
		closelog();
	}
}

// The accounts involved: whose role it was, and who was signed in.  Kept on the host only.
function research_web_hosting_signal_people( $user_id = 0 ) {
	$subject = $user_id ? get_userdata( $user_id ) : false;
	$actor   = function_exists( 'wp_get_current_user' ) ? wp_get_current_user() : false;
	return array(
		'account' => $subject ? $subject->user_login : '',
		'by'      => ( $actor && $actor->exists() ) ? $actor->user_login : '',
	);
}

add_action(
	'set_user_role',
	function ( $user_id, $role, $old_roles ) {
		// Also how a new account arrives: a role set where there was none.
		research_web_hosting_signal(
			'role_set',
			array(
				'role' => (string) $role,
				'was'  => implode( ',', (array) $old_roles ),
			),
			research_web_hosting_signal_people( $user_id )
		);
	},
	10,
	3
);
add_action(
	'add_user_role',
	function ( $user_id, $role ) {
		research_web_hosting_signal( 'role_added', array( 'role' => (string) $role ), research_web_hosting_signal_people( $user_id ) );
	},
	10,
	2
);
add_action(
	'remove_user_role',
	function ( $user_id, $role ) {
		research_web_hosting_signal( 'role_removed', array( 'role' => (string) $role ), research_web_hosting_signal_people( $user_id ) );
	},
	10,
	2
);
add_action(
	'delete_user',
	function ( $user_id ) {
		$user = get_userdata( $user_id );
		research_web_hosting_signal( 'account_deleted', array( 'was' => $user ? implode( ',', (array) $user->roles ) : '' ), research_web_hosting_signal_people( $user_id ) );
	}
);
add_action(
	'activated_plugin',
	function ( $plugin ) {
		research_web_hosting_signal( 'plugin_on', array( 'plugin' => strtok( (string) $plugin, '/' ) ), research_web_hosting_signal_people() );
	}
);
add_action(
	'deactivated_plugin',
	function ( $plugin ) {
		research_web_hosting_signal( 'plugin_off', array( 'plugin' => strtok( (string) $plugin, '/' ) ), research_web_hosting_signal_people() );
	}
);
add_action(
	'switch_theme',
	function ( $name, $theme ) {
		research_web_hosting_signal( 'theme_switched', array( 'theme' => is_object( $theme ) ? $theme->get_stylesheet() : (string) $name ), research_web_hosting_signal_people() );
	},
	10,
	2
);
add_action(
	'upgrader_process_complete',
	function ( $upgrader, $extra ) {
		// Code installed or updated.  On this platform that is the nightly update, from the host.
		research_web_hosting_signal(
			'code_changed',
			array(
				'kind'   => isset( $extra['type'] ) ? (string) $extra['type'] : '',
				'action' => isset( $extra['action'] ) ? (string) $extra['action'] : '',
			),
			research_web_hosting_signal_people()
		);
	},
	10,
	2
);

/*
 * A site on hold.  The hosting team can take one site out of public view
 * without removing anything from it (see site-hold).  While the hold lasts,
 * a visitor gets a holding page and a "try again later" answer, and the
 * site's own people sign in as usual, see the site as it is, and put right
 * whatever was wrong.  They are told the reason on every dashboard page.
 *
 * The decision is made here and not in the web server because only WordPress
 * knows whether the person asking is really signed in; anything the web
 * server could check, a visitor could forge.  So while the hold lasts the
 * web server hands out nothing of the site's own by itself: pages, uploads,
 * loose files, and the files of its themes and plugins all come this way.
 * A visitor gets the holding page for every one of them.  For one of the
 * site's own people, a request for a file is answered by telling the web
 * server which file to send, and it sends it.
 *
 * Which site this is comes from the web server's own name for it, which a
 * visitor cannot change, not from an address in the request.
 *
 * Campus only (site-hold --campus-only) is the softer step, and the web
 * server decides all of it: someone on the networks the hosting team named
 * gets the site as it is, and everyone else is turned away before WordPress
 * is asked anything.  So a campus-only site is not on hold here.  Nobody is
 * shown the holding page, because whoever reaches WordPress at all is on
 * campus, and for them the site is simply up.  All that is done here is to
 * tell the site's own people on their dashboard, since from campus nothing
 * else would.
 */

// What the host says about this site, from the one file this site may read: false, or what site-hold wrote.
function research_web_hosting_hold_notice() {
	static $notice = null;
	if ( null !== $notice ) {
		return $notice;
	}
	$notice = false;
	$name   = isset( $_SERVER['SERVER_NAME'] ) ? strtolower( (string) $_SERVER['SERVER_NAME'] ) : '';
	if ( preg_match( '/^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$/', $name ) ) {
		$file = '/etc/research-web-hosting-held.d/' . $name . '.json';
		if ( is_readable( $file ) ) {
			$data = json_decode( (string) file_get_contents( $file ), true );
			if ( is_array( $data ) ) {
				$notice = $data;
			}
		}
	}
	return $notice;
}

// Campus only: what site-hold wrote, or false.  Only a plain true counts, and a closed site is closed whatever else is said.
function research_web_hosting_campus_only() {
	$notice = research_web_hosting_hold_notice();
	return is_array( $notice ) && isset( $notice['campus'] ) && true === $notice['campus'] && empty( $notice['closed'] ) ? $notice : false;
}

// On hold: what site-hold wrote, or false.  Everything below that holds a site asks this, so none of it touches a campus-only one.
function research_web_hosting_hold() {
	return research_web_hosting_campus_only() ? false : research_web_hosting_hold_notice();
}

// Anyone who can write on this site is one of its own people.
function research_web_hosting_hold_lets_in() {
	return is_user_logged_in() && current_user_can( 'edit_posts' );
}

function research_web_hosting_hold_page() {
	status_header( 503 );
	nocache_headers();
	header( 'Retry-After: 3600' );
	header( 'X-Robots-Tag: noindex' );
	header( 'Content-Type: text/html; charset=utf-8' );
	$name = esc_html( wp_specialchars_decode( (string) get_option( 'blogname' ), ENT_QUOTES ) );
	echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
		. '<meta name="viewport" content="width=device-width, initial-scale=1"><title>' . $name . ': temporarily unavailable</title>'
		. '<style>body{font:1.1rem/1.6 system-ui,sans-serif;max-width:34rem;margin:18vh auto;padding:0 1.5rem;color:#222;background:#fff}h1{font-size:1.5rem}</style>'
		. '</head><body><h1>' . $name . ' is temporarily unavailable</h1>'
		. '<p>This site has been taken out of view for now.  Nothing has been removed from it.</p>'
		. '<p>If you help run this site, <a href="' . esc_url( wp_login_url() ) . '">sign in</a> to see why.</p>'
		. '</body></html>';
	exit;
}

// The file a request names, as a path inside this site, or '' if it names none
// that may be handed over.  Never a script, a backup or a dotfile, and never
// anything outside the site's own folder, whatever a link in it points at.
function research_web_hosting_hold_file() {
	$asked = isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_parse_url( (string) $_SERVER['REQUEST_URI'], PHP_URL_PATH ) : '';
	$path  = rawurldecode( $asked );
	if ( '' === $path || false !== strpos( $path, "\0" ) || preg_match( '#(^|/)\.#', $path ) ) {
		return '';
	}
	if ( preg_match( '/\.(php|phar|phtml|pl|py|cgi|sql|bak|old|orig|swp)$/i', $path ) ) {
		return '';
	}
	$root = realpath( ABSPATH );
	$file = realpath( ABSPATH . ltrim( $path, '/' ) );
	if ( ! $root || ! $file || 0 !== strpos( $file, $root . '/' ) || ! is_file( $file ) ) {
		return '';
	}
	return substr( $file, strlen( $root ) );
}

add_action(
	'template_redirect',
	function () {
		if ( ! research_web_hosting_hold() ) {
			return;
		}
		if ( ! research_web_hosting_hold_lets_in() ) {
			research_web_hosting_hold_page();
		}
		$file = research_web_hosting_hold_file();
		if ( '' !== $file ) {
			// Leave the kind of file for the web server to say; it knows them all.
			ini_set( 'default_mimetype', '' ); // phpcs:ignore
			header_remove( 'Content-Type' );
			nocache_headers();
			header( 'X-Accel-Redirect: /research-web-hosting-held' . implode( '/', array_map( 'rawurlencode', explode( '/', $file ) ) ) );
			exit;
		}
	},
	0 // Before pages, feeds, sitemaps and anything a plugin answers here.
);
add_filter(
	'rest_authentication_errors',
	function ( $result ) {
		if ( ! research_web_hosting_hold() || research_web_hosting_hold_lets_in() ) {
			return $result;
		}
		// A page one of the site's own people is looking at may ask this
		// interface a question without the token that would sign the request.
		// WordPress then answers as it would a stranger, with public things
		// only.  That is all right here: the cookie shows who is asking.
		$known = wp_validate_auth_cookie( '', 'logged_in' );
		if ( $known && user_can( $known, 'edit_posts' ) ) {
			return $result;
		}
		return new WP_Error( 'site_on_hold', 'This site is temporarily unavailable.', array( 'status' => 503 ) );
	},
	200 // After WordPress has settled who, if anyone, is signed in.
);
add_action(
	'admin_init',
	function () {
		// Requests plugins answer for visitors who are not signed in.  The
		// one a held site still needs is the return from campus sign-in.
		if ( wp_doing_ajax() && research_web_hosting_hold() && ! research_web_hosting_hold_lets_in() ) {
			$action = isset( $_REQUEST['action'] ) ? (string) $_REQUEST['action'] : '';
			if ( 'openid-connect-authorize' !== $action ) {
				status_header( 503 );
				exit;
			}
		}
	},
	0
);
add_action(
	'pre_comment_on_post',
	function () {
		if ( research_web_hosting_hold() && ! research_web_hosting_hold_lets_in() ) {
			wp_die( 'This site is temporarily unavailable.', '', array( 'response' => 503 ) );
		}
	}
);
add_filter(
	'login_message',
	function ( $message ) {
		if ( research_web_hosting_hold() ) {
			$message .= '<p class="message">' . esc_html( 'This site is on hold.  If you help run it, sign in to see why.' ) . '</p>';
		}
		return $message;
	},
	20
);
add_action(
	'admin_notices',
	function () {
		$hold = research_web_hosting_hold();
		if ( ! $hold ) {
			return;
		}
		$reason = isset( $hold['reason'] ) ? (string) $hold['reason'] : '';
		echo '<div class="notice notice-error"><p><strong>'
			. esc_html( 'This site is on hold.' ) . '</strong>  '
			. esc_html( 'Visitors see a holding page instead of the site, and none of its pictures or files.  You still see all of it, as it is, while you are signed in.  Nothing has been removed.' )
			. '</p><p>' . esc_html( 'The hosting team gave this reason: ' ) . '<em>' . esc_html( $reason ) . '</em></p><p>'
			. esc_html( 'When it is put right, write to the hosting team and they will release the site.  You cannot release it from here.' )
			. '</p></div>';
	}
);
add_action(
	'admin_notices',
	function () {
		// A campus-only site looks ordinary from campus, so its own people are told here, with the reason and the day.
		$campus = research_web_hosting_campus_only();
		if ( ! $campus ) {
			return;
		}
		$reason = isset( $campus['reason'] ) ? trim( (string) $campus['reason'] ) : '';
		$since  = isset( $campus['since'] ) && preg_match( '/^\d{4}-\d{2}-\d{2}/', (string) $campus['since'], $day ) ? $day[0] : '';
		$said   = 'This site can be reached only from the campus network' . ( '' !== $since ? ' since ' . $since : '' );
		$said  .= '' !== $reason ? ': ' . $reason . ( preg_match( '/[.!?]$/', $reason ) ? '' : '.' ) : '.';
		echo '<div class="notice notice-warning"><p>' . esc_html( $said . '  The hosting team can lift it.' ) . '</p></div>';
	}
);
add_action(
	'admin_bar_menu',
	function ( $bar ) {
		// The site looks ordinary to its own people, so say so where they will see it.
		if ( research_web_hosting_hold() ) {
			$bar->add_node(
				array(
					'id'    => 'research-web-hosting-hold',
					'title' => esc_html( 'On hold: visitors cannot see this site' ),
					'href'  => admin_url(),
					'meta'  => array( 'class' => 'research-web-hosting-hold' ),
				)
			);
		}
	},
	100
);

/*
 * Campus sign-in.  A site connected by the platform's site-sso tool carries
 * this constant in wp-config.php, and from then on has one way in.
 *
 * Passwords are switched off here rather than in the sign-in plugin, so the
 * rule holds even if that plugin is deactivated, blocked or broken: the site
 * then has no way in at all until the hosting team fixes it from the host,
 * which is the safe way to fail.  Nobody holds a password to these accounts
 * anyway; this makes sure guessing one, or resetting one by email, cannot
 * become a second door.
 */
if ( defined( 'RESEARCH_WEB_HOSTING_SSO' ) && RESEARCH_WEB_HOSTING_SSO ) {
	remove_filter( 'authenticate', 'wp_authenticate_username_password', 20 );
	remove_filter( 'authenticate', 'wp_authenticate_email_password', 20 );
	add_filter( 'allow_password_reset', '__return_false' );

	/*
	 * The sign-in plugin keeps a few settings only in the database, where a
	 * site administrator could change them.  These are pinned.
	 */
	function research_web_hosting_sso_settings( $settings ) {
		$settings = is_array( $settings ) ? $settings : array();
		// Match an account by its email address, never by a username the person chose.
		$settings['identify_with_username'] = 0;
		$settings['no_sslverify']           = 0;
		$settings['alternate_redirect_uri'] = 0;
		// Only where the sign-in service really is on a private address.
		$settings['allow_internal_idp'] = ( defined( 'RESEARCH_WEB_HOSTING_SSO_PRIVATE' ) && RESEARCH_WEB_HOSTING_SSO_PRIVATE ) ? 1 : 0;
		return $settings;
	}
	add_filter( 'option_openid_connect_generic_settings', 'research_web_hosting_sso_settings' );
	add_filter( 'default_option_openid_connect_generic_settings', 'research_web_hosting_sso_settings' );

	/*
	 * Coming from the dash.  Someone who is on the web team's desk has already
	 * signed in with their campus account, so the door from there to this
	 * site's dashboard should not stop at a page with one button on it.  A
	 * visit to the sign-in page that says it came from the dash is sent
	 * straight on to the campus sign-in, which knows them and sends them back
	 * signed in.
	 *
	 * Nothing is taken on trust from the visit.  It carries no token and names
	 * no destination: where the person lands is this site's own dashboard,
	 * written here.  All it can do is start the same sign-in the button
	 * starts, and whether this site has an account for whoever comes back is
	 * decided as it always is.
	 */
	add_action(
		'login_init',
		function () {
			if ( ! isset( $_GET['from'] ) || 'dash' !== $_GET['from'] ) { // phpcs:ignore
				return;
			}
			if ( is_user_logged_in() ) {
				wp_safe_redirect( admin_url() );
				exit;
			}
			if ( ! class_exists( 'OpenID_Connect_Generic' ) ) {
				return;
			}
			$plugin = OpenID_Connect_Generic::instance();
			if ( ! isset( $plugin->client_wrapper ) || ! method_exists( $plugin->client_wrapper, 'get_authentication_url' ) ) {
				return;
			}
			$start = $plugin->client_wrapper->get_authentication_url( array( 'redirect_to' => admin_url() ) );
			$here  = wp_parse_url( home_url(), PHP_URL_HOST );
			// Only to this site's own start of the sign-in.  Anything else, and the page with the button is shown as usual.
			if ( is_string( $start ) && $here && wp_parse_url( $start, PHP_URL_HOST ) === $here ) {
				nocache_headers();
				wp_safe_redirect( $start );
				exit;
			}
		},
		1
	);

	/*
	 * Where the sign-in service has a page of its own in front of the campus
	 * one, skip it.  That page offers a password form nobody has a password for.
	 */
	add_filter(
		'openid-connect-generic-auth-url',
		function ( $url ) {
			if ( defined( 'RESEARCH_WEB_HOSTING_SSO_HINT' ) && RESEARCH_WEB_HOSTING_SSO_HINT ) {
				$url .= '&kc_idp_hint=' . rawurlencode( RESEARCH_WEB_HOSTING_SSO_HINT );
			}
			return $url;
		}
	);

	/*
	 * What someone is shown when the campus sign-in worked and the site still
	 * turned them away.  The sign-in plugin prints an error code and whatever
	 * text is in the address, and WordPress adds a line about a wrong password
	 * and a link to reset one, on a site with no passwords.  A person reading
	 * that cannot tell what happened or what to do.  These say it plainly, and
	 * take their words from here and never from the address, so nobody can
	 * make a link that puts their own sentence on a site's sign-in page.
	 */
	function research_web_hosting_sso_refusal( $code ) {
		if ( in_array( $code, array( 'cannot-authorize', 'identity-not-map-existing-user' ), true ) ) {
			return 'Your campus sign-in worked, but this site has no account for you.  Only people its owners have added can edit it.  Ask them to add you.';
		}
		if ( 0 === strpos( $code, 'link-' ) ) {
			return 'This site has an account that looks like yours, but could not tie it to your campus sign-in.  The hosting team can put that right.';
		}
		return 'Signing in did not finish.  Try again, and if it keeps happening tell the hosting team.';
	}
	add_filter(
		'login_message',
		function ( $message ) {
			if ( ! isset( $_GET['login-error'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
				return $message;
			}
			$code  = sanitize_key( wp_unslash( $_GET['login-error'] ) ); // phpcs:ignore WordPress.Security.NonceVerification
			$plain = '<div id="login_error" class="notice notice-error"><p>' . esc_html( research_web_hosting_sso_refusal( $code ) ) . '</p></div>';
			$count = 0;
			$told  = preg_replace( '#<div id="login_error">.*?</div>#s', $plain, (string) $message, 1, $count );
			return $count ? $told : $plain . $message;
		},
		1000
	);
	add_filter(
		'openid-connect-generic-login-button-text',
		function () {
			return 'Sign in with your campus account';
		}
	);
	add_filter( 'lost_password_html_link', '__return_empty_string' );
	add_filter(
		'wp_login_errors',
		function ( $errors ) {
			if ( is_wp_error( $errors ) && in_array( 'authentication_failed', $errors->get_error_codes(), true ) ) {
				// With passwords off, WordPress reports a wrong password to anyone who merely opens this page.
				$errors->remove( 'authentication_failed' );
				if ( 'POST' === ( isset( $_SERVER['REQUEST_METHOD'] ) ? $_SERVER['REQUEST_METHOD'] : '' ) ) {
					$errors->add( 'campus_only', 'This site does not use passwords.  Sign in with your campus account.' );
				}
			}
			return $errors;
		}
	);
}

/*
 * The terms.  One file on the host names the terms of use and the privacy
 * notice, and optionally a short introduction to watch.  While that file
 * exists, a person who signs in is asked to accept them before the dashboard
 * opens: the first time, again whenever the hosting team changes the version,
 * and again once a year.  Without the file nobody is asked anything.
 *
 * What is kept is the least that answers "did this person agree, to which
 * version, and when": the version and the time, with the person's account,
 * in this site's own database.  It travels with the site's backups.
 *
 * Accepting is also a person saying, once a year, that they are still here.
 *
 * The hosting team's own account is never asked.  Nobody signs in as it.
 */
function research_web_hosting_terms() {
	static $terms = null;
	if ( null === $terms ) {
		$terms = false;
		$file  = '/etc/research-web-hosting-terms.json';
		$read  = is_readable( $file ) ? json_decode( (string) file_get_contents( $file ), true ) : null;
		if ( is_array( $read ) && isset( $read['version'] ) && is_string( $read['version'] ) ) {
			$version = substr( (string) preg_replace( '/[^A-Za-z0-9._-]/', '', $read['version'] ), 0, 40 );
			$links   = array();
			foreach ( array( 'terms', 'privacy', 'training' ) as $key ) {
				$url = ( isset( $read[ $key ] ) && is_string( $read[ $key ] ) ) ? $read[ $key ] : '';
				if ( 0 === strpos( $url, 'https://' ) ) {
					$links[ $key ] = $url;
				}
			}
			// Both documents, or nothing: half a notice is not one a person can accept.
			if ( '' !== $version && isset( $links['terms'], $links['privacy'] ) ) {
				$days  = isset( $read['renew_days'] ) ? (int) $read['renew_days'] : 365;
				$terms = array(
					'version'    => $version,
					'links'      => $links,
					'renew_days' => max( 1, min( 3650, $days ) ),
				);
			}
		}
	}
	return $terms;
}

function research_web_hosting_terms_due( $user_id ) {
	$terms = research_web_hosting_terms();
	$user  = ( $terms && $user_id ) ? get_userdata( $user_id ) : false;
	if ( ! $user || 'platform-support' === $user->user_login ) {
		return false;
	}
	$said = get_user_meta( $user_id, 'research_web_hosting_terms', true );
	if ( ! is_array( $said ) || empty( $said['version'] ) || empty( $said['at'] ) ) {
		return true;
	}
	if ( $said['version'] !== $terms['version'] ) {
		return true;
	}
	return ( time() - (int) $said['at'] ) > $terms['renew_days'] * DAY_IN_SECONDS;
}

function research_web_hosting_terms_page() {
	$terms = research_web_hosting_terms();
	$said  = get_user_meta( get_current_user_id(), 'research_web_hosting_terms', true );
	$again = is_array( $said ) && ! empty( $said['at'] );
	$name  = esc_html( wp_specialchars_decode( (string) get_option( 'blogname' ), ENT_QUOTES ) );
	status_header( 200 );
	nocache_headers();
	header( 'X-Robots-Tag: noindex' );
	header( 'Content-Type: text/html; charset=utf-8' );
	$list = '<li><a href="' . esc_url( $terms['links']['terms'] ) . '" target="_blank" rel="noopener">The terms of use</a></li>'
		. '<li><a href="' . esc_url( $terms['links']['privacy'] ) . '" target="_blank" rel="noopener">The privacy notice</a></li>';
	$watch = isset( $terms['links']['training'] )
		? '<p>New here?  <a href="' . esc_url( $terms['links']['training'] ) . '" target="_blank" rel="noopener">A short introduction</a> shows how the site works.  It is worth the few minutes.</p>'
		: '';
	echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
		. '<meta name="viewport" content="width=device-width, initial-scale=1"><title>' . $name . ': before you start</title>'
		. '<style>body{font:1.1rem/1.6 system-ui,sans-serif;max-width:36rem;margin:12vh auto;padding:0 1.5rem;color:#222;background:#fff}h1{font-size:1.5rem}button{font:inherit;padding:.6rem 1.2rem;cursor:pointer}</style>'
		. '</head><body><h1>Before you edit ' . $name . '</h1>'
		. '<p>' . esc_html( $again
			? 'It has been a year, or the documents below have changed.  Please read them again.'
			: 'This site lives on a shared service with rules that keep every site on it safe.  Editing it means agreeing to two short documents.' )
		. '</p><ul>' . $list . '</ul>' . $watch
		. '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '">'
		. wp_nonce_field( 'research_web_hosting_accept_terms', '_wpnonce', true, false )
		. '<input type="hidden" name="action" value="research_web_hosting_accept_terms">'
		. '<p><button type="submit">I have read both and I accept them</button></p></form>'
		. '<p>You will be asked again in a year.  <a href="' . esc_url( wp_logout_url() ) . '">Sign out instead</a></p>'
		. '</body></html>';
	exit;
}

add_action(
	'admin_init',
	function () {
		if ( 'cli' === PHP_SAPI || wp_doing_cron() || ! research_web_hosting_terms_due( get_current_user_id() ) ) {
			return;
		}
		$action = isset( $_REQUEST['action'] ) ? sanitize_key( wp_unslash( $_REQUEST['action'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification
		if ( 'research_web_hosting_accept_terms' === $action ) {
			return;
		}
		if ( wp_doing_ajax() ) {
			wp_die( 'Accept the terms of use in the dashboard first.', '', array( 'response' => 403 ) );
		}
		research_web_hosting_terms_page();
	},
	1
);

add_action(
	'admin_post_research_web_hosting_accept_terms',
	function () {
		if ( 'POST' !== ( isset( $_SERVER['REQUEST_METHOD'] ) ? $_SERVER['REQUEST_METHOD'] : '' ) ) {
			wp_die( 'Use the button on the page.', '', array( 'response' => 405 ) );
		}
		check_admin_referer( 'research_web_hosting_accept_terms' );
		$terms   = research_web_hosting_terms();
		$user_id = get_current_user_id();
		if ( $terms && research_web_hosting_terms_due( $user_id ) ) {
			update_user_meta(
				$user_id,
				'research_web_hosting_terms',
				array(
					'version' => $terms['version'],
					'at'      => time(),
				)
			);
			research_web_hosting_signal( 'terms_accepted', array( 'version' => $terms['version'] ), research_web_hosting_signal_people( $user_id ) );
		}
		wp_safe_redirect( admin_url() );
		exit;
	}
);

// The editor talks to the site without loading a dashboard page.  The same rule holds there.
// Priority 101 is after WordPress has decided whether the request really is the signed-in person.
add_filter(
	'rest_authentication_errors',
	function ( $result ) {
		if ( is_wp_error( $result ) ) {
			return $result;
		}
		if ( is_user_logged_in() && research_web_hosting_terms_due( get_current_user_id() ) ) {
			return new WP_Error( 'research_web_hosting_terms', 'Accept the terms of use in the dashboard first.', array( 'status' => 403 ) );
		}
		return $result;
	},
	101
);

/*
 * Three things a site's owner sees that are not true here, found by signing in
 * as one and looking.
 *
 * Comments are off on every site, so the Comments screen and its counter in
 * the top bar can only ever be empty.
 *
 * The "WordPress Events and News" box is news about WordPress itself, and to
 * list events "near you" it sends the person's network address to
 * wordpress.org.  Neither is something a research group's site owes anybody.
 *
 * And on a host that cannot send mail, "Lost your password?" leads to a form
 * that promises an email and then reports an error about the site's
 * configuration.  The person can do nothing with that.  Where mail cannot be
 * sent, the link says who to ask, and the form is not offered.  The link the
 * hosting team makes for a person to choose a password is a different road
 * and is untouched.
 */
add_action(
	'admin_menu',
	function () {
		remove_menu_page( 'edit-comments.php' );
	},
	999
);
add_action(
	'admin_bar_menu',
	function ( $bar ) {
		$bar->remove_node( 'comments' );
	},
	999
);
add_action(
	'wp_dashboard_setup',
	function () {
		remove_meta_box( 'dashboard_primary', 'dashboard', 'side' );
	}
);

/*
 * Only the host sets a person's address.
 *
 * An account's address is how the host knows whose it is.  The record of who
 * stands where names people by it, and the tool that takes someone off a
 * site, or makes them its owner, finds their account by it.  WordPress lets
 * anyone signed in change their own through the REST API, at once and with
 * no confirming mail.  Someone who did could not then be found to be taken
 * off, and someone who chose an address not yet in use would be handed
 * whatever was next given to that address.  The same happens with no ill
 * will at all, to a person who puts a personal address in their profile.
 *
 * Every way WordPress has of saving an account passes through this filter.
 * An existing account keeps the address it has.  The hosting team's tools
 * change accounts from the command line, as root's choice, and that is the
 * one hand let through.  A person's name on this site stays theirs to set:
 * it is their byline, on their group's site.
 */
add_filter(
	'wp_pre_insert_user_data',
	function ( $data, $update, $user_id ) {
		if ( ( defined( 'WP_CLI' ) && WP_CLI ) || ! $update || ! is_array( $data ) ) {
			return $data;
		}
		$held = get_userdata( (int) $user_id );
		if ( $held && isset( $data['user_email'] ) ) {
			$data['user_email'] = $held->user_email;
		}
		return $data;
	},
	PHP_INT_MAX - 1,
	3
);
// The profile form's own way of changing an address waits for a mail this host does not send.
add_action(
	'admin_init',
	function () {
		remove_action( 'personal_options_update', 'send_confirmation_on_profile_email' );
	}
);
add_filter( 'send_email_change_email', '__return_false' );
add_action(
	'personal_options',
	function () {
		echo '<tr><th scope="row">' . esc_html( 'Your email address' ) . '</th><td><p class="description">'
			. esc_html( 'The address below is set by the hosting team and is how they know this account is yours.  It cannot be changed on this page.  To change it, write to them.' )
			. '</p></td></tr>';
	}
);

/*
 * "WordPress x.y is available!  Please notify the site administrator."  The
 * host updates every site each night, a site's people are not the ones who
 * do it, and there is nobody for them to notify.  So the dashboard does not
 * ask them to.
 */
add_action(
	'admin_head',
	function () {
		remove_action( 'admin_notices', 'update_nag', 3 );
		remove_action( 'admin_notices', 'maintenance_nag', 10 );
	},
	1
);

/*
 * A video kept on another site, with captions kept beside it.  A browser
 * plays the video without being asked and refuses the captions, unless the
 * page asks for both in the way that lets the other site say yes.  That is
 * one attribute on the video, and WordPress's Video block has no place to
 * write it.  So it is added as the page is drawn.
 *
 * Only to a Video block that carries the class below, which is what the
 * platform's own converter gives a block it writes this way.  The attribute
 * makes the browser refuse the video as well if the other site does not
 * answer for it, so it is not put on a video somebody placed by hand from a
 * site we know nothing about.  A site of files on this platform does answer
 * (see static.conf).
 */
add_filter(
	'render_block_core/video',
	function ( $html, $block ) {
		$class = isset( $block['attrs']['className'] ) ? (string) $block['attrs']['className'] : '';
		if ( ! is_string( $html ) || ! in_array( 'captions-kept-elsewhere', preg_split( '/\s+/', $class ), true ) || ! class_exists( 'WP_HTML_Tag_Processor' ) ) {
			return $html;
		}
		$tags = new WP_HTML_Tag_Processor( $html );
		if ( $tags->next_tag( 'video' ) && null === $tags->get_attribute( 'crossorigin' ) ) {
			$tags->set_attribute( 'crossorigin', 'anonymous' );
			return $tags->get_updated_html();
		}
		return $html;
	},
	10,
	2
);


/*
 * An account with no role is nobody here.
 *
 * Taking a person off a site takes their role away.  If they wrote anything
 * the account is kept, so what they wrote keeps its author; and the account
 * can still be matched at the campus sign-in.  Found on a real site: someone
 * taken off signed in an hour and a half later and held a session.  It could
 * do nothing WordPress itself guards, but it was "signed in", and a plugin
 * that asks only that would have answered it.
 *
 * So such an account is never the current user, however it came by its
 * cookie; and a sign-in as one ends there, with a sentence, and no session.
 */
add_filter(
	'determine_current_user',
	function ( $user_id ) {
		if ( ! $user_id ) {
			return $user_id;
		}
		$user = get_userdata( (int) $user_id );
		return ( $user && empty( $user->roles ) ) ? 0 : $user_id;
	},
	PHP_INT_MAX
);
add_action(
	'wp_login',
	function ( $login, $user = null ) {
		$user = ( $user instanceof WP_User ) ? $user : get_user_by( 'login', $login );
		if ( ! ( $user instanceof WP_User ) || ! empty( $user->roles ) ) {
			return;
		}
		$sessions = WP_Session_Tokens::get_instance( $user->ID );
		$sessions->destroy_all();
		wp_clear_auth_cookie();
		research_web_hosting_signal( 'signin_refused_no_role', array(), research_web_hosting_signal_people( $user->ID ) );
		wp_die(
			'<p>You have signed in, but you have no place on this site.</p><p>If you used to, the site&#8217;s owner has taken you off it.  They are the one to ask.</p>',
			'No place on this site',
			array( 'response' => 403 )
		);
	},
	1,
	2
);

/*
 * The support account is nobody's to sign in as.
 *
 * Every site is installed with one Administrator, the host's own, whose
 * password nobody holds.  The hosting team acts as it from the host; it was
 * never a person.  But the campus sign-in matches a person to an account by
 * email address, and that account has one.  Whoever the sign-in service
 * vouches for under that address would arrive, on any site on the host, as
 * its Administrator.  A shared mailbox that cannot sign in makes that
 * nobody.  A person's own address, or a mailbox that is one day given a
 * sign-in, makes it somebody, on every site at once and with nothing said.
 *
 * So through the web that account is never the current user, however it came
 * by its cookie, and a sign-in as it ends there, with a sentence, no session
 * and a line in the host's log.  From the host's command line nothing
 * changes: that way in needs root already.
 */
function research_web_hosting_is_support_account( $user ) {
	return ( $user instanceof WP_User ) && 'platform-support' === $user->user_login;
}
if ( 'cli' !== PHP_SAPI ) {
	add_filter(
		'determine_current_user',
		function ( $user_id ) {
			if ( ! $user_id ) {
				return $user_id;
			}
			return research_web_hosting_is_support_account( get_userdata( (int) $user_id ) ) ? 0 : $user_id;
		},
		PHP_INT_MAX
	);
	add_action(
		'wp_login',
		function ( $login, $user = null ) {
			$user = ( $user instanceof WP_User ) ? $user : get_user_by( 'login', $login );
			if ( ! research_web_hosting_is_support_account( $user ) ) {
				return;
			}
			$sessions = WP_Session_Tokens::get_instance( $user->ID );
			$sessions->destroy_all();
			wp_clear_auth_cookie();
			research_web_hosting_signal( 'signin_refused_support_account' );
			wp_die(
				'<p>You have signed in, but as the host&#8217;s own account on this site, and nobody signs in as that one.</p><p>Tell the hosting team.  The address on that account should not be one a person can sign in with.</p>',
				'Not an account for a person',
				array( 'response' => 403 )
			);
		},
		1,
		2
	);
}

/*
 * The way back.  On a host with a desk, a person comes to this dashboard from
 * the page that lists their sites, and WordPress offers no way back to it.
 * The host says where that page is, in one file; a site cannot read the
 * host's settings.  The entry is the first thing in the dashboard's menu and
 * is in the toolbar, and it is called what that page calls itself: "Your
 * sites".
 *
 * It is a link and nothing else.  It carries no token and signs nobody in:
 * the desk asks the campus sign-in who they are, as it does for anyone.  Only
 * an https address that is a bare host name is believed, and the desk's own
 * dashboard does not point at itself.
 */
function research_web_hosting_desk() {
	static $desk = null;
	if ( null !== $desk ) {
		return $desk;
	}
	$desk = '';
	$file = '/etc/research-web-hosting-desk.json';
	if ( is_readable( $file ) ) {
		$data = json_decode( (string) file_get_contents( $file ), true );
		$url  = is_array( $data ) && isset( $data['url'] ) && is_string( $data['url'] ) ? $data['url'] : '';
		if ( preg_match( '#^https://[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?/$#', $url ) ) {
			$here = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
			if ( strtolower( (string) wp_parse_url( $url, PHP_URL_HOST ) ) !== $here ) {
				$desk = $url;
			}
		}
	}
	return $desk;
}
add_action(
	'admin_menu',
	function () {
		global $menu;
		$desk = research_web_hosting_desk();
		if ( ! $desk || ! is_array( $menu ) ) {
			return;
		}
		// Above "Dashboard", which WordPress puts at 2.  A full address in the
		// third place is printed as the link's address as it stands.
		$place = 1;
		while ( isset( $menu[ $place ] ) && $place > -20 ) {
			--$place;
		}
		$menu[ $place ] = array( 'Your sites', 'read', $desk, '', 'menu-top research-web-hosting-desk', 'research-web-hosting-desk', 'dashicons-arrow-left-alt' ); // phpcs:ignore WordPress.WP.GlobalVariablesOverride
		ksort( $menu );
	},
	5
);
add_action(
	'admin_bar_menu',
	function ( $bar ) {
		$desk = research_web_hosting_desk();
		if ( ! $desk || ! is_user_logged_in() ) {
			return;
		}
		$bar->add_node(
			array(
				'id'    => 'research-web-hosting-desk',
				'title' => esc_html( 'Your sites' ),
				'href'  => esc_url( $desk ),
				'meta'  => array( 'title' => esc_attr( 'Back to the page that lists your sites' ) ),
			)
		);
	},
	15
);

function research_web_hosting_can_mail() {
	$program = strtok( (string) ini_get( 'sendmail_path' ), ' ' );
	return $program && @is_executable( $program ); // phpcs:ignore WordPress.PHP.NoSilencedErrors
}

if ( ! ( defined( 'RESEARCH_WEB_HOSTING_SSO' ) && RESEARCH_WEB_HOSTING_SSO ) ) {
	add_filter(
		'lost_password_html_link',
		function ( $link ) {
			return research_web_hosting_can_mail() ? $link : esc_html( 'Forgot your password?  Ask the hosting team for a new link.' );
		}
	);
	foreach ( array( 'login_form_lostpassword', 'login_form_retrievepassword' ) as $research_web_hosting_hook ) {
		add_action(
			$research_web_hosting_hook,
			function () {
				if ( ! research_web_hosting_can_mail() ) {
					wp_safe_redirect( add_query_arg( 'no-mail', '1', wp_login_url() ) );
					exit;
				}
			}
		);
	}
	add_filter(
		'login_message',
		function ( $message ) {
			if ( isset( $_GET['no-mail'] ) && ! research_web_hosting_can_mail() ) { // phpcs:ignore WordPress.Security.NonceVerification
				$message .= '<div class="notice notice-info message"><p>'
					. esc_html( 'This service does not send email, so a password cannot be reset from here.  Write to the hosting team and they will send you a link to choose a new one.' )
					. '</p></div>';
			}
			return $message;
		}
	);
}

/*
 * A contact form whose messages are kept on the site.
 *
 * The catalog's contact form sends each message as email and keeps nothing.
 * On a host that cannot send mail, that means a visitor is told their message
 * failed and the group never hears of it.  So every site also carries the
 * same maintainer's companion plugin, which keeps each message in the site's
 * own database, and these rules make that arrangement work:
 *
 * - Where the host cannot send mail and the message will be kept, the form
 *   does not try to send it, so the visitor is thanked instead of shown an
 *   error.  Where nothing would keep the message, the form is left to fail
 *   honestly: thanking someone for a message that went nowhere is worse.
 *   The day the host can send mail, the form sends and the copy is still kept.
 * - The companion plugin lets only an administrator read what it keeps.  A
 *   site's owners are editors, so the six permissions that cover messages are
 *   theirs here.
 * - The companion plugin also keeps an address book: one entry for everyone
 *   who ever wrote in, and one for every account on the site.  Nobody here
 *   can open it, binning a message does not remove its sender from it, and
 *   nothing uses it.  It is not kept.  A message still carries its own
 *   sender's name and address, and goes when the message goes.
 * - Its menu entry carries the plugin's own name, which tells an owner
 *   nothing.  It reads "Messages".
 * - Nothing emails an owner to say a message has arrived, so the dashboard
 *   says so: how many since they last looked, and the latest few.
 * - Every message kept is a row in the site's database, so a script that
 *   posts to the form fills it.  The web server slows the form's usual
 *   address, and cannot see the others: the form also answers a request
 *   whose route is in its body, and a plain post to any page of the site
 *   that names the form.  So the count is kept here, where every one of
 *   those arrives: a few from one address in ten minutes, and a ceiling for
 *   the whole site in an hour, which is what stops one message each from a
 *   thousand addresses.  Past either, the message is refused and not kept.
 *   When the whole site's ceiling is reached the site says so to the host,
 *   once for that hour, the way it reports a changed role.  Each count is
 *   one statement that adds one and answers the new total, so messages that
 *   arrive together are each counted.  An IPv6 address is counted by its
 *   network, the first half of it: one person has as many of the rest as
 *   they like.  The count for an address is filed under a name made from it
 *   with the site's own secret, which is not in the database.
 * - Kept messages are strangers' names, addresses and words.  Where the host
 *   has been told how long to keep them, older ones are removed each night.
 * - A message is kept without the writer's network address or the name of
 *   their browser, which the form would otherwise record beside it.
 */
const RESEARCH_WEB_HOSTING_FORM_PER_ADDRESS = 5;   // in ten minutes
const RESEARCH_WEB_HOSTING_FORM_PER_SITE    = 60;  // in an hour

/**
 * Whether this request's message is one too many.  Asked more than once in a
 * request, it counts once.
 */
function research_web_hosting_form_over() {
	static $over = null;
	if ( null !== $over ) {
		return $over;
	}
	$address  = isset( $_SERVER['REMOTE_ADDR'] ) ? (string) $_SERVER['REMOTE_ADDR'] : ''; // phpcs:ignore WordPress.Security.ValidatedSanitizedInput
	$mine_key = 'rwh_form_' . substr( wp_hash( research_web_hosting_form_who( $address ) . '|' . (int) floor( time() / 600 ) ), 0, 32 );
	if ( research_web_hosting_form_count( $mine_key, 20 * MINUTE_IN_SECONDS ) > RESEARCH_WEB_HOSTING_FORM_PER_ADDRESS ) {
		// An address past its own limit adds nothing to the site's count.
		$over = true;
		return $over;
	}
	$site = research_web_hosting_form_count( 'rwh_form_site_' . gmdate( 'YmdH' ), 2 * HOUR_IN_SECONDS );
	if ( $site > RESEARCH_WEB_HOSTING_FORM_PER_SITE ) {
		// A form that has closed for the hour is worth one line on the host:
		// somebody is either very popular or being used.  Exactly one
		// request is the first past the ceiling, and that one says so.
		if ( RESEARCH_WEB_HOSTING_FORM_PER_SITE + 1 === $site ) {
			research_web_hosting_signal( 'form_closed', array( 'kind' => 'hour' ) );
		}
		$over = true;
		return $over;
	}
	$over = false;
	return $over;
}

/**
 * Who a message is counted against.  An IPv4 address is itself.  An IPv6
 * address is its first 64 bits, which is the network a person was given;
 * the rest is theirs to change at will.
 */
function research_web_hosting_form_who( $address ) {
	$packed = @inet_pton( (string) $address ); // phpcs:ignore WordPress.PHP.NoSilencedErrors
	if ( false === $packed || 16 !== strlen( $packed ) ) {
		return (string) $address;
	}
	if ( "\0\0\0\0\0\0\0\0\0\0\xff\xff" === substr( $packed, 0, 12 ) ) {
		return (string) inet_ntop( substr( $packed, 12 ) ); // An IPv4 address written the long way.
	}
	return bin2hex( substr( $packed, 0, 8 ) );
}

/**
 * Adds one to a count and answers the new total, in one statement.
 *
 * Read-then-write would let six messages that arrive together all read the
 * same number.  The row is named and given an end the way WordPress names a
 * transient, so WordPress's own daily clean-up removes it; nothing here
 * reads it back through that interface, because the window is in the name.
 */
function research_web_hosting_form_count( $name, $kept_for ) {
	global $wpdb;
	$wpdb->query(
		$wpdb->prepare(
			"INSERT INTO {$wpdb->options} (option_name, option_value, autoload) VALUES (%s, '1', 'no') ON DUPLICATE KEY UPDATE option_value = LAST_INSERT_ID(option_value + 1)",
			'_transient_' . $name
		)
	);
	if ( 1 === (int) $wpdb->rows_affected ) {
		// The first of its window.
		$wpdb->query(
			$wpdb->prepare(
				"INSERT IGNORE INTO {$wpdb->options} (option_name, option_value, autoload) VALUES (%s, %d, 'no')",
				'_transient_timeout_' . $name,
				time() + (int) $kept_for
			)
		);
		return 1;
	}
	return (int) $wpdb->insert_id;
}

/**
 * Removes kept messages older than a number of days, and says how many.
 *
 * How long a site keeps what strangers wrote to it is the hosting team's
 * promise to those strangers, made in the privacy notice, so the number is
 * not a setting of the site's.  The host's nightly update calls this with the
 * number the host was given.  Messages in the spam folder and in the bin go
 * too.  With $look_only it counts and removes nothing.
 */
function research_web_hosting_forget_messages( $days, $look_only = false ) {
	$days = (int) $days;
	if ( $days < 30 || ! research_web_hosting_keeps_messages() ) {
		return 0;
	}
	$old = get_posts(
		array(
			'post_type'        => 'flamingo_inbound',
			'post_status'      => array( 'publish', 'flamingo-spam', 'trash', 'draft', 'pending', 'private' ),
			'date_query'       => array( array( 'before' => $days . ' days ago' ) ),
			'posts_per_page'   => 2000,
			'orderby'          => 'date',
			'order'            => 'ASC',
			'fields'           => 'ids',
			'suppress_filters' => true,
			'no_found_rows'    => true,
		)
	);
	if ( $look_only ) {
		return count( $old );
	}
	$gone = 0;
	foreach ( $old as $id ) {
		if ( wp_delete_post( $id, true ) ) {
			++$gone;
		}
	}
	return $gone;
}

// A message the form would otherwise accept: stopped before it is sent or kept.
add_action(
	'wpcf7_before_send_mail',
	function ( $form, &$abort, $submission ) {
		if ( ! $abort && research_web_hosting_form_over() ) {
			$abort = true;
			if ( is_object( $submission ) && method_exists( $submission, 'set_response' ) ) {
				$submission->set_response( 'Too many messages have been sent from here just now.  Please try again later.' );
			}
		}
	},
	1,
	3
);

// A message the form has marked as spam is kept too, in its own folder, and
// never reaches the stop above.  Past the limits it is not kept either.
add_filter(
	'wpcf7_flamingo_submit_if',
	function ( $kept_when ) {
		return research_web_hosting_form_over() ? array() : $kept_when;
	},
	999
);

/*
 * The contact form fits the theme it is in.
 *
 * Two things the form's plugin leaves to each theme, and some catalog themes
 * leave undone:
 *
 * - Every field is given a width in characters, wider than a phone.  A theme
 *   that does not shrink a field to its column has a contact page that
 *   scrolls sideways there.  One rule, added to the form's own style, so it
 *   is on a page only when that style is.
 * - The button is a bare one, which a block theme draws as the browser's
 *   gray.  Given WordPress's own class for a button, each theme draws it as
 *   its own.  Only a button nobody gave a class: one a group styled is theirs.
 *
 * Neither changes a form as it is saved.
 */
add_action(
	'wp_enqueue_scripts',
	function () {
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

function research_web_hosting_keeps_messages() {
	return class_exists( 'Flamingo_Inbound_Message' );
}

add_filter(
	'wpcf7_skip_mail',
	function ( $skip ) {
		return $skip || ( research_web_hosting_keeps_messages() && ! research_web_hosting_can_mail() );
	}
);

add_filter(
	'flamingo_map_meta_cap',
	function ( $caps ) {
		foreach ( array( 'flamingo_edit_inbound_message', 'flamingo_edit_inbound_messages', 'flamingo_delete_inbound_message', 'flamingo_delete_inbound_messages', 'flamingo_spam_inbound_message', 'flamingo_unspam_inbound_message' ) as $cap ) {
			// Those who may publish: the owner and approvers.  Not a proposer,
			// who may edit pages: a visitor wrote to the group, not to everyone
			// the group has let draft for it.
			$caps[ $cap ] = 'publish_pages';
		}
		return $caps;
	}
);

// With each message the form would also record the writer's network address
// and the name of their browser, and show both to the site's owners.  Nothing
// here uses either.  The web server's own log has them, for the short time
// that is kept, for the people whose job is to refuse an attacker.  A kept
// message is what somebody chose to write, and who they said they were.
add_filter(
	'flamingo_add_inbound',
	function ( $message ) {
		$message = (array) $message;
		if ( isset( $message['meta'] ) && is_array( $message['meta'] ) ) {
			unset( $message['meta']['remote_ip'], $message['meta']['user_agent'] );
		}
		// What a spam-checking service was sent about the writer: the same two things.
		$message['akismet'] = array();
		return $message;
	},
	999
);

// The address book refuses an entry with no address, so every entry is
// handed to it without one.
add_filter(
	'flamingo_add_contact',
	function ( $entry ) {
		$entry          = (array) $entry;
		$entry['email'] = '';
		return $entry;
	},
	999
);

add_action(
	'admin_menu',
	function () {
		global $menu;
		foreach ( (array) $menu as $position => $entry ) {
			if ( isset( $entry[2] ) && in_array( $entry[2], array( 'flamingo', 'flamingo_inbound' ), true ) ) {
				$menu[ $position ][0] = 'Messages'; // phpcs:ignore WordPress.WP.GlobalVariablesOverride
			}
		}
	},
	999
);

add_action(
	'admin_init',
	function () {
		if ( isset( $_GET['page'] ) && 'flamingo_inbound' === $_GET['page'] && is_user_logged_in() ) { // phpcs:ignore WordPress.Security.NonceVerification
			update_user_meta( get_current_user_id(), 'research_web_hosting_messages_seen', time() );
		}
	}
);

function research_web_hosting_messages_box() {
	$seen   = (int) get_user_meta( get_current_user_id(), 'research_web_hosting_messages_seen', true );
	$latest = get_posts(
		array(
			'post_type'      => 'flamingo_inbound',
			'post_status'    => 'publish',
			'posts_per_page' => 5,
		)
	);
	$unread = get_posts(
		array(
			'post_type'      => 'flamingo_inbound',
			'post_status'    => 'publish',
			'posts_per_page' => 100,
			'fields'         => 'ids',
			'date_query'     => array( array( 'after' => gmdate( 'Y-m-d H:i:s', $seen ), 'column' => 'post_date_gmt' ) ),
		)
	);
	if ( ! $latest ) {
		echo '<p>' . esc_html( 'Nobody has written in yet.  When someone uses the form on your site, their message appears here.' ) . '</p>';
	} else {
		$count = count( $unread );
		echo '<p><strong>' . esc_html( 0 === $count ? 'Nothing new since you last looked.' : ( 1 === $count ? '1 new message.' : ( $count >= 100 ? '100 or more new messages.' : $count . ' new messages.' ) ) ) . '</strong></p><ul>';
		foreach ( $latest as $message ) {
			echo '<li>' . esc_html( get_the_date( '', $message ) . ' — ' . wp_strip_all_tags( $message->post_title ) ) . '</li>';
		}
		echo '</ul><p><a href="' . esc_url( admin_url( 'admin.php?page=flamingo_inbound' ) ) . '">' . esc_html( 'Read them' ) . '</a></p>';
	}
	if ( ! research_web_hosting_can_mail() ) {
		echo '<p>' . esc_html( 'This service does not send email, so nothing arrives in your inbox.  Messages wait here until you look.' ) . '</p>';
	}
}

add_action(
	'wp_dashboard_setup',
	function () {
		if ( research_web_hosting_keeps_messages() && current_user_can( 'flamingo_edit_inbound_messages' ) ) {
			wp_add_dashboard_widget( 'research_web_hosting_messages', 'Messages from your contact form', 'research_web_hosting_messages_box' );
		}
	}
);

/*
 * The proposer.  Someone a site's owner has invited to draft and to suggest,
 * and who cannot publish.  WordPress's own Contributor is nearly this, but may
 * not touch pages or upload a picture, and a research group's site is pages.
 *
 * The line that matters is the one that is missing: no right to edit what is
 * already published.  Tried on a real site, with that right and without the
 * right to publish: a plain save of a live page is public at once, and asking
 * for review takes the live page away from visitors.  WordPress has no
 * "suggest a change" for a page that is live.  So everything a proposer saves
 * is a draft, and only an approver or the owner makes anything public.
 *
 * It is the bottom rung on purpose.  Whatever proposes on a person's behalf,
 * a program included, can stand here and no higher: it suggests, and a person
 * who may publish accepts.
 *
 * WordPress keeps roles in the site's database, so the role is put there, and
 * put back to exactly this whenever it is found different.  The database is
 * the site's to write, so the list below is also applied to every request:
 * whatever the stored role says, someone who is only a proposer may do these
 * things and nothing else.
 */
function research_web_hosting_proposer_may() {
	return array(
		'read'              => true,
		'edit_posts'        => true,
		'edit_others_posts' => true,
		'delete_posts'      => true,
		'edit_pages'        => true,
		'edit_others_pages' => true,
		'delete_pages'      => true,
		'upload_files'      => true,
	);
}

add_action(
	'init',
	function () {
		$may  = research_web_hosting_proposer_may();
		$role = get_role( 'proposer' );
		if ( null !== $role ) {
			$has = array_keys( array_filter( $role->capabilities ) );
			$all = array_keys( $may );
			sort( $has );
			sort( $all );
			if ( $has === $all ) {
				return;
			}
			remove_role( 'proposer' );
		}
		add_role( 'proposer', 'Proposer', $may );
	},
	1
);

add_filter(
	'user_has_cap',
	function ( $allcaps, $caps, $args, $user ) {
		if ( ! ( $user instanceof WP_User ) || array( 'proposer' ) !== array_values( (array) $user->roles ) ) {
			return $allcaps;
		}
		$kept = array_intersect_key( (array) $allcaps, research_web_hosting_proposer_may() );
		$kept['proposer'] = true;
		return $kept;
	},
	PHP_INT_MAX,
	4
);

/*
 * A person's picture is one this site holds.
 *
 * As it comes, WordPress shows a picture beside a name by sending every
 * visitor's browser to an outside service, with a digest of that person's
 * address in the request.  Here a picture is a file in the site's own media,
 * given to an account by the hosting team (site-portrait).  An account with
 * none has no picture, and nothing is asked of anyone else, on the site's
 * pages or in its dashboard.
 */
add_filter(
	'pre_get_avatar_data',
	function ( $args, $who ) {
		$user = false;
		if ( $who instanceof WP_User ) {
			$user = $who;
		} elseif ( $who instanceof WP_Post ) {
			$user = get_user_by( 'id', (int) $who->post_author );
		} elseif ( $who instanceof WP_Comment ) {
			$user = $who->user_id ? get_user_by( 'id', (int) $who->user_id ) : false;
		} elseif ( is_numeric( $who ) ) {
			$user = get_user_by( 'id', absint( $who ) );
		} elseif ( is_string( $who ) && is_email( $who ) ) {
			$user = get_user_by( 'email', $who );
		}
		$picture = $user ? (int) get_user_meta( $user->ID, 'research_web_hosting_portrait', true ) : 0;
		$address = false;
		if ( $picture && wp_attachment_is_image( $picture ) ) {
			// A small picture is served as it was given.  The copies WordPress makes at other sizes drop whatever
			// its maker wrote inside it, such as the record of how it was made; a large one is served near the size asked for.
			$shape   = wp_get_attachment_metadata( $picture );
			$small   = is_array( $shape ) && ! empty( $shape['width'] ) && ! empty( $shape['height'] ) && $shape['width'] <= 512 && $shape['height'] <= 512;
			$address = $small ? wp_get_attachment_url( $picture ) : wp_get_attachment_image_url( $picture, array( (int) $args['width'], (int) $args['height'] ) );
		}
		// A value here, even false, is the answer: WordPress goes no further and builds no outside address.
		$args['url']          = $address ? $address : false;
		$args['found_avatar'] = (bool) $address;
		return $args;
	},
	PHP_INT_MAX,
	2
);

/*
 * A small picture has no smaller copies made of it.
 *
 * WordPress makes copies of every uploaded picture at a few sizes and hands
 * out whichever fits.  The copies are redrawn, and redrawing drops whatever
 * the picture's maker wrote inside it: who made it, and, for a generated
 * picture, the record that says it was generated.  The rule above keeps
 * that record for the picture beside a person's name.  A plugin that asks
 * WordPress for a size of its own would still be handed a redrawn copy.
 *
 * So a picture no larger than 512 pixels on either side is left as the one
 * file.  Whatever asks for it, at whatever size, gets the file as it was
 * given, and the browser draws it smaller.  A file that small costs a
 * reader nothing to speak of.  Larger pictures get their copies as before.
 *
 * One kind of small picture still gets its copies: one that carries a
 * camera's record, or a position.  Redrawing drops those too, and for a
 * photograph that is the wanted effect: the copy a page shows does not say
 * where it was taken.  Leaving such a picture as one file would hand that
 * to every visitor.  So the file is read first, and anything that looks
 * like a camera's record keeps the old behavior.  A picture that cannot be
 * read is treated the same way.  The mistake this can make is a copy made
 * that was not needed, never a position served that was not before.
 *
 * This is decided when a picture is added.  One added earlier keeps its
 * copies until they are made again (`wp media regenerate`).
 */
function research_web_hosting_picture_may_say_where( $file ) {
	// Small pictures are small files.  One too large to read whole is not one to make a promise about.
	if ( ! is_string( $file ) || ! is_file( $file ) || filesize( $file ) > 2 * 1024 * 1024 ) {
		return true;
	}
	$bytes = file_get_contents( $file );
	if ( false === $bytes ) {
		return true;
	}
	// A camera's record in a JPEG, a PNG and a WebP, and a position written out in words beside it.
	foreach ( array( "Exif\0\0", 'eXIf', 'EXIF', 'GPSLatitude', 'GPSLongitude', 'GPSPosition', 'GPSInfo' ) as $mark ) {
		if ( false !== strpos( $bytes, $mark ) ) {
			return true;
		}
	}
	return false;
}

add_filter(
	'intermediate_image_sizes_advanced',
	function ( $sizes, $shape, $picture = 0 ) {
		$wide = is_array( $shape ) && isset( $shape['width'] ) ? (int) $shape['width'] : 0;
		$high = is_array( $shape ) && isset( $shape['height'] ) ? (int) $shape['height'] : 0;
		if ( $wide > 0 && $high > 0 && $wide <= 512 && $high <= 512
			&& $picture && ! research_web_hosting_picture_may_say_where( get_attached_file( (int) $picture ) ) ) {
			return array();
		}
		return $sizes;
	},
	PHP_INT_MAX,
	3
);

/*
 * Publications come in as a file a person here chose.
 *
 * The catalog's publications plugin (teachPress) can bring records in three
 * ways: a BibTeX file or pasted BibTeX, a lookup at an outside service by a
 * record's number, and a list of addresses it fetches again and again on a
 * schedule.  A site on this host uses the first.  The other two are switched
 * off for everyone, the hosting team included.  A research group's site does
 * not call other servers on a schedule nobody is watching, and what its list
 * of papers says is what a person here brought in.
 *
 * Each is shut in more than one place, so that one way round is not a way in.
 *   The schedule: its job has no handler, cannot be put on the calendar, and
 *     one already there is taken off with the addresses saved for it.  PHP
 *     makes no request at all while that job's name is running.
 *   Its screen: off the menu, refused by address, and its route in the REST
 *     interface removed.
 *   The lookups: a request that carries one is refused before the plugin
 *     sees it, and this site's PHP does not call those services for anybody.
 *
 * Bringing a BibTeX file in, the lists of papers, authors and tags, and the
 * form for one paper are untouched.
 */
function research_web_hosting_publications_job() {
	return 'tp_source_update_cron_hook';
}

function research_web_hosting_publications_screen() {
	return 'teachpress/sources.php';
}

/**
 * The outside services a lookup by number would ask.  Compared whole, never as part of a name.
 */
function research_web_hosting_publications_lookups() {
	return array( 'api.crossref.org', 'eutils.ncbi.nlm.nih.gov', 'api.zotero.org' );
}

/**
 * The fields of a request that ask for a lookup by number.
 */
function research_web_hosting_publications_lookup_fields() {
	return array( 'tp_pmid', 'tp_crossref' );
}

// The job has no handler.  The plugin gives it one as it loads, which is after this file and before this runs.
add_action(
	'plugins_loaded',
	function () {
		remove_all_actions( research_web_hosting_publications_job() );
	},
	PHP_INT_MAX
);

// It cannot be put on the calendar, or put back on it after a run, by the plugin or by anything else.
function research_web_hosting_publications_not_scheduled( $answer, $event ) {
	if ( is_object( $event ) && isset( $event->hook ) && research_web_hosting_publications_job() === $event->hook ) {
		return false;
	}
	return $answer;
}
add_filter( 'pre_schedule_event', 'research_web_hosting_publications_not_scheduled', PHP_INT_MAX, 2 );
add_filter( 'pre_reschedule_event', 'research_web_hosting_publications_not_scheduled', PHP_INT_MAX, 2 );

// One already on the calendar is taken off, and the addresses saved for it go with it.
// Reading the calendar costs nothing: WordPress has it in memory on every request.
add_action(
	'init',
	function () {
		$job = research_web_hosting_publications_job();
		remove_all_actions( $job );
		if ( ! wp_next_scheduled( $job ) ) {
			return;
		}
		wp_clear_scheduled_hook( $job );
		research_web_hosting_publications_forget_addresses();
	},
	PHP_INT_MAX
);

/**
 * Empties the list of addresses saved for the schedule, and says how many there were.
 *
 * site-enforce calls this every night as well, for a site that came from
 * another host with addresses saved and nothing on the calendar.
 */
function research_web_hosting_publications_forget_addresses( $look_only = false ) {
	global $wpdb;
	$table = $wpdb->prefix . 'teachpress_monitored_sources';
	if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $wpdb->esc_like( $table ) ) ) !== $table ) {
		return 0;
	}
	// The table's name is this site's own prefix and a fixed word; nothing typed by anyone is in the statement.
	$saved = (int) $wpdb->get_var( "SELECT COUNT(*) FROM `{$table}`" ); // phpcs:ignore WordPress.DB.PreparedSQL
	if ( $saved && ! $look_only ) {
		$wpdb->query( "DELETE FROM `{$table}`" ); // phpcs:ignore WordPress.DB.PreparedSQL
	}
	return $saved;
}

// The screen is off the menu.
add_action(
	'admin_menu',
	function () {
		remove_submenu_page( 'publications.php', research_web_hosting_publications_screen() );
	},
	PHP_INT_MAX
);

// Taking it off the menu hides it and does not close it, so its address is refused, for a look and for a save alike.
// WordPress has already tidied the page's name by now, so a name with doubled or backward slashes is the same name here.
// A lookup is refused wherever it is sent: the fields are looked for in the request, not on one screen.
add_action(
	'admin_init',
	function () {
		global $plugin_page;
		if ( is_string( $plugin_page ) && 0 === strcasecmp( $plugin_page, research_web_hosting_publications_screen() ) ) {
			wp_die( 'This screen is switched off on this host.  Bring publications in under Import/Export.', '', array( 'response' => 403 ) );
		}
		foreach ( research_web_hosting_publications_lookup_fields() as $field ) {
			// The plugin acts on any value that is not the empty text, so that is what is refused: a space, a nought and a list all count.
			if ( isset( $_POST[ $field ] ) && '' !== $_POST[ $field ] ) { // phpcs:ignore WordPress.Security.NonceVerification
				wp_die( 'Looking a paper up by its number is switched off on this host.  Bring it in as BibTeX: choose a file or paste the entries.', '', array( 'response' => 403 ) );
			}
		}
	},
	0
);

// Its route in the REST interface is removed, whoever is asking.
add_filter(
	'rest_endpoints',
	function ( $routes ) {
		foreach ( array_keys( (array) $routes ) as $route ) {
			if ( 0 === stripos( (string) $route, '/teachpress/v1/autopublish' ) ) {
				unset( $routes[ $route ] );
			}
		}
		return $routes;
	},
	PHP_INT_MAX
);

// The wall behind the doors.  PHP makes no request while the job's name is running, whatever gave it a handler,
// and none to the lookup services at any time.  An error here is the answer: WordPress sends nothing.
add_filter(
	'pre_http_request',
	function ( $answer, $request, $address ) {
		$host = strtolower( rtrim( (string) wp_parse_url( (string) $address, PHP_URL_HOST ), '.' ) );
		if ( doing_action( research_web_hosting_publications_job() ) || in_array( $host, research_web_hosting_publications_lookups(), true ) ) {
			return new WP_Error( 'http_request_not_executed', 'This host does not make that request.' );
		}
		return $answer;
	},
	PHP_INT_MAX,
	3
);

// One option of the plugin's feeds is not offered on this host.  The feeds themselves are untouched.
// PHP has already turned a dot, a space or an open bracket in the option's name into an underscore, so this is every spelling of it.
unset( $_GET['use_bibtool'], $_REQUEST['use_bibtool'] ); // phpcs:ignore WordPress.Security.NonceVerification

// The import screen offers what works here.  The two choices that would be refused are taken off it,
// so nobody types a list of numbers to be told no.
add_action(
	'admin_head',
	function () {
		global $plugin_page;
		if ( 'teachpress/import.php' !== $plugin_page ) {
			return;
		}
		echo '<script>document.addEventListener("DOMContentLoaded",function(){'
			. 'document.querySelectorAll("#tp_import_file option[value=doi],#tp_import_file option[value=pmid]")'
			. '.forEach(function(e){e.remove();});});</script>' . "\n";
	}
);

/*
 * PHP checks who it is talking to.
 *
 * A request from this site to another server is made over a connection
 * whose certificate is checked.  Code that asks for the check to be skipped
 * is not obeyed: the request is not made.  The one exception is a request
 * to this site itself, which WordPress makes to run its own scheduled work
 * and its own health checks, and which goes nowhere a certificate would
 * protect.
 *
 * It applies to WordPress, every theme and every plugin alike, whoever is
 * signed in and whatever asked.  A plugin that needs the check off to reach
 * a server has a server that needs a proper certificate.
 */
add_filter(
	'pre_http_request',
	function ( $answer, $request, $address ) {
		if ( ! is_array( $request ) || ! array_key_exists( 'sslverify', $request ) || $request['sslverify'] ) {
			return $answer;
		}
		$host = strtolower( rtrim( (string) wp_parse_url( (string) $address, PHP_URL_HOST ), '.' ) );
		$own  = array();
		foreach ( array( home_url(), site_url() ) as $mine ) {
			$own[] = strtolower( rtrim( (string) wp_parse_url( $mine, PHP_URL_HOST ), '.' ) );
		}
		if ( '' !== $host && in_array( $host, $own, true ) ) {
			return $answer;
		}
		return new WP_Error( 'http_request_not_executed', 'This host does not make a request without checking who answers it.' );
	},
	PHP_INT_MAX,
	3
);
