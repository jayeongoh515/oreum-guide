/**
 * 설문지 마크다운(.md)을 설문 데이터로 바꿉니다.
 *
 * 인식하는 형식 (docs/설문지.md 와 같은 형식)
 *   # 설문지 제목                      -> 구글폼 제목
 *   제목 아래 ~ 첫 '---' 사이의 문장    -> 구글폼 설명
 *   **Q1. 질문 문장**                   -> 질문 제목
 *   - [ ] 선택지                        -> 객관식 선택지 (없으면 장문형 주관식)
 *   제목에 '복수 선택' 이 있으면        -> 체크박스
 *   주관식은 선택, 나머지는 필수 입력
 */
(function (root) {
  function parseSurveyMd(text) {
    const lines = String(text).replace(/\r\n?/g, '\n').split('\n');
    const survey = { title: '', description: '', questions: [] };

    let current = null;
    let introDone = false;
    const intro = [];

    for (const raw of lines) {
      const line = raw.trim();

      const h1 = line.match(/^#\s+(.+)$/);
      if (h1 && !survey.title) { survey.title = h1[1].trim(); continue; }

      const q = line.match(/^\*\*(.+?)\*\*$/);
      if (q) {
        introDone = true;
        current = { title: q[1].trim(), choices: [] };
        survey.questions.push(current);
        continue;
      }

      const choice = line.match(/^[-*]\s*\[[ xX]?\]\s*(.+)$/);
      if (choice && current) { current.choices.push(choice[1].trim()); continue; }

      if (line === '---' || /^##\s/.test(line)) { introDone = true; continue; }

      if (!introDone && survey.title && line && !line.startsWith('>')) intro.push(line);
    }

    survey.description = intro.join(' ');

    survey.questions.forEach(function (item) {
      if (item.choices.length === 0) item.type = 'text';
      else if (/복수\s*선택/.test(item.title)) item.type = 'multi';
      else item.type = 'single';
      item.required = item.type !== 'text';
    });

    return survey;
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { parseSurveyMd };
  else root.parseSurveyMd = parseSurveyMd;
})(typeof self !== 'undefined' ? self : this);
