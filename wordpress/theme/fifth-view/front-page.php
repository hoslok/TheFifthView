<?php get_header(); ?>

<?php
// Lead Featured Story (manually selected via fv_is_featured_lead or latest post)
$lead_q = new WP_Query(
	array(
		'post_type'      => 'post',
		'post_status'    => 'publish',
		'meta_key'       => 'fv_is_featured_lead',
		'meta_value'     => '1',
		'posts_per_page' => 1,
	)
);
if ( ! $lead_q->have_posts() ) {
	$lead_q = new WP_Query( array( 'post_type' => 'post', 'post_status' => 'publish', 'posts_per_page' => 1 ) );
}

$lead_id = 0;
if ( $lead_q->have_posts() ) :
	$lead_q->the_post();
	$lead_id = get_the_ID();
	$cats    = get_the_category();
	$summary = get_post_meta( $lead_id, 'fv_editorial_summary', true ) ?: get_the_excerpt();
	?>
	<section class="fv-lead-feature" aria-label="<?php esc_attr_e( 'Featured Analysis', 'fifth-view' ); ?>">
		<div>
			<div class="fv-kicker">
				<?php echo ! empty( $cats ) ? esc_html( $cats[0]->name ) : esc_html__( 'Featured Analysis', 'fifth-view' ); ?>
				· <?php esc_html_e( '5 Perspectives', 'fifth-view' ); ?>
			</div>
			<h1><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h1>
			<p><?php echo esc_html( $summary ); ?></p>
			<div class="fv-meta-line">
				<?php echo esc_html( get_the_date() ); ?>
				<?php if ( get_the_modified_date() !== get_the_date() ) : ?>
					· <?php esc_html_e( 'Updated', 'fifth-view' ); ?> <?php echo esc_html( get_the_modified_date() ); ?>
				<?php endif; ?>
			</div>
		</div>
		<?php if ( has_post_thumbnail() ) : ?>
			<div><?php the_post_thumbnail( 'large', array( 'loading' => 'eager' ) ); ?></div>
		<?php else : ?>
			<div class="fv-explainer-box" style="margin:0;">
				<strong><?php esc_html_e( 'How to Read This Issue', 'fifth-view' ); ?></strong>
				<p style="margin-bottom:0;font-size:0.92rem;"><?php esc_html_e( 'One shared factual foundation followed by Far Left, Centre Left, Centre, Centre Right, and Far Right analyses on a single page.', 'fifth-view' ); ?></p>
			</div>
		<?php endif; ?>
	</section>
	<?php
	wp_reset_postdata();
endif;
?>

<?php echo fifth_view_render_ad( 'slot_home_lead' ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?>

<h2 class="fv-section-title"><?php esc_html_e( 'Latest Analyses', 'fifth-view' ); ?></h2>
<div class="fv-grid-3">
	<?php
	$latest_q = new WP_Query(
		array(
			'post_type'      => 'post',
			'post_status'    => 'publish',
			'posts_per_page' => 6,
			'post__not_in'   => $lead_id ? array( $lead_id ) : array(),
		)
	);
	if ( $latest_q->have_posts() ) :
		while ( $latest_q->have_posts() ) :
			$latest_q->the_post();
			$cats = get_the_category();
			?>
			<article class="fv-card">
				<div class="fv-kicker"><?php echo ! empty( $cats ) ? esc_html( $cats[0]->name ) : esc_html__( 'Analysis', 'fifth-view' ); ?></div>
				<h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
				<p><?php echo esc_html( wp_trim_words( get_post_meta( get_the_ID(), 'fv_editorial_summary', true ) ?: get_the_excerpt(), 26 ) ); ?></p>
				<div class="fv-meta-line"><?php echo esc_html( get_the_date() ); ?> · 5 Perspectives</div>
			</article>
			<?php
		endwhile;
		wp_reset_postdata();
	else :
		?>
		<p><?php esc_html_e( 'No published analyses yet.', 'fifth-view' ); ?></p>
	<?php endif; ?>
</div>

<?php
$topics = get_terms( array( 'taxonomy' => 'topic', 'hide_empty' => false, 'number' => 12 ) );
if ( ! empty( $topics ) && ! is_wp_error( $topics ) ) :
	?>
	<h2 class="fv-section-title"><?php esc_html_e( 'Explore by Topic', 'fifth-view' ); ?></h2>
	<div class="fv-topic-pills">
		<?php foreach ( $topics as $t ) : ?>
			<a class="fv-topic-pill" href="<?php echo esc_url( get_term_link( $t ) ); ?>"><?php echo esc_html( $t->name ); ?></a>
		<?php endforeach; ?>
	</div>
<?php endif; ?>

<section class="fv-explainer-box" aria-labelledby="fv-how-heading">
	<h2 id="fv-how-heading" style="margin-top:0;"><?php esc_html_e( 'One Issue. Five Perspectives.', 'fifth-view' ); ?></h2>
	<p><?php esc_html_e( 'The Fifth View examines Indian political, constitutional, and economic debates through five distinct analytical lenses—Far Left, Centre Left, Centre, Centre Right, and Far Right—grounded in a shared, source-verified factual record.', 'fifth-view' ); ?></p>
	<a href="<?php echo esc_url( home_url( '/editorial-methodology/' ) ); ?>"><?php esc_html_e( 'Read our Editorial Methodology →', 'fifth-view' ); ?></a>
</section>

<?php get_footer(); ?>
