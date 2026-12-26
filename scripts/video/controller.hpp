// See-through N64 controller in the bottom right corner of the picture. Pressed buttons light up, the stick moves.
// A press lasts one controller read (two video frames), so each light fades out over about 8 frames to stay visible.
struct Controller {
  float S; int CW, CH, M, B;  // scale, size, margins
  ULONG_PTR token; Gdiplus::Bitmap *screen, *body, *layer; Gdiplus::Font* font; float glow[16] = {};

  Controller(UINT32* fb, int w, int h, float k) : S(1.12f * k), CW((int)(290 * k)), CH((int)(214 * k)), M((int)(14 * k)), B((int)(22 * k)) {
    Gdiplus::GdiplusStartupInput in; Gdiplus::GdiplusStartup(&token, &in, nullptr);
    screen = new Gdiplus::Bitmap(w, h, w * 4, PixelFormat32bppRGB, (BYTE*)fb);
    body = new Gdiplus::Bitmap(CW, CH, PixelFormat32bppPARGB); layer = new Gdiplus::Bitmap(CW, CH, PixelFormat32bppPARGB);
    font = new Gdiplus::Font(L"Arial", 9.5f, Gdiplus::FontStyleBold, Gdiplus::UnitPixel);
    Gdiplus::Graphics g(body); g.SetSmoothingMode(Gdiplus::SmoothingModeAntiAlias); g.ScaleTransform(S, S);
    for (int pass = 0; pass < 2; pass++) {  // light outline, then the dark shape on top; both opaque, the whole is blended later
      Gdiplus::Color c = pass ? Gdiplus::Color(255, 38, 40, 48) : Gdiplus::Color(255, 225, 228, 235); float d = pass ? 0 : 3.5f;
      auto line = [&](float w, float a, float b, float x, float y) {
        Gdiplus::Pen p(c, w + d); p.SetLineCap(Gdiplus::LineCapRound, Gdiplus::LineCapRound, Gdiplus::DashCapRound); g.DrawLine(&p, a, b, x, y);
      };
      line(16, 34, 22, 76, 18); line(16, 174, 18, 216, 22);               // shoulders L and R
      line(74, 52, 64, 198, 64); line(38, 34, 76, 27, 148); line(42, 125, 84, 125, 158); line(38, 216, 76, 223, 148);
    }
  }

  static Gdiplus::Color mix(Gdiplus::Color on, float k) {                  // idle: a duller version of the button's own colour
    auto m = [&](BYTE a, BYTE b) { return (BYTE)(a + (b - a) * k); };
    auto dull = [](BYTE c) { return (BYTE)(62 + c * 0.36f); };
    return Gdiplus::Color(m(225, 255), m(dull(on.GetR()), on.GetR()), m(dull(on.GetG()), on.GetG()), m(dull(on.GetB()), on.GetB()));
  }

  void draw(UINT32 v, int right, int bottom) {
    UINT32 b = v >> 16; float x = (signed char)(v >> 8) / 80.0f, y = (signed char)v / 80.0f;
    for (int i = 0; i < 16; i++) glow[i] = (b >> i & 1) ? 1.0f : max(0.0f, (glow[i] > 0.7f ? 0.7f : glow[i]) - 0.09f);
    float n = sqrtf(x * x + y * y); if (n > 1.12f) x *= 1.12f / n, y *= 1.12f / n;
    Gdiplus::Graphics g(layer); g.Clear(Gdiplus::Color(0, 0, 0, 0));
    g.SetSmoothingMode(Gdiplus::SmoothingModeAntiAlias); g.SetTextRenderingHint(Gdiplus::TextRenderingHintAntiAlias); g.ScaleTransform(S, S);
    Gdiplus::StringFormat mid; mid.SetAlignment(Gdiplus::StringAlignmentCenter); mid.SetLineAlignment(Gdiplus::StringAlignmentCenter);
    auto label = [&](const wchar_t* s, float cx, float cy, float k) {
      Gdiplus::SolidBrush w(Gdiplus::Color(k > 0.4f ? 255 : 200, 255, 255, 255)); g.DrawString(s, -1, font, Gdiplus::RectF(cx - 20, cy - 8, 40, 17), &mid, &w);
    };
    auto dot = [&](int bit, float cx, float cy, float r, Gdiplus::Color c, const wchar_t* s) {
      float R = r + 3 * glow[bit]; if (glow[bit] > 0.4f) { Gdiplus::SolidBrush halo(Gdiplus::Color(230, 255, 255, 255)); g.FillEllipse(&halo, cx - R, cy - R, 2 * R, 2 * R); }
      Gdiplus::SolidBrush f(mix(c, glow[bit])); g.FillEllipse(&f, cx - r, cy - r, 2 * r, 2 * r); label(s, cx, cy, glow[bit]);
    };
    auto pill = [&](int bit, float cx, float cy, float half, float w, const wchar_t* s) {
      Gdiplus::Pen p(mix(Gdiplus::Color(255, 255, 120, 40), glow[bit]), w); p.SetLineCap(Gdiplus::LineCapRound, Gdiplus::LineCapRound, Gdiplus::DashCapRound);
      g.DrawLine(&p, cx - half, cy, cx + half, cy); label(s, cx, cy, glow[bit]);
    };
    Gdiplus::Color yellow(255, 255, 205, 0), blue(255, 30, 110, 255), green(255, 0, 190, 70), red(255, 235, 35, 35), white(255, 255, 255, 255);
    pill(5, 55, 19, 16, 11, L"L"); pill(4, 195, 19, 16, 11, L"R"); pill(13, 125, 154, 12, 14, L"Z");
    const float px[4] = {12, -12, 0, 0}, py[4] = {0, 0, 12, -12};          // D-pad: right, left, down, up = bits 8 to 11
    for (int i = 0; i < 4; i++) {
      Gdiplus::SolidBrush f(mix(white, glow[8 + i])); g.FillRectangle(&f, 48 + px[i] - 5.5f, 64 + py[i] - 5.5f, 11.0f, 11.0f);
    }
    dot(12, 125, 50, 8, red, L"S"); dot(14, 172, 70, 10.5f, green, L"B"); dot(15, 190, 92, 10.5f, blue, L"A");
    dot(3, 218, 45, 7, yellow, L""); dot(2, 218, 73, 7, yellow, L""); dot(1, 204, 59, 7, yellow, L""); dot(0, 232, 59, 7, yellow, L"");
    Gdiplus::SolidBrush gate(Gdiplus::Color(200, 15, 16, 20)), knob(n > 0.02f ? Gdiplus::Color(255, 255, 255, 255) : Gdiplus::Color(190, 185, 188, 196));
    Gdiplus::Pen ring(Gdiplus::Color(210, 200, 204, 212), 1.5f), arm(Gdiplus::Color(255, 255, 120, 40), 4.0f);
    g.FillEllipse(&gate, 125 - 25.f, 98 - 25.f, 50.f, 50.f); g.DrawEllipse(&ring, 125 - 25.f, 98 - 25.f, 50.f, 50.f);
    g.DrawLine(&arm, 125.f, 98.f, 125 + x * 17, 98 - y * 17); g.FillEllipse(&knob, 125 + x * 17 - 8, 98 - y * 17 - 8, 16.f, 16.f);

    Gdiplus::Graphics out(screen); int ox = right - CW - M, oy = bottom - CH - B;
    auto blend = [&](Gdiplus::Bitmap* src, float a) {
      Gdiplus::ColorMatrix cm = {{{1, 0, 0, 0, 0}, {0, 1, 0, 0, 0}, {0, 0, 1, 0, 0}, {0, 0, 0, a, 0}, {0, 0, 0, 0, 1}}};
      Gdiplus::ImageAttributes at; at.SetColorMatrix(&cm);
      out.DrawImage(src, Gdiplus::Rect(ox, oy, CW, CH), 0, 0, CW, CH, Gdiplus::UnitPixel, &at);
    };
    blend(body, 0.50f); blend(layer, 0.92f); out.Flush(Gdiplus::FlushIntentionSync);
  }
};
