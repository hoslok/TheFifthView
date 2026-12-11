<?php
/**
 * Registers custom post meta (with revisions enabled) and the Topic taxonomy.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Meta_Registrar {

	const META_KEYS = array(
		'fv_schema_version',
		'fv_external_id',
		'fv_is_dev_fixture',
		'fv_editorial_summary',
		'fv_shared_background',
		'fv_perspectives',
		'fv_comparison',
		'fv_sources',
		'fv_corrections',
		'fv_verification_summary',
		'fv_review_status',
		'fv_ads_disabled',
		'fv_is_evergreen',
		'fv_is_featured_lead',
		'fv_research_cutoff_date',
		'fv_parent_published_id',
	);

	public static function init() {
		add_action( 'init', array( __CLASS__, 'register_topic_taxonomy' ) );
		add_action( 'init', array( __CLASS__, 'register_meta_fields' ) );
	}

	public static function register_topic_taxonomy() {
		register_taxonomy(
			'topic',
			array( 'post' ),
			array(
				'labels'            => array(
					'name'          => __( 'Topics', 'fifth-view-core' ),
					'singular_name' => __( 'Topic', 'fifth-view-core' ),
				),
				'public'            => true,
				'hierarchical'      => false,
				'show_in_rest'      => true,
				'show_admin_column' => true,
				'rewrite'           => array( 'slug' => 'topic' ),
			)
		);
	}

	public static function register_meta_fields() {
		$string_keys = array(
			'fv_schema_version',
			'fv_external_id',
			'fv_editorial_summary',
			'fv_shared_background',
			'fv_perspectives',
			'fv_comparison',
			'fv_sources',
			'fv_corrections',
			'fv_verification_summary',
			'fv_review_status',
			'fv_research_cutoff_date',
		);

		foreach ( $string_keys as $key ) {
			register_post_meta(
				'post',
				$key,
				array(
					'type'              => 'string',
					'single'            => true,
					'show_in_rest'      => false, // Exposed only via controlled fifth-view/v1 REST endpoints.
					'revisions_enabled' => true,
					'auth_callback'     => function () {
						return current_user_can( 'edit_posts' );
					},
				)
			);
		}

		$bool_keys = array(
			'fv_is_dev_fixture',
			'fv_ads_disabled',
			'fv_is_evergreen',
			'fv_is_featured_lead',
		);

		foreach ( $bool_keys as $key ) {
			register_post_meta(
				'post',
				$key,
				array(
					'type'              => 'boolean',
					'single'            => true,
					'default'           => false,
					'show_in_rest'      => true,
					'revisions_enabled' => true,
					'auth_callback'     => function () {
						return current_user_can( 'edit_posts' );
					},
				)
			);
		}

		register_post_meta(
			'post',
			'fv_parent_published_id',
			array(
				'type'              => 'integer',
				'single'            => true,
				'default'           => 0,
				'show_in_rest'      => false,
				'revisions_enabled' => false,
				'auth_callback'     => function () {
					return current_user_can( 'edit_posts' );
				},
			)
		);
	}
}
