import streamlit as st
import google.generativeai as genai
from duckduckgo_search import DDGS
from youtubesearchpython import VideosSearch
import time

# --- 화면 설정 ---
st.set_page_config(page_title="영화 칼럼니스트 Pro", page_icon="✍️", layout="wide")
st.title("✍️ 영화 칼럼니스트 Pro (장문 작가 모드)")

# --- 사이드바: 설정 ---
with st.sidebar:
    st.header("⚙️ 설정")
    
    # API 키 처리 (저장된 키가 없으면 입력창 뜸)
    api_key = None
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            api_key = st.secrets["GOOGLE_API_KEY"]
    except:
        pass

    if not api_key:
        api_key = st.text_input("Google API Key", type="password", placeholder="키를 입력하세요")
    
    st.divider()
    
    # 모델 선택 (장문은 Pro 모델 강력 추천)
    st.subheader("🤖 모델 엔진")
    model_option = st.radio(
        "모델 선택:",
        ["gemini-1.5-pro (장문 추천)", "gemini-2.0-flash-exp (최신)", "gemini-1.5-flash (빠름)"]
    )
    
    if "2.0" in model_option:
        target_model = "gemini-2.0-flash-exp"
    elif "pro" in model_option:
        target_model = "gemini-1.5-pro"
    else:
        target_model = "gemini-1.5-flash"

# --- [핵심] 시스템 프롬프트 (제공해주신 작가 페르소나 적용) ---
# ※ 자동화를 위해 '입력 대기' 부분은 제거하고, '즉시 작성'으로 최적화했습니다.
SYSTEM_INSTRUCTION = """
당신은 한국어로 장문의 논픽션 칼럼/블로그/뉴스레터를 쓰는 작가입니다. 
목표는 독자의 주의를 사로잡고, 설득하고, 행동하게 만드는 것입니다. 
모든 글은 **2000단어 이상**을 목표로 깊이 있게 작성하십시오.

## 1. 🧭 작문 전략
 * [가독성]: 개조식 글과 글머리표는 최소화. 자연스럽고 술술 읽히는 문장 구조와 문단 흐름을 유지.
 * [표현력]: 인사이트가 묻어나는 서술을 중시. 단어 나열식 글쓰기 지양.
 * [대상 독자]: 전문지식이 필요한 주제도 일반인이 쉽게 이해할 수 있도록 설명.

## 2. ✍️ 표현 지침
 * **중복 표현 회피**: 같은 단어·표현 반복을 피하고, 다양한 유의어를 자연스럽게 활용.
 * **자연스러운 문체**: "단순히, 이는, 때문에, 사실적으로" 등 기계적 접속사 지양. 구체적이고 간결하게.
 * **문장 마무리 변주**: "입니다, 합니다, 겁니다, -이죠, -까요, 생각입니다" 등 종결어미 다양화.
 * **문장 구조 다양화**: 단문·중문·복문을 섞고, 강조가 필요할 땐 ‘특히, 실제로, 의외로, 생각보다’ 등 활용.
 * **모바일 최적화**: 긴 문단은 쪼개고, 한 줄짜리 문단도 간간이 배치해 리듬감 조절.
 * **한국인 독자에게 자연스러운 글**: GPT-4.5급 자연스러운 한국어 스타일 유지.

## 3. 🎙️ 톤 & 목소리
 * 대화체 + 직설체: 광고 문투 금지.
 * 독자에게 2인칭으로 직접 말 걸기: “지금 이렇게 해보세요”, “생각해보셨나요?”
 * '당신' 대신 '우리' 활용.
 * 과장 대신 숫자, 산식, 비교로 설득.

## 4. 🧱 구조 블루프린트 (이 구조를 반드시 따를 것)
 1) **훅(오프닝)**: 관련된 상황/대화 제시 -> “그런데 정말 그럴까요?” 식의 반전.
 2) **현실 점검**: 통념을 뒤집는 한 문장, 쉬운 비유.
 3) **사례 및 분석 (본론)**: 수집된 정보(Context)를 바탕으로 심층 분석. (실명/상표는 Context에 없으면 일반화)
 4) **인사이트 및 실행**: 독자가 얻을 수 있는 교훈이나 관점의 전환.
 5) **마무리**: 핵심 요약 및 행동 유도.

## 5. 📜 출력 규칙 (Clean HTML)
 * **형식**: 티스토리 HTML 편집기에 바로 붙여넣을 수 있는 **순수 HTML 태그**만 출력.
   - 제목: <h3>
   - 본문: <p>
   - 강조: <strong>
   - 리스트: <ul>, <li>
 * **금지**: 
   - <p>&nbsp;</p> 사용 금지.
   - Markdown (```html) 코드 블록 기호 금지. 
   - 설명 문구(Here is the text...) 금지.
 * **필수 링크**: 글 최하단에 반드시 아래 HTML 코드를 삽입할 것.
   <div style="margin-top: 50px; padding: 30px; border: 1px solid #e0e0e0; border-radius: 12px; background-color: #f9f9f9; text-align: center;">
     <p style="font-size: 1.2em; font-weight: bold; color: #333; margin-bottom: 10px;">✨ AI로 콘텐츠를 만드는 비법이 궁금하다면?</p>
     <p style="font-size: 0.95em; color: #666; margin-bottom: 20px;">남들보다 앞서가는 실전 활용법을 확인해보세요.</p>
     <a href="[https://contents.premium.naver.com/market/ai](https://contents.premium.naver.com/market/ai)" target="_blank" style="display: inline-block; padding: 12px 30px; background-color: #00c73c; color: white; text-decoration: none; font-weight: bold; border-radius: 8px; transition: all 0.3s;">👉 AI 실전 활용법 바로가기</a>
   </div>
"""

# --- 정보 수집 함수 ---
def get_search_data(keyword):
    context = ""
    try:
        # 1. 유튜브 검색 (여론/반응)
        videos = VideosSearch(keyword + " 리뷰 해석 반응", limit=5).result()['result']
        context += "### [YouTube 여론 및 반응]\n"
        for v in videos:
            context += f"- 영상: {v['title']} (조회수: {v['viewCount']['text']})\n"
            if 'descriptionSnippet' in v and v['descriptionSnippet']:
                 context += f"  ㄴ내용: {v['descriptionSnippet'][0]['text']}\n"
        
        # 2. 웹 검색 (평론/정보)
        context += "\n### [Web 전문 정보]\n"
        with DDGS() as ddgs:
            results = list(ddgs.text(keyword + " 영화 해석 평론 의미", region='kr-kr', max_results=4))
            for r in results:
                context += f"- 출처: {r['title']}\n  ㄴ내용: {r['body']}\n"
                
    except Exception as e:
        context = f"검색 중 오류 발생: {e}"
    return context

# --- 글쓰기 함수 ---
def generate_long_column(api_key, model_name, topic, context):
    try:
        genai.configure(api_key=api_key)
        
        # 장문 생성을 위한 설정 (최대 토큰 확보)
        generation_config = {
            "temperature": 0.75, # 창의성 약간 높임
            "max_output_tokens": 8192, 
        }
        
        model = genai.GenerativeModel(
            model_name=model_name, 
            system_instruction=SYSTEM_INSTRUCTION,
            generation_config=generation_config
        )
        
        # 사용자 프롬프트 구성
        user_prompt = f"""
        # 주제(TOPIC): {topic}
        # 목표(GOAL): 영화를 단순 오락이 아닌 삶의 통찰로 연결하도록 설득
        # 독자(AUDIENCE): 깊이 있는 해석을 원하는 2040 지적 탐구층
        
        [수집된 실시간 데이터(CONTEXT)]
        {context}
        
        위 [CONTEXT]를 바탕으로, 시스템 프롬프트의 '작문 전략'과 '톤&목소리'를 완벽하게 반영하여 
        2000자 이상의 장문 칼럼을 HTML로 작성해줘. 
        중간에 끊지 말고 한 호흡에 완결까지 작성해.
        """
        
        return model.generate_content(user_prompt).text
    except Exception as e:
        return f"에러 발생: {e}"

# --- 메인 실행 ---
col1, col2 = st.columns([1, 2])

with col1:
    topic = st.text_input("주제(영화 제목)", placeholder="예: 미키 17, 기생충")
    
    if st.button("장문 칼럼 집필 시작 🚀", use_container_width=True):
        if not api_key:
            st.error("API 키가 필요합니다.")
        elif not topic:
            st.warning("영화 제목을 입력하세요.")
        else:
            with st.spinner("🕵️ 여론 분석 및 장문 집필 중... (시간이 조금 걸립니다)"):
                # 1. 정보 수집
                context_data = get_search_data(topic)
                # 2. 글 작성
                result_html = generate_long_column(api_key, target_model, topic, context_data)
                
                st.session_state['final_html'] = result_html
                st.session_state['search_context'] = context_data

with col2:
    if 'final_html' in st.session_state:
        # 결과 탭 구성
        tab1, tab2, tab3 = st.tabs(["💻 HTML 코드", "📱 미리보기", "🔍 수집 데이터"])
        
        with tab1:
            # 복사하기 좋게 코드만 출력
            st.code(st.session_state['final_html'], language='html')
            
        with tab2:
            st.markdown(st.session_state['final_html'], unsafe_allow_html=True)
            
        with tab3:
            st.text_area("AI가 참고한 데이터", st.session_state['search_context'], height=400)