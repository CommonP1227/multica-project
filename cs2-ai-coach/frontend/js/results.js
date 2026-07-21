/**
 * Results Module
 * Handles displaying analysis results with 0-100 scoring,
 * match statistics, and structured coaching feedback.
 */

const Results = (() => {
  // DOM elements
  let loadingState = null;
  let emptyState = null;
  let resultsContent = null;
  let loadingText = null;
  let loadingHint = null;

  /**
   * Initialize the results component
   */
  function setup() {
    loadingState = document.getElementById('loadingState');
    emptyState = document.getElementById('emptyState');
    resultsContent = document.getElementById('resultsContent');
    loadingText = loadingState.querySelector('.loading-text');
    loadingHint = loadingState.querySelector('.loading-hint');
  }

  /**
   * Show loading state
   */
  function showLoading() {
    loadingState.classList.remove('hidden');
    emptyState.classList.add('hidden');
    resultsContent.classList.add('hidden');
    updateLoadingText('Analyzing your demo file...', 'This may take a minute');
  }

  /**
   * Update loading state text
   * @param {string} text - Primary loading text
   * @param {string} hint - Secondary hint text
   */
  function updateLoadingText(text, hint) {
    if (loadingText) loadingText.textContent = text;
    if (loadingHint) loadingHint.textContent = hint || '';
  }

  /**
   * Show empty state
   */
  function showEmpty() {
    loadingState.classList.add('hidden');
    emptyState.classList.remove('hidden');
    resultsContent.classList.add('hidden');
  }

  /**
   * Show results
   * @param {Object} analysis - Analysis results object from backend
   */
  function showResults(analysis) {
    loadingState.classList.add('hidden');
    emptyState.classList.add('hidden');
    resultsContent.classList.remove('hidden');
    resultsContent.innerHTML = '';

    // Match overview (if available)
    if (analysis.match_info || analysis.match_stats) {
      resultsContent.appendChild(createMatchOverview(analysis));
    }

    // Overall score
    if (analysis.overall) {
      resultsContent.appendChild(createSection({
        icon: '📋',
        title: 'Overall Assessment',
        content: analysis.overall.description,
        score: analysis.overall.score,
      }));
    }

    // Aim analysis
    if (analysis.aim) {
      resultsContent.appendChild(createSection({
        icon: '🎯',
        title: 'Aim Analysis',
        content: analysis.aim.description,
        score: analysis.aim.score,
      }));
    }

    // Counter-strafe
    if (analysis.counterStrafe) {
      resultsContent.appendChild(createSection({
        icon: '🛑',
        title: 'Counter-Strafe',
        content: analysis.counterStrafe.description,
        score: analysis.counterStrafe.score,
      }));
    }

    // Positioning
    if (analysis.positioning) {
      resultsContent.appendChild(createSection({
        icon: '📍',
        title: 'Positioning',
        content: analysis.positioning.description,
        score: analysis.positioning.score,
      }));
    }

    // Utility
    if (analysis.utility) {
      resultsContent.appendChild(createSection({
        icon: '💣',
        title: 'Utility Usage',
        content: analysis.utility.description,
        score: analysis.utility.score,
      }));
    }

    // Tips
    if (analysis.tips && analysis.tips.length > 0) {
      resultsContent.appendChild(createTipsSection(analysis.tips));
    }
  }

  /**
   * Create match overview card with stats
   * @param {Object} analysis - Full analysis object
   * @returns {HTMLElement} Overview element
   */
  function createMatchOverview(analysis) {
    const card = document.createElement('div');
    card.className = 'match-overview';

    const matchInfo = analysis.match_info || {};
    const stats = analysis.match_stats || {};
    const playerName = analysis.player_name || 'Player';

    card.innerHTML = `
      <div class="overview-header">
        <span class="overview-icon">🎮</span>
        <span class="overview-title">${escapeHtml(playerName)}</span>
        ${matchInfo.map ? `<span class="overview-map">${escapeHtml(matchInfo.map)}</span>` : ''}
      </div>
      <div class="overview-stats">
        <div class="stat-item">
          <span class="stat-value">${stats.kills ?? '-'}</span>
          <span class="stat-label">Kills</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">${stats.deaths ?? '-'}</span>
          <span class="stat-label">Deaths</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">${stats.assists ?? '-'}</span>
          <span class="stat-label">Assists</span>
        </div>
        <div class="stat-item ${getKdClass(stats.kd_ratio)}">
          <span class="stat-value">${stats.kd_ratio ?? '-'}</span>
          <span class="stat-label">K/D</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">${stats.headshot_pct != null ? stats.headshot_pct + '%' : '-'}</span>
          <span class="stat-label">HS%</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">${stats.adr ?? '-'}</span>
          <span class="stat-label">ADR</span>
        </div>
      </div>
    `;

    return card;
  }

  /**
   * Create an analysis section element
   * @param {Object} options - Section options
   * @returns {HTMLElement} Section element
   */
  function createSection({ icon, title, content, score }) {
    const section = document.createElement('div');
    section.className = 'analysis-section';

    // Header
    const header = document.createElement('div');
    header.className = 'analysis-header';
    header.innerHTML = `
      <span class="analysis-icon">${icon}</span>
      <span class="analysis-title">${escapeHtml(title)}</span>
      ${score !== undefined ? `<span class="analysis-score ${getScoreClass(score)}">${score}/100</span>` : ''}
    `;

    // Score bar
    const scoreBar = document.createElement('div');
    scoreBar.className = 'score-bar-track';
    scoreBar.innerHTML = `<div class="score-bar-fill ${getScoreClass(score)}" style="width: ${Math.min(score, 100)}%"></div>`;

    // Body
    const body = document.createElement('div');
    body.className = 'analysis-body';
    body.innerHTML = `<div class="analysis-text">${escapeHtml(content)}</div>`;

    // Toggle body visibility on header click
    header.addEventListener('click', () => {
      body.classList.toggle('hidden');
      scoreBar.classList.toggle('hidden');
    });

    section.appendChild(header);
    section.appendChild(scoreBar);
    section.appendChild(body);

    return section;
  }

  /**
   * Create a tips section element
   * @param {string[]} tips - Array of tip strings
   * @returns {HTMLElement} Section element
   */
  function createTipsSection(tips) {
    const section = document.createElement('div');
    section.className = 'analysis-section';

    const header = document.createElement('div');
    header.className = 'analysis-header';
    header.innerHTML = `
      <span class="analysis-icon">💡</span>
      <span class="analysis-title">Tips & Recommendations</span>
    `;

    const body = document.createElement('div');
    body.className = 'analysis-body';

    const tipsList = document.createElement('ul');
    tipsList.className = 'tips-list';

    tips.forEach(tip => {
      const li = document.createElement('li');
      li.className = 'tip-item';
      li.textContent = tip;
      tipsList.appendChild(li);
    });

    body.appendChild(tipsList);

    header.addEventListener('click', () => {
      body.classList.toggle('hidden');
    });

    section.appendChild(header);
    section.appendChild(body);

    return section;
  }

  /**
   * Get CSS class based on score value (0-100)
   * @param {number} score - Score value (0-100)
   * @returns {string} CSS class name
   */
  function getScoreClass(score) {
    if (score >= 70) return 'score-good';
    if (score >= 40) return 'score-medium';
    return 'score-bad';
  }

  /**
   * Get CSS class for K/D ratio display
   * @param {number} kd - K/D ratio
   * @returns {string} CSS class name
   */
  function getKdClass(kd) {
    if (kd >= 1.5) return 'stat-highlight-good';
    if (kd >= 1.0) return '';
    return 'stat-highlight-bad';
  }

  /**
   * Escape HTML to prevent XSS
   * @param {string} str - String to escape
   * @returns {string} Escaped string
   */
  function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  /**
   * Clear all results
   */
  function clear() {
    showEmpty();
  }

  return {
    setup,
    showLoading,
    updateLoadingText,
    showEmpty,
    showResults,
    clear,
  };
})();
