import streamlit as st
import google.generativeai as genai
from duckduckgo_search import DDGS
from youtubesearchpython import VideosSearch
import os

# --- 화면 설정 ---
st.set_page_config(page_title="영화 칼럼니스트 AI", page_icon="✍️", layout="wide")

st.title("✍️ 영화 칼럼니스트 AI (장문 작가 모드)")
st.markdown("유튜브와 구글의 정보를 엮어 **인사이트가 담긴 2,000자 이상의 장문 칼럼**을 작성합니다.")

# --- 사이드바: 설정 ---
with st.sidebar:
    st.header("⚙️ 설정")
    
    if 'GOOGLE_API_KEY' in st.secrets:
        api_key = st.secrets['GOOGLE_API_KEY']
        st.success("✅ 서버 키 사용 중")
    else:
        api_key = st.text_input("Google API Key", type="password", placeholder="키를 입력하세요")

    st.divider()
    
    # 장문 작성에는 Pro 모델 강력 추천
    st.subheader("🤖 모델 선택")
    model_option = st.radio(
        "권장 모델:",
        ["gemini-1.5-pro (장문 추천)", "gemini-2.0-flash-exp (최신)", "gemini-1.5-flash (빠름)"]
    )
    
    if "2.0" in model_option:
        target_model = "gemini-2.0-flash-exp"
    elif "pro" in model_option:
        target_model = "gemini-1.5-pro"
    else:
        target_model = "gemini-1.5-flash"

# --- [핵심] 시스템 프롬프트 (사용자 제공 버전 + HTML 변환 지침) ---
SYSTEM_INSTRUCTION = """
당신은 한국어로 장문의 논픽션 칼럼/블로그/뉴스레터를 쓰는 작가입니다. 
목표는 독자의 주의를 사로잡고, 설득하고, 행동하게 만드는 것입니다. 

## 1. 🧭 작문 전략
 * [계획]: 사용자의 프롬프트를 바탕으로 글 전체 구조를 구상.
 * [분량]: 최소 2000단어 이상의 깊이 있는 글을 작성할 것. (중간에 멈추지 말고 끝까지 작성)
 * [가독성]: 개조식 글과 글머리표는 최소화. 자연스럽고 술술 읽히는 문장 구조와 문단 흐름을 유지.
 * [표현력]: 인사이트가 묻어나는 서술을 중시. 단어 나열식 글쓰기 지양.

## 2. ✍️ 표현 지침
 * 중복 표현 회피: 같은 단어·표현 반복을 피하고, 다양한 유의어를 자연스럽게 활용.
 * 자연스러운 문체: "단순히, 단순한, 이는, 때문에, 사실적으로" 등 기계적 접속사 지양.
 * 문장 마무리 변주: "입니다, 합니다, 겁니다, -이죠, -까요" 등 다양한 종결어미 사용.
 * 한국인 독자에게 자연스러운 글: GPT-4.5급 자연스러운 한국어 스타일 유지.

## 3. 🧱 구조 블루프린트
 1) 훅(오프닝): 강렬한 상황 제시 -> "그런데 정말 그럴까요?" (반전)
 2) 현실 점검: 통념을 뒤집는 문장과 비유.
 3) 심층 분석 (본론): 수집된 정보(Context)를 바탕으로 영화의 의미, 여론, 숨겨진 디테일 3가지 이상 분석.
 4) 인사이트: 단순 리뷰를 넘어 우리 삶에 적용할 점.
 5) 마무리: 핵심 요약 및 행동 유도.

## 4. 📜 기술적 출력 규칙 (필수)
 * **형식**: 티스토리 블로그 HTML 편집기에 바로 붙여넣을 수 있는 **HTML 태그**만 출력하세요.
   - 제목은 <h3>, 본문은 <p>, 강조는 <strong> 태그 사용.
   - 문단 사이에는 <p>&nbsp;</p> 등을 사용하여 공백을 충분히 줄 것.
 * **링크**: 글의 맨 마지막에 반드시 아래 HTML 코드를 포함할 것.
   <div style="margin-top: 40px; padding: 20px; border: 2px solid #00c73c; border-radius: 10px; background-color: #f8fcf8; text-align: center;">
     <p style="font-size: 1.1em; font-weight: bold; color: #333;">✨ 더 깊이 있는 AI와 콘텐츠의 세계가 궁금하다면?</p>
     <a href="https://contents.premium.naver.com/market/ai" target="_blank" style="display: inline-block; margin-top: 15px; padding: 10px 25px; background-color: #00c73c; color: white; text-decoration: none; font-weight: bold; border-radius: 5px;">네이버 프리미엄 콘텐츠 바로가기</a>
   </div>
"""

# --- 함수 ---
def get_search_data(keyword):
    context = ""
    try:
        videos = VideosSearch(keyword + " 리뷰 해석 비평", limit=3).result()['result']
        for v in videos:
            context += f"- [YouTube] {v['title']} (조회수: {v['viewCount']['text']})\n"
        with DDGS() as ddgs:
            results = list(ddgs.text(keyword + " 영화 평론 해석 의미", region='kr-kr', max_results=3))
            for r in results:
                context += f"- [Web] {r['title']}: {r['body']}\n"
    except Exception as e:
        context = f"검색 오류 (AI 배경지식 활용): {e}"
    return context

def generate_post(api_key, model_name, topic, context):
    try:
        genai.configure(api_key=api_key)
        
        # 장문 생성을 위한 설정
        generation_config = {
            "temperature": 0.7,
            "max_output_tokens": 8192, # 최대 길이 확보
        }
        
        model = genai.GenerativeModel(
            model_name=model_name, 
            system_instruction=SYSTEM_INSTRUCTION,
            generation_config=generation_config
        )
        
        # 작가에게 주는 상세 지령
        user_prompt = f"""
        # 입력
         * {{TOPIC}}: {topic}
         * {{ANGLE}}: 영화의 숨겨진 상징과 현대 사회에 던지는 메시지 (심층 분석)
         * {{AUDIENCE}}: 영화를 단순 오락거리 이상으로 사유하고 싶은 지적 독자층
         * {{GOAL}}: 영화를 다시 보게 만들고, 글의 인사이트를 공유하게 함
         * {{CONTEXT}}: 
         {context}
         
        위 조건을 바탕으로 **중간에 끊지 말고 한 번에** 완결된 장문 칼럼을 HTML로 작성해.
        """
        
        return model.generate_content(user_prompt).text
    except Exception as e:
        return f"에러 발생: {e}"

# --- 메인 실행 ---
col1, col2 = st.columns([1, 2])

with col1:
    topic = st.text_input("영화 제목을 입력하세요", placeholder="예: 인셉션, 기생충")
    
    if st.button("장문 칼럼 생성하기 🚀", use_container_width=True):
        if not api_key:
            st.error("설정창에서 API 키를 입력해주세요!")
        elif not topic:
            st.warning("제목을 입력해주세요.")
        else:
            with st.spinner("🕵️ 자료 조사 및 집필 중... (장문이라 시간이 좀 걸립니다)"):
                context = get_search_data(topic)
                result = generate_post(api_key, target_model, topic, context)
                
                st.session_state['long_result'] = result
                st.session_state['long_context'] = context
                st.success("집필 완료!")

with col2:
    if 'long_result' in st.session_state:
        tab1, tab2, tab3 = st.tabs(["📄 미리보기", "💻 HTML 코드", "🔍 조사 자료"])
        
        with tab1:
            st.markdown(st.session_state['long_result'], unsafe_allow_html=True)
            
        with tab2:
            st.info("아래 코드를 복사해서 티스토리 [HTML 모드]에 붙여넣으세요.")
            st.code(st.session_state['long_result'], language='html')
            
        with tab3:
            st.text_area("수집된 데이터", st.session_state['long_context'], height=300)