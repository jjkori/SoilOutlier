# Statistical Methods Documentation - SoilOut

## Overview
This document provides detailed statistical background for the outlier detection methods implemented in SoilOut, validated through comprehensive unit testing.

## Univariate Outlier Detection Methods

### 1. Interquartile Range (IQR) Method
**Statistical Basis:**
- Non-parametric method, distribution-free
- Based on order statistics (quantiles)
- Robust to extreme values in the bulk of data

**Implementation:**
- Lower bound: Q1 - 1.5 × IQR
- Upper bound: Q3 + 1.5 × IQR
- Where IQR = Q3 - Q1

**Advantages:**
- Simple and interpretable
- Works well for skewed distributions
- Commonly used in exploratory data analysis

**Limitations:**
- Fixed multiplier (1.5) may not be optimal for all distributions
- Can be too conservative for normal distributions

### 2. Modified Z-Score (Robust Z-Score)
**Statistical Basis:**
- Uses Median Absolute Deviation (MAD) as robust scale estimator
- Based on Iglewicz & Hoaglin (1993) methodology
- More robust than standard Z-score to outlier contamination

**Implementation:**
```
Modified Z-score = 0.6745 × (Xi - median) / MAD
where MAD = median(|Xi - median|)
```

**Key Constants:**
- 0.6745: 75th percentile of standard normal distribution
- Makes MAD comparable to standard deviation for normal data
- Threshold: 3.5 (recommended for modified Z-score)

**Fallback Strategy:**
- If MAD = 0: Use IQR/1.35 as scale estimator
- If IQR = 0: No outliers detected (constant data)

## Multivariate Outlier Detection

### Minimum Covariance Determinant (MCD) Method
**Statistical Basis:**
- Uses EllipticEnvelope implementation of MCD estimator
- Robust alternative to classical Mahalanobis distance
- Based on Rousseeuw & Van Driessen (1999)

**Key Features:**
- **Contamination Rate**: Adaptively calculated based on:
  - Sample size: min(0.1, max(0.01, 1/n))
  - Dimensionality adjustment: accounts for curse of dimensionality
  
- **Support Fraction**: Minimum fraction of observations used for estimation
  - Formula: min(0.8, (n - p + 1) / n)
  - Where n = sample size, p = number of features

**Sample Size Requirements:**
- Minimum: 2p + 1 observations for p features
- Falls back to PCA method for insufficient samples

### PCA-Based Fallback Method
**When Used:**
- When MCD estimation fails
- For small sample sizes
- As backup for numerical stability

**Implementation:**
- Standardizes data using StandardScaler
- Applies PCA with min(3, n_features) components
- Uses Euclidean distance from centroid
- Threshold: 95th percentile of distances

## Validation and Testing

### Unit Test Coverage
1. **Correctness Tests**: Verify mathematical implementation
2. **Edge Case Handling**: Constant data, small samples, NaN values
3. **False Positive Control**: Validate with clean normal data
4. **Statistical Properties**: Ensure variance reduction after outlier removal
5. **Integration Tests**: Full pipeline validation

### Performance Benchmarks
- **IQR Method**: ~5% false positive rate on normal data (theoretical)
- **Modified Z-Score**: <1% false positive rate with threshold 3.5
- **Multivariate**: Adaptive contamination prevents over-detection

## Soil Science Considerations

### Domain-Specific Adaptations
1. **Natural Variability**: Soil properties have high inherent variability
2. **Conservative Thresholds**: Slightly higher thresholds to reduce false positives
3. **Multiple Methods**: Combination provides comprehensive detection
4. **Contextual Interpretation**: Outliers may represent real soil variations

### Recommended Interpretation
- **IQR Outliers**: Extreme values beyond typical range
- **Z-Score Outliers**: Values with unusual standardized magnitude
- **Multivariate Outliers**: Unusual combinations of variables
- **Final Decision**: Consider agronomic context and field knowledge

## References
1. Iglewicz, B., & Hoaglin, D. C. (1993). How to detect and handle outliers. ASQC Quality Press.
2. Rousseeuw, P. J., & Van Driessen, K. (1999). A fast algorithm for the minimum covariance determinant estimator. Technometrics, 41(3), 212-223.
3. Hubert, M., & Debruyne, M. (2010). Minimum covariance determinant. Wiley interdisciplinary reviews: Computational statistics, 2(1), 36-43.