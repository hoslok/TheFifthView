<?php
/**
 * Enforces editorial and factual readiness before a Five-Perspective article can be published.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Publication_Gate {

	public static function init() {
		add_action( 'transition_post_status', array( __CLASS__, 'enforce_gate_on_publish' ), 10, 3 );
		add_action( 'admin_notices', array( __CLASS__, 'render_gate_notice' ) );
	}

	/**
	 * Evaluate whether a post passes all publication readiness checks.
	 *
	 * @param int $post_id Post ID.
	 * @return array{ready: bool, errors: string[]}
	 */
	public static function check_readiness( $post_id ) {
		$errors         = array();
		$schema_version = get_post_meta( $post_id, 'fv_schema_version', true );

		// Non-Fifth-View standard pages/posts are not gated here.
		if ( empty( $schema_version ) ) {
			return array( 'ready' => true, 'errors' => array() );
		}

		$is_dev_fixture = (bool) get_post_meta( $post_id, 'fv_is_dev_fixture', true );
		if ( $is_dev_fixture ) {
			$errors[] = __( 'Development fixtures cannot be published to production.', 'fifth-view-core' );
		}

		$perspectives = json_decode( (string) get_post_meta( $post_id, 'fv_perspectives', true ), true );
		if ( ! is_array( $perspectives ) ) {
			$errors[] = __( 'Five-perspective data is missing.', 'fifth-view-core' );
		} else {
			foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) {
				if ( empty( $perspectives[ $key ]['body_html'] ) ) {
					$errors[] = sprintf( __( 'Perspective "%s" is empty.', 'fifth-view-core' ), $key );
				}
			}
		}

		$sources = json_decode( (string) get_post_meta( $post_id, 'fv_sources', true ), true );
		if ( empty( $sources ) || ! is_array( $sources ) ) {
			$errors[] = __( 'At least one verified source record is required.', 'fifth-view-core' );
		}

		$verification = json_decode( (string) get_post_meta( $post_id, 'fv_verification_summary', true ), true );
		if ( is_array( $verification ) && ! empty( $verification['critical_unresolved'] ) ) {
			$errors[] = sprintf(
				__( '%d unresolved Critical verification finding(s) remain.', 'fifth-view-core' ),
				(int) $verification['critical_unresolved']
			);
		}

		$review = json_decode( (string) get_post_meta( $post_id, 'fv_review_status', true ), true );
		if ( empty( $review['human_reviewed'] ) ) {
			$errors[] = __( 'Human editorial review has not been confirmed in the Publishing Checklist.', 'fifth-view-core' );
		}

		return array(
			'ready'  => empty( $errors ),
			'errors' => $errors,
		);
	}

	public static function enforce_gate_on_publish( $new_status, $old_status, $post ) {
		if ( 'post' !== $post->post_type ) {
			return;
		}
		if ( ! in_array( $new_status, array( 'publish', 'future' ), true ) ) {
			return;
		}

		$check = self::check_readiness( $post->ID );
		if ( ! $check['ready'] ) {
			remove_action( 'transition_post_status', array( __CLASS__, 'enforce_gate_on_publish' ), 10 );
			wp_update_post(
				array(
					'ID'          => $post->ID,
					'post_status' => 'draft',
				)
			);
			add_action( 'transition_post_status', array( __CLASS__, 'enforce_gate_on_publish' ), 10, 3 );
			set_transient( 'fv_gate_errors_' . get_current_user_id(), $check['errors'], 60 );
		}
	}

	public static function render_gate_notice() {
		$key    = 'fv_gate_errors_' . get_current_user_id();
		$errors = get_transient( $key );
		if ( empty( $errors ) || ! is_array( $errors ) ) {
			return;
		}
		delete_transient( $key );
		echo '<div class="notice notice-error is-dismissible"><p><strong>' . esc_html__( 'The Fifth View Publication Gate blocked publishing (saved as Draft):', 'fifth-view-core' ) . '</strong></p><ul>';
		foreach ( $errors as $err ) {
			echo '<li>' . esc_html( $err ) . '</li>';
		}
		echo '</ul></div>';
	}
}
