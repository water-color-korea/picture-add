# -*- coding: utf-8 -*-
"""
사진 세로 합치기 프로그램
 - 넣은 순서대로 사진을 위에서 아래로 이어 붙임
 - 두 번째 사진부터는 첫 번째 사진의 가로 폭에 맞춰 비율 그대로 크기 조절
 - 사진 넣는 방법 : 끌어다 놓기 / Ctrl+V 붙여넣기 / [사진 추가] 버튼 / start.bat 아이콘에 끌어다 놓기
 - 지원 형식 : JPG, PNG, GIF, BMP, WEBP, TIFF, ICO (+ HEIC 아이폰 사진, pillow-heif 설치 시)
 - [저장 + 복사] : 사진\\사진합치기 폴더에 저장하고 클립보드에 파일+이미지로 복사
"""
import ctypes
import ctypes.wintypes as wt
import datetime
import io
import os
import struct
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageGrab, ImageOps, ImageTk

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except Exception:
    HAS_DND = False

SUBFOLDER = "사진합치기"
BRAND = "블루로켓(전종근) 개발"
FONT = ("맑은 고딕", 10)
FONT_B = ("맑은 고딕", 10, "bold")
THUMB = 64
JPG_MAX = 65500  # JPG 최대 높이

IS_WIN = sys.platform == "win32"
if IS_WIN:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


# ───────── 사진 폴더 ─────────
class GUID(ctypes.Structure):
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD),
                ("Data4", ctypes.c_ubyte * 8)]


def pictures_dir():
    if IS_WIN:
        try:
            fid = GUID(0x33E28130, 0x4E1E, 0x4676,
                       (ctypes.c_ubyte * 8)(0x83, 0x5A, 0x98, 0x39, 0x5C, 0x3B, 0xC3, 0xBB))
            out = ctypes.c_wchar_p()
            fn = ctypes.windll.shell32.SHGetKnownFolderPath
            fn.argtypes = [ctypes.POINTER(GUID), wt.DWORD, wt.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
            if fn(ctypes.byref(fid), 0, None, ctypes.byref(out)) == 0 and out.value:
                return out.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Pictures")


def save_dir():
    d = os.path.join(pictures_dir(), SUBFOLDER)
    os.makedirs(d, exist_ok=True)
    return d


# ───────── 클립보드 (파일 + 이미지) ─────────
def copy_to_clipboard(hwnd, path, img):
    if not IS_WIN:
        return False
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
    k32.GlobalAlloc.restype = wt.HGLOBAL
    k32.GlobalLock.argtypes = [wt.HGLOBAL]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalUnlock.argtypes = [wt.HGLOBAL]
    k32.GlobalFree.argtypes = [wt.HGLOBAL]
    u32.OpenClipboard.argtypes = [wt.HWND]
    u32.SetClipboardData.argtypes = [wt.UINT, wt.HANDLE]
    u32.SetClipboardData.restype = wt.HANDLE
    u32.RegisterClipboardFormatW.argtypes = [wt.LPCWSTR]
    u32.RegisterClipboardFormatW.restype = wt.UINT

    def hglobal(data):
        h = k32.GlobalAlloc(0x0002, len(data))
        p = k32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k32.GlobalUnlock(h)
        return h

    files = (os.path.abspath(path) + "\0\0").encode("utf-16-le")
    dropfiles = struct.pack("<IiiII", 20, 0, 0, 0, 1) + files
    buf = io.BytesIO()
    flatten(img).save(buf, "BMP")
    dib = buf.getvalue()[14:]
    effect = struct.pack("<I", 1)

    for _ in range(20):
        if u32.OpenClipboard(hwnd):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        fmt_effect = u32.RegisterClipboardFormatW("Preferred DropEffect")
        for fmt, data in ((15, dropfiles), (8, dib), (fmt_effect, effect)):
            h = hglobal(data)
            if not u32.SetClipboardData(fmt, h):
                k32.GlobalFree(h)
    finally:
        u32.CloseClipboard()
    return True


# ───────── 이미지 처리 ─────────
def normalize(im):
    """어떤 형식이든 RGB 또는 RGBA로 통일 (GIF는 첫 장면)"""
    try:
        im.seek(0)
    except Exception:
        pass
    try:
        im = ImageOps.exif_transpose(im)  # 휴대폰 사진 회전 정보 반영
    except Exception:
        pass
    has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    return im.convert("RGBA" if has_alpha else "RGB")


def load_image(path):
    with Image.open(path) as im:
        im.load()
        return normalize(im)


def flatten(im):
    """투명 배경을 흰색으로"""
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[3])
        return bg
    return im.convert("RGB")


def merge(images, width=None):
    """첫 사진 폭(또는 지정 폭)에 맞춰 세로로 이어 붙이기"""
    base_w = images[0].width
    W = width or base_w
    parts = []
    for im in images:
        h = max(1, round(im.height * base_w / im.width * W / base_w))
        parts.append(im if (im.width == W and im.height == h) else im.resize((W, h), Image.LANCZOS))
    alpha = any(p.mode == "RGBA" for p in parts)
    mode = "RGBA" if alpha else "RGB"
    out = Image.new(mode, (W, sum(p.height for p in parts)), (255, 255, 255, 0) if alpha else "white")
    y = 0
    for p in parts:
        out.paste(p.convert(mode), (0, y))
        y += p.height
    return out


def result_size(images):
    W = images[0].width
    return W, sum(max(1, round(im.height * W / im.width)) for im in images)


# ───────── 화면 ─────────
class App:
    def __init__(self, files):
        self.root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
        self.root.title(f"사진 세로 합치기  -  {BRAND}")
        self.root.geometry("1100x760")
        self.root.minsize(800, 500)
        self.items = []      # {"img", "name", "thumb"}
        self.paste_no = 0
        self.last_saved = None
        self.fmt = tk.StringVar(value="PNG")
        self._preview_job = None
        self._build()
        if files:
            self.root.after(100, lambda: self.add_files(files))

    # 레이아웃
    def _build(self):
        r = self.root
        bar = tk.Frame(r, bg="#f3f4f6", pady=8, padx=8)
        bar.pack(fill="x")

        def btn(text, cmd, primary=False):
            b = tk.Button(bar, text=text, command=cmd, font=FONT_B if primary else FONT,
                          bg="#2563eb" if primary else "white", fg="white" if primary else "#111",
                          activebackground="#1d4ed8" if primary else "#e5e7eb",
                          relief="flat", padx=12, pady=5, cursor="hand2", bd=1)
            b.pack(side="left", padx=3)
            return b

        btn("📂 사진 추가", self.pick_files)
        btn("📋 붙여넣기 (Ctrl+V)", self.paste)
        btn("🗑 전체 지우기", self.clear_all)
        tk.Label(bar, text="   저장 형식:", bg="#f3f4f6", font=FONT).pack(side="left")
        for f in ("PNG", "JPG"):
            tk.Radiobutton(bar, text=f, value=f, variable=self.fmt, bg="#f3f4f6", font=FONT).pack(side="left")
        btn("💾 저장 + 복사", self.save_and_copy, primary=True)
        btn("다른 이름으로 저장", self.save_as)
        btn("📁 폴더 열기", self.open_folder)

        body = tk.Frame(r)
        body.pack(fill="both", expand=True)

        # 왼쪽: 순서 목록
        left = tk.Frame(body, width=330, bg="white", bd=0)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Label(left, text="붙이는 순서 (위 → 아래)", font=FONT_B, bg="white", anchor="w",
                 padx=10, pady=6).pack(fill="x")
        self.list_canvas = tk.Canvas(left, bg="white", highlightthickness=0)
        sb = tk.Scrollbar(left, command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.list_frame = tk.Frame(self.list_canvas, bg="white")
        self.list_canvas.create_window((0, 0), window=self.list_frame, anchor="nw", width=310)
        self.list_frame.bind("<Configure>",
                             lambda e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))

        tk.Frame(body, width=1, bg="#d1d5db").pack(side="left", fill="y")

        # 오른쪽: 미리보기
        right = tk.Frame(body, bg="#e5e7eb")
        right.pack(side="left", fill="both", expand=True)
        self.pv = tk.Canvas(right, bg="#e5e7eb", highlightthickness=0)
        psb = tk.Scrollbar(right, command=self.pv.yview)
        self.pv.configure(yscrollcommand=psb.set)
        psb.pack(side="right", fill="y")
        self.pv.pack(side="left", fill="both", expand=True)
        self.pv.bind("<Configure>", lambda e: self.schedule_preview())

        foot = tk.Frame(r, bg="#f9fafb")
        foot.pack(fill="x", side="bottom")
        tk.Label(foot, text=f"🚀 {BRAND}", font=("맑은 고딕", 9, "bold"), fg="#2563eb", bg="#f9fafb",
                 padx=12).pack(side="right")
        self.status = tk.Label(foot, text="", anchor="w", font=FONT, bg="#f9fafb", padx=10, pady=5)
        self.status.pack(side="left", fill="x", expand=True)

        # 마우스 휠
        def wheel(e):
            w = r.winfo_containing(e.x_root, e.y_root)
            target = self.pv
            while w is not None:
                if w in (self.list_canvas, self.list_frame) or str(w).startswith(str(self.list_frame)):
                    target = self.list_canvas
                    break
                w = w.master
            target.yview_scroll(int(-e.delta / 120) or (-1 if e.delta > 0 else 1), "units")
        r.bind_all("<MouseWheel>", wheel)

        # 단축키
        for seq in ("<Control-v>", "<Control-V>"):
            r.bind_all(seq, lambda e: self.paste())
        for seq in ("<Control-s>", "<Control-S>"):
            r.bind_all(seq, lambda e: self.save_and_copy())

        # 끌어다 놓기
        if HAS_DND:
            for w in (r, self.pv, self.list_canvas, self.list_frame):
                try:
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<Drop>>", self.on_drop)
                except Exception:
                    pass

        self.refresh()

    # 사진 넣기
    def on_drop(self, e):
        self.add_files(self.root.tk.splitlist(e.data))
        return e.action

    def pick_files(self):
        paths = filedialog.askopenfilenames(
            title="사진 선택 (여러 장 선택 가능 — 선택한 순서가 아니라 이름 순으로 들어갑니다)",
            filetypes=[("사진", "*.jpg *.jpeg *.jfif *.png *.gif *.bmp *.webp *.tif *.tiff *.ico *.heic *.heif *.avif"),
                       ("모든 파일", "*.*")])
        if paths:
            self.add_files(sorted(paths))

    def add_files(self, paths):
        failed = []
        for p in paths:
            if os.path.isdir(p):
                continue
            try:
                self.add_image(load_image(p), os.path.basename(p))
            except Exception:
                failed.append(os.path.basename(p))
        self.refresh()
        if failed:
            messagebox.showwarning("열 수 없는 파일",
                                   "사진으로 열 수 없는 파일이 있어 건너뛰었습니다:\n\n" + "\n".join(failed[:15]))

    def add_image(self, img, name):
        t = img.copy()
        t.thumbnail((THUMB, THUMB))
        self.items.append({"img": img, "name": name, "thumb": ImageTk.PhotoImage(t)})

    def paste(self):
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        if isinstance(data, Image.Image):
            self.paste_no += 1
            self.add_image(normalize(data), f"붙여넣기 {self.paste_no}")
            self.refresh()
        elif isinstance(data, list) and data:
            self.add_files(data)
        else:
            self.set_status("클립보드에 사진이 없습니다. 사진을 복사(Ctrl+C)한 다음 다시 붙여넣어 주세요.", warn=True)

    # 목록 조작
    def move(self, i, d):
        j = i + d
        if 0 <= j < len(self.items):
            self.items[i], self.items[j] = self.items[j], self.items[i]
            self.refresh()

    def remove(self, i):
        del self.items[i]
        self.refresh()

    def clear_all(self):
        if self.items and messagebox.askyesno("전체 지우기", "넣은 사진을 모두 지울까요?"):
            self.items.clear()
            self.paste_no = 0
            self.refresh()

    # 화면 갱신
    def refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        for i, it in enumerate(self.items):
            row = tk.Frame(self.list_frame, bg="white", pady=4, padx=6)
            row.pack(fill="x")
            tk.Label(row, text=str(i + 1), width=2, font=FONT_B, bg="white", fg="#2563eb").pack(side="left")
            tk.Label(row, image=it["thumb"], bg="white", width=THUMB, height=THUMB).pack(side="left", padx=4)
            info = f"{it['name']}\n{it['img'].width} × {it['img'].height}"
            if i == 0:
                info += "  ← 기준 폭"
            tk.Label(row, text=info, font=("맑은 고딕", 9), bg="white", anchor="w", justify="left",
                     wraplength=130).pack(side="left", fill="x", expand=True)
            bf = tk.Frame(row, bg="white")
            bf.pack(side="right")
            for txt, cmd in (("▲", lambda i=i: self.move(i, -1)), ("▼", lambda i=i: self.move(i, 1)),
                             ("✕", lambda i=i: self.remove(i))):
                tk.Button(bf, text=txt, command=cmd, width=2, relief="flat", bg="#f3f4f6",
                          cursor="hand2").pack(side="left", padx=1)
            tk.Frame(self.list_frame, height=1, bg="#eee").pack(fill="x")
            if HAS_DND:
                try:
                    row.drop_target_register(DND_FILES)
                    row.dnd_bind("<<Drop>>", self.on_drop)
                except Exception:
                    pass

        if self.items:
            W, H = result_size([it["img"] for it in self.items])
            self.set_status(f"{len(self.items)}장  ·  결과 크기 {W:,} × {H:,} px")
        else:
            self.set_status("사진을 끌어다 놓거나, Ctrl+V로 붙여넣거나, [사진 추가]를 누르세요.")
        self.schedule_preview()

    def schedule_preview(self):
        if self._preview_job:
            self.root.after_cancel(self._preview_job)
        self._preview_job = self.root.after(120, self.draw_preview)

    def draw_preview(self):
        self._preview_job = None
        c = self.pv
        c.delete("all")
        cw, ch = max(c.winfo_width(), 100), max(c.winfo_height(), 100)
        if not self.items:
            c.create_text(cw // 2, ch // 2, fill="#6b7280", font=("맑은 고딕", 14), justify="center",
                          text="여기에 사진을 끌어다 놓으세요\n\n또는 Ctrl+V 로 붙여넣기\n\n"
                               "넣은 순서대로 아래로 붙고,\n두 번째 사진부터는 첫 사진 가로 폭에 맞춰집니다")
            c.configure(scrollregion=(0, 0, cw, ch))
            return
        imgs = [it["img"] for it in self.items]
        pw = min(cw - 40, imgs[0].width)
        prev = merge(imgs, width=max(50, pw))
        self._pv_img = ImageTk.PhotoImage(prev)
        x = (cw - prev.width) // 2
        c.create_image(x, 20, anchor="nw", image=self._pv_img)
        # 사진 경계 점선
        y = 20
        for im in imgs[:-1]:
            y += max(1, round(im.height * prev.width / im.width))
            c.create_line(x - 8, y, x + prev.width + 8, y, fill="#ef4444", dash=(4, 3))
        c.configure(scrollregion=(0, 0, cw, prev.height + 40))

    def set_status(self, text, warn=False):
        self.status.configure(text=text, fg="#b91c1c" if warn else "#111")

    # 저장
    def build_result(self):
        if not self.items:
            messagebox.showinfo("사진 없음", "먼저 사진을 넣어 주세요.")
            return None
        self.set_status("합치는 중...")
        self.root.update_idletasks()
        return merge([it["img"] for it in self.items])

    def write(self, img, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in (".jpg", ".jpeg"):
            if img.height > JPG_MAX or img.width > JPG_MAX:
                path = os.path.splitext(path)[0] + ".png"
                messagebox.showinfo("PNG로 저장", "결과 사진이 너무 길어서 JPG로 저장할 수 없어 PNG로 저장합니다.")
                img.save(path, "PNG", optimize=False)
            else:
                flatten(img).save(path, "JPEG", quality=92, subsampling=0)
        else:
            img.save(path, "PNG")
        self.last_saved = path
        return path

    def save_and_copy(self):
        img = self.build_result()
        if img is None:
            return
        ext = ".jpg" if self.fmt.get() == "JPG" else ".png"
        d = save_dir()
        base = f"합친사진_{datetime.datetime.now():%Y%m%d_%H%M%S}"
        path = os.path.join(d, base + ext)
        n = 2
        while os.path.exists(path):
            path = os.path.join(d, f"{base}_{n}{ext}")
            n += 1
        try:
            path = self.write(img, path)
        except Exception as ex:
            messagebox.showerror("저장 실패", str(ex))
            self.refresh()
            return
        hwnd = self.root.winfo_id()
        if IS_WIN:
            hwnd = ctypes.windll.user32.GetParent(hwnd) or hwnd
        ok = copy_to_clipboard(hwnd, path, img)
        self.set_status(f"✅ 저장 {'+ 복사 ' if ok else ''}완료 : {path}   "
                        f"({img.width:,} × {img.height:,})   — 탐색기·카톡 등에 Ctrl+V 로 붙여넣기")

    def save_as(self):
        img = self.build_result()
        if img is None:
            return
        jpg = self.fmt.get() == "JPG"
        path = filedialog.asksaveasfilename(
            initialdir=save_dir(),
            initialfile=f"합친사진_{datetime.datetime.now():%Y%m%d_%H%M%S}",
            defaultextension=".jpg" if jpg else ".png",
            filetypes=[("JPG", "*.jpg"), ("PNG", "*.png")] if jpg else [("PNG", "*.png"), ("JPG", "*.jpg")])
        if not path:
            self.refresh()
            return
        try:
            path = self.write(img, path)
            self.set_status(f"✅ 저장 완료 : {path}   ({img.width:,} × {img.height:,})")
        except Exception as ex:
            messagebox.showerror("저장 실패", str(ex))
            self.refresh()

    def open_folder(self):
        target = os.path.dirname(self.last_saved) if self.last_saved else save_dir()
        try:
            os.startfile(target)
        except Exception:
            pass

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App(sys.argv[1:]).run()
