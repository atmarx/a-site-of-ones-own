<?php
/**
 * Load the example's stand-in papers into teachPress.
 *
 *     wp eval-file examples/wordpress/load-papers.php PAPERS.bib --user=LOGIN
 *
 * Run as the site's own account, with --user naming someone who may manage
 * publications there: teachPress records who brought an import in.
 *
 * It goes through teachPress's own BibTeX import, the one its Import screen
 * uses, with the screen's defaults: names in any order, tags split at commas.
 * Each entry is matched by its BibTeX key and changed in place if it is
 * already there, so running it twice leaves one copy of every paper.  (Each
 * run still adds a line to teachPress's list of imports.)
 *
 * The file is the example's own, and the loader takes nothing it was not
 * written to carry: letters, digits, spaces and a short list of punctuation.
 * Anything else stops it before teachPress sees a byte.  Nothing is fetched.
 *
 * Exits non-zero, having changed nothing, when the file is missing or
 * refused, or teachPress is not running.  Prints one line per paper.
 *
 * @package research-web-hosting
 */

if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {
	exit( 1 );
}

$research_web_hosting_bib = isset( $args[0] ) ? (string) $args[0] : '';
if ( '' === $research_web_hosting_bib || ! is_file( $research_web_hosting_bib ) || ! is_readable( $research_web_hosting_bib ) ) {
	WP_CLI::error( 'Name the papers file: wp eval-file load-papers.php PAPERS.bib --user=LOGIN' );
}
if ( ! class_exists( 'TP_Bibtex_Import' ) || ! class_exists( 'TP_Publications' ) ) {
	WP_CLI::error( 'teachPress is not running on this site.  Switch it on first.' );
}
if ( ! get_current_user_id() ) {
	WP_CLI::error( 'Say who is bringing the papers in: --user=LOGIN.' );
}

$research_web_hosting_text = (string) file_get_contents( $research_web_hosting_bib );
if ( strlen( $research_web_hosting_text ) > 262144 ) {
	WP_CLI::error( 'The file is larger than the example\'s papers ever are.' );
}
// Letters, digits, space, line ends, the en dash, and BibTeX's own punctuation.
if ( ! preg_match( '/\A[\p{L}\p{N} \n\r\t@{}=,.:;\'%\/()+\-\x{2013}]*\z/u', $research_web_hosting_text ) ) {
	WP_CLI::error( 'The file holds a character the example\'s papers never use.  Nothing was loaded.' );
}

$research_web_hosting_entries = TP_Bibtex_Import::init(
	$research_web_hosting_text,
	array(
		'keyword_separator' => ',',
		'author_format'     => 'dynamic',
		'overwrite'         => true,
		'ignore_tags'       => false,
	)
);

$research_web_hosting_loaded = 0;
foreach ( (array) $research_web_hosting_entries as $research_web_hosting_entry ) {
	if ( empty( $research_web_hosting_entry['entry_id'] ) ) {
		WP_CLI::warning( 'Not loaded: ' . ( $research_web_hosting_entry['bibtex'] ?? '(no key)' ) );
		continue;
	}
	++$research_web_hosting_loaded;
	WP_CLI::log( sprintf( '%s  %s', $research_web_hosting_entry['bibtex'], $research_web_hosting_entry['title'] ?? '' ) );
}
if ( 0 === $research_web_hosting_loaded ) {
	WP_CLI::error( 'No paper was loaded.' );
}
WP_CLI::success( sprintf( '%d papers in place.', $research_web_hosting_loaded ) );
