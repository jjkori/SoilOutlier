import os
import pandas as pd
import numpy as np
from flask import render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import json
from io import BytesIO
from app import app
from outlier_analysis import OutlierAnalyzer

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Read the file
            try:
                if filename.endswith('.csv'):
                    df = pd.read_csv(filepath)
                else:
                    df = pd.read_excel(filepath)
                
                # Convert DataFrame to JSON format for frontend
                data = {
                    'columns': df.columns.tolist(),
                    'data': df.values.tolist(),
                    'shape': df.shape
                }
                
                # Clean up uploaded file
                os.remove(filepath)
                
                return jsonify(data)
            
            except Exception as e:
                if os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({'error': f'Error reading file: {str(e)}'}), 400
        
        return jsonify({'error': 'Invalid file type'}), 400
    
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@app.route('/api/analyze', methods=['POST'])
def analyze_outliers():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Extract data from request
        table_data = data.get('data', [])
        columns = data.get('columns', [])
        selected_columns = data.get('selectedColumns', [])
        id_column = data.get('idColumn', '')
        
        app.logger.debug(f"Received data - Rows: {len(table_data)}, Columns: {columns}")
        app.logger.debug(f"Selected columns: {selected_columns}")
        
        if not table_data or not columns:
            return jsonify({'error': 'No data provided'}), 400
        
        if not selected_columns:
            return jsonify({'error': 'No columns selected for analysis'}), 400
        
        # Create DataFrame
        df = pd.DataFrame(table_data, columns=columns)
        
        # Initialize analyzer
        analyzer = OutlierAnalyzer()
        
        # Perform analysis
        results = analyzer.analyze(df, selected_columns, id_column)
        
        return jsonify(results)
    
    except Exception as e:
        app.logger.error(f"Analysis error: {str(e)}")
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

@app.route('/api/export', methods=['POST'])
def export_results():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Recreate DataFrame with results
        df_results = pd.DataFrame(data.get('data', []), columns=data.get('columns', []))
        
        # Create Excel file in memory
        output = BytesIO()
        try:
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df_results.to_excel(writer, sheet_name='Soil_Outlier_Analysis', index=False)
        except Exception:
            # Fallback: create temporary file and send that
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                df_results.to_excel(tmp.name, engine='openpyxl', sheet_name='Soil_Outlier_Analysis', index=False)
                with open(tmp.name, 'rb') as f:
                    output = BytesIO(f.read())
                os.unlink(tmp.name)
        
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='soil_outlier_results.xlsx'
        )
    
    except Exception as e:
        return jsonify({'error': f'Export failed: {str(e)}'}), 500

@app.route('/api/visualizations', methods=['POST'])
def generate_visualizations():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        table_data = data.get('data', [])
        columns = data.get('columns', [])
        selected_columns = data.get('selectedColumns', [])
        
        if not table_data or not selected_columns:
            return jsonify({'error': 'No data provided'}), 400
        
        # Create DataFrame
        df = pd.DataFrame(table_data, columns=columns)
        
        # Initialize analyzer
        analyzer = OutlierAnalyzer()
        
        # Generate visualizations
        plots = analyzer.generate_plots(df, selected_columns)
        
        return jsonify(plots)
    
    except Exception as e:
        app.logger.error(f"Visualization error: {str(e)}")
        return jsonify({'error': f'Visualization failed: {str(e)}'}), 500
