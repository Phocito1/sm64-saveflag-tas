// S-05, offline: does ANY speed and starting place on the elevator allow two consecutive far steps with the fast exit?  Lists distinct lattice solutions.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include <tuple>
using namespace std;
static double w(double v) { return v - 65536 * floor(v / 65536 + .5); }
int main() {
    double S[4096], C[4096];
    for (int i = 0; i < 4096; i++) { S[i] = sin(i * 2 * M_PI / 4096); C[i] = cos(i * 2 * M_PI / 4096); }
    const double W = 340, H = 580;
    map<tuple<int, int, int, int, int>, tuple<double, double, double>> best;
    for (double v = -4.4e6; v > -12.6e6; v -= 25) {
        for (int y1 = 4096 - 460; y1 < 4096; y1++) {
            double e1x = w(v * S[y1] / 4), e1z = w(v * C[y1] / 4);
            if (fabs(e1x) > W || fabs(e1z) > H) continue;
            int a = (int)round(v * S[y1] / 4 / 65536), b = (int)round(v * C[y1] / 4 / 65536);
            for (int t = 40; t <= 127; t++) {
                int y2 = y1 + t;
                if (y2 >= 4096) break;
                double e2x = w(v * S[y2] / 4), e2z = w(v * C[y2] / 4);
                if (4 * fabs(e2x) > W || 4 * fabs(e2z) > H) continue;
                int c = (int)round(v * S[y2] / 4 / 65536), d = (int)round(v * C[y2] / 4 / 65536);
                for (int n = 1; n <= 4; n++) {
                    double xs[2] = {0, 0}, zs[2] = {0, 0};
                    for (double q : {n * e1x, n * e1x + 4 * e2x}) { xs[0] = min(xs[0], q); xs[1] = max(xs[1], q); }
                    for (double q : {n * e1z, n * e1z + 4 * e2z}) { zs[0] = min(zs[0], q); zs[1] = max(zs[1], q); }
                    if (xs[1] - xs[0] > W || zs[1] - zs[0] > H) continue;
                    double d1x = n * v * S[y1] / 4, d1z = n * v * C[y1] / 4, d2x = v * S[y2], d2z = v * C[y2];
                    double x = .16 * (d1x * d2z - d1z * d2x) / hypot(.96 * d1x + .8 * d2x, .96 * d1z + .8 * d2z);
                    if (fabs(x) < 79950) continue;
                    int X = n * a + 4 * c;
                    auto k = make_tuple(n, a, b, c, d);
                    double slack = min(W - xs[1] + xs[0], H - zs[1] + zs[0]);
                    if (!best.count(k) || slack > get<2>(best[k])) best[k] = {v, x, slack};
                    (void)X;
                }
            }
        }
    }
    for (auto& [k, q] : best) printf("n %d A (%d,%d) B (%d,%d) v %.0f x %.0f slack %.0f X %d\n", get<0>(k), get<1>(k), get<2>(k), get<3>(k), get<4>(k), get<0>(q), get<1>(q), get<2>(q), get<0>(k) * get<1>(k) + 4 * get<3>(k));
}
