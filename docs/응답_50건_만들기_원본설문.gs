/**
 * '제주 여행 불편 사항 설문지'(원래 프로젝트의 9문항 설문)에 가상의 여행자 50명 응답을 제출합니다.
 *
 * ※ 시험·화면 확인용 '가상(샘플) 데이터'입니다. 실제 설문 결과처럼 사용하거나 보고하지 마세요.
 *
 * 사용법: 구글폼 오른쪽 위 ⋮ → Apps Script 에서 이 코드를 붙여 넣고
 *   1) previewSampleResponses  : 제출 없이 만들어질 응답을 로그로만 확인
 *   2) submitSampleResponses   : 실제로 50건 제출
 * 같은 값이 나오도록 난수 씨앗(SEED)을 고정했습니다.
 * 제출 진행 상황을 저장하므로 중간에 끊겨도 다시 실행하면 이어서 냅니다. (이미 50건을 냈다면 더 내지 않음)
 *
 * 선택지는 앞부분 글자로 찾습니다. (예: '교통·이동' → '교통·이동 (버스 배차 간격, 주차 등)')
 */
var COUNT = 50;
var SEED = 20260116;

// ===== 여행자 유형별 응답 경향 (선택지 앞부분 : 가중치) =====
var PERSONAS = [
  {
    name: '연인·부부', n: 12,
    age: { '20대': 6, '30대': 4, '40대': 2 },
    who: { '연인·부부': 1 },
    move: { '렌터카': 7, '택시': 3, '시내·시외버스': 2, '도보': 1 },
    pain: { '관광지 정보': 4, '날씨 변화': 4, '식당': 3, '교통·이동': 3, '숙소': 1, '불편한 점이 없었다': 1 },
    hard: { '장소 간 거리': 5, '현지 운영 정보': 4, '여러 앱을 오가': 4, '정보가 너무 많아': 3, '후기를 믿기': 3 },
    weather: { '매우 불편': 4, '약간 불편': 5, '보통': 2, '날씨 때문에': 2 },
    how: { '지도 앱': 8, 'SNS': 7, '블로그·커뮤니티': 6, '검색 포털': 4, '지인 추천': 2 },
    need: { '날씨에 맞춘': 5, '일정 자동': 4, '주변 맛집': 3, '버스·택시': 2, '실시간 혼잡도': 2, '현지인 추천': 1 },
    notes: ['데이트 코스라서 비 오는 날 갈 만한 실내 장소를 묶어서 추천해 주면 좋겠어요.', '비가 오면 계획이 다 틀어져서, 날씨에 맞게 일정을 바로 바꿔 주면 좋겠어요.', '', '둘이 걷는 시간이 너무 길지 않게 짜 주면 좋겠어요.']
  },
  {
    name: '친구 여행', n: 10,
    age: { '10대 이하': 1, '20대': 6, '30대': 3 },
    who: { '친구': 1 },
    move: { '렌터카': 5, '택시': 3, '시내·시외버스': 3, '자전거': 1 },
    pain: { '식당': 4, '교통·이동': 4, '관광지 정보': 3, '날씨 변화': 3, '숙소': 2 },
    hard: { '정보가 너무 많아': 5, '후기를 믿기': 4, '여러 앱을 오가': 4, '장소 간 거리': 3, '현지 운영 정보': 2 },
    weather: { '약간 불편': 4, '매우 불편': 3, '보통': 3, '불편하지 않았다': 1, '날씨 때문에': 2 },
    how: { 'SNS': 8, '블로그·커뮤니티': 6, '지도 앱': 6, '검색 포털': 4, '지인 추천': 3 },
    need: { '실시간 혼잡도': 4, '주변 맛집': 4, '일정 자동': 3, '현지인 추천': 3, '날씨에 맞춘': 2 },
    notes: ['친구들이랑 단톡방에 바로 공유할 수 있으면 편할 것 같아요.', '맛집 대기가 너무 길어서 대기 시간을 미리 알고 싶어요.', '', '가성비 좋은 곳 위주로 추천해 주면 좋겠어요.']
  },
  {
    name: '혼자 여행', n: 9,
    age: { '20대': 3, '30대': 4, '40대': 2 },
    who: { '혼자': 1 },
    move: { '시내·시외버스': 5, '렌터카': 3, '자전거': 2, '택시': 2, '도보': 2 },
    pain: { '교통·이동': 6, '식당': 4, '날씨 변화': 3, '관광지 정보': 2, '언어·의사소통': 1 },
    hard: { '장소 간 거리': 5, '정보가 너무 많아': 4, '현지 운영 정보': 3, '후기를 믿기': 3, '여러 앱을 오가': 2 },
    weather: { '약간 불편': 4, '매우 불편': 3, '보통': 3, '날씨 때문에': 1 },
    how: { '지도 앱': 8, '검색 포털': 5, '블로그·커뮤니티': 5, 'SNS': 4, '여행 전문 앱': 3 },
    need: { '버스·택시': 5, '일정 자동': 3, '날씨에 맞춘': 3, '현지인 추천': 3, '주변 맛집': 3 },
    notes: ['혼자라서 1인 식사 가능한 식당 표시가 있으면 좋겠어요.', '버스 시간표까지 같이 알려 주면 좋겠어요.', '', '비 오는 날 혼자 책 읽을 만한 조용한 카페가 궁금해요.']
  },
  {
    name: '아이 동반 가족', n: 8,
    age: { '30대': 5, '40대': 5 },
    who: { '아이를 동반': 1 },
    move: { '렌터카': 12, '택시': 1 },
    pain: { '교통·이동': 4, '식당': 4, '날씨 변화': 4, '관광지 정보': 3, '숙소': 2 },
    hard: { '장소 간 거리': 5, '현지 운영 정보': 5, '정보가 너무 많아': 3, '여러 앱을 오가': 3, '후기를 믿기': 1 },
    weather: { '매우 불편': 7, '약간 불편': 4, '보통': 1 },
    how: { '지도 앱': 8, '블로그·커뮤니티': 6, '지인 추천': 5, '검색 포털': 4, 'SNS': 3 },
    need: { '날씨에 맞춘': 6, '실시간 혼잡도': 4, '일정 자동': 3, '주변 맛집': 3 },
    notes: ['아이 낮잠 시간이랑 유모차 이동이 가능한지 같이 알려 주면 좋겠어요.', '비 오는 날 아이와 갈 실내 장소가 부족해서 일정 바꾸기가 너무 힘들었어요.', '비 오는 날 주차장에서 입구까지 거리도 알려 주세요.', '']
  },
  {
    name: '어르신 동반 가족', n: 6,
    age: { '40대': 3, '50대': 5, '60대 이상': 3 },
    who: { '부모님 등 어르신': 1 },
    move: { '렌터카': 8, '택시': 4, '시내·시외버스': 1 },
    pain: { '교통·이동': 5, '관광지 정보': 4, '식당': 3, '날씨 변화': 2 },
    hard: { '현지 운영 정보': 5, '장소 간 거리': 4, '여러 앱을 오가': 4, '정보가 너무 많아': 2 },
    weather: { '매우 불편': 3, '약간 불편': 4, '보통': 3, '날씨 때문에': 1 },
    how: { '지도 앱': 7, '지인 추천': 5, '검색 포털': 4, '현지 안내소': 3, '블로그·커뮤니티': 3 },
    need: { '일정 자동': 4, '날씨에 맞춘': 3, '버스·택시': 3, '주변 맛집': 3, '현지인 추천': 2 },
    notes: ['글씨가 크고 단순한 화면이면 좋겠어요.', '부모님과 함께라 많이 걷지 않는 코스가 좋아요.', '', '']
  },
  {
    name: '외국인 여행자', n: 5,
    age: { '20대': 3, '30대': 2 },
    who: { '혼자': 1, '친구': 1, '연인·부부': 1 },
    move: { '시내·시외버스': 4, '택시': 3, '렌터카': 1, '도보': 2 },
    pain: { '언어·의사소통': 6, '교통·이동': 4, '관광지 정보': 3, '식당': 2 },
    hard: { '현지 운영 정보': 5, '여러 앱을 오가': 4, '장소 간 거리': 3, '후기를 믿기': 2 },
    weather: { '약간 불편': 3, '보통': 3, '매우 불편': 2 },
    how: { '지도 앱': 8, 'SNS': 4, '검색 포털': 4, '여행 전문 앱': 4, '지인 추천': 2 },
    need: { '버스·택시': 5, '일정 자동': 3, '날씨에 맞춘': 2, '현지인 추천': 3 },
    notes: ['As a foreign visitor, I would love an English version with bus information.', 'English support please! Korean-only maps are hard to use on rainy days.', '외국인 관광객인데 한국어 지도 앱이 어려워요. 영어·중국어 지원이 있으면 좋겠어요.', 'Please show the opening hours and whether each place accepts credit cards.']
  }
];

// ===== 난수 (씨앗 고정: 같은 결과가 나옴) =====
function makeRng_(seed) {
  var a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    var t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pick_(rng, weights) {
  var keys = Object.keys(weights), total = 0, i;
  for (i = 0; i < keys.length; i++) total += weights[keys[i]];
  var r = rng() * total;
  for (i = 0; i < keys.length; i++) {
    r -= weights[keys[i]];
    if (r < 0) return keys[i];
  }
  return keys[keys.length - 1];
}

// 가중치대로 중복 없이 min~max 개 고르기
function pickMany_(rng, weights, min, max) {
  var count = min + Math.floor(rng() * (max - min + 1));
  var pool = {}, out = [];
  Object.keys(weights).forEach(function (k) { pool[k] = weights[k]; });
  while (out.length < count && Object.keys(pool).length > 0) {
    var k = pick_(rng, pool);
    out.push(k);
    delete pool[k];
  }
  return out;
}

function shuffle_(rng, arr) {
  for (var i = arr.length - 1; i > 0; i--) {
    var j = Math.floor(rng() * (i + 1));
    var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
  }
  return arr;
}

// ===== 응답 50건 만들기 (제출하지 않음) =====
function buildResponses_() {
  var rng = makeRng_(SEED);
  var list = [];
  PERSONAS.forEach(function (p) { for (var i = 0; i < p.n; i++) list.push(p); });
  shuffle_(rng, list);
  if (list.length !== COUNT) throw new Error('여행자 유형의 인원 합이 ' + COUNT + '명이 아니에요: ' + list.length);

  return list.map(function (p) {
    var pain = pick_(rng, p.pain);
    var hard = pick_(rng, p.hard);
    var weather = pick_(rng, p.weather);
    var note = p.notes[Math.floor(rng() * p.notes.length)];
    // 불편이 없었다고 했으면 어려운 점도 없다고 답함
    if (pain === '불편한 점이 없었다') hard = '특별히 어려운';
    return {
      persona: p.name,
      answers: {
        1: pick_(rng, p.age),
        2: pick_(rng, p.who),
        3: pick_(rng, p.move),
        4: pain,
        5: hard,
        6: weather,
        7: pickMany_(rng, p.how, 1, 3),      // 복수 선택
        8: pick_(rng, p.need),
        9: note                              // 빈 문자열이면 건너뜀 (선택 문항일 때)
      }
    };
  });
}

// ===== 폼의 문항과 맞춰 보기 =====
function indexItems_(form) {
  var byNo = {};
  form.getItems().forEach(function (item) {
    var m = /^Q(\d+)\./.exec(item.getTitle());
    if (m) byNo[parseInt(m[1], 10)] = item;
  });
  return byNo;
}

function choicesOf_(item) {
  var t = item.getType();
  if (t === FormApp.ItemType.MULTIPLE_CHOICE) return item.asMultipleChoiceItem().getChoices().map(function (c) { return c.getValue(); });
  if (t === FormApp.ItemType.CHECKBOX) return item.asCheckboxItem().getChoices().map(function (c) { return c.getValue(); });
  return null;
}

// 앞부분 글자(key)로 폼의 선택지를 하나 찾음. 없거나 둘 이상이면 null
function resolve_(choices, key) {
  var hits = choices.filter(function (c) { return c.indexOf(key) === 0; });
  return hits.length === 1 ? hits[0] : null;
}

// 선택지 문구를 폼의 실제 문구로 바꾸고, 맞지 않는 값이 있으면 하나도 제출하지 않고 멈춤
// (선택지는 문항마다 한 번만 읽어 둠: 폼 API 호출이 느려서 반복 호출하면 수십 초가 걸림)
function resolveAll_(items, responses) {
  var problems = [];
  for (var q = 1; q <= 9; q++) if (!items[q]) problems.push('Q' + q + '. 문항을 폼에서 찾지 못했어요.');
  if (problems.length) throw new Error(problems.join('\n'));

  var choices = {};
  for (var n = 1; n <= 8; n++) choices[n] = choicesOf_(items[n]);

  responses.forEach(function (r, idx) {
    for (var q = 1; q <= 8; q++) {
      var v = r.answers[q], arr = Array.isArray(v) ? v : [v], out = [];
      arr.forEach(function (x) {
        var hit = resolve_(choices[q], x);
        if (hit === null) problems.push((idx + 1) + '번째 응답 Q' + q + ": '" + x + "' 에 맞는 선택지가 폼에 없어요.");
        else out.push(hit);
      });
      r.answers[q] = Array.isArray(v) ? out : out[0];
    }
  });
  if (problems.length) throw new Error('폼과 맞지 않는 값이 있어요 (제출하지 않았습니다):\n' + problems.slice(0, 10).join('\n'));
}

// ===== 1) 제출 없이 미리보기 =====
function previewSampleResponses() {
  var form = FormApp.getActiveForm();
  var responses = buildResponses_();
  resolveAll_(indexItems_(form), responses);

  var count = {};
  responses.forEach(function (r) { count[r.persona] = (count[r.persona] || 0) + 1; });
  Logger.log('폼: ' + form.getTitle());
  Logger.log('유형별 인원: ' + JSON.stringify(count));
  responses.slice(0, 5).forEach(function (r, i) { Logger.log((i + 1) + ') ' + r.persona + ' ' + JSON.stringify(r.answers)); });
  Logger.log('검사 통과: 선택지가 모두 폼과 일치합니다. (제출은 하지 않았어요)');
}

// ===== 2) 실제 제출 =====
// 진행 상황(몇 건까지 냈는지)을 저장해서, 실행 시간 제한(약 6분)으로 끊겨도 다시 실행하면 이어서 제출합니다.
// 50건을 다 냈다면 다시 실행해도 더 제출하지 않아요. (처음부터 다시 내려면 resetSampleProgress 를 먼저 실행)
var PROGRESS_KEY = 'sampleResponsesOriginalSubmitted';

function submitSampleResponses() {
  var started = Date.now();
  var form = FormApp.getActiveForm();
  var items = indexItems_(form);
  var responses = buildResponses_();
  resolveAll_(items, responses);

  if (!form.isAcceptingResponses()) {
    throw new Error("이 폼은 지금 응답을 받지 않아요. 구글폼에서 [게시]를 눌러 응답을 받도록 한 뒤 다시 실행해 주세요.");
  }

  var props = PropertiesService.getScriptProperties();
  var start = parseInt(props.getProperty(PROGRESS_KEY) || '0', 10);
  if (start >= responses.length) {
    Logger.log('이미 ' + start + '건을 모두 제출했어요. 다시 내려면 resetSampleProgress 를 먼저 실행하세요.');
    return;
  }
  Logger.log(start + '건 제출됨 → ' + (start + 1) + '번째부터 이어서 제출합니다.');

  for (var i = start; i < responses.length; i++) {
    if (Date.now() - started > 4.5 * 60 * 1000) {
      Logger.log('실행 시간 제한이 가까워 ' + i + '건에서 멈췄어요. submitSampleResponses 를 다시 실행하면 이어서 제출합니다.');
      return;
    }
    var r = responses[i];
    var fr = form.createResponse();
    for (var q = 1; q <= 9; q++) {
      var item = items[q], v = r.answers[q];
      var t = item.getType();
      if (t === FormApp.ItemType.MULTIPLE_CHOICE) fr.withItemResponse(item.asMultipleChoiceItem().createResponse(v));
      else if (t === FormApp.ItemType.CHECKBOX) fr.withItemResponse(item.asCheckboxItem().createResponse(v));
      else if (t === FormApp.ItemType.PARAGRAPH_TEXT) {
        // 필수 문항인데 비어 있으면 짧은 기본 문장을 넣음
        if (!v && item.asParagraphTextItem().isRequired()) v = '특별히 없어요.';
        if (v) fr.withItemResponse(item.asParagraphTextItem().createResponse(v));
      }
    }
    fr.submit();
    props.setProperty(PROGRESS_KEY, String(i + 1));   // 한 건 낼 때마다 저장
  }
  Logger.log('제출 완료: ' + responses.length + '건 (폼의 응답 수: ' + form.getResponses().length + '건)');
}

// 진행 상황 기록만 지웁니다. (이미 제출된 응답은 지워지지 않아요)
function resetSampleProgress() {
  PropertiesService.getScriptProperties().deleteProperty(PROGRESS_KEY);
  Logger.log('진행 기록을 지웠어요.');
}
