/*
 * Forest Shuffle Client-Side Script
 *
 * This script manages all the client-side logic for the game. It communicates
 * with the server via a WebSocket connection to send player actions and receive
 * game state updates.
 *
 * Architecture:
 * - A single WebSocket (`socket`) handles all server communication.
 * - The `socket.onmessage` function is the central hub for receiving updates. It
 *   parses messages from the server and calls the appropriate rendering or
 *   state-update functions.
 * - Game state is stored in global variables (e.g., `myHand`, `myForest`, `playState`).
 * - Rendering functions (e.g., `renderHand`, `renderForest`) are responsible for
 *   updating the DOM to reflect the current game state.
 * - Event handlers (`handleHandClick`, `handleSlotClick`) capture user input and
 *   translate it into actions to be sent to the server.
 */
const socket = new WebSocket('ws://' + window.location.host);
let myRoom = '';
let myName = '';
let isHost = false;
let pendingRoom = null;
let players = [];
let myHand = [];
let myForest = []; // Local cache of your forest to render placement slots
let currentPhase = '';
let isMyTurn = false;
let selectedHandIndex = null; // Tracks which card is currently selected to play
let playState = null; // null | 'selecting_location' | 'selecting_payment' | 'action_*'
let selectedPayment = []; // Hand indices chosen as cost payment
let targetTreeIndex = null; // Saved dwelling target tree
let targetPosition = null; // Saved dwelling target position
let pendingAction = null; // Server's pending action data
let actionSelectedCard = null; // Card index selected during action_play_dwelling
let lastWinterLeft = 3; // Track winter cards remaining to detect draws

var sounds = {
    draw: new Audio('audio/draw.mp3'),
    shuffle: new Audio('audio/shuffle.mp3')
};

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── WEBSOCKET COMMUNICATION ───
// This section handles the raw WebSocket events. `onopen` establishes the
// connection, `onclose` handles disconnection, and `onmessage` is the main
// dispatcher that processes all incoming data from the server.
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

socket.onopen = function() {
    if (pendingRoom) {
        socket.send(JSON.stringify({ type: 'join', room: pendingRoom, name: myName }));
        pendingRoom = null;
    }
};

socket.onclose = function() {
    alert('Disconnected from server');
};

socket.onmessage = function(event) {
    var data = JSON.parse(event.data);

    if (data.type === 'joined') {
        isHost = data.host;
        document.getElementById('join-screen').style.display = 'none';
        document.getElementById('lobby-screen').style.display = 'block';
        document.getElementById('room-code-display').textContent = myRoom;
        document.getElementById('start-btn').style.display = isHost ? 'block' : 'none';

        // Add expansion options for the host
        var startBtn = document.getElementById('start-btn');
        if (isHost) {
            if (!document.getElementById('expansion-options')) {
                var expansionDiv = document.createElement('div');
                expansionDiv.id = 'expansion-options';
                expansionDiv.style.marginTop = '20px';
                expansionDiv.innerHTML = `
                    <div class="section-label">Expansions</div>
                    <label style="margin-right: 15px;"><input type="checkbox" id="exp-alpine"> Alpine</label>
                    <label><input type="checkbox" id="exp-woodland"> Woodland</label>
                `;
                // Insert before the start button
                startBtn.parentNode.insertBefore(expansionDiv, startBtn);
            }
        }
    }

    if (data.type === 'player_list') {
        players = data.players;
        var count = data.players.length;
        var list = document.getElementById('player-list');
        list.innerHTML = '';
        data.players.forEach(function(name) {
            var li = document.createElement('li');
            li.textContent = name + (name === data.host ? ' (host)' : '');
            list.appendChild(li);
        });
        if (isHost) {
            var btn = document.getElementById('start-btn');
            if (count >= 2) { btn.disabled = false; btn.textContent = 'Start Game'; }
            else { btn.disabled = true; btn.textContent = 'Need at least 2 players'; }
        }
        var waitingEl = document.getElementById('waiting-text');
        if (count >= 2 && !isHost) waitingEl.textContent = 'Waiting for host to start';
        else if (count < 2) waitingEl.textContent = 'Waiting for players';
        else if (isHost) waitingEl.textContent = '';
    }

    if (data.type === 'game_started') {
        document.getElementById('lobby-screen').style.display = 'none';
        document.getElementById('game-screen').style.display = 'block';
        document.querySelector('.container').style.display = 'none';
        document.getElementById('game-over-overlay').style.display = 'none';
        document.getElementById('hand-tray').style.display = '';
        resetPlayState();
        lastWinterLeft = 3;
        renderGameBoard(data.players || players);
        playSound('shuffle');
    }

    if (data.type === 'game_over') {
        showGameOver(data);
    }

    if (data.type === 'turn_update') {
        currentPhase = data.phase;
        isMyTurn = data.is_your_turn;
        updateActionBar(data);
    }

    if (data.type === 'hand_update') {
        myHand = data.hand;
        // Only reset play state if we're NOT in an action prompt flow
        if (!playState || !playState.startsWith('action_')) {
            resetPlayState();
        }
        renderHand();
    }

    if (data.type === 'discard_update') {
        renderDiscard(data.discard);
    }

    if (data.type === 'forest_update') {
        if (data.player === myName) {
            myForest = data.forest; // Update local cache
        }
        renderForest(data.player, data.forest);
    }

    if (data.type === 'score_update') {
        updateScores(data.scores);
    }

    if (data.type === 'cave_update') {
        updateCaves(data.counts);
    }

    if (data.type === 'deck_update') {
        var el = document.getElementById('deck-count');
        if (el) el.textContent = 'Deck: ' + data.count;
        var winterEl = document.getElementById('winter-count');
        if (winterEl) winterEl.textContent = data.winter_left;

        if (data.winter_left < lastWinterLeft) {
            showWinterBanner(3 - data.winter_left);
        }
        lastWinterLeft = data.winter_left;
    }

    if (data.type === 'action_prompt') {
        handleActionPrompt(data);
    }

    if (data.type === 'redraw_offer') {
        handleRedrawOffer(data);
    }

    if (data.type === 'error') {
        alert(data.message);
    }
};


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── LOBBY & ROOM MANAGEMENT ───
// These functions are used on the initial join screen and in the lobby. They
// handle creating and joining rooms, entering a player name, and starting the
// game (for the host).
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

function generateCode() {
    var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    var code = '';
    for (var i = 0; i < 5; i++) code += chars[Math.floor(Math.random() * chars.length)];
    return code;
}

function getName() {
    var name = document.getElementById('nameInput').value.trim();
    if (!name) { document.getElementById('nameInput').focus(); return null; }
    return name;
}

function createRoom() {
    var name = getName(); if (!name) return;
    myName = name; enterRoom(generateCode());
}

function joinRoom() {
    var name = getName(); if (!name) return;
    myName = name;
    var code = document.getElementById('roomInput').value.trim();
    if (!code) return;
    enterRoom(code);
}

function enterRoom(roomCode) {
    myRoom = roomCode;
    if (socket.readyState === WebSocket.OPEN)
        socket.send(JSON.stringify({ type: 'join', room: roomCode, name: myName }));
    else
        pendingRoom = roomCode;
}

function startGame() {
    const expansions = [];
    if (document.getElementById('exp-alpine') && document.getElementById('exp-alpine').checked) {
        expansions.push('alpine');
    }
    if (document.getElementById('exp-woodland') && document.getElementById('exp-woodland').checked) {
        expansions.push('woodland');
    }
    socket.send(JSON.stringify({ type: 'start_game', room: myRoom, expansions: expansions }));
}

document.getElementById('roomInput').addEventListener('keydown', function(e) {
    if (e.key === 'Enter') joinRoom();
});


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── ACTION BAR & TURN MANAGEMENT ───
// The "Action Bar" is the sticky element at the top of the screen that displays
// whose turn it is and what actions are available (e.g., "Draw Cards", "Cancel").
// These functions update the action bar's text and buttons based on the current
// game phase and player turn.
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

var lastTurnData = null;

function updateActionBar(turnData) {
    lastTurnData = turnData;

    var text = document.getElementById('action-text');
    var btnInitial = document.getElementById('btn-draw-initial');
    var btnDeck = document.getElementById('btn-draw-deck');
    var hintDiscard = document.getElementById('hint-discard');
    var cancelBtn = document.getElementById('btn-cancel-play');
    var skipBtn = document.getElementById('btn-skip-action');

    btnInitial.style.display = 'none';
    btnDeck.style.display = 'none';
    hintDiscard.style.display = 'none';
    if (cancelBtn) cancelBtn.style.display = 'none';
    if (skipBtn) skipBtn.style.display = 'none';

    // If in a play flow, show play-state action bar instead
    if (playState) {
        updateActionBarForPlayState();
        return;
    }

    if (!isMyTurn) {
        text.textContent = turnData.current_player + "'s turn";
        return;
    }

    if (turnData.phase === 'initial_draw') {
        text.textContent = 'Your turn — draw your starting hand';
        btnInitial.style.display = 'inline-block';
    } else if (turnData.phase === 'main_game') {
        var drawn = turnData.draws_remaining || 0;
        if (drawn === 0) {
            text.textContent = 'Your turn — draw 2 cards or click a hand card to play it';
            btnDeck.style.display = 'inline-block';
            hintDiscard.style.display = 'inline';
        } else {
            text.textContent = 'Draw ' + (2 - drawn) + ' more card' + (drawn === 1 ? '' : 's');
            btnDeck.style.display = 'inline-block';
            hintDiscard.style.display = 'inline';
        }
    }
}


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── GAME OVER & PLAY AGAIN ───
// These functions handle the end of the game. They display the final scores in
// an overlay and provide options for the host to start a new game or for players
// to return to the lobby.
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

function showGameOver(data) {
    var overlay = document.getElementById('game-over-overlay');
    var winnerEl = document.getElementById('game-over-winner');
    var scoresEl = document.getElementById('game-over-scores');
    var playAgainBtn = document.getElementById('btn-play-again');

    winnerEl.textContent = data.winner + ' wins!';

    // Sort scores descending
    var sorted = Object.entries(data.scores).sort(function(a, b) { return b[1] - a[1]; });
    scoresEl.innerHTML = '';
    sorted.forEach(function(entry) {
        var row = document.createElement('div');
        row.className = 'score-row' + (entry[0] === data.winner ? ' winner' : '');
        row.innerHTML = '<span>' + entry[0] + '</span><span>' + entry[1] + ' pts</span>';
        scoresEl.appendChild(row);
    });

    // Only host can restart
    playAgainBtn.style.display = isHost ? 'block' : 'none';
    overlay.style.display = 'flex';
}

function playAgain() {
    socket.send(JSON.stringify({ type: 'play_again', room: myRoom }));
}

function returnToLobby() {
    document.getElementById('game-over-overlay').style.display = 'none';
    document.getElementById('game-screen').style.display = 'none';
    document.querySelector('.container').style.display = '';
    document.getElementById('lobby-screen').style.display = 'block';
}


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── PLAYER ACTIONS & GAME FLOW ───
// This is the heart of the client-side game logic. It includes functions for
// drawing cards, handling the complex multi-step process of playing a card
// (selecting the card, selecting a location, selecting payment), and responding
// to special server-driven action prompts (e.g., "cave a card").
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

function drawCards() { 
    socket.send(
        JSON.stringify({ type: 'draw_cards', room: myRoom })
    );
    if (myHand.length < 10) {
        playSound('draw');
    }
}

function handleRedrawOffer(data) {
    var text = document.getElementById('action-text');
    var btnInitial = document.getElementById('btn-draw-initial');
    btnInitial.style.display = 'none';

    text.textContent = data.message || 'No trees in hand — you may redraw.';

    // Show redraw / keep buttons
    var bar = text.parentElement;

    var redrawBtn = document.createElement('button');
    redrawBtn.className = 'action-btn';
    redrawBtn.textContent = 'Redraw';
    redrawBtn.id = 'btn-redraw-yes';
    redrawBtn.onclick = function() {
        socket.send(JSON.stringify({ type: 'redraw', room: myRoom, accept: true }));
        cleanupRedrawButtons();
    };

    var keepBtn = document.createElement('button');
    keepBtn.className = 'action-btn';
    keepBtn.textContent = 'Keep Hand';
    keepBtn.id = 'btn-redraw-no';
    keepBtn.onclick = function() {
        socket.send(JSON.stringify({ type: 'redraw', room: myRoom, accept: false }));
        cleanupRedrawButtons();
    };

    bar.appendChild(redrawBtn);
    bar.appendChild(keepBtn);
}

function cleanupRedrawButtons() {
    var yes = document.getElementById('btn-redraw-yes');
    var no = document.getElementById('btn-redraw-no');
    if (yes) yes.remove();
    if (no) no.remove();
}

function drawOne() { socket.send(JSON.stringify({ type: 'draw_one', room: myRoom })); playSound('draw'); }
function drawFromDiscard(index) {
    // If in action_select_discard mode, send as action response
    if (playState === 'action_select_discard') {
        sendActionResponse({ index: index });
        return;
    }
    if (!isMyTurn || currentPhase !== 'main_game') return;
    socket.send(JSON.stringify({ type: 'draw_discard', room: myRoom, index: index }));
    if (myHand.length < 10) {
        playSound('draw');
    }
}

function resetPlayState() {
    selectedHandIndex = null;
    playState = null;
    selectedPayment = [];
    targetTreeIndex = null;
    targetPosition = null;
    pendingAction = null;
    actionSelectedCard = null;
}

function cancelPlay() {
    // Can't cancel a pending action — must skip or complete
    if (playState && playState.startsWith('action_')) return;
    resetPlayState();
    renderHand();
    renderForest(myName, myForest);
    // Restore normal action bar
    if (lastTurnData) updateActionBar(lastTurnData);
}

function updateActionBarForPlayState() {
    var text = document.getElementById('action-text');
    var btnDeck = document.getElementById('btn-draw-deck');
    var hintDiscard = document.getElementById('hint-discard');
    var cancelBtn = document.getElementById('btn-cancel-play');
    var skipBtn = document.getElementById('btn-skip-action');

    if (!playState) {
        if (cancelBtn) cancelBtn.style.display = 'none';
        if (skipBtn) skipBtn.style.display = 'none';
        return;
    }

    // Hide draw buttons during play flow
    btnDeck.style.display = 'none';
    hintDiscard.style.display = 'none';

    // Action prompt states
    if (playState.startsWith('action_')) {
        if (cancelBtn) cancelBtn.style.display = 'none';
        if (skipBtn && pendingAction && pendingAction.skippable) {
            skipBtn.style.display = 'inline-block';
        }
        if (pendingAction) {
            text.textContent = pendingAction.message || 'Make a selection';
        }
        return;
    }

    // Normal play states
    if (cancelBtn) cancelBtn.style.display = 'inline-block';
    if (skipBtn) skipBtn.style.display = 'none';

    if (playState === 'selecting_location') {
        var card = myHand[selectedHandIndex];
        text.textContent = 'Select a tree slot for ' + card.name;
    } else if (playState === 'selecting_payment') {
        var card = myHand[selectedHandIndex];
        var cardCost = card.type === 'tree' ? card.cost : card[targetPosition].cost;
        var remaining = cardCost - selectedPayment.length;
        text.textContent = 'Discard ' + remaining + ' more card' + (remaining === 1 ? '' : 's') + ' to pay for ' + card.name;}
}

// ───────── Action Prompt Handling ─────────
// When the server needs the player to make a specific choice (e.g., choose a
// card from hand to put in the cave), it sends an 'action_prompt'. This section
// handles these prompts by setting the client's `playState` to a special mode
// (e.g., 'action_select_hand'), which changes how clicks are interpreted until
// the action is completed or skipped.
// ----------------------------------
function handleActionPrompt(data) {
    pendingAction = data;

    if (data.prompt === 'select_from_hand') {
        playState = 'action_select_hand';
    } else if (data.prompt === 'select_from_discard') {
        playState = 'action_select_discard';
    } else if (data.prompt === 'play_free_dwelling') {
        playState = 'action_play_dwelling';
        actionSelectedCard = null;
    } else if (data.prompt === 'select_tree') {
        playState = 'action_select_tree';
    } else if (data.prompt === 'play_tree_with_cost') {
        playState = 'action_play_tree';
        actionSelectedCard = null;
        selectedPayment = [];
    } else if (data.prompt === 'play_any_card') {
        playState = 'action_play_any';
        actionSelectedCard = null;
        selectedPayment = [];
        targetTreeIndex = null;
        targetPosition = null;
    }

    renderHand();
    renderDiscard(null); // re-render discard with current data
    renderForest(myName, myForest);
    updateActionBarForPlayState();
}

function skipPendingAction() {
    sendActionResponse({ skipped: true });
}

function sendActionResponse(response) {
    socket.send(JSON.stringify({
        type: 'action_response',
        room: myRoom,
        response: response
    }));
    pendingAction = null;
    playState = null;
    actionSelectedCard = null;
    selectedPayment = [];
    targetTreeIndex = null;
    targetPosition = null;
    renderHand();
    renderForest(myName, myForest);
}

// Logic for clicking a card in your hand
function handleHandClick(idx) {
    if (!isMyTurn) return;

    // ── Action: select from hand (cave actions) ──
    if (playState === 'action_select_hand') {
        sendActionResponse({ index: idx });
        return;
    }

    // ── Action: play a free dwelling (place_pawed etc.) ──
    if (playState === 'action_play_dwelling') {
        // Check if card is eligible
        if (pendingAction && pendingAction.eligible && pendingAction.eligible.indexOf(idx) === -1) return;
        actionSelectedCard = idx;
        renderHand();
        renderForest(myName, myForest); // Show placement slots
        return;
    }

    // ── Action: play a tree with cost (additional_tree) ──
    if (playState === 'action_play_tree') {
        if (actionSelectedCard === null) {
            // Select the tree card
            if (pendingAction && pendingAction.eligible && pendingAction.eligible.indexOf(idx) === -1) return;
            var card = myHand[idx];
            if (card.cost === 0) {
                sendActionResponse({ index: idx, payment: [] });
                return;
            }
            actionSelectedCard = idx;
            selectedPayment = [];
            renderHand();
            updateActionBarForPlayState();
            return;
        } else {
            // Payment selection
            if (idx === actionSelectedCard) return;
            var payIdx = selectedPayment.indexOf(idx);
            if (payIdx !== -1) selectedPayment.splice(payIdx, 1);
            else selectedPayment.push(idx);
            renderHand();
            var card = myHand[actionSelectedCard];
            if (selectedPayment.length >= card.cost) {
                sendActionResponse({ index: actionSelectedCard, payment: selectedPayment });
            }
            return;
        }
    }

    // ── Action: play any card (mole) ──
    if (playState === 'action_play_any') {
        if (actionSelectedCard === null) {
            actionSelectedCard = idx;
            var card = myHand[idx];
            if (card.type === 'tree') {
                if (card.cost === 0) {
                    sendActionResponse({ play_type: 'tree', index: idx, payment: [] });
                    return;
                }
                selectedPayment = [];
                renderHand();
                updateActionBarForPlayState();
            } else {
                // Dwelling — need location
                targetTreeIndex = null;
                targetPosition = null;
                renderHand();
                renderForest(myName, myForest);
            }
            return;
        }
        // In payment mode for mole
        if (targetPosition !== null || myHand[actionSelectedCard].type === 'tree') {
            // Payment selection
            if (idx === actionSelectedCard) return;
            var payIdx = selectedPayment.indexOf(idx);
            if (payIdx !== -1) selectedPayment.splice(payIdx, 1);
            else selectedPayment.push(idx);
            renderHand();
            var card = myHand[actionSelectedCard];
            var cost = card.type === 'tree' ? card.cost : card[targetPosition].cost;
            if (selectedPayment.length >= cost) {
                if (card.type === 'tree') {
                    sendActionResponse({ play_type: 'tree', index: actionSelectedCard, payment: selectedPayment });
                } else {
                    sendActionResponse({ play_type: 'dwelling', index: actionSelectedCard, tree_index: targetTreeIndex, position: targetPosition, payment: selectedPayment });
                }
            }
            return;
        }
        return;
    }

    // ── Normal play flow ──
    if (currentPhase !== 'main_game') return;

    // If we're in payment selection mode, toggle this card as payment
    if (playState === 'selecting_payment') {
        // Can't select the card being played as payment
        if (idx === selectedHandIndex) return;

        var payIdx = selectedPayment.indexOf(idx);
        if (payIdx !== -1) {
            selectedPayment.splice(payIdx, 1);
        } else {
            selectedPayment.push(idx);
        }

        renderHand();
        updateActionBarForPlayState();

        // Auto-fire when enough payment cards selected
        var card = myHand[selectedHandIndex];
        var cardCost = card.type === 'tree' ? card.cost : card[targetPosition].cost;

        if (selectedPayment.length >= cardCost) {
            confirmPlay();
        }
        return;
    }

    // Cancel any active play state if clicking a new card
    if (playState) {
        resetPlayState();
    }

    var card = myHand[idx];

    if (card.type === 'tree') {
        if (card.cost === 0) {
            // Cost 0 tree — play immediately
            socket.send(JSON.stringify({ type: 'play_card', room: myRoom, index: idx, payment: [] }));
        } else {
            // Tree with cost — enter payment selection
            selectedHandIndex = idx;
            playState = 'selecting_payment';
            renderHand();
            updateActionBarForPlayState();
        }
    } else {
        // Dwelling — select location first
        selectedHandIndex = idx;
        playState = 'selecting_location';
        renderHand();
        renderForest(myName, myForest);
        updateActionBarForPlayState();
    }
}

// Logic for clicking a slot on a tree
function handleSlotClick(treeIndex, position) {
    if (!isMyTurn) return;

    // ── Action: place free dwelling ──
    if (playState === 'action_play_dwelling' && actionSelectedCard !== null) {
        sendActionResponse({ card_index: actionSelectedCard, tree_index: treeIndex, position: position });
        return;
    }

    // ── Action: select tree (for card_above_tree step 2) ──
    if (playState === 'action_select_tree') {
        sendActionResponse({ tree_index: treeIndex });
        return;
    }

    // ── Action: play any (mole) — dwelling location selection ──
    if (playState === 'action_play_any' && actionSelectedCard !== null && myHand[actionSelectedCard].type !== 'tree') {
        targetTreeIndex = treeIndex;
        targetPosition = position;
        var card = myHand[actionSelectedCard];
        var cost = card[position].cost;
        if (cost === 0) {
            sendActionResponse({ play_type: 'dwelling', index: actionSelectedCard, tree_index: treeIndex, position: position, payment: [] });
        } else {
            selectedPayment = [];
            renderHand();
            renderForest(myName, myForest);
            updateActionBarForPlayState();
        }
        return;
    }

    // ── Normal dwelling placement ──
    if (playState !== 'selecting_location' || selectedHandIndex === null) return;
    if (currentPhase !== 'main_game') return;

    var card = myHand[selectedHandIndex];

    var cardCost = card.type === 'tree' ? card.cost : card[position].cost;

    if (cardCost === 0) {
        socket.send(JSON.stringify({
            type: 'play_dwelling',
            room: myRoom,
            index: selectedHandIndex,
            tree_index: treeIndex,
            position: position,
            payment: []
        }));
        resetPlayState();
        renderHand();
        renderForest(myName, myForest);
    } else {
        targetTreeIndex = treeIndex;
        targetPosition = position;
        playState = 'selecting_payment';
        renderHand();
        renderForest(myName, myForest);
        updateActionBarForPlayState();
    }
}

function confirmPlay() {
    var card = myHand[selectedHandIndex];

    if (card.type === 'tree') {
        socket.send(JSON.stringify({
            type: 'play_card',
            room: myRoom,
            index: selectedHandIndex,
            payment: selectedPayment
        }));
    } else {
        socket.send(JSON.stringify({
            type: 'play_dwelling',
            room: myRoom,
            index: selectedHandIndex,
            tree_index: targetTreeIndex,
            position: targetPosition,
            payment: selectedPayment
        }));
    }

    resetPlayState();
    renderHand();
    renderForest(myName, myForest);
}


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── UI & RENDERING ───
// These functions are responsible for drawing and updating the game elements on
// the screen. They take data from the server (or local state) and generate the
// corresponding HTML. This includes rendering the player's hand, the discard pile,
// each player's forest, and the main game board structure.
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

var cardPreviewEl = null;
function ensureCardPreview() {
    if (!cardPreviewEl) {
        cardPreviewEl = document.createElement('div');
        cardPreviewEl.id = 'card-preview';
        var img = document.createElement('img');
        cardPreviewEl.appendChild(img);
        document.body.appendChild(cardPreviewEl);
    }
    return cardPreviewEl;
}

function showCardPreview(e, imgEl) {
    var preview = ensureCardPreview();
    preview.querySelector('img').src = imgEl.src;
    preview.style.display = 'block';
    positionPreview(e);
}

function positionPreview(e) {
    var pw = cardPreviewEl.offsetWidth || 280;
    var ph = cardPreviewEl.offsetHeight || Math.round(pw * 140 / 93);
    var margin = 12;
    // Center horizontally on cursor
    var x = e.clientX - pw / 2;
    if (x < margin) x = margin;
    if (x + pw > window.innerWidth - margin) x = window.innerWidth - pw - margin;
    // Place above cursor; if not enough room, place below
    var y = e.clientY - ph - margin;
    if (y < margin) y = e.clientY + margin;
    cardPreviewEl.style.left = x + 'px';
    cardPreviewEl.style.top = y + 'px';
}

function moveCardPreview(e) { if (cardPreviewEl && cardPreviewEl.style.display === 'block') positionPreview(e); }
function hideCardPreview() { if (cardPreviewEl) cardPreviewEl.style.display = 'none'; }
function addPreviewListeners(imgEl) {
    imgEl.addEventListener('mouseenter', function(e) { showCardPreview(e, this); });
    imgEl.addEventListener('mouseleave', hideCardPreview);
    imgEl.addEventListener('mousemove', moveCardPreview);
}

/**
 * Determines the correct image path for a card, accounting for expansions.
 * @param {object} card The card object from the server.
 * @returns {string} The full path to the card's image.
 */
function getCardImagePath(card) {
    let folder = 'cards';
    if (card.expansion === 'alpine') {
        folder = 'alpine';
    } else if (card.expansion === 'woodland') {
        folder = 'woodland';
    }
    return `images/${folder}/${card.image}.jpg`;
}

// ───────── Rendering ─────────

function updateScores(scores) {
    for (var name in scores) {
        var el = document.getElementById('score-' + name);
        if (el) el.textContent = scores[name] + ' pts';
        var sbEl = document.getElementById('scoreboard-score-' + name);
        if (sbEl) sbEl.textContent = scores[name];
    }
}

function updateCaves(counts) {
    for (var name in counts) {
        var el = document.getElementById('cave-' + name);
        if (el) el.textContent = 'Cave: ' + counts[name];
    }
}

function renderHand() {
    var container = document.getElementById('hand-cards');
    container.innerHTML = '';
    myHand.forEach(function(card, idx) {
        var img = document.createElement('img');
        img.className = 'hand-card';

        // Action prompt highlighting
        if (playState === 'action_select_hand') {
            img.className += ' action-selectable';
        } else if (playState === 'action_play_dwelling') {
            if (actionSelectedCard === idx) {
                img.className += ' selected';
            } else if (pendingAction && pendingAction.eligible && pendingAction.eligible.indexOf(idx) !== -1) {
                img.className += ' action-selectable';
            } else {
                img.className += ' dimmed';
            }
        } else if (playState === 'action_play_tree') {
            if (actionSelectedCard === null) {
                if (pendingAction && pendingAction.eligible && pendingAction.eligible.indexOf(idx) !== -1) {
                    img.className += ' action-selectable';
                } else {
                    img.className += ' dimmed';
                }
            } else if (idx === actionSelectedCard) {
                img.className += ' selected';
            } else if (selectedPayment.indexOf(idx) !== -1) {
                img.className += ' payment-selected';
            } else {
                img.className += ' payable';
            }
        } else if (playState === 'action_play_any') {
            if (actionSelectedCard === null) {
                img.className += ' action-selectable';
            } else if (idx === actionSelectedCard) {
                img.className += ' selected';
            } else if (selectedPayment.indexOf(idx) !== -1) {
                img.className += ' payment-selected';
            } else if (actionSelectedCard !== null) {
                img.className += ' payable';
            }
        // Normal play states
        } else if (selectedHandIndex === idx) {
            img.className += ' selected';
        } else if (playState === 'selecting_payment') {
            if (selectedPayment.indexOf(idx) !== -1) {
                img.className += ' payment-selected';
            } else {
                img.className += ' payable';
            }
        }

        img.src = getCardImagePath(card);
        img.alt = card.name;
        img.title = card.name;
        img.onclick = function() { handleHandClick(idx); };
        addPreviewListeners(img);
        container.appendChild(img);
    });
}

// Store last discard data for re-renders
var lastDiscardData = null;

function renderDiscard(cards) {
    if (cards !== null) lastDiscardData = cards;
    else cards = lastDiscardData;
    if (!cards) return;

    var slots = document.getElementById('discard-slots');
    if (!slots) return;
    var children = slots.children;
    for (var i = 0; i < children.length; i++) {
        var slot = children[i];
        slot.innerHTML = '';
        slot.className = 'discard-slot';
        slot.onclick = null;
        if (i < cards.length) {
            var img = document.createElement('img');
            img.src = getCardImagePath(cards[i]);
            img.alt = cards[i].name;
            img.title = cards[i].name;
            addPreviewListeners(img);
            slot.appendChild(img);
            slot.className = 'discard-slot has-card';
            if (playState === 'action_select_discard') {
                slot.className += ' action-selectable-slot';
            }
            (function(index) { slot.onclick = function() { drawFromDiscard(index); }; })(i);
        }
    }
}

// Fix this function to take the right car image
function renderForest(playerName, cards) {
    var el = document.getElementById('forest-' + playerName);
    if (!el) return;
    el.innerHTML = '';

    if (cards.length === 0) {
        el.className = 'forest-cards empty';
    } else {
        el.className = 'forest-cards';

        cards.forEach(function(card, treeIndex) {
            var treeContainer = document.createElement('div');
            treeContainer.className = 'tree-container';

            // Base Tree
            var treeImg = document.createElement('img');
            treeImg.className = 'forest-card tree-base';
            treeImg.src = getCardImagePath(card);
            treeImg.alt = card.name;
            treeImg.title = card.name + ' (' + card.points + ' pts)';
            addPreviewListeners(treeImg);
            treeContainer.appendChild(treeImg);

            // Stash badge (mushroom card_above_tree)
            if (card.stashed && card.stashed > 0) {
                var badge = document.createElement('div');
                badge.className = 'stash-badge';
                badge.textContent = '+' + card.stashed;
                badge.title = card.stashed + ' stashed card(s) (1 pt each)';
                treeContainer.appendChild(badge);
            }

            // Attached Dwellings
            if (card.attachments) {
                ['top', 'bottom', 'left', 'right'].forEach(function(pos) {
                    var occupants = card.attachments[pos] || [];
                    occupants.forEach(function(dw, stackIdx) {
                        var dwImg = document.createElement('img');
                        dwImg.className = 'forest-card dwelling dwelling-' + pos;
                        dwImg.src = getCardImagePath(dw);
                        dwImg.alt = dw.name;
                        dwImg.title = dw.name + ' (' + dw.points + ' pts)';

                        // Visually fan out stacked cards
                        if (stackIdx > 0) {
                            var offset = stackIdx * 25; // Shift by 25px per stacked card
                            if (pos === 'left') dwImg.style.transform = 'translate(-' + offset + 'px, 0)';
                            if (pos === 'right') dwImg.style.transform = 'translate(' + offset + 'px, 0)';
                            if (pos === 'bottom') dwImg.style.transform = 'translate(0, ' + offset + 'px)';
                            if (pos === 'top') dwImg.style.transform = 'translate(0, -' + offset + 'px)';
                        }

                        addPreviewListeners(dwImg);
                        treeContainer.appendChild(dwImg);
                    });
                });
            }

            // Determine if we should show placement slots
            var showSlots = false;
            var slotSelectedCard = null;

            if (playerName === myName && isMyTurn) {
                if (playState === 'selecting_location' && selectedHandIndex !== null) {
                    showSlots = true;
                    slotSelectedCard = myHand[selectedHandIndex];
                } else if (playState === 'action_play_dwelling' && actionSelectedCard !== null) {
                    showSlots = true;
                    slotSelectedCard = myHand[actionSelectedCard];
                } else if (playState === 'action_select_tree') {
                    // card_above_tree step 2: just show all trees as clickable
                    var treeBtn = document.createElement('div');
                    treeBtn.className = 'dwelling-slot slot-stash';
                    treeBtn.title = 'Stash card here';
                    treeBtn.onclick = function() { handleSlotClick(treeIndex, 'stash'); };
                    treeContainer.appendChild(treeBtn);
                } else if (playState === 'action_play_any' && actionSelectedCard !== null && myHand[actionSelectedCard] && myHand[actionSelectedCard].type !== 'tree') {
                    showSlots = true;
                    slotSelectedCard = myHand[actionSelectedCard];
                }
            }

            // Placement Slots with Sharing Logic
            if (showSlots && slotSelectedCard) {
                var validPositions = [];
                if (slotSelectedCard.type === 'lr') validPositions = ['left', 'right'];
                else if (slotSelectedCard.type === 'tb') validPositions = ['top', 'bottom'];
                else validPositions = ['top', 'bottom', 'left', 'right'];

                // Filter by bonus type (e.g. only show slots where side is "pawed")
                var filterType = (playState === 'action_play_dwelling' && pendingAction) ? pendingAction.filter_type : null;

                validPositions.forEach(function(pos) {
                    // Skip slots where side type doesn't match the bonus filter
                    if (filterType && slotSelectedCard[pos]) {
                        var sideType = slotSelectedCard[pos].type;
                        if (sideType !== filterType && !(Array.isArray(sideType) && sideType.indexOf(filterType) !== -1)) {
                            return; // skip this position
                        }
                    }

                    var occupants = (card.attachments && card.attachments[pos]) ? card.attachments[pos] : [];
                    var canPlay = false;

                    if (occupants.length === 0) {
                        canPlay = true;
                    } else {
                        var playingSideId = slotSelectedCard[pos] ? slotSelectedCard[pos].id : null;
                        var occupantSideId = occupants[0][pos] ? occupants[0][pos].id : null;

                        if (playingSideId === 'common_toad' && occupantSideId === 'common_toad' && occupants.length < 2) {
                            canPlay = true;
                        } else if (playingSideId === 'hare' && occupantSideId === 'hare') {
                            canPlay = true;
                        }
                    }

                    if (canPlay) {
                        var slotBtn = document.createElement('div');
                        slotBtn.className = 'dwelling-slot slot-' + pos;
                        slotBtn.title = "Play here";
                        slotBtn.onclick = function() { handleSlotClick(treeIndex, pos); };

                        // Show card preview cropped to the relevant side
                        var previewImg = document.createElement('img');
                        previewImg.src = getCardImagePath(slotSelectedCard);
                        previewImg.className = 'slot-preview-img preview-' + pos;
                        slotBtn.appendChild(previewImg);

                        if (occupants.length > 0) {
                            var offset = occupants.length * 25;
                            if (pos === 'left') slotBtn.style.transform = 'translate(-' + offset + 'px, 0)';
                            if (pos === 'right') slotBtn.style.transform = 'translate(' + offset + 'px, 0)';
                            if (pos === 'bottom') slotBtn.style.transform = 'translate(0, ' + offset + 'px)';
                        }

                        treeContainer.appendChild(slotBtn);
                    }
                });
            }

            // Show pending dwelling during payment selection (ghost preview)
            if (playerName === myName && isMyTurn) {
                var pendingCard = null;
                var pendingPos = null;

                if (playState === 'selecting_payment' && targetTreeIndex === treeIndex && targetPosition) {
                    pendingCard = myHand[selectedHandIndex];
                    pendingPos = targetPosition;
                } else if (playState === 'action_play_any' && actionSelectedCard !== null &&
                           targetTreeIndex === treeIndex && targetPosition &&
                           myHand[actionSelectedCard] && myHand[actionSelectedCard].type !== 'tree') {
                    pendingCard = myHand[actionSelectedCard];
                    pendingPos = targetPosition;
                }

                if (pendingCard && pendingPos) {
                    var pendingImg = document.createElement('img');
                    pendingImg.className = 'forest-card dwelling dwelling-' + pendingPos + ' dwelling-pending';
                    pendingImg.src = getCardImagePath(pendingCard);

                    var pendingOccupants = (card.attachments && card.attachments[pendingPos]) ? card.attachments[pendingPos] : [];
                    if (pendingOccupants.length > 0) {
                        var offset = pendingOccupants.length * 25;
                        if (pendingPos === 'left') pendingImg.style.transform = 'translate(-' + offset + 'px, 0)';
                        if (pendingPos === 'right') pendingImg.style.transform = 'translate(' + offset + 'px, 0)';
                        if (pendingPos === 'bottom') pendingImg.style.transform = 'translate(0, ' + offset + 'px)';
                        if (pendingPos === 'top') pendingImg.style.transform = 'translate(0, -' + offset + 'px)';
                    }

                    treeContainer.appendChild(pendingImg);
                }
            }

            // Dynamically grow vertical margins when top/bottom dwellings are attached
            var topCount = (card.attachments && card.attachments.top) ? card.attachments.top.length : 0;
            var bottomCount = (card.attachments && card.attachments.bottom) ? card.attachments.bottom.length : 0;
            if (topCount > 0) {
                treeContainer.style.marginTop = (105 + (topCount - 1) * 25 + 15) + 'px';
            }
            if (bottomCount > 0) {
                treeContainer.style.marginBottom = (105 + (bottomCount - 1) * 25 + 15) + 'px';
            }

            el.appendChild(treeContainer);
        });
    }
}

function renderGameBoard(playerList) {
    var board = document.getElementById('game-board');
    board.innerHTML = '';

    var topSection = document.createElement('div');
    topSection.className = 'shared-top';
    var topHTML = '<div class="shared-top-row">';

    // Left panel: winter counter + scoreboard
    topHTML += '<div class="info-panel" style="display:flex;flex-direction:column;gap:8px;min-width:120px;align-self:flex-start;">';
    topHTML += '<div class="winter-display" id="winter-counter" style="font-size:1.2em;font-weight:bold;padding:6px 10px;background:rgba(255,255,255,0.1);border-radius:6px;text-align:center;">❄ <span id="winter-count">3</span>/3</div>';
    topHTML += '<div class="scoreboard" id="scoreboard" style="display:flex;flex-direction:column;gap:2px;font-size:0.85em;">';
    var ordered = [myName, ...playerList.filter(function(n) { return n !== myName; })];
    ordered.forEach(function(name) {
        var isYou = name === myName;
        topHTML += '<div class="scoreboard-row' + (isYou ? ' is-you' : '') + '" style="display:flex;justify-content:space-between;gap:12px;padding:3px 8px;border-radius:4px;' + (isYou ? 'background:rgba(255,255,255,0.08);' : '') + '">';
        topHTML += '<span class="scoreboard-name" style="opacity:0.8;">' + name + (isYou ? ' (you)' : '') + '</span>';
        topHTML += '<span class="scoreboard-score" id="scoreboard-score-' + name + '" style="font-weight:bold;">0</span>';
        topHTML += '</div>';
    });
    topHTML += '</div>';
    topHTML += '</div>';

    // Deck
    topHTML += '<div class="deck-area">';
    topHTML += '<img class="deck-card" src="images/cards/seedling.jpg" alt="Deck">';
    topHTML += '<br><span class="deck-label" id="deck-count">Deck</span>';
    topHTML += '</div>';

    // Discard
    topHTML += '<div class="discard-area">';
    topHTML += '<div class="discard-slots" id="discard-slots">';
    for (var i = 0; i < 9; i++) {
        topHTML += '<div class="discard-slot"></div>';
    }
    topHTML += '</div>';
    topHTML += '</div></div>';
    topSection.innerHTML = topHTML;
    board.appendChild(topSection);

    ordered.forEach(function(name) {
        var isYou = name === myName;
        var section = document.createElement('div');
        section.className = 'player-section' + (isYou ? ' is-you' : '');
        section.id = 'player-' + name;
        var html = '<div class="player-header">';
        html += '<span class="player-name">' + name + (isYou ? ' <span class="you-tag">(you)</span>' : '') + '</span>';
        html += '<span class="player-score" id="score-' + name + '">0 pts</span>';
        html += '<span class="player-cave" id="cave-' + name + '">Cave: 0</span>';
        html += '</div>';
        html += '<div class="forest-cards empty" id="forest-' + name + '"></div>';
        section.innerHTML = html;
        board.appendChild(section);
    });
}


// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── MISCELLANEOUS UI & SOUNDS ───
// Helper functions for showing UI feedback like the "Winter is Coming" banner
// and for playing simple sound effects.
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

function showWinterBanner(winterCount) {
    var banner = document.createElement('div');
    banner.className = 'winter-banner';
    banner.innerHTML = '<div class="winter-banner-icon">&#10052;</div>' +
        '<div class="winter-banner-text">Winter card drawn!</div>' +
        '<div class="winter-banner-count">' + winterCount + ' of 3</div>';
    document.body.appendChild(banner);

    requestAnimationFrame(function() {
        banner.classList.add('show');
    });

    setTimeout(function() {
        banner.classList.remove('show');
        setTimeout(function() { banner.remove(); }, 600);
    }, 3000);
}


// Sounds //
function playSound(name) {
    var s = sounds[name];
    if (s) {
        s.currentTime = 0;
        s.play().catch(function() {}); // catch autoplay policy errors
    }
}