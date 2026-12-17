/*
 * [예시 파일] 이 파일을 config.js 로 복사해서 쓴다. (config.js 는 GitHub에 올라가지 않는다: .gitignore)
 *   cp config.example.js config.js
 * config.js 가 없으면 앱은 '연결 안 함'으로 동작한다.
 *
 * AI 연결 설정: AI와 관련된 설정은 이 파일 한 곳에만 둔다.
 *
 * 지금은 mode 가 'off'(연결 안 함)이다. 이 상태에서는 AI를 전혀 부르지 않고,
 * 결과 화면은 점수 규칙으로 고른 3곳(규칙 추천)만 보여 준다.
 *
 * ⚠ 이 저장소는 공개(public)이고 이 파일은 누구나 읽을 수 있다.
 *   API 키·토큰·비밀번호를 여기에 절대 적지 않는다.
 *   AI 서비스의 키는 중간 서버(프록시)에만 두고, 여기에는 프록시 주소만 적는다.
 *
 * AI를 연결하려면:
 *   1) 프록시 서버를 만든다 (docs/AI연결구조.md 4장 참고).
 *   2) mode 를 'proxy' 로, endpoint 를 프록시의 https 주소로 바꾼다.
 */
window.AI_CONFIG = {
  // 'off'   : 연결 안 함 (기본값). 규칙 추천만 보여 준다.
  // 'proxy' : endpoint 로 요청을 보내 AI 추천을 받는다. 실패하면 규칙 추천을 대신 보여 준다.
  mode: 'off',

  // 프록시 주소. https:// 로 시작해야 한다 (개발 중에는 http://localhost 도 가능).
  endpoint: '',

  // 이 시간(밀리초) 안에 답이 없으면 실패로 보고 규칙 추천을 보여 준다.
  timeoutMs: 15000,

  // AI에게 매번 똑같이 보낼 고정 지시(시스템 프롬프트) 파일 위치.
  systemPromptPath: 'prompts/system-prompt.md',

  // true 면 요청에 '규칙 추천 3곳의 번호'를 참고용으로 같이 보낸다.
  includeRuleResult: true
};
