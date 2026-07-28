CSS = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');

body, .gradio-container {
    background-color: #0b0d10 !important;
    color: #e2e8f0 !important;
    font-family: 'Outfit', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
}

/* Glassmorphic Panel Cards */
.gr-box, .gr-form, .stats-box, table, td, th, tr, textarea, input, select, .gr-input, .gr-dropdown, .tab-nav, .tabitem, .gr-panel, .dataframe { 
    background-color: #13171e !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    color: #f1f5f9 !important;
    border-radius: 12px !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25) !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

/* Hover effects for inputs and boxes */
textarea:focus, input:focus, select:focus, .gr-dropdown:focus {
    border-color: #00B4D8 !important;
    box-shadow: 0 0 0 3px rgba(0, 180, 216, 0.15) !important;
}

/* Navigation Tabs optimization */
.tab-nav {
    background: #0f1218 !important;
    border-bottom: 2px solid rgba(255, 255, 255, 0.05) !important;
    padding: 6px !important;
    gap: 8px !important;
}

.tab-nav button {
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: 0.3px !important;
    padding: 10px 16px !important;
    color: #94a3b8 !important;
    border: none !important;
    transition: all 0.2s ease !important;
}

.tab-nav button.selected {
    background: linear-gradient(135deg, #7209b7 0%, #3f37c9 100%) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 15px rgba(114, 9, 183, 0.35) !important;
}

.tab-nav button:hover:not(.selected) {
    background: rgba(255, 255, 255, 0.05) !important;
    color: #f1f5f9 !important;
}

/* Premium Neon Typography */
h1, h2, h3, label, .gr-form-label { 
    color: #00f5d4 !important; 
    font-weight: 700 !important; 
    letter-spacing: -0.2px !important;
}

h1 {
    font-size: 2.2rem !important;
    background: linear-gradient(135deg, #00f5d4 0%, #00b4d8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center !important;
    margin-bottom: 25px !important;
    font-weight: 800 !important;
}

/* Glassmorphic Top Panel Wrapper */
.gr-group {
    background: linear-gradient(135deg, rgba(15, 18, 24, 0.7) 0%, rgba(20, 25, 35, 0.7) 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 16px !important;
    padding: 18px !important;
    backdrop-filter: blur(12px) !important;
    margin-bottom: 24px !important;
}

/* Premium Buttons Styling */
.primary-btn, .mobile-btn {
    background: linear-gradient(135deg, #00b4d8 0%, #0077b6 100%) !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: bold !important;
    border-radius: 10px !important;
    padding: 12px 24px !important;
    box-shadow: 0 4px 15px rgba(0, 180, 216, 0.25) !important;
    cursor: pointer !important;
    transition: all 0.25s ease !important;
}

.primary-btn:hover, .mobile-btn:hover {
    transform: translateY(-1.5px) !important;
    box-shadow: 0 6px 20px rgba(0, 180, 216, 0.4) !important;
    filter: brightness(1.1) !important;
}

/* Secondary Button styling */
.secondary-btn, button.secondary {
    background: rgba(255, 255, 255, 0.06) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    color: #e2e8f0 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}

.secondary-btn:hover, button.secondary:hover {
    background: rgba(255, 255, 255, 0.1) !important;
    border-color: rgba(255, 255, 255, 0.2) !important;
}

/* Danger Button styling */
button.stop {
    background: linear-gradient(135deg, #f72585 0%, #b5179e 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: bold !important;
    box-shadow: 0 4px 15px rgba(247, 37, 133, 0.25) !important;
}

button.stop:hover {
    transform: translateY(-1.5px) !important;
    box-shadow: 0 6px 20px rgba(247, 37, 133, 0.4) !important;
    filter: brightness(1.1) !important;
}

/* Accent status indicators */
.status-green { color: #00F5D4 !important; font-weight: bold !important; }
.status-yellow { color: #ffb703 !important; font-weight: bold !important; }
.status-red { color: #f72585 !important; font-weight: bold !important; }

/* Table enhancements */
table th, .dataframe th {
    background-color: #1a1e27 !important;
    color: #00f5d4 !important;
    font-weight: bold !important;
    border-bottom: 2px solid rgba(255, 255, 255, 0.1) !important;
    resize: horizontal !important;
    overflow: auto !important;
    min-width: 50px !important;
}

tr:nth-child(even) { background-color: rgba(255, 255, 255, 0.02) !important; }

/* File Uploader box optimization */
.gr-file {
    min-height: 80px !important;
    border: 2px dashed rgba(255, 255, 255, 0.15) !important;
    background: rgba(0, 0, 0, 0.2) !important;
}

.gr-file:hover {
    border-color: #00f5d4 !important;
}

/* Disable default footer */
footer { display: none !important; }
"""
