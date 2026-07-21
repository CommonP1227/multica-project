/**
 * Config Module
 * Handles LLM configuration (API key, base URL, model ID) persistence
 */

const Config = (() => {
  const STORAGE_KEY = 'cs2_coach_config';

  // Default config values
  const defaults = {
    apiKey: '',
    baseUrl: 'https://api.openai.com/v1',
    modelId: 'gpt-4'
  };

  /**
   * Load config from localStorage
   * @returns {Object} Saved config or defaults
   */
  function load() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        return { ...defaults, ...JSON.parse(saved) };
      }
    } catch (err) {
      console.error('Failed to load config:', err);
    }
    return { ...defaults };
  }

  /**
   * Save config to localStorage
   * @param {Object} config - Config to save
   */
  function save(config) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
    } catch (err) {
      console.error('Failed to save config:', err);
      throw new Error('Failed to save configuration');
    }
  }

  /**
   * Clear saved config
   */
  function clear() {
    localStorage.removeItem(STORAGE_KEY);
  }

  /**
   * Validate config
   * @param {Object} config - Config to validate
   * @returns {{ valid: boolean, errors: string[] }}
   */
  function validate(config) {
    const errors = [];

    if (!config.apiKey || config.apiKey.trim() === '') {
      errors.push('API Key is required');
    }

    if (!config.baseUrl || config.baseUrl.trim() === '') {
      errors.push('Base URL is required');
    } else {
      try {
        new URL(config.baseUrl);
      } catch {
        errors.push('Base URL must be a valid URL');
      }
    }

    if (!config.modelId || config.modelId.trim() === '') {
      errors.push('Model ID is required');
    }

    return {
      valid: errors.length === 0,
      errors
    };
  }

  /**
   * Get current config from form inputs
   * @returns {Object} Current config values
   */
  function getFromForm() {
    return {
      apiKey: document.getElementById('apiKey').value.trim(),
      baseUrl: document.getElementById('baseUrl').value.trim(),
      modelId: document.getElementById('modelId').value.trim()
    };
  }

  /**
   * Populate form inputs with config values
   * @param {Object} config - Config values to populate
   */
  function populateForm(config) {
    document.getElementById('apiKey').value = config.apiKey || '';
    document.getElementById('baseUrl').value = config.baseUrl || '';
    document.getElementById('modelId').value = config.modelId || '';
  }

  return {
    load,
    save,
    clear,
    validate,
    getFromForm,
    populateForm,
    defaults
  };
})();
