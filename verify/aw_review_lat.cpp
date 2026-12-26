// Skeptic: S-05 says "two far steps in two consecutive frames, both onto elevator images, camera 79950 to the side: no solution for any speed from 4.4 to 12.6 million".
// Same model as scripts/su_lat.cpp but wider: any speed 0.4 to 40 million, all yaws, turns to both sides, full elevator (358 x 598), first step 1 to 4 quarters, second step 1 to 4 quarters.
// aw_review_lat <vmin> <vmax> <step>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <tuple>
using namespace std;
static double w(double v) { return v - 65536 * floor(v / 65536 + .5); }
int main(int c, char** a) {
    static double S[4096], C[4096];
    for (int i = 0; i < 4096; i++) { S[i] = sin(i * 2 * M_PI / 4096); C[i] = cos(i * 2 * M_PI / 4096); }
    const double W = 358, H = 598;
    double v0 = atof(a[1]), v1 = atof(a[2]), dv = atof(a[3]);
    long long firsts = 0, pairs = 0; double top[5][5] = {};
    map<tuple<int, int, int>, tuple<double, double, int, int, double>> best;
    for (double v = v0; v < v1; v += dv)
        for (int y1 = 0; y1 < 4096; y1++) {
            double e1x = w(-v * S[y1] / 4);
            if (fabs(e1x) > W) continue;
            double e1z = w(-v * C[y1] / 4);
            if (fabs(e1z) > H) continue;
            firsts++;
            for (int t = -128; t <= 128; t++) {
                int y2 = (y1 + t) & 4095;
                double e2x = w(-v * S[y2] / 4), e2z = w(-v * C[y2] / 4);
                if (fabs(e2x) > W || fabs(e2z) > H) continue;
                for (int n = 1; n <= 4; n++) for (int k = 1; k <= 4; k++) {
                    double xs[2] = {0, 0}, zs[2] = {0, 0};
                    for (double q : {n * e1x, n * e1x + k * e2x}) { xs[0] = min(xs[0], q); xs[1] = max(xs[1], q); }
                    for (double q : {n * e1z, n * e1z + k * e2z}) { zs[0] = min(zs[0], q); zs[1] = max(zs[1], q); }
                    if (xs[1] - xs[0] > W || zs[1] - zs[0] > H) continue;
                    pairs++;
                    double d1x = -n * v * S[y1] / 4, d1z = -n * v * C[y1] / 4, d2x = -k * v * S[y2] / 4, d2z = -k * v * C[y2] / 4;
                    double x = .16 * (d1x * d2z - d1z * d2x) / hypot(.96 * d1x + .8 * d2x, .96 * d1z + .8 * d2z);
                    top[n][k] = max(top[n][k], fabs(x));
                    if (fabs(x) < 79950) continue;
                    auto key = make_tuple(n, k, (int)(v / 500000));
                    if (!best.count(key) || fabs(x) > fabs(get<1>(best[key]))) best[key] = {v, x, y1, t, 0};
                }
            }
        }
    printf("speeds %.0f to %.0f step %.0f, first steps on an image %lld, pairs %lld\n", v0, v1, dv, firsts, pairs);
    for (int n = 1; n <= 4; n++) for (int k = 1; k <= 4; k++) printf("quarters %d then %d: largest camera x %.0f\n", n, k, top[n][k]);
    int i = 0;
    for (auto& [k, q] : best) if (i++ < 60) printf("n %d k %d v %.0f x %.0f yaw1 %d turn %d\n", get<0>(k), get<1>(k), get<0>(q), get<1>(q), get<2>(q), get<3>(q));
}
