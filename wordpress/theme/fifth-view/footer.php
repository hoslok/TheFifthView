</main>
<footer class="fv-footer">
	<div class="fv-container">
		<?php
		wp_nav_menu(
			array(
				'theme_location' => 'footer',
				'container'      => false,
				'menu_class'     => 'fv-footer-links',
				'fallback_cb'    => function () {
					$pages = array(
						'about'                 => 'About',
						'editorial-methodology' => 'Editorial Methodology',
						'ai-disclosure'         => 'AI Disclosure',
						'corrections-policy'    => 'Corrections Policy',
						'privacy-policy'        => 'Privacy Policy',
						'terms-of-use'          => 'Terms of Use',
						'contact'               => 'Contact',
					);
					echo '<ul class="fv-footer-links">';
					foreach ( $pages as $slug => $label ) {
						echo '<li><a href="' . esc_url( home_url( '/' . $slug . '/' ) ) . '">' . esc_html( $label ) . '</a></li>';
					}
					echo '</ul>';
				},
			)
		);
		?>
		<p>&copy; <?php echo esc_html( gmdate( 'Y' ) ); ?> <?php bloginfo( 'name' ); ?>. <?php esc_html_e( 'Understand the issue. Explore every perspective. Form your own opinion.', 'fifth-view' ); ?></p>
	</div>
</footer>
<?php wp_footer(); ?>
</body>
</html>
