/**
 * '비가 오는 제주엔 설문지'에 가상의 여행자 50명 응답을 제출합니다.
 *
 * ※ 시험·화면 확인용 '가상(샘플) 데이터'입니다. 실제 설문 결과처럼 사용하거나 보고하지 마세요.
 *
 * 사용법: 구글폼 오른쪽 위 ⋮ → Apps Script 에서 이 코드를 붙여 넣고
 *   1) previewSampleResponses  : 제출 없이 만들어질 응답을 로그로만 확인
 *   2) submitSampleResponses   : 실제로 50건 제출
 * 같은 값이 나오도록 난수 씨앗(SEED)을 고정했습니다.
 * 제출 진행 상황을 저장하므로 중간에 끊겨도 다시 실행하면 이어서 냅니다. (이미 50건을 냈다면 더 내지 않음)
 */
var COUNT = 50;
var SEED = 20260115;

// ===== 여행자 유형별 응답 경향 (선택지 문구 : 가중치) =====
var PERSONAS = [
  {
    name: '20대 커플', n: 12,
    age: { '20대': 9, '30대': 3 },
    who: { '커플': 1 },
    exp: { '2회 이상': 4, '1회': 5, '없지만 6개월 내 계획 있음': 2, '없음': 1 },
    change: { '여러 번': 3, '한 번': 6, '없음': 2 },
    weather: { '비': 8, '강풍': 3, '안개': 2, '그 외': 1 },
    pain: { '갈 곳 찾기': 5, '이동 동선 짜기': 4, '대기·혼잡': 4, '이동 중 비 맞음': 3, '영업시간·휴무 확인': 3, '기타': 1 },
    seek: { '카페·티하우스': 8, '박물관·미술관': 5, '체험·공방': 5, '실내 맛집': 6, '온천·스파': 2, '쇼핑': 2, '기타': 1 },
    maxTime: { '같은 지역만': 4, '인접 지역까지': 6, '상관없음': 2 },
    how: { '인스타그램·블로그': 8, '네이버·카카오맵': 7, 'AI 챗봇': 3, '지인 추천': 2, '현장에서 결정': 1 },
    useful: { '2점': 1, '3점': 3, '4점': 6, '5점 (매우)': 4 },
    liked: { '시간대별 구성': 5, '장소별 소개': 3, '지역 색 표시': 3, '카카오맵 링크': 6, '텍스트 복사': 1 },
    output: { '웹 화면': 3, '카카오톡 공유': 7, '이미지 저장': 5, '텍스트 복사': 1 },
    intent: { '2점': 1, '3점': 2, '4점': 6, '5점 (꼭 쓸 것이다)': 5 },
    notes: ['데이트 코스라서 카페랑 전시를 묶어서 추천해 주면 좋겠어요.', '비 오면 사진 찍을 곳이 마땅치 않아서 실내 포토 스팟도 알려 주세요.', '', '둘이 걷는 시간이 너무 길지 않게 짜 주면 좋겠어요.']
  },
  {
    name: '가족 여행(아이 동반)', n: 8,
    age: { '30대': 5, '40대': 5 },
    who: { '가족(아이 동반)': 1 },
    exp: { '2회 이상': 5, '1회': 4, '없지만 6개월 내 계획 있음': 1 },
    change: { '여러 번': 5, '한 번': 5, '없음': 1 },
    weather: { '비': 9, '강풍': 4, '안개': 1, '그 외': 1 },
    pain: { '이동 중 비 맞음': 6, '대기·혼잡': 5, '갈 곳 찾기': 4, '영업시간·휴무 확인': 4, '이동 동선 짜기': 3 },
    seek: { '박물관·미술관': 7, '체험·공방': 8, '실내 맛집': 5, '카페·티하우스': 2, '쇼핑': 2, '온천·스파': 1 },
    maxTime: { '같은 지역만': 8, '인접 지역까지': 3, '상관없음': 1 },
    how: { '네이버·카카오맵': 7, '인스타그램·블로그': 5, '지인 추천': 4, 'AI 챗봇': 1, '현장에서 결정': 2 },
    useful: { '3점': 2, '4점': 6, '5점 (매우)': 4 },
    liked: { '시간대별 구성': 7, '장소별 소개': 4, '지역 색 표시': 2, '카카오맵 링크': 4, '텍스트 복사': 1 },
    output: { '카카오톡 공유': 7, '웹 화면': 4, '이미지 저장': 3, '텍스트 복사': 1 },
    intent: { '3점': 1, '4점': 5, '5점 (꼭 쓸 것이다)': 6 },
    notes: ['아이 낮잠 시간이랑 유모차 이동이 가능한지 같이 알려 주면 좋겠어요.', '아이가 어려서 실내 놀이 시설 위주로 추천받고 싶어요.', '비 오는 날 주차장에서 입구까지 거리도 알려 주세요.', '']
  },
  {
    name: '가족 여행(어른만)', n: 5,
    age: { '40대': 3, '50대 이상': 6 },
    who: { '가족(어른만)': 1 },
    exp: { '2회 이상': 5, '1회': 3, '없음': 1 },
    change: { '여러 번': 2, '한 번': 5, '없음': 3 },
    weather: { '비': 7, '강풍': 3, '안개': 2, '그 외': 1 },
    pain: { '이동 동선 짜기': 5, '영업시간·휴무 확인': 5, '이동 중 비 맞음': 3, '갈 곳 찾기': 3, '대기·혼잡': 2 },
    seek: { '온천·스파': 5, '실내 맛집': 7, '박물관·미술관': 5, '카페·티하우스': 4, '쇼핑': 2, '체험·공방': 1 },
    maxTime: { '같은 지역만': 6, '인접 지역까지': 4, '상관없음': 2 },
    how: { '네이버·카카오맵': 8, '지인 추천': 5, '현장에서 결정': 4, '인스타그램·블로그': 2, 'AI 챗봇': 1 },
    useful: { '3점': 3, '4점': 5, '5점 (매우)': 2 },
    liked: { '장소별 소개': 6, '카카오맵 링크': 6, '시간대별 구성': 4, '텍스트 복사': 2, '지역 색 표시': 1 },
    output: { '카카오톡 공유': 5, '웹 화면': 5, '텍스트 복사': 3, '이미지 저장': 1 },
    intent: { '2점': 1, '3점': 3, '4점': 5, '5점 (꼭 쓸 것이다)': 2 },
    notes: ['글씨가 크고 단순한 화면이면 좋겠어요.', '부모님과 함께라 많이 걷지 않는 코스가 좋아요.', '', '']
  },
  {
    name: '혼자 여행', n: 8,
    age: { '20대': 3, '30대': 5, '40대': 2 },
    who: { '혼자': 1 },
    exp: { '2회 이상': 4, '1회': 3, '없지만 6개월 내 계획 있음': 2, '없음': 1 },
    change: { '여러 번': 3, '한 번': 5, '없음': 2 },
    weather: { '비': 8, '강풍': 3, '안개': 3, '그 외': 1 },
    pain: { '갈 곳 찾기': 6, '이동 동선 짜기': 5, '이동 중 비 맞음': 4, '영업시간·휴무 확인': 3, '대기·혼잡': 1, '기타': 1 },
    seek: { '카페·티하우스': 7, '박물관·미술관': 7, '체험·공방': 3, '실내 맛집': 3, '온천·스파': 3, '쇼핑': 1, '기타': 1 },
    maxTime: { '같은 지역만': 3, '인접 지역까지': 6, '상관없음': 4 },
    how: { 'AI 챗봇': 5, '인스타그램·블로그': 6, '네이버·카카오맵': 6, '현장에서 결정': 4, '지인 추천': 1 },
    useful: { '2점': 1, '3점': 3, '4점': 6, '5점 (매우)': 3 },
    liked: { '시간대별 구성': 5, '지역 색 표시': 4, '장소별 소개': 4, '카카오맵 링크': 4, '텍스트 복사': 2 },
    output: { '웹 화면': 5, '텍스트 복사': 4, '이미지 저장': 3, '카카오톡 공유': 1 },
    intent: { '3점': 2, '4점': 6, '5점 (꼭 쓸 것이다)': 4 },
    notes: ['혼자라서 1인 식사 가능한 식당 표시가 있으면 좋겠어요.', '버스 시간표까지 같이 알려 주면 좋겠어요.', '', '비 오는 날 혼자 책 읽을 만한 조용한 카페가 궁금해요.']
  },
  {
    name: '친구 여행', n: 10,
    age: { '10대': 1, '20대': 6, '30대': 4 },
    who: { '친구': 1 },
    exp: { '2회 이상': 3, '1회': 5, '없지만 6개월 내 계획 있음': 2, '없음': 1 },
    change: { '여러 번': 3, '한 번': 6, '없음': 2 },
    weather: { '비': 8, '강풍': 4, '안개': 2, '그 외': 1 },
    pain: { '갈 곳 찾기': 5, '대기·혼잡': 5, '이동 동선 짜기': 4, '이동 중 비 맞음': 4, '영업시간·휴무 확인': 3, '기타': 1 },
    seek: { '카페·티하우스': 7, '실내 맛집': 6, '체험·공방': 6, '쇼핑': 4, '박물관·미술관': 3, '온천·스파': 3, '기타': 1 },
    maxTime: { '같은 지역만': 3, '인접 지역까지': 6, '상관없음': 3 },
    how: { '인스타그램·블로그': 8, '네이버·카카오맵': 6, 'AI 챗봇': 4, '지인 추천': 3, '현장에서 결정': 2 },
    useful: { '2점': 1, '3점': 3, '4점': 5, '5점 (매우)': 4 },
    liked: { '지역 색 표시': 5, '시간대별 구성': 4, '카카오맵 링크': 5, '장소별 소개': 3, '텍스트 복사': 1 },
    output: { '카카오톡 공유': 8, '이미지 저장': 5, '웹 화면': 3, '텍스트 복사': 1 },
    intent: { '2점': 1, '3점': 2, '4점': 6, '5점 (꼭 쓸 것이다)': 4 },
    notes: ['친구들이랑 단톡방에 바로 공유할 수 있으면 편할 것 같아요.', '인원이 많을 때 예약 가능한 곳 위주로 알려 주세요.', '', '가성비 좋은 실내 코스도 있으면 좋겠어요.']
  },
  {
    name: '외국인 여행자', n: 4,
    age: { '20대': 2, '30대': 2 },
    who: { '혼자': 1, '친구': 1, '커플': 1 },
    exp: { '1회': 3, '없지만 6개월 내 계획 있음': 2, '없음': 3 },
    change: { '한 번': 4, '여러 번': 2, '없음': 2 },
    weather: { '비': 7, '강풍': 3, '안개': 2, '그 외': 1 },
    pain: { '갈 곳 찾기': 5, '영업시간·휴무 확인': 5, '이동 동선 짜기': 4, '기타': 4, '대기·혼잡': 2 },
    seek: { '카페·티하우스': 6, '박물관·미술관': 6, '체험·공방': 5, '온천·스파': 4, '실내 맛집': 4, '쇼핑': 2 },
    maxTime: { '같은 지역만': 3, '인접 지역까지': 5, '상관없음': 3 },
    how: { 'AI 챗봇': 6, '인스타그램·블로그': 5, '지인 추천': 3, '현장에서 결정': 3, '네이버·카카오맵': 2 },
    useful: { '3점': 3, '4점': 5, '5점 (매우)': 3 },
    liked: { '장소별 소개': 6, '지역 색 표시': 4, '시간대별 구성': 3, '카카오맵 링크': 2, '텍스트 복사': 2 },
    output: { '웹 화면': 6, '이미지 저장': 4, '텍스트 복사': 3, '카카오톡 공유': 1 },
    intent: { '3점': 2, '4점': 5, '5점 (꼭 쓸 것이다)': 4 },
    notes: ['As a foreign visitor, I would love an English version with bus information.', 'English support please! Korean-only maps are hard to use on rainy days.', '외국인 관광객인데 한국어 지도 앱이 어려워요. 영어·중국어 지원이 있으면 좋겠어요.', 'Please show the opening hours and whether each place accepts credit cards.']
  },
  {
    name: '40~50대 부부', n: 3,
    age: { '40대': 1, '50대 이상': 2 },
    who: { '커플': 1 },
    exp: { '2회 이상': 4, '1회': 2, '없음': 1 },
    change: { '한 번': 4, '없음': 3, '여러 번': 1 },
    weather: { '비': 7, '안개': 3, '강풍': 2, '그 외': 1 },
    pain: { '영업시간·휴무 확인': 5, '이동 동선 짜기': 4, '갈 곳 찾기': 3, '이동 중 비 맞음': 3 },
    seek: { '실내 맛집': 7, '온천·스파': 5, '카페·티하우스': 5, '박물관·미술관': 4, '쇼핑': 1 },
    maxTime: { '같은 지역만': 6, '인접 지역까지': 4, '상관없음': 2 },
    how: { '네이버·카카오맵': 7, '지인 추천': 5, '현장에서 결정': 4, '인스타그램·블로그': 2 },
    useful: { '3점': 3, '4점': 4, '5점 (매우)': 1 },
    liked: { '카카오맵 링크': 6, '장소별 소개': 5, '시간대별 구성': 3, '텍스트 복사': 2 },
    output: { '카카오톡 공유': 5, '웹 화면': 4, '텍스트 복사': 3 },
    intent: { '2점': 1, '3점': 3, '4점': 4, '5점 (꼭 쓸 것이다)': 1 },
    notes: ['운전을 오래 하기 힘들어서 가까운 곳 위주였으면 해요.', '', '']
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
    var change = pick_(rng, p.change);
    var weather = change === '없음' ? ['그 외'] : pickMany_(rng, p.weather, 1, 2);
    var note = p.notes[Math.floor(rng() * p.notes.length)];
    return {
      persona: p.name,
      answers: {
        1: pick_(rng, p.age),
        2: pick_(rng, p.exp),
        3: pick_(rng, p.who),
        4: change,
        5: weather,
        6: pickMany_(rng, p.pain, 1, 2),        // (최대 2개)
        7: pickMany_(rng, p.seek, 1, 3),
        8: pick_(rng, p.maxTime),
        9: pickMany_(rng, p.how, 1, 3),
        10: pick_(rng, p.useful),
        11: pick_(rng, p.liked),
        12: pick_(rng, p.output),
        13: pick_(rng, p.intent),
        14: note                                // 빈 문자열이면 건너뜀 (선택 문항)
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

// 제출 전에 전부 검사: 선택지 문구가 폼과 다르면 하나도 제출하지 않고 멈춤
// (선택지는 문항마다 한 번만 읽어 둠: 폼 API 호출이 느려서 반복 호출하면 수십 초가 걸림)
function validate_(items, responses) {
  var problems = [];
  for (var q = 1; q <= 14; q++) if (!items[q]) problems.push('Q' + q + '. 문항을 폼에서 찾지 못했어요.');
  if (problems.length) throw new Error(problems.join('\n'));

  var choices = {};
  for (var n = 1; n <= 13; n++) choices[n] = choicesOf_(items[n]);

  responses.forEach(function (r, idx) {
    for (var q = 1; q <= 13; q++) {
      var v = r.answers[q];
      (Array.isArray(v) ? v : [v]).forEach(function (x) {
        if (choices[q].indexOf(x) === -1) problems.push((idx + 1) + '번째 응답 Q' + q + ": '" + x + "' 는 폼의 선택지에 없어요.");
      });
    }
  });
  if (problems.length) throw new Error('폼과 맞지 않는 값이 있어요 (제출하지 않았습니다):\n' + problems.slice(0, 10).join('\n'));
}

// ===== 1) 제출 없이 미리보기 =====
function previewSampleResponses() {
  var form = FormApp.getActiveForm();
  var responses = buildResponses_();
  validate_(indexItems_(form), responses);

  var count = {};
  responses.forEach(function (r) { count[r.persona] = (count[r.persona] || 0) + 1; });
  Logger.log('폼: ' + form.getTitle());
  Logger.log('유형별 인원: ' + JSON.stringify(count));
  responses.slice(0, 5).forEach(function (r, i) { Logger.log((i + 1) + ') ' + r.persona + ' ' + JSON.stringify(r.answers)); });
  Logger.log('검사 통과: 선택지 문구가 모두 폼과 일치합니다. (제출은 하지 않았어요)');
}

// ===== 2) 실제 제출 =====
// 진행 상황(몇 건까지 냈는지)을 저장해서, 실행 시간 제한(약 6분)으로 끊겨도 다시 실행하면 이어서 제출합니다.
// 50건을 다 냈다면 다시 실행해도 더 제출하지 않아요. (처음부터 다시 내려면 resetSampleProgress 를 먼저 실행)
var PROGRESS_KEY = 'sampleResponsesSubmitted';

function submitSampleResponses() {
  var started = Date.now();
  var form = FormApp.getActiveForm();
  var items = indexItems_(form);
  var responses = buildResponses_();
  validate_(items, responses);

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
    for (var q = 1; q <= 14; q++) {
      var item = items[q], v = r.answers[q];
      var t = item.getType();
      if (t === FormApp.ItemType.MULTIPLE_CHOICE) fr.withItemResponse(item.asMultipleChoiceItem().createResponse(v));
      else if (t === FormApp.ItemType.CHECKBOX) fr.withItemResponse(item.asCheckboxItem().createResponse(v));
      else if (t === FormApp.ItemType.PARAGRAPH_TEXT) { if (v) fr.withItemResponse(item.asParagraphTextItem().createResponse(v)); }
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
