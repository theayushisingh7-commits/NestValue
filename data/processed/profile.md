# Data profile

- Raw rows: 13,320
- Clean rows after documented rules: 6,414
- Locality categories after rare-locality grouping and geocoding fallback: 191 named localities plus `other` (192 total)
- Columns used by the model: `area_type`, `total_sqft`, `bhk`, `bath`, `balcony`, `locality`, location features
- Target: `price` in INR lakhs (log-transformed for training)
- Location source: Nominatim geocoding of locality names, OpenStreetMap/Overpass amenities

The dataset has no coordinates, property age, floor, furnishing or facing. Location features are therefore locality-centroid based for training and pin-based for live predictions.
