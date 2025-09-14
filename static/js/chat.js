/**
 * Modern Chat Application - Clean & Simple
 * Handles chat functionality with AI girlfriend
 */

class ChatApp {
    constructor() {
        this.isDarkMode = false;
        this.isTyping = false;
        this.typingTimeout = null;
        this.soundEnabled = true;
        this.gfProfile = null;
        
        // Chat history pagination
        this.isLoadingHistory = false;
        this.hasMoreHistory = true;
        this.historyOffset = 0;
        this.historyLimit = 50;
        
        // WhatsApp-like conversation flow
        this.messageBatchTimer = null;
        this.aiMessageTimer = null;
        this.isWaitingForAI = false;
        this.batchDelay = 2000; // 2 seconds to collect messages
        this.aiMessageDelay = 1500; // 1.5 seconds between AI messages
        this.queuedMessages = []; // Messages queued while AI is responding
        this.pendingMessages = []; // Messages waiting to be sent as a batch
        
        this.initializeElements();
        this.bindEvents();
        this.loadSettings();
        this.initializeTheme();
        this.checkGFProfile();
        this.loadChatHistory();
        this.setupInfiniteScroll();
        
        // Ensure clear chat button is initialized after a short delay
        setTimeout(() => {
            this.initializeClearChatButton();
        }, 1000);
    }

    initializeElements() {
        // Chat elements
        this.chatMessages = document.getElementById('chat-messages');
        this.messageInput = document.getElementById('message-input');
        this.sendBtn = document.getElementById('send-btn');
        this.typingIndicator = document.getElementById('typing-indicator');
        
        // Header elements
        this.themeToggle = document.getElementById('theme-toggle');
        this.settingsBtn = document.getElementById('settings-btn');
        
        // Modal elements
        this.settingsModal = document.getElementById('settings-modal');
        this.closeSettings = document.getElementById('close-settings');
        this.gfProfileModal = document.getElementById('gf-profile-modal');
        this.closeGFProfile = document.getElementById('close-gf-profile');
        this.gfUpdateModal = document.getElementById('gf-update-modal');
        this.closeGFUpdate = document.getElementById('close-gf-update');
        
        // Emoji picker elements
        this.emojiBtn = document.getElementById('emoji-btn');
        this.emojiPicker = document.getElementById('emoji-picker');
        this.closeEmojiBtn = document.getElementById('close-emoji');
        this.emojiElements = document.querySelectorAll('.emoji');
        
        // Settings elements
        this.themeSelect = document.getElementById('theme-select');
        this.fontSizeSelect = document.getElementById('font-size');
        this.soundToggle = document.getElementById('sound-toggle');
        
        // GF Profile elements
        this.gfNameDisplay = document.getElementById('gf-name-display');
        this.gfNameInput = document.getElementById('gf-name');
        this.gfTraitsInput = document.getElementById('gf-traits');
        this.saveGFProfile = document.getElementById('save-gf-profile');
        this.gfNameUpdateInput = document.getElementById('gf-name-update');
        this.gfTraitsUpdateInput = document.getElementById('gf-traits-update');
        this.updateGFProfile = document.getElementById('update-gf-profile');
        this.editGFProfile = document.getElementById('edit-gf-profile');
        
        // Settings profile display elements
        this.currentGFName = document.getElementById('current-gf-name');
        this.currentGFTraits = document.getElementById('current-gf-traits');
        
        // Typing indicator element
        this.typingText = document.getElementById('typing-text');
        
        // Body element
        this.body = document.body;
    }

    bindEvents() {
        // Message sending
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Typing indicator
        this.messageInput.addEventListener('input', () => this.handleTyping());

        // Theme toggle
        this.themeToggle.addEventListener('click', () => this.toggleTheme());

        // Settings modal
        this.settingsBtn.addEventListener('click', () => this.showSettings());
        this.closeSettings.addEventListener('click', () => this.hideSettings());

        // Logout button
        this.logoutBtn = document.getElementById('logout-btn');
        if (this.logoutBtn) {
            this.logoutBtn.addEventListener('click', () => this.logout());
        }

        // Emoji picker
        this.emojiBtn.addEventListener('click', () => this.toggleEmojiPicker());
        this.closeEmojiBtn.addEventListener('click', () => this.hideEmojiPicker());
        
        // Emoji selection
        this.emojiElements.forEach(emoji => {
            emoji.addEventListener('click', () => this.selectEmoji(emoji.dataset.emoji));
        });

        // Close modals when clicking outside
        this.settingsModal.addEventListener('click', (e) => {
            if (e.target === this.settingsModal) this.hideSettings();
        });

        // Hide emoji picker when clicking outside
        document.addEventListener('click', (e) => {
            if (!this.emojiPicker.contains(e.target) && !this.emojiBtn.contains(e.target)) {
                this.hideEmojiPicker();
            }
        });

        // Settings changes
        this.themeSelect.addEventListener('change', () => this.changeTheme());
        this.fontSizeSelect.addEventListener('change', () => this.changeFontSize());
        this.soundToggle.addEventListener('change', () => this.toggleSound());
        
        // GF Profile events
        this.closeGFProfile.addEventListener('click', () => this.hideGFProfileModal());
        this.closeGFUpdate.addEventListener('click', () => this.hideGFUpdateModal());
        this.saveGFProfile.addEventListener('click', () => this.saveGFProfileData());
        this.updateGFProfile.addEventListener('click', () => this.updateGFProfileData());
        this.editGFProfile.addEventListener('click', () => this.showGFUpdateModal());
        
        // Clear chat button
        this.clearChatBtn = document.getElementById('clear-chat-btn');
        if (this.clearChatBtn) {
            this.clearChatBtn.addEventListener('click', () => this.clearChatHistory());
        }
        
        // Close modals when clicking outside
        this.gfProfileModal.addEventListener('click', (e) => {
            if (e.target === this.gfProfileModal) this.hideGFProfileModal();
        });
        this.gfUpdateModal.addEventListener('click', (e) => {
            if (e.target === this.gfUpdateModal) this.hideGFUpdateModal();
        });
    }

    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message) return;

        // Add user message to chat immediately
        this.addMessage(message, 'sent');
        this.messageInput.value = '';
        this.hideEmojiPicker();

        // Check if AI is currently responding
        if (this.isWaitingForAI) {
            // Check if this is an urgent message that should interrupt
            if (this.isUrgentMessage(message)) {
                this.interruptAIResponse();
            } else {
                // Queue the message for after AI finishes
                this.queueMessageForLater(message);
                return;
            }
        }

        // Add message to pending batch
        this.pendingMessages.push({
            message: message,
            timestamp: new Date().toISOString()
        });

        // Clear existing batch timer
        if (this.messageBatchTimer) {
            clearTimeout(this.messageBatchTimer);
        }

        // Start new batch timer
        this.messageBatchTimer = setTimeout(() => {
            this.processMessageBatch();
        }, this.batchDelay);
    }

    isUrgentMessage(message) {
        const urgentKeywords = ['no', 'wait', 'listen', 'stop', 'i mean', 'actually', 'nevermind'];
        const lowerMessage = message.toLowerCase();
        return urgentKeywords.some(keyword => lowerMessage.includes(keyword));
    }

    interruptAIResponse() {
        // Clear AI timers and stop waiting
        if (this.aiMessageTimer) {
            clearTimeout(this.aiMessageTimer);
        }
        this.isWaitingForAI = false;
        this.hideTypingIndicator();
    }

    queueMessageForLater(message) {
        // Store message to be sent after AI finishes
        if (!this.queuedMessages) {
            this.queuedMessages = [];
        }
        this.queuedMessages.push(message);
    }

    async processQueuedMessages() {
        if (this.queuedMessages && this.queuedMessages.length > 0) {
            // Process the first queued message
            const message = this.queuedMessages.shift();
            
            // Add to pending messages
            this.pendingMessages.push({
                message: message,
                timestamp: new Date().toISOString()
            });
            
            // Clear existing batch timer
            if (this.messageBatchTimer) {
                clearTimeout(this.messageBatchTimer);
            }

            // Start new batch timer for the queued message
            this.messageBatchTimer = setTimeout(() => {
                this.processMessageBatch();
            }, this.batchDelay);
        }
    }

    async processMessageBatch() {
        if (this.pendingMessages.length === 0) return;

        this.sendBtn.disabled = true;
        this.isWaitingForAI = true;

        // Show typing indicator
        this.showTypingIndicator();

        try {
            // Send all pending messages as a batch
            const response = await fetch('/chat/batch', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    messages: this.pendingMessages
                }),
                credentials: 'include'
            });

            const data = await response.json();
            
            if (response.ok && data.reply === "MESSAGE_QUEUED") {
                // Clear pending messages after successful send
                this.pendingMessages = [];
                // Start polling for AI messages
                this.startAIMessagePolling();
            } else if (data.error) {
                this.hideTypingIndicator();
                this.addMessage('Sorry, I had trouble processing that. Can you try again? 😅', 'received');
                this.isWaitingForAI = false;
            }
        } catch (error) {
            console.error('Error sending message:', error);
            this.hideTypingIndicator();
            this.addMessage('Oops! Something went wrong. Please try again later. 😔', 'received');
            this.isWaitingForAI = false;
        } finally {
            this.sendBtn.disabled = false;
        }
    }

    async startAIMessagePolling() {
        const pollForMessages = async () => {
            try {
                const response = await fetch('/chat/next-ai-message', {
                    credentials: 'include'
                });

                if (response.ok) {
                    const data = await response.json();
                    
                    if (data.message) {
                        // Add AI message with typing simulation
                        this.simulateTypingAndSend(data.message, data.timestamp);
                        
                        // If there are more messages, continue polling
                        if (data.has_more) {
                            setTimeout(pollForMessages, this.aiMessageDelay + Math.random() * 1000);
                        } else {
                            this.hideTypingIndicator();
                            this.isWaitingForAI = false;
                            
                            // Process any queued messages
                            this.processQueuedMessages();
                        }
                    } else {
                        // No more messages
                        this.hideTypingIndicator();
                        this.isWaitingForAI = false;
                    }
                } else {
                    this.hideTypingIndicator();
                    this.isWaitingForAI = false;
                }
            } catch (error) {
                console.error('Error polling for AI messages:', error);
                this.hideTypingIndicator();
                this.isWaitingForAI = false;
            }
        };

        // Start polling after a short delay
        setTimeout(pollForMessages, 1000 + Math.random() * 2000);
    }

    simulateTypingAndSend(message, timestamp) {
        // Calculate typing delay based on message length
        const typingDelay = Math.min(Math.max(message.length * 50, 1000), 3000);
        
        setTimeout(() => {
            this.hideTypingIndicator();
            this.addMessage(message, 'received', timestamp);
            
            // Show typing indicator again if there might be more messages
            if (this.isWaitingForAI) {
                setTimeout(() => {
                    this.showTypingIndicator();
                }, 500);
            }
        }, typingDelay);
    }

    addMessage(content, type, timestamp = null) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        const messageText = document.createElement('p');
        messageText.textContent = content;
        
        const messageTime = document.createElement('span');
        messageTime.className = 'timestamp';
        messageTime.textContent = timestamp || this.getCurrentTime();
        
        messageContent.appendChild(messageText);
        messageContent.appendChild(messageTime);
        messageDiv.appendChild(messageContent);
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
        
        // Play sound if enabled
        if (this.soundEnabled && type === 'received') {
            this.playNotificationSound();
        }
    }

    showTypingIndicator() {
        this.typingIndicator.classList.add('show');
        this.scrollToBottom();
    }

    hideTypingIndicator() {
        this.typingIndicator.classList.remove('show');
    }

    handleTyping() {
        if (!this.isTyping) {
            this.isTyping = true;
        }

        // Reset the batch timer when user types
        if (this.messageBatchTimer) {
            clearTimeout(this.messageBatchTimer);
        }

        // If user is typing and there's a message, restart the batch timer
        const message = this.messageInput.value.trim();
        if (message) {
            this.messageBatchTimer = setTimeout(() => {
                this.processMessageBatch();
            }, this.batchDelay);
        }

        clearTimeout(this.typingTimeout);
        this.typingTimeout = setTimeout(() => {
            this.isTyping = false;
        }, 1000);
    }

    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    getCurrentTime() {
        const now = new Date();
        return now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    toggleTheme() {
        // Toggle between light and dark, but keep auto as default
        if (this.themeSelect.value === 'auto') {
            this.themeSelect.value = this.isDarkMode ? 'light' : 'dark';
        } else {
            this.themeSelect.value = this.isDarkMode ? 'light' : 'dark';
        }
        
        this.changeTheme();
    }

    updateTheme() {
        const theme = this.isDarkMode ? 'dark' : 'light';
        this.body.setAttribute('data-theme', theme);
        
        const icon = this.themeToggle.querySelector('i');
        icon.className = this.isDarkMode ? 'fas fa-sun' : 'fas fa-moon';
    }

    changeTheme() {
        const selectedTheme = this.themeSelect.value;
        
        if (selectedTheme === 'auto') {
            this.isDarkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;
        } else {
            this.isDarkMode = selectedTheme === 'dark';
        }
        
        this.updateTheme();
        this.saveSettings();
    }

    initializeTheme() {
        const settings = JSON.parse(localStorage.getItem('chatSettings') || '{}');
        const savedTheme = settings.theme || 'auto';
        
        if (savedTheme === 'auto') {
            // Auto-detect system preference
            this.isDarkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;
        } else {
            this.isDarkMode = savedTheme === 'dark';
        }
        
        this.updateTheme();
        this.themeSelect.value = savedTheme;
    }

    toggleEmojiPicker() {
        if (this.emojiPicker.classList.contains('show')) {
            this.hideEmojiPicker();
        } else {
            this.showEmojiPicker();
        }
    }

    showEmojiPicker() {
        this.emojiPicker.classList.add('show');
        this.emojiBtn.style.background = 'var(--bg-tertiary)';
        this.emojiBtn.style.color = 'var(--text-primary)';
    }

    hideEmojiPicker() {
        this.emojiPicker.classList.remove('show');
        this.emojiBtn.style.background = '';
        this.emojiBtn.style.color = '';
    }

    selectEmoji(emoji) {
        this.messageInput.value += emoji;
        this.messageInput.focus();
        this.hideEmojiPicker();
        
        // Add subtle animation
        this.emojiBtn.style.transform = 'scale(1.1)';
        setTimeout(() => {
            this.emojiBtn.style.transform = '';
        }, 150);
    }

    showSettings() {
        // Update profile display in settings when opening
        this.updateSettingsProfileDisplay(this.gfProfile);
        
        // Ensure clear chat button is properly initialized
        this.clearChatBtn = document.getElementById('clear-chat-btn');
        if (this.clearChatBtn && !this.clearChatBtn.hasAttribute('data-listener-added')) {
            this.clearChatBtn.addEventListener('click', () => this.clearChatHistory());
            this.clearChatBtn.setAttribute('data-listener-added', 'true');
        }
        
        this.settingsModal.classList.add('show');
    }

    hideSettings() {
        this.settingsModal.classList.remove('show');
    }

    changeFontSize() {
        const fontSize = this.fontSizeSelect.value;
        this.body.className = `font-${fontSize}`;
        this.saveSettings();
    }

    toggleSound() {
        this.soundEnabled = this.soundToggle.checked;
        this.saveSettings();
    }

    playNotificationSound() {
        // Simple notification sound using Web Audio API
        if (this.soundEnabled) {
            try {
                const audioContext = new (window.AudioContext || window.webkitAudioContext)();
                const oscillator = audioContext.createOscillator();
                const gainNode = audioContext.createGain();
                
                oscillator.connect(gainNode);
                gainNode.connect(audioContext.destination);
                
                oscillator.frequency.setValueAtTime(800, audioContext.currentTime);
                oscillator.frequency.setValueAtTime(600, audioContext.currentTime + 0.1);
                
                gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);
                
                oscillator.start(audioContext.currentTime);
                oscillator.stop(audioContext.currentTime + 0.2);
            } catch (error) {
                console.log('Audio not supported');
            }
        }
    }

    loadSettings() {
        const settings = JSON.parse(localStorage.getItem('chatSettings') || '{}');
        
        if (settings.fontSize) {
            this.fontSizeSelect.value = settings.fontSize;
            this.body.className = `font-${settings.fontSize}`;
        }
        
        if (settings.soundEnabled !== undefined) {
            this.soundEnabled = settings.soundEnabled;
            this.soundToggle.checked = this.soundEnabled;
        }
        
        if (settings.theme) {
            this.themeSelect.value = settings.theme;
        }
    }

    saveSettings() {
        const settings = {
            theme: this.themeSelect.value,
            fontSize: this.fontSizeSelect.value,
            soundEnabled: this.soundEnabled
        };
        
        localStorage.setItem('chatSettings', JSON.stringify(settings));
    }

    async logout() {
        if (confirm('Are you sure you want to logout?')) {
            try {
                await fetch('/logout', {
                    method: 'POST',
                    credentials: 'include'
                });
                window.location.href = '/login';
            } catch (error) {
                console.error('Logout error:', error);
                // Force redirect even if logout fails
                window.location.href = '/login';
            }
        }
    }

    async checkGFProfile() {
        try {
            const response = await fetch('/gf-profile', {
                credentials: 'include'
            });
            const data = await response.json();
            
            if (data.name) {
                this.gfProfile = data;
                this.updateGFNameDisplay(data.name);
                this.updateSettingsProfileDisplay(data);
                // Update welcome message with correct name
                this.updateWelcomeMessage(data.name);
            } else {
                // User doesn't have a profile yet - show popup immediately
                this.gfProfile = null;
                this.updateGFNameDisplay("Your AI Girlfriend");
                this.updateSettingsProfileDisplay(null);
                // Show profile creation modal immediately for new users
                setTimeout(() => {
                    this.showGFProfileModal();
                }, 500); // Small delay to ensure page is fully loaded
            }
        } catch (error) {
            console.error('Error checking GF profile:', error);
        }
    }

    clearWelcomeMessage() {
        const welcomeMessage = document.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
    }

    updateWelcomeMessage(name) {
        const welcomeMessage = document.querySelector('.welcome-message .message-content p');
        if (welcomeMessage) {
            if (name && name !== "Your AI Girlfriend") {
                welcomeMessage.textContent = `Hi there! I'm ${name} 💕 How are you doing today?`;
            } else {
                welcomeMessage.textContent = `Hi there! I'm your AI girlfriend 💕 Create my profile to start chatting!`;
            }
        } else {
            // If no welcome message exists, add one
            this.addWelcomeMessage();
        }
    }

    updateGFNameDisplay(name) {
        if (this.gfNameDisplay) {
            this.gfNameDisplay.textContent = `${name} 💖`;
        }
        // Also update typing indicator
        this.updateTypingIndicator(name);
    }

    updateTypingIndicator(gfName) {
        if (this.typingText) {
            if (gfName && gfName !== "Your AI Girlfriend") {
                this.typingText.textContent = `${gfName} is typing...`;
            } else {
                this.typingText.textContent = "Your AI girlfriend is typing...";
            }
        }
    }

    updateSettingsProfileDisplay(profile) {
        if (this.currentGFName && this.currentGFTraits) {
            if (profile && profile.name) {
                this.currentGFName.textContent = profile.name;
                this.currentGFTraits.textContent = profile.key_factors;
                // Show the profile section
                const profileDisplay = document.getElementById('gf-profile-display');
                if (profileDisplay) {
                    profileDisplay.style.display = 'block';
                }
            } else {
                this.currentGFName.textContent = "Not set";
                this.currentGFTraits.textContent = "Create your girlfriend profile to get started!";
                // Show the profile section even when not set
                const profileDisplay = document.getElementById('gf-profile-display');
                if (profileDisplay) {
                    profileDisplay.style.display = 'block';
                }
            }
        }
    }

    showGFProfileModal() {
        this.gfProfileModal.classList.add('show');
    }

    hideGFProfileModal() {
        this.gfProfileModal.classList.remove('show');
    }

    showGFUpdateModal() {
        if (this.gfProfile) {
            this.gfNameUpdateInput.value = this.gfProfile.name;
            this.gfTraitsUpdateInput.value = this.gfProfile.key_factors;
        }
        this.gfUpdateModal.classList.add('show');
        this.hideSettings();
    }

    hideGFUpdateModal() {
        this.gfUpdateModal.classList.remove('show');
    }

    async saveGFProfileData() {
        const name = this.gfNameInput.value.trim();
        const traits = this.gfTraitsInput.value.trim();

        if (!name || !traits) {
            alert('Please fill in both name and personality traits.');
            return;
        }

        try {
            const response = await fetch('/gf-profile', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                credentials: 'include',
                body: JSON.stringify({
                    name: name,
                    key_factors: traits
                })
            });

            const data = await response.json();

            if (response.ok) {
                this.gfProfile = { name, key_factors: traits };
                this.updateGFNameDisplay(name);
                this.updateSettingsProfileDisplay(this.gfProfile);
                this.hideGFProfileModal();
                // Clear existing welcome message and add new one
                this.clearWelcomeMessage();
                this.addMessage(`Hi there! I'm ${name} 💕 How are you doing today?`, 'received');
            } else {
                alert(data.detail || 'Error saving profile');
            }
        } catch (error) {
            console.error('Error saving GF profile:', error);
            alert('Error saving profile. Please try again.');
        }
    }

    async updateGFProfileData() {
        const name = this.gfNameUpdateInput.value.trim();
        const traits = this.gfTraitsUpdateInput.value.trim();

        if (!name || !traits) {
            alert('Please fill in both name and personality traits.');
            return;
        }

        try {
            const response = await fetch('/gf-profile', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                credentials: 'include',
                body: JSON.stringify({
                    name: name,
                    key_factors: traits
                })
            });

            const data = await response.json();

            if (response.ok) {
                this.gfProfile = { name, key_factors: traits };
                this.updateGFNameDisplay(name);
                this.updateSettingsProfileDisplay(this.gfProfile);
                this.hideGFUpdateModal();
                alert('Profile updated successfully!');
            } else {
                alert(data.detail || 'Error updating profile');
            }
        } catch (error) {
            console.error('Error updating GF profile:', error);
            alert('Error updating profile. Please try again.');
        }
    }

    async loadChatHistory() {
        if (this.isLoadingHistory || !this.hasMoreHistory) {
            return;
        }

        this.isLoadingHistory = true;

        try {
            const response = await fetch(`/chat/history?limit=${this.historyLimit}&offset=${this.historyOffset}`, {
                credentials: 'include'
            });

            if (response.ok) {
                const data = await response.json();
                
                if (data.messages && data.messages.length > 0) {
                    // Add messages to chat (in reverse order to maintain chronological order)
                    const messagesToAdd = data.messages.reverse();
                    
                    // Clear welcome message if it exists
                    this.clearWelcomeMessage();
                    
                    // Add messages to the beginning of the chat
                    messagesToAdd.forEach(msg => {
                        const messageType = msg.role === 'user' ? 'sent' : 'received';
                        this.addMessageToHistory(msg.content, messageType, msg.timestamp);
                    });
                    
                    this.historyOffset += data.messages.length;
                    this.hasMoreHistory = data.has_more;
                } else {
                    this.hasMoreHistory = false;
                }
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        } finally {
            this.isLoadingHistory = false;
        }
    }

    addMessageToHistory(content, type, timestamp) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        const messageText = document.createElement('p');
        messageText.textContent = content;
        
        const messageTime = document.createElement('span');
        messageTime.className = 'timestamp';
        messageTime.textContent = this.formatTimestamp(timestamp);
        
        messageContent.appendChild(messageText);
        messageContent.appendChild(messageTime);
        messageDiv.appendChild(messageContent);
        
        // Insert at the beginning of chat messages (before welcome message if it exists)
        const welcomeMessage = document.querySelector('.welcome-message');
        if (welcomeMessage) {
            this.chatMessages.insertBefore(messageDiv, welcomeMessage);
        } else {
            this.chatMessages.insertBefore(messageDiv, this.chatMessages.firstChild);
        }
    }

    formatTimestamp(timestamp) {
        if (!timestamp) return this.getCurrentTime();
        
        const date = new Date(timestamp);
        const now = new Date();
        const diffInHours = (now - date) / (1000 * 60 * 60);
        
        if (diffInHours < 24) {
            return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        } else {
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        }
    }

    async clearChatHistory() {
        if (confirm('Are you sure you want to clear all chat history? This action cannot be undone.')) {
            try {
                const response = await fetch('/chat/clear', {
                    method: 'POST',
                    credentials: 'include'
                });

                if (response.ok) {
                    // Clear the chat messages container
                    this.chatMessages.innerHTML = '';
                    
                    // Reset pagination
                    this.historyOffset = 0;
                    this.hasMoreHistory = true;
                    
                    // Add welcome message back
                    this.addWelcomeMessage();
                    
                    alert('Chat history cleared successfully!');
                } else {
                    alert('Error clearing chat history. Please try again.');
                }
            } catch (error) {
                console.error('Error clearing chat history:', error);
                alert('Error clearing chat history. Please try again.');
            }
        }
    }

    addWelcomeMessage() {
        const welcomeDiv = document.createElement('div');
        welcomeDiv.className = 'welcome-message';
        
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message received';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        const messageText = document.createElement('p');
        if (this.gfProfile && this.gfProfile.name) {
            messageText.textContent = `Hi there! I'm ${this.gfProfile.name} 💕 How are you doing today?`;
        } else {
            messageText.textContent = `Hi there! I'm your AI girlfriend 💕 Create my profile to start chatting!`;
        }
        
        const messageTime = document.createElement('span');
        messageTime.className = 'timestamp';
        messageTime.textContent = 'Just now';
        
        messageContent.appendChild(messageText);
        messageContent.appendChild(messageTime);
        messageDiv.appendChild(messageContent);
        welcomeDiv.appendChild(messageDiv);
        
        this.chatMessages.appendChild(welcomeDiv);
    }

    // Add scroll event listener for infinite scroll
    setupInfiniteScroll() {
        this.chatMessages.addEventListener('scroll', () => {
            if (this.chatMessages.scrollTop === 0 && this.hasMoreHistory && !this.isLoadingHistory) {
                this.loadChatHistory();
            }
        });
    }

    // Initialize clear chat button with multiple attempts
    initializeClearChatButton() {
        this.clearChatBtn = document.getElementById('clear-chat-btn');
        
        if (this.clearChatBtn) {
            // Remove any existing listeners
            this.clearChatBtn.removeEventListener('click', this.clearChatHistory);
            
            // Add new listener
            this.clearChatBtn.addEventListener('click', () => {
                this.clearChatHistory();
            });
        } else {
            // Retry after another delay
            setTimeout(() => {
                this.initializeClearChatButton();
            }, 2000);
        }
    }
}

// Initialize chat app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new ChatApp();
});

// Add font size styles
const style = document.createElement('style');
style.textContent = `
    .font-small {
        font-size: 0.875rem;
    }
    .font-small .message-content p {
        font-size: 0.875rem;
    }
    .font-large {
        font-size: 1.125rem;
    }
    .font-large .message-content p {
        font-size: 1.125rem;
    }
`;
document.head.appendChild(style);
