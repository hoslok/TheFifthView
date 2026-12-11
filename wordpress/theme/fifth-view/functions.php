<?php
/**
 * The Fifth View Theme functions and definitions.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'FIFTH_VIEW_THEME_VERSION', '1.0.0' );

function fifth_view_setup() {
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'html5', array( 'search-form', 'gallery', 'caption', 'style', 'script' ) );
	add_theme_support( 'automatic-feed-links' );

	register_nav_menus(
		array(
			'primary' => __( 'Primary Categories', 'fifth-view' ),
			'footer'  => __( 'Footer Trust & Policy Links', 'fifth-view' ),
		)
	);
}
add_action( 'after_setup_theme', 'fifth_view_setup' );

function fifth_view_enqueue_assets() {
	wp_enqueue_style(
		'fifth-view-main',
		get_template_directory_uri() . '/assets/css/main.css',
		array(),
		FIFTH_VIEW_THEME_VERSION
	);
	wp_enqueue_script(
		'fifth-view-nav',
		get_template_directory_uri() . '/assets/js/nav.js',
		array(),
		FIFTH_VIEW_THEME_VERSION,
		true
	);
}
add_action( 'wp_enqueue_scripts', 'fifth_view_enqueue_assets' );

/**
 * Helper to render an ad slot safely even if core plugin is temporarily deactivated.
 */
function fifth_view_render_ad( $slot_key, $post_id = 0 ) {
	if ( class_exists( 'Fifth_View_Ads_Manager' ) ) {
		return Fifth_View_Ads_Manager::render_slot( $slot_key, $post_id );
	}
	return '';
}
