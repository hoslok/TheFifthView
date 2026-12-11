<?php
/**
 * Server-renders Five-Perspective articles, citations, comparison, sources, and disclosures.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

class Fifth_View_Renderer {

	const LABELS = array(
		'far_left'     => array( 'full' => 'Far Left', 'short' => 'F. Left' ),
		'centre_left'  => array( 'full' => 'Centre Left', 'short' => 'C. Left' ),
		'centre'       => array( 'full' => 'Centre', 'short' => 'Centre' ),
		'centre_right' => array( 'full' => 'Centre Right', 'short' => 'C. Right' ),
		'far_right'    => array( 'full' => 'Far Right', 'short' => 'F. Right' ),
	);

	public static function init() {
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'enqueue_assets' ) );
		add_filter( 'the_content', array( __CLASS__, 'filter_the_content' ), 20 );
	}

	public static function enqueue_assets() {
		if ( ! is_singular( 'post' ) ) {
			return;
		}
		$post_id = get_queried_object_id();
		if ( ! $post_id || ! get_post_meta( $post_id, 'fv_schema_version', true ) ) {
			return;
		}
		wp_enqueue_style(
			'fifth-view-tabs',
			FIFTH_VIEW_PLUGIN_URL . 'assets/css/perspective-tabs.css',
			array(),
			FIFTH_VIEW_CORE_VERSION
		);
		wp_enqueue_script(
			'fifth-view-tabs',
			FIFTH_VIEW_PLUGIN_URL . 'assets/js/perspective-tabs.js',
			array(),
			FIFTH_VIEW_CORE_VERSION,
			true
		);
	}

	public static function filter_the_content( $content ) {
		if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) {
			return $content;
		}
		$post_id = get_the_ID();
		if ( ! get_post_meta( $post_id, 'fv_schema_version', true ) ) {
			return $content;
		}
		return self::render_article( $post_id );
	}

	/**
	 * Replace [cite:SRC-XX] markers with accessible numbered footnote links.
	 */
	public static function format_citations( $html, array $source_index_map ) {
		return preg_replace_callback(
			'/\[cite:([A-Za-z0-9_-]+)\]/',
			function ( $matches ) use ( $source_index_map ) {
				$sid = $matches[1];
				if ( isset( $source_index_map[ $sid ] ) ) {
					$num = (int) $source_index_map[ $sid ];
					return '<sup class="fv-cite"><a href="#fv-source-' . esc_attr( $sid ) . '" aria-label="Source ' . $num . '">[' . $num . ']</a></sup>';
				}
				return '';
			},
			(string) $html
		);
	}

	public static function render_article( $post_id ) {
		$summary      = get_post_meta( $post_id, 'fv_editorial_summary', true );
		$background   = json_decode( (string) get_post_meta( $post_id, 'fv_shared_background', true ), true );
		$perspectives = json_decode( (string) get_post_meta( $post_id, 'fv_perspectives', true ), true );
		$comparison   = json_decode( (string) get_post_meta( $post_id, 'fv_comparison', true ), true );
		$sources      = json_decode( (string) get_post_meta( $post_id, 'fv_sources', true ), true );
		$corrections  = json_decode( (string) get_post_meta( $post_id, 'fv_corrections', true ), true );
		$review       = json_decode( (string) get_post_meta( $post_id, 'fv_review_status', true ), true );
		$cutoff_date  = get_post_meta( $post_id, 'fv_research_cutoff_date', true );
		$is_fixture   = (bool) get_post_meta( $post_id, 'fv_is_dev_fixture', true );

		$source_index_map = array();
		if ( is_array( $sources ) ) {
			foreach ( $sources as $idx => $src ) {
				if ( ! empty( $src['source_id'] ) ) {
					$source_index_map[ $src['source_id'] ] = $idx + 1;
				}
			}
		}

		ob_start();
		?>
		<div class="fv-article-root" data-fv-default="centre">
			<?php if ( $is_fixture ) : ?>
				<div class="fv-fixture-banner" role="note">
					<strong>Development Fixture:</strong> Sample content for layout and testing only.
				</div>
			<?php endif; ?>

			<?php if ( ! empty( $summary ) ) : ?>
				<p class="fv-editorial-summary"><?php echo esc_html( $summary ); ?></p>
			<?php endif; ?>

			<?php if ( is_array( $background ) && ! empty( $background['sections'] ) ) : ?>
				<section class="fv-shared-background" aria-labelledby="fv-bg-heading">
					<div class="fv-section-kicker">Shared Factual Foundation</div>
					<h2 id="fv-bg-heading">Background &amp; Established Context</h2>
					<?php foreach ( $background['sections'] as $sec ) : ?>
						<h3><?php echo esc_html( $sec['heading'] ?? '' ); ?></h3>
						<div class="fv-prose">
							<?php echo wp_kses( self::format_citations( $sec['body_html'] ?? '', $source_index_map ), Fifth_View_Schema_Validator::get_allowed_html() ); ?>
						</div>
					<?php endforeach; ?>
					<?php if ( ! empty( $background['uncertainties'] ) ) : ?>
						<aside class="fv-uncertainties" aria-label="Key factual uncertainties">
							<h4>Open Questions &amp; Uncertainties</h4>
							<ul>
								<?php foreach ( $background['uncertainties'] as $u ) : ?>
									<li><?php echo esc_html( $u ); ?></li>
								<?php endforeach; ?>
							</ul>
						</aside>
					<?php endif; ?>
				</section>
			<?php endif; ?>

			<?php echo Fifth_View_Ads_Manager::render_slot( 'slot_article_mid', $post_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>

			<?php if ( is_array( $perspectives ) ) : ?>
				<section class="fv-perspectives-section" aria-labelledby="fv-perspectives-heading">
					<h2 id="fv-perspectives-heading" class="screen-reader-text">Five Ideological Perspectives</h2>

					<div class="fv-tablist-sticky">
						<div class="fv-tablist" role="tablist" aria-label="Select ideological perspective">
							<?php foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) :
								$is_default = ( 'centre' === $key );
								$labels     = self::LABELS[ $key ];
								?>
								<button
									type="button"
									role="tab"
									id="fv-tab-<?php echo esc_attr( $key ); ?>"
									class="fv-tab fv-tab--<?php echo esc_attr( $key ); ?>"
									aria-selected="<?php echo $is_default ? 'true' : 'false'; ?>"
									aria-controls="fv-panel-<?php echo esc_attr( $key ); ?>"
									tabindex="<?php echo $is_default ? '0' : '-1'; ?>"
									data-perspective="<?php echo esc_attr( $key ); ?>"
								>
									<span class="fv-tab-indicator" aria-hidden="true"></span>
									<span class="fv-tab-label-full"><?php echo esc_html( $labels['full'] ); ?></span>
									<span class="fv-tab-label-short" aria-hidden="true"><?php echo esc_html( $labels['short'] ); ?></span>
								</button>
							<?php endforeach; ?>
						</div>
					</div>

					<div class="fv-panels">
						<?php foreach ( Fifth_View_Schema_Validator::PERSPECTIVE_KEYS as $key ) :
							$p          = $perspectives[ $key ] ?? null;
							$is_default = ( 'centre' === $key );
							if ( ! $p ) {
								continue;
							}
							?>
							<article
								role="tabpanel"
								id="fv-panel-<?php echo esc_attr( $key ); ?>"
								class="fv-panel fv-panel--<?php echo esc_attr( $key ); ?>"
								aria-labelledby="fv-tab-<?php echo esc_attr( $key ); ?>"
								<?php echo $is_default ? '' : 'data-fv-inactive="true"'; ?>
							>
								<header class="fv-panel-header">
									<div class="fv-perspective-badge fv-badge--<?php echo esc_attr( $key ); ?>">
										<?php echo esc_html( $p['label'] ?? self::LABELS[ $key ]['full'] ); ?> Perspective
									</div>
									<h3 class="fv-panel-headline"><?php echo esc_html( $p['headline'] ?? '' ); ?></h3>
									<?php if ( ! empty( $p['subtitle'] ) ) : ?>
										<p class="fv-panel-subtitle"><?php echo esc_html( $p['subtitle'] ); ?></p>
									<?php endif; ?>
									<?php if ( ! empty( $p['thesis'] ) ) : ?>
										<blockquote class="fv-panel-thesis">
											<strong>Core Thesis:</strong> <?php echo esc_html( $p['thesis'] ); ?>
										</blockquote>
									<?php endif; ?>
								</header>
								<div class="fv-prose fv-panel-body">
									<?php echo wp_kses( self::format_citations( $p['body_html'] ?? '', $source_index_map ), Fifth_View_Schema_Validator::get_allowed_html() ); ?>
								</div>
							</article>
						<?php endforeach; ?>
					</div>
				</section>
			<?php endif; ?>

			<?php echo Fifth_View_Ads_Manager::render_slot( 'slot_article_inbody', $post_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>

			<?php if ( is_array( $comparison ) && ! empty( $comparison['rows'] ) ) : ?>
				<section class="fv-comparison" aria-labelledby="fv-comp-heading">
					<h2 id="fv-comp-heading">Where the Five Perspectives Diverge</h2>
					<div class="fv-table-scroll">
						<table class="fv-comparison-table">
							<thead>
								<tr>
									<th scope="col">Dimension</th>
									<th scope="col">Far Left</th>
									<th scope="col">Centre Left</th>
									<th scope="col">Centre</th>
									<th scope="col">Centre Right</th>
									<th scope="col">Far Right</th>
								</tr>
							</thead>
							<tbody>
								<?php foreach ( $comparison['rows'] as $row ) : ?>
									<tr>
										<th scope="row"><?php echo esc_html( $row['dimension'] ?? '' ); ?></th>
										<td><?php echo esc_html( $row['far_left'] ?? '' ); ?></td>
										<td><?php echo esc_html( $row['centre_left'] ?? '' ); ?></td>
										<td><?php echo esc_html( $row['centre'] ?? '' ); ?></td>
										<td><?php echo esc_html( $row['centre_right'] ?? '' ); ?></td>
										<td><?php echo esc_html( $row['far_right'] ?? '' ); ?></td>
									</tr>
								<?php endforeach; ?>
							</tbody>
						</table>
					</div>
				</section>
			<?php endif; ?>

			<?php echo Fifth_View_Ads_Manager::render_slot( 'slot_article_bottom', $post_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>

			<?php if ( is_array( $sources ) && ! empty( $sources ) ) : ?>
				<section class="fv-sources" aria-labelledby="fv-sources-heading">
					<h2 id="fv-sources-heading">Sources &amp; Further Reading</h2>
					<ol class="fv-source-list">
						<?php foreach ( $sources as $src ) : ?>
							<li id="fv-source-<?php echo esc_attr( $src['source_id'] ); ?>">
								<a href="<?php echo esc_url( $src['url'] ); ?>" target="_blank" rel="noopener noreferrer">
									<?php echo esc_html( $src['title'] ); ?>
								</a>
								<?php if ( ! empty( $src['publisher'] ) ) : ?>
									<span class="fv-source-meta"> — <?php echo esc_html( $src['publisher'] ); ?></span>
								<?php endif; ?>
								<?php if ( ! empty( $src['publication_date'] ) ) : ?>
									<span class="fv-source-meta"> (<?php echo esc_html( $src['publication_date'] ); ?>)</span>
								<?php endif; ?>
							</li>
						<?php endforeach; ?>
					</ol>
				</section>
			<?php endif; ?>

			<?php if ( is_array( $corrections ) && ! empty( $corrections ) ) : ?>
				<section class="fv-corrections" aria-labelledby="fv-corr-heading">
					<h2 id="fv-corr-heading">Corrections &amp; Update History</h2>
					<ul>
						<?php foreach ( $corrections as $c ) : ?>
							<li><strong><?php echo esc_html( $c['date'] ?? '' ); ?> (<?php echo esc_html( $c['type'] ?? '' ); ?>):</strong> <?php echo esc_html( $c['summary'] ?? '' ); ?></li>
						<?php endforeach; ?>
					</ul>
				</section>
			<?php endif; ?>

			<aside class="fv-disclosure" aria-label="Editorial and AI disclosure">
				<p>
					<strong>Editorial Disclosure:</strong>
					<?php if ( ! empty( $review['human_reviewed'] ) ) : ?>
						This analysis was researched and drafted with AI assistance and underwent human editorial review prior to publication.
					<?php else : ?>
						This draft was generated with AI assistance and has not yet been marked as human-reviewed.
					<?php endif; ?>
					<?php if ( ! empty( $cutoff_date ) ) : ?>
						Evidence cutoff date: <?php echo esc_html( $cutoff_date ); ?>.
					<?php endif; ?>
					<a href="<?php echo esc_url( home_url( '/editorial-methodology/' ) ); ?>">Read our methodology</a>.
				</p>
			</aside>
		</div>
		<?php
		return ob_get_clean();
	}
}
