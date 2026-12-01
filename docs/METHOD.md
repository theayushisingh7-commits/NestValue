# Method

The pipeline cleans listing records, geocodes locality names to coordinates, computes distances/counts to OpenStreetMap amenities, merges those features into listings, and trains LightGBM regressors on log price in lakhs.

Cleaning removes low-value columns, parses BHK and area units, converts area to square feet, removes unrealistic rows and locality price-per-sq-ft outliers, groups rare localities, and removes obvious BHK/price inversions.

The main model predicts the conditional median-like log price. Two quantile models estimate the 10th and 90th percentiles; conformal offsets are fitted on a calibration split carved from the training data only. SHAP-style contributions are obtained from LightGBM `pred_contrib` and converted from log scale to lakhs with `estimate * (exp(shap) - 1)`.

Live predictions snap coordinates to the nearest known locality, fetch/cache amenities with a five-second timeout, and fall back to precomputed locality features when Overpass is unavailable. If the city-wide Overpass fetch fails during training, amenity distances/counts are neutral constants and only the geocoded tech-hub distance varies; this is recorded as a known limitation rather than inventing amenity data.
