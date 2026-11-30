# Branded Card Rendering Specification (`card-v1.0.0`)

- **Formats**:
  - `square`: `1080x1080`
  - `portrait`: `1080x1350`
  - `story`: `1080x1920`
  - `og`: `1200x630`
- **Renderer**: Zero-dependency deterministic pure-Python SVG (`render_share_card_svg`) + valid PNG (`render_share_card_png`) generator in `app/sharing/card_renderer.py`.
- **Security**: All text interpolated into SVG is HTML-escaped (`html.escape`) to prevent SVG/XSS injection; no external image fetches or SSRF vectors.
- **Local Download Without Publishing**: Authenticated users can download PNG cards via `POST /api/v1/me/shares/preview/image` without creating a public link.
