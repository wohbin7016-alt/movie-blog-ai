import streamlit as st
import google.generativeai as genai
from duckduckgo_search import DDGS
from youtubesearchpython import VideosSearch
import os

# --- 화면 설정 ---
st.set_page_config(page_title="영화 블로그 AI", page_icon="🎬", layout="wide")

st.title("🎬 영화 블로그 AI 작가")
st.markdown("핸드폰에서도, 컴퓨터에서도! **영화 제목**만 입력하면 블로그 글이 완성됩니다.")

# --- 사이드바: 설정 ---
with st.sidebar:
    st.header("⚙️ 설정")
    
    # 1. API 키 관리 (비밀 관리)
    # Streamlit Secrets에 키가 있으면 자동으로 불러오고, 없으면 입력창을 띄움
    if 'GOOGLE_API_KEY' in st.secrets:
        api_key = st.secrets['GOOGLE_API_KEY']
        st.success("✅ 서버에 저장된 키를 사용합니다.")
    else:
        api_key = st.text_input("Google API Key", type="password", placeholder="키를 입력하세요")
        st.caption("매번 입력하기 귀찮다면 배포 후 'Secrets'에 저장하세요.")

    st.divider()
    
    # 2. 모델 선택
    st.subheader("🤖 모델 버전")
    model_option = st.radio(
        "사용할 모델:",
        ["gemini-2.0-flash-exp (최신)", "gemini-1.5-pro (고품질)", "직접 입력"]
    )
    
    if "직접 입력" in model_option:
        target_model = st.text_input("모델명 입력", value="gemini-2.5-pro")
    elif "2.0" in model_option:
        target_model = "gemini-2.0-flash-exp"
    else:
        target_model = "gemini-1.5-pro"

# --- 시스템 프롬프트 ---
SYSTEM_INSTRUCTION = """
당신은 영화 전문 블로거입니다. 
주제와 정보를 바탕으로 티스토리 HTML 포스팅을 작성하세요.
형식: <h3>제목</h3>, <p>본문</p>, <ul><li>리스트</li></ul> 태그 사용.
마지막에 네이버 프리미엄 콘텐츠 링크(https://contents.premium.naver.com/market/ai)를 예쁘게 삽입하세요.
"""

# --- 함수 ---
def get_search_data(keyword):
    context = ""
    try:
        videos = VideosSearch(keyword + " 리뷰 해석", limit=3).result()['result']
        for v in videos:
            context += f"- [YouTube] {v['title']} (View: {v['viewCount']['text']})\n"
        with DDGS() as ddgs:
            results = list(ddgs.text(keyword + " 해석 평가", region='kr-kr', max_results=3))
            for r in results:
                context += f"- [Web] {r['title']}: {r['body']}\n"
    except Exception as e:
        context = f"검색 오류 (AI 지식 활용): {e}"
    return context

def generate_post(api_key, model, topic, context):
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name=model, system_instruction=SYSTEM_INSTRUCTION)
        prompt = f"주제: {topic}\n[정보]\n{context}\n위 정보를 바탕으로 티스토리 HTML 본문을 작성해."
        return model.generate_content(prompt).text
    except Exception as e:
        return f"에러 발생: {e}"

# --- 메인 실행 ---
topic = st.text_input("영화 제목을 입력하세요", placeholder="예: 미키 17")

if st.button("글 생성하기 🚀", use_container_width=True):
    if not api_key:
        st.error("설정창(왼쪽 상단 >)에서 API 키를 입력해주세요!")
    elif not topic:
        st.warning("제목을 입력해주세요.")
    else:
        with st.spinner("🕵️ 정보를 찾고 글을 쓰는 중..."):
            context = get_search_data(topic)
            result = generate_post(api_key, target_model, topic, context)
            
            st.session_state['result'] = result
            st.success("완료!")

if 'result' in st.session_state:
    tab1, tab2 = st.tabs(["미리보기", "HTML 코드"])
    with tab1:
        st.markdown(st.session_state['result'], unsafe_allow_html=True)
    with tab2:
        st.code(st.session_state['result'], language='html')