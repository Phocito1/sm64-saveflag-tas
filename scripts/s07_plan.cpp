// S-07 offline: ONE far step onto an elevator image in the last frame before the elevator turns, so fast that the camera's rounded angle alone gives the far pan.
// The camera focus goes through clamp_pitch (camera.c:3001, 3974) every frame: its direction is rebuilt from atan2s and sins, which floor the angle to 16 units (0.0015 rad).
//   s07_plan.exe <tables.bin> <seconds> <seed> <x> <z> <yaw> <v0> <poll0> <far poll> <camx> <camz>
// State: after poll0 (a landing frame) speed v0, long jumps at poll0 + 1, + 3, ... Prints one plan per line (JSON).
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <random>
using namespace std;
#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif
static float SINE[5120]; static uint16_t ATAN[1025]; static uint8_t FL[512 * 512];
static float sn(int a) { return SINE[(a & 0xFFFF) >> 4]; }
static float cs(int a) { return SINE[((a & 0xFFFF) >> 4) + 1024]; }
static int look(float y, float x) { return x == 0 ? ATAN[0] : ATAN[(int)(y / x * 1024 + 0.5f)]; }
static int at2(float y, float x) {
    int r;
    if (x >= 0) { if (y >= 0) r = y >= x ? look(x, y) : 0x4000 - look(y, x); else { y = -y; r = y < x ? 0x4000 + look(y, x) : 0x8000 - look(x, y); } }
    else { x = -x; if (y < 0) { y = -y; r = y >= x ? 0x8000 + look(x, y) : 0xC000 - look(y, x); } else r = y < x ? 0xC000 + look(y, x) : -look(x, y); }
    return (int16_t)r;
}
static uint64_t BAD[128], BADF[128];
static int s16(double v) { return (int16_t)(int64_t)v; }
static bool plat(double x, double z, int m) { int a = s16(x), b = s16(z); return a > 1044 + m && a < 1404 - m && b > -6553 + m && b < -5953 - m; }
static bool any(double x, double z) {
    int a = s16(x), b = s16(z);
    if (a > 1030 && a < 1420 && b > -6570 && b < -5940) return true;
    if (a <= -8192 || a >= 8192 || b <= -8192 || b >= 8192) return false;
    return FL[((a + 8192) >> 5) * 512 + ((b + 8192) >> 5)];
}
int main(int c, char** a) {
    FILE* f = fopen(a[1], "rb");
    if (!f || fread(SINE, 4, 5120, f) != 5120 || fread(ATAN, 2, 1025, f) != 1025 || fread(FL, 1, 512 * 512, f) != 512 * 512) return 1;
    double secs = atof(a[2]);
    mt19937_64 r(atoll(a[3]));
    float X = atof(a[4]), Z = atof(a[5]), v0 = atof(a[7]);
    int yaw = atoi(a[6]), p0 = atoi(a[8]), far = atoi(a[9]);
    double CX = atof(a[10]), CZ = atof(a[11]);
    float S = sn(yaw), C = cs(yaw);
    auto t0 = chrono::steady_clock::now();
    uint64_t n = 0, stay = 0, hit = 0, pan = 0, good = 0;
    while (1) {
        if (!(n & 4095) && chrono::duration<double>(chrono::steady_clock::now() - t0).count() > secs) break;
        n++;
        // choose the last jump: far - i with i in 1..5
        int last = far - 1 - (int)(r() % 5);
        if ((last - p0) % 2 == 0) last--;
        if (last < far - 5) last += 2;
        if (c > 12 && r() % 4) last = far - 1 - ((far - 1 - p0) % 2 == 0);
        int nj = (last - p0 + 1) / 2, sg[64], nd = r() % 4 ? r() % 4 : r() % 24;
        if (c > 12) nd = max(0, atoi(a[12]) - 3 + (int)(r() % 7));
        double pd = c > 12 ? 0 : nd / 30.0;
        uint64_t dec = 0;
        for (int q = p0 + 2; q <= far; q++) if ((q > last || (q - p0) % 2 == 0) && (r() % 1000) < pd * 1000) dec |= 1ull << (q - p0);
        if (c > 12) { int nl = (last - p0 - 1) / 2, s0 = r() % nl; for (int k = 0; k < nd * 2 && __builtin_popcountll(dec) < nd; k++) dec |= 1ull << (2 + 2 * (s0 + (int)(r() % (nl - s0)))); }
        if (far - last > 1) dec |= 3ull << (far - 1 - p0);   // the far frame uses the speed left by the frame before
        for (int i = 0; i < nj; i++) sg[i] = i < 14 ? (int)(r() % 3) - 1 : 0;
        float v = v0;
        bool ok = true;
        int bad = 0; float vb = 0;
        float px = X, pz = Z, w = v0;
        int steps = 0;
        for (int q = p0 + 1, i = 0; q <= far && ok; q++) {
            bool jump = q <= last && (q - p0) % 2 == 1;
            if (jump) {
                v = v * 1.5f; v = v + 0.35f;
                if (sg[i]) v = v + 1.5f * sg[i];
                v = v + 2.0f; i++; w = v;
            } else if (dec >> (q - p0) & 1) { w = v; v = v * 0.98f; }   // apply_landing_accel: velocity first, then x 0.98 (mario_actions_moving.c:334-348). No stick: old velocity stays
            float dx = w * S / 4.0f, dz = w * C / 4.0f;
            if (q < far) { if (any(X + dx, Z + dz) && !bad) { bad = q; vb = v; } continue; }
            while (steps < 4 && plat(px + dx, pz + dz, 4)) { px += dx; pz += dz; steps++; }
            if (!steps) ok = false;
            else if (steps < 4 && any(px + dx, pz + dz)) ok = false;
        }
        if (!ok) continue;
        if (bad) { BAD[bad - p0]++; if (steps == 4 && fabs(w) > 51e6) BADF[bad - p0]++; continue; }
        hit++;
        double fx = X + .8 * ((double)px - X) - CX, fz = Z + .8 * ((double)pz - Z) - CZ, R = hypot(fx, fz);
        int th = at2((float)fz, (float)fx);
        double ux = sn(th), uz = cs(th), mx = px - CX, mz = pz - CZ, side = -uz * mx + ux * mz, d = ux * mx + uz * mz;
        if (!(side < -80200 && d > 22000)) continue;
        pan++;
        double an = 512 * 2 * M_PI / 65536, rx = px - 1224.0, tx = 1224 + rx * cos(an), ty = -774 - rx * sin(an);
        int ix = s16(tx), iy = s16(ty), iz = s16(pz);
        bool ex = ty < -11200 && iy >= -6500 && ix > -8150 && ix < 8150 && any(ix, iz);
        good += ex;
        printf("{\"w\": %.0f, \"last\": %d, \"signs\": [", w, last);
        for (int i = 0; i < nj; i++) printf("%s%d", i ? "," : "", sg[i]);
        printf("], \"dec\": [");
        bool z = false;
        for (int q = p0 + 1; q <= far; q++) if (dec >> (q - p0) & 1) { printf("%s%d", z ? "," : "", q); z = true; }
        printf("], \"steps\": %d, \"p\": [%.0f, %.0f], \"cx\": %.0f, \"tx\": %d, \"ty\": %.0f, \"exit\": %s}\n", steps, px, pz, side, ix, ty, ex ? "true" : "false");
        fflush(stdout);
    }
    fprintf(stderr, "blocked by an earlier floor (frame: hits, fast hits)");
    for (int i = 0; i < 128; i++) if (BAD[i]) fprintf(stderr, " %d: %llu, %llu;", i + p0, (unsigned long long)BAD[i], (unsigned long long)BADF[i]);
    fprintf(stderr, "\nspeeds %llu hits %llu far pan %llu with exit %llu\n", (unsigned long long)n, (unsigned long long)hit, (unsigned long long)pan, (unsigned long long)good);
}





