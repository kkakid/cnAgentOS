/**
 * CNAgentOS 手势识别库
 * 支持：滑动、捏合、旋转、单/双/三指点击、长按、画圈
 */
(function() {
    'use strict';

    var config = {
        swipeThreshold: 50,
        pinchThreshold: 0.3,
        longPressTime: 800,
        doubleTapTime: 300,
        enabled: true,
        debug: false
    };

    var callbacks = {
        swipeLeft: [], swipeRight: [], swipeUp: [], swipeDown: [],
        pinch: [], pinchOut: [],
        tap: [], doubleTap: [], tripleTap: [],
        longPress: [], circle: [], pullDown: []
    };

    var touchState = {
        startX: 0, startY: 0,
        lastX: 0, lastY: 0,
        startTime: 0,
        startDist: 0,
        isMoving: false,
        tapCount: 0,
        lastTapTime: 0,
        longPressTimer: null,
        circlePoints: [],
        pullDownStart: 0,
        pullDownTriggered: false
    };

    function log(msg) { if (config.debug) console.log('[Gesture] ' + msg); }

    function fire(list, data) {
        for (var i = 0; i < list.length; i++) {
            try { list[i](data); } catch(e) { console.error(e); }
        }
    }

    function getDistance(touches) {
        if (touches.length < 2) return 0;
        var dx = touches[0].clientX - touches[1].clientX;
        var dy = touches[0].clientY - touches[1].clientY;
        return Math.sqrt(dx * dx + dy * dy);
    }

    function getCenter(touches) {
        var x = 0, y = 0;
        for (var i = 0; i < touches.length; i++) {
            x += touches[i].clientX;
            y += touches[i].clientY;
        }
        return { x: x / touches.length, y: y / touches.length };
    }

    function onTouchStart(e) {
        if (!config.enabled) return;
        var touches = e.touches;
        touchState.startX = touches[0].clientX;
        touchState.startY = touches[0].clientY;
        touchState.lastX = touchState.startX;
        touchState.lastY = touchState.startY;
        touchState.startTime = Date.now();
        touchState.isMoving = false;
        touchState.pullDownStart = window.scrollY;
        touchState.pullDownTriggered = false;

        if (touches.length === 2) {
            touchState.startDist = getDistance(touches);
        }

        if (touches.length === 1) {
            clearTimeout(touchState.longPressTimer);
            touchState.longPressTimer = setTimeout(function() {
                if (!touchState.isMoving) {
                    log('longPress');
                    fire(callbacks.longPress, { x: touchState.startX, y: touchState.startY });
                }
            }, config.longPressTime);
        }

        if (touches.length === 3) {
            touchState.tripleTapTime = Date.now();
            touchState.circlePoints = [];
        }
    }

    function onTouchMove(e) {
        if (!config.enabled) return;
        var touches = e.touches;

        if (touches.length === 1) {
            var dx = touches[0].clientX - touchState.startX;
            var dy = touches[0].clientY - touchState.startY;

            if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
                touchState.isMoving = true;
                clearTimeout(touchState.longPressTimer);
            }

            if (touchState.pullDownStart <= 5 && dy > 50 && !touchState.pullDownTriggered) {
                touchState.pullDownTriggered = true;
                log('pullDown');
                fire(callbacks.pullDown, { distance: dy });
            }

            touchState.lastX = touches[0].clientX;
            touchState.lastY = touches[0].clientY;
        }

        if (touches.length === 2) {
            var dist = getDistance(touches);
            if (touchState.startDist > 0) {
                var scale = dist / touchState.startDist;
                fire(callbacks.pinch, { scale: scale, center: getCenter(touches) });
                if (scale < (1 - config.pinchThreshold)) {
                    fire(callbacks.pinch, { scale: scale, direction: 'in' });
                }
                if (scale > (1 + config.pinchThreshold)) {
                    fire(callbacks.pinchOut, { scale: scale, direction: 'out' });
                }
            }
        }

        if (touches.length === 3) {
            touchState.circlePoints.push({ x: touches[0].clientX, y: touches[0].clientY });
        }
    }

    function onTouchEnd(e) {
        if (!config.enabled) return;
        clearTimeout(touchState.longPressTimer);

        var dx = touchState.lastX - touchState.startX;
        var dy = touchState.lastY - touchState.startY;
        var dt = Date.now() - touchState.startTime;
        var absDx = Math.abs(dx);
        var absDy = Math.abs(dy);

        if (absDx > config.swipeThreshold && absDx > absDy) {
            if (dx > 0) {
                log('swipeRight');
                fire(callbacks.swipeRight, { distance: dx });
            } else {
                log('swipeLeft');
                fire(callbacks.swipeLeft, { distance: -dx });
            }
        }

        if (absDy > config.swipeThreshold && absDy > absDx) {
            if (dy > 0) {
                log('swipeDown');
                fire(callbacks.swipeDown, { distance: dy });
            } else {
                log('swipeUp');
                fire(callbacks.swipeUp, { distance: -dy });
            }
        }

        if (absDx < 10 && absDy < 10 && dt < 500) {
            var now = Date.now();
            if (now - touchState.lastTapTime < config.doubleTapTime) {
                touchState.tapCount++;
                if (touchState.tapCount >= 2) {
                    setTimeout(function() {
                        if (touchState.tapCount === 2) {
                            log('doubleTap');
                            fire(callbacks.doubleTap, { x: touchState.lastX, y: touchState.lastY });
                        } else if (touchState.tapCount >= 3) {
                            log('tripleTap');
                            fire(callbacks.tripleTap, { x: touchState.lastX, y: touchState.lastY });
                        }
                        touchState.tapCount = 0;
                    }, config.doubleTapTime);
                }
            } else {
                touchState.tapCount = 1;
            }
            touchState.lastTapTime = now;
            fire(callbacks.tap, { x: touchState.lastX, y: touchState.lastY });
        }

        if (touchState.circlePoints.length > 10) {
            var pts = touchState.circlePoints;
            var cx = 0, cy = 0;
            for (var i = 0; i < pts.length; i++) {
                cx += pts[i].x; cy += pts[i].y;
            }
            cx /= pts.length; cy /= pts.length;
            var totalAngle = 0;
            for (var j = 1; j < pts.length; j++) {
                var a1 = Math.atan2(pts[j-1].y - cy, pts[j-1].x - cx);
                var a2 = Math.atan2(pts[j].y - cy, pts[j].x - cx);
                totalAngle += Math.abs(a2 - a1);
            }
            if (totalAngle > Math.PI * 1.5) {
                log('circle gesture detected');
                fire(callbacks.circle, { center: { x: cx, y: cy } });
            }
        }
    }

    var GestureManager = {
        init: function(cfg) {
            if (cfg) { for (var k in cfg) { if (config.hasOwnProperty(k)) config[k] = cfg[k]; } }
            document.addEventListener('touchstart', onTouchStart, { passive: false });
            document.addEventListener('touchmove', onTouchMove, { passive: false });
            document.addEventListener('touchend', onTouchEnd, { passive: false });
            log('initialized');
        },
        onSwipeLeft: function(cb) { callbacks.swipeLeft.push(cb); },
        onSwipeRight: function(cb) { callbacks.swipeRight.push(cb); },
        onSwipeUp: function(cb) { callbacks.swipeUp.push(cb); },
        onSwipeDown: function(cb) { callbacks.swipeDown.push(cb); },
        onPinch: function(cb) { callbacks.pinch.push(cb); },
        onTap: function(cb) { callbacks.tap.push(cb); },
        onDoubleTap: function(cb) { callbacks.doubleTap.push(cb); },
        onTripleTap: function(cb) { callbacks.tripleTap.push(cb); },
        onLongPress: function(cb) { callbacks.longPress.push(cb); },
        onCircle: function(cb) { callbacks.circle.push(cb); },
        onPullDown: function(cb) { callbacks.pullDown.push(cb); },
        enable: function() { config.enabled = true; },
        disable: function() { config.enabled = false; },
        setConfig: function(cfg) { for (var k in cfg) { if (config.hasOwnProperty(k)) config[k] = cfg[k]; } },
        destroy: function() {
            document.removeEventListener('touchstart', onTouchStart);
            document.removeEventListener('touchmove', onTouchMove);
            document.removeEventListener('touchend', onTouchEnd);
            for (var k in callbacks) { callbacks[k] = []; }
        }
    };

    window.CNAgentOS = window.CNAgentOS || {};
    window.CNAgentOS.gesture = GestureManager;

    document.addEventListener('DOMContentLoaded', function() {
        GestureManager.init();

        GestureManager.onSwipeLeft(function() {
            var modules = ['/chat_assistant', '/im/main'];
            var current = window.location.pathname;
            var idx = modules.indexOf(current);
            if (idx >= 0 && idx < modules.length - 1) {
                window.location.href = modules[idx + 1];
            }
        });
        GestureManager.onSwipeRight(function() {
            var modules = ['/chat_assistant', '/im/main'];
            var current = window.location.pathname;
            var idx = modules.indexOf(current);
            if (idx > 0) {
                window.location.href = modules[idx - 1];
            }
        });
        GestureManager.onPinch(function(data) {
            if (data.scale < 0.7) {
                window.history.back();
            }
        });
        GestureManager.onTripleTap(function() {
            var overlay = document.createElement('div');
            overlay.id = 'global-search-overlay';
            overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.7);z-index:99999;display:flex;align-items:center;justify-content:center';
            overlay.innerHTML = '<div style="background:#1e1e2e;border-radius:16px;padding:32px;width:500px;max-width:90%;"><h3 style="color:#e0e0e0;margin:0 0 16px;">全局搜索</h3><input id="global-search-input" type="text" placeholder="搜索用户、群组、数据..." style="width:100%;padding:12px;background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.1);border-radius:8px;color:#e0e0e0;font-size:16px;outline:none" autofocus><div id="global-search-results" style="margin-top:16px;max-height:300px;overflow-y:auto;color:#ccc;"></div></div>';
            document.body.appendChild(overlay);
            overlay.addEventListener('click', function(e) { if (e.target === overlay) overlay.remove(); });
            var input = document.getElementById('global-search-input');
            input.addEventListener('keydown', function(e) {
                if (e.key === 'Escape') overlay.remove();
            });
        });
    });
})();
