/**
 * Results Module
 * Handles displaying analysis results in structured sections
 */

const Results = (() => {
  // DOM elements
  let loadingState = null;
  let emptyState = null;
  let resultsContent = null;

  /**
   * Initialize the results component
   */
  function setup() {
    loadingState = document.getElementById('loadingState');
    emptyState = document.getElementById('emptyState');
    resultsContent = document.getElementById('resultsContent');
  }

  /**
   * Show loading state
   */
  function showLoading() {
    loadingState.classList.remove('hidden');
    emptyState.classList.add('hidden');
    resultsContent.classList.add('hidden');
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
   * @param {Object} analysis - Analysis results object
   */
  function showResults(analysis) {
    loadingState.classList.add('hidden');
    emptyState.classList.add('hidden');
    resultsContent.classList.remove('hidden');

    // Clear previous results
    resultsContent.innerHTML = '';

    // Render each analysis section
    if (analysis.summary) {
      resultsContent.appendChild(createSection({
        icon: '📋',
        title: 'Summary',
        content: analysis.summary,
        score: analysis.summaryScore
      }));
    }

    if (analysis.aim) {
      resultsContent.appendChild(createSection({
        icon: '🎯',
        title: 'Aim Analysis',
        content: analysis.aim.description,
        score: analysis.aim.score
      }));
    }

    if (analysis.counterStrafe) {
      resultsContent.appendChild(createSection({
        icon: '🛑',
        title: 'Counter-Strafe',
        content: analysis.counterStrafe.description,
        score: analysis.counterStrafe.score
      }));
    }

    if (analysis.positioning) {
      resultsContent.appendChild(createSection({
        icon: '📍',
        title: 'Positioning',
        content: analysis.positioning.description,
        score: analysis.positioning.score
      }));
    }

    if (analysis.utility) {
      resultsContent.appendChild(createSection({
        icon: '💣',
        title: 'Utility Usage',
        content: analysis.utility.description,
        score: analysis.utility.score
      }));
    }

    if (analysis.tips && analysis.tips.length > 0) {
      resultsContent.appendChild(createTipsSection(analysis.tips));
    }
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
      ${score !== undefined ? `<span class="analysis-score ${getScoreClass(score)}">${score}/10</span>` : ''}
    `;

    // Body
    const body = document.createElement('div');
    body.className = 'analysis-body';
    body.innerHTML = `<div class="analysis-text">${escapeHtml(content)}</div>`;

    // Toggle body visibility on header click
    header.addEventListener('click', () => {
      body.classList.toggle('hidden');
    });

    section.appendChild(header);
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

    // Header
    const header = document.createElement('div');
    header.className = 'analysis-header';
    header.innerHTML = `
      <span class="analysis-icon">💡</span>
      <span class="analysis-title">Tips & Recommendations</span>
    `;

    // Body
    const body = document.createElement('div');
    body.className = 'analysis-body';

    const tipsList = document.createElement('ul');
    tipsList.style.cssText = 'list-style: none; padding: 0; margin: 0;';

    tips.forEach(tip => {
      const li = document.createElement('li');
      li.style.cssText = 'padding: 8px 0; border-bottom: 1px solid var(--border-color); color: var(--text-secondary); font-size: 0.9rem;';
      li.textContent = tip;
      tipsList.appendChild(li);
    });

    body.appendChild(tipsList);

    // Toggle body visibility on header click
    header.addEventListener('click', () => {
      body.classList.toggle('hidden');
    });

    section.appendChild(header);
    section.appendChild(body);

    return section;
  }

  /**
   * Get CSS class based on score value
   * @param {number} score - Score value (0-10)
   * @returns {string} CSS class name
   */
  function getScoreClass(score) {
    if (score >= 7) return 'score-good';
    if (score >= 4) return 'score-medium';
    return 'score-bad';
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
    showEmpty,
    showResults,
    clear
  };
})();
