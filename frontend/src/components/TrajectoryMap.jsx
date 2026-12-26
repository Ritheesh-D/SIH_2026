import React, { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';
import { getMapStyle, MAP_MAX_ZOOM, recolorStyleToGoogleMaps } from '../utils/mapConfig';

/**
 * Helper to parse location strings/objects into [lng, lat]
 */
function parseLocation(loc) {
    if (!loc) return [80.2462, 12.9815];
    if (typeof loc === 'object' && loc.type === 'Point' && Array.isArray(loc.coordinates)) {
        return loc.coordinates;
    }
    if (typeof loc === 'string') {
        const match = loc.match(/POINT\s*\(\s*([-\d.]+)\s+([-\d.]+)\s*\)/i);
        if (match) {
            return [parseFloat(match[1]), parseFloat(match[2])];
        }
    }
    return [80.2462, 12.9815];
}

export const TrajectoryMap = ({ points = [], cameraMap = {} }) => {
    const mapContainerRef = useRef(null);
    const mapRef = useRef(null);
    const markersRef = useRef([]);

    useEffect(() => {
        if (!mapContainerRef.current) return;

        // Initialize MapLibre GL Map with OpenFreeMap Liberty vector style & recolor to Google Maps palette
        const map = new maplibregl.Map({
            container: mapContainerRef.current,
            style: getMapStyle(),
            maxZoom: MAP_MAX_ZOOM,
            center: [80.22, 12.94], // Default Tamil Nadu OMR / Chennai center
            zoom: 10,
            pitch: 25,
        });

        recolorStyleToGoogleMaps(map);

        map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'bottom-right');
        mapRef.current = map;

        return () => {
            if (mapRef.current) {
                mapRef.current.remove();
                mapRef.current = null;
            }
        };
    }, []);

    // Plot trajectory points & connecting polyline path
    useEffect(() => {
        const map = mapRef.current;
        if (!map) return;

        // Clear previous markers
        markersRef.current.forEach((m) => m.remove());
        markersRef.current = [];

        const sourceId = 'trajectory-path-source';
        const layerId = 'trajectory-path-layer';

        const updateMapData = () => {
            if (map.getSource(sourceId)) {
                if (map.getLayer(layerId)) map.removeLayer(layerId);
                map.removeSource(sourceId);
            }

            if (!points || points.length === 0) return;

            const coordsList = points.map((pt) => parseLocation(pt.location));

            // Add Markers in sequence order
            points.forEach((pt, idx) => {
                const coords = parseLocation(pt.location);
                const camName = cameraMap[pt.camera_id] || pt.camera_id || `Waypoint #${idx + 1}`;

                const el = document.createElement('div');
                el.className = 'camera-marker-pin active';
                el.style.width = '26px';
                el.style.height = '26px';
                el.style.fontSize = '11px';
                el.style.fontFamily = 'var(--font-mono)';
                el.style.fontWeight = 'bold';
                el.innerText = `${idx + 1}`;
                el.title = `${camName} - ${pt.timestamp}`;

                // MapLibre popup with camera name and timestamp
                const popup = new maplibregl.Popup({ offset: 15 }).setHTML(`
                    <div style="font-family: var(--font-mono); font-size: 12px;">
                        <div style="color: #67e8f9; font-weight: bold; margin-bottom: 4px;">📍 Point #${idx + 1}: ${camName}</div>
                        <div style="color: #f8fafc; font-size: 11px;">Timestamp: ${pt.timestamp || 'N/A'}</div>
                        <div style="color: #10b981; font-size: 11px; margin-top: 2px;">Confidence: ${Math.round((pt.confidence || 0.98) * 100)}%</div>
                    </div>
                `);

                const marker = new maplibregl.Marker({ element: el })
                    .setLngLat(coords)
                    .setPopup(popup)
                    .addTo(map);

                markersRef.current.push(marker);
            });

            // Connect points with a line string
            if (coordsList.length >= 2) {
                map.addSource(sourceId, {
                    type: 'geojson',
                    data: {
                        type: 'Feature',
                        geometry: {
                            type: 'LineString',
                            coordinates: coordsList,
                        },
                    },
                });

                map.addLayer({
                    id: layerId,
                    type: 'line',
                    source: sourceId,
                    layout: {
                        'line-join': 'round',
                        'line-cap': 'round',
                    },
                    paint: {
                        'line-color': '#06b6d4',
                        'line-width': 4,
                        'line-dasharray': [2, 1],
                    },
                });

                // Fit map bounds to encompass all points
                const bounds = new maplibregl.LngLatBounds();
                coordsList.forEach((c) => bounds.extend(c));
                map.fitBounds(bounds, { padding: 60, maxZoom: 14 });
            } else if (coordsList.length === 1) {
                map.flyTo({ center: coordsList[0], zoom: 12 });
            }
        };

        if (map.isStyleLoaded()) {
            updateMapData();
        } else {
            map.once('style.load', updateMapData);
        }
    }, [points, cameraMap]);

    return (
        <div className="map-page-wrapper" style={{ height: '360px', minHeight: '360px' }}>
            <div ref={mapContainerRef} className="map-viewport-element" />
        </div>
    );
};

export default TrajectoryMap;
