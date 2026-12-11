<?php
/**
 * Uninstall handler for The Fifth View Core.
 * Preserves all published articles and post metadata for content portability.
 */

if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}

delete_option( 'fv_ads_settings' );
remove_role( 'fv_importer' );
