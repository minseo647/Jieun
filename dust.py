#streamlit run "C:\Users\권민서\OneDrive\바탕 화면\Jieun\dust.py"
import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import json
import openai
from datetime import datetime
import base64
import os
from dotenv import load_dotenv

# .env 파일에서 환경 변수 로드
load_dotenv()

# 페이지 설정
st.set_page_config(
    page_title="동네 미세먼지 지도",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS 스타일 설정
def apply_custom_css():
    st.markdown("""
    <style>
    .stApp {
        background-image: url('background1.png');
        background-size: cover;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }
    
    .main-title {
        color: #0000FF;
        text-align: center;
        font-size: 80px;
        font-weight: bold;
        margin-top: 100px;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .sub-title {
        color: #0000FF;
        text-align: center;
        font-size: 40px;
        margin-bottom: 80px;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .center-button {
        display: flex;
        justify-content: center;
        margin-top: 50px;
    }
    
    .screen2-bg {
        background-image: url('background2.png');
        background-size: cover;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }
    
    .map-container {
        width: 100%;
        height: 600px;
        margin: 20px 0;
    }
    
    .advice-button {
        position: absolute;
        top: 10px;
        right: 10px;
        z-index: 1000;
    }
    
    .advice-content {
        background: rgba(255, 255, 255, 0.9);
        padding: 20px;
        border-radius: 10px;
        margin: 20px;
        color: #0000FF;
    }
    
    .dust-info {
        background: rgba(255, 255, 255, 0.8);
        padding: 15px;
        border-radius: 10px;
        margin: 10px;
        color: #0000FF;
        text-align: center;
    }
    
    .api-key-container {
        background: rgba(255, 255, 255, 0.9);
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
        border-left: 5px solid #0000FF;
    }
    </style>
    """, unsafe_allow_html=True)

# OpenAI API 키 확인 및 설정
def check_openai_api():
    # .env 파일에서 API 키 확인
    env_api_key = os.getenv('OPENAI_API_KEY')
    
    # 세션 상태 초기화
    if 'openai_api_key' not in st.session_state:
        st.session_state.openai_api_key = ""
    
    # .env에서 API 키를 찾았고, 세션에 저장되지 않은 경우
    if env_api_key and not st.session_state.openai_api_key:
        st.session_state.openai_api_key = env_api_key
        st.session_state.api_key_source = "env"
    elif st.session_state.openai_api_key and 'api_key_source' not in st.session_state:
        st.session_state.api_key_source = "manual"
    
    # API 키가 설정된 경우
    if st.session_state.openai_api_key:
        if st.session_state.get('api_key_source') == 'env':
            st.markdown("""
            <div class="api-key-container">
                <h4 style="color: #0000FF; margin-bottom: 10px;">✅ 이미 설정된 API키가 인식되었습니다!</h4>
                <p style="color: #666; margin-bottom: 15px;">
                .env 파일에서 OpenAI API 키를 자동으로 불러왔습니다.<br>
                AI 맞춤형 외출 주의사항을 바로 이용하실 수 있습니다! 🤖
                </p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="api-key-container">
                <h4 style="color: #0000FF; margin-bottom: 10px;">✅ API키가 설정되어 있습니다!</h4>
                <p style="color: #666; margin-bottom: 15px;">
                수동으로 입력하신 OpenAI API 키가 설정되어 있습니다.<br>
                AI 맞춤형 외출 주의사항을 이용하실 수 있습니다! 🤖
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        # API 키 변경 옵션 (접혀있는 상태)
        with st.expander("🔧 API 키 변경하기"):
            st.write("다른 API 키로 변경하시려면 아래에 입력해주세요:")
            new_api_key = st.text_input(
                "새로운 OpenAI API 키:",
                type="password",
                placeholder="sk-proj-...",
                key="new_api_key_input"
            )
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("API 키 변경", key="change_api_key"):
                    if new_api_key.startswith('sk-'):
                        st.session_state.openai_api_key = new_api_key
                        st.session_state.api_key_source = "manual"
                        st.success("✅ API 키가 변경되었습니다!")
                        st.rerun()
                    else:
                        st.error("❌ 올바른 API 키 형식이 아닙니다. (sk-로 시작해야 합니다)")
            
            with col2:
                if st.button("기본 키로 복원", key="restore_env_key"):
                    if env_api_key:
                        st.session_state.openai_api_key = env_api_key
                        st.session_state.api_key_source = "env"
                        st.success("✅ .env 파일의 API 키로 복원되었습니다!")
                        st.rerun()
                    else:
                        st.error("❌ .env 파일에 API 키가 없습니다.")
        
        return True
    
    # API 키가 없는 경우 - 수동 입력 요구
    else:
        st.markdown("""
        <div class="api-key-container">
            <h4 style="color: #0000FF; margin-bottom: 15px;">🔑 OpenAI API 키가 필요합니다</h4>
            <p style="color: #666; margin-bottom: 15px;">
            AI 맞춤형 외출 주의사항을 제공받으려면 OpenAI API 키를 입력해주세요.<br>
            API 키는 <a href="https://platform.openai.com/api-keys" target="_blank">OpenAI 플랫폼</a>에서 발급받을 수 있습니다.
            </p>
            <p style="color: #888; font-size: 14px;">
            💡 <strong>팁:</strong> 프로젝트 폴더에 .env 파일을 만들고 <code>OPENAI_API_KEY=your_api_key</code>로 저장하면 자동으로 인식됩니다.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        api_key = st.text_input(
            "OpenAI API 키를 입력하세요:",
            type="password",
            placeholder="sk-proj-...",
            key="manual_api_key_input"
        )
        
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            if st.button("API 키 설정", use_container_width=True):
                if api_key.startswith('sk-'):
                    st.session_state.openai_api_key = api_key
                    st.session_state.api_key_source = "manual"
                    st.success("✅ API 키가 설정되었습니다!")
                    st.rerun()
                else:
                    st.error("❌ 올바른 OpenAI API 키 형식이 아닙니다. (sk-로 시작해야 합니다)")
        
        return False

# 미세먼지 데이터 모의 생성 (실제로는 공공데이터 API 사용)
def get_dust_data(region):
    # 실제 환경에서는 공공데이터포털의 대기오염정보 API를 사용
    mock_data = {
        "서울": [
            {"name": "강남구", "lat": 37.4979, "lon": 127.0276, "pm10": 45, "pm25": 28},
            {"name": "종로구", "lat": 37.5735, "lon": 126.9788, "pm10": 52, "pm25": 35},
            {"name": "마포구", "lat": 37.5663, "lon": 126.9019, "pm10": 38, "pm25": 22},
            {"name": "송파구", "lat": 37.5145, "lon": 127.1059, "pm10": 41, "pm25": 26}
        ],
        "부산": [
            {"name": "해운대구", "lat": 35.1631, "lon": 129.1635, "pm10": 35, "pm25": 18},
            {"name": "중구", "lat": 35.1040, "lon": 129.0324, "pm10": 42, "pm25": 25},
            {"name": "사하구", "lat": 35.1045, "lon": 128.9743, "pm10": 48, "pm25": 31},
            {"name": "동래구", "lat": 35.2048, "lon": 129.0837, "pm10": 39, "pm25": 23}
        ],
        "대구": [
            {"name": "중구", "lat": 35.8715, "lon": 128.6015, "pm10": 44, "pm25": 29},
            {"name": "수성구", "lat": 35.8581, "lon": 128.6302, "pm10": 36, "pm25": 21},
            {"name": "달서구", "lat": 35.8327, "lon": 128.5326, "pm10": 51, "pm25": 34},
            {"name": "북구", "lat": 35.8858, "lon": 128.5829, "pm10": 43, "pm25": 27}
        ]
    }
    return mock_data.get(region, [])

# 미세먼지 등급 판정
def get_dust_grade(pm10, pm25):
    if pm10 <= 30 and pm25 <= 15:
        return "좋음", "😊"
    elif pm10 <= 80 and pm25 <= 35:
        return "보통", "😐"
    elif pm10 <= 150 and pm25 <= 75:
        return "나쁨", "😷"
    else:
        return "매우나쁨", "😨"

# Folium 지도 생성
def create_dust_map(region_data, center_lat, center_lon):
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=11,
        tiles='OpenStreetMap'
    )
    
    for location in region_data:
        grade, emoji = get_dust_grade(location['pm10'], location['pm25'])
        
        popup_html = f"""
        <div style="width: 200px; text-align: center;">
            <h4 style="color: #0000FF;">{location['name']}</h4>
            <p><strong>미세먼지(PM10):</strong> {location['pm10']}㎍/㎥</p>
            <p><strong>초미세먼지(PM2.5):</strong> {location['pm25']}㎍/㎥</p>
            <p style="font-size: 20px;">{grade} {emoji}</p>
        </div>
        """
        
        folium.Marker(
            location=[location['lat'], location['lon']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{location['name']}: {grade} {emoji}",
            icon=folium.Icon(
                color='green' if grade == '좋음' else 'orange' if grade == '보통' else 'red',
                icon='info-sign'
            )
        ).add_to(m)
    
    return m

# OpenAI로 외출 주의사항 생성
def generate_advice(region_data, region_name):
    try:
        # OpenAI 클라이언트 초기화
        client = openai.OpenAI(api_key=st.session_state.openai_api_key)
        
        avg_pm10 = sum(d['pm10'] for d in region_data) / len(region_data)
        avg_pm25 = sum(d['pm25'] for d in region_data) / len(region_data)
        
        # 더 상세한 프롬프트 작성
        prompt = f"""
        당신은 대기환경 전문가입니다. {region_name} 지역의 현재 미세먼지 상황을 바탕으로 실용적인 외출 주의사항을 안내해주세요.

        📊 현재 대기질 데이터:
        - 평균 미세먼지(PM10): {avg_pm10:.1f}㎍/㎥
        - 평균 초미세먼지(PM2.5): {avg_pm25:.1f}㎍/㎥

        다음 형식으로 친근하고 실용적인 조언을 500자 이내로 작성해주세요:

        🌤️ **현재 대기질 상태**
        [대기질 평가 및 전반적인 상황]

        ⚠️ **외출 시 주의사항** 
        [구체적인 외출 주의사항 2-3가지]

        😷 **마스크 착용 권고**
        [마스크 종류 및 착용 필요성]

        ⏰ **권장 활동 시간대**
        [실외 활동 권장/비권장 시간]

        🏠 **실내 관리 팁**
        [환기 및 실내 공기질 관리]

        각 섹션을 2-3줄로 간결하게 작성하고, 이모지를 적절히 사용해 주세요.
        """
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "당신은 친근하고 전문적인 대기환경 전문가입니다. 사용자에게 실용적이고 이해하기 쉬운 조언을 제공합니다."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.7
        )
        
        return response.choices[0].message.content
    
    except openai.AuthenticationError:
        return """
        🔐 **API 키 인증 오류**
        
        입력하신 OpenAI API 키가 유효하지 않습니다. 
        올바른 API 키를 다시 설정해주세요.
        
        API 키는 https://platform.openai.com/api-keys 에서 확인할 수 있습니다.
        """
    
    except openai.RateLimitError:
        return """
        ⏱️ **API 요청 한도 초과**
        
        OpenAI API 요청 한도를 초과했습니다. 
        잠시 후 다시 시도해주세요.
        """
    
    except openai.APIError as e:
        return f"""
        🔧 **API 오류 발생**
        
        OpenAI API에서 오류가 발생했습니다: {str(e)}
        잠시 후 다시 시도해주세요.
        """
    
    except Exception as e:
        return f"""
        ❌ **연결 오류**
        
        AI 주의사항 생성 중 오류가 발생했습니다.
        네트워크 연결을 확인하고 다시 시도해주세요.
        
        📋 **일반적인 외출 주의사항:**
        • 미세먼지 농도가 높은 날에는 KF94 마스크 착용을 권장합니다
        • 실외 운동은 가급적 자제하고 실내 활동을 추천합니다  
        • 외출 후 손과 얼굴을 깨끗이 씻어주세요
        • 창문을 열어 환기할 때는 미세먼지 농도가 낮은 시간대를 선택하세요
        • 충분한 수분 섭취와 비타민 C가 풍부한 음식을 드세요
        
        정확한 정보는 에어코리아(www.airkorea.or.kr)에서 확인하세요.
        """

# 세션 상태 초기화
if 'screen' not in st.session_state:
    st.session_state.screen = 1
if 'selected_region' not in st.session_state:
    st.session_state.selected_region = None
if 'region_data' not in st.session_state:
    st.session_state.region_data = []
if 'openai_api_key' not in st.session_state:
    st.session_state.openai_api_key = ""

# 메인 애플리케이션
def main():
    apply_custom_css()
    
    # 화면1: 시작 화면
    if st.session_state.screen == 1:
        st.markdown("""
        <div class="main-title">microdust</div>
        <div class="sub-title">우리지역 미세먼지</div>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🌍 지역 선택하기", key="start_button", use_container_width=True):
                st.session_state.screen = 2
                st.rerun()
    
    # 화면2: 지역 선택 및 지도 표시
    elif st.session_state.screen == 2:
        st.markdown('<div class="screen2-bg"></div>', unsafe_allow_html=True)
        
        if st.session_state.selected_region is None:
            st.markdown("""
            <h2 style="color: #0000FF; text-align: center; margin-bottom: 30px;">
            📍 지역을 선택해주세요
            </h2>
            """, unsafe_allow_html=True)
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if st.button("🏙️ 서울", key="seoul", use_container_width=True):
                    st.session_state.selected_region = "서울"
                    st.session_state.region_data = get_dust_data("서울")
                    st.rerun()
            
            with col2:
                if st.button("🌊 부산", key="busan", use_container_width=True):
                    st.session_state.selected_region = "부산"
                    st.session_state.region_data = get_dust_data("부산")
                    st.rerun()
            
            with col3:
                if st.button("🏔️ 대구", key="daegu", use_container_width=True):
                    st.session_state.selected_region = "대구"
                    st.session_state.region_data = get_dust_data("대구")
                    st.rerun()
            
            with col4:
                if st.button("🏠 홈으로", key="home", use_container_width=True):
                    st.session_state.screen = 1
                    st.session_state.selected_region = None
                    st.rerun()
        
        else:
            # 선택된 지역의 지도 표시
            st.markdown(f"""
            <h2 style="color: #0000FF; text-align: center; margin-bottom: 20px;">
            📍 {st.session_state.selected_region} 지역 미세먼지 현황
            </h2>
            """, unsafe_allow_html=True)
            
            # 지역별 중심 좌표
            center_coords = {
                "서울": (37.5665, 126.9780),
                "부산": (35.1796, 129.0756),
                "대구": (35.8714, 128.6014)
            }
            
            center_lat, center_lon = center_coords[st.session_state.selected_region]
            
            # Folium 지도 생성 및 표시
            dust_map = create_dust_map(st.session_state.region_data, center_lat, center_lon)
            
            # 버튼 컨테이너
            button_col1, button_col2, button_col3 = st.columns([1, 2, 1])
            with button_col2:
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("⚠️ 오늘 외출 시 주의사항 보기", key="advice_button", use_container_width=True):
                        st.session_state.screen = 3
                        st.rerun()
                with col_b:
                    if st.button("🔄 다른 지역 선택", key="change_region", use_container_width=True):
                        st.session_state.selected_region = None
                        st.rerun()
            
            # 지도 표시
            st_folium(dust_map, width=1200, height=600)
            
            # 현재 데이터 요약
            avg_pm10 = sum(d['pm10'] for d in st.session_state.region_data) / len(st.session_state.region_data)
            avg_pm25 = sum(d['pm25'] for d in st.session_state.region_data) / len(st.session_state.region_data)
            grade, emoji = get_dust_grade(avg_pm10, avg_pm25)
            
            st.markdown(f"""
            <div class="dust-info">
                <h3>{st.session_state.selected_region} 평균 대기질: {grade} {emoji}</h3>
                <p>평균 미세먼지(PM10): {avg_pm10:.1f}㎍/㎥ | 평균 초미세먼지(PM2.5): {avg_pm25:.1f}㎍/㎥</p>
                <p style="font-size: 12px; color: #666;">
                데이터 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M')} | 
                실제 서비스에서는 환경부 에어코리아 API를 사용합니다
                </p>
            </div>
            """, unsafe_allow_html=True)
    
    # 화면3: 외출 주의사항
    elif st.session_state.screen == 3:
        st.markdown('<div class="screen2-bg"></div>', unsafe_allow_html=True)
        
        st.markdown(f"""
        <h2 style="color: #0000FF; text-align: center; margin-bottom: 30px;">
        ⚠️ {st.session_state.selected_region} 지역 외출 주의사항
        </h2>
        """, unsafe_allow_html=True)
        
        # OpenAI API 키 확인
        if not check_openai_api():
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                if st.button("📍 지도로 돌아가기", key="back_to_map_no_api", use_container_width=True):
                    st.session_state.screen = 2
                    st.rerun()
            return
        
        # API 키가 설정된 경우 주의사항 생성
        with st.spinner('🤖 AI가 맞춤형 주의사항을 생성하고 있습니다...'):
            advice = generate_advice(st.session_state.region_data, st.session_state.selected_region)
        
        st.markdown(f"""
        <div class="advice-content">
            {advice.replace(chr(10), '<br>')}
        </div>
        """, unsafe_allow_html=True)
        
        # API 키 재설정 옵션 (제거 - 이미 위에서 처리됨)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("📍 지도로 돌아가기", key="back_to_map", use_container_width=True):
                    st.session_state.screen = 2
                    st.rerun()
            with col_b:
                if st.button("🏠 홈으로", key="home_from_advice", use_container_width=True):
                    st.session_state.screen = 1
                    st.session_state.selected_region = None
                    st.rerun()

if __name__ == "__main__":
    main()