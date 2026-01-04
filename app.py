# ... (imports remain the same)
import streamlit as st
import pandas as pd
import joblib
import json
import os
import pydeck as pdk
import numpy as np

# 設定網頁配置
st.set_page_config(page_title="台灣房價預測系統", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    .stApp {
        background: linear-gradient(135deg, #1a1a1a 0%, #2c3e50 100%);
        color: #ecf0f1;
    }
    
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #ecf0f1;
        margin-bottom: 1rem;
        text-align: center;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    
    .subtitle {
        font-size: 1.2rem;
        color: #bdc3c7;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .result-card {
        background-color: rgba(44, 62, 80, 0.9);
        border-radius: 15px;
        padding: 30px;
        margin-top: 20px;
        box-shadow: 0 10px 20px rgba(0,0,0,0.3);
        text-align: center;
        border: 1px solid rgba(255,255,255,0.1);
    }
    
    .price-label {
        font-size: 1.1rem;
        color: #bdc3c7;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .price-value {
        font-size: 3rem;
        font-weight: 800;
        color: #2ecc71;
        margin: 10px 0;
        text-shadow: 0 0 10px rgba(46, 204, 113, 0.3);
    }
    
    .unit-price {
        font-size: 1rem;
        color: #ecf0f1;
        background-color: rgba(255,255,255,0.1);
        padding: 5px 15px;
        border-radius: 20px;
        display: inline-block;
    }
    
    .stButton>button {
        background-color: #e74c3c;
        color: white;
        border-radius: 10px;
        height: 50px;
        font-size: 1.1rem;
        font-weight: 600;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        background-color: #c0392b;
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.4);
    }
    
    /* Modify streamlit elements for dark mode */
    .stSidebar {
        background-color: #2c3e50;
    }
    .stSelectbox label, .stNumberInput label, .stSlider label {
        color: #ecf0f1 !important;
    }
</style>
""", unsafe_allow_html=True)


# 六都設定
CITY_CONFIG = {
    'TW': {'name': '全台灣', 'center': [120.9820, 23.9738], 'zoom': 6},
    'A': {'name': '臺北市', 'center': [121.5654, 25.0330], 'zoom': 11},
    'F': {'name': '新北市', 'center': [121.465, 25.012], 'zoom': 10},
    'H': {'name': '桃園市', 'center': [121.300, 24.993], 'zoom': 11},
    'B': {'name': '臺中市', 'center': [120.6736, 24.1477], 'zoom': 11},
    'D': {'name': '臺南市', 'center': [120.2285, 22.9997], 'zoom': 11},
    'E': {'name': '高雄市', 'center': [120.3014, 22.6246], 'zoom': 11},
}

# 各縣市行政區座標 
DISTRICT_COORDS = {
    # 臺北市 
    "中正區": [121.5198, 25.0321], "大同區": [121.5133, 25.0633], "中山區": [121.5339, 25.0644],
    "松山區": [121.5772, 25.0594], "A_大安區": [121.5435, 25.0263], "萬華區": [121.4981, 25.0298],
    "信義區": [121.5645, 25.0321], "士林區": [121.5238, 25.0916], "北投區": [121.5036, 25.1325],
    "內湖區": [121.5932, 25.0718], "内湖區": [121.5932, 25.0718], "南港區": [121.6056, 25.0560], "文山區": [121.5705, 25.0006],

    # 新北市 
    "板橋區": [121.4590, 25.0116], "新莊區": [121.4504, 25.0360], "中和區": [121.5008, 24.9918],
    "永和區": [121.5136, 25.0087], "土城區": [121.4433, 24.9723], "樹林區": [121.4206, 24.9912],
    "三峽區": [121.3689, 24.9343], "鶯歌區": [121.3488, 24.9536], "三重區": [121.4883, 25.0633],
    "蘆洲區": [121.4645, 25.0847], "五股區": [121.4382, 25.0827], "泰山區": [121.4316, 25.0583],
    "林口區": [121.3917, 25.0776], "八里區": [121.3982, 25.1467], "淡水區": [121.4402, 25.1695],
    "三芝區": [121.5015, 25.2580], "石門區": [121.5684, 25.2904], "金山區": [121.6364, 25.2219],
    "萬里區": [121.6886, 25.1812], "汐止區": [121.6620, 25.0664], "深坑區": [121.6155, 25.0022],
    "石碇區": [121.6585, 24.9916], "瑞芳區": [121.8100, 25.1089], "平溪區": [121.7385, 25.0258],
    "雙溪區": [121.8656, 25.0313], "貢寮區": [121.9442, 25.0223], "新店區": [121.5417, 24.9782],
    "坪林區": [121.7112, 24.9373], "烏來區": [121.5505, 24.8653],

    # 桃園
    "桃園區": [121.3167, 24.9936], "中壢區": [121.2257, 24.9537], "大溪區": [121.2869, 24.8806],
    "楊梅區": [121.1458, 24.9126], "蘆竹區": [121.2921, 25.0519], "大園區": [121.1963, 25.0628],
    "龜山區": [121.3642, 25.0253], "八德區": [121.2965, 24.9494], "龍潭區": [121.2163, 24.8639],
    "平鎮區": [121.2184, 24.9442], "新屋區": [121.1056, 24.9722], "觀音區": [121.0775, 25.0333],
    "復興區": [121.3526, 24.8209],

    # 臺中
    "B_中區": [120.6805, 24.1415], "B_東區": [120.7042, 24.1370], "B_南區": [120.6631, 24.1207],
    "B_西區": [120.6660, 24.1396], "B_北區": [120.6865, 24.1627], "西屯區": [120.6405, 24.1633],
    "北屯區": [120.6976, 24.1812], "南屯區": [120.6385, 24.1390], "太平區": [120.7185, 24.1294],
    "大里區": [120.6791, 24.0996], "霧峰區": [120.6986, 24.0616], "烏日區": [120.6238, 24.1044],
    "豐原區": [120.7196, 24.2530], "后里區": [120.7166, 24.3039], "石岡區": [120.7788, 24.2750],
    "東勢區": [120.8278, 24.2586], "和平區": [120.9166, 24.1738], "新社區": [120.8143, 24.2343],
    "潭子區": [120.7061, 24.2086], "大雅區": [120.6479, 24.2285], "神岡區": [120.6609, 24.2566],
    "大肚區": [120.5401, 24.1537], "沙鹿區": [120.5583, 24.2343], "龍井區": [120.5408, 24.2016],
    "梧棲區": [120.5317, 24.2547], "清水區": [120.5732, 24.2697], "大甲區": [120.6223, 24.3463],
    "外埔區": [120.6493, 24.3312], "B_大安區": [120.5861, 24.3465],

    # 臺南市 
    "中西區": [120.1886, 22.9922], "D_東區": [120.2285, 22.9866], "D_南區": [120.1914, 22.9631],
    "D_北區": [120.2057, 23.0076], "安平區": [120.1659, 23.0016], "安南區": [120.1812, 23.0456],
    "永康區": [120.2573, 23.0255], "歸仁區": [120.2941, 22.9678], "新化區": [120.3108, 23.0384],
    "左鎮區": [120.4077, 23.0560], "玉井區": [120.4616, 23.1235], "楠西區": [120.4851, 23.1738],
    "南化區": [120.4770, 23.0426], "仁德區": [120.2514, 22.9737], "關廟區": [120.3276, 22.9627],
    "龍崎區": [120.3621, 22.9463], "官田區": [120.3142, 23.1947], "麻豆區": [120.2482, 23.1814],
    "佳里區": [120.1772, 23.1627], "西港區": [120.2033, 23.1234], "七股區": [120.1388, 23.1417],
    "將軍區": [120.1554, 23.2014], "學甲區": [120.1802, 23.2323], "北門區": [120.1257, 23.2671],
    "新營區": [120.3159, 23.3105], "後壁區": [120.3639, 23.3662], "白河區": [120.4159, 23.3508],
    "東山區": [120.4042, 23.3263], "六甲區": [120.3475, 23.2285], "下營區": [120.2641, 23.2359],
    "柳營區": [120.3116, 23.2785], "鹽水區": [120.2651, 23.2954], "善化區": [120.2936, 23.1317],
    "大內區": [120.3546, 23.1197], "山上區": [120.3551, 23.0991], "新市區": [120.2956, 23.0784],
    "安定區": [120.2319, 23.1209],

    # 高雄市
    "鹽埕區": [120.2868, 22.6247], "鼓山區": [120.2798, 22.6369], "左營區": [120.3014, 22.6841],
    "楠梓區": [120.3270, 22.7337], "三民區": [120.3120, 22.6468], "新興區": [120.3067, 22.6299],
    "前金區": [120.2953, 22.6272], "苓雅區": [120.3129, 22.6253], "前鎮區": [120.3183, 22.5855],
    "旗津區": [120.2844, 22.5645], "小港區": [120.3377, 22.5658], "鳳山區": [120.3568, 22.6263],
    "林園區": [120.3957, 22.5056], "大寮區": [120.3962, 22.6053], "大樹區": [120.4334, 22.6932],
    "大社區": [120.3466, 22.7303], "仁武區": [120.3479, 22.7011], "鳥松區": [120.3644, 22.6593],
    "岡山區": [120.2957, 22.7963], "橋頭區": [120.3057, 22.7575], "燕巢區": [120.3620, 22.7933],
    "田寮區": [120.3662, 22.8711], "阿蓮區": [120.3270, 22.8837], "路竹區": [120.2618, 22.8547],
    "湖內區": [120.2223, 22.9126], "茄萣區": [120.1798, 22.9064], "永安區": [120.2263, 22.8188],
    "彌陀區": [120.2472, 22.7828], "梓官區": [120.2687, 22.7601], "旗山區": [120.4836, 22.8885],
    "美濃區": [120.5414, 22.8980], "六龜區": [120.6343, 22.9976], "甲仙區": [120.5908, 23.0827],
    "杉林區": [120.5393, 23.0084], "內門區": [120.4616, 22.9443], "茂林區": [120.6631, 22.8834],
    "桃源區": [120.7609, 23.1607], "那瑪夏區": [120.6974, 23.2386]
}

st.markdown('<p class="main-header">台灣房價 AI 預測系統</p>', unsafe_allow_html=True)
st.markdown("""
<div class="subtitle">
    運用機器學習 (Random Forest) 技術，根據實價登錄大數據精準估算房價
</div>
""", unsafe_allow_html=True)

st.divider()

# 側邊欄
st.sidebar.header('請輸入房屋條件')

# 選擇城市
city_options = list(CITY_CONFIG.keys())
# 預設選全部
default_idx = city_options.index('TW') if 'TW' in city_options else 0
city_code = st.sidebar.selectbox(
    '選擇城市', 
    city_options, 
    index=default_idx,
    format_func=lambda x: CITY_CONFIG[x]['name']
)

city_name = CITY_CONFIG[city_code]['name']

if city_code == 'TW':
    st.info("歡迎使用！請從側邊選單選擇一個具體的 **城市** 來開始進行房價估算。")
    st.markdown("請選擇左側城市")
    
    # 台灣全圖模式
    # 準備六都資料點
    major_cities_data = []
    for code, info in CITY_CONFIG.items():
        if code == 'TW': continue
        major_cities_data.append({
            "name": info['name'],
            "lon": info['center'][0],
            "lat": info['center'][1],
            "color": [255, 75, 75], # Red
        })
        
    cities_df = pd.DataFrame(major_cities_data)
    
    # 圖層：六都位置
    layer = pdk.Layer(
        "ScatterplotLayer",
        cities_df,
        get_position=["lon", "lat"],
        get_color="color",
        get_radius=8000, 
        pickable=True,
    )
    
    # 圖層：城市名稱 
    text_layer = pdk.Layer(
        "TextLayer",
        cities_df,
        pickable=False,
        get_position=["lon", "lat"],
        get_text="name",
        get_color=[255, 255, 255], 
        get_size=32, 
        get_alignment_baseline="'bottom'",
        get_pixel_offset=[0, -25],
        get_background_color=[0, 0, 0, 200],
        background=True,
        get_border_color=[255, 75, 75],
        get_border_width=2
    )

    view_state = pdk.ViewState(
        latitude=CITY_CONFIG['TW']['center'][1],
        longitude=CITY_CONFIG['TW']['center'][0],
        zoom=CITY_CONFIG['TW']['zoom'],
        pitch=0,
    )
    
    st.pydeck_chart(pdk.Deck(
        layers=[layer, text_layer],
        initial_view_state=view_state,
        map_style="dark",
        tooltip={"text": "{name}"}
    ))

else:
    # 載入該城市的模型 
    model_path = os.path.join("models", f"{city_code.lower()}_house_model.pkl")
    cols_path = os.path.join("models", f"{city_code.lower()}_model_columns.pkl")


    if city_code == 'D' and not os.path.exists(model_path):
        if os.path.exists(os.path.join("models", 'tainan_house_model_real.pkl')):
            model_path = os.path.join("models", 'tainan_house_model_real.pkl')
            cols_path = os.path.join("models", 'tainan_model_columns.pkl')
        elif os.path.exists(os.path.join("models", 'tainan_house_model.pkl')):
             model_path = os.path.join("models", 'tainan_house_model.pkl')
             cols_path = os.path.join("models", 'tainan_model_columns.pkl')

    model = None
    model_columns = None
    dist_options = []

    try:
        if os.path.exists(model_path) and os.path.exists(cols_path):
            model = joblib.load(model_path)
            model_columns = joblib.load(cols_path)
            
            # 解析行政區
            # 解析行政區：只從 One-Hot Encoding 的欄位中解析出有訓練過的區域
            dist_options = []
            for col in model_columns:
                if '鄉鎮市區_' in col:
                    # 欄位格式通常是 "鄉鎮市區_大安區" -> 取 "大安區"
                    dist_name = col.split('鄉鎮市區_')[-1]
                    dist_options.append(dist_name)
            
            # 去除重複並排序
            dist_options = sorted(list(set(dist_options)))
            
        else:
            st.warning(f"目前尚未找到【{city_name}】的模型檔案 ({model_path})。請先執行訓練程式。")
            dist_options = ["無資料"]
            
    except Exception as e:
        st.error(f"讀取模型失敗: {e}")

    # 行政區選擇與輸入
    district = st.sidebar.selectbox('行政區 (District)', dist_options)
    area = st.sidebar.number_input('建物坪數 (Ping)', min_value=5.0, max_value=200.0, value=30.0, step=0.5)
    age = st.sidebar.slider('屋齡 (Year)', 0, 60, 10)
    



    # 預測邏輯
    if st.button('🔍 開始估價', use_container_width=True):
        # [NEW] 記錄點擊時的目標，用於地圖聚焦
        st.session_state['map_target'] = {'city': city_code, 'district': district}
        
        if model is None:
            st.error("無法預測：找不到模型。")
        elif district == "無資料":
            st.error("無法預測：無有效行政區。")
        else:
            input_data = {
                'area_ping': [area],
                'age': [age],
                # 'has_parking': [has_parking_val], # [REMOVED]
                f'鄉鎮市區_{district}': [1] 
            }
            
            input_df = pd.DataFrame(input_data)
            input_df = input_df.reindex(columns=model_columns, fill_value=0)
            
            try:
                prediction = model.predict(input_df)[0]
                
                st.markdown(f"""
                <div class="result-card">
                    <div class="price-label">{city_name} {district} 預估總價</div>
                    <div class="price-value">{prediction:.2f} <span style="font-size:1.5rem">萬元</span></div>
                    <div class="unit-price">單價約 {prediction/area:.2f} 萬元/坪</div>
                </div>
                """, unsafe_allow_html=True)
                
                st.write("") # Spacer
                
                col1, col2 = st.columns(2)
                with col1:
                     st.info(f"**位置**: {city_name} {district}")
                with col2:
                     st.info(f"**屋齡**: {age} 年")
                    
            except Exception as e:
                st.error(f"預測發生錯誤: {e}")
                st.write("除錯資訊 - 目前輸入的欄位:", input_df.columns.tolist())


    # 地圖視覺化  Pydeck 
    st.divider()
    st.subheader(f"{city_name} 房價區域分佈參考")
    st.caption("顏色越紅代表預估總價越高 (僅供參考)")

    map_data = []

    if model and dist_options and dist_options != ["無資料"]:
        prices = []
        map_data = []
        selected_lat, selected_lon = None, None # 初始化聚焦座標
        
        # 取得聚焦目標 
        target = st.session_state.get('map_target', {})
        should_zoom = target.get('city') == city_code and target.get('district') == district
        
        for d in dist_options:
            try:
                d_input = {
                    'area_ping': [area],
                    'age': [age],
                    # 'has_parking': [has_parking_val], # [REMOVED]
                    f'鄉鎮市區_{d}': [1]
                }
                d_df = pd.DataFrame(d_input)
                d_df = d_df.reindex(columns=model_columns, fill_value=0)
                p = model.predict(d_df)[0]
                
                lat, lon = None, None
                
                lat, lon = None, None
                
                # 優先嘗試 "城市代碼_行政區" (例如 A_大安區 vs B_大安區)
                city_dist_key = f"{city_code}_{d}"
                
                if city_dist_key in DISTRICT_COORDS:
                    lon, lat = DISTRICT_COORDS[city_dist_key]
                elif d in DISTRICT_COORDS:
                    lon, lat = DISTRICT_COORDS[d]
                else:
                    # 如果該行政區尚未有座標，就跳過
                    pass
                
                if lat and lon:
                    prices.append(p)
                    map_data.append({
                        "district": d,
                        "lat": lat,
                        "lon": lon,
                        "price": float(p),
                        "display_price": f"{p:.1f}萬"
                    })
            except Exception as e:
                st.warning(f"行政區 {d} 發生錯誤: {e}")
                pass

        if map_data:
            min_p = min(prices) if prices else 0
            max_p = max(prices) if prices else 1
            
            for item in map_data:
                norm = (item['price'] - min_p) / (max_p - min_p + 0.1) if max_p > min_p else 0
                r = int(173 + (220-173)*norm)
                g = int(216 + (20-216)*norm)
                b = int(230 + (60-230)*norm)
                
                # 預設顏色
                item['color'] = [r, g, b, 160]
                item['elevation'] = 1000 + (norm * 5000)

                # [NEW] 若為使用者選擇的行政區，且符合聚焦條件 (已按下估價)，才進行聚焦與放大字體
                if should_zoom and item['district'] == district:
                    item['color'] = [0, 0, 139, 200] # Dark Blue 深藍色
                    item['size'] = 32 # 字體加大
                    # 記錄選中區域的座標以供聚焦
                    selected_lat = item['lat']
                    selected_lon = item['lon']
                else:
                    item['size'] = 16

            map_df = pd.DataFrame(map_data)

            layer = pdk.Layer(
                "ColumnLayer",
                data=map_df,
                get_position=["lon", "lat"],
                get_elevation="elevation",
                elevation_scale=1,
                radius=800,
                get_fill_color="color",
                pickable=True,
                auto_highlight=True,
            )
            
            text_layer = pdk.Layer(
                "TextLayer",
                map_df,
                pickable=False,
                get_position=["lon", "lat"],
                get_text="display_price",
                get_color=[255, 255, 255], # 改為白色，對比深色背景較清楚
                get_size="size", # 動態字體大小
                get_alignment_baseline="'bottom'",
                get_pixel_offset=[0, -20],
            )
            
            # 動態調整視角：如果有選中聚焦座標，就聚焦過去；否則維持城市全景
            target_lat = selected_lat if selected_lat else CITY_CONFIG[city_code]['center'][1]
            target_lon = selected_lon if selected_lon else CITY_CONFIG[city_code]['center'][0]
            target_zoom = 12 if selected_lat else CITY_CONFIG[city_code]['zoom']

            view_state = pdk.ViewState(
                latitude=target_lat,
                longitude=target_lon,
                zoom=target_zoom,
                pitch=50,
            )
            
            st.pydeck_chart(pdk.Deck(
                layers=[layer, text_layer],
                initial_view_state=view_state,
                tooltip={"html": "<b>{district}</b><br>預估: {display_price}"},
                map_style="dark"
            ))
        else:
            st.info(f"目前 {city_name} 尚無詳細行政區座標資料，僅能進行價格預測，無法顯示 3D 地圖。")
            default_view = pdk.ViewState(
                latitude=CITY_CONFIG[city_code]['center'][1],
                longitude=CITY_CONFIG[city_code]['center'][0],
                zoom=CITY_CONFIG[city_code]['zoom'],
                pitch=0,
            )
            st.pydeck_chart(pdk.Deck(initial_view_state=default_view, map_style="dark"))
    else:
        st.write("請先選擇有效的城市與模型以檢視結果。")