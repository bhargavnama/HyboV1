# Fuel prices and nearby fuel stations in Telangana

## Fuel prices

Petrol, diesel, and CNG prices change over time and may differ by location and
retailer. HYBO must only return a price when an authorized provider supplies
the fuel type, place, price, currency, effective timestamp, and source. If no
such provider is configured, HYBO must say that the current price is
unavailable and must not estimate or reuse a stale value.

Official and industry references:

- Petroleum Planning and Analysis Cell: <https://ppac.gov.in>
- Indian Oil: <https://iocl.com>
- Bharat Petroleum: <https://www.bharatpetroleum.in>
- Hindustan Petroleum: <https://www.hindustanpetroleum.com>

These links are references for verification; this document does not contain
today's price feed.

## Nearby fuel stations

HYBO can search OpenStreetMap (OSM) for mapped `amenity=fuel` locations near a
map-selected point. The nearest result is the closest mapped record by
straight-line distance, not necessarily the nearest station by road travel
time.

- OSM data and attribution: <https://www.openstreetmap.org/copyright>
- OSM data is community-maintained and can be incomplete or out of date.
- A map entry does not confirm that a station is open, has fuel, accepts a
  payment method, or provides a requested fuel type.
- Confirm with the retailer before travelling.

The browser must receive an explicit user action before using device
geolocation. A user can also click a point on HYBO's map to choose a search
location.

## Freshness and answer requirements

For prices, show the provider's effective time and HYBO retrieval time.
For station results, show HYBO retrieval time, approximate straight-line
distance, and the OSM map link. State clearly when either data source is
unavailable.

## Provider contract for future price feeds

The configured `FUEL_PRICE_PROVIDER_URL` must return JSON in this shape:

```json
{
  "location": "Hyderabad",
  "effective_at": "2026-12-08T06:00:00+05:30",
  "source": {"name": "Authorized provider", "url": "https://example.invalid"},
  "prices": [
    {"fuel_type": "petrol", "price": 0, "currency": "INR"}
  ]
}
```

The example value is a schema placeholder, not a real price.
