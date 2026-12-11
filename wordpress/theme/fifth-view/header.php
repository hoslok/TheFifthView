<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
	<meta charset="<?php bloginfo( 'charset' ); ?>" />
	<meta name="viewport" content="width=device-width, initial-scale=1.0" />
	<link rel="icon" type="image/svg+xml" href="<?php echo esc_url( get_template_directory_uri() . '/assets/svg/favicon.svg' ); ?>" />
	<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="screen-reader-text" href="#main-content"><?php esc_html_e( 'Skip to content', 'fifth-view' ); ?></a>

<header class="fv-masthead">
	<div class="fv-container">
		<div class="fv-masthead-top">
			<a class="fv-brand" href="<?php echo esc_url( home_url( '/' ) ); ?>">
				<img src="<?php echo esc_url( get_template_directory_uri() . '/assets/svg/logo-masthead.svg' ); ?>" alt="<?php bloginfo( 'name' ); ?>" />
			</a>
			<span class="fv-tagline"><?php esc_html_e( 'One issue. Five perspectives.', 'fifth-view' ); ?></span>
			<button type="button" class="fv-nav-toggle" aria-expanded="false" aria-controls="fv-primary-nav">
				<?php esc_html_e( 'Menu', 'fifth-view' ); ?>
			</button>
		</div>

		<nav id="fv-primary-nav" class="fv-nav-bar" aria-label="<?php esc_attr_e( 'Primary Navigation', 'fifth-view' ); ?>">
			<?php
			wp_nav_menu(
				array(
					'theme_location' => 'primary',
					'container'      => false,
					'menu_class'     => 'fv-nav-list',
					'fallback_cb'    => function () {
						echo '<ul class="fv-nav-list">';
						wp_list_categories( array( 'title_li' => '', 'number' => 6, 'hide_empty' => false ) );
						echo '</ul>';
					},
				)
			);
			?>
			<form role="search" method="get" class="fv-search-inline" action="<?php echo esc_url( home_url( '/' ) ); ?>">
				<label class="screen-reader-text" for="fv-search-input"><?php esc_html_e( 'Search analyses', 'fifth-view' ); ?></label>
				<input id="fv-search-input" type="search" name="s" value="<?php echo esc_attr( get_search_query() ); ?>" placeholder="<?php esc_attr_e( 'Search issues...', 'fifth-view' ); ?>" />
				<button type="submit"><?php esc_html_e( 'Search', 'fifth-view' ); ?></button>
			</form>
		</nav>
	</div>
</header>
<main id="main-content" class="fv-container">
