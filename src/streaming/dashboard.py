"""
Real-time Dashboard Web Interface for eDNA Stream Processing
==========================================================

HTML/CSS/JavaScript frontend for monitoring real-time eDNA analysis streams.
Features live metrics, alerts, and sequence processing visualization.

This file provides a complete web dashboard that connects to the WebSocket server
provided by the RealTimeStreamProcessor.

Usage:
1. Start the real-time processor with dashboard enabled
2. Open this HTML file in a web browser
3. Monitor live eDNA analysis metrics and alerts

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

HTML_DASHBOARD = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Real-Time eDNA Stream Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: #ffffff;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            backdrop-filter: blur(10px);
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            background: linear-gradient(45deg, #00ffff, #0080ff);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }

        .status-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 30px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
        }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        .status-active {
            background: #00ff88;
        }

        .status-inactive {
            background: #ff4444;
        }

        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.6; }
            100% { opacity: 1; }
        }

        .dashboard-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 30px;
        }

        .metrics-panel, .alerts-panel {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .panel-title {
            font-size: 1.5em;
            margin-bottom: 20px;
            color: #00ffff;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .metric-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }

        .metric-card {
            background: rgba(255, 255, 255, 0.05);
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }

        .metric-value {
            font-size: 2.2em;
            font-weight: bold;
            color: #00ffff;
            margin-bottom: 5px;
        }

        .metric-label {
            font-size: 0.9em;
            opacity: 0.8;
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .progress-bar {
            width: 100%;
            height: 8px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 4px;
            margin: 10px 0;
            overflow: hidden;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #00ff88, #00ffff);
            transition: width 0.5s ease;
            border-radius: 4px;
        }

        .alerts-container {
            max-height: 400px;
            overflow-y: auto;
        }

        .alert-item {
            background: rgba(255, 255, 255, 0.05);
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            border-left: 4px solid;
            animation: slideIn 0.3s ease;
        }

        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateX(-20px);
            }
            to {
                opacity: 1;
                transform: translateX(0);
            }
        }

        .alert-novel-species {
            border-left-color: #00ff88;
        }

        .alert-contamination {
            border-left-color: #ff8800;
        }

        .alert-quality-failure {
            border-left-color: #ff4444;
        }

        .alert-header {
            display: flex;
            justify-content: between;
            align-items: center;
            margin-bottom: 8px;
        }

        .alert-type {
            font-weight: bold;
            text-transform: uppercase;
            font-size: 0.8em;
            letter-spacing: 1px;
        }

        .alert-confidence {
            font-size: 0.8em;
            opacity: 0.8;
        }

        .alert-description {
            font-size: 0.9em;
            line-height: 1.4;
        }

        .alert-time {
            font-size: 0.8em;
            opacity: 0.6;
            margin-top: 5px;
        }

        .chart-panel {
            grid-column: 1 / -1;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .chart-container {
            height: 300px;
            display: flex;
            align-items: end;
            justify-content: space-around;
            padding: 20px;
            background: rgba(0, 0, 0, 0.2);
            border-radius: 10px;
            gap: 5px;
        }

        .chart-bar {
            background: linear-gradient(to top, #0080ff, #00ffff);
            border-radius: 3px 3px 0 0;
            min-width: 8px;
            transition: height 0.5s ease;
            opacity: 0.8;
        }

        .chart-bar:hover {
            opacity: 1;
        }

        .connection-status {
            text-align: center;
            padding: 20px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            margin-top: 20px;
        }

        .footer {
            text-align: center;
            margin-top: 30px;
            opacity: 0.6;
            font-size: 0.9em;
        }

        .no-alerts {
            text-align: center;
            opacity: 0.6;
            padding: 40px;
            font-style: italic;
        }

        /* Responsive design */
        @media (max-width: 768px) {
            .dashboard-grid {
                grid-template-columns: 1fr;
            }
            
            .metric-grid {
                grid-template-columns: 1fr;
            }
            
            .status-bar {
                flex-direction: column;
                gap: 10px;
            }
        }

        /* Custom scrollbar */
        .alerts-container::-webkit-scrollbar {
            width: 6px;
        }

        .alerts-container::-webkit-scrollbar-track {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 3px;
        }

        .alerts-container::-webkit-scrollbar-thumb {
            background: rgba(255, 255, 255, 0.3);
            border-radius: 3px;
        }

        .alerts-container::-webkit-scrollbar-thumb:hover {
            background: rgba(255, 255, 255, 0.5);
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>🌊 Real-Time eDNA Stream Dashboard</h1>
            <p>Marine Biodiversity Analysis • CMLRE Deep-Sea eDNA Pipeline</p>
        </div>

        <!-- Status Bar -->
        <div class="status-bar">
            <div class="status-indicator">
                <div class="status-dot" id="statusDot"></div>
                <span id="statusText">Connecting...</span>
            </div>
            <div id="lastUpdate">Last Update: Never</div>
        </div>

        <!-- Main Dashboard Grid -->
        <div class="dashboard-grid">
            <!-- Metrics Panel -->
            <div class="metrics-panel">
                <div class="panel-title">
                    📊 Live Metrics
                </div>
                <div class="metric-grid">
                    <div class="metric-card">
                        <div class="metric-value" id="sequencesProcessed">0</div>
                        <div class="metric-label">Sequences Processed</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="processingRate">0.0</div>
                        <div class="metric-label">Sequences/Second</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="qualityPassRate">0%</div>
                        <div class="metric-label">Quality Pass Rate</div>
                        <div class="progress-bar">
                            <div class="progress-fill" id="qualityProgress"></div>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="novelSpecies">0</div>
                        <div class="metric-label">Novel Species Candidates</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="contaminationRate">0%</div>
                        <div class="metric-label">Contamination Rate</div>
                        <div class="progress-bar">
                            <div class="progress-fill" id="contaminationProgress" style="background: linear-gradient(90deg, #ff8800, #ff4444);"></div>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value" id="processingLatency">0</div>
                        <div class="metric-label">Processing Latency (ms)</div>
                    </div>
                </div>
            </div>

            <!-- Alerts Panel -->
            <div class="alerts-panel">
                <div class="panel-title">
                    🚨 Recent Alerts
                </div>
                <div class="alerts-container" id="alertsContainer">
                    <div class="no-alerts">No alerts yet...</div>
                </div>
            </div>
        </div>

        <!-- Processing Rate Chart -->
        <div class="chart-panel">
            <div class="panel-title">
                📈 Processing Rate History
            </div>
            <div class="chart-container" id="chartContainer">
                <!-- Chart bars will be dynamically generated -->
            </div>
        </div>

        <!-- Connection Status -->
        <div class="connection-status" id="connectionStatus">
            🔌 Connecting to WebSocket server...
        </div>

        <!-- Footer -->
        <div class="footer">
            <p>CMLRE Deep-Sea eDNA Pipeline • Real-Time Streaming Dashboard v1.0</p>
        </div>
    </div>

    <script>
        class EDNADashboard {
            constructor() {
                this.ws = null;
                this.processingRateHistory = [];
                this.maxHistoryPoints = 50;
                this.reconnectAttempts = 0;
                this.maxReconnectAttempts = 5;
                
                this.initializeWebSocket();
                this.setupUI();
            }

            initializeWebSocket() {
                try {
                    this.ws = new WebSocket('ws://localhost:8765');
                    
                    this.ws.onopen = (event) => {
                        console.log('Connected to eDNA stream server');
                        this.updateConnectionStatus('Connected', true);
                        this.reconnectAttempts = 0;
                    };

                    this.ws.onmessage = (event) => {
                        const data = JSON.parse(event.data);
                        this.updateDashboard(data);
                    };

                    this.ws.onclose = (event) => {
                        console.log('Disconnected from eDNA stream server');
                        this.updateConnectionStatus('Disconnected', false);
                        this.attemptReconnect();
                    };

                    this.ws.onerror = (error) => {
                        console.error('WebSocket error:', error);
                        this.updateConnectionStatus('Connection Error', false);
                    };

                } catch (error) {
                    console.error('Failed to create WebSocket connection:', error);
                    this.updateConnectionStatus('Connection Failed', false);
                }
            }

            attemptReconnect() {
                if (this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.reconnectAttempts++;
                    const delay = Math.pow(2, this.reconnectAttempts) * 1000; // Exponential backoff
                    
                    console.log(`Attempting to reconnect in ${delay/1000}s (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
                    this.updateConnectionStatus(`Reconnecting in ${delay/1000}s...`, false);
                    
                    setTimeout(() => {
                        this.initializeWebSocket();
                    }, delay);
                } else {
                    this.updateConnectionStatus('Connection Failed - Please refresh page', false);
                }
            }

            updateConnectionStatus(message, isConnected) {
                const statusElement = document.getElementById('connectionStatus');
                const statusDot = document.getElementById('statusDot');
                const statusText = document.getElementById('statusText');
                
                statusElement.textContent = `🔌 ${message}`;
                statusText.textContent = isConnected ? 'Stream Active' : 'Stream Inactive';
                
                statusDot.className = `status-dot ${isConnected ? 'status-active' : 'status-inactive'}`;
            }

            updateDashboard(data) {
                console.log('Received dashboard update:', data);
                
                // Update metrics
                if (data.metrics) {
                    this.updateMetrics(data.metrics);
                }
                
                // Update alerts
                if (data.recent_alerts) {
                    this.updateAlerts(data.recent_alerts);
                }
                
                // Update last update time
                const lastUpdateElement = document.getElementById('lastUpdate');
                const updateTime = new Date().toLocaleTimeString();
                lastUpdateElement.textContent = `Last Update: ${updateTime}`;
            }

            updateMetrics(metrics) {
                // Sequences processed
                document.getElementById('sequencesProcessed').textContent = 
                    this.formatNumber(metrics.sequences_processed);
                
                // Processing rate
                const rate = parseFloat(metrics.sequences_per_second || 0);
                document.getElementById('processingRate').textContent = rate.toFixed(1);
                
                // Update processing rate history
                this.processingRateHistory.push(rate);
                if (this.processingRateHistory.length > this.maxHistoryPoints) {
                    this.processingRateHistory.shift();
                }
                this.updateChart();
                
                // Quality pass rate
                const qualityRate = parseFloat(metrics.quality_pass_rate || 0) * 100;
                document.getElementById('qualityPassRate').textContent = `${qualityRate.toFixed(1)}%`;
                document.getElementById('qualityProgress').style.width = `${qualityRate}%`;
                
                // Contamination rate
                const contaminationRate = parseFloat(metrics.contamination_rate || 0) * 100;
                document.getElementById('contaminationRate').textContent = `${contaminationRate.toFixed(1)}%`;
                document.getElementById('contaminationProgress').style.width = `${contaminationRate}%`;
                
                // Novel species candidates
                document.getElementById('novelSpecies').textContent = 
                    this.formatNumber(metrics.novel_species_candidates || 0);
                
                // Processing latency
                const latency = parseFloat(metrics.processing_latency_ms || 0);
                document.getElementById('processingLatency').textContent = latency.toFixed(0);
            }

            updateAlerts(alerts) {
                const alertsContainer = document.getElementById('alertsContainer');
                
                if (!alerts || alerts.length === 0) {
                    alertsContainer.innerHTML = '<div class="no-alerts">No alerts yet...</div>';
                    return;
                }

                // Clear existing alerts
                alertsContainer.innerHTML = '';

                // Add new alerts (most recent first)
                alerts.reverse().forEach(alert => {
                    const alertElement = this.createAlertElement(alert);
                    alertsContainer.appendChild(alertElement);
                });
            }

            createAlertElement(alert) {
                const alertDiv = document.createElement('div');
                alertDiv.className = `alert-item alert-${alert.alert_type.replace('_', '-')}`;

                const confidence = (alert.confidence * 100).toFixed(1);
                const timestamp = new Date(alert.timestamp).toLocaleTimeString();

                alertDiv.innerHTML = `
                    <div class="alert-header">
                        <span class="alert-type">${alert.alert_type.replace('_', ' ')}</span>
                        <span class="alert-confidence">${confidence}% confidence</span>
                    </div>
                    <div class="alert-description">${alert.description}</div>
                    <div class="alert-time">${timestamp}</div>
                `;

                return alertDiv;
            }

            updateChart() {
                const chartContainer = document.getElementById('chartContainer');
                chartContainer.innerHTML = '';

                if (this.processingRateHistory.length === 0) {
                    return;
                }

                const maxRate = Math.max(...this.processingRateHistory, 1);
                
                this.processingRateHistory.forEach((rate, index) => {
                    const bar = document.createElement('div');
                    bar.className = 'chart-bar';
                    
                    const height = (rate / maxRate) * 250; // Max height 250px
                    bar.style.height = `${height}px`;
                    bar.title = `${rate.toFixed(1)} seq/sec`;
                    
                    chartContainer.appendChild(bar);
                });
            }

            formatNumber(num) {
                if (num >= 1000000) {
                    return (num / 1000000).toFixed(1) + 'M';
                } else if (num >= 1000) {
                    return (num / 1000).toFixed(1) + 'K';
                }
                return num.toString();
            }

            setupUI() {
                // Initialize empty chart
                this.updateChart();
                
                // Set up periodic UI updates (for animations, etc.)
                setInterval(() => {
                    // Add any periodic UI updates here
                }, 1000);
            }
        }

        // Initialize dashboard when page loads
        document.addEventListener('DOMContentLoaded', () => {
            console.log('Initializing eDNA Real-Time Dashboard...');
            window.ednaDashboard = new EDNADashboard();
        });

        // Handle page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                console.log('Dashboard hidden - maintaining connection');
            } else {
                console.log('Dashboard visible - resuming active monitoring');
            }
        });
    </script>
</body>
</html>
"""

def create_dashboard_file(output_path: str = "realtime_dashboard.html"):
    """Create the dashboard HTML file"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(HTML_DASHBOARD)
    
    print(f"✅ Real-time dashboard created: {output_path}")
    print(f"📖 Usage Instructions:")
    print(f"   1. Start the real-time processor with dashboard enabled")
    print(f"   2. Open {output_path} in your web browser")
    print(f"   3. Monitor live eDNA analysis metrics and alerts")
    print(f"   4. Dashboard connects to WebSocket server at ws://localhost:8765")

if __name__ == "__main__":
    # Create the dashboard HTML file
    create_dashboard_file("realtime_dashboard.html")
    print("\n🌐 Real-time dashboard HTML file ready!")