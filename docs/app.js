const css = getComputedStyle(document.documentElement);
const color = name => css.getPropertyValue('--' + name).trim();
const SLOTS = [
  ['night', 'madrugada', '0–5'],
  ['morning', 'mañana', '6–11'],
  ['afternoon', 'tarde', '12–17'],
  ['evening', 'noche', '18–23']
];
const fmt = n => Math.round(n).toLocaleString('es-ES');

fetch('gold_summary.json')
  .then(r => {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  })
  .then(draw)
  .catch(e => {
    document.querySelector('main').insertAdjacentHTML('afterbegin',
      '<p class="err">No se pudo cargar gold_summary.json (' + e.message + '). Sirve esta carpeta con <code>python -m http.server</code> en lugar de abrir el archivo directamente.</p>');
  });

function draw(d) {
  Chart.defaults.color = color('mute');
  Chart.defaults.borderColor = color('line');
  Chart.defaults.font.family = "'JetBrains Mono', ui-monospace, monospace";
  Chart.defaults.font.size = 11;

  // Tooltips con estilo HUD
  const tooltip = Chart.defaults.plugins.tooltip;
  tooltip.backgroundColor = 'rgba(10, 15, 29, 0.95)';
  tooltip.borderColor = color('accent');
  tooltip.borderWidth = 1;
  tooltip.titleColor = color('accent');
  tooltip.bodyColor = color('ink');
  tooltip.padding = 10;
  tooltip.cornerRadius = 4;
  tooltip.titleFont = { family: "'Orbitron', sans-serif", weight: '700' };

  // Leyenda de Chart.js (gráfico diario)
  Chart.defaults.plugins.legend.labels.color = color('mute');
  Chart.defaults.plugins.legend.labels.boxWidth = 10;
  Chart.defaults.plugins.legend.labels.boxHeight = 10;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    Chart.defaults.animation = false;
  }

  document.getElementById('stamp').textContent = 'Actualizado el ' +
    new Date(d.generated_at).toLocaleDateString('es-ES', { day: 'numeric', month: 'short', year: 'numeric' }) + '.';

  const k = d.kpis;
  const stats = [
    [fmt(k.total_minutes), 'minutos escuchados'],
    [fmt(k.total_plays), 'reproducciones'],
    [fmt(k.distinct_artists), 'artistas'],
    [Math.round(k.discovery_rate * 100) + '%', 'de reproducciones fueron canciones nuevas']
  ];
  document.getElementById('stats').innerHTML =
    stats.map(s => '<div><b>' + s[0] + '</b><span>' + s[1] + '</span></div>').join('');

  document.getElementById('legend').innerHTML = SLOTS.map(s =>
    '<span><i style="background:' + color(s[0]) + '"></i>' + s[1] + ' (' + s[2] + 'h)</span>').join('');

  new Chart('hours', {
    type: 'bar',
    data: {
      labels: d.by_hour.map(h => h.hour),
      datasets: [{
        data: d.by_hour.map(h => h.n_plays),
        backgroundColor: d.by_hour.map(h => color(h.time_slot)),
        borderColor: d.by_hour.map(h => color(h.time_slot)),
        borderWidth: 1,
        borderRadius: 2
      }]
    },
    options: {
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: items => items[0].label + ':00',
            label: ctx => ctx.parsed.y + ' reproducciones',
            afterLabel: ctx => fmt(d.by_hour[ctx.dataIndex].minutes_listened) + ' min'
          }
        }
      },
      scales: {
        y: { beginAtZero: true, grid: { color: color('line') } },
        x: { grid: { display: false } }
      }
    }
  });

  new Chart('artists', {
    type: 'bar',
    data: {
      labels: d.top_artists.map(a => a.artist_name),
      datasets: [{
        data: d.top_artists.map(a => a.minutes_listened),
        backgroundColor: color('cyan'),
        borderColor: color('cyan'),
        borderWidth: 1,
        borderRadius: 2
      }]
    },
    options: {
      indexAxis: 'y',
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => fmt(ctx.parsed.x) + ' min'
          }
        }
      },
      scales: {
        x: { beginAtZero: true, grid: { color: color('line') } },
        y: { grid: { display: false } }
      }
    }
  });

  new Chart('daily', {
    type: 'bar',
    data: {
      labels: d.daily.map(r => r.date.slice(5)),
      datasets: [
        { label: 'Canciones nuevas', data: d.daily.map(r => r.n_discovery_plays), backgroundColor: color('emerald') },
        { label: 'Repetidas', data: d.daily.map(r => r.n_repeat_plays), backgroundColor: color('repeat') }
      ]
    },
    options: {
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom' }
      },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: { stacked: true, beginAtZero: true, grid: { color: color('line') } }
      }
    }
  });
}
