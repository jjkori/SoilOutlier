import pandas as pd
import numpy as np
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.covariance import EllipticEnvelope
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
import json
import logging

class OutlierAnalyzer:
    def __init__(self):
        self.outlier_methods = {
            'iqr': self._detect_iqr_outliers,
            'zscore_robust': self._detect_zscore_robust_outliers,
            'multivariate': self._detect_multivariate_outliers
        }
    
    def analyze(self, df, selected_columns, id_column=''):
        """
        Main analysis function that detects outliers using multiple methods
        """
        results = {
            'original_data': df.to_dict('records'),
            'columns': df.columns.tolist(),
            'outlier_summary': {},
            'analysis_info': {}
        }
        
        # Convert selected columns to numeric, handling different decimal separators
        numeric_columns = []
        for col in selected_columns:
            if col in df.columns:
                try:
                    # First, try to convert strings with comma decimal separator to dot
                    df[col] = df[col].astype(str).str.replace(',', '.', regex=False)
                    # Remove any non-numeric characters except dots and minus signs
                    df[col] = df[col].str.replace(r'[^\d\.\-]', '', regex=True)
                    # Convert to numeric
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    
                    # Check if we have any valid numeric values
                    if not df[col].isna().all() and df[col].notna().sum() > 0:
                        numeric_columns.append(col)
                        logging.debug(f"Successfully converted column '{col}' to numeric. Valid values: {df[col].notna().sum()}")
                    else:
                        logging.warning(f"Column '{col}' has no valid numeric values after conversion")
                except Exception as e:
                    logging.warning(f"Failed to convert column '{col}' to numeric: {str(e)}")
                    continue
        
        if not numeric_columns:
            raise ValueError("No numeric columns found for analysis. Please ensure selected columns contain numeric data.")
        
        # Create working dataframe with numeric columns
        df_numeric = df[numeric_columns].copy()
        
        # Remove rows with any NaN values
        df_clean = df_numeric.dropna()
        
        if len(df_clean) < 5:
            raise ValueError("Insufficient data points for analysis (minimum 5 required)")
        
        results['analysis_info'] = {
            'total_samples': len(df),
            'samples_analyzed': len(df_clean),
            'columns_analyzed': numeric_columns,
            'samples_excluded_nan': len(df) - len(df_clean)
        }
        
        # Initialize outlier tracking
        outlier_results = pd.DataFrame(index=df_clean.index)
        
        # 1. Univariate outlier detection - IQR method
        for col in numeric_columns:
            outlier_results[f'{col}_outlier_iqr'] = self._detect_iqr_outliers(df_clean[col])
        
        # 2. Univariate outlier detection - Robust Z-score
        for col in numeric_columns:
            outlier_results[f'{col}_outlier_zscore'] = self._detect_zscore_robust_outliers(df_clean[col])
        
        # 3. Multivariate outlier detection
        if len(numeric_columns) > 1:
            multivariate_outliers = self._detect_multivariate_outliers(df_clean[numeric_columns])
            outlier_results['multivariate_outlier'] = multivariate_outliers
        
        # Combine results with original data
        df_results = df.copy()
        
        # Add outlier columns to results
        for col in outlier_results.columns:
            df_results[col] = False  # Initialize with False
            df_results.loc[outlier_results.index, col] = outlier_results[col]
        
        # Add summary columns
        iqr_cols = [col for col in outlier_results.columns if 'iqr' in col]
        zscore_cols = [col for col in outlier_results.columns if 'zscore' in col]
        
        # Create a series for any_univariate_outlier
        if iqr_cols or zscore_cols:
            any_univariate = outlier_results[iqr_cols + zscore_cols].any(axis=1)
            df_results['any_univariate_outlier'] = False
            df_results.loc[any_univariate.index, 'any_univariate_outlier'] = any_univariate
        else:
            df_results['any_univariate_outlier'] = False
        
        if 'multivariate_outlier' in outlier_results.columns:
            df_results['any_outlier'] = (
                df_results['any_univariate_outlier'] | 
                df_results['multivariate_outlier']
            )
        else:
            df_results['any_outlier'] = df_results['any_univariate_outlier']
        
        # Generate summary statistics
        outlier_summary = {}
        for col in numeric_columns:
            col_data = df_clean[col]
            outlier_summary[col] = {
                'mean': float(col_data.mean()),
                'median': float(col_data.median()),
                'std': float(col_data.std()),
                'mad': float(np.median(np.abs(col_data - col_data.median()))),
                'q25': float(col_data.quantile(0.25)),
                'q75': float(col_data.quantile(0.75)),
                'iqr_outliers': int(outlier_results[f'{col}_outlier_iqr'].sum()),
                'zscore_outliers': int(outlier_results[f'{col}_outlier_zscore'].sum())
            }
        
        if 'multivariate_outlier' in outlier_results.columns:
            outlier_summary['multivariate'] = {
                'total_outliers': int(outlier_results['multivariate_outlier'].sum())
            }
        
        results.update({
            'processed_data': df_results.to_dict('records'),
            'columns': df_results.columns.tolist(),
            'outlier_summary': outlier_summary
        })
        
        return results
    
    def _detect_iqr_outliers(self, series):
        """Detect outliers using Interquartile Range method"""
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        return (series < lower_bound) | (series > upper_bound)
    
    def _detect_zscore_robust_outliers(self, series, threshold=3):
        """
        Detect outliers using modified Z-score based on median and MAD.
        
        This method uses the Median Absolute Deviation (MAD) as a robust 
        measure of scale, making it less sensitive to outliers than the
        standard deviation.
        
        Statistical basis:
        - Uses median instead of mean (robust to outliers)
        - Uses MAD instead of standard deviation (robust to outliers) 
        - The constant 0.6745 makes MAD comparable to standard deviation
          for normally distributed data (0.6745 ≈ Φ^(-1)(0.75))
        - Threshold of 3.5 is often recommended for modified Z-score
        
        Reference: Iglewicz & Hoaglin (1993) - "How to Detect and Handle Outliers"
        """
        median = series.median()
        mad = np.median(np.abs(series - median))
        
        # Handle case where MAD = 0 (all values are identical)
        if mad == 0:
            # Use alternative robust scale estimator
            q75, q25 = series.quantile([0.75, 0.25])
            iqr = q75 - q25
            if iqr == 0:
                # Data has no variation, no outliers possible
                return pd.Series(False, index=series.index)
            else:
                # Use IQR as scale estimator: IQR ≈ 1.35*σ for normal data
                robust_scale = iqr / 1.35
                modified_z_scores = (series - median) / robust_scale
        else:
            # Standard MAD-based modified Z-score
            # 0.6745 is the 0.75 quantile of standard normal distribution
            modified_z_scores = 0.6745 * (series - median) / mad
        
        # For soil data, threshold of 3.5 is often more appropriate than 3.0
        # to account for natural variability in soil properties
        effective_threshold = max(threshold, 3.0)  # Minimum threshold for robustness
        
        return np.abs(modified_z_scores) > effective_threshold
    
    def _detect_multivariate_outliers(self, df_numeric):
        """
        Detect multivariate outliers using robust covariance estimation.
        
        Uses Minimum Covariance Determinant (MCD) estimator via EllipticEnvelope
        for robust multivariate outlier detection. This method is more robust
        to outliers than classical Mahalanobis distance.
        
        Statistical basis:
        - Assumes multivariate normality (or elliptical distribution)
        - Uses robust estimates of location and scatter
        - Less sensitive to masking and swamping effects
        """
        try:
            # Adaptive contamination rate based on sample size and dimensionality
            n_samples, n_features = df_numeric.shape
            
            # Rousseeuw & Van Driessen (1999) recommendation for contamination rate
            # More conservative for small samples and high dimensions
            base_contamination = min(0.1, max(0.01, 1/n_samples))
            
            # Adjust for dimensionality - higher dimensions need lower contamination
            dimension_factor = max(0.5, 1 - (n_features - 2) * 0.1)
            contamination = base_contamination * dimension_factor
            
            # Ensure minimum sample size for reliable estimation
            if n_samples < 2 * n_features + 1:
                logging.warning(f"Sample size ({n_samples}) too small for reliable multivariate outlier detection with {n_features} features")
                return self._detect_multivariate_simple(df_numeric)
            
            detector = EllipticEnvelope(
                contamination=contamination, 
                random_state=42,
                support_fraction=min(0.8, (n_samples - n_features + 1) / n_samples)
            )
            outlier_labels = detector.fit_predict(df_numeric)
            
            logging.debug(f"Multivariate outlier detection: contamination={contamination:.3f}, "
                        f"detected {sum(outlier_labels == -1)} outliers from {n_samples} samples")
            
            return pd.Series(outlier_labels == -1, index=df_numeric.index)
            
        except Exception as e:
            logging.warning(f"Robust multivariate detection failed: {str(e)}, falling back to PCA method")
            return self._detect_multivariate_simple(df_numeric)
    
    def _detect_multivariate_simple(self, df_numeric):
        """Simple multivariate outlier detection using PCA"""
        try:
            scaler = StandardScaler()
            scaled_data = scaler.fit_transform(df_numeric)
            
            # Use PCA to reduce dimensionality if needed
            n_components = min(3, df_numeric.shape[1])
            pca = PCA(n_components=n_components)
            pca_data = pca.fit_transform(scaled_data)
            
            # Calculate distances from center
            center = np.mean(pca_data, axis=0)
            distances = np.sqrt(np.sum((pca_data - center) ** 2, axis=1))
            
            # Use 95th percentile as threshold
            threshold = np.percentile(distances, 95)
            return pd.Series(distances > threshold, index=df_numeric.index)
        except Exception:
            # If all else fails, return no outliers
            return pd.Series(False, index=df_numeric.index)
    
    def generate_plots(self, df, selected_columns):
        """Generate visualization plots for the data"""
        plots = {}
        
        # Filter to numeric columns
        numeric_columns = []
        for col in selected_columns:
            if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                numeric_columns.append(col)
        
        if not numeric_columns:
            return {'error': 'No numeric columns available for plotting'}
        
        df_clean = df[numeric_columns].dropna()
        
        # 1. Box plots for each variable
        box_plots = []
        for col in numeric_columns:
            fig = go.Figure()
            fig.add_trace(go.Box(
                y=df_clean[col],
                name=col,
                boxpoints='outliers',
                jitter=0.3,
                pointpos=-1.8
            ))
            fig.update_layout(
                title=f'Distribución de {col}',
                yaxis_title=col,
                height=400,
                autosize=True,
                margin=dict(l=60, r=30, t=60, b=60)
            )
            box_plots.append({
                'id': f'box_{col}',
                'title': f'Box Plot - {col}',
                'data': json.loads(json.dumps(fig, cls=PlotlyJSONEncoder))
            })
        
        plots['boxplots'] = box_plots
        
        # 2. Histograms
        hist_plots = []
        for col in numeric_columns:
            fig = go.Figure()
            fig.add_trace(go.Histogram(
                x=df_clean[col],
                name=col,
                opacity=0.7,
                nbinsx=min(30, len(df_clean) // 3)
            ))
            fig.update_layout(
                title=f'Histograma de {col}',
                xaxis_title=col,
                yaxis_title='Frecuencia',
                height=400,
                autosize=True,
                margin=dict(l=60, r=30, t=60, b=60)
            )
            hist_plots.append({
                'id': f'hist_{col}',
                'title': f'Histograma - {col}',
                'data': json.loads(json.dumps(fig, cls=PlotlyJSONEncoder))
            })
        
        plots['histograms'] = hist_plots
        
        # 3. Scatter plot matrix (if multiple variables)
        if len(numeric_columns) >= 2:
            scatter_plots = []
            for i, col1 in enumerate(numeric_columns):
                for j, col2 in enumerate(numeric_columns[i+1:], i+1):
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=df_clean[col1],
                        y=df_clean[col2],
                        mode='markers',
                        name='Datos',
                        marker=dict(size=8, opacity=0.6)
                    ))
                    fig.update_layout(
                        title=f'{col1} vs {col2}',
                        xaxis_title=col1,
                        yaxis_title=col2,
                        height=400,
                        autosize=True,
                        margin=dict(l=60, r=30, t=60, b=60)
                    )
                    scatter_plots.append({
                        'id': f'scatter_{col1}_{col2}',
                        'title': f'Dispersión - {col1} vs {col2}',
                        'data': json.loads(json.dumps(fig, cls=PlotlyJSONEncoder))
                    })
            
            plots['scatterplots'] = scatter_plots
        
        # 4. PCA Biplot (if multiple variables and multivariate outliers exist)
        if len(numeric_columns) >= 2 and 'multivariate_outlier' in df.columns:
            try:
                biplot_data = self._generate_biplot(df_clean, numeric_columns, df)
                if biplot_data:
                    plots['biplot'] = biplot_data
            except Exception as e:
                logging.warning(f"Failed to generate biplot: {str(e)}")
        
        return plots
    
    def _generate_biplot(self, df_clean, numeric_columns, df_full):
        """
        Generate PCA biplot showing multivariate outliers.
        
        A biplot displays both the observations (scores) and variables (loadings)
        in the same plot, allowing visualization of multivariate relationships
        and identification of outliers in principal component space.
        """
        try:
            # Standardize the data
            scaler = StandardScaler()
            scaled_data = scaler.fit_transform(df_clean[numeric_columns])
            
            # Perform PCA with 2 components for visualization
            pca = PCA(n_components=2)
            pca_scores = pca.fit_transform(scaled_data)
            
            # Get loadings (eigenvectors)
            loadings = pca.components_.T * np.sqrt(pca.explained_variance_)
            
            # Map multivariate outliers to clean data indices
            outlier_mask = np.zeros(len(df_clean), dtype=bool)
            if 'multivariate_outlier' in df_full.columns:
                # Find corresponding indices in cleaned data
                for i, (clean_idx, full_idx) in enumerate(zip(df_clean.index, df_full.index)):
                    if clean_idx in df_full.index:
                        outlier_mask[i] = df_full.loc[clean_idx, 'multivariate_outlier']
            
            # Create the biplot
            fig = go.Figure()
            
            # Add observations (scores)
            # Normal points
            normal_points = ~outlier_mask
            fig.add_trace(go.Scatter(
                x=pca_scores[normal_points, 0],
                y=pca_scores[normal_points, 1],
                mode='markers',
                name='Observaciones normales',
                marker=dict(
                    size=8,
                    color='lightblue',
                    opacity=0.6,
                    line=dict(width=1, color='darkblue')
                ),
                hovertemplate='<b>Muestra</b><br>' +
                             'PC1: %{x:.2f}<br>' +
                             'PC2: %{y:.2f}<br>' +
                             '<extra></extra>'
            ))
            
            # Outlier points
            outlier_points = outlier_mask
            if np.any(outlier_points):
                fig.add_trace(go.Scatter(
                    x=pca_scores[outlier_points, 0],
                    y=pca_scores[outlier_points, 1],
                    mode='markers',
                    name='Outliers multivariados',
                    marker=dict(
                        size=12,
                        color='red',
                        opacity=0.8,
                        symbol='diamond',
                        line=dict(width=2, color='darkred')
                    ),
                    hovertemplate='<b>Outlier</b><br>' +
                                 'PC1: %{x:.2f}<br>' +
                                 'PC2: %{y:.2f}<br>' +
                                 '<extra></extra>'
                ))
            
            # Add loading vectors (variables)
            loading_scale = 3  # Scale factor for visibility
            for i, variable in enumerate(numeric_columns):
                # Vector from origin to loading
                fig.add_annotation(
                    x=0, y=0,
                    ax=loadings[i, 0] * loading_scale,
                    ay=loadings[i, 1] * loading_scale,
                    xref='x', yref='y',
                    axref='x', ayref='y',
                    arrowhead=2,
                    arrowsize=1,
                    arrowwidth=2,
                    arrowcolor='green',
                    opacity=0.7
                )
                
                # Variable label
                fig.add_annotation(
                    x=loadings[i, 0] * loading_scale * 1.1,
                    y=loadings[i, 1] * loading_scale * 1.1,
                    text=variable,
                    showarrow=False,
                    font=dict(size=10, color='green'),
                    bgcolor='rgba(255,255,255,0.8)',
                    bordercolor='green',
                    borderwidth=1
                )
            
            # Update layout
            fig.update_layout(
                title=f'Biplot PCA - Outliers Multivariados<br>' +
                      f'<span style="font-size:12px">PC1: {pca.explained_variance_ratio_[0]:.1%} varianza, ' +
                      f'PC2: {pca.explained_variance_ratio_[1]:.1%} varianza</span>',
                xaxis_title=f'Primera Componente Principal ({pca.explained_variance_ratio_[0]:.1%})',
                yaxis_title=f'Segunda Componente Principal ({pca.explained_variance_ratio_[1]:.1%})',
                height=600,
                autosize=True,
                showlegend=True,
                hovermode='closest',
                margin=dict(l=80, r=50, t=100, b=80)
            )
            
            # Add axis lines
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
            
            return {
                'id': 'biplot_pca',
                'title': 'Biplot PCA - Análisis Multivariado',
                'data': json.loads(json.dumps(fig, cls=PlotlyJSONEncoder)),
                'description': f'Biplot mostrando las dos primeras componentes principales que explican '
                             f'{pca.explained_variance_ratio_[0] + pca.explained_variance_ratio_[1]:.1%} de la varianza total. '
                             f'Los vectores verdes muestran la contribución de cada variable.'
            }
            
        except Exception as e:
            logging.error(f"Error generating biplot: {str(e)}")
            return None
