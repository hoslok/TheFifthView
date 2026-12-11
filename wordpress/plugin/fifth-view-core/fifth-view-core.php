<?php
/**
 * Plugin Name:       The Fifth View Core
 * Plugin URI:        https://thefifthview.in
 * Description:       Core five-perspective editorial data model, revision support, REST API, publication gate, and advertising slot controls for The Fifth View.
 * Version:           1.0.0
 * Requires at least: 6.4
 * Requires PHP:      8.1
 * Author:            The Fifth View
 * License:           GPL-2.0-or-later
 * Text Domain:       fifth-view-core
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'FIFTH_VIEW_CORE_VERSION', '1.0.0' );
define( 'FIFTH_VIEW_SCHEMA_VERSION', '1.0.0' );
define( 'FIFTH_VIEW_PLUGIN_DIR', plugin_dir_path( __FILE__ ) );
define( 'FIFTH_VIEW_PLUGIN_URL', plugin_dir_url( __FILE__ ) );

require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-schema-validator.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-meta-registrar.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-revisions.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-publication-gate.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-renderer.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-rest-api.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-admin-metabox.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-import-export.php';
require_once FIFTH_VIEW_PLUGIN_DIR . 'includes/class-ads-manager.php';

/**
 * Bootstrap plugin modules.
 */
function fifth_view_core_init() {
	Fifth_View_Meta_Registrar::init();
	Fifth_View_Revisions::init();
	Fifth_View_Publication_Gate::init();
	Fifth_View_Renderer::init();
	Fifth_View_REST_API::init();
	Fifth_View_Admin_Metabox::init();
	Fifth_View_Import_Export::init();
	Fifth_View_Ads_Manager::init();
}
add_action( 'plugins_loaded', 'fifth_view_core_init' );

/**
 * Activation: register dedicated least-privilege importer role and flush rewrite rules.
 */
function fifth_view_core_activate() {
	Fifth_View_Meta_Registrar::register_topic_taxonomy();

	// Dedicated role for Studio REST integration: can create/edit drafts, NEVER publish.
	remove_role( 'fv_importer' );
	add_role(
		'fv_importer',
		__( 'Fifth View Studio Importer', 'fifth-view-core' ),
		array(
			'read'              => true,
			'edit_posts'        => true,
			'edit_others_posts' => true,
			'upload_files'      => true,
			'fv_import_drafts'  => true,
		)
	);

	$admin_role = get_role( 'administrator' );
	if ( $admin_role ) {
		$admin_role->add_cap( 'fv_import_drafts' );
	}
	$editor_role = get_role( 'editor' );
	if ( $editor_role ) {
		$editor_role->add_cap( 'fv_import_drafts' );
	}

	flush_rewrite_rules();
}
register_activation_hook( __FILE__, 'fifth_view_core_activate' );

/**
 * Deactivation: flush rewrite rules cleanly without deleting content.
 */
function fifth_view_core_deactivate() {
	flush_rewrite_rules();
}
register_deactivation_hook( __FILE__, 'fifth_view_core_deactivate' );
