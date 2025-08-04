# Overview

SoilOut is a web-based application for detecting outliers in soil analysis data. The application provides an Excel-like interface where users can upload CSV or Excel files containing soil sample data, select specific columns for analysis, and identify statistical outliers using multiple detection methods. The system is designed specifically for soil scientists and researchers who need to identify anomalous measurements in datasets containing variables like organic carbon, bulk density, gravel percentage, and carbon stock.

## Recent Changes (August 2025)
- ✓ Fixed visualization layout issues - charts now display properly without being cut off
- ✓ Resolved file upload functionality - CSV and Excel files now load correctly
- ✓ Fixed NaN value handling in JSON responses from backend
- ✓ Improved responsive design for better mobile and desktop experience
- ✓ Enhanced error handling and debugging capabilities
- ✓ Cleaned interface - removed sample data for cleaner user experience

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
The application uses a traditional server-rendered web interface with modern JavaScript enhancements:
- **Template Engine**: Flask's Jinja2 templating for server-side HTML rendering
- **UI Framework**: Bootstrap 5 for responsive design and component styling
- **Visualization Library**: Plotly.js for interactive charts and graphs
- **JavaScript Architecture**: Single-page application behavior with vanilla JavaScript classes
- **File Handling**: Drag-and-drop interface with client-side file validation

## Backend Architecture
The backend follows a Flask microframework pattern with modular design:
- **Web Framework**: Flask with CORS enabled for API endpoints
- **Route Organization**: Separate routes module to avoid circular imports
- **File Processing**: Werkzeug utilities for secure file handling
- **Data Processing**: Pandas for DataFrame operations and NumPy for numerical computations
- **Statistical Analysis**: Custom OutlierAnalyzer class using scipy and scikit-learn

## Data Processing Pipeline
The outlier detection system implements multiple statistical methods with rigorous validation:
- **Univariate Methods**: 
  - IQR (Interquartile Range) with 1.5×IQR bounds
  - Modified Z-score using Median Absolute Deviation (MAD) with 0.6745 normalization constant
  - Fallback mechanisms for edge cases (MAD=0, constant data)
- **Multivariate Methods**: 
  - Minimum Covariance Determinant (MCD) via EllipticEnvelope
  - Adaptive contamination rates based on sample size and dimensionality
  - PCA-based fallback for small samples or numerical issues
- **Data Cleaning**: Automatic decimal separator conversion (comma to dot)
- **Statistical Validation**: Comprehensive unit test suite verifying correctness
- **Domain Adaptation**: Conservative thresholds for soil science applications

## Security and File Management
- **File Upload Restrictions**: Whitelist of allowed file extensions (.csv, .xlsx, .xls)
- **Secure Filename Handling**: Werkzeug's secure_filename function
- **Temporary File Management**: Automatic cleanup of uploaded files after processing
- **Size Limits**: 16MB maximum file size restriction
- **Session Security**: Configurable secret key for session management

## API Design
RESTful API endpoints for data operations:
- **POST /api/upload**: File upload and initial data processing
- **Stateless Processing**: Each request is self-contained without server-side session storage
- **JSON Responses**: Structured error handling and data serialization

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web application framework and routing
- **Flask-CORS**: Cross-origin resource sharing for API endpoints
- **Werkzeug**: WSGI utilities and security helpers

## Data Science Stack
- **Pandas**: DataFrame operations and file I/O (CSV/Excel reading)
- **NumPy**: Numerical computations and array operations
- **SciPy**: Statistical functions and robust statistical methods
- **Scikit-learn**: Machine learning algorithms (PCA, StandardScaler, EllipticEnvelope)

## Visualization and Frontend
- **Plotly**: Interactive plotting library for statistical visualizations
- **Bootstrap 5**: CSS framework for responsive UI components
- **Font Awesome**: Icon library for UI elements

## File Format Support
- **CSV Processing**: Native pandas CSV reader
- **Excel Processing**: pandas Excel reader (requires openpyxl or xlrd)

## Development and Deployment
- **Python Standard Library**: os, logging, json, io modules
- **WSGI Deployment**: ProxyFix middleware for reverse proxy compatibility