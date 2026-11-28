<?php
/**
 * Plugin Name: CTUT – Giải Đại số tuyến tính từng bước
 * Description: Nhúng Module 1 (dịch vụ Django/SymPy) vào trang/bài viết bằng shortcode [ctut_linalg].
 * Version:     0.1.0
 * Author:      Đề tài NCKH cấp cơ sở 2026 – CTUT
 * License:     GPL-2.0-or-later
 *
 * Lưu ý kiến trúc: WordPress (PHP) không chạy được SymPy. Plugin chỉ NHÚNG dịch vụ Django
 * đang chạy riêng; mọi tính toán nằm ở dịch vụ Python.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const CTUT_LINALG_OPTION = 'ctut_linalg_service_url';

/** Trang cài đặt: Cài đặt → CTUT Đại số tuyến tính */
add_action( 'admin_menu', function () {
	add_options_page( 'CTUT Đại số tuyến tính', 'CTUT Đại số tuyến tính', 'manage_options', 'ctut-linalg', 'ctut_linalg_settings_page' );
} );

add_action( 'admin_init', function () {
	register_setting( 'ctut_linalg', CTUT_LINALG_OPTION, array(
		'type'              => 'string',
		'sanitize_callback' => 'esc_url_raw',
		'default'           => '',
	) );
} );

function ctut_linalg_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	?>
	<div class="wrap">
		<h1>CTUT – Giải Đại số tuyến tính từng bước</h1>
		<form method="post" action="options.php">
			<?php settings_fields( 'ctut_linalg' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th scope="row"><label for="ctut_url">Địa chỉ dịch vụ Django (HTTPS)</label></th>
					<td>
						<input id="ctut_url" name="<?php echo esc_attr( CTUT_LINALG_OPTION ); ?>" type="url" class="regular-text"
							placeholder="https://giaitoan.ctuet.edu.vn/"
							value="<?php echo esc_attr( get_option( CTUT_LINALG_OPTION, '' ) ); ?>">
						<p class="description">Dịch vụ phải khai báo địa chỉ website này trong biến môi trường <code>SOLVER_EMBED_ORIGINS</code>.</p>
					</td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
	</div>
	<?php
}

/** Shortcode: [ctut_linalg height="900"] */
add_shortcode( 'ctut_linalg', function ( $atts ) {
	$atts = shortcode_atts( array( 'height' => '900' ), $atts, 'ctut_linalg' );
	$url  = get_option( CTUT_LINALG_OPTION, '' );
	if ( empty( $url ) ) {
		return current_user_can( 'manage_options' )
			? '<p><em>Chưa cấu hình địa chỉ dịch vụ (Cài đặt → CTUT Đại số tuyến tính).</em></p>'
			: '';
	}
	$src    = add_query_arg( 'embed', '1', trailingslashit( $url ) );
	$height = max( 400, min( 2000, absint( $atts['height'] ) ) );

	return sprintf(
		'<iframe src="%s" title="Giải Đại số tuyến tính từng bước" style="width:100%%;height:%dpx;border:0;" loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe>',
		esc_url( $src ),
		$height
	);
} );
