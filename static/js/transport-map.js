const TransportationMap = {
  map: null,
  points: [],
  selectedCoordinates: null,
  selectedMarker: null,
  fuelMarkers: [],

  init() {
    this.setup();
  },

  async setup() {
    const container = document.getElementById('transport-map');
    if (!container) return;
    if (typeof maplibregl === 'undefined') {
      container.textContent = 'Map library could not be loaded. Check connectivity and reload.';
      return;
    }

    try {
      const mapResponse = await fetch('/api/transport/map');
      const mapData = await mapResponse.json();
      this.points = mapData.points || [];

      this.map = new maplibregl.Map({
        container: 'transport-map',
        style: {
          version: 8,
          sources: {
            osm: {
              type: 'raster',
              tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
              tileSize: 256,
              attribution: '&copy; OpenStreetMap contributors'
            }
          },
          layers: [{
            id: 'osm',
            type: 'raster',
            source: 'osm'
          }]
        },
        center: mapData.center ? [mapData.center[1], mapData.center[0]] : [78.4867, 17.3850],
        zoom: mapData.zoom || 10
      });

      this.map.addControl(new maplibregl.NavigationControl(), 'top-right');
      this.map.addControl(new maplibregl.FullscreenControl(), 'top-right');

      this.map.on('load', () => {
        this.renderPoints('all');
      });
      this.map.on('click', event => this.selectLocation(event.lngLat.lat, event.lngLat.lng));

      document.querySelectorAll('.transport-layer-btn').forEach(button => {
        button.addEventListener('click', () => {
          document.querySelectorAll('.transport-layer-btn').forEach(b => b.classList.remove('active'));
          button.classList.add('active');
          this.renderPoints(button.dataset.layer);
        });
      });

      document.getElementById('transport-route-btn')?.addEventListener('click', () => this.calculateRoute());
      document.getElementById('transport-fuel-search-btn')?.addEventListener('click', () => this.findFuelStations());
      document.getElementById('transport-geolocate-btn')?.addEventListener('click', () => this.useMyLocation());
      document.getElementById('transport-ask-pumps-btn')?.addEventListener('click', () => {
        if (typeof ChatModule !== 'undefined') {
          ChatModule.openWithPrompt('Find the nearest petrol pump');
        }
      });
      this.loadToolStatus();
    } catch (error) {
      container.innerHTML = '<p>Transportation map could not be loaded.</p>';
      console.warn(error);
    }
  },

  selectLocation(latitude, longitude) {
    this.selectedCoordinates = { latitude, longitude };
    document.getElementById('fuel-search-location').textContent =
      `Selected map point: ${latitude.toFixed(5)}, ${longitude.toFixed(5)}`;
    if (this.selectedMarker) this.selectedMarker.remove();
    this.selectedMarker = new maplibregl.Marker({ color: '#b91c1c' })
      .setLngLat([longitude, latitude])
      .setPopup(new maplibregl.Popup().setText('Fuel station search location'))
      .addTo(this.map);
  },

  useMyLocation() {
    const result = document.getElementById('transport-fuel-result');
    if (!navigator.geolocation) {
      result.textContent = 'This browser does not support location sharing.';
      return;
    }

    result.textContent = 'Waiting for your location permission...';
    navigator.geolocation.getCurrentPosition(
      position => {
        const { latitude, longitude } = position.coords;
        this.selectLocation(latitude, longitude);
        this.map.flyTo({ center: [longitude, latitude], zoom: 14 });
        result.textContent = 'Location selected. Searching nearby fuel stations...';
        this.findFuelStations();
      },
      error => {
        result.textContent = error.code === error.PERMISSION_DENIED
          ? 'Location permission was denied. Click a point on the map instead.'
          : 'Unable to retrieve your location. Click a point on the map instead.';
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 60000 }
    );
  },

  async findFuelStations() {
    const result = document.getElementById('transport-fuel-result');
    if (!this.selectedCoordinates) {
      result.textContent = 'Click a point on the map or use your location first.';
      return;
    }
    const params = new URLSearchParams(this.selectedCoordinates);
    result.textContent = 'Searching OpenStreetMap for nearby fuel stations...';
    try {
      const response = await fetch(`/api/transport/fuel-stations?${params}`);
      const data = await response.json();
      this.showFuelStations(data);
    } catch (error) {
      result.textContent = 'Fuel station lookup failed. Try again shortly.';
    }
  },

  showFuelStations(data) {
    const result = document.getElementById('transport-fuel-result');
    this.fuelMarkers.forEach(marker => marker.remove());
    this.fuelMarkers = [];
    if (data.status !== 'ok') {
      result.textContent = data.reason || 'No mapped fuel stations found nearby.';
      return;
    }

    this.fuelMarkers = data.stations.map(station => {
      const marker = new maplibregl.Marker({ color: '#15803d' })
        .setLngLat([station.longitude, station.latitude])
        .setPopup(new maplibregl.Popup({ offset: 18 }).setHTML(
          `<strong>${this.escapeHtml(station.name)}</strong>` +
          `<br>${station.distance_meters} m straight-line distance` +
          `<br><a href="${this.escapeHtml(station.osm_url)}" target="_blank" rel="noopener">OpenStreetMap entry</a>`
        ))
        .addTo(this.map);
      return marker;
    });

    const closest = data.stations[0];
    result.innerHTML = closest
      ? `<strong>Nearest mapped station:</strong> ${this.escapeHtml(closest.name)} ` +
        `(${closest.distance_meters} m straight-line). ` +
        `Retrieved ${this.escapeHtml(data.retrieved_at)}. ` +
        `<small>OSM may be incomplete; verify hours and fuel availability.</small>`
      : 'No mapped stations found in this search radius.';
  },

  renderPoints(layer) {
    if (!this.map) return;

    document.querySelectorAll('.transport-marker').forEach(marker => marker.remove());
    const visible = this.points.filter(point => layer === 'all' || point.layer === layer);

    visible.forEach(point => {
      const element = document.createElement('button');
      element.type = 'button';
      element.className = 'transport-marker';
      element.title = point.name;
      element.innerHTML = point.layer === 'metro' ? 'M' : point.layer === 'airport' ? 'A' : 'B';

      const popup = new maplibregl.Popup({ offset: 18 }).setHTML(
        `<strong>${this.escapeHtml(point.name)}</strong>` +
        `<br><small>${this.escapeHtml(point.type.replaceAll('_', ' '))}</small>` +
        `<br><a href="${this.escapeHtml(point.source_url)}" target="_blank" rel="noopener">Official source</a>`
      );

      new maplibregl.Marker({ element })
        .setLngLat([point.longitude, point.latitude])
        .setPopup(popup)
        .addTo(this.map);
    });
  },

  async calculateRoute() {
    const originLat = Number(document.getElementById('route-origin-lat').value);
    const originLng = Number(document.getElementById('route-origin-lng').value);
    const destinationLat = Number(document.getElementById('route-destination-lat').value);
    const destinationLng = Number(document.getElementById('route-destination-lng').value);
    const result = document.getElementById('transport-route-result');

    if (![originLat, originLng, destinationLat, destinationLng].every(Number.isFinite)) {
      result.textContent = 'Enter valid origin and destination coordinates.';
      return;
    }

    const params = new URLSearchParams({
      origin_latitude: originLat,
      origin_longitude: originLng,
      destination_latitude: destinationLat,
      destination_longitude: destinationLng,
    });

    try {
      const response = await fetch(`/api/transport/route?${params}`, { method: 'POST' });
      const data = await response.json();
      if (data.status === 'ok') {
        const km = (data.distance_meters / 1000).toFixed(1);
        const minutes = Math.round(data.duration_seconds / 60);
        result.innerHTML =
          `<strong>Distance:</strong> ${km} km<br>` +
          `<strong>Estimated duration:</strong> ${minutes} minutes<br>` +
          `<small>Provider: ${this.escapeHtml(data.provider)}. Retrieved ${this.escapeHtml(data.retrieved_at)}.</small>`;

        if (data.geometry && this.map.getSource('hybo-route')) {
          this.map.removeLayer('hybo-route-layer');
          this.map.removeSource('hybo-route');
        }
        if (data.geometry) {
          this.map.addSource('hybo-route', {
            type: 'geojson',
            data: { type: 'Feature', properties: {}, geometry: data.geometry }
          });
          this.map.addLayer({
            id: 'hybo-route-layer',
            type: 'line',
            source: 'hybo-route',
            paint: {'line-color': '#2563eb', 'line-width': 5}
          });
          this.map.fitBounds([
            [Math.min(originLng, destinationLng), Math.min(originLat, destinationLat)],
            [Math.max(originLng, destinationLng), Math.max(originLat, destinationLat)]
          ], { padding: 50 });
        }
      } else {
        result.innerHTML =
          `<strong>${this.escapeHtml(data.status.replaceAll('_', ' '))}</strong><br>` +
          `${this.escapeHtml(data.reason || 'No route result is available.')}`;
      }
    } catch (error) {
      result.textContent = 'Route request could not be completed.';
    }
  },

  async loadToolStatus() {
    try {
      const response = await fetch('/api/transport/tools');
      const data = await response.json();
      const container = document.getElementById('transport-tool-status');
      if (!container) return;
      const providerRequired = data.tools.filter(tool => tool.status.includes('provider')).length;
      container.innerHTML =
        `<strong>Transportation providers:</strong> ${data.tools.length} registered tools · ` +
        `${providerRequired} require an authorized external provider · static/reference tools remain available`;
    } catch (error) {
      console.warn('Transport tool status unavailable', error);
    }
  },

  escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, character => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[character]);
  }
};

window.addEventListener('DOMContentLoaded', () => TransportationMap.init());
