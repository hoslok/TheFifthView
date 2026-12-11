<?php
/**
 * Handles idempotent JSON article import (REST & manual upload) and portable JSON/Markdown export.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Import_Export {

	public static function init() {
		add_action( 'admin_menu', array( __CLASS__, 'register_tools_page' ) );
		add_action( 'admin_post_fv_manual_import', array( __CLASS__, 'handle_manual_import' ) );
		add_action( 'admin_post_fv_export_article', array( __CLASS__, 'handle_export_article' ) );
	}

	public static function register_tools_page() {
		add_management_page(
			__( 'Fifth View Import / Export', 'fifth-view-core' ),
			__( 'Fifth View Import/Export', 'fifth-view-core' ),
			'edit_posts',
			'fifth-view-import-export',
			array( __CLASS__, 'render_tools_page' )
		);
	}

	/**
	 * Import a validated package array as an unpublished WordPress draft.
	 * Protects published articles from silent overwrites.
	 *
	 * @param array $raw_data Decoded JSON package.
	 * @return array|WP_Error
	 */
	public static function import_package_array( $raw_data ) {
		$valid = Fifth_View_Schema_Validator::validate_package( $raw_data );
		if ( is_wp_error( $valid ) ) {
			return $valid;
		}

		$pkg         = Fifth_View_Schema_Validator::sanitize_package( $raw_data );
		$external_id = $pkg['external_id'];

		// Idempotent lookup by external_id.
		$existing = get_posts(
			array(
				'post_type'      => 'post',
				'post_status'    => array( 'draft', 'pending', 'future', 'publish', 'private' ),
				'meta_key'       => 'fv_external_id',
				'meta_value'     => $external_id,
				'posts_per_page' => 1,
				'fields'         => 'ids',
			)
		);

		$target_post_id      = 0;
		$parent_published_id = 0;
		$action              = 'created_draft';

		if ( ! empty( $existing ) ) {
			$found_id     = (int) $existing[0];
			$found_status = get_post_status( $found_id );
			if ( 'publish' === $found_status || 'future' === $found_status ) {
				// Never silently overwrite a published article: create a separate reviewable draft.
				$parent_published_id = $found_id;
				$action              = 'created_update_draft';
			} else {
				$target_post_id = $found_id;
				$action         = 'updated_draft';
			}
		}

		$fallback_content = self::build_portable_post_content( $pkg );

		$post_args = array(
			'post_type'    => 'post',
			'post_status'  => 'draft',
			'post_title'   => $pkg['title'],
			'post_name'    => $pkg['slug'],
			'post_excerpt' => $pkg['editorial_summary'],
			'post_content' => $fallback_content,
		);

		if ( $target_post_id > 0 ) {
			$post_args['ID'] = $target_post_id;
			$post_id         = wp_update_post( $post_args, true );
		} else {
			$post_id = wp_insert_post( $post_args, true );
		}

		if ( is_wp_error( $post_id ) ) {
			return $post_id;
		}

		// Categories, Tags, Topics.
		if ( ! empty( $pkg['category'] ) ) {
			$cat = get_term_by( 'name', $pkg['category'], 'category' );
			if ( ! $cat ) {
				$created_cat = wp_insert_term( $pkg['category'], 'category' );
				$cat_id      = ! is_wp_error( $created_cat ) ? (int) $created_cat['term_id'] : 0;
			} else {
				$cat_id = (int) $cat->term_id;
			}
			if ( $cat_id > 0 ) {
				wp_set_post_categories( $post_id, array( $cat_id ), false );
			}
		}

		if ( ! empty( $pkg['tags'] ) ) {
			wp_set_post_tags( $post_id, $pkg['tags'], false );
		}

		if ( ! empty( $pkg['topics'] ) ) {
			wp_set_object_terms( $post_id, $pkg['topics'], 'topic', false );
		}

		// Store structured meta (revisions_enabled).
		update_post_meta( $post_id, 'fv_schema_version', $pkg['schema_version'] );
		update_post_meta( $post_id, 'fv_external_id', $parent_published_id > 0 ? $external_id . '-rev-' . gmdate( 'YmdHis' ) : $external_id );
		update_post_meta( $post_id, 'fv_is_dev_fixture', $pkg['is_dev_fixture'] ? 1 : 0 );
		update_post_meta( $post_id, 'fv_editorial_summary', $pkg['editorial_summary'] );
		update_post_meta( $post_id, 'fv_shared_background', wp_json_encode( $pkg['shared_background'] ) );
		update_post_meta( $post_id, 'fv_perspectives', wp_json_encode( $pkg['perspectives'] ) );
		update_post_meta( $post_id, 'fv_comparison', wp_json_encode( $pkg['comparison'] ) );
		update_post_meta( $post_id, 'fv_sources', wp_json_encode( $pkg['sources'] ) );
		update_post_meta( $post_id, 'fv_corrections', wp_json_encode( $pkg['corrections'] ) );
		update_post_meta( $post_id, 'fv_verification_summary', wp_json_encode( $pkg['verification_summary'] ) );
		update_post_meta( $post_id, 'fv_ads_disabled', $pkg['ads_disabled'] ? 1 : 0 );
		update_post_meta( $post_id, 'fv_is_evergreen', $pkg['is_evergreen'] ? 1 : 0 );
		update_post_meta( $post_id, 'fv_research_cutoff_date', $pkg['research_cutoff_date'] );

		if ( $parent_published_id > 0 ) {
			update_post_meta( $post_id, 'fv_parent_published_id', $parent_published_id );
		}

		// Never auto-mark as human reviewed on import.
		update_post_meta(
			$post_id,
			'fv_review_status',
			wp_json_encode(
				array(
					'human_reviewed' => false,
					'reviewed_at'    => '',
					'reviewed_by'    => 0,
				)
			)
		);

		// Populate Rank Math SEO meta if Rank Math is active.
		if ( ! empty( $pkg['seo']['seo_title'] ) ) {
			update_post_meta( $post_id, 'rank_math_title', $pkg['seo']['seo_title'] );
		}
		if ( ! empty( $pkg['seo']['meta_description'] ) ) {
			update_post_meta( $post_id, 'rank_math_description', $pkg['seo']['meta_description'] );
		}

		return array(
			'status'              => $action,
			'post_id'             => (int) $post_id,
			'parent_published_id' => $parent_published_id,
			'edit_url'            => get_edit_post_link( $post_id, 'raw' ),
			'preview_url'         => get_preview_post_link( $post_id ),
		);
	}

	/**
	 * Builds clean, searchable, portable HTML stored in post_content.
	 */
	public static function build_portable_post_content( array $pkg ) {
		$out  = '<!-- wp:fifth-view/analysis {"schema":"1.0.0"} -->' . "\n";
		$out .= '<div class="fv-portable-archive">' . "\n";
		$out .= '<h2>Shared Factual Background</h2>' . "\n";
		foreach ( $pkg['shared_background']['sections'] as $sec ) {
			$out .= '<h3>' . esc_html( $sec['heading'] ) . '</h3>' . "\n";
			$out .= $sec['body_html'] . "\n";
		}
		foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) {
			$p    = $pkg['perspectives'][ $key ];
			$out .= '<section data-fv-perspective="' . esc_attr( $key ) . '">' . "\n";
			$out .= '<h2>' . esc_html( $p['label'] . ': ' . $p['headline'] ) . '</h2>' . "\n";
			$out .= '<p><em>' . esc_html( $p['thesis'] ) . '</em></p>' . "\n";
			$out .= $p['body_html'] . "\n";
			$out .= '</section>' . "\n";
		}
		$out .= '</div>' . "\n";
		$out .= '<!-- /wp:fifth-view/analysis -->';
		return $out;
	}

	public static function render_tools_page() {
		if ( ! current_user_can( 'edit_posts' ) ) {
			wp_die( esc_html__( 'Unauthorized.', 'fifth-view-core' ) );
		}
		$posts = get_posts(
			array(
				'post_type'      => 'post',
				'post_status'    => array( 'publish', 'draft', 'pending' ),
				'meta_key'       => 'fv_schema_version',
				'posts_per_page' => 50,
			)
		);
		?>
		<div class="wrap">
			<h1><?php esc_html_e( 'The Fifth View — Manual JSON Import & Portable Export', 'fifth-view-core' ); ?></h1>
			<h2><?php esc_html_e( 'Import Article Package (.json)', 'fifth-view-core' ); ?></h2>
			<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>" enctype="multipart/form-data">
				<?php wp_nonce_field( 'fv_manual_import_action', 'fv_manual_import_nonce' ); ?>
				<input type="hidden" name="action" value="fv_manual_import" />
				<input type="file" name="fv_package_file" accept=".json,application/json" required />
				<?php submit_button( __( 'Import as Draft', 'fifth-view-core' ) ); ?>
			</form>
			<hr />
			<h2><?php esc_html_e( 'Export Articles (Portable JSON / Markdown)', 'fifth-view-core' ); ?></h2>
			<table class="widefat striped">
				<thead><tr><th>Title</th><th>Status</th><th>Export</th></tr></thead>
				<tbody>
				<?php foreach ( $posts as $p ) : ?>
					<tr>
						<td><?php echo esc_html( $p->post_title ); ?></td>
						<td><?php echo esc_html( $p->post_status ); ?></td>
						<td>
							<a class="button" href="<?php echo esc_url( wp_nonce_url( admin_url( 'admin-post.php?action=fv_export_article&format=json&post_id=' . $p->ID ), 'fv_export_' . $p->ID ) ); ?>">JSON</a>
							<a class="button" href="<?php echo esc_url( wp_nonce_url( admin_url( 'admin-post.php?action=fv_export_article&format=md&post_id=' . $p->ID ), 'fv_export_' . $p->ID ) ); ?>">Markdown</a>
						</td>
					</tr>
				<?php endforeach; ?>
				</tbody>
			</table>
		</div>
		<?php
	}

	public static function handle_manual_import() {
		if ( ! current_user_can( 'edit_posts' ) || ! check_admin_referer( 'fv_manual_import_action', 'fv_manual_import_nonce' ) ) {
			wp_die( esc_html__( 'Unauthorized.', 'fifth-view-core' ) );
		}
		if ( empty( $_FILES['fv_package_file']['tmp_name'] ) ) {
			wp_die( esc_html__( 'No file uploaded.', 'fifth-view-core' ) );
		}
		// phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents
		$raw  = file_get_contents( $_FILES['fv_package_file']['tmp_name'] );
		$data = json_decode( (string) $raw, true );
		$res  = self::import_package_array( $data );
		if ( is_wp_error( $res ) ) {
			wp_die( esc_html( $res->get_error_message() ) );
		}
		wp_safe_redirect( $res['edit_url'] );
		exit;
	}

	public static function handle_export_article() {
		$post_id = isset( $_GET['post_id'] ) ? (int) $_GET['post_id'] : 0;
		if ( ! current_user_can( 'edit_post', $post_id ) || ! check_admin_referer( 'fv_export_' . $post_id ) ) {
			wp_die( esc_html__( 'Unauthorized.', 'fifth-view-core' ) );
		}
		$post = get_post( $post_id );
		if ( ! $post ) {
			wp_die( esc_html__( 'Not found.', 'fifth-view-core' ) );
		}
		$format = ( isset( $_GET['format'] ) && 'md' === $_GET['format'] ) ? 'md' : 'json';

		$export = array(
			'schema_version'       => get_post_meta( $post_id, 'fv_schema_version', true ),
			'external_id'          => get_post_meta( $post_id, 'fv_external_id', true ),
			'title'                => $post->post_title,
			'slug'                 => $post->post_name,
			'editorial_summary'    => get_post_meta( $post_id, 'fv_editorial_summary', true ),
			'research_cutoff_date' => get_post_meta( $post_id, 'fv_research_cutoff_date', true ),
			'shared_background'    => json_decode( (string) get_post_meta( $post_id, 'fv_shared_background', true ), true ),
			'perspectives'         => json_decode( (string) get_post_meta( $post_id, 'fv_perspectives', true ), true ),
			'comparison'           => json_decode( (string) get_post_meta( $post_id, 'fv_comparison', true ), true ),
			'sources'              => json_decode( (string) get_post_meta( $post_id, 'fv_sources', true ), true ),
			'corrections'          => json_decode( (string) get_post_meta( $post_id, 'fv_corrections', true ), true ),
		);

		if ( 'json' === $format ) {
			header( 'Content-Type: application/json; charset=utf-8' );
			header( 'Content-Disposition: attachment; filename="' . sanitize_file_name( $post->post_name ) . '.json"' );
			echo wp_json_encode( $export, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES );
			exit;
		}

		header( 'Content-Type: text/markdown; charset=utf-8' );
		header( 'Content-Disposition: attachment; filename="' . sanitize_file_name( $post->post_name ) . '.md"' );
		echo "# " . $post->post_title . "\n\n" . $export['editorial_summary'] . "\n\n";
		foreach ( (array) ( $export['perspectives'] ?? array() ) as $p ) {
			echo "## " . ( $p['label'] ?? '' ) . ": " . ( $p['headline'] ?? '' ) . "\n\n";
			echo wp_strip_all_tags( $p['body_html'] ?? '' ) . "\n\n";
		}
		exit;
	}
}
