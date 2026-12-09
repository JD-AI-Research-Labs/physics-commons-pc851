// Finite-time search surrogate for PC-851, in the problem's dimensionless units.
// Each output bin stores its maximum normalized wall force on the time grid.
#include <algorithm>
#include <array>
#include <cmath>

extern "C" void screen(const double *radii, double dt, int steps_per_bin,
                       int bins, double *maxima) {
    constexpr int n = 20;
    std::array<double, n> radius{}, inverse_mass{}, stiffness{}, u{}, v{};
    radius[0] = 1;
    std::copy(radii, radii + n - 1, radius.begin() + 1);
    for (int i = 0; i < n; ++i) {
        double r = radius[i];
        inverse_mass[i] = 1 / (r * r * r);
        if (i + 1 < n) {
            double s = radius[i + 1];
            stiffness[i] = std::sqrt(r * s / (r + s));
        }
    }
    stiffness.back() = 2 * std::sqrt(radius.back());
    const double normalization = 2 * std::pow(0.625, 0.6);
    // Leapfrog with the velocity staggered by half a step. Initial force is zero.
    v[0] = 1;
    for (int bin = 0; bin < bins; ++bin) {
        double peak = 0;
        for (int step = 0; step < steps_per_bin; ++step) {
            for (int i = 0; i < n; ++i) u[i] += dt * v[i];
            double left_force = 0;
            for (int i = 0; i < n; ++i) {
                double overlap = u[i] - (i + 1 < n ? u[i + 1] : 0);
                double force = overlap > 0 ? stiffness[i] * overlap * std::sqrt(overlap) : 0;
                v[i] += dt * inverse_mass[i] * (left_force - force);
                left_force = force;
            }
            peak = std::max(peak, left_force);
        }
        maxima[bin] = peak / normalization;
    }
}
