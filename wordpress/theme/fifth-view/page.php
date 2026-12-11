<?php get_header(); ?>
<?php while ( have_posts() ) : the_post(); ?>
	<article class="fv-reading-column" style="margin:2rem auto;">
		<h1 class="fv-article-title"><?php the_title(); ?></h1>
		<div class="fv-entry-content"><?php the_content(); ?></div>
	</article>
<?php endwhile; ?>
<?php get_footer(); ?>
