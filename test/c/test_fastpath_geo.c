#include "fastpath_geo.h"
#include <stdio.h>
#include <assert.h>
#include <math.h>

int main(void) {
    printf("[test_fastpath_geo] Initializing WGS-84 geodesy tests...\n");

    /* London Heathrow (EGLL) ARP: 51.4700 N, -0.4543 W */
    GeoCoord egll_arp = { 51.4700, -0.4543, 25.0 };

    /* Runway 09L threshold: 51.4775 N, -0.4850 W */
    GeoCoord rwy_09l = { 51.4775, -0.4850, 24.0 };

    double dist = geo_great_circle_distance(egll_arp, rwy_09l);
    assert(dist > 2000.0 && dist < 3000.0);
    (void)dist;

    double brg = geo_initial_bearing(egll_arp, rwy_09l);
    assert(brg >= 0.0 && brg <= 360.0);
    (void)brg;

    /* Antipodes must remain finite even if the haversine rounds above 1. */
    const double half_circumference_m = 20015114.442;
    for (int i = -8999; i <= 8999; ++i) {
        GeoCoord a = { i / 100.0, 0.0, 0.0 };
        GeoCoord b = { -a.lat_deg, 180.0, 0.0 };
        double antipode_dist = geo_great_circle_distance(a, b);
        if (!isfinite(antipode_dist) ||
            fabs(antipode_dist - half_circumference_m) > 0.5) {
            fprintf(stderr, "Antipodes at latitude %.2f: got %.9f m\n",
                    a.lat_deg, antipode_dist);
            return 1;
        }
    }

    /* Local tangent plane conversion */
    LocalCartesian loc = geo_wgs84_to_local(rwy_09l, egll_arp);
    GeoCoord recovered = geo_local_to_wgs84(loc, egll_arp);
    assert(fabs(recovered.lat_deg - rwy_09l.lat_deg) < 1e-6);
    assert(fabs(recovered.lon_deg - rwy_09l.lon_deg) < 1e-6);
    (void)recovered;

    /* A short leg across the dateline is about 2.2 km, not 40,000 km. */
    GeoCoord east = { 0.0, 179.99, 25.0 };
    GeoCoord west = { 0.0, -179.99, 40.0 };
    LocalCartesian across = geo_wgs84_to_local(west, east);
    GeoCoord wrapped = geo_local_to_wgs84(across, east);
    LocalCartesian back = geo_wgs84_to_local(east, west);
    if (!(across.x_meters > 2200.0 && across.x_meters < 2300.0 &&
          fabs(back.x_meters + across.x_meters) < 1e-6 &&
          across.y_meters == 0.0 && across.z_meters == 15.0 &&
          fabs(wrapped.lon_deg - west.lon_deg) < 1e-8 &&
          fabs(wrapped.lat_deg - west.lat_deg) < 1e-8 &&
          wrapped.alt_meters == west.alt_meters)) {
        fprintf(stderr, "Dateline conversion: eastbound %.3f m, westbound %.3f m, lon %.8f\n",
                across.x_meters, back.x_meters, wrapped.lon_deg);
        return 1;
    }

    /* Polygon geofencing test */
    Point2D poly[4] = {
        { 0.0, 0.0 },
        { 100.0, 0.0 },
        { 100.0, 100.0 },
        { 0.0, 100.0 }
    };
    Point2D inside = { 50.0, 50.0 };
    Point2D outside = { 150.0, 50.0 };
    assert(geo_point_in_polygon(inside, poly, 4));
    assert(!geo_point_in_polygon(outside, poly, 4));
    (void)poly; (void)inside; (void)outside;

    printf("[test_fastpath_geo] PASS\n");
    return 0;
}
