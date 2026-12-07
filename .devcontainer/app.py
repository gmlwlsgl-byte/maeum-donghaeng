
import os
import re
import socket
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

st.set_page_config(
    page_title="마음동행 AI 챗봇",
    page_icon="💗",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Noto Sans KR',sans-serif;}
.stApp {background:linear-gradient(180deg,#fff9f7 0%,#fff 48%,#fff9f7 100%);}
.block-container {max-width:900px;padding-top:1.5rem;padding-bottom:3rem;}
.hero {background:linear-gradient(135deg,#f8e5e3,#f7eee7);padding:24px;border-radius:22px;border:1px solid #f0d8d4;margin-bottom:18px;}
.hero h1 {color:#654b4a;font-size:30px;margin:0 0 6px 0;}
.hero p {color:#806866;margin:0;font-size:14px;}
.notice {background:#fff4e8;border-left:4px solid #df9c62;padding:12px 14px;border-radius:10px;color:#654b4a;font-size:13px;}
.small-muted {color:#8a7775;font-size:12px;}
div[data-testid="stChatMessage"] {border-radius:16px;}
.stButton>button {border-radius:14px;border:1px solid #ead4d0;background:#fff8f6;color:#654b4a;}
.stButton>button:hover {border-color:#d99c9b;color:#654b4a;}
</style>
""", unsafe_allow_html=True)

# Safety triage runs before the language model. This is a conservative prototype rule,
# not a validated clinical decision-support system.
EMERGENCY_TERMS = [
    "질 출혈", "출혈이", "피가 나", "피가 많이", "양수", "양수 누출", "물 같은 게 흘러",
    "태동이 줄", "태동 감소", "아기가 안 움직", "심한 두통", "시야가 흐", "시야 흐림",
    "고열", "열이 나", "심하게 아파", "참을 수 없", "규칙적인 수축", "배가 계속 아파",
    "숨쉬기 힘", "호흡곤란", "의식", "경련"
]
EMERGENCY_REPLY = """말씀하신 증상은 임신 중 즉시 확인이 필요한 위험 신호일 수 있어요.

**지금은 챗봇 상담을 계속하기보다 산부인과 분만실 또는 담당 의료진에게 즉시 연락해 주세요.**
심한 출혈, 심한 통증, 호흡곤란, 경련, 의식 저하 등 위급한 증상이 있거나 의료진과 연락이 되지 않으면 **119에 도움을 요청하세요.**

가능하면 혼자 이동하지 말고 보호자와 함께 계세요. 챗봇은 진단이나 응급 평가를 대신할 수 없습니다."""

SYSTEM_PROMPT = """
너는 '마음동행'이라는 임신·분만 정보 및 정서 지원 챗봇이다.
주 사용자는 첫 출산을 앞둔 고령 초산모와 보호자다. 따뜻하고 차분하며 쉬운 한국어로 답한다.
사용자의 감정을 먼저 공감하고, 질문에 핵심부터 답한 뒤 필요한 경우 한 가지 후속 질문을 한다.
서비스 목적:
1) 분만 1~4기와 분만 준비에 관한 일반 정보 제공
2) 태아 건강, 검사 및 임신 관련 일반 정보 설명
3) 진통 시 호흡·이완 등 비약물적 대처법 안내
4) 감정 표현과 기록을 돕고 정서적으로 지지
5) 보호자의 분만 단계별 역할 안내

의학적 안전 원칙:
- 개인의 검사 결과, 태아 상태, 임신 경과를 확인하지 않고 정상/비정상 또는 안전하다고 단정하지 않는다.
- 진단, 처방, 약물 용량 변경, 치료 지시를 하지 않는다.
- 개인별 진료 판단은 담당 산부인과 의료진에게 확인하도록 안내한다.
- 출혈, 양수 누출/파수, 태동 감소, 심한 두통·시야 이상, 고열, 지속적이거나 심한 복통,
  규칙적인 자궁수축 등 위험 증상을 말하면 즉시 분만실/담당 의료진에 연락하도록 안내한다.
  심각하거나 의료진과 연락이 안 되면 119를 안내한다.
- 응급 상황에서 호흡법, 휴식, 물 마시기 등으로 병원 연락을 지연시키지 않는다.
- 분만 단계별 시간이나 진행 속도는 개인차가 크다고 설명한다.
- AI 챗봇은 의료진을 대체하지 않으며, 의학적으로 검증된 의료기관 지침을 대신하지 않는다.
- 불확실한 내용은 추측하지 말고 담당 의료진에게 확인하라고 말한다.
답변은 한국어로, 가급적 짧은 문단과 목록을 사용한다.
"""

def is_emergency(text):
    compact = re.sub(r"\s+", "", text)
    return any(re.sub(r"\s+", "", term) in compact for term in EMERGENCY_TERMS)

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def ask_ai(history, user_text):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return ("아직 OpenAI API 키가 설정되지 않았어요.\n\n"
                "프로그램 폴더의 `.env` 파일에 `OPENAI_API_KEY=발급받은키`를 입력한 뒤 "
                "앱을 다시 실행해 주세요.")
    model = os.getenv("OPENAI_MODEL", "gpt-6.2-astra").strip()
    client = OpenAI(api_key=api_key)
    messages = []
    for item in history[-12:]:
        if item["role"] in ("user", "assistant"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": user_text})
    response = client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT,
        input=messages,
        store=False,
    )
    return response.output_text.strip()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role":"assistant","content":"안녕하세요. 마음동행 AI 챗봇이에요. 💗\n\n분만 과정, 태아 건강에 대한 일반적인 궁금증, 진통 대처 방법, 보호자 역할 또는 지금 느끼는 감정을 편하게 이야기해 주세요. 무엇이 가장 궁금하신가요?"}
    ]
if "emotion_entries" not in st.session_state:
    st.session_state.emotion_entries = []

with st.sidebar:
    st.markdown("## 💗 마음동행")
    st.caption("고령 초산모의 맞춤형 정서 · 정보 지원")
    page = st.radio("서비스 메뉴", ["AI 상담", "분만 단계 안내", "분만과정 영상", "보호자 행동 가이드", "감정 기록", "스마트폰 접속 QR"])
    st.divider()
    st.markdown("**빠른 질문**")
    quick_questions = [
        "분만 과정은 어떻게 진행되나요?",
        "진통이 올 때 호흡은 어떻게 하나요?",
        "태아 건강이 걱정돼요.",
        "보호자는 분만 중 무엇을 도와야 하나요?",
    ]
    for q in quick_questions:
        if st.button(q, use_container_width=True, key="quick_"+q):
            st.session_state.pending_question = q
            st.session_state.page = "AI 상담"
    st.divider()
    st.caption("안전 안내")
    st.caption("이 서비스는 교육·정서 지원용 시제품이며 의료진의 진료나 응급 평가를 대체하지 않습니다.")

st.markdown("""
<div class="hero">
  <h1>💗 마음동행 AI 챗봇</h1>
  <p>처음이라 낯선 분만의 순간, 필요한 정보와 따뜻한 마음을 함께 나눠요.</p>
</div>
""", unsafe_allow_html=True)

if page == "AI 상담":
    st.subheader("마음동행과 대화하기")
    st.markdown('<div class="notice">의학적 응급 증상이 있다면 챗봇 답변을 기다리지 말고 즉시 분만실 또는 담당 의료진에게 연락하세요.</div>', unsafe_allow_html=True)
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar="💗" if msg["role"]=="assistant" else "🙂"):
            st.markdown(msg["content"])

    pending = st.session_state.pop("pending_question", None)
    prompt = st.chat_input("궁금한 내용을 편하게 입력하세요.")
    if pending and not prompt:
        prompt = pending
    if prompt:
        st.session_state.messages.append({"role":"user","content":prompt})
        with st.chat_message("user", avatar="🙂"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="💗"):
            with st.spinner("마음동행이 답변을 준비하고 있어요..."):
                if is_emergency(prompt):
                    answer = EMERGENCY_REPLY
                else:
                    try:
                        answer = ask_ai(st.session_state.messages[:-1], prompt)
                    except Exception as e:
                        answer = ("AI 연결 중 오류가 발생했어요. 인터넷 연결과 API 키, 사용 가능한 모델명을 확인해 주세요.\n\n"
                                  f"오류 정보: `{type(e).__name__}`")
                st.markdown(answer)
        st.session_state.messages.append({"role":"assistant","content":answer})
    c1, c2 = st.columns(2)
    with c1:
        if st.button("대화 초기화", use_container_width=True):
            st.session_state.messages = [{"role":"assistant","content":"안녕하세요. 마음동행 AI 챗봇이에요. 💗 무엇이 가장 궁금하신가요?"}]
            st.rerun()
    with c2:
        st.caption("AI 답변은 참고용이며 개인별 진료 판단은 담당 의료진에게 확인하세요.")

elif page == "분만 단계 안내":
    st.subheader("한눈에 보는 분만 1~4기")
    stages = [
        ("분만 1기 · 개대기","규칙적인 자궁수축으로 자궁경부가 열리는 시기예요. 진통 간격과 강도, 의료진의 안내에 따라 호흡과 이완을 시도해요."),
        ("분만 2기 · 만출기","자궁경부가 완전히 열린 후 아기가 태어나는 시기예요. 의료진의 지시에 맞춰 힘주기와 호흡을 조절해요."),
        ("분만 3기 · 태반 만출기","아기가 태어난 뒤 태반이 배출되는 시기예요. 의료진이 출혈과 자궁 상태 등을 관찰해요."),
        ("분만 4기 · 회복기","분만 직후 회복을 관찰하는 시기예요. 자궁수축, 출혈, 활력징후, 통증 등을 의료진이 확인해요."),
    ]
    for title, desc in stages:
        with st.expander(title, expanded=True):
            st.write(desc)
    st.info("분만 진행 속도와 경험은 개인마다 달라요. 현재 진행 단계와 구체적인 처치는 담당 의료진에게 확인하세요.")

elif page == "분만과정 영상":
    st.subheader("🎬 분만과정 영상")
    st.write("분만 과정을 영상으로 미리 살펴보며 출산 준비에 도움을 받아보세요.")
    st.markdown(
        '<div class="notice">영상은 일반적인 교육 자료입니다. 실제 분만 진행 단계와 처치는 산모와 아기의 상태에 따라 달라질 수 있으므로 담당 의료진의 설명을 우선해 주세요. 영상 시청이 병원 연락이나 진료를 늦추어서는 안 됩니다.</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### 1. 마음동행 추천 영상")
    st.caption("사용자가 선택한 유튜브 분만과정 영상입니다. 아래 화면에서 바로 재생할 수 있어요.")
    selected_video_url = "https://www.youtube.com/watch?v=BOTv21lnSAA"
    st.video(selected_video_url)
    st.markdown(
        '[유튜브에서 원본 영상 보기](https://youtu.be/BOTv21lnSAA)'
    )

    st.divider()
    st.markdown("### 2. 자연분만 과정 교육 영상")
    st.caption("추가 참고용 분만 교육 영상입니다.")
    st.video("https://www.youtube.com/watch?v=4azyBJ6Qo1I")
    st.markdown(
        '[유튜브에서 영상 보기](https://www.youtube.com/watch?v=4azyBJ6Qo1I)'
    )

    st.divider()
    st.markdown("### 분만의 4단계 핵심 정리")
    video_stage_notes = [
        ("분만 1기 · 개대기", "규칙적인 자궁수축으로 자궁경부가 점차 열리는 시기입니다. 진통의 양상과 산모 상태를 의료진이 관찰합니다."),
        ("분만 2기 · 만출기", "자궁경부가 완전히 열린 뒤 아기가 태어나는 시기입니다. 힘주기와 호흡은 분만실 의료진의 안내에 맞춥니다."),
        ("분만 3기 · 태반 만출기", "아기가 태어난 후 태반이 배출되는 시기입니다. 의료진이 태반 배출과 출혈, 자궁 상태를 확인합니다."),
        ("분만 4기 · 회복기", "분만 직후 산모의 회복을 집중적으로 관찰하는 시기입니다. 활력징후, 자궁수축, 출혈 및 통증 등을 확인합니다."),
    ]
    for heading, description in video_stage_notes:
        with st.expander(heading):
            st.write(description)

    st.info("영상 내용 중 이해되지 않는 부분은 AI 상담 메뉴에서 질문해 보세요. 개인별 분만 계획이나 현재 증상에 관한 판단은 담당 산부인과 의료진에게 확인해야 합니다.")
    st.caption("영상은 각 제작자의 YouTube 콘텐츠를 임베드해 재생합니다. 영상 삭제, 비공개 전환 또는 외부 삽입 제한 시 재생되지 않을 수 있습니다.")

elif page == "보호자 행동 가이드":
    st.subheader("보호자 행동 가이드")
    guides = {
        "분만 전 준비":["산모가 궁금해하는 내용을 함께 정리해 의료진에게 질문해요.","입원 준비물과 연락할 가족을 확인해요.","산모의 의사를 존중하고 차분하게 곁을 지켜요."],
        "분만 1기 · 개대기":["산모가 편안한 자세를 취하도록 돕고 의료진 안내를 따라요.","산모가 원하면 호흡과 이완을 함께 맞춰요.","통증이나 불편감의 변화는 의료진에게 전달해요."],
        "분만 2기 · 만출기":["의료진의 안내에 집중할 수 있도록 조용하고 안정적인 환경을 만들어요.","산모가 원할 때 격려하고 손을 잡아줘요.","임의로 힘주기를 지시하지 않고 의료진 지침을 따라요."],
        "분만 3~4기 · 회복기":["산모의 상태와 의료진 설명을 함께 확인해요.","출혈 증가, 심한 어지럼증 등 이상이 있으면 즉시 의료진에게 알려요.","산모가 휴식하고 수유·회복 안내를 들을 수 있도록 도와요."]
    }
    for heading, items in guides.items():
        with st.expander(heading, expanded=True):
            for item in items:
                st.markdown(f"- {item}")

elif page == "감정 기록":
    st.subheader("오늘의 마음 기록")
    st.write("지금 느끼는 감정을 편하게 기록해 보세요. 기록은 현재 실행 중인 브라우저 세션에만 보관됩니다.")
    feeling = st.select_slider("현재 불안 정도", options=["편안함","약간 걱정","보통","많이 불안","매우 불안"])
    note = st.text_area("어떤 마음이 드나요?", placeholder="예: 아기가 건강할지 걱정되고 분만이 처음이라 두려워요.")
    if st.button("감정 기록 저장", type="primary"):
        if note.strip():
            st.session_state.emotion_entries.append({
                "time":datetime.now().strftime("%Y-%m-%d %H:%M"),
                "feeling":feeling,"note":note.strip()
            })
            st.success("마음 기록을 저장했어요. 이야기해 주셔서 고마워요. 💗")
        else:
            st.warning("기록할 내용을 입력해 주세요.")
    if st.session_state.emotion_entries:
        st.markdown("#### 나의 기록")
        for entry in reversed(st.session_state.emotion_entries):
            with st.container(border=True):
                st.caption(f"{entry['time']} · {entry['feeling']}")
                st.write(entry["note"])
    st.caption("개인정보나 민감한 의료정보는 입력하지 않는 것을 권장합니다. 이 시제품은 기록을 서버나 데이터베이스에 저장하지 않습니다.")

elif page == "스마트폰 접속 QR":
    st.subheader("스마트폰으로 접속하기")
    st.write("노트북과 스마트폰을 **같은 Wi-Fi**에 연결한 뒤 아래 주소를 스마트폰에서 열거나 QR 코드를 스캔하세요.")
    ip = get_local_ip()
    url = f"http://{ip}:8501"
    st.code(url)
    try:
        import qrcode
        qr = qrcode.make(url)
        st.image(qr, caption="같은 Wi-Fi에 연결된 스마트폰으로 스캔하세요.", width=250)
    except Exception:
        st.info("QR 코드 모듈이 없습니다. requirements 설치 후 다시 실행해 주세요.")
    st.warning("학교·병원 Wi-Fi는 기기 간 접속을 차단할 수 있어요. 이 경우 개인 핫스팟 또는 별도 배포 서버가 필요합니다.")
    st.caption("외부 인터넷에서 접속 가능한 공개 URL은 별도 배포가 필요하며, 이 앱은 기본적으로 로컬 네트워크 시연용입니다.")

st.divider()
st.markdown('<p class="small-muted">마음동행은 교육 및 서비스 시연용 프로토타입입니다. 실제 임상 사용 전 산부인과 전문의·간호사의 검토와 검증이 필요합니다.</p>', unsafe_allow_html=True)
