document.querySelectorAll('.lang-btn').forEach(function(btn) {
  btn.addEventListener('click', function() {
    var lang = this.getAttribute('data-lang');
    document.querySelectorAll('.lang-btn').forEach(function(b) { b.classList.remove('active'); });
    this.classList.add('active');
    renderArticle(lang);
  });
});

function renderArticle(lang) {
  var data = window.DAILY_CONTENT[lang] || window.DAILY_CONTENT['tw'];
  document.getElementById('art-date').innerText = window.DAILY_CONTENT.date + ' | Today in the Word';
  document.getElementById('art-title').innerText = data.title;
  document.getElementById('art-body').innerHTML = data.body.map(function(p) { return '<p>' + p + '</p>'; }).join('');
  document.getElementById('art-deeper-lbl').innerText = data.deeperLbl;
  document.getElementById('art-deeper').innerText = data.deeper;
  document.getElementById('art-pray-lbl').innerText = data.prayLbl;
  document.getElementById('art-pray').innerText = data.pray;
}

var dateStr = window.DAILY_CONTENT.date;

function saveNotes(isManual) {
  try {
    var all = JSON.parse(localStorage.getItem('4wj_all_journal') || '{}');
    all[dateStr] = {
      q1: document.getElementById('q1').value,
      q2: document.getElementById('q2').value,
      q3: document.getElementById('q3').value,
      q4: document.getElementById('q4').value
    };
    localStorage.setItem('4wj_all_journal', JSON.stringify(all));
    document.getElementById('msg').style.color = '#16a34a';
    document.getElementById('msg').innerText = isManual ? '✓ 已成功儲存至您的手機！' : '✓ 已自動暫存';
  } catch (e) {
    document.getElementById('msg').style.color = '#dc2626';
    document.getElementById('msg').innerText = '⚠️ 請勿使用無痕模式，否則無法儲存';
  }
}

['q1', 'q2', 'q3', 'q4'].forEach(function(id) {
  document.getElementById(id).addEventListener('input', function() { saveNotes(false); });
});

document.getElementById('btn-save').addEventListener('click', function() { saveNotes(true); });

document.getElementById('btn-copy').addEventListener('click', function() {
  var text = '【4WJ Daily Wisdom 查經筆記】' + dateStr + '\n\n' +
    '1. 共鳴：\n' + (document.getElementById('q1').value || '-') + '\n\n' +
    '2. 看見耶穌：\n' + (document.getElementById('q2').value || '-') + '\n\n' +
    '3. 順服行動：\n' + (document.getElementById('q3').value || '-') + '\n\n' +
    '4. 祝福對象：\n' + (document.getElementById('q4').value || '-');
  if (navigator.clipboard) { navigator.clipboard.writeText(text); }
  document.getElementById('msg').style.color = '#16a34a';
  document.getElementById('msg').innerText = '✓ 已複製今日筆記！';
});

document.getElementById('btn-hist').addEventListener('click', function() {
  var box = document.getElementById('history-box');
  box.style.display = (box.style.display === 'block') ? 'none' : 'block';
  if (box.style.display === 'block') {
    var all = JSON.parse(localStorage.getItem('4wj_all_journal') || '{}');
    var dates = Object.keys(all).reverse();
    box.innerHTML = dates.length ? dates.map(function(d) {
      var n = all[d];
      return '<div class="history-item"><strong>📅 ' + d + '</strong>\n1. 共鳴：' + (n.q1 || '-') + '\n2. 看見耶穌：' + (n.q2 || '-') + '\n3. 順服行動：' + (n.q3 || '-') + '\n4. 祝福對象：' + (n.q4 || '-') + '</div>';
    }).join('') : '<p style="color:#64748b;text-align:center;">尚無歷史筆記。</p>';
  }
});

renderArticle('tw');
try {
  var saved = JSON.parse(localStorage.getItem('4wj_all_journal') || '{}');
  if (saved[dateStr]) {
    ['q1', 'q2', 'q3', 'q4'].forEach(function(k) { document.getElementById(k).value = saved[dateStr][k] || ''; });
  }
} catch (e) {}
