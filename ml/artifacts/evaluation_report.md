# Evaluation report

Train rows used for boosters: 4619; calibration rows: 513; held-out test rows: 1282

## Point-forecast metrics (held-out test set)

MAE: 16.6543 lakh | RMSE: 66.1082 lakh | MAPE: 15.08% | Median APE: 9.87% | sMAPE: 14.34%
R2: 0.6668 | Within +/-10%: 50.47% | Within +/-20%: 76.21% | Within +/-25%: 83.7%

## Interval (low-high band) metrics

Coverage: 79.8% | Mean width: 54.0661 lakh | Median width: 29.4137 lakh | Mean width: 51.31% of price

## Error by price band

| Band | n | MAE (lakh) | Median APE | R2 |
|---|---:|---:|---:|---:|
| <50L | 406 | 5.5544 | 8.73% | -0.1757 |
| 50-100L | 508 | 9.869 | 9.71% | -0.7451 |
| 100-200L | 282 | 21.8159 | 10.97% | -0.3675 |
| >200L | 86 | 92.211 | 17.22% | 0.4001 |
