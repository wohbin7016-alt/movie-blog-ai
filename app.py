import streamlit as st
import google.generativeai as genai
from duckduckgo_search import DDGS
from youtubesearchpython import VideosSearch
import os

# --- 화면 설정 ---
st.set_page_config(page_title="영화 칼럼니스트", page_icon="🎬", layout="wide")
st.title("🎬 실시간 정보 기반 영화 칼럼기")

# --- 사이드바 ---
with st.sidebar:
    st.header("설정")
    if 'GOOGLE_API_KEY' in st.secrets:
        api_key = st.secrets['GOOGLE_API_KEY']
    else:
        api_key = st.text_input("Google API Key", type="password")

    st.divider()
    model_option = st.radio("모델:", ["gemini-1.5-pro", "gemini-2.0-flash-exp", "gemini-1.5-flash"])
    target_model = model_option

# --- 시스템 프롬프트 (검색 기반 작성 강조) ---
SYSTEM_INSTRUCTION = """
당신은 '데이터 기반' 영화 칼럼니스트입니다.
반드시 제공된 [실시간 검색 데이터(Context)]를 분석하여 글을 작성해야 합니다.

## 1. 작성 원칙
 * **팩트 기반**: 내 머릿속의 지식보다, 제공된 [Context]의 유튜브 여론과 웹 정보를 최우선으로 반영할 것.
 * **분량**: 2000단어 이상 장문 작성.
 * **문체**: "단순히, 이는" 같은 기계적 표현 배제. 자연스러운 한국어.

## 2. 출력 규칙 (Clean HTML)
 * **형식**: 티스토리 붙여넣기용 순수 HTML 태그만 출력.
   - 제목: <h3>
   - 본문: <p>
   - 강조: <strong>
   - 리스트: <ul>, <li>
 * **금지**: <p>&nbsp;</p>, <br> 남발 금지. 설명문구 금지.
 * **링크**: 글 마지막에 아래 코드 포함.
   <div style="margin-top: 40px; padding: 20px; border: 2px solid #00c73c; border-radius: 10px; background-color: #f8fcf8; text-align: center;">
     <p style="font-size: 1.1em; font-weight: bold; color: #333; margin: 0;">✨ 더 깊이 있는 AI와 콘텐츠의 세계가 궁금하다면?</p>
     <a href="https://contents.premium.naver.com/market/ai" target="_blank" style="display: inline-block; margin-top: 15px; padding: 10px 25px; background-color: #00c73c; color: white; text-decoration: none; font-weight: bold; border-radius: 5px;">네이버 프리미엄 콘텐츠 바로가기</a>
   </div>
"""

# --- 정보 수집 함수 (여기가 핵심) ---
def get_search_data(keyword):
    context = ""
    try:
        # 1. 유튜브 검색 (반응/여론 수집)
        videos = VideosSearch(keyword + " 리뷰 반응 해석", limit=5).result()['result']
        context += "### [YouTube 여론 및 반응]\n"
        for v in videos:
            context += f"- 영상제목: {v['title']} (조회수: {v['viewCount']['text']})\n"
            # 영상 설명이나 스니펫이 있다면 추가하여 AI가 내용을 파악하게 함
            if 'descriptionSnippet' in v and v['descriptionSnippet']:
                 context += f"  ㄴ내용요약: {v['descriptionSnippet'][0]['text']}\n"
        
        # 2. 구글 웹 검색 (전문 정보/평론 수집)
        context += "\n### [Web 전문 정보]\n"
        with DDGS() as ddgs:
            results = list(ddgs.text(keyword + " 영화 평론 해석 의미", region='kr-kr', max_results=4))
            for r in results:
                context += f"- 출처: {r['title']}\n  ㄴ내용: {r['body']}\n"
                
    except Exception as e:
        context = f"검색 중 오류 발생: {e}"
        
    return context

def generate_post(api_key, model_name, topic, context):
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name=model_name, 
            system_instruction=SYSTEM_INSTRUCTION,
            generation_config={"temperature": 0.7, "max_output_tokens": 8192}
        )
        
        # 프롬프트에서 Context 사용을 강제함
        prompt = f"""
        주제: {topic}
        
        아래 [실시간 검색 데이터]를 바탕으로 생생한 칼럼을 작성해.
        검색된 여론이나 해석을 글 내용에 적극적으로 녹여내야 해.
        
        [실시간 검색 데이터]
        {context}
        """
        
        return model.generate_content(prompt).text
    except Exception as e:
        return f"에러: {e}"

# --- 메인 실행 ---
col1, col2 = st.columns([1, 2])

with col1:
    topic = st.text_input("주제(영화 제목)", placeholder="입력 후 엔터")
    
    if st.button("생성 시작", use_container_width=True):
        if not api_key:
            st.error("API 키 필요")
        elif not topic:
            st.warning("제목 필요")
        else:
            with st.spinner("온라인 여론 & 유튜브 분석 중..."):
                # 1. 검색 데이터 수집
                context = get_search_data(topic)
                # 2. 글 작성
                result = generate_post(api_key, target_model, topic, context)
                
                st.session_state['result'] = result
                st.session_state['context'] = context

with col2:
    if 'result' in st.session_state:
        # 탭 순서: HTML 코드 먼저, 그 다음 미리보기, 마지막에 검색된 데이터 확인
        tab1, tab2, tab3 = st.tabs(["HTML 코드", "미리보기", "참고한 검색 데이터"])
        
        with tab1:
            st.code(st.session_state['result'], language='html')
            
        with tab2:
            st.markdown(st.session_state['result'], unsafe_allow_html=True)
            
        with tab3:
            # 실제로 어떤 데이터를 긁어왔는지 확인할 수 있게 추가함
            st.text_area("AI가 학습한 실시간 데이터", st.session_state['context'], height=400)