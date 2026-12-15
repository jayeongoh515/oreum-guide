/**
 * 제주 여행 불편 사항 설문지를 Google Forms로 자동 생성하는 Apps Script.
 * 내용은 docs/설문지.md 와 같습니다 (총 9문항).
 *
 * 사용법
 *  1) https://script.google.com 에서 [새 프로젝트]를 만듭니다.
 *  2) 이 파일 내용을 모두 붙여 넣고 저장합니다.
 *  3) 함수 선택칸에서 createJejuSurvey 를 고르고 [실행]을 누릅니다.
 *  4) 처음 실행하면 권한 승인 창이 뜹니다. 본인 계정으로 승인합니다.
 *  5) 실행 로그에 나오는 편집 주소로 들어가 설문지를 확인합니다.
 *
 * 실행할 때마다 새 설문지가 하나씩 만들어집니다. 만들어진 설문지는 게시하기 전까지 나만 볼 수 있습니다.
 */

const FORM_TITLE = '제주 여행 불편 사항 설문지';
const FORM_DESCRIPTION =
  '제주를 여행하는 분들이 어떤 불편을 겪는지 알아보기 위한 설문입니다. ' +
  '총 9문항이며 3분 정도 걸립니다. 응답은 앱 기획 참고용으로만 사용합니다.';

// type: 'single' 객관식 / 'multi' 체크박스 / 'text' 장문형 주관식
const QUESTIONS = [
  { type: 'single', required: true,
    title: 'Q1. 연령대가 어떻게 되시나요?',
    choices: ['10대 이하', '20대', '30대', '40대', '50대', '60대 이상'] },
  { type: 'single', required: true,
    title: 'Q2. 누구와 함께 여행하셨나요? (가장 최근 제주 여행 기준)',
    choices: ['혼자', '친구', '연인·부부', '아이를 동반한 가족', '부모님 등 어르신을 동반한 가족', '기타'] },
  { type: 'single', required: true,
    title: 'Q3. 제주에서 이동할 때 주로 어떤 교통수단을 이용하셨나요?',
    choices: ['렌터카', '시내·시외버스', '택시', '자전거·전동 킥보드', '도보', '기타'] },
  { type: 'single', required: true,
    title: 'Q4. 여행 중 가장 불편했던 부분은 무엇인가요? (하나만 선택)',
    choices: [
      '교통·이동 (버스 배차 간격, 주차 등)',
      '숙소 (예약, 위치, 가격 등)',
      '식당 (대기, 정보 부족, 가격 등)',
      '관광지 정보 (운영 시간, 혼잡도 등)',
      '날씨 변화 (비, 바람, 안개 등)',
      '언어·의사소통',
      '불편한 점이 없었다'] },
  { type: 'single', required: true,
    title: 'Q5. 일정을 짜거나 정보를 찾을 때 가장 어려운 점은 무엇인가요?',
    choices: [
      '정보가 너무 많아 고르기 어렵다',
      '후기를 믿기 어렵다',
      '장소 간 거리·이동 시간을 가늠하기 어렵다',
      '현지 운영 정보(휴무, 대기 등)가 부정확하다',
      '여러 앱을 오가야 해서 번거롭다',
      '특별히 어려운 점이 없다'] },
  { type: 'single', required: true,
    title: 'Q6. 비가 오거나 바람이 센 날, 일정을 바꾸는 데 얼마나 불편하셨나요?',
    choices: ['매우 불편했다', '약간 불편했다', '보통이다', '불편하지 않았다', '날씨 때문에 일정을 바꾼 적이 없다'] },
  { type: 'multi', required: true,
    title: 'Q7. 여행 중 정보를 찾을 때 주로 사용한 방법은 무엇인가요? (복수 선택 가능)',
    choices: [
      '지도 앱', '검색 포털', 'SNS (인스타그램, 유튜브 등)',
      '블로그·커뮤니티 후기', '여행 전문 앱', '지인 추천', '현지 안내소·간판'] },
  { type: 'single', required: true,
    title: 'Q8. 제주 여행에 도움이 되는 앱이 있다면 가장 필요한 기능은 무엇인가요?',
    choices: [
      '날씨에 맞춘 일정 추천', '실시간 혼잡도·대기 정보', '버스·택시 등 이동 경로 안내',
      '주변 맛집·카페 추천', '일정 자동 짜기', '현지인 추천 숨은 장소', '기타'] },
  { type: 'text', required: false,
    title: 'Q9. 제주 여행 중 겪은 가장 큰 불편이나, 앱이 해결해 주었으면 하는 점을 자유롭게 적어 주세요.' },
];

function createJejuSurvey() {
  const form = FormApp.create(FORM_TITLE);
  form.setDescription(FORM_DESCRIPTION);

  QUESTIONS.forEach(function (q) {
    let item;
    if (q.type === 'single') {
      item = form.addMultipleChoiceItem();
      item.setChoiceValues(q.choices);
    } else if (q.type === 'multi') {
      item = form.addCheckboxItem();
      item.setChoiceValues(q.choices);
    } else {
      item = form.addParagraphTextItem();
    }
    item.setTitle(q.title).setRequired(q.required);
  });

  Logger.log('설문지를 만들었습니다 (총 %s문항).', QUESTIONS.length);
  Logger.log('편집 주소: %s', form.getEditUrl());
  Logger.log('응답 주소(게시 후 사용): %s', form.getPublishedUrl());
}
