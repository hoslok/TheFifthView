<?php
/**
 * Provider-agnostic advertising slot manager.
 * Disabled globally by default until AdSense/Media.net is connected and configured.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Ads_Manager {

	const OPTION_KEY = 'fv_ads_settings';

	public static function init() {
		add_action( 'admin_menu', array( __CLASS__, 'register_settings_page' ) );
		add_action( 'admin_init', array( __CLASS__, 'register_settings' ) );
		add_action( 'init', array( __CLASS__, 'register_ads_txt_rewrite' ) );
		add_action( 'template_redirect', array( __CLASS__, 'serve_ads_txt' ) );
	}

	public static function get_settings() {
		$defaults = array(
			'global_enabled'        => false,
			'slot_home_lead'        => '',
			'slot_article_mid'      => '',
			'slot_article_inbody'   => '',
			'slot_article_bottom'   => '',
			'ads_txt_content'       => '',
		);
		$saved    = get_option( self::OPTION_KEY, array() );
		return wp_parse_args( is_array( $saved ) ? $saved : array(), $defaults );
	}

	public static function register_settings_page() {
		add_options_page(
			__( 'Fifth View Advertising', 'fifth-view-core' ),
			__( 'Fifth View Ads', 'fifth-view-core' ),
			'manage_options',
			'fifth-view-ads',
			array( __CLASS__, 'render_settings_page' )
		);
	}

	public static function register_settings() {
		register_setting(
			'fv_ads_group',
			self::OPTION_KEY,
			array(
				'sanitize_callback' => array( __CLASS__, 'sanitize_settings' ),
			)
		);
	}

	public static function sanitize_settings( $input ) {
		return array(
			'global_enabled'      => ! empty( $input['global_enabled'] ),
			'slot_home_lead'      => is_string( $input['slot_home_lead'] ?? '' ) ? trim( $input['slot_home_lead'] ) : '',
			'slot_article_mid'    => is_string( $input['slot_article_mid'] ?? '' ) ? trim( $input['slot_article_mid'] ) : '',
			'slot_article_inbody' => is_string( $input['slot_article_inbody'] ?? '' ) ? trim( $input['slot_article_inbody'] ) : '',
			'slot_article_bottom' => is_string( $input['slot_article_bottom'] ?? '' ) ? trim( $input['slot_article_bottom'] ) : '',
			'ads_txt_content'     => sanitize_textarea_field( $input['ads_txt_content'] ?? '' ),
		);
	}

	public static function render_settings_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$s = self::get_settings();
		?>
		<div class="wrap">
			<h1><?php esc_html_e( 'The Fifth View — Advertising Infrastructure', 'fifth-view-core' ); ?></h1>
			<p><?php esc_html_e( 'Ads are globally disabled by default. Never trigger ad refreshes on perspective tab switches.', 'fifth-view-core' ); ?></p>
			<form method="post" action="options.php">
				<?php settings_fields( 'fv_ads_group' ); ?>
				<table class="form-table">
					<tr>
						<th><?php esc_html_e( 'Global Enable', 'fifth-view-core' ); ?></th>
						<td><label><input type="checkbox" name="<?php echo esc_attr( self::OPTION_KEY ); ?>[global_enabled]" value="1" <?php checked( $s['global_enabled'] ); ?> /> <?php esc_html_e( 'Enable ad rendering on public pages', 'fifth-view-core' ); ?></label></td>
					</tr>
					<tr>
						<th><?php esc_html_e( 'ads.txt Content', 'fifth-view-core' ); ?></th>
						<td><textarea name="<?php echo esc_attr( self::OPTION_KEY ); ?>[ads_txt_content]" rows="4" class="large-text code"><?php echo esc_textarea( $s['ads_txt_content'] ); ?></textarea></td>
					</tr>
					<?php foreach ( array( 'slot_home_lead' => 'Homepage Leaderboard', 'slot_article_mid' => 'Article Transition Slot', 'slot_article_inbody' => 'Article In-Body Slot', 'slot_article_bottom' => 'Article Bottom Slot' ) as $k => $label ) : ?>
					<tr>
						<th><?php echo esc_html( $label ); ?></th>
						<td><textarea name="<?php echo esc_attr( self::OPTION_KEY ); ?>[<?php echo esc_attr( $k ); ?>]" rows="3" class="large-text code"><?php echo esc_textarea( $s[ $k ] ); ?></textarea></td>
					</tr>
					<?php endforeach; ?>
				</table>
				<?php submit_button(); ?>
			</form>
		</div>
		<?php
	}

	public static function register_ads_txt_rewrite() {
		add_rewrite_rule( '^ads\.txt$', 'index.php?fv_ads_txt=1', 'top' );
		add_filter(
			'query_vars',
			function ( $vars ) {
				$vars[] = 'fv_ads_txt';
				return $vars;
			}
		);
	}

	public static function serve_ads_txt() {
		if ( ! get_query_var( 'fv_ads_txt' ) ) {
			return;
		}
		$s = self::get_settings();
		if ( empty( $s['ads_txt_content'] ) ) {
			status_header( 404 );
			exit;
		}
		header( 'Content-Type: text/plain; charset=utf-8' );
		echo $s['ads_txt_content']; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped
		exit;
	}

	/**
	 * Render an ad slot if globally enabled and not disabled for the post.
	 */
	public static function render_slot( $slot_key, $post_id = 0 ) {
		$s = self::get_settings();
		if ( empty( $s['global_enabled'] ) ) {
			return '';
		}
		if ( $post_id > 0 && get_post_meta( $post_id, 'fv_ads_disabled', true ) ) {
			return '';
		}
		$code = $s[ $slot_key ] ?? '';
		if ( empty( $code ) ) {
			return '';
		}
		return '<aside class="fv-ad-slot fv-ad-' . esc_attr( $slot_key ) . '" aria-label="Advertisement"><span class="fv-ad-label">Advertisement</span><div class="fv-ad-inner">' . $code . '</div></aside>';
	}
}
