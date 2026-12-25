// (from ECP5-white-rabbit, tools/onenet/maze.cpp) One net through finished copper: A* on a 0.05 mm grid over three layers, nothing moved. See ../onenet.py.
#include <cstdio>
#include <vector>
#include <queue>
#include <cmath>
#include <algorithm>
#include <string>
#include <iostream>
using namespace std;
static double X0, Y0, G; static int NX, NY; const int L = 3;
static vector<unsigned char> no, novia; static vector<float> dear, dearvia;
static inline int id(int l, int x, int y) { return (l * NY + y) * NX + x; }
static double seg(double px, double py, double ax, double ay, double bx, double by) {
    double dx = bx - ax, dy = by - ay, q = dx * dx + dy * dy, t = q ? max(0., min(1., ((px - ax) * dx + (py - ay) * dy) / q)) : 0;
    return hypot(px - ax - t * dx, py - ay - t * dy);
}
static double poly(double px, double py, const vector<double>& v) {
    bool in = false; double d = 1e9; int n = v.size() / 2;
    for (int i = 0, j = n - 1; i < n; j = i++) {
        double xi = v[2 * i], yi = v[2 * i + 1], xj = v[2 * j], yj = v[2 * j + 1];
        if ((yi > py) != (yj > py) && px < (xj - xi) * (py - yi) / (yj - yi) + xi) in = !in;
        d = min(d, seg(px, py, xi, yi, xj, yj));
    }
    return in ? 0 : d;
}
int main() {
    // header: x0 y0 grid nx ny; then lines: kind layers-mask reach-for-tracks reach-for-vias n coordinates
    double viacost, bend; cin >> X0 >> Y0 >> G >> NX >> NY >> viacost >> bend;
    no.assign(size_t(L) * NX * NY, 0); novia.assign(size_t(NX) * NY, 0); dear.assign(size_t(L) * NX * NY, 0); dearvia.assign(size_t(NX) * NY, 0);
    string k; vector<pair<int, float>> from; vector<char> goal(size_t(L) * NX * NY, 0); int goals = 0; double gx0 = 1e9, gx1 = -1e9, gy0 = 1e9, gy1 = -1e9;
    while (cin >> k) {
        int m, n; double a, b; cin >> m >> a >> b >> n; vector<double> v(n); for (auto& q : v) cin >> q;
        if (k == "from" || k == "to") {
            for (int l = 0; l < L; l++) if (m >> l & 1) for (size_t i = 0; i + 1 < v.size(); i += 2) {
                int x = lround((v[i] - X0) / G), y = lround((v[i + 1] - Y0) / G); if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
                if (k == "from") from.push_back({id(l, x, y), 0}); else if (!goal[id(l, x, y)]) { goal[id(l, x, y)] = 1; goals++; gx0 = min(gx0, double(x)); gx1 = max(gx1, double(x)); gy0 = min(gy0, double(y)); gy1 = max(gy1, double(y)); }
            }
            continue;
        }
        double soft = 0; if (k[0] == 's') { soft = v.back(); v.pop_back(); k = k.substr(1); }          // "sline", "spoly": may be crossed, at a price
        double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, R = max(a, b); for (size_t i = 0; i + 1 < v.size(); i += 2) { x0 = min(x0, v[i]); x1 = max(x1, v[i]); y0 = min(y0, v[i + 1]); y1 = max(y1, v[i + 1]); }
        for (int y = max(0., ceil((y0 - R - Y0) / G)); y <= min(NY - 1., floor((y1 + R - Y0) / G)); y++) for (int x = max(0., ceil((x0 - R - X0) / G)); x <= min(NX - 1., floor((x1 + R - X0) / G)); x++) {
            double px = X0 + x * G, py = Y0 + y * G, d = k == "line" ? seg(px, py, v[0], v[1], v[2], v[3]) : poly(px, py, v);
            if (k == "dear") { if (d <= 0) for (int l = 0; l < L; l++) if (m >> l & 1) dear[id(l, x, y)] += a; continue; }
            if (soft) { if (d < a - 1e-9) for (int l = 0; l < L; l++) if (m >> l & 1) dear[id(l, x, y)] += soft; if (d < b - 1e-9) dearvia[y * NX + x] += soft; continue; }
            if (d < a - 1e-9) for (int l = 0; l < L; l++) if (m >> l & 1) no[id(l, x, y)] = 1;
            if (d < b - 1e-9) novia[y * NX + x] = 1;
        }
    }
    if (from.empty() || !goals) { puts("none"); return 1; }
    auto h = [&](int s) { int c = s / 8 % (NX * NY), x = c % NX, y = c / NX; double dx = max({gx0 - x, x - gx1, 0.}), dy = max({gy0 - y, y - gy1, 0.}); return float(G * (max(dx, dy) + 0.4142 * min(dx, dy))); };
    const size_t N = size_t(L) * NX * NY * 8; vector<float> best(N, 1e9f); vector<int> back(N, -1);
    priority_queue<pair<float, int>, vector<pair<float, int>>, greater<>> Q;
    for (auto& f : from) if (!no[f.first]) for (int d = 0; d < 8; d++) { best[f.first * 8 + d] = 0; Q.push({h(f.first * 8 + d), f.first * 8 + d}); }
    static const int DX[] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[] = {0, 1, 1, 1, 0, -1, -1, -1}; int end = -1;
    while (!Q.empty()) {
        auto [f, s] = Q.top(); Q.pop(); if (f > best[s] + h(s) + 1e-4) continue;
        int c = s / 8, d = s % 8; if (goal[c]) { end = s; break; }
        int l = c / (NX * NY), y = c / NX % NY, x = c % NX;
        for (int t = -1; t <= 1; t++) {
            int e = (d + t) & 7, nx = x + DX[e], ny = y + DY[e]; if (nx < 0 || ny < 0 || nx >= NX || ny >= NY) continue;
            int n = id(l, nx, ny); if (no[n]) continue; float g = best[s] + G * (e & 1 ? 1.41421f : 1.f) * (1 + dear[n]) + (t ? bend : 0);
            if (g < best[n * 8 + e] - 1e-5) { best[n * 8 + e] = g; back[n * 8 + e] = s; Q.push({g + h(n * 8 + e), n * 8 + e}); }
        }
        if (!novia[y * NX + x]) for (int m = 0; m < L; m++) if (m != l && !no[id(m, x, y)]) for (int e = 0; e < 8; e++) {
            int n = id(m, x, y) * 8 + e; float g = best[s] + viacost + 0.4f * dearvia[y * NX + x]; if (g < best[n] - 1e-5) { best[n] = g; back[n] = s; Q.push({g + h(n), n}); }
        }
    }
    if (end < 0) { puts("none"); return 1; }
    vector<int> p; for (int s = end; s >= 0; s = back[s]) p.push_back(s); reverse(p.begin(), p.end());
    for (int s : p) { int c = s / 8; printf("%d %.3f %.3f\n", c / (NX * NY), X0 + G * (c % NX), Y0 + G * (c / NX % NY)); }
}
