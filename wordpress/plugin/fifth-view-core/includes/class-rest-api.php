<?php
/**
 * Authenticated REST API endpoints for The Fifth View Studio.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_REST_API {

	const NAMESPACE = 'fifth-view/v1';

	public static function init() {
		add_action( 'rest_api_init', array( __CLASS__, 'register_routes' ) );
	}

	public static function register_routes() {
		register_rest_route(
			self::NAMESPACE,
			'/health',
			array(
				'methods'             => WP_REST_Server::READABLE,
				'callback'            => array( __CLASS__, 'get_health' ),
				'permission_callback' => array( __CLASS__, 'can_import_drafts' ),
			)
		);

		register_rest_route(
			self::NAMESPACE,
			'/taxonomies',
			array(
				'methods'             => WP_REST_Server::READABLE,
				'callback'            => array( __CLASS__, 'get_taxonomies' ),
				'permission_callback' => array( __CLASS__, 'can_import_drafts' ),
			)
		);

		register_rest_route(
			self::NAMESPACE,
			'/articles/validate',
			array(
				'methods'             => WP_REST_Server::CREATABLE,
				'callback'            => array( __CLASS__, 'validate_article' ),
				'permission_callback' => array( __CLASS__, 'can_import_drafts' ),
			)
		);

		register_rest_route(
			self::NAMESPACE,
			'/articles/import',
			array(
				'methods'             => WP_REST_Server::CREATABLE,
				'callback'            => array( __CLASS__, 'import_article' ),
				'permission_callback' => array( __CLASS__, 'can_import_drafts' ),
			)
		);
	}

	public static function can_import_drafts() {
		return current_user_can( 'fv_import_drafts' ) || current_user_can( 'edit_posts' );
	}

	public static function get_health() {
		return rest_ensure_response(
			array(
				'status'         => 'ok',
				'plugin_version' => FIFTH_VIEW_CORE_VERSION,
				'schema_version' => FIFTH_VIEW_SCHEMA_VERSION,
				'site_url'       => home_url(),
			)
		);
	}

	public static function get_taxonomies() {
		$categories = get_categories( array( 'hide_empty' => false ) );
		$topics     = get_terms( array( 'taxonomy' => 'topic', 'hide_empty' => false ) );

		return rest_ensure_response(
			array(
				'categories' => array_map(
					function ( $c ) {
						return array( 'id' => $c->term_id, 'name' => $c->name, 'slug' => $c->slug );
					},
					is_array( $categories ) ? $categories : array()
				),
				'topics'     => array_map(
					function ( $t ) {
						return array( 'id' => $t->term_id, 'name' => $t->name, 'slug' => $t->slug );
					},
					is_array( $topics ) ? $topics : array()
				),
			)
		);
	}

	public static function validate_article( WP_REST_Request $request ) {
		$data   = $request->get_json_params();
		$result = Fifth_View_Schema_Validator::validate_package( $data );
		if ( is_wp_error( $result ) ) {
			return $result;
		}
		return rest_ensure_response( array( 'valid' => true, 'schema_version' => FIFTH_VIEW_SCHEMA_VERSION ) );
	}

	public static function import_article( WP_REST_Request $request ) {
		$data   = $request->get_json_params();
		$result = Fifth_View_Import_Export::import_package_array( $data );
		if ( is_wp_error( $result ) ) {
			return $result;
		}
		return rest_ensure_response( $result );
	}
}
