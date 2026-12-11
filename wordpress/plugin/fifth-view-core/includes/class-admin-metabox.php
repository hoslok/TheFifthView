<?php
/**
 * WordPress Admin Metabox for editing Five-Perspective articles and confirming Human Review.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Admin_Metabox {

	public static function init() {
		add_action( 'add_meta_boxes', array( __CLASS__, 'add_metabox' ) );
		add_action( 'save_post_post', array( __CLASS__, 'save_metabox' ), 10, 2 );
	}

	public static function add_metabox() {
		add_meta_box(
			'fv_editorial_suite',
			__( 'The Fifth View — Five-Perspective Editor & Publishing Checklist', 'fifth-view-core' ),
			array( __CLASS__, 'render_metabox' ),
			'post',
			'normal',
			'high'
		);
	}

	public static function render_metabox( $post ) {
		wp_nonce_field( 'fv_save_metabox_action', 'fv_metabox_nonce' );

		$schema_version = get_post_meta( $post->ID, 'fv_schema_version', true );
		$summary        = get_post_meta( $post->ID, 'fv_editorial_summary', true );
		$perspectives   = json_decode( (string) get_post_meta( $post->ID, 'fv_perspectives', true ), true );
		$review         = json_decode( (string) get_post_meta( $post->ID, 'fv_review_status', true ), true );
		$ads_disabled   = (bool) get_post_meta( $post->ID, 'fv_ads_disabled', true );
		$is_evergreen   = (bool) get_post_meta( $post->ID, 'fv_is_evergreen', true );
		$is_featured    = (bool) get_post_meta( $post->ID, 'fv_is_featured_lead', true );
		$gate           = Fifth_View_Publication_Gate::check_readiness( $post->ID );
		?>
		<div class="fv-admin-box">
			<p>
				<label><input type="checkbox" name="fv_human_reviewed" value="1" <?php checked( ! empty( $review['human_reviewed'] ) ); ?> />
				<strong><?php esc_html_e( 'I confirm human editorial review is complete (required before publishing).', 'fifth-view-core' ); ?></strong></label>
			</p>
			<p>
				<label><input type="checkbox" name="fv_ads_disabled" value="1" <?php checked( $ads_disabled ); ?> />
				<?php esc_html_e( 'Disable advertisements on this article', 'fifth-view-core' ); ?></label>
				&nbsp;&nbsp;
				<label><input type="checkbox" name="fv_is_evergreen" value="1" <?php checked( $is_evergreen ); ?> />
				<?php esc_html_e( 'Mark as Evergreen Analysis', 'fifth-view-core' ); ?></label>
				&nbsp;&nbsp;
				<label><input type="checkbox" name="fv_is_featured_lead" value="1" <?php checked( $is_featured ); ?> />
				<?php esc_html_e( 'Feature as Homepage Lead Story', 'fifth-view-core' ); ?></label>
			</p>
			<?php if ( ! empty( $schema_version ) && ! $gate['ready'] ) : ?>
				<div class="notice notice-warning inline"><p><strong><?php esc_html_e( 'Publishing Readiness Issues:', 'fifth-view-core' ); ?></strong></p>
				<ul><?php foreach ( $gate['errors'] as $e ) : ?><li><?php echo esc_html( $e ); ?></li><?php endforeach; ?></ul></div>
			<?php elseif ( ! empty( $schema_version ) ) : ?>
				<div class="notice notice-success inline"><p><?php esc_html_e( 'All automated & human readiness checks passed.', 'fifth-view-core' ); ?></p></div>
			<?php endif; ?>

			<p>
				<label for="fv_editorial_summary"><strong><?php esc_html_e( 'Editorial Summary', 'fifth-view-core' ); ?></strong></label><br/>
				<textarea id="fv_editorial_summary" name="fv_editorial_summary" rows="3" style="width:100%;"><?php echo esc_textarea( (string) $summary ); ?></textarea>
			</p>

			<?php if ( is_array( $perspectives ) ) : ?>
				<details open>
					<summary><strong><?php esc_html_e( 'Edit Five Perspectives', 'fifth-view-core' ); ?></strong></summary>
					<?php foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) :
						$p = $perspectives[ $key ] ?? array();
						?>
						<div style="border:1px solid #ddd;padding:10px;margin:10px 0;background:#fafafa;">
							<h4><?php echo esc_html( $p['label'] ?? ucwords( str_replace( '_', ' ', $key ) ) ); ?></h4>
							<p><label>Headline<br/>
								<input type="text" name="fv_p[<?php echo esc_attr( $key ); ?>][headline]" value="<?php echo esc_attr( $p['headline'] ?? '' ); ?>" style="width:100%;" />
							</label></p>
							<p><label>Thesis<br/>
								<textarea name="fv_p[<?php echo esc_attr( $key ); ?>][thesis]" rows="2" style="width:100%;"><?php echo esc_textarea( $p['thesis'] ?? '' ); ?></textarea>
							</label></p>
							<p><label>Body HTML<br/>
								<textarea name="fv_p[<?php echo esc_attr( $key ); ?>][body_html]" rows="6" style="width:100%;"><?php echo esc_textarea( $p['body_html'] ?? '' ); ?></textarea>
							</label></p>
						</div>
					<?php endforeach; ?>
				</details>
			<?php endif; ?>
		</div>
		<?php
	}

	public static function save_metabox( $post_id, $post ) {
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! isset( $_POST['fv_metabox_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['fv_metabox_nonce'] ) ), 'fv_save_metabox_action' ) ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}

		update_post_meta( $post_id, 'fv_ads_disabled', ! empty( $_POST['fv_ads_disabled'] ) ? 1 : 0 );
		update_post_meta( $post_id, 'fv_is_evergreen', ! empty( $_POST['fv_is_evergreen'] ) ? 1 : 0 );
		update_post_meta( $post_id, 'fv_is_featured_lead', ! empty( $_POST['fv_is_featured_lead'] ) ? 1 : 0 );

		if ( isset( $_POST['fv_editorial_summary'] ) ) {
			update_post_meta( $post_id, 'fv_editorial_summary', sanitize_textarea_field( wp_unslash( $_POST['fv_editorial_summary'] ) ) );
		}

		$human_reviewed = ! empty( $_POST['fv_human_reviewed'] );
		update_post_meta(
			$post_id,
			'fv_review_status',
			wp_json_encode(
				array(
					'human_reviewed' => $human_reviewed,
					'reviewed_at'    => $human_reviewed ? gmdate( 'c' ) : '',
					'reviewed_by'    => $human_reviewed ? get_current_user_id() : 0,
				)
			)
		);

		if ( isset( $_POST['fv_p'] ) && is_array( $_POST['fv_p'] ) ) {
			$existing = json_decode( (string) get_post_meta( $post_id, 'fv_perspectives', true ), true );
			if ( is_array( $existing ) ) {
				foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) {
					if ( isset( $_POST['fv_p'][ $key ] ) && is_array( $_POST['fv_p'][ $key ] ) ) {
						// phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotSanitized
						$raw_p = wp_unslash( $_POST['fv_p'][ $key ] );
						$existing[ $key ]['headline']  = sanitize_text_field( $raw_p['headline'] ?? '' );
						$existing[ $key ]['thesis']    = sanitize_textarea_field( $raw_p['thesis'] ?? '' );
						$existing[ $key ]['body_html'] = Fifth_View_Schema_Validator::sanitize_html( $raw_p['body_html'] ?? '' );
					}
				}
				update_post_meta( $post_id, 'fv_perspectives', wp_json_encode( $existing ) );
			}
		}
	}
}
