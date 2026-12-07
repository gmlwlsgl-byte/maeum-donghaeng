import os, re, socket, base64
from datetime import datetime
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
ROBOT_PATH = Path(__file__).with_name('mindonghaeng_robot.webp')
ROBOT_DATA_URI = ''
if ROBOT_PATH.exists():
    ROBOT_B64 = base64.b64encode(ROBOT_PATH.read_bytes()).decode('ascii')
    ROBOT_DATA_URI = f'data:image/webp;base64,{ROBOT_B64}'

def robot_title_html(size=42):
    if ROBOT_DATA_URI:
        return f'<img src="{ROBOT_DATA_URI}" style="width:{size}px;height:{size}px;object-fit:contain;vertical-align:middle;margin-right:8px;">'
    return '🤖 '

st.set_page_config(page_title='마음동행 AI 챗봇', page_icon='🤖', layout='wide', initial_sidebar_state='expanded')

# 마음동행 파스텔 브라운·베이지 톤과 카드형 구성
st.markdown('''
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Noto Sans KR',sans-serif;}
.stApp {background:#fbf7f1; color:#5b4638;}
.block-container {max-width:1180px; padding-top:1.5rem; padding-bottom:3rem;}
section[data-testid="stSidebar"] {background:#efe4d7; border-right:1px solid #e5d4c4;}
.hero {background:linear-gradient(120deg,#ead8c5,#f5ece1);border:1px solid #e5d2bf;border-radius:24px;padding:28px 30px;margin:4px 0 22px;}
.hero h1 {color:#654b39;font-size:32px;font-weight:800;margin:0 0 8px;}
.hero p {color:#806b59;font-size:15px;margin:0;}
.eyebrow {color:#a77c5e;font-size:12px;font-weight:700;letter-spacing:1px;}
.notice {background:#f6eadb;border-left:4px solid #b98a60;border-radius:12px;padding:13px 16px;color:#705541;font-size:14px;margin:12px 0 18px;}
.soft-card {background:#fffdf9;border:1px solid #e9ddcf;border-radius:18px;padding:18px 20px;margin:8px 0;box-shadow:0 3px 12px rgba(111,75,68,.04);}
.soft-card h3 {color:#72543e;margin:0 0 8px;font-size:18px;}
.soft-card p {color:#806d5e;margin:0;font-size:14px;line-height:1.7;}
.stage-no {display:inline-block;background:#eee0d1;color:#9b7253;border-radius:20px;padding:4px 10px;font-size:12px;font-weight:700;margin-bottom:8px;}
.small-muted {color:#8c7b6b;font-size:12px;}
div[data-testid="stChatMessage"] {background:#fffdf9;border:1px solid #e9ddcf;border-radius:16px;padding:12px;}
.stButton>button {border-radius:14px;border:1px solid #ddc8b4;background:#fffdf97f5;color:#72543e;min-height:42px;}
.stButton>button:hover {border-color:#b58a68;color:#654b39;background:#fffdf90ed;}
.stTextInput input,.stTextArea textarea {border-radius:12px!important;}
[data-testid="stMetric"] {background:#fffdf9;border:1px solid #e9ddcf;padding:14px;border-radius:16px;}
</style>
''', unsafe_allow_html=True)

EMERGENCY_TERMS = ['질 출혈','임신 중 출혈','출혈이 있어','피가 나','피가 많이 나','양수가 터','양수 누출','물 같은 게 흘러','태동이 줄','태동 감소','태동이 없','아기가 안 움직','심한 두통','극심한 두통','시야가 흐','시야 흐림','눈앞이 번쩍','고열','열이 나고','심한 복통','배가 심하게 아','참을 수 없는 통증','숨쉬기 힘','호흡곤란','가슴 통증','의식이 흐','의식 저하','경련','실신','얼굴이 심하게 부','손이 갑자기 부','한쪽 다리가 붓','다리 통증','다리가 빨갛','가슴이 아','심장이 빠르게','자해하고 싶','아기를 해치고 싶','심한 구토','계속 토','출산 후 출혈','산후 출혈']
EMERGENCY_REPLY = '''말씀하신 증상은 임신 중 또는 출산 후 신속한 평가가 필요한 위험 신호일 수 있어요.

**지금은 챗봇 상담을 중단하고 분만실 또는 담당 산부인과에 즉시 연락해 주세요.** 질 출혈, 물처럼 흐르는 액체(양수 의심), 평소보다 뚜렷하게 줄어든 태동, 심하거나 지속되는 복통, 사라지지 않는 심한 두통·시야 변화, 38℃ 이상의 발열, 갑작스러운 얼굴·손 부종, 호흡곤란, 가슴 통증, 경련, 실신·의식 변화, 한쪽 다리의 심한 부종·통증은 바로 확인해야 합니다.

**위급하거나 의료진과 바로 연락되지 않으면 119에 전화하세요.** 심한 출혈·실신·경련·호흡곤란 등은 직접 운전하지 말고 119 구급 도움을 요청하세요. 한국 응급전화: **119**. 분만실 연락처는 산모가 다니는 병원에서 받은 번호를 이용하세요. 챗봇은 응급 여부를 진단할 수 없습니다.'''

SYSTEM_PROMPT = '''너는 마음동행이라는 임신·분만 정보 및 정서 지원 챗봇이다. 주 사용자는 첫 출산을 앞둔 산모와 보호자다.
[상담 말투와 흐름]
- 다정하고 차분하며 존중하는 쉬운 한국어를 사용한다. 과장하거나 겁을 주지 않는다.
- 먼저 감정을 인정하고 공감한 뒤 핵심 답변, 이해하기 쉬운 설명, 지금 할 수 있는 안전한 행동 순서로 안내한다.
- 한 번에 한 가지씩 질문한다. 나이만으로 고위험 여부나 예후를 단정하지 않는다.
- 산모가 불안해하면 “그렇게 느낄 수 있어요”처럼 감정을 수용하고, 호흡·음악·보호자와 대화 등 무리 없는 선택지를 제안한다.
[의학 정보]
- 분만 1기: 규칙적인 자궁수축 시작부터 자궁경부 완전개대(약 10cm)까지. 잠재기·활동기·이행기로 설명할 수 있다.
- 분만 2기: 완전개대부터 아기가 태어날 때까지. 힘주기와 호흡은 산모·태아 상태 및 의료진 안내에 따른다.
- 분만 3기: 아기 출생 후 태반이 배출될 때까지. 의료진이 태반 배출과 출혈·자궁수축을 확인한다.
- 분만 4기: 태반 만출 후 초기 회복 관찰 시기. 자궁수축, 출혈, 활력징후, 통증 및 전반적 회복을 관찰한다.
- 진행 속도와 처치는 개인차가 크며 병원 지침과 담당 의료진 평가가 우선이다.
- 태아 건강, 검사 결과, 분만 진행을 직접 확인할 수 없으므로 정상·안전하다고 단정하거나 개인 예후를 예측하지 않는다.
[보호자 지원]
- 산모가 원하는 도움을 먼저 물어보고 동의를 존중한다. 손잡기, 호흡 맞추기, 수분·체위 도움 등은 의료진이 허용하는 범위에서만 안내한다.
- 의료진의 지시를 임의로 바꾸거나 산모에게 힘주기를 강요하지 않도록 한다.
[응급 안전 원칙]
- 질 출혈, 양수 누출 의심, 태동의 뚜렷한 감소, 심하거나 지속되는 복통, 사라지지 않는 심한 두통·시야 변화, 38℃ 이상의 발열, 갑작스러운 얼굴·손 부종, 호흡곤란, 가슴 통증, 경련, 실신·의식 변화, 한쪽 다리의 심한 부종·통증 등은 즉시 분만실/담당 의료진에게 연락하도록 안내한다.
- 심한 출혈, 실신, 경련, 호흡곤란, 의식 변화 등 위급 상황은 한국 119에 전화하도록 안내한다. 추가 질문으로 연락을 지연시키지 않는다.
- 약물 복용·중단 지시, 진단, 처방을 하지 않는다. AI는 의료진을 대체하지 않는다.'''


# 사전 질문 6개는 API 키 없이도 즉시 구체적인 답변을 제공하고,
# 이후 산모가 입력하는 추가 질문은 기존 OpenAI 상담 기능으로 이어집니다.
QUICK_ANSWERS = {'분만 1~4기는 어떻게 진행되나요?': '분만은 일반적으로 네 단계로 나누어 설명해요. 산모와 아기의 상태에 따라 진행 속도와 경험은 달라질 수 있어요.\n'
                        '\n'
                        '**① 분만 1기 · 개대기**\n'
                        '규칙적인 자궁수축으로 자궁경부가 얇아지고 완전히 열리는 단계예요. 수축의 간격과 지속시간, 산모와 태아의 상태를 확인해요.\n'
                        '\n'
                        '**② 분만 2기 · 태아 만출기**\n'
                        '자궁경부가 완전히 열린 뒤 아기가 산도를 통해 태어나는 단계예요. 호흡과 힘주기는 산모·태아 상태에 따라 의료진의 안내를 따라요.\n'
                        '\n'
                        '**③ 분만 3기 · 태반 만출기**\n'
                        '아기가 태어난 뒤 태반이 배출되는 단계예요. 의료진은 태반 배출 여부와 자궁수축, 출혈 상태를 확인해요.\n'
                        '\n'
                        '**④ 분만 4기 · 회복기**\n'
                        '분만 직후 초기 회복을 관찰하는 단계예요. 활력징후, 자궁수축, 출혈, 통증과 전반적인 회복 상태를 살펴요.\n'
                        '\n'
                        '어느 단계가 가장 궁금하세요? 통증 관리나 보호자 역할도 이어서 설명해 드릴게요.',
'아기가 건강할지 걱정돼요.': '아기가 건강할지 걱정되시는군요. 소중한 아기를 기다리는 만큼 걱정되는 마음은 자연스러워요. 💗\n'
                   '\n'
                   '**아기의 상태는 어떻게 확인하나요?**\n'
                   '임신 주수와 상황에 따라 산전 초음파, 태아심박동 확인, 필요한 산전검사 등으로 아기의 성장과 상태를 살펴봐요. 검사 결과의 의미와 개인별 위험도는 담당 '
                   '산부인과 의료진이 가장 정확하게 설명할 수 있어요.\n'
                   '\n'
                   '**기억해 주세요.** 챗봇은 태아 상태를 직접 확인할 수 없으므로 아기가 건강하다고 단정할 수는 없어요. 평소보다 태동이 뚜렷하게 줄거나 느껴지지 않으면 '
                   '기다리지 말고 즉시 분만실에 연락해 확인받으세요.\n'
                   '\n'
                   '최근 검사 결과나 의료진에게 들은 설명 중 궁금한 부분이 있나요?',
'진통이 올 때 호흡과 이완은 어떻게 하나요?': '진통이 올 때는 몸에 힘이 많이 들어갈 수 있어요. 호흡을 억지로 참기보다 편안하게 내쉬고, 어깨와 턱의 긴장을 풀어보세요.\n'
                             '\n'
                             '**수축이 시작될 때**\n'
                             '1. 편안한 자세를 취하고 코로 부드럽게 숨을 들이마셔요.\n'
                             '2. 입으로 천천히 조금 더 길게 내쉬어요.\n'
                             '3. 어깨·손·턱의 힘을 의식적으로 풀어주세요.\n'
                             '\n'
                             '**수축이 잦아들 때**\n'
                             '평소처럼 자연스럽게 호흡하고 몸을 쉬게 해요. 보호자가 곁에 있다면 산모가 원하는 경우 호흡 속도를 함께 맞추고 차분하게 격려해 줄 수 '
                             '있어요.\n'
                             '\n'
                             '**중요해요.** 힘주기와 구체적인 호흡 방법은 분만 진행 단계와 산모·아기의 상태에 따라 달라지므로 의료진의 안내를 우선해요. 어지럽거나 '
                             '숨이 차면 무리하지 말고 의료진에게 알려주세요.',
'출산 전 보호자는 무엇을 준비해야 하나요?': '출산 전 보호자는 물품 준비뿐 아니라 산모가 안정감을 느끼도록 정서적으로 지지하는 역할도 해요.\n'
                            '\n'
                            '**보호자 준비 체크리스트**\n'
                            '- 병원 위치, 이동 방법, 분만실 연락처 확인하기\n'
                            '- 산모수첩·신분증 등 병원에서 안내한 서류 준비하기\n'
                            '- 산모와 아기에게 필요한 입원 물품 챙기기\n'
                            '- 분만실 보호자 출입 및 면회 규정 확인하기\n'
                            '- 산모가 원하는 지지 방법과 비상 연락할 가족 정하기\n'
                            '\n'
                            '**분만 중 도와주는 방법**\n'
                            '산모의 말을 먼저 듣고 원하는 도움을 물어봐 주세요. 손잡기, 호흡 맞추기, 자세 변경 보조 등은 산모의 동의와 의료진이 허용하는 범위에서 '
                            '도와주세요. 임의로 힘주기를 지시하지 말고 의료진의 설명을 함께 듣는 것이 좋아요.\n'
                            '\n'
                            '병원마다 준비물과 규정이 다르므로 입원 예정 병원의 안내를 꼭 확인하세요.',
'임신 중 위험 증상이 나타나면 어떻게 해야 하나요?': '위험 증상이 나타나면 챗봇 답변을 기다리지 말고 분만실 또는 담당 산부인과에 즉시 연락해 진료 안내를 받으세요.\n'
                                 '\n'
                                 '**바로 확인이 필요한 주요 증상**\n'
                                 '- 질 출혈\n'
                                 '- 양수로 의심되는 물 같은 액체가 흐르는 경우\n'
                                 '- 평소보다 태동이 뚜렷하게 줄거나 느껴지지 않는 경우\n'
                                 '- 심하거나 지속되는 복통, 규칙적인 자궁수축\n'
                                 '- 사라지지 않는 심한 두통, 시야 흐림·번쩍임\n'
                                 '- 38℃ 이상의 발열, 갑작스러운 얼굴·손 부종\n'
                                 '- 호흡곤란, 가슴 통증, 실신·경련, 의식 변화\n'
                                 '\n'
                                 '**심한 출혈, 호흡곤란, 가슴 통증, 경련, 실신·의식 변화 등 위급한 상황은 119에 전화하세요.** 직접 운전하지 말고 구급 '
                                 '도움을 요청하세요.\n'
                                 '\n'
                                 '병원에 연락할 때는 임신 주수, 증상이 시작된 시점, 증상의 양상과 동반 증상을 알려주세요.',
'불안한 마음을 조금 가라앉히고 싶어요.': '첫 분만을 앞두고 불안한 마음이 드는 것은 자연스러운 일이에요. 그 마음을 억지로 없애려고 하지 않아도 괜찮아요. 제가 함께 천천히 정리해 '
                          '볼게요. 💗\n'
                          '\n'
                          '**지금 해볼 수 있는 1분 마음 안정 연습**\n'
                          '1. 편안한 자세로 앉거나 기대어 어깨와 턱의 힘을 빼요.\n'
                          '2. 코로 편안하게 숨을 들이마시고 입으로 조금 더 길게 내쉬어요.\n'
                          '3. 주변에서 보이는 것 3가지와 들리는 소리 2가지를 천천히 알아차려요.\n'
                          '4. 지금 가장 걱정되는 한 가지를 말이나 글로 표현해 보세요.\n'
                          '\n'
                          '보호자에게 “지금은 해결책보다 내 이야기를 먼저 들어줬으면 좋겠어요”라고 말해도 좋아요. 호흡 중 어지럽거나 답답하면 중단하고 평소 호흡으로 '
                          '돌아오세요.\n'
                          '\n'
                          '지금 가장 크게 걱정되는 것은 아기의 건강, 분만 통증, 분만 과정 중 어떤 부분인가요?'}

def get_quick_answer(question):
    normalized = re.sub(r"\s+", "", question).strip()
    for preset, answer in QUICK_ANSWERS.items():
        if normalized == re.sub(r"\s+", "", preset):
            return answer
    return None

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
    st.session_state.messages=[{'role':'assistant','content':'안녕하세요. 마음동행이에요. 💗 처음 겪는 분만이라 궁금하고 걱정되는 마음이 들 수 있어요. 분만 과정, 태아 건강에 대한 일반 정보, 진통 대처, 보호자 역할, 지금 느끼는 감정까지 편하게 이야기해 주세요. 먼저 어떤 점이 가장 궁금하세요?'}]
if 'emotion_entries' not in st.session_state: st.session_state.emotion_entries=[]
if 'page' not in st.session_state: st.session_state.page='홈'

with st.sidebar:
    st.markdown(f'<div style="display:flex;align-items:center;font-size:21px;font-weight:800;color:#5b4638;">{robot_title_html(38)}마음동행 AI 챗봇</div>', unsafe_allow_html=True)
    st.caption('고령 초산모의 맞춤형 정서 · 정보 지원')
    menu=['홈','AI 상담','분만 단계 안내','위험 증상 및 응급 안내','보호자 행동 가이드','감정 기록','스마트폰 접속 QR']
    selected=st.radio('서비스 메뉴',menu,index=menu.index(st.session_state.page) if st.session_state.page in menu else 0)
    st.session_state.page=selected
    st.divider()
    st.markdown('**이런 질문을 해보세요**')
    for i,q in enumerate(['분만 1~4기는 어떻게 진행되나요?','아기가 건강할지 걱정돼요.','진통이 올 때 호흡과 이완은 어떻게 하나요?','출산 전 보호자는 무엇을 준비해야 하나요?','임신 중 위험 증상이 나타나면 어떻게 해야 하나요?','불안한 마음을 조금 가라앉히고 싶어요.']):
        if st.button(q,use_container_width=True,key=f'quick{i}'):
            st.session_state.pending_question=q; st.session_state.page='AI 상담'; st.rerun()
    st.divider()
    st.caption('안전 안내')
    st.caption('출혈·양수 누출·태동 감소·심한 두통이나 시야 변화 등 이상 증상이 있으면 챗봇보다 의료진에게 먼저 연락하세요.')

st.markdown(f'''<div class="hero"><div class="eyebrow">고령 초산모 맞춤형 정서 · 정보 지원</div><h1>{robot_title_html(54)}마음동행 AI 챗봇</h1><p>처음이라 낯선 분만의 순간, 필요한 정보와 따뜻한 마음을 함께 나눠요.</p></div>''',unsafe_allow_html=True)
page=st.session_state.page

if page=='홈':
    st.markdown('### 안녕하세요, 마음동행이에요 🌷')
    st.write('분만 준비부터 마음 돌봄까지, 필요한 내용을 선택해 시작해 보세요.')
    hero_img=Path(__file__).with_name('family_illustration.png')
    if not hero_img.exists(): hero_img=Path(__file__).with_name('family_illustration.webp')
    if hero_img.exists(): st.image(str(hero_img), caption='산모와 보호자, 아기가 함께하는 따뜻한 출산 여정', use_container_width=True)
    a,b=st.columns(2)
    cards=[('💬','AI 상담','궁금한 점이나 걱정되는 마음을 편하게 질문해요.','AI 상담'),('🌸','분만 과정 알아보기','분만 1기부터 4기까지 단계별로 살펴봐요.','분만 단계 안내'),('🤝','보호자 행동 가이드','보호자가 산모 곁에서 도울 수 있는 일을 확인해요.','보호자 행동 가이드'),('💗','마음 기록하기','지금 느끼는 감정과 생각을 기록해요.','감정 기록')]
    for idx,(emoji,title,desc,target) in enumerate(cards):
        col=a if idx%2==0 else b
        with col:
            st.markdown(f'<div class="soft-card"><h3>{emoji} {title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)
            if st.button(f'{title} 시작하기',key=f'home{idx}',use_container_width=True): st.session_state.page=target; st.rerun()
    st.markdown('<div class="notice">의학적 응급 증상이 있다면 AI 답변을 기다리지 말고 즉시 분만실 또는 담당 의료진에게 연락하세요.</div>',unsafe_allow_html=True)

elif page=='AI 상담':
    st.subheader('마음동행 AI 챗봇과 대화하기')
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
            with st.spinner('마음동행 AI 챗봇이 답변을 준비하고 있어요...'):
                try:
                    quick_answer = get_quick_answer(prompt)
                    answer = EMERGENCY_REPLY if is_emergency(prompt) else (quick_answer if quick_answer else ask_ai(st.session_state.messages[:-1],prompt))
                except Exception as e: answer=f'AI 연결 중 오류가 발생했어요. API 키와 모델명을 확인해 주세요. (오류: {type(e).__name__})'
                st.markdown(answer)
        st.session_state.messages.append({'role':'assistant','content':answer})
    if st.button('대화 초기화'): st.session_state.messages=[{'role':'assistant','content':'안녕하세요. 마음동행 AI 챗봇이에요. 💗 무엇이 가장 궁금하신가요?'}]; st.rerun()

elif page=='분만 단계 안내':
    st.subheader('한눈에 보는 분만 과정')
    st.write('분만은 일반적으로 네 단계로 설명해요. 진행 속도와 통증, 필요한 처치는 산모와 아기의 상태에 따라 다를 수 있어요.')
    st.markdown('<div class="notice">아래 내용은 이해를 돕기 위한 일반 정보예요. 실제 분만 진행과 처치는 담당 의료진의 평가와 병원 지침을 우선해 주세요.</div>',unsafe_allow_html=True)
    stages=[('01','분만 1기 · 개대기','규칙적인 자궁수축으로 자궁경부가 점차 얇아지고 열려 완전 개대에 이르는 시기예요. 진통의 간격·강도는 달라질 수 있어요. 편안한 호흡, 이완, 자세 바꾸기는 의료진이 허용하는 범위에서 시도해요.','의료진은 자궁수축, 자궁경부 변화, 산모의 활력징후와 태아 상태를 확인해요.'),('02','분만 2기 · 만출기','자궁경부가 완전히 열린 뒤 아기가 산도를 통해 태어나는 시기예요. 산모의 상태와 의료진의 안내에 따라 호흡과 힘주기를 조절해요. 스스로 무리하게 힘주기보다 의료진의 지시를 따라요.','산모와 태아의 상태, 분만 진행을 지속적으로 확인하고 필요한 도움을 제공해요.'),('03','분만 3기 · 태반 만출기','아기가 태어난 뒤 태반이 배출되는 시기예요. 산모는 아기를 만난 직후에도 의료진의 관찰과 안내를 받게 돼요.','의료진은 태반 배출 여부와 자궁수축, 출혈 상태를 확인하고 필요한 처치를 해요.'),('04','분만 4기 · 회복기','분만 직후 초기 회복을 관찰하는 시기예요. 산모의 통증, 피로, 오한이나 어지럼 등 불편감을 의료진에게 알려주세요.','자궁수축, 출혈, 활력징후, 통증과 전반적인 회복 상태를 확인해요.')]
    stage_imgs={'01':'stage1.png','02':'stage2.png','03':'stage3.png','04':'stage4.png'}
    for n,title,desc,care in stages:
        st.markdown(f'<div class="soft-card"><span class="stage-no">분만 {n}</span><h3>{title}</h3><p>{desc}</p><p style="margin-top:8px;color:#9b795f"><b>의료진 확인 사항</b> · {care}</p></div>',unsafe_allow_html=True)
        img_path=Path(__file__).with_name('images')/stage_imgs[n]
        if img_path.exists(): st.image(str(img_path), caption=f'{title} 이해를 돕는 개념 그림', use_container_width=True)
    st.markdown('#### 분만 과정 영상·추가 학습 자료')
    st.markdown('**마음동행 분만과정 영상**')
    st.video('https://youtu.be/BOTv21lnSAA?si=cwh29l7Oj2QBDpg7')
    st.markdown('[유튜브에서 분만과정 영상 열기](https://youtu.be/BOTv21lnSAA?si=cwh29l7Oj2QBDpg7)')
    st.markdown('- [건국대학교 모성간호학 1: 분만과 출산 1~3, 분만 중 간호관리 등 강의 영상(KOCW)](https://www.kocw.net/home/search/kemView.do?kemId=1163871)')
    st.markdown('- [질병관리청 국가건강정보포털: 자연분만과정](https://health.kdca.go.kr/healthinfo/biz/health/gnrlzHealthInfo/gnrlzHealthInfo/gnrlzHealthInfoView.do?cntnts_sn=6534)')
    st.caption('영상·자료는 학습용 참고자료입니다. 실제 분만 중에는 담당 의료진의 설명과 병원 지침을 따르세요.')
    st.info('현재 분만 진행 단계와 구체적인 처치는 담당 의료진에게 확인하세요. 출혈 증가, 심한 어지럼·실신, 호흡곤란 등 이상 증상이 있으면 즉시 의료진에게 알려야 해요.')
    with st.expander('분만 전 미리 확인하면 좋은 질문'):
        st.markdown('- 언제 병원 또는 분만실에 연락해야 하나요?\n- 진통이 시작되면 어떤 기준으로 내원하나요?\n- 산모에게 허용되는 자세와 통증 완화 방법은 무엇인가요?\n- 보호자가 분만 중 함께할 수 있는 범위는 어디까지인가요?')

elif page=='위험 증상 및 응급 안내':
    st.subheader('임신 중·분만 전후 위험 증상')
    st.markdown('<div class="notice"><b>위급할 때는 챗봇 답변을 기다리지 마세요.</b> 심한 출혈, 실신, 경련, 호흡곤란, 의식 변화 등은 즉시 119에 전화하세요.</div>',unsafe_allow_html=True)
    red_flags=[('질 출혈','출혈이 있으면 양과 통증 유무에 관계없이 분만실/담당 산부인과에 즉시 연락하세요.'),('양수 누출 의심','물처럼 흐르는 액체가 계속되거나 갑자기 쏟아지면 양막파수 가능성을 확인해야 해요.'),('태동 감소','평소보다 태동이 뚜렷하게 줄거나 느껴지지 않으면 즉시 분만실에 연락하세요. 다음 날까지 기다리지 마세요.'),('심한 두통·시야 변화','지속되는 심한 두통, 번쩍임·흐림 등 시야 변화, 갑작스러운 얼굴·손 부종은 즉시 평가가 필요해요.'),('심한 복통·발열','지속되거나 심해지는 복통, 38℃ 이상의 발열 또는 심한 구토는 의료진에게 바로 알리세요.'),('호흡곤란·가슴 통증·실신·경련','응급상황일 수 있어요. 즉시 119에 전화하고 혼자 이동하거나 직접 운전하지 마세요.'),('한쪽 다리의 심한 부종·통증','한쪽 다리가 갑자기 붓거나 붉고 아프면 즉시 의료진에게 연락하세요.'),('출산 후 위험 신호','출산 후 과다출혈, 심한 두통·시야 변화, 호흡곤란, 가슴 통증, 경련, 실신은 응급 평가가 필요해요.')]
    for title,desc in red_flags:
        st.markdown(f'<div class="soft-card"><h3>⚠️ {title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)
    st.markdown('### 긴급 연락처')
    st.markdown('<div class="soft-card"><h3>🚑 119 응급전화</h3><p>심한 출혈, 호흡곤란, 가슴 통증, 경련, 실신·의식 저하 등 위급할 때 전화하세요.</p><p><b>전화:</b> <a href="tel:119">119 전화 걸기</a></p></div>',unsafe_allow_html=True)
    st.markdown('<div class="soft-card"><h3>🏥 담당 산부인과·분만실</h3><p>출혈, 양수 누출 의심, 태동 감소 등은 다니는 병원 분만실 또는 담당 의료진에게 즉시 연락하세요. 병원별 연락처가 다르므로 진료카드·병원 안내문에 적힌 번호를 저장해 두세요.</p></div>',unsafe_allow_html=True)
    st.warning('응급증상은 전화 상담만으로 판단하지 마세요. 119 또는 의료진의 안내를 따르세요. 이 안내는 일반 교육용이며 개인별 진단을 대신하지 않습니다.')
    st.markdown('#### 산모·보호자가 미리 적어둘 정보')
    st.text_input('다니는 병원 이름',key='hospital_name',placeholder='예: ○○여성병원')
    st.text_input('분만실/당직실 전화번호',key='hospital_phone',placeholder='병원에서 안내받은 번호를 직접 입력하세요')
    st.caption('입력 내용은 현재 앱 세션에서만 보관됩니다. 실제 긴급 연락 전에는 번호가 정확한지 확인하세요.')

elif page=='보호자 행동 가이드':
    st.subheader('보호자 행동 가이드')
    guides={'분만 전 준비':['산모가 궁금해하는 내용을 함께 정리해 진료 때 의료진에게 질문해요.','병원에서 안내한 입원 준비물, 이동 방법, 비상 연락처를 확인해요.','산모가 원하는 지지 방법과 동행 범위를 미리 확인하고 의사를 존중해요. 불안하다는 말을 고치려 하기보다 먼저 들어주세요.','인터넷 정보로 불안을 키우기보다 병원에서 안내받은 정보를 함께 확인해요.'],'분만 1기 · 개대기':['산모가 편안하다고 느끼는 자세와 환경을 의료진이 허용하는 범위에서 도와요.','산모가 원하면 천천히 호흡하도록 함께 맞추고 조용히 격려해요. 손잡기·등 마사지 등은 먼저 동의를 구하고 의료진이 허용하는 범위에서 해요.','통증의 변화, 출혈, 양수처럼 느껴지는 액체 등 산모가 말하는 변화를 의료진에게 전달해요.','산모가 원하지 않는 접촉이나 말은 피하고 무엇이 도움이 되는지 먼저 물어봐요.'],'분만 2기 · 만출기':['의료진의 안내를 산모가 이해할 수 있도록 차분히 함께 들어요.','산모가 원할 때 눈을 맞추고 짧고 긍정적인 말로 격려해요. “지금 잘하고 있어”, “내가 곁에 있어”처럼 산모가 편안해하는 말을 건네요.','임의로 힘주기나 호흡을 지시하지 않고 의료진의 지침을 따라요.','산모의 동의 없이 사진·영상을 촬영하지 않아요.'],'분만 3~4기 · 회복기':['산모의 상태와 의료진 설명을 함께 확인하고 궁금한 점을 메모해요.','출혈 증가, 심한 어지럼·실신, 호흡곤란, 심한 통증 등 이상이 있으면 즉시 의료진에게 알려요.','산모가 물이나 음식 섭취를 해도 되는지는 의료진에게 확인하고 안내에 따라 도와요.','산모가 쉴 수 있도록 방문객과 주변 환경을 조절하고 회복을 지지해요. 아기 돌봄과 연락·준비물 정리를 맡아 산모가 회복에 집중하도록 도와요.']}
    for h,items in guides.items():
        with st.expander(h,expanded=True):
            for item in items: st.markdown(f'- {item}')

elif page=='감정 기록':
    st.subheader('지금 느끼는 마음을 기록해요 💗')
    st.write('기쁜 마음과 걱정이 함께 있어도 괜찮아요. 지금의 감정을 평가하지 말고 있는 그대로 적어보세요.')
    feeling=st.select_slider('현재 마음 상태',options=['편안함','약간 걱정','보통','많이 불안','매우 불안'])
    note=st.text_area('어떤 마음이 드나요?',placeholder='예: 아기가 건강할지 걱정되고 분만이 처음이라 두려워요.')
    if st.button('감정 기록 저장',type='primary'):
        if note.strip(): st.session_state.emotion_entries.append({'time':datetime.now().strftime('%Y-%m-%d %H:%M'),'feeling':feeling,'note':note.strip()}); st.success('마음 기록을 저장했어요. 이야기해 주셔서 고마워요. 💗')
        else: st.warning('기록할 내용을 입력해 주세요.')
    if st.session_state.emotion_entries:
        st.markdown('#### 나의 마음 기록')
        for e in reversed(st.session_state.emotion_entries):
            with st.container(border=True): st.caption(f"{e['time']} · {e['feeling']}"); st.write(e['note'])
    st.caption('기록은 현재 실행 중인 브라우저 세션에만 보관되는 시제품 기능이며, 새로고침·세션 종료 시 사라질 수 있어요. 개인정보나 민감한 의료정보는 입력하지 마세요.')
    st.markdown('#### 마음을 편안하게 하는 활동')
    st.caption('아래 활동은 편안함을 돕기 위한 선택 활동이에요. 분만 중 호흡법과 자세는 산모·태아 상태 및 의료진 안내에 따라 달라질 수 있어요. 어지럽거나 숨이 차거나 통증이 생기면 중단하고 의료진에게 알려주세요.')
    x,y,z=st.columns(3)
    x.markdown('<div class="soft-card"><h3>🌬️ 호흡 이완</h3><p>어깨와 턱의 힘을 풀고, 편안한 속도로 숨을 내쉬며 몸의 긴장을 낮춰요.</p></div>',unsafe_allow_html=True)
    y.markdown('<div class="soft-card"><h3>🎵 태교 음악</h3><p>익숙하고 편안한 음악을 낮은 음량으로 들으며 쉬어가요.</p></div>',unsafe_allow_html=True)
    z.markdown('<div class="soft-card"><h3>📝 감정 기록</h3><p>지금의 감정과 보호자에게 바라는 도움을 솔직하게 적어보세요.</p></div>',unsafe_allow_html=True)
    st.markdown('#### 🌬️ 호흡 연습')
    with st.expander('평상시 마음 안정 호흡 (약 1분)', expanded=True):
        st.markdown('''1. 등과 목을 편안하게 받치고 어깨와 턱의 힘을 풀어요.
2. 코로 편안하게 숨을 들이쉬어요. 일부러 깊게 많이 들이마시지 않아도 돼요.
3. 입술을 가볍게 오므리거나 편하게 열고, 들이쉴 때보다 조금 길게 부드럽게 내쉬어요.
4. 4~5회 정도 반복하되 어지럽거나 답답하면 평소 호흡으로 돌아와요.''')
    with st.expander('진통이 올 때 기억할 점'):
        st.markdown('''- 진통이 시작되면 먼저 몸의 힘을 풀고, 숨을 참기보다 편안하게 내쉬는 데 집중해요.
- 수축 사이에는 평소처럼 자연스럽게 호흡하고 몸을 쉬게 해요.
- 분만 중 호흡과 힘주기는 진행 단계와 산모·아기 상태에 따라 달라져요. 의료진이 안내하는 방법을 우선해요.
- 종이봉투를 대고 호흡하거나, 숨을 오래 참거나, 무리하게 빠르게 호흡하지 마세요.''')
    st.markdown('#### 🧘 근육 이완')
    with st.expander('부드러운 근육 이완 (1~2분)'):
        st.markdown('''1. 편안하게 앉거나 옆으로 누워 몸을 지지해요.
2. 어깨를 귀 쪽으로 아주 살짝 올렸다가 툭 내려놓아요.
3. 손가락을 가볍게 오므렸다가 펴고, 손바닥의 힘을 풀어요.
4. 이마·눈가·턱의 힘을 빼고 혀를 편하게 놓아요.
5. 발목이나 다리는 의료진이 허용하는 편안한 범위에서만 움직여요.

배에 힘을 주거나 통증을 유발하는 동작은 하지 말고, 불편하면 바로 멈춰요.''')
    with st.expander('오감 안정 활동'):
        st.write('눈에 보이는 물건 5개, 들리는 소리 4개, 몸에 닿는 감각 3개를 천천히 알아차려요. 숨을 참거나 깊게 들이마시려고 애쓰지 않아도 돼요.')
    st.markdown('#### 🎵 태교에 좋은 음악 리스트')
    st.caption('아래 재생기는 앱 화면 안에서 바로 들을 수 있어요. 산모가 편안하게 느끼는 곡을 낮은 음량으로 선택해 주세요. 특정 음악이 태아의 지능이나 발달을 높인다고 단정할 수는 없어요.')
    from urllib.parse import quote

    # Wikimedia Commons에 공개된 실제 오디오 파일을 직접 연결합니다.
    # 음악 작품과 녹음의 이용 조건은 각 원본 페이지에서 확인할 수 있습니다.
    music_tracks = [
        {
            'category': '클래식 피아노',
            'title': '드뷔시 – 달빛 (Clair de Lune)',
            'when': '잔잔한 피아노 선율로 휴식할 때',
            'file': 'Clair de lune (Claude Debussy) Suite bergamasque.ogg',
            'source': 'https://commons.wikimedia.org/wiki/File:Clair_de_lune_(Claude_Debussy)_Suite_bergamasque.ogg',
            'license': 'CC BY 3.0 (연주 녹음)',
        },
        {
            'category': '클래식 피아노',
            'title': '모차르트 – 피아노 소나타 16번 C장조 K.545',
            'when': '밝고 친숙한 분위기를 원할 때',
            'file': "Wolfgang Amadeus Mozart - sonata no. 16 in c major, k.545 'sonata facile' - i. allegro.ogg",
            'source': "https://commons.wikimedia.org/wiki/File:Wolfgang_Amadeus_Mozart_-_sonata_no._16_in_c_major,_k.545_'sonata_facile'_-_i._allegro.ogg",
            'license': '퍼블릭 도메인 음원 (Musopen)',
        },
        {
            'category': '현악곡',
            'title': '바흐 – 무반주 첼로 모음곡 1번 프렐류드',
            'when': '차분히 음악에 집중하고 싶을 때',
            'file': 'Bach Cello Suite 1 Prelude (BWV 1007) Played by Chris.ogg',
            'source': 'https://commons.wikimedia.org/wiki/File:Bach_Cello_Suite_1_Prelude_(BWV_1007)_Played_by_Chris.ogg',
            'license': 'CC0 퍼블릭 도메인 기증',
        },
        {
            'category': '실내악',
            'title': '파헬벨 – 캐논 변주곡',
            'when': '부드럽고 반복적인 선율을 듣고 싶을 때',
            'file': 'Canon and Gigue in D.ogg',
            'source': 'https://commons.wikimedia.org/wiki/File:Canon_and_Gigue_in_D.ogg',
            'license': 'CC BY-SA 3.0',
        },
        {
            'category': '자연의 소리',
            'title': '숲속 새소리',
            'when': '음악보다 자연음을 선호할 때',
            'file': 'Birds forest.ogg',
            'source': 'https://commons.wikimedia.org/wiki/File:Birds_forest.ogg',
            'license': '퍼블릭 도메인',
        },
    ]

    for idx, track in enumerate(music_tracks):
        st.markdown(
            f"<div class='soft-card'><b>{track['category']}</b><br>{track['title']}"
            f"<p style='margin-top:5px'>{track['when']}</p></div>",
            unsafe_allow_html=True,
        )
        audio_url = 'https://commons.wikimedia.org/wiki/Special:Redirect/file/' + quote(track['file'], safe='')
        st.audio(audio_url, format='audio/ogg')
        st.caption(f"음원 출처: Wikimedia Commons · {track['license']} · 원본 정보: {track['source']}")

    st.markdown("<div class='soft-card'><b>엄마가 좋아하는 노래</b><br>평소 좋아하고 편안함을 느끼는 노래"
                "<p style='margin-top:5px'>내 기기에 저장된 음악 파일을 선택해 재생할 수 있어요.</p></div>",
                unsafe_allow_html=True)
    favorite_audio = st.file_uploader(
        '좋아하는 음악 파일 선택 (MP3, WAV, OGG)',
        type=['mp3', 'wav', 'ogg'],
        key='favorite_music_upload',
    )
    if favorite_audio is not None:
        st.audio(favorite_audio)
        st.caption(f'선택한 파일: {favorite_audio.name} · 이 파일은 현재 앱 세션에서만 재생됩니다.')

    st.caption('재생하려면 각 플레이어의 ▶ 버튼을 누르세요. 인터넷 연결이 필요하며, 학교·병원 네트워크에서 외부 음원 접속이 차단되면 재생되지 않을 수 있어요.')
    st.caption('음량은 대화가 가능한 정도로 낮게 유지하고, 이어폰 사용 시 주변 의료진의 안내를 들을 수 있게 해주세요.')
    with st.expander('🤝 보호자와 마음 나누기'):
        st.write('“지금 가장 걱정되는 건 ___이고, 내가 바라는 도움은 ___이야.”라는 문장으로 필요한 지원을 말해보세요. 보호자는 해결책을 서두르기보다 먼저 듣고 산모가 원하는 도움을 물어봐 주세요.')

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
st.markdown('<p class="small-muted">마음동행 AI 챗봇은 고령 초산모와 보호자를 위한 교육·서비스 시연용 프로토타입입니다. 제공 정보는 일반적인 참고 내용이며, 개인별 진단·치료·응급 평가를 대신하지 않습니다. 임상 적용 전 산부인과 전문의와 간호사의 내용 검토 및 사용성·안전성 검증이 필요합니다.</p>',unsafe_allow_html=True)