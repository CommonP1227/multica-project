/**
 * App Module
 * Main application controller that ties all components together
 */

const App = (() => {
  // State
  let isAnalyzing = false;

  // DOM elements
  let analyzeBtn = null;
  let saveConfigBtn = null;
  let loadConfigBtn = null;
  let clearResultsBtn = null;
  let toggleApiKeyBtn = null;

  /**
   * Initialize the application
   */
  function init() {
    // Get DOM elements
    analyzeBtn = document.getElementById('analyzeBtn');
    saveConfigBtn = document.getElementById('saveConfig');
    loadConfigBtn = document.getElementById('loadConfig');
    clearResultsBtn = document.getElementById('clearResults');
    toggleApiKeyBtn = document.getElementById('toggleApiKey');

    // Initialize components
    Upload.setup(onFileChange);
    Results.setup();

    // Bind events
    bindEvents();

    // Load saved config
    loadSavedConfig();

    // Update button state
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
    updateAnalyzeButton();
  }

  /**
   * Update the analyze button state
   */
  function updateAnalyzeButton() {
    const hasFile = Upload.hasFile();
    const config = Config.getFromForm();
    const configValid = Config.validate(config).valid;

    analyzeBtn.disabled = !hasFile || !configValid || isAnalyzing;
  }

  /**
   * Handle analyze button click
   */
  async function handleAnalyze() {
    if (isAnalyzing) return;

    const file = Upload.getFile();
    const config = Config.getFromForm();

    // Validate
    if (!file) {
      alert('Please select a .dem file');
      return;
    }

    const validation = Config.validate(config);
    if (!validation.valid) {
      alert('Please fix configuration errors:\n' + validation.errors.join('\n'));
      return;
    }

    // Start analysis
    isAnalyzing = true;
    updateAnalyzeButton();
    Results.showLoading();

    try {
      // TODO: Replace with actual API call when backend is ready
      // For now, simulate an API call
      const result = await simulateAnalysis(file, config);

      // Show results
      Results.showResults(result);
    } catch (error) {
      console.error('Analysis failed:', error);
      alert('Analysis failed: ' + error.message);
      Results.showEmpty();
    } finally {
      isAnalyzing = false;
      updateAnalyzeButton();
    }
  }

  /**
   * Simulate analysis (placeholder for actual API call)
   * @param {File} file - Demo file
   * @param {Object} config - LLM config
   * @returns {Promise<Object>} Simulated analysis results
   */
  async function simulateAnalysis(file, config) {
    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 2000));

    // Return mock results
    return {
      summary: `Analysis of ${file.name} completed. This demo contains approximately 30 rounds of competitive gameplay. Overall performance shows consistent improvement in aim tracking but room for growth in positioning and utility usage.`,
      summaryScore: 7,
      aim: {
        description: `Crosshair placement is generally good at head level when holding angles. Reaction time averages 250ms which is above average. However, spray control needs improvement - bullets tend to drift upward after the first 5 bullets.\n\nRecommendation: Practice recoil control maps for your main weapons (AK-47, M4A4). Focus on pulling down consistently after the first 3 bullets.`,
        score: 6
      },
      counterStrafe: {
        description: `Counter-strafing is inconsistent. About 60% of shots are fired while still moving, leading to accuracy penalties. When counter-strafing correctly, first-bullet accuracy is excellent.\n\nRecommendation: Practice counter-strafe timing in deathmatch. Focus on pressing the opposite movement key before shooting.`,
        score: 5
      },
      positioning: {
        description: `Positioning shows good understanding of common angles but tends to over-peek. Multiple deaths occurred from wide peeks into multiple enemies. Bomb plant positions are generally good.\n\nRecommendation: Practice jiggle-peeking instead of wide peeks. Use cover more effectively to isolate 1v1 fights.`,
        score: 6
      },
      utility: {
        description: `Smoke usage is functional but lacks advanced lineups. Flashbangs are often thrown without coordination, leading to self-flashes. Molotov usage is minimal and could be used more effectively for area denial.\n\nRecommendation: Learn 2-3 smoke lineups per map. Practice pop-flash techniques with teammates.`,
        score: 4
      },
      tips: [
        'Practice recoil control for 15 minutes daily on workshop maps',
        'Focus on counter-strafing before every shot in deathmatch',
        'Learn at least 3 smoke lineups for your most played maps',
        'Record and review your demos to identify positioning mistakes',
        'Communicate utility usage with teammates for coordinated executes'
      ]
    };
  }

  /**
   * Handle save config button click
   */
  function handleSaveConfig() {
    const config = Config.getFromForm();
    const validation = Config.validate(config);

    if (!validation.valid) {
      alert('Please fix configuration errors:\n' + validation.errors.join('\n'));
      return;
    }

    try {
      Config.save(config);
      alert('Configuration saved successfully');
    } catch (error) {
      alert('Failed to save configuration: ' + error.message);
    }
  }

  /**
   * Handle load config button click
   */
  function handleLoadConfig() {
    loadSavedConfig();
    alert('Configuration loaded');
  }

  /**
   * Load saved configuration into form
   */
  function loadSavedConfig() {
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

  return {
    init
  };
})();
