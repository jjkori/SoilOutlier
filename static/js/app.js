class SoilOutApp {
    constructor() {
        this.data = [];
        this.columns = [];
        this.selectedColumns = [];
        this.idColumn = '';
        this.analysisResults = null;
        
        this.initializeEventListeners();
        this.initializeTable();
    }
    
    initializeEventListeners() {
        // File upload
        document.getElementById('fileInput').addEventListener('change', (e) => {
            this.handleFileUpload(e.target.files[0]);
        });
        
        // Drag and drop
        const uploadArea = document.getElementById('uploadArea');
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            this.handleFileUpload(e.dataTransfer.files[0]);
        });
        
        uploadArea.addEventListener('click', () => {
            document.getElementById('fileInput').click();
        });
        
        // Analysis buttons
        document.getElementById('analyzeBtn').addEventListener('click', () => {
            this.performAnalysis();
        });
        
        document.getElementById('visualizeBtn').addEventListener('click', () => {
            this.generateVisualizations();
        });
        
        document.getElementById('exportBtn').addEventListener('click', () => {
            this.exportResults();
        });
        
        document.getElementById('addRowBtn').addEventListener('click', () => {
            this.addRow();
        });
        
        document.getElementById('pasteDataBtn').addEventListener('click', () => {
            this.showPasteDialog();
        });
    }
    
    initializeTable() {
        // Create initial empty table
        this.createEmptyTable();
    }
    
    createEmptyTable() {
        // Initialize with empty data - user needs to upload their own data
        this.columns = [];
        this.data = [];
        
        // Don't render table or show data section until user uploads data
        // Keep the section hidden until data is loaded
        document.getElementById('dataSection').style.display = 'none';
        
        // Show a message in the upload area encouraging data upload
        this.showUploadPrompt();
    }
    
    showUploadPrompt() {
        const uploadArea = document.getElementById('uploadArea');
        if (uploadArea && this.data.length === 0) {
            // Add a subtle hint that data needs to be uploaded
            const hint = uploadArea.querySelector('.upload-hint');
            if (!hint) {
                const hintElement = document.createElement('div');
                hintElement.className = 'upload-hint';
                hintElement.innerHTML = '<small class="text-muted"><i class="fas fa-info-circle"></i> Para comenzar el análisis, cargue sus datos de suelo</small>';
                uploadArea.appendChild(hintElement);
            }
        }
    }
    
    async handleFileUpload(file) {
        if (!file) {
            console.log('No file provided');
            return;
        }
        
        console.log('Starting file upload:', file.name, file.type, file.size);
        this.showLoading('Cargando archivo...');
        
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            console.log('Sending file to server...');
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            console.log('Response status:', response.status);
            
            if (!response.ok) {
                const error = await response.json();
                console.error('Server error:', error);
                throw new Error(error.error || 'Error al cargar archivo');
            }
            
            const responseText = await response.text();
            console.log('Raw response:', responseText);
            
            const result = JSON.parse(responseText);
            console.log('Upload successful:', result);
            
            this.loadData(result);
            this.showSuccess(`Archivo cargado: ${result.shape[0]} filas, ${result.shape[1]} columnas`);
            
        } catch (error) {
            console.error('Upload failed:', error);
            this.showError('Error al cargar archivo: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    loadData(result) {
        console.log('Loading data:', result);
        
        this.columns = result.columns;
        this.data = result.data;
        
        console.log('Data loaded - columns:', this.columns.length, 'rows:', this.data.length);
        
        this.renderTable();
        this.updateColumnControls();
        
        // Show data section now that we have actual data
        document.getElementById('dataSection').style.display = 'block';
        
        // Remove the upload hint since we now have data
        const hint = document.querySelector('.upload-hint');
        if (hint) {
            hint.remove();
        }
        
        console.log('Data section should now be visible');
    }
    
    renderTable() {
        const container = document.getElementById('dataTable');
        const table = document.createElement('table');
        table.className = 'excel-table';
        
        // Create header
        const thead = document.createElement('thead');
        const headerRow = document.createElement('tr');
        
        this.columns.forEach(col => {
            const th = document.createElement('th');
            th.textContent = col;
            headerRow.appendChild(th);
        });
        
        thead.appendChild(headerRow);
        table.appendChild(thead);
        
        // Create body
        const tbody = document.createElement('tbody');
        
        this.data.forEach((row, rowIndex) => {
            const tr = document.createElement('tr');
            tr.dataset.rowIndex = rowIndex;
            
            row.forEach((cell, colIndex) => {
                const td = document.createElement('td');
                const input = document.createElement('input');
                input.type = 'text';
                input.value = cell || '';
                input.addEventListener('change', (e) => {
                    this.updateCell(rowIndex, colIndex, e.target.value);
                });
                
                td.appendChild(input);
                tr.appendChild(td);
            });
            
            tbody.appendChild(tr);
        });
        
        table.appendChild(tbody);
        container.innerHTML = '';
        container.appendChild(table);
        
        this.applyOutlierHighlighting();
    }
    
    updateCell(rowIndex, colIndex, value) {
        if (!this.data[rowIndex]) {
            this.data[rowIndex] = Array(this.columns.length).fill('');
        }
        this.data[rowIndex][colIndex] = value;
    }
    
    addRow() {
        const newRow = Array(this.columns.length).fill('');
        this.data.push(newRow);
        this.renderTable();
    }
    
    showPasteDialog() {
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content">
                <h3>Pegar Datos desde Excel</h3>
                <p>Pegue los datos copiados desde Excel (incluye encabezados):</p>
                <textarea id="pasteArea" rows="10" cols="50" placeholder="Pegue aquí los datos..."></textarea>
                <div class="modal-buttons">
                    <button class="btn btn-primary" onclick="app.processPastedData()">Procesar</button>
                    <button class="btn btn-secondary" onclick="app.closeModal()">Cancelar</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        document.getElementById('pasteArea').focus();
    }
    
    processPastedData() {
        const textarea = document.getElementById('pasteArea');
        const text = textarea.value.trim();
        
        if (!text) {
            this.showError('No hay datos para procesar');
            return;
        }
        
        try {
            const lines = text.split('\n');
            const headers = lines[0].split('\t');
            const data = lines.slice(1).map(line => line.split('\t'));
            
            this.columns = headers;
            this.data = data;
            this.renderTable();
            this.updateColumnControls();
            this.closeModal();
            
            // Show data section now that we have pasted data
            document.getElementById('dataSection').style.display = 'block';
            
            // Remove the upload hint since we now have data
            const hint = document.querySelector('.upload-hint');
            if (hint) {
                hint.remove();
            }
            
            this.showSuccess(`Datos cargados: ${data.length} filas, ${headers.length} columnas`);
            
        } catch (error) {
            this.showError('Error al procesar datos: ' + error.message);
        }
    }
    
    closeModal() {
        const modal = document.querySelector('.modal');
        if (modal) {
            modal.remove();
        }
    }
    
    updateColumnControls() {
        // Update column selection checkboxes
        const container = document.getElementById('columnSelection');
        container.innerHTML = '';
        
        this.columns.forEach(col => {
            const div = document.createElement('div');
            div.className = 'checkbox-item';
            
            const input = document.createElement('input');
            input.type = 'checkbox';
            input.id = `col_${col}`;
            input.value = col;
            input.addEventListener('change', () => {
                this.updateSelectedColumns();
            });
            
            const label = document.createElement('label');
            label.htmlFor = `col_${col}`;
            label.textContent = col;
            
            div.appendChild(input);
            div.appendChild(label);
            container.appendChild(div);
        });
        
        // Update ID column selector
        const idSelect = document.getElementById('idColumnSelect');
        idSelect.innerHTML = '<option value="">Seleccionar...</option>';
        
        this.columns.forEach(col => {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = col;
            idSelect.appendChild(option);
        });
        
        idSelect.addEventListener('change', (e) => {
            this.idColumn = e.target.value;
        });
    }
    
    updateSelectedColumns() {
        const checkboxes = document.querySelectorAll('#columnSelection input[type="checkbox"]:checked');
        this.selectedColumns = Array.from(checkboxes).map(cb => cb.value);
        
        console.log('Selected columns:', this.selectedColumns); // Debug log
        
        // Enable/disable analysis button
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = this.selectedColumns.length === 0;
            console.log('Analyze button disabled:', analyzeBtn.disabled); // Debug log
        }
    }
    
    async performAnalysis() {
        if (this.selectedColumns.length === 0) {
            this.showError('Seleccione al menos una columna para análisis');
            return;
        }
        
        this.showLoading('Analizando outliers...');
        
        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    data: this.data,
                    columns: this.columns,
                    selectedColumns: this.selectedColumns,
                    idColumn: this.idColumn
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Error en análisis');
            }
            
            this.analysisResults = await response.json();
            this.displayAnalysisResults();
            this.showSuccess('Análisis completado');
            
        } catch (error) {
            this.showError('Error en análisis: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    displayAnalysisResults() {
        if (!this.analysisResults) return;
        
        // Update data with results - ensure we maintain the correct structure
        const processedData = this.analysisResults.processed_data;
        const newColumns = this.analysisResults.columns;
        
        // Update data with correct column mapping
        this.data = processedData.map(row => 
            newColumns.map(col => row[col] !== undefined ? row[col] : '')
        );
        
        // Update columns with new outlier columns
        this.columns = newColumns;
        this.renderTable();
        
        // Show analysis summary
        this.displayAnalysisSummary();
        
        // Show results section
        document.getElementById('resultsSection').style.display = 'block';
        document.getElementById('exportBtn').disabled = false;
        document.getElementById('visualizeBtn').disabled = false;
    }
    
    displayAnalysisSummary() {
        const container = document.getElementById('analysisSummary');
        const summary = this.analysisResults.outlier_summary;
        const info = this.analysisResults.analysis_info;
        
        let html = `
            <div class="results-summary">
                <div class="summary-card">
                    <h4>Muestras Analizadas</h4>
                    <div class="value">${info.samples_analyzed}</div>
                    <small>de ${info.total_samples} totales</small>
                </div>
        `;
        
        // Add summary for each column
        this.selectedColumns.forEach(col => {
            if (summary[col]) {
                const colSummary = summary[col];
                html += `
                    <div class="summary-card">
                        <h4>${col}</h4>
                        <div class="value">${colSummary.iqr_outliers + colSummary.zscore_outliers}</div>
                        <small>outliers detectados</small>
                    </div>
                `;
            }
        });
        
        if (summary.multivariate) {
            html += `
                <div class="summary-card">
                    <h4>Outliers Multivariados</h4>
                    <div class="value">${summary.multivariate.total_outliers}</div>
                    <small>detectados</small>
                </div>
            `;
        }
        
        html += '</div>';
        
        // Add detailed explanation
        html += `
            <div class="analysis-explanation">
                <h5>Métodos Utilizados:</h5>
                <ul>
                    <li><strong>IQR (Rango Intercuartílico):</strong> Identifica valores fuera del rango Q1-1.5*IQR a Q3+1.5*IQR</li>
                    <li><strong>Z-Score Robusto:</strong> Usa mediana y desviación absoluta mediana para detectar outliers</li>
                    ${summary.multivariate ? '<li><strong>Análisis Multivariado:</strong> Detecta outliers considerando todas las variables simultáneamente</li>' : ''}
                </ul>
            </div>
        `;
        
        container.innerHTML = html;
    }
    
    applyOutlierHighlighting() {
        if (!this.analysisResults) return;
        
        const table = document.querySelector('.excel-table tbody');
        if (!table) return;
        
        const rows = table.querySelectorAll('tr');
        
        rows.forEach((row, rowIndex) => {
            const rowData = this.analysisResults.processed_data[rowIndex];
            if (!rowData) return;
            
            // Check for different types of outliers
            let hasOutlier = false;
            
            if (rowData.any_outlier) {
                row.classList.add('outlier-any');
                hasOutlier = true;
            } else if (rowData.multivariate_outlier) {
                row.classList.add('outlier-multivariate');
                hasOutlier = true;
            } else {
                // Check for individual column outliers
                this.selectedColumns.forEach(col => {
                    if (rowData[`${col}_outlier_iqr`]) {
                        row.classList.add('outlier-iqr');
                        hasOutlier = true;
                    } else if (rowData[`${col}_outlier_zscore`]) {
                        row.classList.add('outlier-zscore');
                        hasOutlier = true;
                    }
                });
            }
        });
    }
    
    async generateVisualizations() {
        if (this.selectedColumns.length === 0) {
            this.showError('Seleccione columnas para visualizar');
            return;
        }
        
        this.showLoading('Generando visualizaciones...');
        
        try {
            const response = await fetch('/api/visualizations', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    data: this.data,
                    columns: this.columns,
                    selectedColumns: this.selectedColumns
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Error generando visualizaciones');
            }
            
            const plots = await response.json();
            this.displayVisualizations(plots);
            this.showSuccess('Visualizaciones generadas');
            
        } catch (error) {
            this.showError('Error generando visualizaciones: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    displayVisualizations(plots) {
        const container = document.getElementById('visualizations');
        container.innerHTML = '';
        
        // Display box plots
        if (plots.boxplots) {
            const section = document.createElement('div');
            section.innerHTML = '<h4>Diagramas de Caja</h4>';
            const grid = document.createElement('div');
            grid.className = 'plot-grid';
            
            plots.boxplots.forEach(plot => {
                const plotDiv = document.createElement('div');
                plotDiv.className = 'plot-container';
                plotDiv.innerHTML = `<h5>${plot.title}</h5>`;
                
                const chartDiv = document.createElement('div');
                chartDiv.id = plot.id;
                chartDiv.style.width = '100%';
                chartDiv.style.height = '400px';
                
                plotDiv.appendChild(chartDiv);
                grid.appendChild(plotDiv);
            });
            
            section.appendChild(grid);
            container.appendChild(section);
            
            // Create plots after DOM elements are added
            plots.boxplots.forEach(plot => {
                const layout = {
                    ...plot.data.layout,
                    autosize: true,
                    responsive: true,
                    margin: { l: 60, r: 30, t: 60, b: 60 }
                };
                const config = {
                    responsive: true,
                    displayModeBar: false
                };
                Plotly.newPlot(plot.id, plot.data.data, layout, config);
            });
        }
        
        // Display histograms
        if (plots.histograms) {
            const section = document.createElement('div');
            section.innerHTML = '<h4>Histogramas</h4>';
            const grid = document.createElement('div');
            grid.className = 'plot-grid';
            
            plots.histograms.forEach(plot => {
                const plotDiv = document.createElement('div');
                plotDiv.className = 'plot-container';
                plotDiv.innerHTML = `<h5>${plot.title}</h5>`;
                
                const chartDiv = document.createElement('div');
                chartDiv.id = plot.id;
                chartDiv.style.width = '100%';
                chartDiv.style.height = '400px';
                
                plotDiv.appendChild(chartDiv);
                grid.appendChild(plotDiv);
            });
            
            section.appendChild(grid);
            container.appendChild(section);
            
            // Create plots after DOM elements are added
            plots.histograms.forEach(plot => {
                const layout = {
                    ...plot.data.layout,
                    autosize: true,
                    responsive: true,
                    margin: { l: 60, r: 30, t: 60, b: 60 }
                };
                const config = {
                    responsive: true,
                    displayModeBar: false
                };
                Plotly.newPlot(plot.id, plot.data.data, layout, config);
            });
        }
        
        // Display scatter plots
        if (plots.scatterplots) {
            const section = document.createElement('div');
            section.innerHTML = '<h4>Diagramas de Dispersión</h4>';
            const grid = document.createElement('div');
            grid.className = 'plot-grid';
            
            plots.scatterplots.forEach(plot => {
                const plotDiv = document.createElement('div');
                plotDiv.className = 'plot-container';
                plotDiv.innerHTML = `<h5>${plot.title}</h5>`;
                
                const chartDiv = document.createElement('div');
                chartDiv.id = plot.id;
                chartDiv.style.width = '100%';
                chartDiv.style.height = '400px';
                
                plotDiv.appendChild(chartDiv);
                grid.appendChild(plotDiv);
            });
            
            section.appendChild(grid);
            container.appendChild(section);
            
            // Create plots after DOM elements are added
            plots.scatterplots.forEach(plot => {
                const layout = {
                    ...plot.data.layout,
                    autosize: true,
                    responsive: true,
                    margin: { l: 60, r: 30, t: 60, b: 60 }
                };
                const config = {
                    responsive: true,
                    displayModeBar: false
                };
                Plotly.newPlot(plot.id, plot.data.data, layout, config);
            });
        }
        
        // Display PCA Biplot
        if (plots.biplot) {
            const section = document.createElement('div');
            section.innerHTML = `
                <h4>Biplot PCA - Análisis Multivariado</h4>
                <p class="biplot-description">${plots.biplot.description}</p>
            `;
            
            const plotDiv = document.createElement('div');
            plotDiv.className = 'plot-container biplot-container';
            plotDiv.innerHTML = `<h5>${plots.biplot.title}</h5>`;
            
            const chartDiv = document.createElement('div');
            chartDiv.id = plots.biplot.id;
            chartDiv.style.width = '100%';
            chartDiv.style.height = '600px';
            
            plotDiv.appendChild(chartDiv);
            section.appendChild(plotDiv);
            container.appendChild(section);
            
            // Create biplot after DOM element is added
            const layout = {
                ...plots.biplot.data.layout,
                autosize: true,
                responsive: true,
                margin: { l: 80, r: 50, t: 100, b: 80 }
            };
            const config = {
                responsive: true,
                displayModeBar: true,
                modeBarButtonsToRemove: ['pan2d', 'lasso2d', 'select2d']
            };
            Plotly.newPlot(plots.biplot.id, plots.biplot.data.data, layout, config);
        }
        
        document.getElementById('visualizationsSection').style.display = 'block';
        
        // Add resize listener to make charts responsive
        window.addEventListener('resize', this.resizeCharts.bind(this));
    }
    
    resizeCharts() {
        // Resize all plotly charts when window size changes
        const plotlyDivs = document.querySelectorAll('[id^="box_"], [id^="hist_"], [id^="scatter_"], [id^="biplot_"]');
        plotlyDivs.forEach(div => {
            if (div && div.layout) {
                Plotly.Plots.resize(div);
            }
        });
    }
    
    async exportResults() {
        if (!this.analysisResults) {
            this.showError('No hay resultados para exportar');
            return;
        }
        
        try {
            const response = await fetch('/api/export', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    data: this.analysisResults.processed_data,
                    columns: this.analysisResults.columns
                })
            });
            
            if (!response.ok) {
                throw new Error('Error al exportar');
            }
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'soil_outlier_results.xlsx';
            a.click();
            window.URL.revokeObjectURL(url);
            
            this.showSuccess('Archivo exportado exitosamente');
            
        } catch (error) {
            this.showError('Error al exportar: ' + error.message);
        }
    }
    
    showLoading(message = 'Cargando...') {
        let loader = document.getElementById('loader');
        if (!loader) {
            loader = document.createElement('div');
            loader.id = 'loader';
            loader.className = 'loading';
            document.body.appendChild(loader);
        }
        loader.textContent = message;
        loader.style.display = 'block';
    }
    
    hideLoading() {
        const loader = document.getElementById('loader');
        if (loader) {
            loader.style.display = 'none';
        }
    }
    
    showError(message) {
        this.showMessage(message, 'error');
    }
    
    showSuccess(message) {
        this.showMessage(message, 'success');
    }
    
    showMessage(message, type) {
        const messageDiv = document.createElement('div');
        messageDiv.className = type;
        messageDiv.textContent = message;
        
        document.body.appendChild(messageDiv);
        
        setTimeout(() => {
            messageDiv.remove();
        }, 5000);
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new SoilOutApp();
});

// Add modal styles
const modalStyles = `
.modal {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0,0,0,0.5);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 1000;
}

.modal-content {
    background: white;
    padding: 2rem;
    border-radius: 8px;
    max-width: 600px;
    width: 90%;
    max-height: 80%;
    overflow-y: auto;
}

.modal-content h3 {
    margin-top: 0;
    color: var(--primary-color);
}

.modal-content textarea {
    width: 100%;
    border: 1px solid var(--border-color);
    border-radius: 4px;
    padding: 0.5rem;
    font-family: monospace;
    font-size: 0.9rem;
}

.modal-buttons {
    margin-top: 1rem;
    text-align: right;
}
`;

// Add modal styles to document
const styleSheet = document.createElement('style');
styleSheet.textContent = modalStyles;
document.head.appendChild(styleSheet);
