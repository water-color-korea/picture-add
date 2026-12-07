# 사진 세로 합치기

**블루로켓(전종근) 개발**

넣은 순서대로 사진을 **위에서 아래로** 이어 붙입니다.
두 번째 사진부터는 **첫 번째 사진의 가로 폭**에 맞춰 비율을 유지한 채 크기가 조절됩니다.

## 사진 넣는 방법
- 창에 끌어다 놓기
- Ctrl+V로 붙여넣기 (복사한 사진이나 탐색기에서 복사한 파일 모두 가능)
- [사진 추가] 버튼
- `start.bat` 아이콘 위에 사진 파일들을 끌어다 놓아도 바로 열립니다.

지원 형식: JPG, PNG, GIF(첫 장면), BMP, WEBP, TIFF, ICO, HEIC(아이폰 사진)

## 저장
- **저장 + 복사** (Ctrl+S): `사진\사진합치기` 폴더에 저장하고 클립보드에 복사합니다. 탐색기나 카톡에 바로 Ctrl+V로 붙여넣을 수 있습니다.
- PNG(고화질)와 JPG(저용량) 중에서 고를 수 있습니다.

## 설치
```
git clone https://github.com/water-color-korea/picture-add.git
```
`start.bat`를 실행하면 처음 한 번은 필요한 패키지를 자동으로 설치합니다. 업데이트는 `update.bat`로 합니다.

## 설치 없이 바로 쓰기 (.exe)
파이썬이 없는 PC에서도 아래 파일 하나만 받아서 더블클릭하면 됩니다.

👉 **https://github.com/water-color-korea/picture-add/releases/latest/download/PictureAdd.exe**

- 처음 실행할 때 "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요.
- 코드를 고쳐서 올리면 GitHub가 새 .exe를 자동으로 만들어 줍니다. 몇 분 걸립니다.

