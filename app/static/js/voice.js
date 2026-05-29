/**
 * CNAgentOS 语音播报引擎
 * 基于浏览器 Web Speech API (SpeechSynthesis)
 */
(function() {
    'use strict';

    var synth = window.speechSynthesis;
    var queue = [];
    var speaking = false;
    var config = {
        rate: 1.0,
        pitch: 1.0,
        volume: 0.8,
        lang: 'zh-CN',
        enabled: true,
        autoReadNewMessages: false
    };

    function loadConfig() {
        try {
            var saved = localStorage.getItem('cnagentos_voice_config');
            if (saved) {
                var parsed = JSON.parse(saved);
                for (var k in parsed) { if (config.hasOwnProperty(k)) config[k] = parsed[k]; }
            }
        } catch(e) {}
    }

    function saveConfig() {
        try {
            localStorage.setItem('cnagentos_voice_config', JSON.stringify(config));
        } catch(e) {}
    }

    function getBestVoice() {
        var voices = synth.getVoices();
        var preferred = voices.filter(function(v) {
            return v.lang.startsWith('zh') && v.localService;
        });
        if (preferred.length > 0) return preferred[0];
        preferred = voices.filter(function(v) { return v.lang.startsWith('zh'); });
        if (preferred.length > 0) return preferred[0];
        return voices[0];
    }

    function speakNext() {
        if (queue.length === 0) {
            speaking = false;
            return;
        }
        if (!config.enabled) {
            queue = [];
            speaking = false;
            return;
        }
        speaking = true;
        var item = queue.shift();
        var utterance = new SpeechSynthesisUtterance(item.text);
        utterance.rate = item.rate || config.rate;
        utterance.pitch = item.pitch || config.pitch;
        utterance.volume = item.volume || config.volume;
        utterance.lang = item.lang || config.lang;
        utterance.voice = item.voice || getBestVoice();

        utterance.onend = function() {
            if (item.onEnd) item.onEnd();
            speakNext();
        };
        utterance.onerror = function(e) {
            if (e.error !== 'canceled' && e.error !== 'interrupted') {
                if (item.onError) item.onError(e);
            }
            speakNext();
        };

        synth.speak(utterance);
    }

    var VoiceEngine = {
        speak: function(text, options) {
            if (!text) return;
            var item = { text: text };
            if (options) {
                if (options.rate) item.rate = options.rate;
                if (options.pitch) item.pitch = options.pitch;
                if (options.volume) item.volume = options.volume;
                if (options.onEnd) item.onEnd = options.onEnd;
                if (options.onError) item.onError = options.onError;
            }
            queue.push(item);
            if (!speaking) speakNext();
        },
        speakImmediate: function(text) {
            queue = [];
            synth.cancel();
            speaking = false;
            if (text) this.speak(text);
        },
        stop: function() {
            synth.cancel();
            queue = [];
            speaking = false;
        },
        pause: function() { synth.pause(); },
        resume: function() { synth.resume(); },
        isSpeaking: function() { return speaking || synth.speaking; },
        getQueueLength: function() { return queue.length; },
        setConfig: function(cfg) {
            for (var k in cfg) { if (config.hasOwnProperty(k)) config[k] = cfg[k]; }
            saveConfig();
        },
        getConfig: function() { return Object.assign({}, config); },
        getVoices: function() { return synth.getVoices(); },
        enable: function() { config.enabled = true; saveConfig(); },
        disable: function() { config.enabled = false; this.stop(); saveConfig(); },
        toggle: function() {
            if (config.enabled) this.disable(); else this.enable();
            return config.enabled;
        }
    };

    loadConfig();

    window.CNAgentOS = window.CNAgentOS || {};
    window.CNAgentOS.voice = VoiceEngine;

    document.addEventListener('DOMContentLoaded', function() {
        var bar = document.createElement('div');
        bar.id = 'voice-control-bar';
        bar.style.cssText = 'position:fixed;bottom:0;left:0;right:0;background:rgba(30,30,46,0.95);border-top:1px solid rgba(255,255,255,0.06);padding:6px 16px;z-index:99990;display:flex;align-items:center;gap:12px;font-size:12px;color:#9ca3af;justify-content:flex-end';
        bar.innerHTML = '<span style="cursor:pointer" title="语音播报开关" id="voice-toggle-btn"><i class="fas fa-volume-up"></i> 语音播报</span>'
            + '<span style="cursor:pointer" title="停止播报" id="voice-stop-btn"><i class="fas fa-stop"></i></span>'
            + '<span style="cursor:pointer" title="语速" id="voice-rate-btn">语速: <b>' + config.rate.toFixed(1) + 'x</b></span>';
        document.body.appendChild(bar);

        document.getElementById('voice-toggle-btn').addEventListener('click', function() {
            var enabled = VoiceEngine.toggle();
            this.innerHTML = enabled
                ? '<i class="fas fa-volume-up"></i> 语音播报(开)'
                : '<i class="fas fa-volume-mute"></i> 语音播报(关)';
        });
        document.getElementById('voice-stop-btn').addEventListener('click', function() {
            VoiceEngine.stop();
        });
        document.getElementById('voice-rate-btn').addEventListener('click', function() {
            var rates = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0];
            var idx = rates.indexOf(config.rate);
            config.rate = rates[(idx + 1) % rates.length];
            VoiceEngine.setConfig({ rate: config.rate });
            this.innerHTML = '语速: <b>' + config.rate.toFixed(2) + 'x</b>';
        });
    });
})();
