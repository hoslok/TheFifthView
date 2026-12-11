<?php get_header(); ?>
<header style="margin:2rem 0 1.25rem;">
	<h1 class="fv-article-title"><?php the_archive_title(); ?></h1>
	<?php the_archive_description( '<p class="fv-meta-line">', '</p>' ); ?>
</header>
<div class="fv-grid-3">
	<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); ?>
		<article class="fv-card">
			<h3><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
			<p><?php echo esc_html( wp_trim_words( get_post_meta( get_the_ID(), 'fv_editorial_summary', true ) ?: get_the_excerpt(), 24 ) ); ?></p>
			<div class="fv-meta-line"><?php echo esc_html( get_the_date() ); ?></div>
		</article>
	<?php endwhile; else : ?>
		<p><?php esc_html_e( 'No analyses found in this archive.', 'fifth-view' ); ?></p>
	<?php endif; ?>
</div>
<?php the_posts_pagination(); ?>
<?php get_footer(); ?>
