(function () {
  const $ = (id) => document.getElementById(id);
  const TYPE_LABEL = { single: '객관식', multi: '체크박스', text: '주관식' };

  let survey = null;
  let running = false;

  $('version').textContent = 'v' + chrome.runtime.getManifest().version;

  function setStatus(text, kind) {
    const el = $('status');
    el.textContent = text || '';
    el.className = kind || '';
  }

  function renderWarnings(list) {
    const ul = $('pvWarn');
    ul.textContent = '';
    (list || []).forEach(function (w) {
      const li = document.createElement('li');
      li.textContent = w;
      ul.appendChild(li);
    });
    ul.hidden = !(list && list.length);
  }

  function renderPreview(s) {
    $('preview').hidden = false;
    $('pvTitle').textContent = s.title || '(제목 없음)';
    $('pvCount').textContent = s.questions.length + '문항';
    const list = $('pvList');
    list.textContent = '';
    s.questions.forEach(function (q) {
      const li = document.createElement('li');
      li.textContent = q.title + ' ';
      const small = document.createElement('small');
      small.textContent = '· ' + TYPE_LABEL[q.type] + (q.type === 'text' ? '' : ' ' + q.choices.length + '개') + (q.required ? ' · 필수' : '');
      li.appendChild(small);
      list.appendChild(li);
    });
  }

  $('file').addEventListener('change', async function (e) {
    const file = e.target.files[0];
    survey = null;
    $('run').disabled = true;
    $('preview').hidden = true;
    setStatus('');
    if (!file) return;

    $('fileLabel').textContent = file.name;
    renderWarnings([]);
    try {
      let parsed;
      let warnings = [];
      if (/\.xlsx$/i.test(file.name)) {
        const r = await window.parseSurveyXlsx(await file.arrayBuffer());
        parsed = r.survey;
        warnings = r.warnings;
      } else if (/\.xls$/i.test(file.name)) {
        setStatus('옛날 형식(.xls)은 읽을 수 없어요. 엑셀에서 [다른 이름으로 저장]으로 .xlsx 로 저장해 주세요.', 'error');
        return;
      } else {
        parsed = window.parseSurveyMd(await file.text());
        if (parsed.questions.length === 0) {
          setStatus('질문을 찾지 못했어요. **Q1. 질문** 형태의 줄이 있는지 확인해 주세요.', 'error');
          return;
        }
      }
      survey = parsed;
      renderPreview(parsed);
      renderWarnings(warnings);
      $('run').disabled = false;
    } catch (err) {
      setStatus(err.message, 'error');
    }
  });

  $('run').addEventListener('click', async function () {
    if (!survey || running) return;
    const newForm = $('newForm').checked;

    let tabId = null;
    if (!newForm) {
      const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
      const tab = tabs[0];
      const url = (tab && tab.url) || '';
      if (!/^https:\/\/docs\.google\.com\/forms\/d\/[^/]+\/edit/.test(url)) {
        setStatus('구글폼 편집 화면(…/forms/d/…/edit)을 연 탭에서 눌러 주세요.', 'error');
        return;
      }
      tabId = tab.id;
    }

    running = true;
    $('run').disabled = true;
    try {
      await chrome.runtime.sendMessage({
        type: 'jeju-start',
        newForm: newForm,
        tabId: tabId,
        fillTitle: $('fillTitle').checked,
        data: window.numberQuestions(survey, $('numberQ').checked),
      });
      setStatus(newForm ? '새 구글폼 탭을 열었어요. 그 화면에서 진행 상황이 보여요.' : '입력을 시작했어요. 구글폼 화면에서 진행 상황이 보여요.', 'ok');
    } catch (err) {
      if (/Receiving end does not exist|Could not establish connection/i.test(err.message)) {
        setStatus('확장 프로그램이 새 버전으로 갱신되지 않았어요.\nchrome://extensions 에서 이 확장 프로그램의 새로고침(↻) 버튼을 누른 뒤, 이 팝업을 닫았다가 다시 열어 주세요.', 'error');
      } else {
        setStatus('시작하지 못했어요: ' + err.message, 'error');
      }
    } finally {
      running = false;
      $('run').disabled = false;
    }
  });
})();
