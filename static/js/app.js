// Pedestrian Light Controller - Frontend JavaScript

// Socket.IO connection
let socket = null;
let currentMode = null;
let currentConfig = {};

// Mode descriptions
const MODE_DESCRIPTIONS = {
    1: 'Off',
    2: 'Hand Only',
    3: 'Man Only',
    4: 'Hand/Man Alternate',
    5: 'Full Cycle'
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeSocket();
    setupModeButtons();
    setupConfigForms();
    loadCurrentConfig();
});

// Initialize WebSocket connection
function initializeSocket() {
    socket = io('/lights');

    socket.on('connect', function() {
        console.log('Connected to server');
        updateConnectionStatus(true);
        socket.emit('request_status');
    });

    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        updateConnectionStatus(false);
    });

    socket.on('status_update', function(data) {
        console.log('Status update:', data);
        updateLightDisplay(data);
        updateStatusText(data);
        currentMode = data.mode;
        highlightActiveMode(data.mode);
    });
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const indicator = document.getElementById('status-indicator');
    const text = document.getElementById('status-text');

    if (connected) {
        indicator.classList.add('connected');
        text.textContent = 'Connected';
    } else {
        indicator.classList.remove('connected');
        text.textContent = 'Disconnected';
    }
}

// Update light display based on status
function updateLightDisplay(status) {
    const handLight = document.getElementById('hand-light');
    const manLight = document.getElementById('man-light');

    // Update hand light
    if (status.hand_active) {
        handLight.classList.add('active');
    } else {
        handLight.classList.remove('active');
    }

    // Update man light
    if (status.man_active) {
        manLight.classList.add('active');
    } else {
        manLight.classList.remove('active');
    }

    // Add blinking animation if in blinking state
    if (status.light_state === 'hand_blinking') {
        handLight.classList.add('blinking');
    } else {
        handLight.classList.remove('blinking');
    }

    // Man light doesn't have a blinking animation in CSS, but we handle it via status updates
}

// Update status text
function updateStatusText(status) {
    const modeElement = document.getElementById('current-mode');
    const stateElement = document.getElementById('current-state');

    const modeDesc = MODE_DESCRIPTIONS[status.mode] || 'Unknown';
    modeElement.textContent = `${status.mode} - ${modeDesc}`;

    // Format state text
    const stateText = status.light_state
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
    stateElement.textContent = stateText;
}

// Set up mode button click handlers
function setupModeButtons() {
    const modeButtons = document.querySelectorAll('.mode-button');

    modeButtons.forEach(button => {
        button.addEventListener('click', function() {
            const mode = parseInt(this.dataset.mode);
            changeMode(mode);
            showConfigPanel(mode);
        });
    });
}

// Highlight active mode button
function highlightActiveMode(mode) {
    const modeButtons = document.querySelectorAll('.mode-button');

    modeButtons.forEach(button => {
        if (parseInt(button.dataset.mode) === mode) {
            button.classList.add('active');
        } else {
            button.classList.remove('active');
        }
    });
}

// Change operating mode
function changeMode(mode) {
    const config = currentConfig[`mode_${mode}`] || {};

    fetch('/api/mode', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            mode: mode,
            config: config
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            showNotification(data.error, 'error');
        } else {
            showNotification(`Mode changed to ${MODE_DESCRIPTIONS[mode]}`, 'success');
            currentMode = mode;
        }
    })
    .catch(error => {
        console.error('Error changing mode:', error);
        showNotification('Failed to change mode', 'error');
    });
}

// Show configuration panel for a mode
function showConfigPanel(mode) {
    const configContent = document.getElementById('config-content');
    const templateId = `config-mode-${mode}`;
    const template = document.getElementById(templateId);

    if (template) {
        const clone = template.content.cloneNode(true);
        configContent.innerHTML = '';
        configContent.appendChild(clone);

        // Populate with current values
        populateConfigForm(mode);

        // Set up form submission
        const form = configContent.querySelector('.config-form');
        if (form) {
            form.addEventListener('submit', function(e) {
                e.preventDefault();
                submitConfigForm(mode, this);
            });
        }

        // Set up dynamic form behavior
        setupDynamicFormBehavior(mode);
    }
}

// Populate configuration form with current values
function populateConfigForm(mode) {
    const modeKey = `mode_${mode}`;
    const config = currentConfig[modeKey] || {};

    // Set form values based on current config
    Object.keys(config).forEach(key => {
        const input = document.getElementById(`mode${mode}-${key.replace(/_/g, '-')}`);
        if (input) {
            if (input.type === 'checkbox') {
                input.checked = config[key];
            } else {
                input.value = config[key];
            }
        }
    });
}

// Set up dynamic form behavior (show/hide fields based on checkboxes)
function setupDynamicFormBehavior(mode) {
    // Mode 2 & 3: Show blink config when steady is unchecked
    if (mode === 2 || mode === 3) {
        const steadyCheckbox = document.getElementById(`mode${mode}-steady`);
        const blinkConfig = document.getElementById(`mode${mode}-blink-config`);

        if (steadyCheckbox && blinkConfig) {
            steadyCheckbox.addEventListener('change', function() {
                blinkConfig.style.display = this.checked ? 'none' : 'block';
            });

            // Trigger initial state
            blinkConfig.style.display = steadyCheckbox.checked ? 'none' : 'block';
        }
    }

    // Mode 4: Show blink config when blink checkboxes are checked
    if (mode === 4) {
        const handBlinkCheckbox = document.getElementById('mode4-hand-blink');
        const handBlinkConfig = document.getElementById('mode4-hand-blink-config');
        const manBlinkCheckbox = document.getElementById('mode4-man-blink');
        const manBlinkConfig = document.getElementById('mode4-man-blink-config');

        if (handBlinkCheckbox && handBlinkConfig) {
            handBlinkCheckbox.addEventListener('change', function() {
                handBlinkConfig.style.display = this.checked ? 'block' : 'none';
            });
            handBlinkConfig.style.display = handBlinkCheckbox.checked ? 'block' : 'none';
        }

        if (manBlinkCheckbox && manBlinkConfig) {
            manBlinkCheckbox.addEventListener('change', function() {
                manBlinkConfig.style.display = this.checked ? 'block' : 'none';
            });
            manBlinkConfig.style.display = manBlinkCheckbox.checked ? 'block' : 'none';
        }
    }
}

// Set up configuration form handlers
function setupConfigForms() {
    // Forms are set up dynamically in showConfigPanel
}

// Submit configuration form
function submitConfigForm(mode, form) {
    const formData = new FormData(form);
    const config = {};

    // Convert form data to config object
    for (let [key, value] of formData.entries()) {
        // Handle checkboxes
        const input = form.querySelector(`[name="${key}"]`);
        if (input && input.type === 'checkbox') {
            config[key] = input.checked;
        } else {
            // Convert numbers
            const numValue = parseFloat(value);
            config[key] = isNaN(numValue) ? value : numValue;
        }
    }

    // Add unchecked checkboxes (they don't appear in FormData)
    form.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
        if (!formData.has(checkbox.name)) {
            config[checkbox.name] = false;
        }
    });

    console.log('Submitting config:', config);

    fetch('/api/config', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            mode: mode,
            config: config
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            showNotification(data.error, 'error');
        } else {
            showNotification('Configuration updated successfully', 'success');

            // Update local config cache
            currentConfig[`mode_${mode}`] = config;

            // If this is the current mode, switch to apply changes
            if (currentMode === mode) {
                changeMode(mode);
            }
        }
    })
    .catch(error => {
        console.error('Error updating config:', error);
        showNotification('Failed to update configuration', 'error');
    });
}

// Load current configuration from server
function loadCurrentConfig() {
    fetch('/api/config')
        .then(response => response.json())
        .then(data => {
            console.log('Loaded config:', data);
            currentConfig = data.modes || {};
            currentMode = data.current_mode;

            // Show config for current mode
            if (currentMode) {
                highlightActiveMode(currentMode);
                showConfigPanel(currentMode);
            }
        })
        .catch(error => {
            console.error('Error loading config:', error);
        });
}

// Show notification message
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;

    document.body.appendChild(notification);

    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.opacity = '0';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}
