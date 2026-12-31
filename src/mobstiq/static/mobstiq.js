// Licensed under the MIT License
// https://github.com/craigahobbs/mobstiq/blob/main/LICENSE


// The little that BareScript can't do - follow a finger, hear a real keyboard, and fill the screen
//
// Each of these elements has a "value", which is read with "documentInputValue", and an event that's sent when it changes. A
// page can be rendered at any time, which replaces its elements, so what the finger is doing is kept here.


/**
 * A pad to draw on
 *
 * The "color" attribute is the drawing color, and the "size" attribute is the pad's width and height, in its own units. When a
 * stroke ends, its "value" is a JSON array of the stroke's points - [x0, y0, x1, y1, ...] - and it sends a "stroke" event.
 */
class MobstiqPad extends HTMLElement {
    connectedCallback() {
        this.value = null;
        this.innerHTML = '<svg><polyline/></svg>';
        this.line = this.querySelector('polyline');
        const size = this.getAttribute('size');
        this.querySelector('svg').setAttribute('viewBox', `0 0 ${size} ${size}`);
        this.line.setAttribute('stroke', this.getAttribute('color'));
        this.addEventListener('pointerdown', (event) => {
            event.preventDefault();
            stroke = {'pointer': event.pointerId, 'points': []};
            strokePoint(event);
        });
        if (stroke !== null) {
            strokeRender(this);
        }
    }
}


// The stroke that's being drawn
let stroke = null;


// The most points in a stroke
const strokePoints = 900;


function strokePoint(event) {
    const pad = document.querySelector('mobstiq-pad');
    if (pad === null || stroke === null || stroke.pointer !== event.pointerId || stroke.points.length >= 2 * strokePoints) {
        return;
    }
    const {left, top, width, height} = pad.getBoundingClientRect();
    const size = Number(pad.getAttribute('size'));
    const x = Math.max(0, Math.min(size, Math.round(size * (event.clientX - left) / width)));
    const y = Math.max(0, Math.min(size, Math.round(size * (event.clientY - top) / height)));

    // Skip the points that are too close to matter
    const [lastX, lastY] = stroke.points.slice(-2);
    if (stroke.points.length === 0 || Math.hypot(x - lastX, y - lastY) >= size / 200) {
        stroke.points.push(x, y);
        strokeRender(pad);
    }
}


function strokeRender(pad) {
    // A lone point is a dot
    const {points} = stroke;
    pad.line.setAttribute('points', (points.length === 2 ? [...points, ...points] : points).join(' '));
}


function strokeEnd(event) {
    const pad = document.querySelector('mobstiq-pad');
    if (stroke !== null && stroke.pointer === event.pointerId) {
        if (pad !== null) {
            pad.value = JSON.stringify(stroke.points);
            pad.dispatchEvent(new Event('stroke'));
        }
        stroke = null;
    }
}


/**
 * A pad to swipe on
 *
 * Its "value" is the direction of the last swipe - 0 is up, 1 is right, 2 is down, and 3 is left - and it sends a "swipe" event
 * for each. The arrow keys work, too. If it has the "tap" attribute, a tap is a swipe from the middle of the pad.
 */
class MobstiqSwipe extends HTMLElement {
    connectedCallback() {
        this.value = null;
        this.addEventListener('pointerdown', (event) => {
            event.preventDefault();
            swipe = {'pointer': event.pointerId, 'x': event.clientX, 'y': event.clientY, 'swiped': false};
        });
    }
}


// The swipe that's being made
let swipe = null;


// The length of a swipe, in pixels
const swipeLength = 28;


function swipeSend(x, y) {
    const pad = document.querySelector('mobstiq-swipe');
    if (pad !== null) {
        if (Math.abs(x) > Math.abs(y)) {
            pad.value = (x > 0 ? 1 : 3);
        } else {
            pad.value = (y > 0 ? 2 : 0);
        }
        pad.dispatchEvent(new Event('swipe'));
    }
}


function swipeMove(event) {
    if (swipe !== null && swipe.pointer === event.pointerId) {
        const x = event.clientX - swipe.x;
        const y = event.clientY - swipe.y;
        if (Math.hypot(x, y) >= swipeLength) {
            // Keep going - the next swipe starts here
            swipe = {'pointer': event.pointerId, 'x': event.clientX, 'y': event.clientY, 'swiped': true};
            swipeSend(x, y);
        }
    }
}


function swipeEnd(event) {
    if (swipe !== null && swipe.pointer === event.pointerId) {
        const pad = document.querySelector('mobstiq-swipe');
        if (!swipe.swiped && pad !== null && pad.hasAttribute('tap')) {
            const {left, top, width, height} = pad.getBoundingClientRect();
            swipeSend(event.clientX - left - width / 2, event.clientY - top - height / 2);
        }
        swipe = null;
    }
}


const swipeKeys = {'ArrowUp': [0, -1], 'ArrowRight': [1, 0], 'ArrowDown': [0, 1], 'ArrowLeft': [-1, 0]};


window.addEventListener('pointermove', (event) => {
    // A phone can combine several moves into one
    for (const move of event.getCoalescedEvents?.() ?? [event]) {
        strokePoint(move);
    }
    swipeMove(event);
});
window.addEventListener('pointerup', (event) => {
    strokeEnd(event);
    swipeEnd(event);
});
window.addEventListener('pointercancel', (event) => {
    strokeEnd(event);
    swipe = null;
});
window.addEventListener('keydown', (event) => {
    if (event.key in swipeKeys && document.querySelector('mobstiq-swipe') !== null) {
        event.preventDefault();
        swipeSend(...swipeKeys[event.key]);
    }
});


// Typing on a real keyboard presses the keys of the one on the screen, if there is one
window.addEventListener('keydown', (event) => {
    if (/^(?:[a-z]|Enter|Backspace)$/i.test(event.key) && !event.ctrlKey && !event.metaKey && !event.altKey) {
        const key = document.querySelector(`[data-key="${event.key.toLowerCase()}"]:enabled`);
        if (key !== null) {
            event.preventDefault();
            key.dispatchEvent(new Event('pointerdown'));
        }
    }
});


// Clicking an element with the "data-fullscreen" attribute fills the screen, or stops filling it
document.addEventListener('click', (event) => {
    if (event.target.closest('[data-fullscreen]') !== null) {
        if (document.fullscreenElement !== null) {
            document.exitFullscreen();
        } else {
            document.documentElement.requestFullscreen?.();
        }
    }
});


customElements.define('mobstiq-pad', MobstiqPad);
customElements.define('mobstiq-swipe', MobstiqSwipe);
