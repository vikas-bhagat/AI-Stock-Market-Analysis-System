/**
 * Live streaming-style stock chart (canvas).
 * Scrolls continuously left → right; green = upward move, red = downward (screen coords).
 */
(function (global) {
  'use strict';

  var COLORS = {
    bg: '#0b0d10',
    grid: 'rgba(255, 255, 255, 0.04)',
    gridMajor: 'rgba(255, 255, 255, 0.075)',
    up: '#22d37a',
    down: '#f43f5e',
    flat: '#64748b',
  };

  function clamp(v, a, b) {
    return Math.max(a, Math.min(b, v));
  }

  function LiveStockChart(canvas, options) {
    this.canvas = typeof canvas === 'string' ? document.querySelector(canvas) : canvas;
    if (!this.canvas) return;
    this.ctx = this.canvas.getContext('2d');
    this.opts = Object.assign(
      {
        stepPx: 3,
        scrollPxPerFrame: 1.1,
        volatility: 0.55,
        meanRevert: 0.04,
        lineWidth: 2.4,
        gridStepX: 52,
        gridStepY: 40,
      },
      options || {}
    );
    this._dpr = Math.min(window.devicePixelRatio || 1, 2);
    this._points = [];
    this._yNorm = 0.5;
    this._lastDraw = 0;
    this._raf = null;
    this._onResize = this.resize.bind(this);
    window.addEventListener('resize', this._onResize);
    this.resize();
  }

  LiveStockChart.prototype.resize = function () {
    var wrap = this.canvas.parentElement;
    var w = wrap ? wrap.clientWidth : window.innerWidth;
    var h = wrap ? wrap.clientHeight : 300;
    if (h < 180) h = 260;
    this._width = w;
    this._height = h;
    var dpr = this._dpr;
    this.canvas.width = Math.floor(w * dpr);
    this.canvas.height = Math.floor(h * dpr);
    this.canvas.style.width = w + 'px';
    this.canvas.style.height = h + 'px';
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this._reseed();
  };

  LiveStockChart.prototype._reseed = function () {
    var w = this._width;
    var step = this.opts.stepPx;
    var count = Math.ceil(w / step) + 12;
    this._points = [];
    this._yNorm = 0.45 + Math.random() * 0.12;
    for (var i = 0; i < count; i++) {
      this._evolveY();
      this._points.push({ x: i * step, y: this._normToY(this._yNorm) });
    }
  };

  LiveStockChart.prototype._evolveY = function () {
    var o = this.opts;
    var noise = (Math.random() - 0.5) * o.volatility * 0.014;
    var revert = (0.52 - this._yNorm) * o.meanRevert;
    this._yNorm = clamp(this._yNorm + noise + revert, 0.1, 0.9);
  };

  LiveStockChart.prototype._normToY = function (norm) {
    var pad = this._height * 0.1;
    return pad + (1 - norm) * (this._height - 2 * pad);
  };

  LiveStockChart.prototype._segmentStyle = function (y0, y1) {
    var dy = y1 - y0;
    if (Math.abs(dy) < 0.35) return COLORS.flat;
    return y1 < y0 ? COLORS.up : COLORS.down;
  };

  LiveStockChart.prototype._drawGrid = function () {
    var ctx = this.ctx;
    var w = this._width;
    var h = this._height;
    var gsx = this.opts.gridStepX;
    var gsy = this.opts.gridStepY;

    ctx.fillStyle = COLORS.bg;
    ctx.fillRect(0, 0, w, h);

    ctx.strokeStyle = COLORS.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (var x = 0; x <= w; x += gsx) {
      ctx.moveTo(Math.floor(x) + 0.5, 0);
      ctx.lineTo(Math.floor(x) + 0.5, h);
    }
    for (var yy = 0; yy <= h; yy += gsy) {
      ctx.moveTo(0, Math.floor(yy) + 0.5);
      ctx.lineTo(w, Math.floor(yy) + 0.5);
    }
    ctx.stroke();

    ctx.strokeStyle = COLORS.gridMajor;
    ctx.globalAlpha = 0.45;
    ctx.beginPath();
    ctx.moveTo(0, Math.floor(h / 2) + 0.5);
    ctx.lineTo(w, Math.floor(h / 2) + 0.5);
    ctx.stroke();
    ctx.globalAlpha = 1;
  };

  LiveStockChart.prototype.step = function () {
    var o = this.opts;
    var step = o.stepPx;
    var scroll = o.scrollPxPerFrame;

    for (var i = 0; i < this._points.length; i++) {
      this._points[i].x -= scroll;
    }

    while (this._points.length && this._points[0].x < -step * 3) {
      this._points.shift();
    }

    this._evolveY();
    var last = this._points[this._points.length - 1];
    var nx = last ? last.x + step : 0;
    this._points.push({ x: nx, y: this._normToY(this._yNorm) });

    while (this._points.length > 2000) {
      this._points.shift();
    }
  };

  LiveStockChart.prototype.draw = function () {
    this._drawGrid();
    var pts = this._points;
    if (pts.length < 2) return;

    var ctx = this.ctx;
    var lw = this.opts.lineWidth;

    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';

    for (var i = 1; i < pts.length; i++) {
      var c = this._segmentStyle(pts[i - 1].y, pts[i].y);
      ctx.strokeStyle = c === COLORS.up ? 'rgba(34, 211, 122, 0.22)' : c === COLORS.down ? 'rgba(244, 63, 94, 0.2)' : 'rgba(100, 116, 139, 0.15)';
      ctx.lineWidth = lw + 3.5;
      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.moveTo(pts[i - 1].x, pts[i - 1].y);
      ctx.lineTo(pts[i].x, pts[i].y);
      ctx.stroke();
    }

    for (var j = 1; j < pts.length; j++) {
      var c2 = this._segmentStyle(pts[j - 1].y, pts[j].y);
      ctx.strokeStyle = c2;
      ctx.lineWidth = lw;
      ctx.beginPath();
      ctx.moveTo(pts[j - 1].x, pts[j - 1].y);
      ctx.lineTo(pts[j].x, pts[j].y);
      ctx.stroke();
    }

    var lastPt = pts[pts.length - 1];
    var prevPt = pts[pts.length - 2];
    var head = this._segmentStyle(prevPt.y, lastPt.y);
    ctx.fillStyle = head;
    ctx.shadowColor = head;
    ctx.shadowBlur = 14;
    ctx.beginPath();
    ctx.arc(lastPt.x, lastPt.y, 3.6, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
  };

  LiveStockChart.prototype.start = function () {
    var self = this;
    function loop(t) {
      self._raf = requestAnimationFrame(loop);
      if (t - (self._lastDraw || 0) < 15) return;
      self._lastDraw = t;
      self.step();
      self.draw();
    }
    this._lastDraw = 0;
    this._raf = requestAnimationFrame(loop);
  };

  LiveStockChart.prototype.stop = function () {
    if (this._raf) cancelAnimationFrame(this._raf);
    this._raf = null;
  };

  LiveStockChart.prototype.destroy = function () {
    this.stop();
    window.removeEventListener('resize', this._onResize);
  };

  global.LiveStockChart = LiveStockChart;
})(typeof window !== 'undefined' ? window : this);
