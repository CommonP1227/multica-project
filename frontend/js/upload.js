/**
 * Upload Module
 * Handles .dem file upload with drag-and-drop support
 */

const Upload = (() => {
  let currentFile = null;
  let onFileChangeCallback = null;

  // DOM elements (initialized in setup())
  let dropZone = null;
  let fileInput = null;
  let fileInfo = null;
  let fileName = null;
  let fileSize = null;
  let removeBtn = null;

  /**
   * Initialize the upload component
   * @param {Function} onFileChange - Callback when file changes
   */
  function setup(onFileChange) {
    onFileChangeCallback = onFileChange;

    // Get DOM elements
    dropZone = document.getElementById('dropZone');
    fileInput = document.getElementById('fileInput');
    fileInfo = document.getElementById('fileInfo');
    fileName = document.getElementById('fileName');
    fileSize = document.getElementById('fileSize');
    removeBtn = document.getElementById('removeFile');

    // Bind events
    bindEvents();
  }

  /**
   * Bind all event listeners
   */
  function bindEvents() {
    // File input change
    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop events
    dropZone.addEventListener('dragover', handleDragOver);
    dropZone.addEventListener('dragleave', handleDragLeave);
    dropZone.addEventListener('drop', handleDrop);

    // Remove button
    removeBtn.addEventListener('click', clearFile);
  }

  /**
   * Handle file selection from input
   * @param {Event} e - Change event
   */
  function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
      setFile(files[0]);
    }
  }

  /**
   * Handle dragover event
   * @param {DragEvent} e - Drag event
   */
  function handleDragOver(e) {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.add('dragover');
  }

  /**
   * Handle dragleave event
   * @param {DragEvent} e - Drag event
   */
  function handleDragLeave(e) {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.remove('dragover');
  }

  /**
   * Handle drop event
   * @param {DragEvent} e - Drop event
   */
  function handleDrop(e) {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      const file = files[0];
      // Validate file extension
      if (!file.name.toLowerCase().endsWith('.dem')) {
        showError('Please upload a .dem file');
        return;
      }
      setFile(file);
    }
  }

  /**
   * Set the current file and update UI
   * @param {File} file - File to set
   */
  function setFile(file) {
    // Validate file extension
    if (!file.name.toLowerCase().endsWith('.dem')) {
      showError('Please upload a .dem file');
      return;
    }

    // Validate file size (max 500MB)
    const maxSize = 500 * 1024 * 1024;
    if (file.size > maxSize) {
      showError('File size exceeds 500MB limit');
      return;
    }

    currentFile = file;
    updateUI();

    // Notify callback
    if (onFileChangeCallback) {
      onFileChangeCallback(currentFile);
    }
  }

  /**
   * Clear the current file
   */
  function clearFile() {
    currentFile = null;
    fileInput.value = '';
    updateUI();

    // Notify callback
    if (onFileChangeCallback) {
      onFileChangeCallback(null);
    }
  }

  /**
   * Update UI based on current file state
   */
  function updateUI() {
    if (currentFile) {
      // Show file info, hide drop zone
      dropZone.classList.add('hidden');
      fileInfo.classList.remove('hidden');
      fileName.textContent = currentFile.name;
      fileSize.textContent = formatFileSize(currentFile.size);
    } else {
      // Show drop zone, hide file info
      dropZone.classList.remove('hidden');
      fileInfo.classList.add('hidden');
      fileName.textContent = '';
      fileSize.textContent = '';
    }
  }

  /**
   * Format file size to human readable string
   * @param {number} bytes - File size in bytes
   * @returns {string} Formatted size string
   */
  function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';

    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  /**
   * Show an error message (temporary alert for now)
   * @param {string} message - Error message
   */
  function showError(message) {
    // Simple alert for demo; can be replaced with a toast/notification
    alert(message);
  }

  /**
   * Get the current file
   * @returns {File|null} Current file or null
   */
  function getFile() {
    return currentFile;
  }

  /**
   * Check if a file is selected
   * @returns {boolean} True if file is selected
   */
  function hasFile() {
    return currentFile !== null;
  }

  return {
    setup,
    getFile,
    hasFile,
    clearFile
  };
})();
