# 마음동행

고령 초산모와 보호자를 위한 분만 정보 및 정서 지원 시연용 Streamlit 앱입니다.

## Streamlit Community Cloud 배포
1. 이 폴더의 파일을 GitHub 저장소 루트에 업로드합니다.
2. https://share.streamlit.io 에서 GitHub 계정으로 로그인합니다.
3. Create app을 누르고 저장소와 `app.py`를 선택합니다.
4. Advanced settings > Secrets에 다음을 입력하고 저장합니다.

```toml
OPENAI_API_KEY = "본인의_OpenAI_API_키"
OPENAI_MODEL = "gpt-4.1-mini"
```

5. Deploy를 누릅니다.

API 키는 코드, README, GitHub 파일에 직접 입력하지 마세요. Streamlit Secrets에만 저장하세요.

## 주의
- 본 앱은 교육 및 시연용 프로토타입이며 의료진의 진료·판단을 대체하지 않습니다.
- 출혈, 양수 누출, 태동 감소, 심한 두통·시야 이상, 심한 복통 등 위험 증상은 즉시 분만실 또는 담당 의료진에게 연락하도록 안내합니다.
- AI 상담 기능은 OpenAI API 키와 별도 API 사용료가 필요합니다.
