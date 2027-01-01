/* Offline presentation. Semua grafik memakai snapshot artefak di data.js. */
(() => {
  'use strict';
  const D = window.FLIGHT_DATA;
  if (!D) {
    document.querySelector('main').insertAdjacentHTML('afterbegin', '<p class="no-js">Data presentasi belum termuat. Pastikan data.js berada di folder yang sama dengan index.html, lalu buka kembali.</p>');
    return;
  }
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const C = { navy: '#142e46', blue: '#285e8b', orange: '#b84d13', bright: '#e77832', teal: '#22746c', muted: '#5b6e7e', line: '#d8e1e8', pale: '#e8f0f7', light: '#fff0e4' };
  const number = (n, decimals = 0) => Number(n).toLocaleString('id-ID', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const percent = (n, decimals = 2) => `${number(n * 100, decimals)}%`;
  const short = n => n >= 1e6 ? `${number(n / 1e6, 1)} jt` : n >= 1e3 ? `${number(n / 1e3, 0)} rb` : number(n);
  const esc = value => String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
  const text = (x, y, value, size = 14, fill = C.muted, extra = '') => `<text x="${x}" y="${y}" fill="${fill}" font-size="${size}" ${extra}>${esc(value)}</text>`;
  const line = (x1, y1, x2, y2, color = C.line, extra = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" ${extra}/>`;
  const rect = (x, y, w, h, fill, radius = 3, extra = '') => `<rect x="${x}" y="${y}" width="${Math.max(0, w)}" height="${Math.max(0, h)}" rx="${radius}" fill="${fill}" ${extra}/>`;
  const tip = content => `class="svg-interactive" tabindex="0" data-tooltip="${esc(content)}" aria-label="${esc(content)}"`;
  const svg = (id, title, content, w = 640, h = 330) => `<svg viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="${id}-title"><title id="${id}-title">${esc(title)}</title>${content}</svg>`;
  const mount = (id, content) => {
    const element = document.getElementById(id);
    if (element) { element.innerHTML = content; fitSvgTypography(element); }
  };
  function fitSvgTypography(root = document) {
    $$('svg[viewBox]', root).forEach(graph => {
      if (!graph.getBoundingClientRect().width) return;
      const matrix = graph.getScreenCTM();
      if (!matrix) return;
      const scale = Math.hypot(matrix.a, matrix.b);
      if (!scale) return;
      const view = graph.viewBox.baseVal;
      $$('text', graph).forEach(label => {
        const size = parseFloat(getComputedStyle(label).fontSize);
        // Ukuran minimum adalah piksel layar, bukan hanya unit di viewBox SVG.
        if (size * scale < 12) label.style.setProperty('font-size', `${12 / scale}px`, 'important');
        if (label.hasAttribute('transform')) return;
        const bounds = label.getBBox();
        let dx = bounds.x < view.x + 3 ? view.x + 3 - bounds.x : 0;
        if (bounds.x + bounds.width + dx > view.x + view.width - 3) dx += view.x + view.width - 3 - (bounds.x + bounds.width + dx);
        let dy = bounds.y < view.y + 2 ? view.y + 2 - bounds.y : 0;
        if (bounds.y + bounds.height + dy > view.y + view.height - 2) dy += view.y + view.height - 2 - (bounds.y + bounds.height + dy);
        if (dx && label.hasAttribute('x')) label.setAttribute('x', String(Number(label.getAttribute('x')) + dx));
        if (dy && label.hasAttribute('y')) label.setAttribute('y', String(Number(label.getAttribute('y')) + dy));
      });
    });
  }
  const axis = ({ xMin = 0, xMax = 1, yMin = 0, yMax = 1, xTicks = [], yTicks = [], xFormat = number, yFormat = number, left = 55, right = 22, top = 25, bottom = 48, width = 640, height = 330 }) => {
    const x = value => left + (value - xMin) / (xMax - xMin) * (width - left - right);
    const y = value => height - bottom - (value - yMin) / (yMax - yMin) * (height - top - bottom);
    let markup = '';
    yTicks.forEach(value => { markup += line(left, y(value), width - right, y(value)) + text(left - 10, y(value) + 5, yFormat(value), 13, C.muted, 'text-anchor="end"'); });
    markup += line(left, height - bottom, width - right, height - bottom);
    xTicks.forEach(value => { markup += text(x(value), height - bottom + 25, xFormat(value), 13, C.muted, 'text-anchor="middle"'); });
    return { x, y, markup, width, height, left, right, top, bottom };
  };
  const metric = (label, value) => `<div><strong>${esc(value)}</strong><span>${esc(label)}</span></div>`;

  function drawIntro() {
    const delay = Number($('#delay-slider').value);
    const isDelayed = delay >= 15;
    const x = value => 38 + (value + 10) / 50 * 564;
    const color = isDelayed ? C.orange : C.blue;
    const planeY = 135 - 47 * Math.sin((delay + 10) / 50 * Math.PI);
    let content = rect(38, 190, x(15) - 38, 6, C.blue, 0) + rect(x(15), 190, 602 - x(15), 6, C.orange, 0);
    content += `<path d="M38 135 Q320 15 602 135" fill="none" stroke="${C.line}" stroke-width="2" stroke-dasharray="6 8"/>`;
    content += line(x(15), 35, x(15), 205, C.orange, 'stroke-dasharray="4 5"');
    content += text(x(15) + 9, 43, 'BATAS 15 MENIT', 12, C.orange, 'font-weight="600"');
    [-10, 0, 15, 40].forEach(value => {
      const minutes = 600 + value;
      content += line(x(value), 188, x(value), 204, value >= 15 ? C.orange : C.blue);
      content += text(x(value), 229, `${String(Math.floor(minutes / 60)).padStart(2, '0')}.${String(minutes % 60).padStart(2, '0')}`, 15, value === 15 ? C.orange : C.muted, 'text-anchor="middle"');
    });
    content += `<circle cx="${x(delay)}" cy="${planeY}" r="27" fill="${isDelayed ? C.light : C.pale}"/><svg x="${x(delay) - 18}" y="${planeY - 18}" width="36" height="36" color="${color}"><use href="#icon-plane"/></svg>`;
    content += line(x(delay), planeY + 29, x(delay), 185, color, 'stroke-width="1.5"');
    mount('departure-chart', svg('departure', 'Simulasi batas label delay 15 menit; geser waktu aktual', content, 640, 250));
    const total = 600 + delay;
    $('#departure-time').textContent = `${String(Math.floor(total / 60)).padStart(2, '0')}.${String(total % 60).padStart(2, '0')}`;
    $('#delay-value').textContent = `${delay > 0 ? '+' : ''}${delay} menit`;
    const result = $('#intro-class');
    result.classList.toggle('class-zero', !isDelayed);
    $('strong', result).textContent = isDelayed ? '1' : '0';
    $('#delay-slider').setAttribute('aria-valuetext', `${delay} menit dari jadwal, kelas ${isDelayed ? 1 : 0}`);
  }

  function drawYears() {
    const entries = Object.entries(D.raw.years).sort(([a], [b]) => a.localeCompare(b));
    const a = axis({ xMin: 0, xMax: 5, yMax: 800000, yTicks: [0, 200000, 400000, 600000, 800000], yFormat: short, left: 62, top: 35 });
    let content = a.markup;
    entries.forEach(([year, data], i) => {
      const cx = a.x(i + 0.5);
      content += rect(cx - 32, a.y(data.rows), 64, a.y(0) - a.y(data.rows), year === '2023' ? C.orange : C.blue, 5,
        tip(`${year}${year === '2023' ? ' (Jan–Agu)' : ''}: ${number(data.rows)} penerbangan raw; ${number(data.cancelled)} dibatalkan.`));
      content += text(cx, a.y(data.rows) - 11, short(data.rows), 16, C.navy, 'text-anchor="middle" font-weight="600"');
      content += text(cx, 309, year + (year === '2023' ? '*' : ''), 15, C.muted, 'text-anchor="middle"');
    });
    mount('year-chart', svg('years', 'Jumlah baris raw per tahun; 2023 hanya Januari sampai Agustus', content));
  }

  function drawMissing() {
    const fields = [['Kode pembatalan', 'CANCELLATION_CODE'], ['Penyebab delay (5 kolom)', 'DELAY_DUE_CARRIER'], ['ARR_DELAY', 'ARR_DELAY'], ['DEP_DELAY', 'DEP_DELAY'], ['DEP_TIME', 'DEP_TIME'], ['Durasi terjadwal', 'CRS_ELAPSED_TIME']];
    if (innerWidth < 580) {
      mount('missing-chart', `<div class="mobile-missing">${fields.map(([label, field]) => {
        const count = D.raw.missing[field], share = count / D.raw.rows;
        return `<div><span>${esc(label)}</span><strong>${field === 'CRS_ELAPSED_TIME' ? '14 baris' : percent(share)}</strong><div class="missing-track"><i style="width:${Math.max(share * 100, 0.5)}%"></i></div></div>`;
      }).join('')}</div>`);
      return;
    }
    let content = '';
    fields.forEach(([label, field], i) => {
      const y = 15 + i * 47;
      const missing = D.raw.missing[field];
      const share = missing / D.raw.rows;
      content += text(0, y + 19, label, 14, C.navy);
      content += rect(194, y + 3, 340, 22, C.pale, 4);
      content += rect(194, y + 3, Math.max(share * 340, missing ? 2 : 0), 22, i < 2 ? C.orange : C.blue, 4,
        tip(`${field}: ${number(missing)} kosong dari ${number(D.raw.rows)} baris (${percent(share, 4)}).`));
      content += text(552, y + 20, field === 'CRS_ELAPSED_TIME' ? '14 baris' : percent(share), 15, C.navy, 'font-weight="500"');
    });
    content += text(194, 315, 'Persentase terhadap seluruh 3 juta baris raw', 12);
    mount('missing-chart', svg('missing', 'Missing value raw; kolom kosong dapat bersifat struktural', content));
  }

  function drawTarget() {
    const share = D.raw.counts.delayed_15m / D.raw.counts.delay_eligible;
    const radius = 104, circumference = 2 * Math.PI * radius;
    let content = `<circle cx="233" cy="161" r="${radius}" fill="none" stroke="${C.blue}" stroke-width="48"/>`;
    content += `<circle cx="233" cy="161" r="${radius}" fill="none" stroke="${C.orange}" stroke-width="48" stroke-dasharray="${share * circumference} ${circumference}" transform="rotate(-90 233 161)" ${tip(`Kelas 1: ${number(D.raw.counts.delayed_15m)}; ${percent(share)} dari populasi non-cancelled E1.`)}/>`;
    content += text(233, 162, percent(share), 48, C.orange, 'text-anchor="middle" font-weight="600"');
    content += text(233, 190, 'delay ≥15 menit', 17, C.muted, 'text-anchor="middle"');
    content += rect(420, 110, 14, 14, C.blue) + text(445, 123, `${percent(1 - share)} · kelas 0`, 18, C.navy);
    content += rect(420, 165, 14, 14, C.orange) + text(445, 178, `${percent(share)} · kelas 1`, 18, C.navy);
    mount('target-chart', svg('target', 'Distribusi target E1: 81,82 persen kelas 0 dan 18,18 persen kelas 1', content));
  }

  const evolution = {
    airline: { raw: ['AIRLINE_CODE', '“ ua ”', 'Kategori pada raw'], prepared: ['AIRLINE_CODE', 'UA', 'Trim spasi + huruf kapital'], ready: ['category__AIRLINE_CODE_*', 'UA = 1', '18 kolom one-hot maskapai'], reason: '<b>One-hot encoding</b> membuat kategori menjadi angka tanpa memberi urutan palsu. Contoh lainnya: ORIGIN dan DEST masing-masing menjadi 379 kolom dari kategori train.' },
    time: { raw: ['CRS_DEP_TIME', '1530', 'HHMM, bukan jam desimal'], prepared: ['SCHEDULED_DEP_MINUTES + SIN/COS', '930 menit', 'SIN −0,7934 · COS −0,6088'], ready: ['cyclic__SCHEDULED_DEP_MINUTES_*', '−0,7934 / −0,6088', 'Dua fitur sin/cos diteruskan'], reason: '<b>Konversi menit dan sin/cos</b> menjaga kedekatan 23.59 dengan 00.01. Jadwal 2400 menjadi 0 menit; jam invalid menjadi missing. Sin/cos sudah dibuat pada prepared.' },
    date: { raw: ['FL_DATE', '2022-01-03', 'Tanggal penerbangan'], prepared: ['MONTH + DAY_OF_WEEK + SIN/COS', '1 / 0', 'Januari / Senin → pasangan sin/cos'], ready: ['cyclic__MONTH_* + DAY_OF_WEEK_*', '4 fitur', 'Bulan dan hari: masing-masing sin/cos'], reason: '<b>Fitur siklik</b> mewakili kalender yang berulang. Tanggal mentah tetap menjadi metadata untuk split waktu; tidak dimasukkan langsung ke LR.' },
    duration: { raw: ['CRS_ELAPSED_TIME', '125 menit', 'Durasi perjalanan terjadwal'], prepared: ['CRS_ELAPSED_TIME + MISSING', '125 / flag 0', 'Validasi numerik dan nilai >0'], ready: ['continuous__CRS_ELAPSED_TIME', '−0,2306', 'Median train → StandardScaler train'], reason: '<b>Imputasi dan standardisasi</b> menangani missing dan menyetarakan skala. Pada E1 saat ini tidak ada durasi/jarak yang menjadi missing setelah filter; aturan tetap disiapkan.' },
    label: { raw: ['DEP_DELAY', '30 menit', 'Selisih keberangkatan aktual–jadwal'], prepared: ['DELAYED_15', '1', '30 ≥15 → kelas terlambat'], ready: ['y_{subset}.npy', '1', 'Target terpisah; bukan bagian dari X'], reason: '<b>Pemisahan target</b> mencegah kebocoran jawaban. DEP_DELAY tidak menjadi fitur LR. Nilai negatif dan ekstrem yang valid tetap digunakan untuk membentuk label.' }
  };
  let selectedFeature = 'airline';
  function drawEvolution() {
    const sample = evolution[selectedFeature];
    const stages = [['RAW', '32 kolom', sample.raw, ''], ['PREPARED', '24 kolom', sample.prepared, ''], ['MODEL-READY', '790 fitur X + y terpisah', sample.ready, 'ready']];
    mount('evolution-flow', stages.map(([title, count, fields, cls], i) => `${i ? '<svg aria-hidden="true"><use href="#icon-arrow"/></svg>' : ''}<article class="evolution-step ${cls}"><div class="stage-title"><span>${title}</span><span>${count}</span></div><span class="field-name">${esc(fields[0])}</span><strong class="field-value">${esc(fields[1])}</strong><span class="field-caption">${esc(fields[2])}</span></article>`).join(''));
    $('#feature-reason').innerHTML = sample.reason;
  }

  function matrixHtml(matrix, highlightFn = false) {
    const cells = [
      ['TN', matrix[0][0], 'Aktual 0 · prediksi 0', ''],
      ['FP', matrix[0][1], 'Aktual 0 · prediksi 1', 'is-wrong'],
      ['FN', matrix[1][0], 'Aktual 1 · prediksi 0', 'is-wrong' + (highlightFn ? ' highlight' : '')],
      ['TP', matrix[1][1], 'Aktual 1 · prediksi 1', 'is-hit']
    ];
    return cells.map(([name, count, label, cls]) => `<div class="matrix-cell ${cls}" data-cell="${name}" aria-label="${name}: ${number(count)}; ${label}"><strong>${number(count)}</strong><span>${name} · ${label}</span></div>`).join('');
  }
  let revealMissed = false;
  function drawBaseline() {
    const train = D.preprocessing.splits.train;
    const share = train.label_0 / train.rows;
    const width = 610;
    let content = rect(0, 49, width * share, 43, C.blue, 0, tip(`Train kelas 0: ${number(train.label_0)} (${percent(share)}).`));
    content += rect(width * share, 49, width * (1 - share), 43, C.orange, 0, tip(`Train kelas 1: ${number(train.label_1)} (${percent(1 - share)}).`));
    content += text(12, 78, `${percent(share)} · kelas 0`, 20, '#fff', 'font-weight="500"');
    content += text(width * share + 9, 78, percent(1 - share), 18, '#fff', 'font-weight="500"');
    content += text(0, 125, `${number(train.label_0)} · delay <15 menit`, 14) + text(width, 125, `${number(train.label_1)} · delay ≥15 menit`, 14, C.orange, 'text-anchor="end"');
    mount('train-balance-chart', svg('train-balance', 'Kelas mayoritas train adalah kelas 0, 84,16 persen', content, 640, 155));
    mount('baseline-matrix', matrixHtml(D.test.methods_validation.majority_baseline.confusion_matrix, revealMissed));
    $('#reveal-missed').setAttribute('aria-pressed', String(revealMissed));
    $('#reveal-missed').innerHTML = `${revealMissed ? '142.683 delay tidak terdeteksi' : 'Sorot delay yang terlewat'} <svg aria-hidden="true"><use href="#icon-arrow"/></svg>`;
  }

  function drawProbability() {
    const bins = D.calibration.bins.uniform.filter(row => row.lower_bound < 0.6);
    const a = axis({ xMax: 0.6, yMax: 350000, xTicks: [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], yTicks: [0, 100000, 200000, 300000], xFormat: v => number(v, 1), yFormat: short, left: 62, top: 34 });
    let content = a.markup;
    bins.forEach(bin => {
      const x = a.x(bin.lower_bound) + 5, w = a.x(bin.upper_bound) - a.x(bin.lower_bound) - 10;
      const h = Math.max(2, a.y(0) - a.y(bin.count));
      content += rect(x, a.y(0) - h, w, h, bin.lower_bound >= 0.5 ? C.orange : C.blue, 4,
        tip(`Skor ${percent(bin.lower_bound, 0)}–${percent(bin.upper_bound, 0)}: ${number(bin.count)} penerbangan validation.`));
      content += text(x + w / 2, a.y(0) - h - 9, short(bin.count), 14, C.navy, 'text-anchor="middle"');
    });
    content += line(a.x(0.5), 30, a.x(0.5), a.y(0), C.orange, 'stroke-width="2" stroke-dasharray="5 5"');
    content += text(a.x(0.5) + 6, 25, 'threshold 0,5', 13, C.orange);
    content += text(350, 329, 'Probabilitas kelas terlambat', 12, C.muted, 'text-anchor="middle"');
    mount('probability-chart', svg('probabilities', 'Histogram probabilitas validation; hanya 54 baris mencapai threshold 0,5', content, 640, 343));
  }

  const thresholdRows = D.threshold.rows.filter(row => row.threshold >= 0.1 && row.threshold <= 0.5)
    .filter((row, index, rows) => rows.findIndex(other => Math.abs(other.threshold - row.threshold) < 1e-12) === index);
  let thresholdIndex = thresholdRows.findIndex(row => row.is_selected);
  let calibrationMode = 'uniform';
  function drawThreshold() {
    const current = thresholdRows[thresholdIndex];
    const a = axis({ xMin: 0.1, xMax: 0.5, yMax: 1, xTicks: [0.1, 0.2, 0.3, 0.4, 0.5], yTicks: [0, 0.25, 0.5, 0.75, 1], xFormat: v => number(v, 1), yFormat: v => number(v, 2), top: 35 });
    let content = a.markup;
    [['precision_class_1', C.blue], ['recall_class_1', C.orange], ['f1_class_1', C.teal]].forEach(([key, color]) => {
      const points = thresholdRows.map(row => `${a.x(row.threshold)},${a.y(row[key])}`).join(' ');
      content += `<polyline points="${points}" fill="none" stroke="${color}" stroke-width="2.8" stroke-linejoin="round"/>`;
      content += `<circle cx="${a.x(current.threshold)}" cy="${a.y(current[key])}" r="5" fill="${color}" stroke="white" stroke-width="2"/>`;
    });
    content += line(a.x(current.threshold), 27, a.x(current.threshold), a.y(0), C.navy, 'stroke-dasharray="4 5"');
    content += text(Math.min(a.x(current.threshold) + 9, 520), 23, `t = ${number(current.threshold, 4)}`, 13, C.navy, 'font-weight="600"');
    content += text(350, 328, 'Threshold probabilitas · validation', 12, C.muted, 'text-anchor="middle"');
    mount('threshold-chart', svg('threshold-sweep', 'Precision, recall, dan F1 pada berbagai threshold validation', content, 640, 343));
    $('#threshold-value').textContent = number(current.threshold, 4);
    const slider = $('#threshold-slider');
    slider.max = String(thresholdRows.length - 1);
    slider.value = String(thresholdIndex);
    slider.setAttribute('aria-valuetext', `Threshold ${number(current.threshold, 4)}; F1 ${number(current.f1_class_1, 4)}`);
    $('#threshold-metrics').innerHTML = metric('Precision', percent(current.precision_class_1, 1)) + metric('Recall', percent(current.recall_class_1, 1)) + metric('F1', number(current.f1_class_1, 4)) + `<p>${number(current.tp)} delay terdeteksi<br>${number(current.fp)} peringatan keliru</p>`;
    $('#best-threshold').classList.toggle('is-active', current.is_selected);
    $('#default-threshold').classList.toggle('is-active', Math.abs(current.threshold - 0.5) < 1e-12);
    $('#best-threshold').setAttribute('aria-pressed', String(current.is_selected));
    $('#default-threshold').setAttribute('aria-pressed', String(Math.abs(current.threshold - 0.5) < 1e-12));
  }

  function drawCalibration() {
    const bins = D.calibration.bins[calibrationMode].filter(row => row.count > 0);
    const a = axis({ xMax: 0.6, yMax: 0.6, xTicks: [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], yTicks: [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], xFormat: v => percent(v, 0), yFormat: v => percent(v, 0), left: 57, top: 28 });
    let content = a.markup;
    content += line(a.x(0), a.y(0), a.x(0.6), a.y(0.6), '#9babb7', 'stroke-dasharray="5 6" stroke-width="1.5"');
    content += text(a.x(0.42), a.y(0.51), 'prediksi = aktual', 12, C.muted, 'transform="rotate(-28 ' + a.x(0.42) + ' ' + a.y(0.51) + ')"');
    content += `<polyline points="${bins.map(row => `${a.x(row.mean_probability)},${a.y(row.observed_delay_rate)}`).join(' ')}" fill="none" stroke="${C.blue}" stroke-width="2.5"/>`;
    const largest = Math.max(...bins.map(row => row.count));
    bins.forEach((row, i) => {
      const description = `n=${number(row.count)}; prediksi ${percent(row.mean_probability)}; aktual ${percent(row.observed_delay_rate)}.`;
      content += `<circle cx="${a.x(row.mean_probability)}" cy="${a.y(row.observed_delay_rate)}" r="${4 + 7 * Math.sqrt(row.count / largest)}" fill="${C.blue}" stroke="white" stroke-width="2" data-bin="${i}" role="button" ${tip(description)}/>`;
    });
    content += text(340, 328, 'Rata-rata probabilitas prediksi', 12, C.muted, 'text-anchor="middle"');
    content += text(63, 16, 'Proporsi delay aktual', 12);
    mount('calibration-chart', svg('reliability', 'Reliability diagram; titik di atas diagonal berarti risiko diremehkan', content, 640, 343));
  }

  let activeMethod = 'lr_selected_threshold';
  function drawTest() {
    const names = ['majority_baseline', 'lr_threshold_0_5', 'lr_selected_threshold'];
    const labels = ['MB', 'LR 0,5', 'LR 0,1622'];
    const height = innerWidth >= 1000 && innerHeight <= 760 ? 190 : 250;
    const a = axis({ xMin: 0, xMax: 3, yMax: 1, yTicks: [0, 0.25, 0.5, 0.75, 1], yFormat: v => percent(v, 0), left: 52, top: 27, bottom: 35, height });
    let backgrounds = '', bars = '';
    names.forEach((name, i) => {
      const row = D.test.methods_test[name], center = a.x(i + 0.5);
      if (name === activeMethod) backgrounds += rect(center - 76, 16, 152, height - 30, C.pale, 10);
      [['precision_class_1', -44, C.blue, 'Precision'], ['recall_class_1', 4, C.orange, 'Recall']].forEach(([key, offset, color, label]) => {
        const value = row.metrics[key];
        const defined = key !== 'precision_class_1' || row.metric_status.precision_defined;
        bars += rect(center + offset, a.y(value), 40, Math.max(1, a.y(0) - a.y(value)), color, 3,
          tip(`${labels[i]} · ${label}: ${defined ? percent(value, 4) : 'tidak terdefinisi (tanpa prediksi positif)'}.`));
        const labelValue = value > 0 && value < 0.001 ? '<0,1%' : percent(value, 1);
        bars += text(center + offset + 20, a.y(value) - 8, defined ? labelValue : '—', 13, color, 'text-anchor="middle" font-weight="600"');
      });
      bars += text(center, height - 5, labels[i], 14, name === activeMethod ? C.navy : C.muted, 'text-anchor="middle" font-weight="500"');
    });
    mount('test-comparison-chart', svg('test-comparison', 'Precision dan recall tiga aturan keputusan pada test', backgrounds + a.markup + bars, 640, height + 10));
    const current = D.test.methods_test[activeMethod];
    const title = { majority_baseline: 'Majority Baseline', lr_threshold_0_5: 'LR threshold 0,5', lr_selected_threshold: 'LR threshold validation' }[activeMethod];
    $('#test-method-name').textContent = title;
    mount('test-matrix', matrixHtml(current.confusion_matrix, true));
    mount('test-metric-strip', metric('Recall', percent(current.metrics.recall_class_1)) + metric('Precision', current.metric_status.precision_defined ? percent(current.metrics.precision_class_1) : '—') + metric('F1', number(current.metrics.f1_class_1, 4)) + metric('Accuracy', percent(current.metrics.accuracy)));
    const validF1 = D.test.methods_validation[activeMethod].metrics.f1_class_1;
    $('#test-period-note').textContent = `F1 validation ${number(validF1, 4)} → test ${number(current.metrics.f1_class_1, 4)}. Threshold tidak dipilih ulang dari test; model dan probabilitas tetap.`;
  }

  function horizontalEffects(id, rows, title, caption) {
    const min = Math.min(0, ...rows.map(row => row.value)) * 1.2;
    const max = Math.max(0, ...rows.map(row => row.value)) * 1.2;
    const xMin = min === max ? -1 : min, xMax = min === max ? 1 : max;
    const a = axis({ xMin, xMax, yMax: 1, xTicks: [xMin, 0, xMax], yTicks: [], xFormat: v => number(v, 2), left: 83, top: 20, height: 330, bottom: 52 });
    let content = a.markup + line(a.x(0), 15, a.x(0), 278, C.muted);
    const rowHeight = Math.min(55, 250 / Math.max(1, rows.length));
    const start = 25 + (250 - rows.length * rowHeight) / 2;
    rows.forEach((row, i) => {
      const y = start + i * rowHeight;
      const x = Math.min(a.x(0), a.x(row.value));
      const color = row.value > 0 ? C.orange : C.blue;
      content += text(72, y + 21, row.label, 15, C.navy, 'text-anchor="end"');
      content += rect(x, y + 3, Math.max(2, Math.abs(a.x(row.value) - a.x(0))), 27, color, 3, tip(row.tip));
    });
    content += text(360, 326, caption, 12, C.muted, 'text-anchor="middle"');
    mount(id, svg(id, title, content, 640, 340));
  }

  function drawInterpretation() {
    const source = $('#interpret-feature').value;
    if (['AIRLINE_CODE', 'ORIGIN', 'DEST'].includes(source)) {
      const rows = D.interpretation.category_comparisons.filter(row => row.source_feature === source);
      const ref = rows.find(row => row.is_reference);
      const nonReference = rows.filter(row => !row.is_reference);
      const high = nonReference.filter(row => row.log_odds_difference > 0).sort((a, b) => b.log_odds_difference - a.log_odds_difference).slice(0, 3);
      const low = nonReference.filter(row => row.log_odds_difference < 0).sort((a, b) => a.log_odds_difference - b.log_odds_difference).slice(0, 3);
      const chosen = [...high, ...low].sort((a, b) => b.log_odds_difference - a.log_odds_difference);
      horizontalEffects('interpretation-chart', chosen.map(row => ({ label: row.category + (row.low_train_support ? '*' : ''), value: row.log_odds_difference,
        tip: `${row.category} vs ${ref.category}: odds ratio ${number(row.odds_ratio_vs_reference, 4)}; n train=${number(row.train_count)}${row.low_train_support ? '; dukungan <100' : ''}.` })),
      'Selisih koefisien kategori terhadap acuan train', `Selisih log-odds terhadap ${ref.category}`);
      $('#interpretation-detail').innerHTML = `<h3>Acuan: <br>${esc(ref.category)}</h3><p>Kategori paling sering pada train: <b>${number(ref.train_count)}</b> observasi.</p><p>Bandingkan <b>selisih koefisien</b>, bukan tanda bobot mentah.</p><p class="takeaway">Odds ratio = exp(β kategori − β acuan).</p><p class="visual-note">* Dukungan train &lt;100. Odds ratio bukan rasio probabilitas atau tingkat delay aktual.</p>`;
      return;
    }
    if (source === 'numeric') {
      const rows = D.interpretation.numeric_effects;
      horizontalEffects('interpretation-chart', rows.map(row => ({ label: row.source_feature === 'DISTANCE' ? 'Jarak' : 'Durasi', value: row.coefficient_per_scaled_unit,
        tip: `${row.source_feature}: +${number(row.original_units_per_scaled_unit, 2)} ${row.unit} → odds ratio ${number(row.odds_ratio_per_scaled_unit, 4)}, fitur lain tetap.` })),
      'Koefisien durasi dan jarak per satu unit standardisasi', 'Koefisien per satu skala train');
      $('#interpretation-detail').innerHTML = `<h3>Hubungan <br>kondisional.</h3><p>Durasi: +${number(rows[0].original_units_per_scaled_unit, 2)} menit → odds ratio <b>${number(rows[0].odds_ratio_per_scaled_unit, 2)}</b>.</p><p>Jarak: +${number(rows[1].original_units_per_scaled_unit, 2)} mil → odds ratio <b>${number(rows[1].odds_ratio_per_scaled_unit, 2)}</b>.</p><p class="visual-note">Fitur lain tetap. Durasi dan jarak saling berkaitan; koefisien tidak membuktikan efek sebab-akibat.</p>`;
      return;
    }
    const rows = D.interpretation.cyclic_profiles.filter(row => row.source_feature === source);
    const summary = D.interpretation.cyclic_summary.find(row => row.source_feature === source);
    const isTime = source.includes('MINUTES');
    const yMinRaw = Math.min(...rows.map(row => row.log_odds_contribution));
    const yMaxRaw = Math.max(...rows.map(row => row.log_odds_contribution));
    const padding = Math.max(0.02, (yMaxRaw - yMinRaw) * 0.2);
    const yMin = yMinRaw - padding, yMax = yMaxRaw + padding;
    const xTicks = isTime ? [0, 360, 720, 1080, 1425] : source === 'MONTH' ? [1, 3, 5, 7, 9, 12] : [0, 1, 2, 3, 4, 5, 6];
    const xFormat = value => isTime ? `${String(Math.floor(value / 60)).padStart(2, '0')}:${String(value % 60).padStart(2, '0')}` : source === 'DAY_OF_WEEK' ? ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'][value] : number(value);
    const a = axis({ xMin: rows[0].value, xMax: rows[rows.length - 1].value, yMin, yMax, xTicks, yTicks: [yMinRaw, 0, yMaxRaw], xFormat, yFormat: v => number(v, 2), top: 30, left: 60 });
    let content = a.markup;
    content += `<polyline points="${rows.map(row => `${a.x(row.value)},${a.y(row.log_odds_contribution)}`).join(' ')}" fill="none" stroke="${C.blue}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
    const high = rows.reduce((best, row) => row.log_odds_contribution > best.log_odds_contribution ? row : best, rows[0]);
    const low = rows.reduce((best, row) => row.log_odds_contribution < best.log_odds_contribution ? row : best, rows[0]);
    [high, low].forEach((row, i) => { content += `<circle cx="${a.x(row.value)}" cy="${a.y(row.log_odds_contribution)}" r="6" fill="${i === 0 ? C.orange : C.blue}" stroke="white" stroke-width="2" ${tip(`${row.value_label}: kontribusi ${number(row.log_odds_contribution, 4)} log-odds.`)}/>`; });
    content += text(64, 16, 'Kontribusi log-odds · bukan probabilitas', 12);
    content += text(350, 328, isTime ? 'Jadwal lokal · grid 15 menit' : source === 'MONTH' ? 'Bulan' : 'Hari dalam minggu', 12, C.muted, 'text-anchor="middle"');
    mount('interpretation-chart', svg('cycle-interpretation', 'Gabungan pasangan sin/cos dan kontribusinya pada skor LR', content, 640, 343));
    $('#interpretation-detail').innerHTML = `<h3>Pasangan sin/cos, <br>satu pola.</h3><div class="detail-pair"><div><span class="interpret-detail-term">Kontribusi tertinggi</span><strong class="interpret-detail-value">${esc(summary.highest_contribution_at)}</strong></div><div><span class="interpret-detail-term">Terendah</span><strong class="interpret-detail-value">${esc(summary.lowest_contribution_at)}</strong></div></div><p>Fitur lain tetap. Puncak ini adalah kontribusi komponen model, bukan tingkat delay aktual.</p><p class="visual-note">Tidak dibuat ranking global dari besar koefisien mentah. Empat indikator missing konstan pada train.</p>`;
  }

  const slides = $$('.slide');
  let currentSlide = 0;
  const panelRenderers = {
    'raw-overview': drawYears, 'raw-quality': drawMissing, 'raw-target': drawTarget,
    'evo-features': drawEvolution, 'threshold-tuning': drawThreshold,
    'threshold-calibration': drawCalibration, 'interpret-features': drawInterpretation
  };
  function renderCurrent() {
    const id = slides[currentSlide].id;
    if (id === 'intro') drawIntro();
    if (id === 'baseline') drawBaseline();
    if (id === 'lr') drawProbability();
    if (id === 'test') drawTest();
    $$('[role="tabpanel"]', slides[currentSlide]).filter(panel => !panel.hidden).forEach(panel => panelRenderers[panel.id]?.());
  }
  function updateLocation() {
    const slide = slides[currentSlide];
    const panel = $('[role="tabpanel"]:not([hidden])', slide);
    history.replaceState(null, '', `#${slide.id}${panel ? '/' + panel.id : ''}`);
  }
  function goSlide(index, focus = false, updateHash = true) {
    currentSlide = Math.min(slides.length - 1, Math.max(0, index));
    slides.forEach((slide, i) => { slide.hidden = i !== currentSlide; slide.setAttribute('tabindex', '-1'); });
    $$('.section-nav [data-slide]').forEach(button => {
      if (Number(button.dataset.slide) === currentSlide) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    });
    $('#previous-slide').disabled = currentSlide === 0;
    $('#next-slide').disabled = currentSlide === slides.length - 1;
    $('#slide-position').textContent = String(currentSlide + 1).padStart(2, '0');
    $('#slide-progress').style.width = `${(currentSlide + 1) / slides.length * 100}%`;
    $('#slide-announcement').textContent = `Section ${currentSlide + 1} dari 8: ${slides[currentSlide].dataset.title}`;
    renderCurrent();
    if (updateHash) updateLocation();
    const activeButton = $('.section-nav [aria-current]');
    const nav = $('.section-nav');
    nav.scrollTo({ left: activeButton.offsetLeft - nav.offsetLeft - nav.clientWidth / 2 + activeButton.clientWidth / 2, behavior: 'auto' });
    window.scrollTo({ top: 0, behavior: 'auto' });
    if (focus) slides[currentSlide].focus({ preventScroll: true });
  }
  function activateTab(button, updateHash = true) {
    const tablist = button.closest('[role="tablist"]');
    $$('[role="tab"]', tablist).forEach(tab => {
      const selected = tab === button;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      const panel = document.getElementById(tab.getAttribute('aria-controls'));
      panel.hidden = !selected;
    });
    panelRenderers[button.dataset.tab]?.();
    if (updateHash) updateLocation();
  }
  function readLocation() {
    const [section, panel] = location.hash.replace(/^#/, '').split('/');
    const index = slides.findIndex(slide => slide.id === section);
    goSlide(index < 0 ? 0 : index, false, false);
    if (panel) {
      const button = $$('[role="tab"]', slides[currentSlide]).find(tab => tab.dataset.tab === panel);
      if (button) activateTab(button, false);
    }
  }
  let toastTimer;
  function showToast(message) {
    const element = $('#toast');
    clearTimeout(toastTimer);
    element.textContent = message;
    element.hidden = false;
    toastTimer = setTimeout(() => { element.hidden = true; }, 4000);
  }
  async function fullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) await document.documentElement.requestFullscreen();
      else showToast('Browser ini tidak menyediakan fullscreen. Gunakan menu browser atau F11.');
    } catch { showToast('Fullscreen belum diizinkan browser. Gunakan menu browser atau F11.'); }
  }

  $$('.section-nav [data-slide]').forEach(button => button.addEventListener('click', () => goSlide(Number(button.dataset.slide))));
  $('#previous-slide').addEventListener('click', () => goSlide(currentSlide - 1));
  $('#next-slide').addEventListener('click', () => goSlide(currentSlide + 1));
  $('#delay-slider').addEventListener('input', drawIntro);
  $$('[role="tab"]').forEach(button => {
    button.addEventListener('click', () => activateTab(button));
    button.addEventListener('keydown', event => {
      const tabs = $$('[role="tab"]', button.closest('[role="tablist"]'));
      let index = tabs.indexOf(button);
      if (event.key === 'ArrowRight') index = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') index = (index - 1 + tabs.length) % tabs.length;
      else if (event.key === 'Home') index = 0;
      else if (event.key === 'End') index = tabs.length - 1;
      else return;
      event.preventDefault(); event.stopPropagation();
      activateTab(tabs[index]); tabs[index].focus();
    });
  });
  $$('[data-feature]').forEach(button => button.addEventListener('click', () => {
    selectedFeature = button.dataset.feature;
    $$('[data-feature]').forEach(item => { item.classList.toggle('is-active', item === button); item.setAttribute('aria-pressed', String(item === button)); });
    drawEvolution();
  }));
  $('#reveal-missed').addEventListener('click', () => { revealMissed = !revealMissed; drawBaseline(); });
  $$('[data-probability]').forEach(button => button.addEventListener('click', () => {
    $$('[data-probability]').forEach(item => { item.classList.toggle('is-active', item === button); item.setAttribute('aria-pressed', String(item === button)); });
    $('#sample-probability').textContent = `${number(Number(button.dataset.probability), 2)} < 0,50`;
  }));
  $('#threshold-slider').addEventListener('input', event => { thresholdIndex = Number(event.target.value); drawThreshold(); });
  $('#best-threshold').addEventListener('click', () => { thresholdIndex = thresholdRows.findIndex(row => row.is_selected); drawThreshold(); });
  $('#default-threshold').addEventListener('click', () => { thresholdIndex = thresholdRows.findIndex(row => Math.abs(row.threshold - 0.5) < 1e-12); drawThreshold(); });
  $$('[data-calibration]').forEach(button => button.addEventListener('click', () => {
    calibrationMode = button.dataset.calibration;
    $$('[data-calibration]').forEach(item => { item.classList.toggle('is-active', item === button); item.setAttribute('aria-pressed', String(item === button)); });
    $('#calibration-detail').textContent = 'Klik titik untuk melihat jumlah observasi. Kelompok kosong tidak digambar sebagai titik nol.';
    drawCalibration();
  }));
  function showCalibrationBin(target) {
    const element = target.closest('[data-bin]');
    if (!element) return;
    const row = D.calibration.bins[calibrationMode].filter(item => item.count > 0)[Number(element.dataset.bin)];
    $('#calibration-detail').textContent = `${number(row.count)} penerbangan · prediksi ${percent(row.mean_probability)} · aktual ${percent(row.observed_delay_rate)} · gap ${number(row.observed_minus_predicted * 100, 2)} poin persentase.`;
  }
  $('#calibration-chart').addEventListener('click', event => showCalibrationBin(event.target));
  $('#calibration-chart').addEventListener('keydown', event => { if (['Enter', ' '].includes(event.key) && event.target.closest('[data-bin]')) { event.preventDefault(); showCalibrationBin(event.target); } });
  $$('[data-method]').forEach(button => button.addEventListener('click', () => {
    activeMethod = button.dataset.method;
    $$('[data-method]').forEach(item => { item.classList.toggle('is-active', item === button); item.setAttribute('aria-pressed', String(item === button)); });
    drawTest();
  }));
  $('#interpret-feature').addEventListener('change', drawInterpretation);
  $('#fullscreen-button').addEventListener('click', fullscreen);
  document.addEventListener('fullscreenchange', () => {
    $('#fullscreen-button').setAttribute('aria-label', document.fullscreenElement ? 'Keluar layar penuh' : 'Masuk layar penuh');
    renderCurrent();
  });
  $('#print-button').addEventListener('click', () => {
    // Isi section yang belum dikunjungi juga disiapkan sebelum dicetak.
    drawIntro(); drawYears(); drawMissing(); drawTarget(); drawEvolution(); drawBaseline();
    drawProbability(); drawThreshold(); drawCalibration(); drawTest(); drawInterpretation();
    window.print();
  });
  window.addEventListener('beforeprint', () => {
    drawIntro(); drawYears(); drawMissing(); drawTarget(); drawEvolution(); drawBaseline();
    drawProbability(); drawThreshold(); drawCalibration(); drawTest(); drawInterpretation();
  });
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.target.matches('input, select, textarea, [contenteditable="true"]') || event.defaultPrevented) return;
    if (event.key === 'ArrowRight' || event.key === 'PageDown') { event.preventDefault(); goSlide(currentSlide + 1, true); }
    else if (event.key === 'ArrowLeft' || event.key === 'PageUp') { event.preventDefault(); goSlide(currentSlide - 1, true); }
    else if (/^[1-8]$/.test(event.key)) { event.preventDefault(); goSlide(Number(event.key) - 1, true); }
    else if (event.key.toLowerCase() === 'f') { event.preventDefault(); fullscreen(); }
    else if (event.key === 'Home') { event.preventDefault(); goSlide(0, true); }
    else if (event.key === 'End') { event.preventDefault(); goSlide(7, true); }
  });
  let touchStart = null;
  $('main').addEventListener('touchstart', event => {
    if (event.target.closest('input,select,button,[role="button"],a')) { touchStart = null; return; }
    touchStart = { x: event.changedTouches[0].clientX, y: event.changedTouches[0].clientY };
  }, { passive: true });
  $('main').addEventListener('touchend', event => {
    if (!touchStart) return;
    const dx = event.changedTouches[0].clientX - touchStart.x, dy = event.changedTouches[0].clientY - touchStart.y;
    if (Math.abs(dx) > 85 && Math.abs(dx) > Math.abs(dy) * 2) goSlide(currentSlide + (dx < 0 ? 1 : -1));
    touchStart = null;
  }, { passive: true });
  const tooltip = $('#chart-tooltip');
  function showTip(target, clientX, clientY) {
    const element = target.closest('[data-tooltip]');
    if (!element) { tooltip.hidden = true; return; }
    tooltip.textContent = element.dataset.tooltip;
    tooltip.hidden = false;
    const bounds = element.getBoundingClientRect();
    const x = clientX ?? bounds.left + bounds.width / 2, y = clientY ?? bounds.top;
    tooltip.style.left = `${Math.max(10, Math.min(innerWidth - tooltip.offsetWidth - 10, x + 13))}px`;
    tooltip.style.top = `${Math.max(10, Math.min(innerHeight - tooltip.offsetHeight - 10, y + 16))}px`;
  }
  document.addEventListener('pointermove', event => showTip(event.target, event.clientX, event.clientY));
  document.addEventListener('focusin', event => showTip(event.target));
  document.addEventListener('focusout', () => { tooltip.hidden = true; });
  window.addEventListener('hashchange', readLocation);
  let resizeTimer;
  window.addEventListener('resize', () => {
    tooltip.hidden = true;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(renderCurrent, 120);
  });
  readLocation();
  document.fonts.ready.then(() => fitSvgTypography());
})();
