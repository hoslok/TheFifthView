<?php get_header(); ?>

<?php
while ( have_posts() ) :
	the_post();
	$cats = get_the_category();
	?>
	<article id="post-<?php the_ID(); ?>" <?php post_class( 'fv-reading-column' ); ?>>
		<header class="fv-article-header">
			<nav class="fv-breadcrumbs" aria-label="Breadcrumb">
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>"><?php esc_html_e( 'Home', 'fifth-view' ); ?></a>
				<?php if ( ! empty( $cats ) ) : ?>
					&rsaquo; <a href="<?php echo esc_url( get_category_link( $cats[0]->term_id ) ); ?>"><?php echo esc_html( $cats[0]->name ); ?></a>
				<?php endif; ?>
			</nav>
			<h1 class="fv-article-title"><?php the_title(); ?></h1>
			<div class="fv-meta-line">
				<?php esc_html_e( 'Published', 'fifth-view' ); ?> <?php echo esc_html( get_the_date() ); ?>
				<?php if ( get_the_modified_date() !== get_the_date() ) : ?>
					· <?php esc_html_e( 'Updated', 'fifth-view' ); ?> <?php echo esc_html( get_the_modified_date() ); ?>
				<?php endif; ?>
			</div>
			<?php if ( has_post_thumbnail() ) : ?>
				<figure style="margin:1.25rem 0 0;">
					<?php the_post_thumbnail( 'large', array( 'style' => 'width:100%;height:auto;' ) ); ?>
					<?php if ( get_the_post_thumbnail_caption() ) : ?>
						<figcaption class="fv-meta-line"><?php echo esc_html( get_the_post_thumbnail_caption() ); ?></figcaption>
					<?php endif; ?>
				</figure>
			<?php endif; ?>
		</header>

		<div class="fv-entry-content">
			<?php the_content(); ?>
		</div>
	</article>

	<?php
	// Related Articles by Category
	if ( ! empty( $cats ) ) :
		$rel = new WP_Query(
			array(
				'post_type'      => 'post',
				'post_status'    => 'publish',
				'cat'            => $cats[0]->term_id,
				'post__not_in'   => array( get_the_ID() ),
				'posts_per_page' => 3,
			)
		);
		if ( $rel->have_posts() ) :
			?>
			<section class="fv-related" aria-labelledby="fv-related-heading">
				<h2 id="fv-related-heading" class="fv-section-title"><?php esc_html_e( 'Related Analyses', 'fifth-view' ); ?></h2>
				<div class="fv-grid-3">
					<?php
					while ( $rel->have_posts() ) :
						$rel->the_post();
						?>
						<article class="fv-card">
							<h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
							<div class="fv-meta-line"><?php echo esc_html( get_the_date() ); ?></div>
						</article>
						<?php
					endwhile;
					wp_reset_postdata();
					?>
				</div>
			</section>
			<?php
		endif;
	endif;
endwhile;
?>

<?php get_footer(); ?>
