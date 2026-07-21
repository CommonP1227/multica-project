# CS2 AI Coach - Frontend

A web-based frontend for the CS2 AI Coach demo application. This interface allows users to upload CS2 demo files (.dem) and receive AI-powered gameplay analysis.

## Features

- **Drag & Drop Upload**: Easy file upload with drag-and-drop support
- **LLM Configuration**: Configure your own API key, base URL, and model ID
- **Structured Results**: View analysis results organized by category (Aim, Counter-Strafe, Positioning, Utility)
- **Score System**: Each category is scored on a 1-10 scale with color-coded indicators
- **Responsive Design**: Works on desktop and tablet screens

## Project Structure

```
frontend/
├── index.html          # Main HTML page
├── css/
│   └── style.css       # Styles (dark theme)
├── js/
│   ├── app.js          # Main application controller
│   ├── config.js       # Configuration management
│   ├── upload.js       # File upload component
│   └── results.js      # Results display component
└── README.md           # This file
```

## Quick Start

### Option 1: Using Python's built-in HTTP server

```bash
# Navigate to the frontend directory
cd frontend

# Start the server (Python 3)
python3 -m http.server 8080

# Open in browser
# http://localhost:8080
```

### Option 2: Using Node.js (if installed)

```bash
# Install a simple HTTP server globally
npm install -g http-server

# Navigate to the frontend directory
cd frontend

# Start the server
http-server -p 8080

# Open in browser
# http://localhost:8080
```

### Option 3: Using VS Code Live Server

1. Install the "Live Server" extension in VS Code
2. Open the `frontend` folder in VS Code
3. Right-click on `index.html` and select "Open with Live Server"

## Usage

1. **Configure LLM Settings**:
   - Enter your API Key (required)
   - Set the Base URL for your LLM provider (default: OpenAI)
   - Specify the Model ID (e.g., gpt-4, claude-3-opus)
   - Click "Save Config" to persist settings

2. **Upload Demo File**:
   - Drag and drop a `.dem` file onto the upload area
   - Or click the upload area to browse for a file

3. **Analyze**:
   - Click the "Analyze Demo" button
   - Wait for the analysis to complete
   - View results in the right panel

4. **View Results**:
   - Results are organized by category
   - Each category shows a score (1-10) and detailed analysis
   - Click on a category header to expand/collapse details

## Integration with Backend

The frontend currently uses simulated analysis results. To integrate with the actual backend:

1. Update the `simulateAnalysis()` function in `js/app.js`
2. Replace it with an actual API call to your backend endpoint
3. The backend should accept:
   - The .dem file as form data
   - LLM configuration (API key, base URL, model ID)
4. The backend should return a JSON response matching the analysis structure

### Expected API Response Format

```json
{
  "summary": "Overall analysis summary...",
  "summaryScore": 7,
  "aim": {
    "description": "Detailed aim analysis...",
    "score": 6
  },
  "counterStrafe": {
    "description": "Counter-strafe analysis...",
    "score": 5
  },
  "positioning": {
    "description": "Positioning analysis...",
    "score": 6
  },
  "utility": {
    "description": "Utility usage analysis...",
    "score": 4
  },
  "tips": [
    "Tip 1...",
    "Tip 2...",
    "Tip 3..."
  ]
}
```

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Development

The frontend is built with vanilla HTML, CSS, and JavaScript (no frameworks). This keeps it simple and easy to maintain for the demo phase.

### Key Design Decisions

- **Dark Theme**: Matches the gaming aesthetic of CS2
- **No Build Tools**: Simple file serving is sufficient for the demo
- **Modular JS**: Each component is in its own file for clarity
- **CSS Variables**: Easy to customize colors and spacing

## Known Limitations

- No mobile optimization (desktop-first for demo)
- No persistent storage for analysis results (only config is saved)
- Simulated analysis results (pending backend integration)
- No error retry mechanism

## License

Part of the CS2 AI Coach project.
