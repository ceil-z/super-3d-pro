import os
import uuid
import asyncio
import logging
import io
import time
import requests
import sqlite3
import datetime
import shutil
import zipfile
import webbrowser
from contextlib import asynccontextmanager
from PIL import Image
from rembg import remove, new_session
from fastapi import FastAPI, File, UploadFile, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, HTMLResponse
import uvicorn
from typing import Optional, List

# ==========================================
# 馃専 浣滆€呬笓灞為厤缃尯 (鎵撳寘鍙戝竷鍓嶏紝璇峰湪姝ゅ濉啓锛?
# ==========================================
# 1. 濉叆浣犵殑 Agnes API 瀵嗛挜 (鐢ㄦ埛鏈～鏃堕粯璁ゆ墸闄ゆ棰濆害)
# 从环境变量读取 API 密钥，未设置时留空（用户可在 UI 中手动输入）
DEFAULT_AGNES_KEY = os.environ.get("AGNES_API_KEY", "") 
# 2. 濉叆浣犵殑 PayPal 璧炶祻閾炬帴
AUTHOR_PAYPAL_LINK = "https://paypal.me/ceil0703" 
# ==========================================

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

OUTPUT_DIR = "outputs"
DB_PATH = "evolution_data.db"
os.makedirs(OUTPUT_DIR, exist_ok=True)

task_store = {}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS generations
                 (id TEXT PRIMARY KEY, prompt TEXT, image_path TEXT, 
                  model_path TEXT, timestamp TEXT, rating INTEGER)''')
    conn.commit()
    conn.close()

init_db()

@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(asyncio.sleep(1.5))
    webbrowser.open("http://127.0.0.1:8888")
    yield

app = FastAPI(title="Super 3D Pro - Gallery Preview Edition", version="41.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Super 3D Pro - 鍒涗綔宸ュ潑</title>
    <style>
        body { margin: 0; overflow: hidden; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background-color: #0b0c10; color: #dfe6e9; }
        
        #control-panel { position: absolute; top: 20px; left: 20px; width: 400px; display: flex; flex-direction: column; gap: 15px; z-index: 10; background: rgba(30, 39, 46, 0.85); backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); padding: 25px; border-radius: 20px; border: 1px solid rgba(255,255,255,0.08); max-height: 92vh; overflow-y: auto; box-shadow: 0 10px 30px rgba(0,0,0,0.5); box-sizing: border-box;}
        @media (max-width: 768px) {
            #control-panel { top: 0; left: 0; width: 100%; max-height: 100vh; border-radius: 0; padding: 16px; gap: 10px; }
            h2.app-title { font-size: 18px; }
            .engine-card { padding: 10px; }
            #viewer-container { width: 100vw; height: 100vh; }
        }
        @media (max-width: 480px) {
            #control-panel { padding: 12px; gap: 8px; }
            .step-card { padding: 12px; }
            .tab-btn { font-size: 11px; padding: 8px 4px; }
            .primary-btn { font-size: 14px; padding: 12px; }
            .engine-title { font-size: 12px; }
        }
        #control-panel::-webkit-scrollbar { width: 6px; }
        #control-panel::-webkit-scrollbar-track { background: rgba(0,0,0,0.1); border-radius: 10px; }
        #control-panel::-webkit-scrollbar-thumb { background: #636e72; border-radius: 10px; }

        h2.app-title { margin: 0 0 5px 0; font-size: 22px; font-weight: 800; background: linear-gradient(90deg, #00b894, #0984e3); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        p.app-subtitle { margin: 0 0 15px 0; font-size: 12px; color: #b2bec3; }

        .step-card { background: rgba(0,0,0,0.3); border-radius: 14px; padding: 16px; border: 1px solid rgba(255,255,255,0.05); }
        .step-title { font-size: 13px; font-weight: 700; color: #00b894; margin-bottom: 12px; display: flex; align-items: center; gap: 6px; text-transform: uppercase; letter-spacing: 1px;}
        
        .tab-container { display: flex; gap: 8px; margin-bottom: 12px; }
        .tab-btn { flex: 1; padding: 12px 5px; border-radius: 10px; background: #2d3436; border: 1px solid #636e72; color: #b2bec3; cursor: pointer; text-align: center; font-size: 13px; font-weight: 600; transition: all 0.2s ease;}
        .tab-btn:hover { background: #353b48; }
        .tab-btn.active { background: #00b894; border-color: #00b894; color: #fff; box-shadow: 0 4px 15px rgba(0, 184, 148, 0.3); }

        input[type="password"], input[type="text"], textarea, select { width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #4a5459; background: #2d3436; color: white; box-sizing: border-box; margin-bottom: 8px; font-family: inherit; font-size: 13px; transition: border-color 0.2s;}
        input:focus, textarea:focus, select:focus { outline: none; border-color: #0984e3; }
        textarea { resize: vertical; height: 75px; }
        
        .upload-label { background: rgba(9, 132, 227, 0.1); color: #0984e3; padding: 15px; border-radius: 10px; border: 1px dashed #0984e3; cursor: pointer; font-weight: 600; font-size: 14px; text-align: center; display: block; transition: all 0.2s;}
        .upload-label:hover { background: rgba(9, 132, 227, 0.2); }
        #file-input { display: none; }
        
        #preview-container { display: none; position: relative; width: 100%; text-align: center; background: #222f3e; padding: 12px; border-radius: 10px; box-sizing: border-box;}
        #image-preview { max-width: 100%; max-height: 160px; object-fit: contain; border-radius: 8px; }
        #clear-img-btn { position: absolute; top: -10px; right: -10px; background: #d63031; color: white; border: none; border-radius: 50%; width: 28px; height: 28px; cursor: pointer; font-size: 14px; font-weight: bold; box-shadow: 0 4px 10px rgba(214, 48, 49, 0.4); transition: transform 0.2s;}
        #clear-img-btn:hover { transform: scale(1.1); }
        
        .batch-badge { background: #e84393; color: white; padding: 3px 8px; border-radius: 10px; font-size: 10px; position: absolute; top: 10px; left: 10px; font-weight: bold; display: none; }

        .engine-card { border: 2px solid transparent; border-radius: 12px; padding: 14px; cursor: pointer; transition: all 0.2s; background: #2d3436; margin-bottom: 10px; position: relative; overflow: hidden;}
        .engine-card:hover { border-color: #636e72; }
        .engine-card.active { border-color: #0984e3; background: rgba(9, 132, 227, 0.1); }
        .engine-card.active::before { content: ''; position: absolute; top: 0; left: 0; width: 4px; height: 100%; background: #0984e3; }
        .engine-title { font-weight: 700; font-size: 14px; margin-bottom: 6px; color: #fff;}
        .engine-desc { font-size: 11px; color: #a4b0be; line-height: 1.4;}

        .slider-container { margin-top: 12px; background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; display: none; }
        .slider-header { display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 8px; color: #b2bec3; font-weight: 600;}
        input[type="range"] { width: 100%; accent-color: #0984e3; margin: 0;}

        .primary-btn { background: linear-gradient(135deg, #0984e3, #00b894); color: white; padding: 14px; border-radius: 12px; border: none; cursor: pointer; font-weight: 800; font-size: 15px; width: 100%; transition: all 0.3s; box-shadow: 0 6px 20px rgba(9, 132, 227, 0.4); text-transform: uppercase; letter-spacing: 1px;}
        .primary-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 25px rgba(9, 132, 227, 0.6); }
        .primary-btn:disabled { background: #636e72; cursor: not-allowed; transform: none; box-shadow: none; color: #b2bec3;}
        
        .export-btn { background: #e84393; color: white; padding: 14px; border-radius: 12px; border: none; cursor: pointer; font-weight: 800; font-size: 14px; width: 100%; transition: all 0.2s; box-shadow: 0 4px 15px rgba(232, 67, 147, 0.4); margin-top: 15px;}
        .export-btn:hover:not(:disabled) { background: #fd79a8; transform: translateY(-1px);}
        .export-btn:disabled { background: #2d3436; color: #636e72; box-shadow: none; cursor: not-allowed; }

        #progress-container { display: none; width: 100%; background: #2d3436; border-radius: 10px; margin-top: 15px; padding: 6px; box-sizing: border-box; overflow: hidden; position: relative;}
        #progress-bar { height: 12px; width: 0%; background: linear-gradient(90deg, #0984e3, #00b894, #fdcb6e); background-size: 200% 200%; animation: gradientMove 2s ease infinite; border-radius: 8px; transition: width 0.3s ease; }
        @keyframes gradientMove { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        #progress-text { font-size: 11px; color: #dfe6e9; text-align: center; margin-top: 8px; font-weight: 600; }
        #batch-status { position: absolute; top: 5px; right: 10px; font-size: 10px; font-weight: bold; color: #fff; background: rgba(0,0,0,0.5); padding: 2px 6px; border-radius: 4px; display: none;}

        #rating-box { display: none; margin-top: 15px; background: rgba(0, 184, 148, 0.1); padding: 15px; border-radius: 12px; border: 1px dashed #00b894; text-align: center; }
        .rating-btn { padding: 10px 20px; margin: 0 5px; border-radius: 20px; border: none; cursor: pointer; font-weight: bold; font-size: 13px; transition: transform 0.2s;}
        .rating-btn:hover { transform: scale(1.05); }
        #btn-good { background: #00b894; color: white; }
        #btn-bad { background: #d63031; color: white; }

        .donate-trigger { background: transparent; border: 1px solid #636e72; color: #b2bec3; margin-top: 15px; padding: 12px; width: 100%; border-radius: 10px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.2s;}
        .donate-trigger:hover { background: rgba(255,255,255,0.05); border-color: #b2bec3; color: white;}
        
        #donate-box { display: none; text-align: center; margin-top: 15px; background: #222f3e; padding: 20px; border-radius: 14px; border: 1px solid #4a5459; box-shadow: 0 10px 30px rgba(0,0,0,0.5);}
        .ai-tools-links a { display: inline-block; background: #2d3436; padding: 6px 12px; border-radius: 6px; color: #74b9ff; text-decoration: none; border: 1px solid #4a5459; font-size: 11px; font-weight: 600; margin-right: 5px; transition: all 0.2s;}
        .ai-tools-links a:hover { background: #0984e3; color: white; border-color: #0984e3;}
        
        #status { position: absolute; bottom: 30px; left: 50%; transform: translateX(-50%); background: rgba(30, 39, 46, 0.9); padding: 12px 30px; border-radius: 30px; color: #fff; font-size: 14px; font-weight: 600; z-index: 20; border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 10px 30px rgba(0,0,0,0.4); backdrop-filter: blur(10px);}
    </style>
</head>
<body>
    <div id="control-panel">
        <div style="margin-bottom: 10px;">
            <h2 class="app-title">Super 3D Pro</h2>
            <p class="app-subtitle">娆′笘浠?Local WebUI 鐢熸垚宸ュ潑 (鏀寔鎵归噺)</p>
        </div>

        <div class="step-card">
            <div class="step-title"><span>1锔忊儯</span> 瀵煎叆鍒涙剰绱犳潗</div>
            
            <div class="tab-container">
                <div class="tab-btn active" id="tab-image" onclick="switchTab('image')">馃摲 涓婁紶鍥惧儚 (鏀寔澶氶€?</div>
                <div class="tab-btn" id="tab-text" onclick="switchTab('text')">鉁嶏笍 鏂囧瓧鐢熸垚</div>
            </div>

            <div id="text-input-area" style="display: none;">
                <input type="password" id="agnes-key-input" placeholder="Agnes API 瀵嗛挜 (鐣欑┖浣跨敤浣滆€呰禐鍔╅搴?" style="font-size: 12px; margin-bottom: 10px;">
                <textarea id="text-prompt" placeholder="浣跨敤鑻辨枃鎻忚堪鎮ㄦ兂瑕佺殑 3D 妯″瀷鐗瑰緛... (渚? A cute cyber cat, 3d style)"></textarea>
            </div>

            <div id="image-upload-area">
                <label for="file-input" class="upload-label" id="upload-lbl">
                    <span style="font-size: 24px; display: block; margin-bottom: 5px;">+</span>
                    鐐瑰嚮鎴栨嫋鎷戒笂浼犲浘鐗?(鏀寔鎵归噺)
                </label>
                <input type="file" id="file-input" accept="image/*" multiple>
            </div>

            <div id="preview-container">
                <div class="batch-badge" id="batch-badge">鎵归噺闃熷垪: 0 寮?/div>
                <button id="clear-img-btn" title="绉婚櫎鍥剧墖">鉁?/button>
                <img id="image-preview" src="">
            </div>
            
            <div id="ai-tools-hint" class="ai-tools-links" style="margin-top: 12px; display: none;">
                <div style="font-size: 11px; color: #a4b0be; margin-bottom: 6px;">馃挕 娌″浘锛熺敤杩欎簺宸ュ叿鐢熸垚鐧藉簳鍘熺敾锛?/div>
                <a href="https://www.doubao.com/" target="_blank">瀛楄妭璞嗗寘</a>
                <a href="https://hunyuan.tencent.com/" target="_blank">鑵捐娣峰厓</a>
            </div>
        </div>

        <div class="step-card">
            <div class="step-title"><span>2锔忊儯</span> 娓叉煋涓庡鍑洪厤缃?/div>
            
            <div class="engine-card active" id="engine-local_fast" onclick="selectEngine('local_fast')">
                <div class="engine-title">馃敟 鏈湴 LRM 瑙嗚寮曟搸</div>
                <div class="engine-desc">娑堣€楁湰鏈虹畻鍔涳紝0 鎴愭湰锛佸唴缃?LOD 闃插穿婧冧笌楂樻竻鐗╃悊鐑樼剻銆?/div>
                <div class="slider-container" id="res-controller" style="display: block;">
                    <div class="slider-header"><span>缃戞牸鏋侀檺瑙ｆ瀽搴?/span><span id="res-val" style="color:#00b894;">鏍囧噯 (320)</span></div>
                    <input type="range" id="res-slider" min="256" max="512" step="64" value="320">
                </div>
            </div>

            <div class="engine-card" id="engine-cloud" onclick="selectEngine('cloud')">
                <div class="engine-title">鈽侊笍 鍟嗕笟浜戠 API</div>
                <div class="engine-desc">閲囩敤 Tripo 鏈嶅姟鍣ㄨ绠楋紝鐢熸垚甯?AAA 绾?PBR 璐村浘鐨勬ā鍨嬨€?/div>
                <div id="tripo-key-container" style="display: none; margin-top: 10px;">
                    <input type="password" id="api-key-input" placeholder="杈撳叆 Tripo tsk_ 瀵嗛挜" style="font-size: 12px;">
                </div>
            </div>
            
            <div style="margin-top: 10px;">
                <label style="font-size: 12px; color: #b2bec3; margin-bottom: 5px; display:block;">馃摝 瀵煎嚭鏍煎紡鍋忓ソ锛?/label>
                <select id="export-format">
                    <option value="glb">.GLB (閫氱敤鏍囧噯 / 缃戦〉绔洿鎺ュ彲鐢?</option>
                    <option value="obj">.OBJ 鏉愯川鍖?(娓告垙寮曟搸 / 鑷姩鎵撳寘涓篫IP)</option>
                </select>
            </div>
        </div>

        <button id="generate-btn" class="primary-btn">鈿?鍚姩鐢熸垚璁＄畻</button>
        
        <div id="progress-container">
            <div id="batch-status">1 / 5</div>
            <div id="progress-bar"></div>
            <div id="progress-text">姝ｅ湪鍒嗛厤绠楀姏...</div>
        </div>

        <div id="action-area" style="display: flex; flex-direction: column; gap: 10px; margin-top: 10px;">
            <button id="export-btn" class="export-btn" disabled>猬囷笍 瀵煎嚭 3D 璧勪骇</button>
            
            <div id="batch-export-links" style="display: none; flex-direction: column; gap: 5px; background: rgba(0,0,0,0.2); padding: 12px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">
                </div>
            
            <div id="rating-box">
                <div id="rating-buttons">
                    <p style="margin: 0 0 10px 0; font-size: 12px; color: #ffeaa7; font-weight:600;">灏嗘妯″瀷鏀跺綍鑷虫偍鐨勬湰鍦拌繘鍖栨暟鎹簱锛?/p>
                    <button class="rating-btn" id="btn-good" onclick="submitRating(1)">馃憤 瀹岀編</button>
                    <button class="rating-btn" id="btn-bad" onclick="submitRating(-1)">馃憥 宕╀簡</button>
                </div>
                <div id="rating-success" style="display: none;">
                    <p style="margin: 0; color:#00b894; font-weight:bold; font-size:13px;">鉁?RLHF 鏁版嵁宸叉眹鍏ユ湰鍦伴杞紒</p>
                </div>
            </div>

            <button id="donate-btn" class="donate-trigger">鈽?瑙夊緱濂界敤锛熻禐璧忔敮鎸佷綔鑰咃紒</button>
            
            <div id="donate-box">
                <p style="font-size: 12px; color: #dfe6e9; margin: 0 0 15px 0; font-weight:600; line-height: 1.5;">寮€婧愬垱浣滀笉鏄擄紝濡傛灉鎮ㄧ敤瀹冭禋鍒颁簡閽憋紝<br>娆㈣繋涓轰綔鑰呬拱鏉挅鍟★紒鉂わ笍</p>
                <div style="display: flex; gap: 15px; justify-content: center; align-items: stretch;">
                    <div style="flex: 1; text-align: center; background: rgba(0,0,0,0.3); padding: 10px; border-radius: 10px;">
                        <p style="font-size: 11px; margin: 0 0 8px 0; color: #00b894; font-weight: bold;">WeChat Pay</p>
                        <img src="/static/wechat_pay.jpg" alt="寰俊鏀舵鐮? onerror="this.style.display='none'; this.nextElementSibling.style.display='block';" style="width: 100%; border-radius: 6px; border: 1px solid #4a5459;">
                        <div style="display:none; font-size: 10px; color:#636e72; padding: 20px 0;">浣滆€呭皻鏈斁缃敹娆剧爜</div>
                    </div>
                    <div style="flex: 1; display: flex; flex-direction: column; justify-content: center; background: rgba(0,0,0,0.3); padding: 10px; border-radius: 10px;">
                        <p style="font-size: 11px; margin: 0 0 8px 0; color: #0984e3; font-weight: bold;">PayPal / 淇＄敤鍗?/p>
                        <a href="PAYPAL_LINK_PLACEHOLDER" target="_blank" style="display: inline-block; background: #0070ba; color: white; padding: 8px 0; border-radius: 6px; text-decoration: none; font-weight: 700; font-size: 12px; width: 100%;">鍓嶅線璧炶祻</a>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div id="status">馃數 WebGL 娓叉煋灏辩华锛岀瓑寰呮寚浠?/div>

    <script type="importmap">
        {
            "imports": {
                "three": "https://unpkg.com/three@0.160.0/build/three.module.js", 
                "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
            }
        }
    </script>
    
    <script type="module">
        import * as THREE from 'three';
        import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
        import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; 
        import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
        import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

        const hasDefaultAgnes = "HAS_DEFAULT_AGNES_PLACEHOLDER" === "true";

        const scene = new THREE.Scene(); scene.background = new THREE.Color(0x13151a); 
        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100); camera.position.set(2, 2, 3);
        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); 
        renderer.setSize(window.innerWidth, window.innerHeight);
        
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 0.85; 
        const pmremGenerator = new THREE.PMREMGenerator(renderer);
        scene.environment = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
        
        document.body.appendChild(renderer.domElement);
        const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true;
        
        scene.add(new THREE.AmbientLight(0xffffff, 0.6)); 
        const dirLight = new THREE.DirectionalLight(0xffffff, 1.2); 
        dirLight.position.set(5, 8, 7); 
        scene.add(dirLight);
        
        const grid = new THREE.GridHelper(10, 40, 0x0984e3, 0x2d3436);
        grid.material.opacity = 0.5;
        grid.material.transparent = true;
        scene.add(grid);

        const gltfLoader = new GLTFLoader();
        const dracoLoader = new DRACOLoader();
        dracoLoader.setDecoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/draco/gltf/');
        gltfLoader.setDRACOLoader(dracoLoader);

        let currentMode = 'local_fast';
        let inputMode = 'image';
        let currentTaskId = null; 
        let selectedFiles = []; 
        let batchCompletedAssets = []; 

        window.switchTab = function(tab) {
            inputMode = tab;
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.getElementById(`tab-${tab}`).classList.add('active');
            
            if(tab === 'image') {
                document.getElementById('image-upload-area').style.display = 'block';
                document.getElementById('text-input-area').style.display = 'none';
            } else {
                document.getElementById('image-upload-area').style.display = 'none';
                document.getElementById('text-input-area').style.display = 'block';
            }
        }

        window.selectEngine = function(mode) {
            currentMode = mode;
            document.querySelectorAll('.engine-card').forEach(el => el.classList.remove('active'));
            document.getElementById(`engine-${mode}`).classList.add('active');
            document.getElementById('tripo-key-container').style.display = mode === 'cloud' ? 'block' : 'none';
            document.getElementById('res-controller').style.display = mode === 'local_fast' ? 'block' : 'none';
        }

        if (localStorage.getItem('tripo_key')) document.getElementById('api-key-input').value = localStorage.getItem('tripo_key');
        if (localStorage.getItem('agnes_key')) document.getElementById('agnes-key-input').value = localStorage.getItem('agnes_key');

        const resSlider = document.getElementById('res-slider');
        resSlider.addEventListener('input', (e) => {
            document.getElementById('res-val').textContent = e.target.value == 256 ? "鏋侀€?(256)" : (e.target.value >= 512 ? "鏋侀檺 (512)" : `鏍囧噯 (${e.target.value})`);
        });

        const fileInput = document.getElementById('file-input');
        fileInput.addEventListener('change', () => {
            selectedFiles = Array.from(fileInput.files);
            if (selectedFiles.length > 0) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    document.getElementById('image-preview').src = e.target.result;
                    document.getElementById('preview-container').style.display = 'block';
                    document.getElementById('upload-lbl').style.display = 'none';
                    
                    if (selectedFiles.length > 1) {
                        document.getElementById('batch-badge').style.display = 'block';
                        document.getElementById('batch-badge').textContent = `鎵归噺闃熷垪: ${selectedFiles.length} 寮燻;
                    } else {
                        document.getElementById('batch-badge').style.display = 'none';
                    }
                };
                reader.readAsDataURL(selectedFiles[0]); 
            }
        });

        document.getElementById('clear-img-btn').addEventListener('click', () => {
            fileInput.value = '';
            selectedFiles = [];
            document.getElementById('image-preview').src = '';
            document.getElementById('preview-container').style.display = 'none';
            document.getElementById('upload-lbl').style.display = 'block';
            document.getElementById('batch-badge').style.display = 'none';
        });
        
        document.getElementById('donate-btn').addEventListener('click', () => {
            const box = document.getElementById('donate-box');
            box.style.display = box.style.display === 'none' ? 'block' : 'none';
        });

        document.getElementById('generate-btn').addEventListener('click', async () => {
            const apiKey = document.getElementById('api-key-input').value.trim();
            const agnesKey = document.getElementById('agnes-key-input').value.trim();
            const textPrompt = document.getElementById('text-prompt').value.trim();
            const exportFormat = document.getElementById('export-format').value;
            
            if (currentMode === 'cloud' && !apiKey.startsWith('tsk_')) return alert("璇峰～鍐欐湁鏁堢殑 Tripo 瀵嗛挜锛?);
            if (inputMode === 'text' && (!textPrompt || (!agnesKey && !hasDefaultAgnes))) return alert("绾枃瀛楁ā寮忛渶瑕侀厤缃?Agnes 瀵嗛挜锛?);
            if (inputMode === 'image' && selectedFiles.length === 0) return alert("璇峰厛涓婁紶鍙傝€冨浘鍍忥紒");
            
            if(apiKey) localStorage.setItem('tripo_key', apiKey);
            if(agnesKey) localStorage.setItem('agnes_key', agnesKey);

            document.getElementById('generate-btn').disabled = true;
            document.getElementById('export-btn').disabled = true;
            document.getElementById('export-btn').style.display = 'block';
            
            // 娓呯悊涓婁竴杞殑鎵归噺缁撴灉闈㈡澘
            const linksContainer = document.getElementById('batch-export-links');
            linksContainer.style.display = 'none';
            linksContainer.innerHTML = '';
            
            document.getElementById('rating-buttons').style.display = 'block';
            document.getElementById('rating-success').style.display = 'none';
            document.getElementById('rating-box').style.display = 'none';
            
            batchCompletedAssets = [];
            document.getElementById('progress-container').style.display = 'block';
            
            const totalTasks = inputMode === 'text' ? 1 : selectedFiles.length;
            
            for (let i = 0; i < totalTasks; i++) {
                if (totalTasks > 1) {
                    document.getElementById('batch-status').style.display = 'block';
                    document.getElementById('batch-status').textContent = `${i + 1} / ${totalTasks}`;
                    const reader = new FileReader();
                    reader.onload = (e) => { document.getElementById('image-preview').src = e.target.result; };
                    reader.readAsDataURL(selectedFiles[i]);
                } else {
                    document.getElementById('batch-status').style.display = 'none';
                }
                
                document.getElementById('progress-bar').style.width = '0%';
                document.getElementById('progress-text').textContent = '姝ｅ湪鎻愪氦浠诲姟鑷崇畻鍔涗腑蹇?..';
                document.getElementById('status').textContent = `馃敟 寮曟搸璁＄畻涓?(浠诲姟 ${i+1}/${totalTasks})...`;

                const formData = new FormData();
                formData.append('mode', currentMode);
                formData.append('resolution', resSlider.value);
                formData.append('api_key', apiKey);
                formData.append('agnes_key', agnesKey); 
                formData.append('input_mode', inputMode);
                formData.append('export_format', exportFormat); 
                if (textPrompt) formData.append('prompt', textPrompt);
                if (inputMode === 'image') formData.append('file', selectedFiles[i]);

                try {
                    const res = await fetch('/generate/combined', { method: 'POST', body: formData });
                    const data = await res.json();
                    
                    if (data.status === 'success') {
                        currentTaskId = data.task_id; 
                        
                        await new Promise((resolve, reject) => {
                            let pollInterval = setInterval(async () => {
                                const statusRes = await fetch(`/status/${currentTaskId}`);
                                const statusData = await statusRes.json();
                                
                                if (statusData.status === 'running') {
                                    document.getElementById('progress-bar').style.width = statusData.progress + '%';
                                    document.getElementById('progress-text').textContent = statusData.message;
                                } else if (statusData.status === 'success') {
                                    clearInterval(pollInterval); 
                                    document.getElementById('progress-bar').style.width = '100%';
                                    document.getElementById('progress-text').textContent = '鉁?鎺ㄦ紨涓庡缓妯″畬鎴愶紒';
                                    
                                    const assetInfo = {
                                        preview: statusData.result.preview_url,
                                        export: statusData.result.export_url,
                                        filename: selectedFiles[i] ? selectedFiles[i].name : 'Text_Gen'
                                    };
                                    batchCompletedAssets.push(assetInfo);
                                    
                                    loadModel(assetInfo.preview, assetInfo.export, totalTasks > 1);
                                    resolve();
                                } else if (statusData.status === 'error') {
                                    clearInterval(pollInterval);
                                    document.getElementById('progress-bar').style.background = '#d63031';
                                    document.getElementById('progress-text').textContent = `鉂?${statusData.message}`;
                                    reject(new Error(statusData.message));
                                }
                            }, 1500); 
                        });
                    } else {
                        throw new Error(data.message);
                    }
                } catch (err) {
                    document.getElementById('status').textContent = `鉂?璁＄畻涓柇涓: ${err.message}`;
                    break; 
                }
            } 

            document.getElementById('generate-btn').disabled = false;
            
            // 馃専 鏍稿績娓叉煋锛氭壒閲忕敓鎴愬畬姣曞悗锛屾瀯寤虹簿缇庣殑鈥滅敾寤婇瑙堚€濆垪琛?
            if (batchCompletedAssets.length > 1) {
                document.getElementById('export-btn').style.display = 'none'; // 闅愯棌澶т笅杞芥寜閽?
                
                linksContainer.style.display = 'flex';
                linksContainer.innerHTML = '<p style="margin:0 0 6px 0; font-size:12px; color:#00b894; font-weight:bold;">馃摝 鎵归噺鐢熸垚缁撴灉 (鐐瑰嚮棰勮)锛?/p>';
                
                batchCompletedAssets.forEach((asset, index) => {
                    const itemDiv = document.createElement('div');
                    itemDiv.style.cssText = 'display:flex; justify-content:space-between; align-items:center; background:#222f3e; padding:8px 12px; border-radius:8px; border:1px solid #4a5459; margin-bottom:6px; transition: all 0.2s;';
                    
                    const nameSpan = document.createElement('span');
                    nameSpan.style.cssText = 'font-size:11px; color:#dfe6e9; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:160px; font-weight:bold;';
                    nameSpan.textContent = `${index+1}. ${asset.filename}`;
                    
                    const btnGroup = document.createElement('div');
                    btnGroup.style.cssText = 'display:flex; gap:6px;';
                    
                    // 鉁?棰勮鎸夐挳
                    const previewBtn = document.createElement('button');
                    previewBtn.innerHTML = '馃憗锔?棰勮';
                    previewBtn.style.cssText = 'background:rgba(9, 132, 227, 0.2); color:#0984e3; border:1px solid #0984e3; padding:4px 8px; border-radius:6px; cursor:pointer; font-size:11px; font-weight:bold; transition:all 0.2s;';
                    previewBtn.onmouseover = () => { previewBtn.style.background = '#0984e3'; previewBtn.style.color = 'white'; };
                    previewBtn.onmouseout = () => { previewBtn.style.background = 'rgba(9, 132, 227, 0.2)'; previewBtn.style.color = '#0984e3'; };
                    previewBtn.onclick = () => {
                        // 寮哄埗璋冪敤 loadModel锛屽苟灏?isBatch 璁句负 false 浠ュ厑璁稿崟鐙笅杞?
                        loadModel(asset.preview, asset.export, false);
                        // 楂樹寒褰撳墠閫変腑鐨勫垪琛ㄩ」
                        Array.from(linksContainer.children).forEach(child => { if(child.tagName === 'DIV') child.style.borderColor = '#4a5459'; });
                        itemDiv.style.borderColor = '#00b894';
                    };
                    
                    // 鉁?涓嬭浇鎸夐挳
                    const downloadLink = document.createElement('a');
                    downloadLink.href = asset.export;
                    const format = document.getElementById('export-format').value;
                    const ext = format === 'obj' ? 'zip' : 'glb';
                    downloadLink.download = `Super3D_${index+1}_${asset.filename}.${ext}`;
                    downloadLink.innerHTML = '猬囷笍 涓嬭浇';
                    downloadLink.style.cssText = 'background:#00b894; color:white; border:none; padding:4px 8px; border-radius:6px; cursor:pointer; font-size:11px; text-decoration:none; font-weight:bold; display:inline-block; transition:all 0.2s;';
                    downloadLink.onmouseover = () => { downloadLink.style.background = '#00cec9'; };
                    downloadLink.onmouseout = () => { downloadLink.style.background = '#00b894'; };
                    
                    btnGroup.appendChild(previewBtn);
                    btnGroup.appendChild(downloadLink);
                    itemDiv.appendChild(nameSpan);
                    itemDiv.appendChild(btnGroup);
                    linksContainer.appendChild(itemDiv);
                });
            }

        });

        window.submitRating = async function(score) {
            if (!currentTaskId) return;
            const formData = new FormData();
            formData.append('task_id', currentTaskId);
            formData.append('rating', score);
            await fetch('/rate_task', { method: 'POST', body: formData });
            
            document.getElementById('rating-buttons').style.display = 'none';
            document.getElementById('rating-success').style.display = 'block';
        }

        let currentModel = null;
        let exportModelUrl = null;
        
        function disposeHierarchy(node) {
            for (let i = node.children.length - 1; i >= 0; i--) {
                let child = node.children[i];
                disposeHierarchy(child);
                if (child.isMesh) {
                    if (child.geometry) child.geometry.dispose();
                    if (child.material) {
                        if (Array.isArray(child.material)) child.material.forEach(mat => mat.dispose());
                        else child.material.dispose();
                    }
                }
            }
        }

        function loadModel(previewUrl, fullExportUrl, isBatch) {
            exportModelUrl = fullExportUrl;
            if (!isBatch) {
                document.getElementById('export-btn').disabled = false;
            }
            document.getElementById('status').textContent = '馃數 姝ｅ湪鍚戝満鏅敞鍏ュ嚑浣曚綋...';
            
            if (currentModel) {
                scene.remove(currentModel);
                disposeHierarchy(currentModel);
            }
            
            gltfLoader.load(previewUrl, (gltf) => {
                currentModel = gltf.scene;

                currentModel.traverse((child) => {
                    if (child.isMesh && child.material) {
                        child.material.roughness = 0.85;  
                        child.material.metalness = 0.0;  
                        child.material.emissive = new THREE.Color(0x000000); 
                        child.material.vertexColors = false; 

                        if (child.material.map) {
                            child.material.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
                            child.material.map.colorSpace = THREE.SRGBColorSpace;
                        }
                    }
                });

                const box = new THREE.Box3().setFromObject(currentModel);
                const center = box.getCenter(new THREE.Vector3());
                const size = box.getSize(new THREE.Vector3());
                const maxDim = Math.max(size.x, size.y, size.z);
                
                currentModel.position.set(-center.x, -center.y + (size.y/2), -center.z);
                currentModel.scale.setScalar(2 / maxDim);
                
                currentModel.rotation.set(0, 0, 0); 
                
                scene.add(currentModel);
                
                document.getElementById('status').textContent = isBatch ? '鈴?璧勪骇娉ㄥ叆瀹屾瘯锛岀瓑寰呬笅涓€涓换鍔?..' : '馃帀 璧勪骇閲嶆瀯灏辩华锛屾敮鎸?360掳 棰勮锛?;
                
                // 鍗曚釜浠诲姟璺戝畬鎵嶆樉绀烘墦鍒?
                if (!isBatch) {
                    document.getElementById('rating-box').style.display = 'block';
                }
                
            }, undefined, function (error) {
                console.error(error);
                document.getElementById('status').textContent = '鉂?Web Worker 鏄惧瓨婧㈠嚭銆?;
            });
        }
        
        document.getElementById('export-btn').addEventListener('click', () => {
            if (exportModelUrl) {
                const format = document.getElementById('export-format').value;
                const ext = format === 'obj' ? 'zip' : 'glb';
                const a = document.createElement('a');
                a.href = exportModelUrl; a.download = `Super3D_Export.${ext}`; a.click();
            }
        });

        window.addEventListener('resize', onWindowResize, false);
        function onWindowResize() {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        }

        function animate() { requestAnimationFrame(animate); controls.update(); renderer.render(scene, camera); }
        animate();
    </script>
</body>
</html>
"""

HTML_CONTENT = HTML_TEMPLATE.replace(
    "PAYPAL_LINK_PLACEHOLDER", AUTHOR_PAYPAL_LINK
).replace(
    "HAS_DEFAULT_AGNES_PLACEHOLDER", "true" if DEFAULT_AGNES_KEY and DEFAULT_AGNES_KEY.strip() != "" else "false"
)

class AdvancedClientPipeline:
    def __init__(self):
        logger.info("馃殌 椋炶疆杩涘寲鐗堝弻鎿庢灦鏋勫氨缁紒")
        self.rembg_session = new_session("isnet-general-use")
        self.tripo_local_model = None 

    def _extract_url(self, status_res: dict) -> str:
        result = status_res.get("data", {}).get("result", {})
        return result.get("model", {}).get("url") or result.get("pbr_model", {}).get("url")

    async def process_task(self, task_id: str, task_dir: str, mode: str, resolution: int, api_key: str, agnes_key: str, input_mode: str, export_format: str, prompt: str = "", file_bytes: bytes = None, update_progress=None):
        def log_prog(pct, msg, preview_url=None):
            logger.info(f"[{pct}%] {msg}")
            if update_progress: update_progress(pct, msg, preview_url)

        clean_img_path = os.path.join(task_dir, "clean_input.png")
        preview_glb_path = os.path.join(task_dir, "mesh_preview.glb") 
        final_export_url = f"/files/{task_id}/mesh_high_res.glb"
        generated_image_url = None
        
        if not agnes_key or agnes_key.strip() == "":
            agnes_key = DEFAULT_AGNES_KEY
        
        log_prog(5, "寮€濮嬭В鏋愯緭鍏ユā鎬?..")
        
        if input_mode == "text":
            if not agnes_key or agnes_key.strip() == "":
                raise Exception("鏈娴嬪埌 Agnes API Key锛岃鍦ㄥ墠绔厤缃垨鍦ㄦ簮鐮侀《閮ㄨ缃粯璁ゅ瘑閽ャ€?)
                
            log_prog(15, "鉁嶏笍 姝ｅ湪鍛煎彨 Agnes AI 鍑┖缁樺埗 2D 鍘熺敾...")
            def call_agnes_vision():
                import urllib3
                urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                headers = {"Authorization": f"Bearer {agnes_key}", "Content-Type": "application/json"}
                payload = {"model": "agnes-image-2.1-flash", "prompt": prompt + ", 3d asset, pure white background, high detail", "n": 1, "size": "1024x1024"}
                res = requests.post("https://apihub.agnes-ai.com/v1/images/generations", headers=headers, json=payload, timeout=40, proxies={"http": None, "https": None}, verify=False)
                if res.status_code != 200: raise Exception(f"Agnes 鐢熸垚澶辫触: {res.text}")
                img_url = res.json()['data'][0]['url']
                img_data = requests.get(img_url, proxies={"http": None, "https": None}, verify=False).content
                return Image.open(io.BytesIO(img_data)).convert("RGBA"), img_url
            
            raw_image, generated_image_url = await asyncio.to_thread(call_agnes_vision)
            log_prog(30, "鉁?Agnes 鍘熺敾缁樺埗瀹屾垚锛佸噯澶囨櫤鑳藉幓鑳?..", generated_image_url)

        elif input_mode == "image":
            log_prog(15, "馃摲 璇诲彇鍥惧儚杩涘叆绠＄嚎...")
            raw_image = Image.open(io.BytesIO(file_bytes)).convert("RGBA")

        log_prog(35, "鉁傦笍 姝ｅ湪杩涜鏈湴鏅鸿兘绂荤嚎鎶犲浘...")
        if raw_image.mode == 'RGBA' and raw_image.getextrema()[3][0] < 255: 
            optimized_image = raw_image
        else: 
            optimized_image = await asyncio.to_thread(remove, raw_image, session=self.rembg_session)
            
        optimized_image.save(clean_img_path, format="PNG")
        log_prog(40, "鉁傦笍 鍥惧儚杞粨鎻愬彇涓庤儗鏅竻娲楀畬鎴愶紒")
        
        if mode == "cloud":
            log_prog(50, "鈽侊笍 姝ｅ湪鎵撳寘璧勬簮锛屼笂浼犺嚦 Tripo 浜戠绠楀姏鑺傜偣...")
            def call_cloud():
                headers = {"Authorization": f"Bearer {api_key}", "Connection": "close"}
                with open(clean_img_path, 'rb') as f:
                    upload_res = requests.post("https://api.tripo3d.ai/v2/openapi/upload", headers=headers, files={'file': ("input.png", f, 'image/png')}, timeout=30).json()
                if upload_res.get("code") != 0: raise Exception("浜戠涓婁紶澶辫触")
                log_prog(55, "鈽侊笍 璧勬簮涓婁紶瀹屾瘯锛屽凡杩涘叆浜戠娓叉煋闃熷垪...")
                task_json = {"type": "image_to_model", "file": {"type": "png", "file_token": upload_res["data"]["image_token"]}, "model_prompt": "high quality 3d character, symmetric"}
                t_id = requests.post("https://api.tripo3d.ai/v2/openapi/task", headers=headers, json=task_json, timeout=30).json()["data"]["task_id"]
                
                while True:
                    status_res = requests.get(f"https://api.tripo3d.ai/v2/openapi/task/{t_id}", headers=headers, timeout=15).json()
                    status = status_res.get("data", {}).get("status", "unknown")
                    if status == "success":
                        log_prog(90, "馃帀 浜戠娓叉煋澶у姛鍛婃垚锛佹鍦ㄦ瀬閫熶笅杞芥ā鍨?..")
                        model_data = requests.get(self._extract_url(status_res), timeout=60).content
                        glb_path = os.path.join(task_dir, "mesh_high_res.glb")
                        with open(glb_path, 'wb') as f: f.write(model_data)
                        return t_id
                    elif status in ["failed", "cancelled"]: raise Exception("浜戠娓叉煋澶辫触")
                    else:
                        server_pct = status_res.get("data", {}).get("progress", 0)
                        log_prog(55 + int(server_pct * 0.3), f"鈽侊笍 鏈嶅姟鍣ㄦ帹婕斾腑... 宸插畬鎴?{server_pct}%")
                    time.sleep(3)
            tripo_id = await asyncio.to_thread(call_cloud)
            shutil.copy(os.path.join(task_dir, "mesh_high_res.glb"), preview_glb_path)
            
            if export_format == "obj":
                import trimesh
                mesh = trimesh.load(os.path.join(task_dir, "mesh_high_res.glb"), force='mesh')
                obj_path = os.path.join(task_dir, "model.obj")
                mesh.export(obj_path)
                zip_path = os.path.join(task_dir, "cloud_obj_pack.zip")
                with zipfile.ZipFile(zip_path, 'w') as zipf:
                    for f in os.listdir(task_dir):
                        if f.endswith(('.obj', '.mtl', '.jpg', '.png')):
                            zipf.write(os.path.join(task_dir, f), f)
                final_export_url = f"/files/{task_id}/cloud_obj_pack.zip"
            
        elif mode == "local_fast":
            log_prog(45, f"馃敟 姝ｅ湪璋冪敤鏈湴 Ultra 澶勭悊鍣?.. (鐩爣闈㈡暟:{resolution})")
                
            def call_local_fast():
                import torch
                if self.tripo_local_model is None:
                    from tsr.system import TSR
                    self.tripo_local_model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
                    self.tripo_local_model.to("cuda" if torch.cuda.is_available() else "cpu")
                
                log_prog(60, "馃敟 姝ｅ湪鎵ц瀵嗛泦鐭╅樀 3D 鍗风Н锛佹杩囩▼闀胯揪鍑犲垎閽燂紝缁濅笉浼氱櫧灞忥紝璇峰畨蹇冪瓑寰?..")
                raw_image = Image.open(clean_img_path)
                if raw_image.mode != "RGBA": raw_image = raw_image.convert("RGBA")
                    
                r, g, b, a = raw_image.split()
                a = a.point(lambda p: 255 if p > 50 else 0)
                raw_image = Image.merge("RGBA", (r, g, b, a))
                bbox = a.getbbox()
                if bbox: raw_image = raw_image.crop(bbox)
                
                new_size = int(max(raw_image.size) / 0.85) 
                image_pil = Image.new("RGB", (new_size, new_size), (127, 127, 127)) 
                paste_pos = ((new_size - raw_image.width) // 2, (new_size - raw_image.height) // 2)
                image_pil.paste(raw_image, paste_pos, mask=raw_image.split()[3])

                with torch.no_grad():
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                    scene_codes = self.tripo_local_model(image_pil, device=device)
                    log_prog(80, "馃敟 楠ㄩ鐢熸垚瀹屾瘯锛佹鍦ㄦ墽琛屼笁缁村钩婊戠畻娉曞苟杈撳嚭鏋佽嚧楂樻竻璧勪骇...")
                    meshes = self.tripo_local_model.extract_mesh(scene_codes, has_vertex_color=True, resolution=resolution)
                    mesh = meshes[0]
                    import trimesh.smoothing
                    trimesh.smoothing.filter_laplacian(mesh, iterations=3)
                    
                    import math
                    import trimesh.transformations as tf
                    rot_mat = tf.rotation_matrix(math.pi / 2, [0, 0, 1])
                    
                    try:
                        from tsr.bake_texture import bake_texture
                        log_prog(82, "馃帹 姝ｅ湪鎵ц xatlas 楂樼簿搴?UV 灞曞紑涓?2048x璐村浘鐑樼剻...")
                        baked_mesh = bake_texture(mesh, self.tripo_local_model, scene_codes[0], 2048)
                        baked_mesh.apply_transform(rot_mat)
                        
                        glb_path = os.path.join(task_dir, "mesh_high_res.glb")
                        baked_mesh.export(glb_path)
                        shutil.copy(glb_path, preview_glb_path)
                        
                        nonlocal final_export_url
                        if export_format == "obj":
                            log_prog(88, "馃摝 姝ｅ湪灏佽 OBJ 鏉愯川闆嗘垚鍖?..")
                            obj_path = os.path.join(task_dir, "model.obj")
                            baked_mesh.export(obj_path) 
                            
                            zip_path = os.path.join(task_dir, "model_obj_pack.zip")
                            with zipfile.ZipFile(zip_path, 'w') as zipf:
                                for f in os.listdir(task_dir):
                                    if f.endswith(('.obj', '.mtl', '.png', '.jpg')):
                                        zipf.write(os.path.join(task_dir, f), f)
                            final_export_url = f"/files/{task_id}/model_obj_pack.zip"
                            
                    except Exception as e:
                        logger.warning(f"绾圭悊鐑樼剻鎴栨牸寮忓鍑哄け璐? {e}")
                        rotated_mesh = mesh.copy()
                        rotated_mesh.apply_transform(rot_mat)
                        rotated_mesh.export(os.path.join(task_dir, "mesh_high_res.glb"))
                        shutil.copy(os.path.join(task_dir, "mesh_high_res.glb"), preview_glb_path)
                        
                return "local_fast_done"
            tripo_id = await asyncio.to_thread(call_local_fast)

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO generations VALUES (?, ?, ?, ?, ?, ?)", 
                  (task_id, prompt, clean_img_path, final_export_url, str(datetime.datetime.now()), 0))
        conn.commit()
        conn.close()

        log_prog(100, "鉁?鍙岄€氶亾绠＄嚎鍏ㄩ€氾紒妯″瀷璧勪骇鐢熸垚瀹屾瘯锛?)
        return {
            "tripo_task_id": tripo_id, 
            "preview_url": f"/files/{task_id}/mesh_preview.glb", 
            "export_url": final_export_url,
            "generated_image_url": generated_image_url
        }

pipeline = AdvancedClientPipeline()

@app.get("/")
async def root():
    return HTMLResponse(content=HTML_CONTENT)

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in task_store:
        return JSONResponse(status_code=404, content={"status": "error", "message": "鏈壘鍒颁换鍔?})
    return JSONResponse(content=task_store[task_id])

@app.post("/rate_task")
async def rate_task(task_id: str = Form(...), rating: int = Form(...)):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE generations SET rating = ? WHERE id = ?", (rating, task_id))
        conn.commit()
        conn.close()
        return JSONResponse(content={"status": "success"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error"})

@app.post("/generate/combined")
async def generate_combined(
    background_tasks: BackgroundTasks,
    mode: str = Form(...),          
    resolution: int = Form(320),    
    api_key: str = Form(""),
    agnes_key: str = Form(""),
    input_mode: str = Form("image"),
    export_format: str = Form("glb"), 
    prompt: str = Form(""),
    file: Optional[UploadFile] = File(None)
):
    task_id = str(uuid.uuid4())[:8]
    task_dir = os.path.join(OUTPUT_DIR, task_id)
    os.makedirs(task_dir, exist_ok=True)
    
    task_store[task_id] = {"status": "running", "progress": 0, "message": "宸叉垚鍔熷缓绔嬬畻鍔涜繛鎺?.."}
    file_bytes = await file.read() if file else None

    async def run_pipeline_bg():
        try:
            def update_progress(pct, msg, preview_url=None):
                task_store[task_id]["progress"] = pct
                task_store[task_id]["message"] = msg
                if preview_url: task_store[task_id]["preview_url"] = preview_url
                
            result = await pipeline.process_task(task_id, task_dir, mode, resolution, api_key, agnes_key, input_mode, export_format, prompt, file_bytes, update_progress)
            
            task_store[task_id].update({
                "status": "success", 
                "progress": 100, 
                "message": "鍏ㄩ儴瀹屾垚锛?,
                "result": {
                    "preview_url": result["preview_url"], 
                    "export_url": result["export_url"], 
                    "generated_image_url": result["generated_image_url"]
                }
            })
        except Exception as e:
            logger.error(f"鉂?浠诲姟鍑洪敊: {str(e)}", exc_info=True)
            task_store[task_id].update({"status": "error", "message": str(e)})

    background_tasks.add_task(run_pipeline_bg)
    return JSONResponse(content={"status": "success", "task_id": task_id})

app.mount("/files", StaticFiles(directory=OUTPUT_DIR), name="files")
os.makedirs("static", exist_ok=True) 
app.mount("/static", StaticFiles(directory="static"), name="static") 

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8888, reload=False)

