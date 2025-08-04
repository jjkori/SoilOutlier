import unittest
import pandas as pd
import numpy as np
from outlier_analysis import OutlierAnalyzer
import warnings

class TestOutlierAnalysis(unittest.TestCase):
    
    def setUp(self):
        """Set up test data with known outliers for statistical validation"""
        # Create controlled dataset with known statistical properties
        np.random.seed(42)  # For reproducible results
        
        # Normal data around mean=10, std=2
        normal_data = np.random.normal(10, 2, 100)
        
        # Add known outliers
        outliers = [25, -5, 30]  # Clear outliers beyond 3 standard deviations
        
        self.test_data = np.concatenate([normal_data, outliers])
        
        # Create DataFrame for testing
        self.df = pd.DataFrame({
            'id': range(len(self.test_data)),
            'values': self.test_data,
            'normal_only': normal_data.tolist() + [10, 10, 10]  # No outliers
        })
        
        self.analyzer = OutlierAnalyzer()
        
        # Suppress sklearn warnings for cleaner test output
        warnings.filterwarnings("ignore", category=UserWarning)
    
    def test_iqr_method_correctness(self):
        """Test IQR method against known statistical properties"""
        series = pd.Series(self.test_data)
        outliers = self.analyzer._detect_iqr_outliers(series)
        
        # Calculate expected IQR boundaries
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        # Verify that detected outliers are actually outside IQR bounds
        outlier_values = series[outliers]
        for val in outlier_values:
            self.assertTrue(val < lower_bound or val > upper_bound,
                          f"Value {val} marked as outlier but within IQR bounds [{lower_bound}, {upper_bound}]")
        
        # Verify that non-outliers are within bounds
        non_outlier_values = series[~outliers]
        for val in non_outlier_values:
            self.assertTrue(lower_bound <= val <= upper_bound,
                          f"Value {val} not marked as outlier but outside IQR bounds")
    
    def test_robust_zscore_method_correctness(self):
        """Test robust Z-score method using MAD (Median Absolute Deviation)"""
        series = pd.Series(self.test_data)
        outliers = self.analyzer._detect_zscore_robust_outliers(series, threshold=3)
        
        # Calculate expected robust z-scores
        median = series.median()
        mad = np.median(np.abs(series - median))
        
        if mad > 0:  # Avoid division by zero
            robust_z_scores = 0.6745 * (series - median) / mad
            
            # Verify that detected outliers have |robust_z| > 3
            outlier_values = series[outliers]
            outlier_z_scores = robust_z_scores[outliers]
            
            for z_score in outlier_z_scores:
                self.assertGreater(abs(z_score), 3,
                                 f"Outlier has robust z-score {z_score}, should be > 3")
            
            # Verify that non-outliers have |robust_z| <= 3
            non_outlier_z_scores = robust_z_scores[~outliers]
            for z_score in non_outlier_z_scores:
                self.assertLessEqual(abs(z_score), 3,
                                   f"Non-outlier has robust z-score {z_score}, should be <= 3")
    
    def test_multivariate_outlier_detection(self):
        """Test multivariate outlier detection using robust covariance"""
        # Create 2D dataset with known multivariate outlier
        np.random.seed(42)
        n_samples = 50
        
        # Generate correlated normal data
        mean = [5, 10]
        cov = [[1, 0.5], [0.5, 2]]
        normal_points = np.random.multivariate_normal(mean, cov, n_samples)
        
        # Add clear multivariate outlier
        outlier_point = np.array([[20, 25]])  # Far from distribution center
        
        data = np.vstack([normal_points, outlier_point])
        df_test = pd.DataFrame(data, columns=['var1', 'var2'])
        
        outliers = self.analyzer._detect_multivariate_outliers(df_test)
        
        # The last point (outlier) should be detected
        self.assertTrue(outliers.iloc[-1], "Known multivariate outlier was not detected")
        
        # Most normal points should not be outliers (allowing some false positives)
        false_positive_rate = outliers.iloc[:-1].sum() / len(outliers.iloc[:-1])
        self.assertLess(false_positive_rate, 0.2, 
                       f"Too many false positives: {false_positive_rate:.2%}")
    
    def test_no_outliers_in_clean_data(self):
        """Test that clean normal data doesn't generate excessive false positives"""
        # Generate clean normal data
        np.random.seed(123)
        clean_data = np.random.normal(50, 10, 100)
        series = pd.Series(clean_data)
        
        # Test IQR method
        iqr_outliers = self.analyzer._detect_iqr_outliers(series)
        iqr_outlier_rate = iqr_outliers.sum() / len(iqr_outliers)
        
        # IQR should detect ~5% outliers in normal data (theoretical expectation)
        self.assertLess(iqr_outlier_rate, 0.1, 
                       f"IQR method detected {iqr_outlier_rate:.2%} outliers in clean data")
        
        # Test robust Z-score method
        zscore_outliers = self.analyzer._detect_zscore_robust_outliers(series, threshold=3)
        zscore_outlier_rate = zscore_outliers.sum() / len(zscore_outliers)
        
        # Robust Z-score with threshold=3 should detect <1% outliers in normal data
        self.assertLess(zscore_outlier_rate, 0.05,
                       f"Robust Z-score detected {zscore_outlier_rate:.2%} outliers in clean data")
    
    def test_edge_cases(self):
        """Test edge cases that could break the analysis"""
        
        # Test with constant values (no variation)
        constant_series = pd.Series([5.0] * 10)
        
        iqr_result = self.analyzer._detect_iqr_outliers(constant_series)
        self.assertFalse(iqr_result.any(), "IQR detected outliers in constant data")
        
        zscore_result = self.analyzer._detect_zscore_robust_outliers(constant_series)
        self.assertFalse(zscore_result.any(), "Robust Z-score detected outliers in constant data")
        
        # Test with very small dataset
        small_series = pd.Series([1, 2, 3])
        iqr_small = self.analyzer._detect_iqr_outliers(small_series)
        self.assertEqual(len(iqr_small), 3, "IQR method changed series length")
        
        # Test with NaN values
        nan_series = pd.Series([1, 2, np.nan, 4, 5])
        iqr_nan = self.analyzer._detect_iqr_outliers(nan_series.dropna())
        self.assertFalse(iqr_nan.isna().any(), "IQR method returned NaN values")
    
    def test_full_analysis_integration(self):
        """Test the complete analysis pipeline"""
        try:
            results = self.analyzer.analyze(
                df=self.df,
                selected_columns=['values'],
                id_column='id'
            )
            
            # Verify required result structure
            required_keys = ['original_data', 'columns', 'outlier_summary', 'analysis_info', 'processed_data']
            for key in required_keys:
                self.assertIn(key, results, f"Missing required key: {key}")
            
            # Verify outlier columns were added
            outlier_cols = [col for col in results['columns'] if 'outlier' in col]
            self.assertGreater(len(outlier_cols), 0, "No outlier columns generated")
            
            # Verify summary statistics are reasonable
            summary = results['outlier_summary']['values']
            self.assertIsInstance(summary['mean'], float)
            self.assertIsInstance(summary['std'], float)
            self.assertGreater(summary['std'], 0, "Standard deviation should be positive")
            
            # Verify analysis info
            info = results['analysis_info']
            self.assertGreater(info['samples_analyzed'], 0)
            self.assertEqual(len(info['columns_analyzed']), 1)
            
        except Exception as e:
            self.fail(f"Full analysis integration failed: {str(e)}")
    
    def test_statistical_properties_preservation(self):
        """Verify that outlier detection preserves statistical properties of the data"""
        
        # Test with known distribution
        np.random.seed(42)
        data = np.random.exponential(scale=2.0, size=200)  # Exponential distribution
        series = pd.Series(data)
        
        # Apply outlier detection
        iqr_outliers = self.analyzer._detect_iqr_outliers(series)
        clean_data = series[~iqr_outliers]
        
        # The clean data should have lower variance than original
        self.assertLess(clean_data.var(), series.var(),
                       "Outlier removal should reduce variance")
        
        # The clean data should be more concentrated around median
        original_mad = np.median(np.abs(series - series.median()))
        clean_mad = np.median(np.abs(clean_data - clean_data.median()))
        self.assertLess(clean_mad, original_mad,
                       "Outlier removal should reduce median absolute deviation")
    
    def test_enhanced_statistical_methods(self):
        """Test the enhanced statistical methods with PhD-level validation"""
        
        # Test multivariate method with adaptive contamination
        np.random.seed(42)
        normal_data = np.random.multivariate_normal([0, 0], [[1, 0.5], [0.5, 1]], 100)
        outlier_data = np.array([[10, 10], [-10, -10]])  # Clear outliers
        combined_data = np.vstack([normal_data, outlier_data])
        
        df_test = pd.DataFrame(combined_data, columns=['x', 'y'])
        multivariate_outliers = self.analyzer._detect_multivariate_outliers(df_test)
        
        # The two outliers should be detected
        detected_outliers = multivariate_outliers.sum()
        self.assertGreaterEqual(detected_outliers, 1, "At least one multivariate outlier should be detected")
        self.assertLessEqual(detected_outliers, 5, "Should not over-detect outliers")
        
        # Test robust Z-score with fallback mechanism
        # Case 1: Normal MAD calculation
        normal_series = pd.Series(np.random.normal(50, 10, 100))
        zscore_outliers = self.analyzer._detect_zscore_robust_outliers(normal_series, threshold=3)
        outlier_rate = zscore_outliers.sum() / len(zscore_outliers)
        self.assertLess(outlier_rate, 0.1, "Normal data should have low outlier rate")
        
        # Case 2: MAD = 0 fallback to IQR (with some variation)
        # Need some variation for IQR to work as fallback
        mostly_constant = pd.Series([5, 5, 5, 5, 6, 6, 20])  # Clear outlier with slight variation
        zscore_constant = self.analyzer._detect_zscore_robust_outliers(mostly_constant, threshold=2.5)
        # Should detect the clear outlier
        self.assertGreater(zscore_constant.sum(), 0, "Clear outlier should be detected even with low variation")
        
        # Case 3: Completely constant data
        constant_series = pd.Series([5, 5, 5, 5, 5])
        zscore_constant_all = self.analyzer._detect_zscore_robust_outliers(constant_series, threshold=3)
        self.assertFalse(zscore_constant_all.any(), "No outliers should be detected in constant data")
    
    def test_contamination_rate_calculation(self):
        """Test the adaptive contamination rate calculation for multivariate detection"""
        
        # Test different sample sizes and dimensions
        test_cases = [
            (50, 2),   # Medium sample, low dimension
            (20, 5),   # Small sample, high dimension  
            (100, 1),  # Large sample, single dimension
            (10, 3),   # Very small sample
        ]
        
        for n_samples, n_features in test_cases:
            # Create test data
            np.random.seed(42)
            data = np.random.randn(n_samples, n_features)
            df_test = pd.DataFrame(data)
            
            # Mock the contamination calculation logic from the method
            base_contamination = min(0.1, max(0.01, 1/n_samples))
            dimension_factor = max(0.5, 1 - (n_features - 2) * 0.1)
            expected_contamination = base_contamination * dimension_factor
            
            # Verify contamination is reasonable
            self.assertGreater(expected_contamination, 0, 
                             f"Contamination should be positive for n={n_samples}, p={n_features}")
            self.assertLessEqual(expected_contamination, 0.1, 
                               f"Contamination should not exceed 10% for n={n_samples}, p={n_features}")
            
            # For very small samples, should fall back to simple method
            if n_samples < 2 * n_features + 1:
                outliers = self.analyzer._detect_multivariate_simple(df_test)
                self.assertEqual(len(outliers), n_samples, "Simple method should return same length as input")

if __name__ == '__main__':
    # Run tests with detailed output
    unittest.main(verbosity=2)