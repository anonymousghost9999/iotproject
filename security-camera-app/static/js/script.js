document.addEventListener('DOMContentLoaded', function() {
    // Elements
    const modeSelectors = document.querySelectorAll('.mode-selector');
    const triggerManualBtn = document.getElementById('triggerManualCapture');
    const captureStatus = document.getElementById('captureStatus');
    const cameraFeed = document.getElementById('cameraFeed');
    const refreshImageBtn = document.getElementById('refreshImageBtn');
    const testNotificationBtn = document.getElementById('testNotificationBtn');
    const setHighAlertBtn = document.getElementById('setHighAlertBtn');
    
    // Event listeners for mode selection
    modeSelectors.forEach(selector => {
        selector.addEventListener('click', function() {
            const mode = this.dataset.mode;
            const radioInput = this.querySelector('input[type="radio"]');
            
            // Select the radio button
            radioInput.checked = true;
            
            // Send mode change request
            changeSecurityMode(mode);
        });
    });
    
    // Manual capture button
    if (triggerManualBtn) {
        triggerManualBtn.addEventListener('click', function() {
            triggerManualCapture();
        });
    }
    
    // Refresh image button
    if (refreshImageBtn) {
        refreshImageBtn.addEventListener('click', function() {
            refreshImage();
        });
    }
    
    // Test notification button
    if (testNotificationBtn) {
        testNotificationBtn.addEventListener('click', function() {
            if (Notification.permission !== 'granted') {
                Notification.requestPermission();
            } else {
                new Notification('Security System Test', {
                    body: 'This is a test notification from your security system.',
                    icon: '/static/images/security-icon.png'
                });
            }
        });
    }
    
    // Set high alert button
    if (setHighAlertBtn) {
        setHighAlertBtn.addEventListener('click', function() {
            changeSecurityMode('high');
            // Find and select the high mode radio button
            const radioInput = document.getElementById('modeHigh');
            if (radioInput) {
                radioInput.checked = true;
            }
        });
    }
    
    // Request notification permission on page load
    if (Notification.permission !== 'granted' && Notification.permission !== 'denied') {
        Notification.requestPermission();
    }
    
    /**
     * Change the security mode
     * @param {string} mode - The security mode to change to ('off', 'low', 'high')
     */
    function changeSecurityMode(mode) {
        fetch('/mode', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ mode: mode })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                showToast(`Security mode changed to ${mode.toUpperCase()}`);
                
                // Update the UI to reflect the new mode
                document.querySelector('.alert').className = `alert alert-${data.mode_info.color}`;
                
                const securityIndicator = document.querySelector('.security-indicator');
                securityIndicator.className = `security-indicator me-3 bg-${data.mode_info.color}`;
                
                const iconElement = securityIndicator.querySelector('i');
                iconElement.className = `fas fa-${data.mode_info.icon}`;
                
                // Update the mode text
                const modeTextElement = document.querySelector('.alert h5 strong');
                if (modeTextElement) {
                    modeTextElement.textContent = mode.toUpperCase();
                }
                
                const modeDescElement = document.querySelector('.alert p');
                if (modeDescElement) {
                    modeDescElement.textContent = data.mode_info.description;
                }
            } else {
                showToast('Failed to change security mode', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error changing security mode', 'error');
        });
    }
    
    /**
     * Trigger a manual image capture
     */
    function triggerManualCapture() {
        // Update UI to show loading state
        if (captureStatus) {
            captureStatus.innerHTML = `<i class="fas fa-spinner fa-spin me-1"></i> Capturing image...`;
        }
        
        if (triggerManualBtn) {
            triggerManualBtn.disabled = true;
        }
        
        fetch('/manual', {
            method: 'POST'
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                showToast('Image capture triggered');
                
                // Wait a bit for the image to be processed
                setTimeout(refreshImage, 3000);
            } else {
                showToast('Failed to trigger capture', 'error');
                resetCaptureUI();
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error triggering capture', 'error');
            resetCaptureUI();
        });
    }
    
    /**
     * Refresh the camera feed image
     */
    function refreshImage() {
        if (cameraFeed) {
            // Add a random parameter to force refresh
            const timestamp = new Date().getTime();
            cameraFeed.src = `/latest.jpg?t=${timestamp}`;
            
            // Update timestamp display
            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    const timestampElement = document.getElementById('imageTimestamp');
                    if (timestampElement && data.last_capture) {
                        const date = new Date(data.last_capture);
                        timestampElement.textContent = date.toLocaleString();
                    }
                    
                    // Reset UI
                    resetCaptureUI();
                    
                    // Show toast
                    showToast('Image refreshed');
                    
                    // Reload the page to get updated detection results
                    setTimeout(() => {
                        window.location.reload();
                    }, 1000);
                })
                .catch(error => {
                    console.error('Error fetching status:', error);
                    resetCaptureUI();
                });
        }
    }
    
    /**
     * Reset capture UI elements
     */
    function resetCaptureUI() {
        if (captureStatus) {
            captureStatus.innerHTML = `<i class="fas fa-check-circle me-1"></i> Ready for capture`;
        }
        
        if (triggerManualBtn) {
            triggerManualBtn.disabled = false;
        }
    }
    
    /**
     * Show a toast notification
     * @param {string} message - The message to display
     * @param {string} type - The type of toast ('success', 'error', 'warning')
     */
    function showToast(message, type = 'success') {
        // Create toast container if it doesn't exist
        let toastContainer = document.querySelector('.toast-container');
        
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }
        
        // Create toast element
        const toastId = `toast-${Date.now()}`;
        const toastHtml = `
            <div id="${toastId}" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header ${type === 'error' ? 'bg-danger text-white' : 
                                         type === 'warning' ? 'bg-warning' : 'bg-success text-white'}">
                    <strong class="me-auto">
                        <i class="fas fa-${type === 'error' ? 'exclamation-triangle' : 
                                         type === 'warning' ? 'exclamation-circle' : 'check-circle'}"></i>
                        Security System
                    </strong>
                    <small>just now</small>
                    <button type="button" class="btn-close ${type !== 'warning' ? 'btn-close-white' : ''}" 
                            data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            </div>
        `;
        
        // Add toast to container
        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        // Initialize and show the toast
        const toastElement = document.getElementById(toastId);
        const toast = new bootstrap.Toast(toastElement, {
            autohide: true,
            delay: 3000
        });
        
        toast.show();
        
        // Remove toast after it's hidden
        toastElement.addEventListener('hidden.bs.toast', function() {
            toastElement.remove();
        });
    }
    
    // Auto-refresh the camera feed every 30 seconds
    setInterval(function() {
        if (cameraFeed) {
            // Only refresh if the page is visible
            if (!document.hidden) {
                const timestamp = new Date().getTime();
                cameraFeed.src = `/latest.jpg?t=${timestamp}`;
            }
        }
    }, 30000);
});
