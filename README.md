# 마음동행

고령 초산모와 보호자를 위한 분만 정보 및 정서 지원 시연용 Streamlit 앱입니다.

## 반영된 주요 기능
- 공감 중심의 AI 상담 지침 및 개인별 질문 안내
- 분만 1~4기 단계별 의학 정보와 개념 그림
- 요청한 유튜브 분만과정 영상 삽입
- 임신·분만 전후 위험 증상 안내 및 119 연결
- 분만 단계별 보호자 행동·정서 지지 가이드
- 마음 돌봄: 호흡 연습, 근육 이완, 태교 음악 추천, 오감 안정, 감정 기록
- 산모·보호자·아기 일러스트

## GitHub에 업로드
1. ZIP 파일의 압축을 풉니다.
2. 압축을 푼 `maeum_donghaeng_streamlit_cloud` 폴더 안의 파일과 폴더를 GitHub 저장소 최상위(root)에 업로드합니다.
3. `app.py`, `requirements.txt`, `README.md`, `family_illustration.png`, `images` 폴더, `.streamlit` 폴더가 저장소 최상위에 있어야 합니다.

## Streamlit Community Cloud 배포
1. https://share.streamlit.io 에서 GitHub로 로그인합니다.
2. 기존 앱을 사용하는 경우 앱의 저장소 변경사항 반영/재배포 상태를 확인합니다. 새 앱이면 Create app에서 저장소와 `app.py`를 선택합니다.
3. AI 상담을 사용할 경우 앱의 Settings > Secrets에 다음을 설정합니다.

```toml
OPENAI_API_KEY = "본인의_OpenAI_API_키"
OPENAI_MODEL = "gpt-4.1-mini"
```

API 키를 코드나 GitHub 저장소에 직접 올리지 마세요. AI 상담은 OpenAI API 사용료가 별도로 발생할 수 있습니다. API 키가 없으면 AI 상담 기능은 작동하지 않습니다.

## 의료 안전 안내
본 앱은 교육·시연용 프로토타입이며 의료진의 진료·판단을 대체하지 않습니다. 실제 분만 중 호흡·힘주기와 처치는 산모·태아 상태 및 담당 의료진의 안내를 우선합니다. 위험 증상이 있으면 챗봇 답변을 기다리지 말고 의료진 또는 119에 연락하세요.
