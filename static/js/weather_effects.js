/**
 * CNAgentOS 天气特效引擎
 * 根据天气类型在页面背景渲染动态粒子特效
 * 支持：晴天、多云、雨天、雪天、雾天、雷暴
 */
(function() {
    'use strict';

    var currentWeather = 'none';
    var canvas = null;
    var ctx = null;
    var particles = [];
    var animId = null;
    var WIDTH = 0;
    var HEIGHT = 0;

    var effects = {
        sunny: {
            bg: 'linear-gradient(180deg, #87CEEB 0%, #FFE4B5 100%)',
            init: function() {
                for (var i = 0; i < 30; i++) {
                    particles.push({
                        x: Math.random() * WIDTH,
                        y: Math.random() * HEIGHT * 0.6,
                        r: Math.random() * 3 + 1,
                        speed: Math.random() * 0.3 + 0.1,
                        opacity: Math.random() * 0.3 + 0.1,
                        twinkle: Math.random() * Math.PI * 2
                    });
                }
            },
            update: function(p) {
                p.twinkle += 0.02;
                p.opacity = 0.1 + Math.abs(Math.sin(p.twinkle)) * 0.2;
            },
            render: function(p) {
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
                ctx.fillStyle = 'rgba(255, 255, 200, ' + p.opacity + ')';
                ctx.fill();
            }
        },
        cloudy: {
            bg: 'linear-gradient(180deg, #B0C4DE 0%, #D3D3D3 100%)',
            init: function() {
                for (var i = 0; i < 8; i++) {
                    particles.push({
                        x: Math.random() * WIDTH,
                        y: Math.random() * HEIGHT * 0.5,
                        w: Math.random() * 120 + 60,
                        h: Math.random() * 30 + 20,
                        speed: Math.random() * 0.3 + 0.1,
                        opacity: Math.random() * 0.2 + 0.1
                    });
                }
            },
            update: function(p) {
                p.x += p.speed;
                if (p.x > WIDTH + p.w) p.x = -p.w;
            },
            render: function(p) {
                ctx.fillStyle = 'rgba(255, 255, 255, ' + p.opacity + ')';
                ctx.beginPath();
                ctx.ellipse(p.x, p.y, p.w / 2, p.h / 2, 0, 0, Math.PI * 2);
                ctx.fill();
                ctx.beginPath();
                ctx.ellipse(p.x + p.w * 0.15, p.y - p.h * 0.3, p.w * 0.3, p.h * 0.5, 0, 0, Math.PI * 2);
                ctx.fill();
            }
        },
        rain: {
            bg: 'linear-gradient(180deg, #4a4a5a 0%, #2a2a3a 100%)',
            init: function() {
                for (var i = 0; i < 100; i++) {
                    particles.push({
                        x: Math.random() * WIDTH,
                        y: Math.random() * HEIGHT,
                        length: Math.random() * 15 + 5,
                        speed: Math.random() * 8 + 4,
                        opacity: Math.random() * 0.3 + 0.1
                    });
                }
            },
            update: function(p) {
                p.y += p.speed;
                p.x -= p.speed * 0.2;
                if (p.y > HEIGHT) { p.y = -p.length; p.x = Math.random() * WIDTH; }
            },
            render: function(p) {
                ctx.beginPath();
                ctx.moveTo(p.x, p.y);
                ctx.lineTo(p.x - 1, p.y - p.length);
                ctx.strokeStyle = 'rgba(180, 200, 255, ' + p.opacity + ')';
                ctx.lineWidth = 1;
                ctx.stroke();
            }
        },
        snow: {
            bg: 'linear-gradient(180deg, #d0d8e8 0%, #f0f0f0 100%)',
            init: function() {
                for (var i = 0; i < 80; i++) {
                    particles.push({
                        x: Math.random() * WIDTH,
                        y: Math.random() * HEIGHT,
                        r: Math.random() * 3 + 1,
                        speed: Math.random() * 1 + 0.3,
                        wind: Math.random() * 0.5 - 0.25,
                        opacity: Math.random() * 0.6 + 0.2
                    });
                }
            },
            update: function(p) {
                p.y += p.speed;
                p.x += p.wind;
                if (p.y > HEIGHT) { p.y = -p.r; p.x = Math.random() * WIDTH; }
                if (p.x > WIDTH) p.x = 0;
                if (p.x < 0) p.x = WIDTH;
            },
            render: function(p) {
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
                ctx.fillStyle = 'rgba(255, 255, 255, ' + p.opacity + ')';
                ctx.fill();
            }
        },
        fog: {
            bg: 'linear-gradient(180deg, #c8c8c8 0%, #e8e8e8 100%)',
            init: function() {
                for (var i = 0; i < 5; i++) {
                    particles.push({
                        y: (i / 5) * HEIGHT,
                        opacity: 0.03 + i * 0.02,
                        speed: Math.random() * 0.2 + 0.05,
                        offset: Math.random() * 1000
                    });
                }
            },
            update: function(p) {
                p.offset += p.speed;
            },
            render: function(p) {
                var gradient = ctx.createRadialGradient(WIDTH / 2, p.y, 0, WIDTH / 2, p.y, HEIGHT * 0.4);
                gradient.addColorStop(0, 'rgba(220, 220, 230, ' + p.opacity + ')');
                gradient.addColorStop(1, 'rgba(220, 220, 230, 0)');
                ctx.fillStyle = gradient;
                ctx.fillRect(0, 0, WIDTH, HEIGHT);
            }
        },
        thunder: {
            bg: 'linear-gradient(180deg, #1a1a2e 0%, #0d0d1a 100%)',
            init: function() {
                for (var i = 0; i < 80; i++) {
                    particles.push({
                        x: Math.random() * WIDTH,
                        y: Math.random() * HEIGHT,
                        length: Math.random() * 12 + 4,
                        speed: Math.random() * 6 + 2,
                        opacity: Math.random() * 0.2 + 0.05
                    });
                }
                particles.push({ flash: true, timer: 0, interval: Math.random() * 300 + 100 });
            },
            update: function(p) {
                if (p.flash) {
                    p.timer++;
                    if (p.timer >= p.interval) {
                        p.timer = 0;
                        p.interval = Math.random() * 300 + 100;
                    }
                } else {
                    p.y += p.speed;
                    p.x -= p.speed * 0.15;
                    if (p.y > HEIGHT) { p.y = -p.length; p.x = Math.random() * WIDTH; }
                }
            },
            render: function(p) {
                if (p.flash) {
                    if (p.timer < 3) {
                        ctx.fillStyle = 'rgba(255, 255, 255, 0.08)';
                        ctx.fillRect(0, 0, WIDTH, HEIGHT);
                    }
                } else {
                    ctx.beginPath();
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(p.x - 1, p.y - p.length);
                    ctx.strokeStyle = 'rgba(180, 200, 240, ' + p.opacity + ')';
                    ctx.lineWidth = 1;
                    ctx.stroke();
                }
            }
        }
    };

    function resize() {
        if (canvas) {
            WIDTH = window.innerWidth;
            HEIGHT = window.innerHeight;
            canvas.width = WIDTH;
            canvas.height = HEIGHT;
        }
    }

    function animate() {
        if (!ctx || !effects[currentWeather]) return;
        trackFPS();
        ctx.clearRect(0, 0, WIDTH, HEIGHT);

        for (var i = 0; i < particles.length; i++) {
            effects[currentWeather].update(particles[i]);
            effects[currentWeather].render(particles[i]);
        }
        animId = requestAnimationFrame(animate);
    }

    function stop() {
        if (animId) {
            cancelAnimationFrame(animId);
            animId = null;
        }
        if (canvas && canvas.parentNode) {
            canvas.parentNode.removeChild(canvas);
        }
        canvas = null;
        ctx = null;
        particles = [];
        currentWeather = 'none';
    }

    function start(weather) {
        if (!effects[weather]) return;
        stop();

        canvas = document.createElement('canvas');
        canvas.id = 'weather-effects-canvas';
        canvas.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:0;';
        document.body.prepend(canvas);

        ctx = canvas.getContext('2d');
        resize();
        currentWeather = weather;

        effects[weather].init();
        animId = requestAnimationFrame(animate);
    }

    var fpsFrames = 0, fpsLastTime = performance.now(), fpsValue = 0;

    function trackFPS() {
        fpsFrames++;
        var now = performance.now(), elapsed = now - fpsLastTime;
        if (elapsed >= 1000) { fpsValue = Math.round(fpsFrames * 1000 / elapsed); fpsFrames = 0; fpsLastTime = now; }
    }

    var WeatherEffects = {
        setWeather: function(weather) {
            // Map Chinese weather text to effect names
            var map = {
                '晴':'clear','sunny':'clear','clear':'clear',
                '雨':'rain','rain':'rain',
                '雪':'snow','snow':'snow',
                '云':'cloudy','cloudy':'cloudy','阴':'cloudy','overcast':'cloudy',
                '雾':'fog','fog':'fog',
                '雷':'thunder','thunder':'thunder'
            };
            var mapped = map[weather] || weather;
            if (mapped === currentWeather) return;
            if (mapped === 'none') {
                stop(); currentWeather = 'none';
                try { localStorage.setItem('wx_current', 'none'); } catch(e) {}
                return;
            }
            if (effects[mapped]) {
                start(mapped);
                try { localStorage.setItem('wx_current', mapped); } catch(e) {}
            }
        },
        stop: stop,
        getCurrent: function() { return currentWeather; },
        getParticleCount: function() { return particles.length; },
        getFPS: function() { return fpsValue; }
    };

    window.CNAgentOS = window.CNAgentOS || {};
    window.CNAgentOS.weatherEffects = WeatherEffects;

    // PostMessage bridge: respond to weather card iframe's stats requests
    window.addEventListener('message', function(e) {
        if (e.data === 'wx_stats') {
            e.source.postMessage({
                wx_particles: WeatherEffects.getParticleCount(),
                wx_fps: WeatherEffects.getFPS()
            }, '*');
        }
        // Accept weather change commands from iframe
        if (e.data && e.data.wx_set) {
            WeatherEffects.setWeather(e.data.wx_set);
        }
    });

    // Auto-restore weather from localStorage on page load
    document.addEventListener('DOMContentLoaded', function() {
        try {
            var saved = localStorage.getItem('wx_enabled');
            if (saved === 'false') return;
            var lastWx = localStorage.getItem('wx_current');
            if (lastWx && lastWx !== 'none' && effects[lastWx]) {
                setTimeout(function() { start(lastWx); }, 500);
            }
        } catch(e) {}
    });

    // Watch for weather card messages in IM (msg_type='weather_card')
    var origFetch = window.fetch;
    window.fetch = function() {
        return origFetch.apply(this, arguments).then(function(resp) {
            var cloned = resp.clone();
            try {
                cloned.json().then(function(data) {
                    if (data && data.extra_data && data.extra_data.weather) {
                        var w = data.extra_data.weather;
                        WeatherEffects.setWeather(w);
                    }
                }).catch(function(){});
            } catch(e) {}
            return resp;
        });
    };

    window.addEventListener('resize', resize);
})();
