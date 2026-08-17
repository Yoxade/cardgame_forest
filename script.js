/*
 * Forest Shuffle Client-Side Script
 *
 * This script manages all the client-side logic for the game. It communicates
 * with the server via a WebSocket connection to send player actions and receive
 * game state updates.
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
let hasConnected = false;

var sounds = {
    draw: new Audio('audio/draw.mp3'),
    shuffle: new Audio('audio/shuffle.mp3')
};

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── WEBSOCKET COMMUNICATION ───
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

socket.onopen = function() {
    hasConnected = true;
    console.log('Connected to Forest Shuffle server.');
    if (pendingRoom) {
        socket.send(JSON.stringify({ type: 'join', room: pendingRoom, name: myName }));
        pendingRoom = null;
    }
};

socket.onclose = function() {
    if (hasConnected && myRoom && myName) {
        alert('Disconnected from server');
    }
};

socket.onmessage = function(event) {
    var data = JSON.parse(event.data);

    if (data.type === 'joined') {
        isHost = data.host;
        document.getElementById('join-screen').style.display = 'none';
        document.getElementById('lobby-screen').style.display = 'block';
        document.getElementById('room-code-display').textContent = myRoom;
        document.getElementById('start-btn').style.display = isHost ? 'block' : 'none';

        var startBtn = document.getElementById('start-btn');
        if (isHost) {
            if (!document.getElementById('expansion-options')) {
                var expansionDiv = document.createElement('div');
                expansionDiv.id = 'expansion-options';
                expansionDiv.innerHTML = `
                    <div class="section-label">Expansions</div>
                    <div class="expansion-toggles">
                        <label class="expansion-label"><input type="checkbox" id="exp-alpine"> Alpine</label>
                        <label class="expansion-label"><input type="checkbox" id="exp-woodland"> Woodland</label>
                    </div>
                `;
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
            var nameSpan = document.createElement('span');
            nameSpan.textContent = name;
            li.appendChild(nameSpan);

            if (name === data.host) {
                var hostTag = document.createElement('span');
                hostTag.className = 'player-tag-host';
                hostTag.textContent = 'Host';
                li.appendChild(hostTag);
            }
            list.appendChild(li);
        });

        // Update button state and text dynamically
        var startBtn = document.getElementById('start-btn');
        if (startBtn) {
            startBtn.style.display = isHost ? 'block' : 'none';
            if (count >= 2) {
                startBtn.disabled = false;
                startBtn.textContent = 'Start Game';
            } else {
                startBtn.disabled = true;
                startBtn.textContent = 'Need at least 2 players';
            }
        }

        var waitingEl = document.getElementById('waiting-text');
        if (count >= 2 && !isHost) waitingEl.textContent = 'Waiting for host to start the game';
        else if (count < 2) waitingEl.textContent = 'Waiting for more players to join...';
        else if (isHost) waitingEl.textContent = 'Ready to launch';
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
            myForest = data.forest;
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

function copyRoomCode() {
    if (!myRoom) return;
    navigator.clipboard.writeText(myRoom).then(function() {
        var badge = document.getElementById('copy-badge');
        if (badge) {
            badge.textContent = '✓ Copied!';
            setTimeout(function() { badge.textContent = '📋 Copy'; }, 2000);
        }
    });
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

function isBaseCard(card) {
    if (!card || !card.type) return false;

    if (Array.isArray(card.type)) {
        return card.type.includes('tree') || card.type.includes('shrub');
    }
    return card.type === 'tree' || card.type === 'shrub';
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// ─── ACTION BAR & TURN MANAGEMENT ───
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
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

function showGameOver(data) {
    var overlay = document.getElementById('game-over-overlay');
    var winnerEl = document.getElementById('game-over-winner');
    var scoresEl = document.getElementById('game-over-scores');
    var playAgainBtn = document.getElementById('btn-play-again');

    winnerEl.textContent = data.winner + ' wins!';

    var sorted = Object.entries(data.scores).sort(function(a, b) { return b[1] - a[1]; });
    scoresEl.innerHTML = '';
    sorted.forEach(function(entry) {
        var row = document.createElement('div');
        row.className = 'score-row' + (entry[0] === data.winner ? ' winner' : '');
        row.innerHTML = '<span>' + entry[0] + '</span><span>' + entry[1] + ' pts</span>';
        scoresEl.appendChild(row);
    });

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
    if (playState && playState.startsWith('action_')) return;
    resetPlayState();
    renderHand();
    renderForest(myName, myForest);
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

    btnDeck.style.display = 'none';
    hintDiscard.style.display = 'none';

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

    if (cancelBtn) cancelBtn.style.display = 'inline-block';
    if (skipBtn) skipBtn.style.display = 'none';

    if (playState === 'selecting_location') {
        var card = myHand[selectedHandIndex];
        text.textContent = 'Select a tree slot for ' + card.name;
    } else if (playState === 'selecting_payment') {
        var card = myHand[selectedHandIndex];
        var cardCost = isBaseCard(card) ? card.cost : card[targetPosition].cost;
        var remaining = cardCost - selectedPayment.length;
        text.textContent = 'Discard ' + remaining + ' more card' + (remaining === 1 ? '' : 's') + ' to pay for ' + card.name;
    }
}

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
    renderDiscard(null);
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

function handleHandClick(idx) {
    if (!isMyTurn) return;

    if (playState === 'action_select_hand') {
        sendActionResponse({ index: idx });
        return;
    }

    if (playState === 'action_play_dwelling') {
        if (pendingAction && pendingAction.eligible && pendingAction.eligible.indexOf(idx) === -1) return;
        actionSelectedCard = idx;
        renderHand();
        renderForest(myName, myForest);
        return;
    }

    if (playState === 'action_play_tree') {
        if (actionSelectedCard === null) {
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

    if (playState === 'action_play_any') {
        if (actionSelectedCard === null) {
            actionSelectedCard = idx;
            var card = myHand[idx];
            if (isBaseCard(card)) {
                if (card.cost === 0) {
                    sendActionResponse({ play_type: 'tree', index: idx, payment: [] });
                    return;
                }
                selectedPayment = [];
                renderHand();
                updateActionBarForPlayState();
            } else {
                targetTreeIndex = null;
                targetPosition = null;
                renderHand();
                renderForest(myName, myForest);
            }
            return;
        }
        if (targetPosition !== null || isBaseCard(myHand[actionSelectedCard])) {
            if (idx === actionSelectedCard) return;
            var payIdx = selectedPayment.indexOf(idx);
            if (payIdx !== -1) selectedPayment.splice(payIdx, 1);
            else selectedPayment.push(idx);
            renderHand();
            var card = myHand[actionSelectedCard];
            var cost = isBaseCard(card) ? card.cost : card[targetPosition].cost;
            if (selectedPayment.length >= cost) {
                if (isBaseCard(card)) {
                    sendActionResponse({ play_type: 'tree', index: actionSelectedCard, payment: selectedPayment });
                } else {
                    sendActionResponse({ play_type: 'dwelling', index: actionSelectedCard, tree_index: targetTreeIndex, position: targetPosition, payment: selectedPayment });
                }
            }
            return;
        }
        return;
    }

    if (currentPhase !== 'main_game') return;

    if (playState === 'selecting_payment') {
        if (idx === selectedHandIndex) return;

        var payIdx = selectedPayment.indexOf(idx);
        if (payIdx !== -1) {
            selectedPayment.splice(payIdx, 1);
        } else {
            selectedPayment.push(idx);
        }

        renderHand();
        updateActionBarForPlayState();

        var card = myHand[selectedHandIndex];
        var cardCost = isBaseCard(card) ? card.cost : card[targetPosition].cost;

        if (selectedPayment.length >= cardCost) {
            confirmPlay();
        }
        return;
    }

    if (playState) {
        resetPlayState();
    }

    var card = myHand[idx];

    if (isBaseCard(card)) {
        if (card.cost === 0) {
            socket.send(JSON.stringify({ type: 'play_card', room: myRoom, index: idx, payment: [] }));
        } else {
            selectedHandIndex = idx;
            playState = 'selecting_payment';
            renderHand();
            updateActionBarForPlayState();
        }
    } else {
        selectedHandIndex = idx;
        playState = 'selecting_location';
        renderHand();
        renderForest(myName, myForest);
        updateActionBarForPlayState();
    }
}

function handleSlotClick(treeIndex, position) {
    if (!isMyTurn) return;

    if (playState === 'action_play_dwelling' && actionSelectedCard !== null) {
        sendActionResponse({ card_index: actionSelectedCard, tree_index: treeIndex, position: position });
        return;
    }

    if (playState === 'action_select_tree') {
        sendActionResponse({ tree_index: treeIndex });
        return;
    }

    if (playState === 'action_play_any' && actionSelectedCard !== null && !isBaseCard(myHand[actionSelectedCard])) {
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

    if (playState !== 'selecting_location' || selectedHandIndex === null) return;
    if (currentPhase !== 'main_game') return;

    var card = myHand[selectedHandIndex];
    var cardCost = isBaseCard(card) ? card.cost : card[position].cost;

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

    if (isBaseCard(card)) {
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
    var x = e.clientX - pw / 2;
    if (x < margin) x = margin;
    if (x + pw > window.innerWidth - margin) x = window.innerWidth - pw - margin;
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

function getCardImagePath(card) {
    let folder = 'cards';
    if (card.expansion === 'alpine') {
        folder = 'alpine';
    } else if (card.expansion === 'woodland') {
        folder = 'woodland';
    }
    return `images/${folder}/${card.image}.jpg`;
}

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

            var treeImg = document.createElement('img');
            treeImg.className = 'forest-card tree-base';
            treeImg.src = getCardImagePath(card);
            treeImg.alt = card.name;
            treeImg.title = card.name + ' (' + card.points + ' pts)';
            addPreviewListeners(treeImg);
            treeContainer.appendChild(treeImg);

            if (card.stashed && card.stashed > 0) {
                var badge = document.createElement('div');
                badge.className = 'stash-badge';
                badge.textContent = '+' + card.stashed;
                badge.title = card.stashed + ' stashed card(s) (1 pt each)';
                treeContainer.appendChild(badge);
            }

            if (card.attachments) {
                ['top', 'bottom', 'left', 'right'].forEach(function(pos) {
                    var occupants = card.attachments[pos] || [];
                    occupants.forEach(function(dw, stackIdx) {
                        var dwImg = document.createElement('img');
                        dwImg.className = 'forest-card dwelling dwelling-' + pos;
                        dwImg.src = getCardImagePath(dw);
                        dwImg.alt = dw.name;
                        dwImg.title = dw.name + ' (' + dw.points + ' pts)';

                        if (stackIdx > 0) {
                            var offset = stackIdx * 25;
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
                    var treeBtn = document.createElement('div');
                    treeBtn.className = 'dwelling-slot slot-stash';
                    treeBtn.title = 'Stash card here';
                    treeBtn.onclick = function() { handleSlotClick(treeIndex, 'stash'); };
                    treeContainer.appendChild(treeBtn);
                } else if (playState === 'action_play_any' && actionSelectedCard !== null && myHand[actionSelectedCard] && !isBaseCard(myHand[actionSelectedCard])) {
                    showSlots = true;
                    slotSelectedCard = myHand[actionSelectedCard];
                }
            }

            if (showSlots && slotSelectedCard) {
                var validPositions = [];
                if (slotSelectedCard.type === 'lr') validPositions = ['left', 'right'];
                else if (slotSelectedCard.type === 'tb') validPositions = ['top', 'bottom'];
                else validPositions = ['top', 'bottom', 'left', 'right'];

                var filterType = (playState === 'action_play_dwelling' && pendingAction) ? pendingAction.filter_type : null;
                var filterTypes = (playState === 'action_play_dwelling' && pendingAction) ? (pendingAction.filter_types || pendingAction.remaining_types) : null;

                validPositions.forEach(function(pos) {
                    if (slotSelectedCard[pos]) {
                        var sideType = slotSelectedCard[pos].type;
                        var typesToCheck = Array.isArray(sideType) ? sideType : [sideType];

                        if (filterType && typesToCheck.indexOf(filterType) === -1) {
                            return;
                        }
                        if (filterTypes && !filterTypes.some(function(t) { return typesToCheck.indexOf(t) !== -1; })) {
                            return;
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

            if (playerName === myName && isMyTurn) {
                var pendingCard = null;
                var pendingPos = null;

                if (playState === 'selecting_payment' && targetTreeIndex === treeIndex && targetPosition) {
                    pendingCard = myHand[selectedHandIndex];
                    pendingPos = targetPosition;
                } else if (playState === 'action_play_any' && actionSelectedCard !== null &&
                           targetTreeIndex === treeIndex && targetPosition &&
                           myHand[actionSelectedCard] && !isBaseCard(myHand[actionSelectedCard])) {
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

    var topHTML = '';

    // 1. Top row info bar (top left: winter counter + deck count remaining)
    topHTML += '<div class="shared-status-bar">';
    topHTML += '<div class="winter-display" id="winter-counter">❄ <span id="winter-count">3</span>/3</div>';
    topHTML += '<div class="deck-count-badge" id="deck-count">Cards remaining: 0</div>';
    topHTML += '</div>';

    // 2. Play row underneath: Draw pile + 9 Discard Slots side-by-side
    topHTML += '<div class="shared-top-row">';
    
    // Draw pile
    topHTML += '<div class="deck-area">';
    topHTML += '<img class="deck-card" src="images/cards/seedling.jpg" alt="Deck" onclick="drawOne()">';
    topHTML += '<span class="deck-label">Deck</span>';
    topHTML += '</div>';

    // Discard clearing (9 Slots)
    topHTML += '<div class="discard-area">';
    topHTML += '<div class="discard-slots" id="discard-slots">';
    for (var i = 0; i < 9; i++) {
        topHTML += '<div class="discard-slot"></div>';
    }
    topHTML += '</div>';
    topHTML += '</div>';

    topHTML += '</div>'; // End shared-top-row

    topSection.innerHTML = topHTML;
    board.appendChild(topSection);

    // Player Forests
    var ordered = [myName, ...playerList.filter(function(n) { return n !== myName; })];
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

function playSound(name) {
    var s = sounds[name];
    if (s) {
        s.currentTime = 0;
        s.play().catch(function() {});
    }
}