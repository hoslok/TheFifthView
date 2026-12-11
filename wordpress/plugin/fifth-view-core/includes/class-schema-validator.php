<?php
/**
 * Validates and sanitizes incoming Fifth View Article Packages (v1.0.0).
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Schema_Validator {

	const PERSPECTIVE_KEYS = array(
		'far_left',
		'centre_left',
		'centre',
		'centre_right',
		'far_right',
	);

	/**
	 * Strict HTML allowlist for imported editorial prose.
	 * Blocks scripts, iframes, event handlers, and dangerous URI schemes.
	 */
	public static function get_allowed_html() {
		return array(
			'p'          => array( 'class' => true ),
			'h2'         => array( 'id' => true ),
			'h3'         => array( 'id' => true ),
			'h4'         => array( 'id' => true ),
			'strong'     => array(),
			'em'         => array(),
			'b'          => array(),
			'i'          => array(),
			'ul'         => array(),
			'ol'         => array(),
			'li'         => array(),
			'blockquote' => array( 'cite' => true ),
			'sup'        => array( 'class' => true ),
			'a'          => array(
				'href'   => true,
				'title'  => true,
				'rel'    => true,
				'target' => true,
			),
			'table'      => array(),
			'thead'      => array(),
			'tbody'      => array(),
			'tr'         => array(),
			'th'         => array( 'scope' => true ),
			'td'         => array(),
			'br'         => array(),
		);
	}

	/**
	 * Sanitize an editorial HTML fragment safely.
	 */
	public static function sanitize_html( $html ) {
		if ( ! is_string( $html ) ) {
			return '';
		}
		return wp_kses( $html, self::get_allowed_html() );
	}

	/**
	 * Validate an article package array against schema v1.0.0.
	 *
	 * @param array $data Decoded JSON payload.
	 * @return true|WP_Error
	 */
	public static function validate_package( $data ) {
		if ( ! is_array( $data ) ) {
			return new WP_Error( 'fv_invalid_payload', 'Payload must be a JSON object.', array( 'status' => 400 ) );
		}

		$required = array(
			'schema_version',
			'external_id',
			'title',
			'slug',
			'editorial_summary',
			'category',
			'research_cutoff_date',
			'shared_background',
			'perspectives',
			'comparison',
			'sources',
			'seo',
			'verification_summary',
		);

		foreach ( $required as $field ) {
			if ( ! array_key_exists( $field, $data ) ) {
				return new WP_Error(
					'fv_missing_field',
					sprintf( 'Missing required field: %s', $field ),
					array( 'status' => 422 )
				);
			}
		}

		if ( FIFTH_VIEW_SCHEMA_VERSION !== $data['schema_version'] ) {
			return new WP_Error(
				'fv_schema_mismatch',
				sprintf( 'Unsupported schema_version: %s. Expected %s.', (string) $data['schema_version'], FIFTH_VIEW_SCHEMA_VERSION ),
				array( 'status' => 422 )
			);
		}

		if ( empty( $data['shared_background']['sections'] ) || ! is_array( $data['shared_background']['sections'] ) ) {
			return new WP_Error( 'fv_invalid_background', 'shared_background.sections must be a non-empty array.', array( 'status' => 422 ) );
		}

		if ( ! is_array( $data['perspectives'] ) ) {
			return new WP_Error( 'fv_invalid_perspectives', 'perspectives must be an object.', array( 'status' => 422 ) );
		}

		foreach ( self::PERSPECTIVE_KEYS as $key ) {
			if ( empty( $data['perspectives'][ $key ] ) || ! is_array( $data['perspectives'][ $key ] ) ) {
				return new WP_Error(
					'fv_missing_perspective',
					sprintf( 'Missing perspective: %s', $key ),
					array( 'status' => 422 )
				);
			}
			$p = $data['perspectives'][ $key ];
			foreach ( array( 'headline', 'subtitle', 'thesis', 'body_html' ) as $pfield ) {
				if ( empty( $p[ $pfield ] ) || ! is_string( $p[ $pfield ] ) ) {
					return new WP_Error(
						'fv_invalid_perspective_field',
						sprintf( 'Perspective %s missing %s', $key, $pfield ),
						array( 'status' => 422 )
					);
				}
			}
		}

		if ( empty( $data['sources'] ) || ! is_array( $data['sources'] ) ) {
			return new WP_Error( 'fv_missing_sources', 'At least one source record is required.', array( 'status' => 422 ) );
		}

		$source_ids = array();
		foreach ( $data['sources'] as $src ) {
			if ( empty( $src['source_id'] ) || empty( $src['title'] ) || empty( $src['url'] ) ) {
				return new WP_Error( 'fv_invalid_source', 'Each source must include source_id, title, and url.', array( 'status' => 422 ) );
			}
			$scheme = wp_parse_url( $src['url'], PHP_URL_SCHEME );
			if ( ! in_array( strtolower( (string) $scheme ), array( 'http', 'https' ), true ) ) {
				return new WP_Error( 'fv_unsafe_source_url', 'Source URLs must use http or https.', array( 'status' => 422 ) );
			}
			$source_ids[ $src['source_id'] ] = true;
		}

		return true;
	}

	/**
	 * Deep-sanitize an already-validated package before storing in WordPress post meta.
	 */
	public static function sanitize_package( array $data ) {
		$clean = array(
			'schema_version'       => sanitize_text_field( $data['schema_version'] ),
			'external_id'          => sanitize_text_field( $data['external_id'] ),
			'is_dev_fixture'       => ! empty( $data['is_dev_fixture'] ),
			'title'                => sanitize_text_field( $data['title'] ),
			'slug'                 => sanitize_title( $data['slug'] ),
			'editorial_summary'    => sanitize_textarea_field( $data['editorial_summary'] ),
			'category'             => sanitize_text_field( $data['category'] ),
			'tags'                 => array_map( 'sanitize_text_field', (array) ( $data['tags'] ?? array() ) ),
			'topics'               => array_map( 'sanitize_text_field', (array) ( $data['topics'] ?? array() ) ),
			'is_evergreen'         => ! empty( $data['is_evergreen'] ),
			'ads_disabled'         => ! empty( $data['ads_disabled'] ),
			'research_cutoff_date' => sanitize_text_field( $data['research_cutoff_date'] ),
			'shared_background'    => array(
				'sections'      => array(),
				'uncertainties' => array_map( 'sanitize_text_field', (array) ( $data['shared_background']['uncertainties'] ?? array() ) ),
			),
			'perspectives'         => array(),
			'comparison'           => array(
				'agreements'           => array_map( 'sanitize_text_field', (array) ( $data['comparison']['agreements'] ?? array() ) ),
				'disagreements'        => array_map( 'sanitize_text_field', (array) ( $data['comparison']['disagreements'] ?? array() ) ),
				'rows'                 => array(),
				'unresolved_questions' => array_map( 'sanitize_text_field', (array) ( $data['comparison']['unresolved_questions'] ?? array() ) ),
			),
			'sources'              => array(),
			'corrections'          => array(),
			'seo'                  => array(
				'seo_title'            => sanitize_text_field( $data['seo']['seo_title'] ?? '' ),
				'meta_description'     => sanitize_textarea_field( $data['seo']['meta_description'] ?? '' ),
				'og_title'             => sanitize_text_field( $data['seo']['og_title'] ?? '' ),
				'og_description'       => sanitize_textarea_field( $data['seo']['og_description'] ?? '' ),
				'image_alt_suggestion' => sanitize_text_field( $data['seo']['image_alt_suggestion'] ?? '' ),
			),
			'verification_summary' => array(
				'critical_unresolved' => (int) ( $data['verification_summary']['critical_unresolved'] ?? 0 ),
				'high_unresolved'     => (int) ( $data['verification_summary']['high_unresolved'] ?? 0 ),
				'medium_unresolved'   => (int) ( $data['verification_summary']['medium_unresolved'] ?? 0 ),
				'supported_claims'    => (int) ( $data['verification_summary']['supported_claims'] ?? 0 ),
				'gate_passed'         => ! empty( $data['verification_summary']['gate_passed'] ),
				'cutoff_date'         => sanitize_text_field( $data['verification_summary']['cutoff_date'] ?? '' ),
				'notes'               => sanitize_textarea_field( $data['verification_summary']['notes'] ?? '' ),
			),
		);

		foreach ( $data['shared_background']['sections'] as $sec ) {
			$clean['shared_background']['sections'][] = array(
				'heading'      => sanitize_text_field( $sec['heading'] ?? '' ),
				'body_html'    => self::sanitize_html( $sec['body_html'] ?? '' ),
				'citation_ids' => array_map( 'sanitize_text_field', (array) ( $sec['citation_ids'] ?? array() ) ),
			);
		}

		foreach ( self::PERSPECTIVE_KEYS as $key ) {
			$p                               = $data['perspectives'][ $key ];
			$clean['perspectives'][ $key ] = array(
				'id'                   => $key,
				'label'                => sanitize_text_field( $p['label'] ?? ucwords( str_replace( '_', ' ', $key ) ) ),
				'headline'             => sanitize_text_field( $p['headline'] ),
				'subtitle'             => sanitize_text_field( $p['subtitle'] ),
				'thesis'               => sanitize_textarea_field( $p['thesis'] ),
				'body_html'            => self::sanitize_html( $p['body_html'] ),
				'citation_ids'         => array_map( 'sanitize_text_field', (array) ( $p['citation_ids'] ?? array() ) ),
				'reading_time_minutes' => max( 1, (int) ( $p['reading_time_minutes'] ?? 4 ) ),
				'editorial_notes'      => sanitize_textarea_field( $p['editorial_notes'] ?? '' ),
			);
		}

		foreach ( (array) ( $data['comparison']['rows'] ?? array() ) as $row ) {
			$clean_row = array( 'dimension' => sanitize_text_field( $row['dimension'] ?? '' ) );
			foreach ( self::PERSPECTIVE_KEYS as $key ) {
				$clean_row[ $key ] = sanitize_text_field( $row[ $key ] ?? '' );
			}
			$clean['comparison']['rows'][] = $clean_row;
		}

		foreach ( $data['sources'] as $src ) {
			$clean['sources'][] = array(
				'source_id'        => sanitize_text_field( $src['source_id'] ),
				'title'            => sanitize_text_field( $src['title'] ),
				'publisher'        => sanitize_text_field( $src['publisher'] ?? '' ),
				'author'           => sanitize_text_field( $src['author'] ?? '' ),
				'publication_date' => sanitize_text_field( $src['publication_date'] ?? '' ),
				'url'              => esc_url_raw( $src['url'], array( 'http', 'https' ) ),
				'source_type'      => sanitize_text_field( $src['source_type'] ?? 'secondary_reporting' ),
				'retrieval_date'   => sanitize_text_field( $src['retrieval_date'] ?? '' ),
				'retrieval_status' => sanitize_text_field( $src['retrieval_status'] ?? 'full_document' ),
				'excerpt'          => sanitize_textarea_field( $src['excerpt'] ?? '' ),
			);
		}

		foreach ( (array) ( $data['corrections'] ?? array() ) as $corr ) {
			$clean['corrections'][] = array(
				'date'    => sanitize_text_field( $corr['date'] ?? '' ),
				'type'    => sanitize_text_field( $corr['type'] ?? 'correction' ),
				'summary' => sanitize_textarea_field( $corr['summary'] ?? '' ),
			);
		}

		return $clean;
	}
}
