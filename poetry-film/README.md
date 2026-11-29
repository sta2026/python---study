# 잿빛 옥상

[〈잿빛 옥상〉 바로 재생](https://sta2026.github.io/python---study/)

성냥갑 같은 도시에서 시작해 목을 감는 잿빛 물질, 눈에 비친 하늘, 콘크리트 옥상으로 이어지는 12장면의 영상시입니다. 1440 × 1080 픽셀, 초당 24프레임, 90초 길이의 무음 MP4로 렌더링됩니다. 장면별 시구와 표기는 `render.py`에 담겨 있습니다.

## VS Code에서 렌더링

이 폴더를 VS Code에서 열고 터미널에서 다음을 실행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe render.py --output "잿빛 옥상.mp4"
```

전체 영상을 렌더링하기 전에 장면별 스틸컷과 모아보기를 생성할 수 있습니다.

```powershell
.\.venv\Scripts\python.exe render.py --stills stills
```

Windows에서는 Noto Serif KR 또는 바탕체를 자동으로 찾습니다. 다른 글꼴을 사용하려면 `--font`로 한국어 TTF 또는 TTC 파일을 지정하세요. 사용 가능한 환경에서는 `--workers 4`로 병렬 렌더링 작업 수를 늘릴 수 있습니다.
