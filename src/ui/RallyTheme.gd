class_name RallyTheme
extends RefCounted
## Minimalist 'art of rally' UI theme & typography helper (bundled sans/mono fonts, twilight backdrops, warm cream cards).

const CREAM := Color(0.98, 0.96, 0.92, 1.0)
const DARK_INK := Color(0.08, 0.10, 0.13, 1.0)
const GOLD := Color(0.95, 0.75, 0.28, 1.0)
const VERMILION := Color(0.89, 0.29, 0.24, 1.0)
const EMERALD := Color(0.27, 0.82, 0.50, 1.0)
const PANEL_BG := Color(0.08, 0.10, 0.14, 0.84)
const CARD_IDLE := Color(0.08, 0.10, 0.14, 0.62)
const CARD_HOVER := Color(1.0, 1.0, 1.0, 0.15)
const CARD_BORDER := Color(1.0, 1.0, 1.0, 0.11)

static var _cached_theme: Theme
static var _cached_mono: Font


static func get_mono_font() -> Font:
	if _cached_mono:
		return _cached_mono
	var fp := "res://assets/custom/fonts/rally_mono.ttf"
	if ResourceLoader.exists(fp):
		var f := ResourceLoader.load(fp) as Font
		if f:
			_cached_mono = f
			return _cached_mono
	return get_theme().default_font


static func get_theme() -> Theme:
	if _cached_theme:
		return _cached_theme
	var t := Theme.new()
	var font_paths := [
		"res://assets/custom/fonts/rally_sans.ttf",
		"/System/Library/Fonts/SFCompact.ttf",
		"/System/Library/Fonts/Avenir Next.ttc",
	]
	for fp in font_paths:
		if ResourceLoader.exists(fp):
			var res_f := ResourceLoader.load(fp) as Font
			if res_f:
				t.default_font = res_f
				break
		if FileAccess.file_exists(fp):
			var ff := FontFile.new()
			if ff.load_dynamic_font(fp) == OK:
				t.default_font = ff
				break
	t.set_color("font_color", "Label", CREAM)
	t.set_color("font_color", "Button", Color(0.98, 0.96, 0.92, 0.90))
	_cached_theme = t
	return t


static func apply_to(node: Node) -> void:
	var th := get_theme()
	if node is Control:
		(node as Control).theme = th
	elif node is CanvasLayer:
		for ch in node.get_children():
			if ch is Control:
				(ch as Control).theme = th


static func apply_twilight_backdrop(bg_rect: ColorRect) -> void:
	if bg_rect == null or bg_rect.get_node_or_null("TwilightGrad") != null:
		return
	bg_rect.color = Color(0.07, 0.09, 0.13, 1.0)
	var grad := Gradient.new()
	grad.colors = PackedColorArray([
		Color(0.11, 0.14, 0.20, 1.0),
		Color(0.08, 0.10, 0.14, 1.0),
		Color(0.05, 0.07, 0.10, 1.0),
	])
	grad.offsets = PackedFloat32Array([0.0, 0.52, 1.0])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill_from = Vector2(0.0, 0.0)
	tex.fill_to = Vector2(0.25, 1.0)
	tex.width = 64
	tex.height = 256
	var tr := TextureRect.new()
	tr.name = "TwilightGrad"
	tr.set_anchors_preset(Control.PRESET_FULL_RECT)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tr.texture = tex
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg_rect.add_child(tr)


static func make_box(bg: Color, border_col: Color = Color(0, 0, 0, 0), border_w: int = 0, radius: int = 6, pad_x: int = 16, pad_y: int = 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border_col
	sb.border_width_left = border_w
	sb.border_width_top = border_w
	sb.border_width_right = border_w
	sb.border_width_bottom = border_w
	sb.corner_radius_top_left = radius
	sb.corner_radius_top_right = radius
	sb.corner_radius_bottom_right = radius
	sb.corner_radius_bottom_left = radius
	sb.content_margin_left = pad_x
	sb.content_margin_right = pad_x
	sb.content_margin_top = pad_y
	sb.content_margin_bottom = pad_y
	return sb


static func style_pill(btn: Button, active: bool, accent: Color = CREAM, pad_x: int = 16, pad_y: int = 8) -> void:
	var fill := accent if active else CARD_IDLE
	var border := accent if active else CARD_BORDER
	var sb_norm := make_box(fill, border, 1, 6, pad_x, pad_y)
	var sb_hov := make_box(accent.lightened(0.06) if active else CARD_HOVER, accent if active else Color(1, 1, 1, 0.28), 1, 6, pad_x, pad_y)
	var sb_foc := make_box(accent if active else CARD_HOVER, CREAM, 2, 6, pad_x, pad_y)
	btn.add_theme_stylebox_override("normal", sb_norm)
	btn.add_theme_stylebox_override("hover", sb_hov)
	btn.add_theme_stylebox_override("pressed", sb_foc)
	btn.add_theme_stylebox_override("focus", sb_foc)
	var txt_col := DARK_INK if active else Color(0.98, 0.96, 0.92, 0.84)
	btn.add_theme_color_override("font_color", txt_col)
	btn.add_theme_color_override("font_hover_color", DARK_INK if active else CREAM)
	btn.add_theme_color_override("font_focus_color", DARK_INK if active else CREAM)
	btn.add_theme_color_override("font_pressed_color", DARK_INK if active else CREAM)


static func style_cream_card_btn(btn: Button, active: bool, locked: bool = false) -> void:
	var bg := Color(0.98, 0.96, 0.92, 0.97) if active else (Color(0.07, 0.09, 0.12, 0.48) if locked else Color(0.08, 0.11, 0.15, 0.64))
	var border := VERMILION if active else Color(1, 1, 1, 0.10)
	var sb_norm := make_box(bg, border, 1, 6, 18, 12)
	if active:
		sb_norm.border_width_left = 5
	var sb_hov := make_box(CREAM if active else Color(1, 1, 1, 0.14), VERMILION if active else Color(1, 1, 1, 0.28), 1, 6, 18, 12)
	var sb_foc := make_box(CREAM, GOLD, 2, 6, 22, 12)
	btn.add_theme_stylebox_override("normal", sb_norm)
	btn.add_theme_stylebox_override("hover", sb_hov)
	btn.add_theme_stylebox_override("pressed", sb_foc)
	btn.add_theme_stylebox_override("focus", sb_foc)
	var txt := DARK_INK if active else (Color(0.98, 0.96, 0.92, 0.44) if locked else Color(0.98, 0.96, 0.92, 0.90))
	btn.add_theme_color_override("font_color", txt)
	btn.add_theme_color_override("font_hover_color", DARK_INK if active else CREAM)
	btn.add_theme_color_override("font_focus_color", DARK_INK)


static func style_cta(btn: Button, bg_col: Color, txt_col: Color = CREAM) -> void:
	var sb := make_box(bg_col, Color(1, 1, 1, 0.22), 1, 8, 24, 14)
	var sb_hov := make_box(bg_col.lightened(0.08), CREAM, 2, 8, 24, 14)
	btn.add_theme_stylebox_override("normal", sb)
	btn.add_theme_stylebox_override("hover", sb_hov)
	btn.add_theme_stylebox_override("pressed", sb_hov)
	btn.add_theme_stylebox_override("focus", sb_hov)
	btn.add_theme_color_override("font_color", txt_col)
	btn.add_theme_color_override("font_hover_color", txt_col)
	btn.add_theme_color_override("font_focus_color", txt_col)
