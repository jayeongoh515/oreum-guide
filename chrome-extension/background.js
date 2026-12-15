/**
 * 백그라운드: 새 구글폼 탭을 열고, 편집 화면이 뜨면 content.js 를 넣어 입력을 시작시킵니다.
 * 팝업은 새 탭이 열리면 닫히기 때문에 이 일을 팝업이 아니라 여기서 합니다.
 * 입력 자체는 페이지 안에서 이어서 진행되므로 이 스크립트가 중간에 멈춰도 상관없습니다.
 */
const NEW_FORM_URL = 'https://docs.google.com/forms/create';
const EDIT_URL = /^https:\/\/docs\.google\.com\/forms\/d\/[^/]+\/edit/;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForEditor(tabId, timeoutMs) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    let tab;
    try { tab = await chrome.tabs.get(tabId); } catch (e) { throw new Error('구글폼 탭이 닫혔어요.'); }
    if (tab.url && EDIT_URL.test(tab.url) && tab.status === 'complete') return tab;
    await sleep(500);   // 로그인 화면이면 사용자가 로그인할 때까지 기다림
  }
  throw new Error('구글폼 편집 화면이 열리지 않았어요. 구글 계정에 로그인되어 있는지 확인해 주세요.');
}

async function start(msg) {
  let tabId = msg.tabId;
  if (msg.newForm) {
    const tab = await chrome.tabs.create({ url: NEW_FORM_URL, active: true });
    tabId = tab.id;
  }
  await waitForEditor(tabId, 5 * 60 * 1000);

  await chrome.scripting.executeScript({ target: { tabId: tabId }, files: ['content.js'] });
  // 기다리지 않고 시작만 시킴: 진행 상황과 오류는 페이지 위쪽 띠로 보여 줌
  await chrome.scripting.executeScript({
    target: { tabId: tabId },
    args: [msg.data, !!msg.fillTitle, !!msg.newForm],
    func: function (data, fillTitle, freshForm) {
      window.__jejuFormFill(data, { fillTitle: fillTitle, freshForm: freshForm }).catch(function (e) {
        let el = document.getElementById('jeju-fill-banner');
        if (!el) { el = document.createElement('div'); el.id = 'jeju-fill-banner'; document.body.appendChild(el); }
        el.style.cssText = 'position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:2147483647;' +
          'padding:10px 18px;border-radius:12px;background:#b3261e;color:#fff;font:600 14px/1.4 sans-serif;max-width:80vw;';
        el.textContent = '🍊 멈췄어요: ' + (e && e.message ? e.message : e);
      });
    },
  });
}

chrome.runtime.onMessage.addListener(function (msg, sender, sendResponse) {
  if (!msg || msg.type !== 'jeju-start') return;
  sendResponse({ started: true });      // 팝업에는 바로 답하고, 나머지는 계속 진행
  start(msg).catch(function (e) {
    chrome.action.setBadgeBackgroundColor({ color: '#b3261e' });
    chrome.action.setBadgeText({ text: '!' });
    chrome.action.setTitle({ title: '멈췄어요: ' + e.message });
  });
});
