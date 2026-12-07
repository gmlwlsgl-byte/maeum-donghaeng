import os, re, socket
from datetime import datetime
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
st.set_page_config(page_title='마음동행', page_icon='💗', layout='wide', initial_sidebar_state='expanded')

# PPT 최종 프로토타입의 파스텔 핑크·베이지 톤과 카드형 구성 반영
st.markdown('''
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Noto Sans KR',sans-serif;}
.stApp {background:#fffaf8; color:#5f4a48;}
.block-container {max-width:1180px; padding-top:1.5rem; padding-bottom:3rem;}
section[data-testid="stSidebar"] {background:#f8eae8; border-right:1px solid #efd9d5;}
.hero {background:linear-gradient(120deg,#f4dedc,#f8eee7);border:1px solid #efd8d3;border-radius:24px;padding:28px 30px;margin:4px 0 22px;}
.hero h1 {color:#694e4b;font-size:32px;font-weight:800;margin:0 0 8px;}
.hero p {color:#876d68;font-size:15px;margin:0;}
.eyebrow {color:#b47d79;font-size:12px;font-weight:700;letter-spacing:1px;}
.notice {background:#fff2e4;border-left:4px solid #d99b65;border-radius:12px;padding:13px 16px;color:#75564d;font-size:14px;margin:12px 0 18px;}
.soft-card {background:#fff;border:1px solid #efdfdb;border-radius:18px;padding:18px 20px;margin:8px 0;box-shadow:0 3px 12px rgba(111,75,68,.04);}
.soft-card h3 {color:#765653;margin:0 0 8px;font-size:18px;}
.soft-card p {color:#806d69;margin:0;font-size:14px;line-height:1.7;}
.stage-no {display:inline-block;background:#f7e5e2;color:#a56e69;border-radius:20px;padding:4px 10px;font-size:12px;font-weight:700;margin-bottom:8px;}
.small-muted {color:#927f7b;font-size:12px;}
div[data-testid="stChatMessage"] {background:#fff;border:1px solid #f0e1dd;border-radius:16px;padding:12px;}
.stButton>button {border-radius:14px;border:1px solid #e8cfca;background:#fff7f5;color:#745653;min-height:42px;}
.stButton>button:hover {border-color:#d69a94;color:#694e4b;background:#fff0ed;}
.stTextInput input,.stTextArea textarea {border-radius:12px!important;}
[data-testid="stMetric"] {background:#fff;border:1px solid #efdfdb;padding:14px;border-radius:16px;}
</style>
''', unsafe_allow_html=True)

EMERGENCY_TERMS = ['질 출혈','출혈이','피가 나','피가 많이','양수','양수 누출','물 같은 게 흘러','태동이 줄','태동 감소','아기가 안 움직','심한 두통','시야가 흐','시야 흐림','고열','열이 나','심하게 아파','참을 수 없','규칙적인 수축','배가 계속 아파','숨쉬기 힘','호흡곤란','의식','경련']
EMERGENCY_REPLY = '''말씀하신 증상은 임신 중 즉시 확인이 필요한 위험 신호일 수 있어요.\n\n**지금은 챗봇 상담을 계속하기보다 산부인과 분만실 또는 담당 의료진에게 즉시 연락해 주세요.** 심한 출혈·통증·호흡곤란·경련·의식 저하 등 위급한 증상이 있거나 의료진과 연락이 되지 않으면 **119**에 도움을 요청하세요. 가능하면 보호자와 함께 계세요.'''
SYSTEM_PROMPT = '''너는 마음동행이라는 임신·분만 정보 및 정서 지원 챗봇이다. 주 사용자는 첫 출산을 앞둔 고령 초산모와 보호자다. 따뜻하고 차분하며 쉬운 한국어로 답한다. 감정을 먼저 공감하고 핵심부터 답한다. 분만 1~4기, 태아 건강에 관한 일반 정보, 진통 시 호흡·이완, 감정 표현, 보호자 역할을 안내한다. 개인의 검사 결과나 태아 상태를 확인하지 않고 정상·안전하다고 단정하지 않는다. 진단·처방·치료 지시를 하지 않는다. 출혈, 양수 누출, 태동 감소, 심한 두통·시야 이상, 고열, 심한 복통 등 위험 증상은 즉시 분만실/담당 의료진에 연락하도록 안내한다. 응급 상황에서 병원 연락을 지연시키지 않는다. AI는 의료진을 대체하지 않는다. 불확실하면 담당 의료진에게 확인하도록 한다.'''

def is_emergency(s):
    compact=re.sub(r'\s+','',s)
    return any(re.sub(r'\s+','',t) in compact for t in EMERGENCY_TERMS)

def local_ip():
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(('8.8.8.8',80)); ip=s.getsockname()[0]; s.close(); return ip
    except Exception: return '127.0.0.1'

def ask_ai(history, question):
    key=os.getenv('OPENAI_API_KEY','').strip()
    if not key: return 'AI 상담을 사용하려면 프로그램 폴더의 .env 파일에 OpenAI API 키를 설정해야 해요. API 키는 다른 사람에게 공유하지 마세요.'
    model=os.getenv('OPENAI_MODEL','gpt-4.1-mini').strip()
    client=OpenAI(api_key=key)
    items=[{'role':m['role'],'content':m['content']} for m in history[-12:] if m['role'] in ('user','assistant')]
    items.append({'role':'user','content':question})
    result=client.responses.create(model=model,instructions=SYSTEM_PROMPT,input=items,store=False)
    return result.output_text.strip()

if 'messages' not in st.session_state:
    st.session_state.messages=[{'role':'assistant','content':'안녕하세요. 마음동행 AI 챗봇이에요. 💗 분만 과정, 태아 건강에 대한 일반적인 궁금증, 진통 대처 방법, 보호자 역할 또는 지금 느끼는 감정을 편하게 이야기해 주세요.'}]
if 'emotion_entries' not in st.session_state: st.session_state.emotion_entries=[]
if 'page' not in st.session_state: st.session_state.page='홈'

with st.sidebar:
    st.markdown('## 💗 마음동행')
    st.caption('고령 초산모의 맞춤형 정서 · 정보 지원')
    menu=['홈','AI 상담','분만 단계 안내','보호자 행동 가이드','감정 기록','스마트폰 접속 QR']
    selected=st.radio('서비스 메뉴',menu,index=menu.index(st.session_state.page) if st.session_state.page in menu else 0)
    st.session_state.page=selected
    st.divider()
    st.markdown('**이런 질문을 해보세요**')
    for i,q in enumerate(['분만 과정은 어떻게 진행되나요?','태아 건강이 걱정돼요.','진통이 올 때 호흡은 어떻게 하나요?','보호자는 무엇을 도와야 하나요?']):
        if st.button(q,use_container_width=True,key=f'quick{i}'):
            st.session_state.pending_question=q; st.session_state.page='AI 상담'; st.rerun()
    st.divider()
    st.caption('안전 안내')
    st.caption('출혈·양수 누출·태동 감소 등 이상 증상이 있으면 챗봇보다 의료진에게 먼저 연락하세요.')

st.markdown('''<div class="hero"><div class="eyebrow">고령 초산모 맞춤형 정서 · 정보 지원</div><h1>💗 마음동행</h1><p>처음이라 낯선 분만의 순간, 필요한 정보와 따뜻한 마음을 함께 나눠요.</p></div>''',unsafe_allow_html=True)
page=st.session_state.page

if page=='홈':
    st.markdown('### 안녕하세요, 마음동행이에요 🌷')
    st.write('분만 준비부터 마음 돌봄까지, 필요한 내용을 선택해 시작해 보세요.')
    a,b=st.columns(2)
    cards=[('💬','AI 상담','궁금한 점이나 걱정되는 마음을 편하게 질문해요.','AI 상담'),('🌸','분만 과정 알아보기','분만 1기부터 4기까지 단계별로 살펴봐요.','분만 단계 안내'),('🤝','보호자 행동 가이드','보호자가 산모 곁에서 도울 수 있는 일을 확인해요.','보호자 행동 가이드'),('💗','마음 기록하기','지금 느끼는 감정과 생각을 기록해요.','감정 기록')]
    for idx,(emoji,title,desc,target) in enumerate(cards):
        col=a if idx%2==0 else b
        with col:
            st.markdown(f'<div class="soft-card"><h3>{emoji} {title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)
            if st.button(f'{title} 시작하기',key=f'home{idx}',use_container_width=True): st.session_state.page=target; st.rerun()
    st.markdown('<div class="notice">의학적 응급 증상이 있다면 AI 답변을 기다리지 말고 즉시 분만실 또는 담당 의료진에게 연락하세요.</div>',unsafe_allow_html=True)

elif page=='AI 상담':
    st.subheader('마음동행과 대화하기')
    st.markdown('<div class="notice">출혈, 양수 누출, 태동 감소 등 위험 증상이 있다면 챗봇 답변을 기다리지 말고 즉시 의료진에게 연락하세요.</div>',unsafe_allow_html=True)
    for msg in st.session_state.messages:
        with st.chat_message(msg['role'],avatar='💗' if msg['role']=='assistant' else '🙂'): st.markdown(msg['content'])
    pending=st.session_state.pop('pending_question',None)
    prompt=st.chat_input('궁금한 내용을 편하게 입력하세요.')
    if pending and not prompt: prompt=pending
    if prompt:
        st.session_state.messages.append({'role':'user','content':prompt})
        with st.chat_message('user',avatar='🙂'): st.markdown(prompt)
        with st.chat_message('assistant',avatar='💗'):
            with st.spinner('마음동행이 답변을 준비하고 있어요...'):
                try: answer=EMERGENCY_REPLY if is_emergency(prompt) else ask_ai(st.session_state.messages[:-1],prompt)
                except Exception as e: answer=f'AI 연결 중 오류가 발생했어요. API 키와 모델명을 확인해 주세요. (오류: {type(e).__name__})'
                st.markdown(answer)
        st.session_state.messages.append({'role':'assistant','content':answer})
    if st.button('대화 초기화'): st.session_state.messages=[{'role':'assistant','content':'안녕하세요. 마음동행 AI 챗봇이에요. 💗 무엇이 가장 궁금하신가요?'}]; st.rerun()

elif page=='분만 단계 안내':
    st.subheader('한눈에 보는 분만 과정')
    st.write('분만은 일반적으로 네 단계로 설명해요. 개인마다 진행 속도와 경험은 다를 수 있어요.')
    stages=[('01','분만 1기 · 개대기','규칙적인 자궁수축으로 자궁경부가 열리는 시기예요. 의료진의 안내에 따라 호흡과 이완을 시도해요.','산모의 진통과 자궁경부 개대 상태를 의료진이 관찰해요.'),('02','분만 2기 · 만출기','자궁경부가 완전히 열린 후 아기가 태어나는 시기예요. 의료진의 지시에 맞춰 호흡과 힘주기를 조절해요.','산모와 태아의 상태를 확인하며 분만을 진행해요.'),('03','분만 3기 · 태반 만출기','아기가 태어난 뒤 태반이 배출되는 시기예요.','의료진이 태반 배출과 출혈 상태를 확인해요.'),('04','분만 4기 · 회복기','분만 직후 산모의 회복 상태를 관찰하는 시기예요.','자궁수축, 출혈, 활력징후, 통증 등을 확인해요.')]
    for n,title,desc,care in stages:
        st.markdown(f'<div class="soft-card"><span class="stage-no">분만 {n}</span><h3>{title}</h3><p>{desc}</p><p style="margin-top:8px;color:#a07872"><b>확인 사항</b> · {care}</p></div>',unsafe_allow_html=True)
    st.info('현재 분만 진행 단계와 구체적인 처치는 담당 의료진에게 확인하세요.')

elif page=='보호자 행동 가이드':
    st.subheader('보호자 행동 가이드')
    guides={'분만 전 준비':['산모가 궁금해하는 내용을 함께 정리해 의료진에게 질문해요.','입원 준비물과 연락할 가족을 확인해요.','산모의 의사를 존중하고 차분하게 곁을 지켜요.'],'분만 1기 · 개대기':['산모가 편안한 자세를 취하도록 돕고 의료진 안내를 따라요.','산모가 원하면 호흡과 이완을 함께 맞춰요.','통증이나 불편감의 변화는 의료진에게 전달해요.'],'분만 2기 · 만출기':['의료진의 안내에 집중할 수 있도록 안정적인 환경을 만들어요.','산모가 원할 때 격려하고 손을 잡아줘요.','임의로 힘주기를 지시하지 않고 의료진 지침을 따라요.'],'분만 3~4기 · 회복기':['산모의 상태와 의료진 설명을 함께 확인해요.','출혈 증가나 심한 어지럼증 등 이상이 있으면 즉시 의료진에게 알려요.','산모가 휴식하고 회복 안내를 들을 수 있도록 도와요.']}
    for h,items in guides.items():
        with st.expander(h,expanded=True):
            for item in items: st.markdown(f'- {item}')

elif page=='감정 기록':
    st.subheader('지금 느끼는 마음을 기록해요 💗')
    st.write('불안하거나 걱정되는 마음을 글로 표현해 보세요.')
    feeling=st.select_slider('현재 마음 상태',options=['편안함','약간 걱정','보통','많이 불안','매우 불안'])
    note=st.text_area('어떤 마음이 드나요?',placeholder='예: 아기가 건강할지 걱정되고 분만이 처음이라 두려워요.')
    if st.button('감정 기록 저장',type='primary'):
        if note.strip(): st.session_state.emotion_entries.append({'time':datetime.now().strftime('%Y-%m-%d %H:%M'),'feeling':feeling,'note':note.strip()}); st.success('마음 기록을 저장했어요. 이야기해 주셔서 고마워요. 💗')
        else: st.warning('기록할 내용을 입력해 주세요.')
    if st.session_state.emotion_entries:
        st.markdown('#### 나의 마음 기록')
        for e in reversed(st.session_state.emotion_entries):
            with st.container(border=True): st.caption(f"{e['time']} · {e['feeling']}"); st.write(e['note'])
    st.caption('기록은 현재 실행 중인 브라우저 세션에만 보관되는 시제품 기능입니다. 개인정보나 민감한 의료정보 입력은 피해주세요.')
    st.markdown('#### 마음을 편안하게 하는 활동')
    x,y,z=st.columns(3)
    x.markdown('<div class="soft-card"><h3>🌬️ 호흡 이완</h3><p>어깨의 힘을 빼고 편안한 호흡을 천천히 이어가 보세요.</p></div>',unsafe_allow_html=True)
    y.markdown('<div class="soft-card"><h3>🎵 음악 듣기</h3><p>마음이 편안해지는 음악을 선택해 잠시 쉬어가요.</p></div>',unsafe_allow_html=True)
    z.markdown('<div class="soft-card"><h3>📝 감정 기록</h3><p>지금 떠오르는 생각을 솔직하게 적어보세요.</p></div>',unsafe_allow_html=True)

elif page=='스마트폰 접속 QR':
    st.subheader('스마트폰으로 마음동행 접속하기')
    st.write('노트북과 스마트폰을 **같은 Wi-Fi**에 연결한 뒤 QR 코드를 스캔하세요.')
    url=f'http://{local_ip()}:8501'
    st.code(url)
    try:
        import qrcode
        st.image(qrcode.make(url),caption='같은 Wi-Fi에 연결된 스마트폰으로 스캔하세요.',width=240)
    except Exception: st.info('QR 코드 모듈이 설치되어 있지 않아요. requirements.txt를 다시 설치해 주세요.')
    st.warning('학교·병원 Wi-Fi는 기기 간 접속을 차단할 수 있어요. 이 경우 개인 핫스팟을 이용하거나 별도 배포가 필요합니다.')

st.divider()
st.markdown('<p class="small-muted">마음동행은 교육 및 서비스 시연용 프로토타입입니다. 임상 사용 전 산부인과 전문의·간호사의 검토와 검증이 필요합니다. AI 답변은 진료나 응급 평가를 대체하지 않습니다.</p>',unsafe_allow_html=True)
