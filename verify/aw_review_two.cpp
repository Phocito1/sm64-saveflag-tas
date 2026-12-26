// SKEPTIC COPY of scripts/su_two.cpp (S-05): the only change is the yaw range of the first far step, all facings instead of -6264 to -200. Offline. Two consecutive far steps, all quarter steps on images of the elevator, the second one to the left, then the fast exit.
//   su_two.exe <seconds> <seed> <p first> <p last>    prints one JSON line per pair (p even). Fixed seed, one thread.
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <set>
#include <tuple>
using namespace std;
static float SX = 1351.3f, SZ = -6503.0f;   // skeptic: now arguments 5 and 6
static const double CX = 651, CZ = -5803;
static const int X0 = 1044, X1 = 1404, Z0 = -6553, Z1 = -5953;   // z: the death plane ends at -6553, keep inside it
static int s16(double v) { return (int16_t)(int64_t)v; }
static float SIN[4096], COS[4096];
static bool in(float x, float z, int m) { int a = s16(x), b = s16(z); return a > X0 + m && a < X1 - m && b > Z0 + m && b < Z1 - m; }
static bool step4(float& x, float& z, float v, int i, int m) {
    float dx = v * SIN[i] / 4.0f, dz = v * COS[i] / 4.0f;
    for (int k = 0; k < 4; k++) { x += dx; z += dz; if (!in(x, z, m)) return false; }
    return true;
}
static double side(double mx, double mz, double fx, double fz, double* d) {
    fx -= CX; fz -= CZ; mx -= CX; mz -= CZ;
    double r = hypot(fx, fz);
    *d = (fx * mx + fz * mz) / r;
    return (-fz * mx + fx * mz) / r;
}
int main(int c, char** a) {
    double secs = atof(a[1]);
    mt19937_64 r(atoll(a[2]));
    int p0 = atoi(a[3]), p1 = atoi(a[4]); if (c > 6) { SX = atof(a[5]); SZ = atof(a[6]); }
    for (int i = 0; i < 4096; i++) { SIN[i] = (float)sin(i * 2 * M_PI / 4096); COS[i] = (float)cos(i * 2 * M_PI / 4096); }
    auto t0 = chrono::steady_clock::now();
    uint64_t n = 0, first = 0, pairs = 0, good = 0;
    set<tuple<int, int, int, int>> seen;
    int m = 14;
    while (1) {
        if (!(n & 4095) && chrono::duration<double>(chrono::steady_clock::now() - t0).count() > secs) break;
        n++;
        int p = p0 + 2 * (r() % ((p1 - p0) / 2 + 1));
        int js[64], nj = 0, sg[9];
        for (int q = 2191; q < 2222; q += 2) js[nj++] = q;
        for (int q = 2224; q <= p; q += 2) js[nj++] = q;
        for (int& s : sg) s = (int)(r() % 3) - 1;
        bool e[64] = {};
        int k = r() % 9;
        for (int i = 0; i < k; i++) { int q = r() % (nj - 1); if (js[q] != 2221) e[q] = true; }
        int late = r() % 6;
        float v = -316.28f;
        for (int i = 0; i < nj; i++) {
            v = v * 1.5f;
            v = v + (float)(2.35 + 1.5 * (i < 9 ? sg[i] : 0));
            if (e[i]) v = v * 0.98f;
        }
        for (int i = 0; i < late; i++) v = v * 0.98f;
        v += 5;
        if (v < -12500000.f || v > -4300000.f) continue;
        // yaws from -6272 to -200
        for (int y1 = -32760; y1 < 32760; y1 += 16) {
            int i1 = (y1 & 0xFFFF) >> 4;
            float x = SX, z = SZ;
            if (!step4(x, z, v, i1, m)) continue;
            first++;
            for (int y2 = y1 + 672; y2 <= y1 + 2032; y2 += 16) {
                float x2 = x, z2 = z;
                if (!step4(x2, z2, v, (y2 & 0xFFFF) >> 4, m)) continue;
                pairs++;
                double f1x = SX + .8 * (x - SX), f1z = SZ + .8 * (z - SZ), d;
                double f2x = f1x + .8 * (x2 - f1x), f2z = f1z + .8 * (z2 - f1z);
                double cx = side(x2, z2, f2x, f2z, &d);
                if (cx > -79950 || d < 22000) continue;
                double X = x2 - 1224, y = -770 - X * sin(512 * 2 * M_PI / 65536);
                int sy = s16(y);
                bool ok = X > 0 && y < -11200 && !(sy < -6500);
                good += ok;
                auto key = make_tuple(p, (int)(v / 64), y1, y2);
                if (seen.count(key)) continue;
                seen.insert(key);
                printf("{\"p\": %d, \"v\": %.1f, \"signs\": {", p, v);
                for (int i = 0; i < 9; i++) printf("%s\"%d\": %d", i ? ", " : "", js[i], sg[i]);
                printf("}, \"early\": [");
                bool f = true;
                for (int i = 0; i < nj; i++) if (e[i]) { printf("%s%d", f ? "" : ", ", js[i] + 1); f = false; }
                printf("], \"late\": %d, \"yaw1\": %d, \"yaw2\": %d, \"p1\": [%.0f, %.0f], \"p2\": [%.0f, %.0f], \"x\": %.0f, \"z\": %.0f, \"y\": %.0f, \"exit\": %s}\n", late, y1, y2, x, z, x2, z2, cx, d, y,
                       ok ? "true" : "false");
                fflush(stdout);
            }
        }
    }
    fprintf(stderr, "speeds %llu first %llu second %llu good %llu\n", (unsigned long long)n, (unsigned long long)first, (unsigned long long)pairs, (unsigned long long)good);
}
