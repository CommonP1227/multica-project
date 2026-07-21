/**
 * App Module
 * Main application controller – integrates with the backend API
 * for real demo analysis with fallback to mock data when backend is offline.
 */

const App = (() => {
  // State
  let isAnalyzing = false;
  let uploadedFileId = null;  // Backend file_id after upload

  // DOM elements
  let analyzeBtn = null;
  let saveConfigBtn = null;
  let loadConfigBtn = null;
  let clearResultsBtn = null;
  let toggleApiKeyBtn = null;

  // API base (same origin when served by Flask)
  const API_BASE = '';

  /**
   * Initialize the application
   */
  function init() {
    analyzeBtn = document.getElementById('analyzeBtn');
    saveConfigBtn = document.getElementById('saveConfig');
    loadConfigBtn = document.getElementById('loadConfig');
    clearResultsBtn = document.getElementById('clearResults');
    toggleApiKeyBtn = document.getElementById('toggleApiKey');

    Upload.setup(onFileChange);
    Results.setup();
    bindEvents();
    loadSavedConfig();
    updateAnalyzeButton();

    console.log('CS2 AI Coach initialized');
  }

  /**
   * Bind all event listeners
   */
  function bindEvents() {
    analyzeBtn.addEventListener('click', handleAnalyze);
    saveConfigBtn.addEventListener('click', handleSaveConfig);
    loadConfigBtn.addEventListener('click', handleLoadConfig);
    clearResultsBtn.addEventListener('click', handleClearResults);
    toggleApiKeyBtn.addEventListener('click', handleToggleApiKey);

    // Update button state when config changes
    document.getElementById('apiKey').addEventListener('input', updateAnalyzeButton);
    document.getElementById('baseUrl').addEventListener('input', updateAnalyzeButton);
    document.getElementById('modelId').addEventListener('input', updateAnalyzeButton);
  }

  /**
   * Handle file change from upload component
   * @param {File|null} file - Selected file or null
   */
  function onFileChange(file) {
    uploadedFileId = null;  // Reset backend file_id when file changes
    updateAnalyzeButton();
  }

  /**
   * Update the analyze button state
   * Config is optional – backend has a deterministic fallback engine
   */
  function updateAnalyzeButton() {
    const hasFile = Upload.hasFile();
    analyzeBtn.disabled = !hasFile || isAnalyzing;
  }

  /**
   * Upload the file to the backend and return the file_id
   * @param {File} file - Demo file to upload
   * @returns {Promise<string>} file_id
   */
  async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    const resp = await fetch(`${API_BASE}/api/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ error: 'Upload failed' }));
      throw new Error(err.error || `Upload failed (${resp.status})`);
    }

    const data = await resp.json();
    return data.file_id;
  }

  /**
   * Trigger analysis on the backend
   * @param {string} fileId - Backend file_id
   * @param {Object} config - LLM config (optional)
   * @returns {Promise<Object>} Analysis results
   */
  async function analyzeFile(fileId, config) {
    const resp = await fetch(`${API_BASE}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        file_id: fileId,
        config: {
          apiKey: config.apiKey || '',
          baseUrl: config.baseUrl || '',
          modelId: config.modelId || '',
        },
      }),
    });

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ error: 'Analysis failed' }));
      throw new Error(err.error || `Analysis failed (${resp.status})`);
    }

    return resp.json();
  }

  /**
   * Handle analyze button click
   */
  async function handleAnalyze() {
    if (isAnalyzing) return;

    const file = Upload.getFile();
    if (!file) {
      showToast('Please select a .dem file', 'error');
      return;
    }

    isAnalyzing = true;
    updateAnalyzeButton();
    Results.showLoading();

    try {
      // Step 1: Upload file if not already uploaded
      if (!uploadedFileId) {
        Results.updateLoadingText('Uploading demo file...', 'This may take a moment for large files');
        uploadedFileId = await uploadFile(file);
      }

      // Step 2: Run analysis
      Results.updateLoadingText('AI coach is analyzing...', 'Parsing demo data and generating feedback');
      const config = Config.getFromForm();
      const result = await analyzeFile(uploadedFileId, config);

      // Step 3: Show results
      Results.showResults(result);
      showToast('Analysis complete!', 'success');
    } catch (error) {
      console.error('Analysis failed:', error);

      // If backend is unreachable, offer mock fallback
      if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
        Results.updateLoadingText('Backend unavailable, using mock data...', 'Start the backend server for real analysis');
        try {
          const mockResult = generateMockResult(file);
          Results.showResults(mockResult);
          showToast('Showing mock results (backend not running)', 'warning');
        } catch (mockErr) {
          Results.showEmpty();
          showToast('Analysis failed: ' + error.message, 'error');
        }
      } else {
        Results.showEmpty();
        showToast('Analysis failed: ' + error.message, 'error');
      }
    } finally {
      isAnalyzing = false;
      updateAnalyzeButton();
    }
  }

  /**
   * Generate mock results when backend is unavailable (demo fallback)
   * @param {File} file - The demo file
   * @returns {Object} Mock analysis results
   */
  function generateMockResult(file) {
    return {
      player_name: 'Demo Player',
      match_info: {
        map: 'de_dust2',
        tick_rate: 64,
        total_ticks: 64000,
      },
      match_stats: {
        kills: 18,
        deaths: 14,
        assists: 3,
        kd_ratio: 1.29,
        headshot_pct: 55.6,
        adr: 78.5,
      },
      overall: {
        score: 65,
        description: 'Solid performance on de_dust2. 18 kills with a 1.29 K/D ratio and 55.6% headshot rate. You have a good foundation to build on.\n\nFocus on your weakest areas (see individual sections above) for the most impactful improvement.',
      },
      aim: {
        score: 62,
        description: 'Solid aim foundation. 55.6% headshot rate with a 1.29 K/D ratio. There\'s room for improvement in first-bullet accuracy.\n\nRecommendation: Spend 15 minutes daily on aim training maps (e.g., Aim Botz). Focus on micro-adjustments and crosshair placement at head level.',
      },
      counterStrafe: {
        score: 58,
        description: 'Counter-strafing is inconsistent. About 60% of shots are fired while still moving, leading to accuracy penalties. When counter-strafing correctly, first-bullet accuracy is excellent.\n\nRecommendation: Practice counter-strafe timing in deathmatch. Focus on pressing the opposite movement key before shooting.',
      },
      positioning: {
        score: 70,
        description: 'Good understanding of common angles and positions. Occasional over-peeking leads to avoidable deaths.\n\nRecommendation: Practice jiggle-peeking to gather information without committing. Use utility to create safe space.',
      },
      utility: {
        score: 45,
        description: 'Utility usage is below average. Only a few grenades thrown throughout the match. You may be dying with unused grenades.\n\nRecommendation: Make it a habit to use all grenades before dying. Learn basic smoke and flash lineups for common sites.',
      },
      tips: [
        'Practice aim training for 15 minutes daily on workshop maps',
        'Focus on counter-strafing before every shot in deathmatch',
        'Learn at least 3 smoke lineups for your most played maps',
        'Record and review your demos to identify positioning mistakes',
        'Communicate utility usage with teammates for coordinated executes',
      ],
    };
  }

  /**
   * Handle save config button click
   */
  async function handleSaveConfig() {
    const config = Config.getFromForm();

    try {
      const resp = await fetch(`${API_BASE}/api/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      });

      if (!resp.ok) throw new Error('Server error');

      Config.save(config);
      showToast('Configuration saved', 'success');
    } catch (error) {
      Config.save(config);
      showToast('Saved locally (backend unavailable)', 'warning');
    }
  }

  /**
   * Handle load config button click
   */
  async function handleLoadConfig() {
    await loadSavedConfig();
    showToast('Configuration loaded', 'success');
  }

  /**
   * Load saved configuration from backend, falling back to localStorage
   */
  async function loadSavedConfig() {
    try {
      const resp = await fetch(`${API_BASE}/api/config`);
      if (resp.ok) {
        const config = await resp.json();
        Config.populateForm(config);
        updateAnalyzeButton();
        return;
      }
    } catch (e) {
      // Backend unreachable, use localStorage
    }

    const config = Config.load();
    Config.populateForm(config);
    updateAnalyzeButton();
  }

  /**
   * Handle clear results button click
   */
  function handleClearResults() {
    Results.clear();
  }

  /**
   * Handle toggle API key visibility
   */
  function handleToggleApiKey() {
    const apiKeyInput = document.getElementById('apiKey');
    const isPassword = apiKeyInput.type === 'password';
    apiKeyInput.type = isPassword ? 'text' : 'password';
    toggleApiKeyBtn.textContent = isPassword ? '🙈' : '👁️';
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  return { init };
})();
