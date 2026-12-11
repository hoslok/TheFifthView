<?php
/**
 * Ensures WordPress revisions preserve all Fifth View structured metadata.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Revisions {

	public static function init() {
		add_filter( 'wp_post_revision_meta_keys', array( __CLASS__, 'include_fv_meta_keys' ) );
	}

	public static function include_fv_meta_keys( $keys ) {
		foreach ( Fifth_View_Meta_Registrar::META_KEYS as $fv_key ) {
			if ( 'fv_parent_published_id' !== $fv_key && ! in_array( $fv_key, $keys, true ) ) {
				$keys[] = $fv_key;
			}
		}
		return $keys;
	}
}
